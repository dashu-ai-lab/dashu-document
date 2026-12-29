#!/usr/bin/env python3
"""准备本机 Governance 传输材料；不登记对端、不启动进程、不修改登录环境。"""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import runpy
import socket
import ssl
import subprocess
import tempfile
from urllib.parse import parse_qsl, urlsplit

DB = runpy.run_path(str(Path(__file__).resolve().with_name("governance-local-db.py")))
InitError = DB["InitError"]
ROOT = DB["ROOT"]
LISTEN = ("127.0.0.1", 19092)
LEAVES = {"governance-server": "serverAuth", "control-client": "clientAuth", "identity-client": "clientAuth"}


def openssl(*args, allow_failure=False):
    result = subprocess.run(["/usr/bin/openssl", *map(str, args)], cwd="/", capture_output=True, timeout=15)
    if result.returncode and not allow_failure:
        raise InitError(f"本机证书操作失败：{args[0]}")
    return result


def check_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        try:
            listener.bind(LISTEN)
        except OSError:
            raise InitError(f"不能绑定 {LISTEN[0]}:{LISTEN[1]}，未接管已有进程") from None


def dsn_mounts(state):
    mounts = {}
    DB["private_dir"](state)
    for slot in DB["STORES"]:
        path = state / f"{slot}.dsn"
        try:
            dsn = urlsplit(DB["private_file"](path).strip())
            expected = {"host": str(state), "port": str(DB["PORT"]), "sslmode": "disable"}
            query = parse_qsl(dsn.query, strict_parsing=True)
            if (dsn.scheme, dsn.username, dsn.hostname, dsn.path, dsn.fragment) != (
                    "postgresql", "gov_" + slot, None, "/gov_" + slot, "") or not dsn.password:
                raise ValueError
            if len(query) != len(expected) or dict(query) != expected:
                raise ValueError
        except ValueError:
            raise InitError(f"{slot.upper()} DSN 不属于专用角色和 Unix socket") from None
        mounts[f"GOVERNANCE_{slot.upper()}_DSN_FILE"] = str(path)
    return mounts


def generate(bundle, signing):
    # 签发密钥只在私有临时目录存在；仓库及运行包只保存信任锚和服务叶证书。
    ca_key = signing / "ca.key"
    ca_config = signing / "ca.cnf"
    ca_config.write_text("[req]\ndistinguished_name=dn\nprompt=no\nx509_extensions=ca\n"
                         "[dn]\nCN=Dashu Governance Local Only\n[ca]\nbasicConstraints=critical,CA:TRUE,pathlen:0\n"
                         "keyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\n")
    openssl("ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", ca_key)
    openssl("req", "-new", "-x509", "-sha256", "-days", "31", "-key", ca_key,
            "-config", ca_config, "-out", bundle / "ca.pem")
    for index, (name, usage) in enumerate(LEAVES.items(), 2):
        key, csr, ext = bundle / f"{name}.key", signing / "leaf.csr", signing / "leaf.ext"
        ext.write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
                       f"extendedKeyUsage={usage}\nauthorityKeyIdentifier=keyid\n" +
                       ("subjectAltName=IP:127.0.0.1\n" if usage == "serverAuth" else ""))
        openssl("ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", key)
        openssl("req", "-new", "-sha256", "-key", key, "-subj", f"/CN=dashu-local-{name}", "-out", csr)
        openssl("x509", "-req", "-sha256", "-days", "30", "-in", csr, "-CA", bundle / "ca.pem",
                "-CAkey", ca_key, "-set_serial", index, "-extfile", ext, "-out", bundle / f"{name}.pem")


