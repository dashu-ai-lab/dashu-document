#!/usr/bin/env python3
"""Start the isolated, login-only development stack; no system trust changes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil
import signal
import socket
import ssl
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

DEPLOYMENT = Path(__file__).resolve().parent
ROOT = DEPLOYMENT.parent.parent
ACCESS = ROOT / 'dashu-ai-services' / 'access'
SERVICE_MODULES = {
    'identity-api': ACCESS / 'dashu-identity',
    'control-plane-api': ACCESS / 'dashu-control-panel',
}
SOURCE = DEPLOYMENT / 'local-oidc'
HOST = '127.0.0.1'
PORT_DEFAULTS = (18084, 18083, 18081, 18481)
OIDC_PORT, IDENTITY_PORT, CONTROL_PORT, FRONT_PORT = PORT_DEFAULTS
OIDC, IDENTITY, FRONT = (f'https://{HOST}:{port}' for port in (OIDC_PORT, IDENTITY_PORT, FRONT_PORT))
TENANT, CONNECTION, CLIENT, ENV = 'local-test-company', 'local-login', 'local-identity', 'local-managed'
ROLE, DATABASE = 'identity_local_runtime', 'identity_local_managed'


def run(args, *, cwd=None, log=None):
    if log is None:
        subprocess.run(args, cwd=cwd, check=True)
    else:
        with log.open('ab') as output:
            subprocess.run(args, cwd=cwd, stdout=output, stderr=subprocess.STDOUT, check=True)


def check_ports():
    for port in (OIDC_PORT, IDENTITY_PORT, CONTROL_PORT, FRONT_PORT):
        with socket.socket() as listener:
            try:
                listener.bind((HOST, port))
            except OSError as exc:
                raise RuntimeError(f'cannot bind {HOST}:{port}: {exc.strerror}; no existing process was stopped') from exc


def generate_certificates(runtime, build_log):
    ca = runtime / 'local-ca.pem'
    ca_key = runtime / 'local-ca-key.pem'
    run(['openssl', 'req', '-sha256', '-new', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-pkeyopt', 'ec_param_enc:named_curve',
         '-nodes', '-days', '7', '-subj', '/CN=Enterprise AI Local Sign-In Only',
         '-addext', 'basicConstraints=critical,CA:TRUE,pathlen:0', '-addext', 'keyUsage=critical,keyCertSign,cRLSign',
         '-addext', 'subjectKeyIdentifier=hash',
         '-addext', 'nameConstraints=critical,permitted;IP:127.0.0.1/255.255.255.255,permitted;DNS:.local.invalid',
         '-keyout', str(ca_key), '-out', str(ca)], log=build_log)
    ext = runtime / 'server-extensions.cnf'
    ext.write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n'
                   'extendedKeyUsage=serverAuth\nsubjectAltName=IP:127.0.0.1\n'
                   'subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid:always\n')
    # The desktop/browser trust root is separate from the pinned Control Plane client certificate.
    for name in ('oidc', 'identity', 'control-front'):
        key, req, cert = (runtime / f'{name}{suffix}' for suffix in ('-key.pem', '.csr', '.pem'))
        run(['openssl', 'req', '-sha256', '-new', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-pkeyopt', 'ec_param_enc:named_curve', '-nodes',
             '-subj', f'/CN={name}.local.invalid', '-keyout', str(key), '-out', str(req)], log=build_log)
        run(['openssl', 'x509', '-sha256', '-req', '-in', str(req), '-CA', str(ca), '-CAkey', str(ca_key),
             '-set_serial', '0x' + secrets.token_hex(16), '-days', '3', '-extfile', str(ext),
             '-out', str(cert)], log=build_log)
    run(['openssl', 'req', '-sha256', '-new', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-pkeyopt', 'ec_param_enc:named_curve',
         '-nodes', '-days', '3', '-subj', '/CN=Local Control Plane Peer',
         '-addext', 'extendedKeyUsage=clientAuth', '-keyout', str(runtime / 'control-peer-key.pem'),
         '-out', str(runtime / 'control-peer.pem')], log=build_log)
    for name in ('browser.key', 'session-recovery.key'):
        (runtime / name).write_bytes(secrets.token_bytes(32))


def prepare_database(runtime, log):
    base = ['psql', '-X', '-v', 'ON_ERROR_STOP=1', '-h', str(runtime)]
    run(base + ['-d', 'postgres', '-c', f'CREATE ROLE {ROLE} LOGIN', '-c', f'CREATE DATABASE {DATABASE}'], log=log)
    schema = SERVICE_MODULES['identity-api'] / 'schema'
    migrations = sorted(schema.glob('00[1-7]_*.sql'))
    if len(migrations) != 7:
        raise RuntimeError('expected identity migrations 001 through 007')
    migrations += [schema / 'candidate/010_local_test_binding_scope.sql']
    args = [arg for path in migrations for arg in ('-f', str(path))]
    run(base + ['-d', DATABASE] + args + ['-v', f'runtime_role={ROLE}', '-f', str(schema / 'grant_runtime.sql'),
        '-v', f'local_runtime_role={ROLE}', '-f', str(schema / 'candidate/grant_local_test_binding.sql')], log=log)
    seed_test_binding(runtime, log, 'local-tester')


def seed_test_binding(runtime, log, subject):
    # Only map pre-authorized local identities; application roles are not stored here.
    employee = {'local-tester': 'local-test-employee', 'local-admin': 'local-test-admin'}[subject]
    binding = ("INSERT INTO identity_auth.identity_employee_binding (environment_ref, provider, provider_tenant_id, "
               "provider_app_id, provider_subject_id, tenant_id, employee_id, active, verified_until, connection_id) "
               f"VALUES ('{ENV}', 'local-test', '{TENANT}', '{CLIENT}', '{subject}', '{TENANT}', "
               f"'{employee}', true, statement_timestamp() + interval '12 hours', '{CONNECTION}') "
               "ON CONFLICT DO NOTHING")
    run(['psql', '-X', '-v', 'ON_ERROR_STOP=1', '-h', str(runtime), '-d', DATABASE, '-c', binding], log=log)


def start_process(name, args, runtime, processes, **settings):
    env = dict(os.environ, **{key: str(value) for key, value in settings.items()})
    with (runtime / f'{name}.log').open('ab') as output:
        process = subprocess.Popen(args, env=env, stdout=output, stderr=subprocess.STDOUT)
    processes.append((name, process))


def check_ready(url, ca, processes):
    tls = ssl.create_default_context(cafile=str(ca))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=tls))
    end = time.monotonic() + 12
    last_error = 'not reached'
    while time.monotonic() < end:
        for name, proc in processes:
            if proc.poll() is not None:
                raise RuntimeError(f'{name} quit early; inspect its private log')
        try:
            with opener.open(url, timeout=2) as response:
                return json.load(response)
        except (OSError, urllib.error.URLError) as exc:
            last_error = str(exc)
            time.sleep(0.1)
    raise RuntimeError(f'{url} did not become ready: {last_error}')


def start_services(runtime, processes):
    ca = runtime / 'local-ca.pem'
    credentials = runtime / 'local-oidc-client.secret'
    peer = runtime / 'control-peer.pem'
    pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(peer.read_text())).hexdigest()
    shared = dict(IDENTITY_ENVIRONMENT_REF=ENV, IDENTITY_PUBLIC_ORIGIN=IDENTITY,
                  IDENTITY_LOCAL_OIDC_CONNECTION_ID=CONNECTION, IDENTITY_LOCAL_OIDC_CLIENT_ID=CLIENT)
    admin_account = runtime / 'local-oidc-admin-account.json'
    start_process('oidc', ['node', SOURCE / 'server.mjs'], runtime, processes, **shared,
                  LOCAL_OIDC_ISSUER=OIDC, LOCAL_OIDC_CLIENT_SECRET_FILE=credentials,
                  LOCAL_OIDC_ACCOUNT_FILE=runtime / 'local-oidc-account.json',
                  LOCAL_OIDC_ADMIN_ACCOUNT_FILE=admin_account if admin_account.is_file() else '',
                  LOCAL_OIDC_TLS_CERT_FILE=runtime / 'oidc.pem', LOCAL_OIDC_TLS_KEY_FILE=runtime / 'oidc-key.pem')
    if check_ready(OIDC + '/.well-known/openid-configuration', ca, processes).get('issuer') != OIDC:
        raise RuntimeError('unexpected upstream discovery issuer')
    start_process('identity', [runtime / 'identity-api', '-listen', f'{HOST}:{IDENTITY_PORT}',
                  '-enable-local-oidc-login', '-enable-session-exchange', '-enable-platform-verification'],
                  runtime, processes, **shared, IDENTITY_TENANT_ID=TENANT,
                  IDENTITY_LOCAL_OIDC_TENANT_ID=TENANT, IDENTITY_LOCAL_OIDC_ISSUER=OIDC,
                  IDENTITY_LOCAL_OIDC_CA_FILE=ca, IDENTITY_LOCAL_OIDC_CLIENT_SECRET='',
                  IDENTITY_LOCAL_OIDC_CLIENT_SECRET_FILE=credentials,
                  IDENTITY_LOCAL_OIDC_POSTGRES_DSN=f'host={runtime} dbname={DATABASE} user={ROLE} sslmode=disable',
                  IDENTITY_TLS_CERT_FILE=runtime / 'identity.pem', IDENTITY_TLS_KEY_FILE=runtime / 'identity-key.pem',
                  IDENTITY_LOGIN_BROWSER_KEY_FILE=runtime / 'browser.key',
                  IDENTITY_SESSION_RECOVERY_KEY_FILE=runtime / 'session-recovery.key',
                  IDENTITY_CONTROL_CLIENT_CA_FILE=peer, IDENTITY_CONTROL_CLIENT_CERT_SHA256=pin)
    if check_ready(IDENTITY + '/api/v1/identity/login-providers', ca, processes).get('code') != 0:
        raise RuntimeError('Identity did not return a valid HTTPS response')
    start_process('control', [runtime / 'control-plane-api'], runtime, processes,
                  CONTROL_MODE='identity-pilot', CONTROL_LISTEN_PORT=CONTROL_PORT, CONTROL_IDENTITY_ORIGIN=IDENTITY,
                  CONTROL_IDENTITY_TENANT_ID=TENANT, CONTROL_IDENTITY_ENVIRONMENT_REF=ENV, CONTROL_IDENTITY_CA_FILE=ca,
                  CONTROL_IDENTITY_CLIENT_CERT_FILE=peer, CONTROL_IDENTITY_CLIENT_KEY_FILE=runtime / 'control-peer-key.pem')
    front_config = runtime / 'Caddyfile'
    front_config.write_text(f'{{\n admin off\n auto_https off\n}}\n{FRONT} {{\n bind {HOST}\n'
                            f' tls {runtime / "control-front.pem"} {runtime / "control-front-key.pem"}\n'
                            f' reverse_proxy http://{HOST}:{CONTROL_PORT}\n}}\n')
    start_process('control-front', ['caddy', 'run', '--config', front_config, '--adapter', 'caddyfile'], runtime, processes)
    environment = check_ready(FRONT + '/api/v2/environment', ca, processes).get('data', {})
    if environment.get('environment_ref') != ENV or environment.get('issuer') != IDENTITY:
        raise RuntimeError('Control Plane returned the wrong environment or issuer')


def desktop_environment(runtime):
    # Build-time profile only. This file never contains a secret or trust override.
    settings = dict(WB_MANAGED_IDENTITY_ORIGIN=IDENTITY, WB_MANAGED_IDENTITY_CONNECTION=CONNECTION,
                    WB_MANAGED_CONTROL_ORIGIN=FRONT, WB_MANAGED_ISSUER=IDENTITY, WB_MANAGED_TENANT=TENANT,
                    WB_MANAGED_ENVIRONMENT=ENV, WB_MANAGED_PROFILE_ID='local-signin')
    (runtime / 'desktop-build.env').write_text(''.join(f'export {k}={shlex.quote(v)}\n' for k, v in settings.items()))


def stop(processes, runtime, pg_started):
    for _, proc in reversed(processes):
        if proc.poll() is None:
            proc.terminate()
    for _, proc in reversed(processes):
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3)
    if pg_started:
        run(['pg_ctl', '-D', str(runtime / 'db'), '-m', 'fast', '-w', 'stop'], log=runtime / 'postgres.log')


def existing_runtime(runtime):
    base = Path('/tmp').resolve()
    if runtime.parent not in (Path('/tmp'), base) or not runtime.name.startswith('enterprise-signin-'):
        raise ValueError('resume requires an existing /tmp/enterprise-signin-* directory')
    path = base / runtime.name
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise ValueError('resume requires a non-symlink directory owned by this user with mode 0700')
    ready = path / 'desktop-build.env'
    if not stat.S_ISREG(ready.lstat().st_mode):
        raise ValueError('resume requires a previously initialized login stack')
    # Reuse only the existing test credentials. Never silently mint new ones on resume.
    for name in ('local-ca.pem', 'oidc.pem', 'identity.pem', 'control-front.pem', 'control-peer.pem'):
        subprocess.run(['openssl', 'x509', '-in', str(path / name), '-checkend', '0', '-noout'],
                       stdout=subprocess.DEVNULL, check=True)
    return path


def configure_check_ports(value):
    global OIDC_PORT, IDENTITY_PORT, CONTROL_PORT, FRONT_PORT, OIDC, IDENTITY, FRONT
    raw = value.split(',')
    if len(raw) != 4 or any(not (part.isascii() and part.isdecimal() and len(part) <= 5 and
                                 1024 <= int(part) <= 65535) for part in raw):
        raise ValueError('expected four ports in 1024–65535 (OIDC, Identity, Control, HTTPS frontend)')
    ports = tuple(map(int, raw))
    if len(set(ports)) != 4:
        raise ValueError('all four ports must be distinct')
    OIDC_PORT, IDENTITY_PORT, CONTROL_PORT, FRONT_PORT = ports
    OIDC, IDENTITY, FRONT = (f'https://{HOST}:{port}' for port in (OIDC_PORT, IDENTITY_PORT, FRONT_PORT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='validate readiness and then stop the isolated stack')
    parser.add_argument('--resume', type=Path, help='reuse a prepared private runtime without rotating its CA')
    args = parser.parse_args()
    if 'DASHU_SIGNIN_CHECK_PORTS' in os.environ:
        if not args.check or args.resume:
            parser.error('DASHU_SIGNIN_CHECK_PORTS applies only to a fresh --check run')
        try:
            configure_check_ports(os.environ['DASHU_SIGNIN_CHECK_PORTS'])
        except ValueError as exc:
            parser.error(f'DASHU_SIGNIN_CHECK_PORTS: {exc}')
    for directory in SERVICE_MODULES.values():
        module = directory / 'go.mod'
        if not module.is_file():
            raise SystemExit(f'Missing service module: {module}')
    for tool in ('go', 'node', 'openssl', 'initdb', 'pg_ctl', 'psql', 'caddy'):
        if shutil.which(tool) is None:
            raise SystemExit(f'Missing dependency: {tool}')
    if 'CONTROL_DATABASE_URL' in os.environ:
        raise SystemExit('Remove CONTROL_DATABASE_URL before starting the database-free Control Plane')
    os.umask(0o077)
    try:
        runtime = existing_runtime(args.resume) if args.resume else None
        check_ports()
        if runtime is None:
            runtime = Path(tempfile.mkdtemp(prefix='enterprise-signin-', dir='/tmp'))
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'Cannot start local sign-in: {exc}') from exc
    print(f'Private runtime directory: {runtime}', flush=True)
    processes, pg_started = [], False
    try:
        log = runtime / 'prepare.log'
        if not args.resume:
            run(['node', SOURCE / 'provision.mjs', runtime], log=log)
            generate_certificates(runtime, log)
            for name, directory in SERVICE_MODULES.items():
                run(['go', 'build', '-o', str(runtime / name), f'./cmd/{name}'], cwd=directory, log=log)
            run(['initdb', '-D', str(runtime / 'db'), '-A', 'trust', '--no-locale'], log=log)
        pg_options = f"-k {runtime} -c listen_addresses='' -c unix_socket_permissions=0700"
        run(['pg_ctl', '-D', str(runtime / 'db'), '-l', str(runtime / 'postgres.log'), '-o', pg_options,
             '-w', 'start'], log=log)
        pg_started = True
        if not args.resume:
            prepare_database(runtime, log)
        has_admin = (runtime / 'local-oidc-admin-account.json').is_file()
        if has_admin:
            seed_test_binding(runtime, log, 'local-admin')
        start_services(runtime, processes)
        desktop_environment(runtime)
        print(f'Local login ready: Identity {IDENTITY}, Control Plane {FRONT}, upstream {OIDC}', flush=True)
        print('Account: local-tester. Password is stored only in local-tester.password.', flush=True)
        if has_admin:
            print('Account: local-admin. Login identity only; password is in local-admin.password.', flush=True)
        if not args.check:
            while all(proc.poll() is None for _, proc in processes):
                time.sleep(1)
            raise RuntimeError('a managed service stopped unexpectedly')
    except KeyboardInterrupt:
        pass
    finally:
        stop(processes, runtime, pg_started)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))
    main()