def verify_bundle(bundle):
    ca = bundle / "ca.pem"
    ca_pem = DB["private_file"](ca)
    pins, public_keys = {}, set()
    for name, usage in LEAVES.items():
        cert, key = bundle / f"{name}.pem", bundle / f"{name}.key"
        pem = DB["private_file"](cert)
        DB["private_file"](key)
        server = usage == "serverAuth"
        openssl("verify", "-CAfile", ca, "-purpose", "sslserver" if server else "sslclient", cert)
        if not openssl("verify", "-CAfile", ca, "-purpose", "sslclient" if server else "sslserver",
                       cert, allow_failure=True).returncode:
            raise InitError("证书未限制为单一角色用途")
        openssl("x509", "-in", cert, "-checkend", "86400", "-noout")
        if server and b"IP Address:127.0.0.1" not in openssl("x509", "-in", cert, "-text", "-noout").stdout:
            raise InitError("服务端证书缺少回环地址")
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(cert, key)
            pins[name] = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()
        except (ValueError, ssl.SSLError):
            raise InitError(f"证书与私钥不匹配：{name}") from None
        public_keys.add(openssl("x509", "-in", cert, "-pubkey", "-noout").stdout)
    if len(public_keys) != len(LEAVES):
        raise InitError("服务身份不得复用密钥")
    pins["ca"] = hashlib.sha256(ssl.PEM_cert_to_DER_cert(ca_pem)).hexdigest()
    return pins


def manifest(bundle, mounts, pins):
    ca = str(bundle / "ca.pem")

    def pair(prefix, name):
        return {f"{prefix}_CERT_FILE": str(bundle / f"{name}.pem"),
                f"{prefix}_KEY_FILE": str(bundle / f"{name}.key")}

    return {"schema": 1, "state": "transport-prepared-only", "listen": f"{LISTEN[0]}:{LISTEN[1]}", "pins": pins,
            "governance_env": {**mounts, **pair("GOVERNANCE_SERVER", "governance-server"),
                               **pair("GOVERNANCE_IDENTITY_CLIENT", "identity-client"),
                               "GOVERNANCE_CONTROL_CLIENT_CA_FILE": ca,
                               "GOVERNANCE_CONTROL_CLIENT_SHA256": pins["control-client"]},
            "control_env": {**pair("CONTROL_GOVERNANCE_CLIENT", "control-client"), "CONTROL_GOVERNANCE_CA_FILE": ca,
                            "CONTROL_GOVERNANCE_ORIGIN": f"https://{LISTEN[0]}:{LISTEN[1]}"},
            "identity_env": {"IDENTITY_GOVERNANCE_CLIENT_CA_FILE": ca,
                             "IDENTITY_GOVERNANCE_CLIENT_CERT_SHA256": pins["identity-client"]}}


def prepare(runtime, *, check_only=False):
    DB["private_dir"](runtime)
    bundle = runtime / "governance-transport-v1"
    lock_path = runtime / "governance-transport.lock"
    with os.fdopen(os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check_port()
        mounts = dsn_mounts(runtime / "gdb")
        if bundle.exists() or bundle.is_symlink():
            DB["private_dir"](bundle)
            actual = json.loads(DB["private_file"](bundle / "transport.json"))
            if actual != manifest(bundle, mounts, verify_bundle(bundle)):
                raise InitError("传输配置与已登记指纹或路径不一致，拒绝覆盖")
        elif check_only:
            raise InitError("传输包未准备")
        else:
            with tempfile.TemporaryDirectory(prefix=".gov-transport-", dir=runtime) as temp:
                staging = Path(temp) / "bundle"
                DB["private_dir"](staging)
                generate(staging, Path(temp))
                data = manifest(bundle, mounts, verify_bundle(staging))
                DB["private_file"](staging / "transport.json", json.dumps(data, indent=2) + "\n")
                staging.rename(bundle)
    return bundle / "transport.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只校验已有配置，不签发证书")
    args = parser.parse_args()
    os.umask(0o077)
    path = prepare(ROOT / ".dashu-local-runtime", check_only=args.check)
    print(f"GOVERNANCE_LOCAL_TRANSPORT_PREPARED=1 | {path} | 未启动服务或登记对端")


if __name__ == "__main__":
    try:
        main()
    except (InitError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        detail = str(exc) if isinstance(exc, InitError) else type(exc).__name__
        raise SystemExit(f"[Governance 传输配置失败] {detail}") from None
