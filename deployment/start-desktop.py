#!/usr/bin/env python3
"""Supervise the existing local password desktop pilot; never initialize or migrate its account DB."""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import shlex
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
DESKTOP = ROOT / "dashu-desktop"
SERVICES = ROOT / "dashu-ai-services"
STATE = ROOT / ".dashu-local-runtime"
DB_SOCKET = Path(os.environ.get("DASHU_LOCAL_DB_SOCKET", "/tmp/dashu-identity-source.XX9lnc5o")).resolve()
DB_DIR = Path(os.environ.get("DASHU_LOCAL_DB_DIR", str(DB_SOCKET / "db"))).resolve()
ORIGINAL_CERTS = Path(os.environ.get("DASHU_LOCAL_IDENTITY_DIR", "/private/tmp/dashu-password-process.XX8h55eE")).resolve()
IDENTITY = "https://127.0.0.1:55441"
CONTROL = "https://127.0.0.1:55443"
FRONTEND = "http://127.0.0.1:1420"
TENANT = "local-test"
DB_PORT = 55439
BINARY = DESKTOP / "src-tauri/target/debug/dashu-ai-desktop"

# Do not forward inherited production credentials or service endpoints to local processes.
ENV = {k: v for k, v in os.environ.items() if k in {
    "HOME", "USER", "LOGNAME", "PATH", "TMPDIR", "TMP", "TEMP", "LANG", "TERM",
    "GOPATH", "GOROOT", "GOCACHE", "GOENV", "GOTOOLCHAIN", "GOMODCACHE",
    "CARGO_HOME", "RUSTUP_HOME", "RUSTUP_TOOLCHAIN", "SDKROOT", "DEVELOPER_DIR",
} or k.startswith("LC_")}
# Finder may open a Terminal without a locale. PostgreSQL on macOS can
# abort with "postmaster became multithreaded during startup" in that case.
ENV["LANG"] = "en_US.UTF-8"
ENV["LC_ALL"] = "en_US.UTF-8"
# Use this Mac's already populated Go module cache even from a Finder shell.
# Fail with a build log instead of trying external proxies during startup.
local_go = Path.home() / "Documents/go"
if "GOPATH" not in ENV and (local_go / "pkg/mod").is_dir():
    ENV["GOPATH"] = str(local_go)
ENV["GOPROXY"] = "off"
ENV["GOTOOLCHAIN"] = "local"
ENV["PATH"] = ":".join([
    str(Path.home() / ".workbuddy/binaries/node/platforms/darwin-arm64/versions/22.23.4-6/bin"),
    str(Path.home() / ".cargo/bin"), "/opt/homebrew/bin", "/usr/local/go/bin",
    ENV.get("PATH", "/usr/bin:/bin"),
])


class StartupError(Exception):
    pass


class FullPreflightBlocked(StartupError):
    """No services have been started: Finder may safely offer login-only."""


def say(message):
    print(message, flush=True)


def tool(name):
    path = shutil.which(name, path=ENV["PATH"])
    if not path:
        raise StartupError(f"找不到 {name}，请检查本机开发环境。")
    return path


def run(args, **kwargs):
    return subprocess.run(args, env=ENV, **kwargs)


def try_launch_lock(lock):
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def launch_owner():
    """Identify the actual lock opener and verify its script, UID and mode.

    Never trust a stale PID file or signal a process just because of its name.
    Also works with launch sessions created before automatic recovery existed.
    """
    try:
        result = run(["/usr/sbin/lsof", "-t", str(STATE / "launch.lock")],
                     capture_output=True, text=True, timeout=5)
        owners = {int(value) for value in result.stdout.splitlines() if value.isdecimal()}
        owners.discard(os.getpid())
        if len(owners) != 1:
            return None
        pid = owners.pop()
        if pid <= 1:
            return None
        result = run(["/bin/ps", "-ww", "-p", str(pid), "-o", "uid=,command="],
                     capture_output=True, text=True, timeout=5)
        if result.returncode:
            return None
        uid, command = result.stdout.strip().split(None, 1)
        if int(uid) != os.getuid():
            return None
        script = str(Path(__file__).resolve())
        executable, separator, suffix = command.partition(script)
        if not separator or not executable.endswith(" ") or (suffix and not suffix.startswith(" ")):
            return None
        if not Path(executable.strip()).name.lower().startswith("python"):
            return None
        flags = shlex.split(suffix)
        mode = next((flag for flag in ("--market-only", "--dependencies-only", "--login-only", "--desktop-auto", "--native-only")
                     if flag in flags), "--full-stack")
        # Only these exact, known invocations can be stopped automatically.
        if mode in ("--market-only", "--dependencies-only") and flags != [mode]:
            mode = "--other"
        return pid, mode
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def focus_existing_desktop(owner_pid):
    """Activate only the desktop child of the verified supervisor on macOS."""
    try:
        result = run(["/bin/ps", "-ww", "-axo", "pid=,ppid=,command="],
                     capture_output=True, text=True, timeout=5)
        if result.returncode:
            return False
        for line in result.stdout.splitlines():
            columns = line.strip().split(None, 2)
            if len(columns) != 3:
                continue
            pid, parent, command = columns
            if parent != str(owner_pid) or not pid.isdecimal() or command != str(BINARY):
                continue
            js = ('ObjC.import("AppKit"); '
                  f'var app = $.NSRunningApplication.runningApplicationWithProcessIdentifier({int(pid)}); '
                  'app.activateWithOptions(3);')
            activated = run(["/usr/bin/osascript", "-l", "JavaScript", "-e", js],
                            capture_output=True, text=True, timeout=8)
            return activated.returncode == 0 and activated.stdout.strip() == "true"
    except (OSError, subprocess.SubprocessError):
        pass
    return False


def acquire_launch_lock(lock, auto=False):
    """Return False only when an existing client was activated successfully."""
    if try_launch_lock(lock):
        return True
    owner = launch_owner()
    # The previous session may have ended during the process inspection.
    if try_launch_lock(lock):
        return True
    if owner is None:
        raise StartupError("启动锁正在使用，但无法安全确认持锁进程；未停止任何进程，也未删除锁文件。")
    pid, mode = owner
    if mode not in ("--market-only", "--dependencies-only"):
        if auto and focus_existing_desktop(pid):
            say(f"[复用] 已唤起现有大树客户端（会话 PID {pid}）。")
            return False
        raise StartupError(f"已有大树会话（PID {pid}，{mode}）正在启动或运行；未重复启动或中断该会话。")
    if not auto:
        raise StartupError(f"后台仅依赖会话（PID {pid}，{mode}）占用启动锁，不存在客户端窗口；双击一键启动可自动恢复。")
    # Revalidate immediately before the signal; never force-kill or delete the lock.
    if launch_owner() != owner:
        raise StartupError("持锁会话已变化，未自动停止；请重新双击启动。")
    say(f"[自动恢复] 发现仅依赖后台会话（PID {pid}，{mode}），正在正常停止；保留数据卷。")
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    deadline = time.monotonic() + 210
    while time.monotonic() < deadline:
        if try_launch_lock(lock):
            say("[自动恢复] 旧会话已退出，启动锁已释放。")
            return True
        time.sleep(0.5)
    raise StartupError(f"旧会话 PID {pid} 未在 210 秒内正常释放启动锁；未强制结束或删除锁。")


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def request(url, ca=None):
    handlers = [urllib.request.ProxyHandler({})]
    if ca:
        handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(ca))))
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(url, timeout=2) as reply:
            return reply.status, reply.read(1024 * 1024)
    except urllib.error.HTTPError as err:
        return err.code, err.read(1024 * 1024)


def valid_cert_set(path):
    for name in ("server", "control-server", "control"):
        cert, key = path / (name + ".pem"), path / (name + ".key")
        if not cert.is_file() or not key.is_file():
            return False
        result = run([tool("openssl"), "x509", "-in", str(cert), "-noout", "-checkend", "900", "-text"],
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if result.returncode:
            return False
        # Rustls rejects a CA certificate presented as the TLS server endpoint.
        if name != "control" and b"CA:FALSE" not in result.stdout:
            return False
    return True


def select_certs(logs):
    # Prefer a previously renewed isolated debug certificate set, then the original.
    for candidate in [*sorted(STATE.glob("tls-*"), reverse=True), ORIGINAL_CERTS]:
        if candidate.is_dir() and valid_cert_set(candidate):
            return candidate
    # Renewal must not replace the account database, receipt keys, original certs,
    # or the macOS system trust store. Rebuild the debug desktop with the new CAs.
    if port_open(55441) or port_open(55443):
        raise StartupError("原 HTTPS 服务端口仍在使用且调试证书需要更换；请先正常关闭原启动会话，不能自动杀进程。")
    certs = STATE / ("tls-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    certs.mkdir(mode=0o700)
    say("[证书] 正在生成独立的本机调试 TLS 证书；不会更改系统信任或账号。")
    with (logs / "certificate.log").open("w") as log:
        for name in ("server", "control-server", "control"):
            usage = "clientAuth" if name == "control" else "serverAuth"
            cmd = [tool("openssl"), "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "30",
                   "-subj", "/CN=dashu-local-" + name, "-keyout", str(certs / (name + ".key")),
                   "-out", str(certs / (name + ".pem")), "-addext", "extendedKeyUsage=" + usage]
            if usage == "serverAuth":
                cmd += ["-addext", "basicConstraints=critical,CA:FALSE",
                        "-addext", "subjectAltName=IP:127.0.0.1"]
            if run(cmd, stdout=log, stderr=log).returncode:
                raise StartupError(f"本机 TLS 证书生成失败：{logs / 'certificate.log'}")
    if not valid_cert_set(certs):
        raise StartupError("新调试证书有效性检查失败。")
    return certs


class Supervisor:
    def __init__(self, logs):
        self.logs = logs
        self.children = []

    def spawn(self, name, args, env=ENV, cwd=ROOT):
        log_path = self.logs / (name + ".log")
        with log_path.open("w") as log:
            proc = subprocess.Popen(args, env=env, cwd=cwd, stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT)
        self.children.append((name, proc, log_path))
        return proc

    def wait_ready(self, name, probe, proc=None, timeout=25):
        end = time.monotonic() + timeout
        last = "尚未就绪"
        while time.monotonic() < end:
            if proc is not None and proc.poll() is not None:
                raise StartupError(f"{name} 已退出（{proc.returncode}），日志：{self.logs / (name + '.log')}")
            try:
                probe()
                say(f"[就绪] {name}")
                return
            except (OSError, ValueError, RuntimeError, urllib.error.URLError) as err:
                last = str(err)
                # Bounded readiness polling, not a restart loop.
                time.sleep(0.25)
        raise StartupError(f"{name} 就绪超时：{last}；日志：{self.logs / (name + '.log')}")

    def build_go(self, label, module, entry, *, output_dir=None):
        out = (output_dir or STATE) / label
        with (self.logs / (label + "-build.log")).open("w") as log:
            if run([tool("go"), "-C", str(SERVICES / module), "build", "-o", str(out), entry],
                   stdout=log, stderr=log).returncode:
                raise StartupError(f"{label} 编译失败：{self.logs / (label + '-build.log')}")
        return str(out)

    def cleanup(self):
        # Only terminate children we started, in reverse dependency order.
        for name, proc, _ in reversed(self.children):
            if proc.poll() is None:
                say(f"[停止] {name}")
                postgres = name == "postgres" or name.startswith("postgres-")
                if postgres:
                    proc.send_signal(signal.SIGINT)  # PostgreSQL fast, clean shutdown.
                else:
                    proc.terminate()
                try:
                    proc.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    # PostgreSQL should shut down cleanly; do not SIGKILL its process.
                    if postgres:
                        say("[警告] PostgreSQL 尚未退出，请查看日志；未强制杀进程。")
                        continue
                    proc.kill()
                    proc.wait(timeout=5)


def database_probe():
    args = [tool("psql"), "-X", "-w", "-v", "ON_ERROR_STOP=1", "-h", str(DB_SOCKET),
            "-p", str(DB_PORT), "-d", "identity_password_managed", "-At"]
    admin = run(args + ["-U", "identity_test", "-c", "SHOW data_directory"],
                capture_output=True, text=True, timeout=4)
    if admin.returncode or Path(admin.stdout.strip()).resolve() != DB_DIR:
        raise RuntimeError("原账号数据库尚未连接或数据目录不匹配")
    runtime = run(args + ["-U", "identity_password_runtime", "-c", "SELECT current_user"],
                  capture_output=True, text=True, timeout=4)
    if runtime.returncode or runtime.stdout.strip() != "identity_password_runtime":
        raise RuntimeError("原账号库受限运行角色不可用")


def identity_probe(certs):
    status, raw = request(IDENTITY + "/api/v1/identity/login-providers?tenant_hint=" + TENANT, certs / "server.pem")
    if status != 200:
        raise RuntimeError(f"登录发现 HTTP {status}")
    items = json.loads(raw).get("data", {}).get("items", [])
    if not any(item.get("provider") == "localaccount" and item.get("connection_id") == "platform-account"
               and item.get("login_enabled") is True for item in items):
        raise RuntimeError("登录发现未返回启用的平台账号入口")


def control_probe(certs):
    status, raw = request(CONTROL + "/api/v2/environment", certs / "control-server.pem")
    data = json.loads(raw).get("data", {})
    if status != 200 or data.get("environment_ref") != "local-managed" or data.get("issuer") != IDENTITY:
        raise RuntimeError(f"控制面环境不匹配，HTTP {status}")
    status, _ = request(CONTROL + "/api/v2/me", certs / "control-server.pem")
    if status != 401:
        raise RuntimeError(f"无会话 /me 应返回 401，实际 {status}")


def frontend_probe():
    status, body = request(FRONTEND + "/")
    if status != 200 or b'id="root"' not in body or b'/src/main.tsx' not in body:
        raise RuntimeError(f"前端首页不是大树 Vite 入口，HTTP {status}")
    status, body = request(FRONTEND + "/src/main.tsx")
    if status != 200 or b"createRoot" not in body:
        raise RuntimeError(f"前端入口模块未就绪，HTTP {status}")


def start_or_reuse(sup, name, port, probe, command, env=ENV, cwd=ROOT):
    if port_open(port):
        try:
            probe()
        except Exception as err:
            raise StartupError(f"端口 {port} 已被占用且无法验证为本项目 {name}：{err}；不会自动终止其他进程。") from err
        say(f"[复用] {name}，端口 {port} 已验证")
        return None
    proc = sup.spawn(name, command(), env, cwd)
    sup.wait_ready(name, probe, proc)
    return proc


def client_env(certs):
    return dict(ENV, ENTERPRISE_MANAGED_LOGIN="1", WB_MANAGED_PROFILE_ID="password-window-local",
                WB_MANAGED_IDENTITY_ORIGIN=IDENTITY, WB_MANAGED_IDENTITY_CONNECTION="platform-account",
                WB_MANAGED_ISSUER=IDENTITY, WB_MANAGED_CONTROL_ORIGIN=CONTROL, WB_MANAGED_TENANT=TENANT,
                WB_MANAGED_ENVIRONMENT="local-managed", WB_DEBUG_IDENTITY_CA_PEM=(certs / "server.pem").read_text(),
                WB_DEBUG_CONTROL_CA_PEM=(certs / "control-server.pem").read_text())


def compatible_binary(certs):
    if not BINARY.is_file():
        return False
    native = DESKTOP / "src-tauri"
    binary_mtime = BINARY.stat().st_mtime_ns
    inputs = [native / name for name in ("Cargo.toml", "Cargo.lock", "build.rs", "tauri.conf.json")]
    inputs.extend((native / "src").rglob("*.rs"))
    # 原生图标在编译期间嵌入，前端热更新无法替换 Dock 图标。
    icon_paths = json.loads((native / "tauri.conf.json").read_text())["bundle"]["icon"]
    icons = [native / path for path in icon_paths]
    if any(not icon.is_file() for icon in icons):
        return False
    inputs.extend(icons)
    if any(source.is_file() and source.stat().st_mtime_ns > binary_mtime for source in inputs):
        return False
    blob = BINARY.read_bytes()
    # 本机运行的是 Tauri 开发二进制，要求实际包含当前的 ICNS 数据。
    dock_icon = next((icon for icon in icons if icon.suffix == ".icns"), None)
    if dock_icon is None or dock_icon.read_bytes() not in blob:
        return False
    markers = [IDENTITY.encode(), CONTROL.encode(), b"password-window-local", TENANT.encode(),
               (certs / "server.pem").read_bytes().strip(), (certs / "control-server.pem").read_bytes().strip()]
    return all(marker in blob for marker in markers)


def check_task_model_wire():
    """运行合成模型闭环；沿用隔离交办检查，不依赖正式全栈配置。"""
    deployment = Path(__file__).resolve().parent
    command = [sys.executable, str(deployment / "test_higress_model_route.py"),
               sys.executable, str(deployment / "start-desktop.py"), "--check-task-list-wire"]
    result = subprocess.run(command, env=ENV, cwd=ROOT, stdin=subprocess.DEVNULL)
    if result.returncode:
        raise StartupError("隔离模型链路检查失败；请查看上方阶段日志")
    say("TASK_MODEL_WIRE_READY=1 | 隔离任务、结算、成果读回通过；合成供应商确认实际收到 1 次请求，非正式装配")
    return 0


def check_task_list_wire(admin_only=False, task_peer_only=False):
    """Run the platform-account wire check independently of the active desktop."""
    if sys.platform != "darwin":
        raise StartupError("此检查入口仅用于本机 Mac 隔离联调。")
    logs_root = STATE / "logs"
    logs_root.mkdir(parents=True, mode=0o700, exist_ok=True)
    kind = "task-peer" if task_peer_only else "admin" if admin_only else "task-list"
    logs = Path(tempfile.mkdtemp(prefix=f"{kind}-wire-", dir=logs_root))
    say(f"[隔离 {kind} 检查] 日志目录：{logs}")
    service = SERVICES / "access/dashu-identity"
    schema = service / "schema"
    with tempfile.TemporaryDirectory(prefix="kw-wire-", dir="/tmp") as directory:
        root = Path(directory)
        sup = Supervisor(logs)

        def checked(name, args, env=ENV):
            path = logs / (name + ".log")
            with path.open("a") as log:
                result = subprocess.run(args, env=env, stdin=subprocess.DEVNULL,
                                        stdout=log, stderr=subprocess.STDOUT, timeout=150)
            if result.returncode:
                raise StartupError(f"{name} 退出 {result.returncode}：{path}")
            return path

        def start_db(name):
            socket_dir = root / name
            socket_dir.mkdir(mode=0o700)
            data = socket_dir / "data"
            checked("initdb-" + name, [tool("initdb"), "-U", "identity_test", "-D", str(data),
                                      "-A", "trust", "--locale=en_US.UTF-8"])
            child = sup.spawn("postgres-" + name, [tool("postgres"), "-D", str(data), "-k", str(socket_dir),
                                                   "-p", "5432", "-c", "listen_addresses="])
            dsn = f"host={socket_dir} port=5432 dbname=postgres user=identity_test sslmode=disable"

            def probe():
                result = run([tool("psql"), "-X", dsn, "-c", "SELECT 1"], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, timeout=3)
                if result.returncode:
                    raise OSError("隔离 PostgreSQL 尚未可查询")

            sup.wait_ready("postgres-" + name, probe, child)
            return dsn

        def pin(name):
            der = run([tool("openssl"), "x509", "-in", str(root / (name + ".pem")), "-outform", "DER"],
                      check=True, capture_output=True, timeout=10).stdout
            return hashlib.sha256(der).hexdigest()

        try:
            admin = start_db("identity")
            governance = None if admin_only or task_peer_only else start_db("governance")
            psql = [tool("psql"), "-X", "-v", "ON_ERROR_STOP=1"]
            checked("schema", [*psql, admin, "-c", "CREATE ROLE identity_password_runtime LOGIN",
                               "-c", "CREATE DATABASE identity_password_managed"])
            admin = admin.replace("dbname=postgres", "dbname=identity_password_managed")
            candidate = schema / "candidate"
            files = sorted(schema.glob("00[1-8]_*.sql")) + [candidate / (name + ".sql") for name in (
                "008_runtime_facts", "011_task_login_origin", "012_platform_session_source",
                "013_password_login_receipt_scope", "014_password_login_rate", "015_internal_employee_directory",
                "016_internal_account_provisioning", "017_internal_account_lifecycle", "021_password_task_login_origin")]
            policy = ("INSERT INTO identity_auth.identity_auth_policy(tenant_id,password_enabled,directory_source,enrollment_mode,updated_by) "
                      "VALUES ('local-test',true,'internal','admin','wire-fixture'); "
                      "INSERT INTO identity_auth.identity_auth_policy_method(tenant_id,method,enabled) VALUES ('local-test','localaccount',true);")
            checked("schema", [*psql, admin, *(arg for f in files for arg in ("-f", str(f))), "-c", policy,
                               "-f", str(candidate / "022_password_task_admission.sql"), "-v", "password_role=identity_password_runtime",
                               "-f", str(candidate / "grant_password_runtime.sql")])
            peers = [("server", "serverAuth"), ("control", "clientAuth"), ("governance", "clientAuth")]
            if task_peer_only:
                peers.append(("task-verify", "clientAuth"))
            for name, usage in peers:
                cert = [tool("openssl"), "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
                        "-subj", f"/CN=kw-wire-{name}", "-keyout", str(root / (name + ".key")),
                        "-out", str(root / (name + ".pem")), "-addext", f"extendedKeyUsage={usage}"]
                if name == "server":
                    cert += ["-addext", "subjectAltName=IP:127.0.0.1"]
                checked("certificate", cert)
            for name in ("recovery", "fingerprint", "bff"):
                (root / name).write_bytes(os.urandom(32))
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                address = f"127.0.0.1:{listener.getsockname()[1]}"
            origin = "https://" + address
            runtime = admin.replace("user=identity_test", "user=identity_password_runtime")
            identity = dict(ENV, IDENTITY_ENVIRONMENT_REF="local-managed", IDENTITY_TENANT_ID=TENANT,
                IDENTITY_PUBLIC_ORIGIN=origin, IDENTITY_LOCAL_PASSWORD_POSTGRES_DSN=runtime,
                IDENTITY_SESSION_RECOVERY_KEY_FILE=str(root / "recovery"),
                IDENTITY_PASSWORD_FINGERPRINT_KEY_FILE=str(root / "fingerprint"), IDENTITY_TASK_BFF_KEY_FILE=str(root / "bff"),
                IDENTITY_TLS_CERT_FILE=str(root / "server.pem"), IDENTITY_TLS_KEY_FILE=str(root / "server.key"),
                IDENTITY_CONTROL_CLIENT_CA_FILE=str(root / "control.pem"), IDENTITY_CONTROL_CLIENT_CERT_SHA256=pin("control"),
                IDENTITY_GOVERNANCE_CLIENT_CA_FILE=str(root / "governance.pem"), IDENTITY_GOVERNANCE_CLIENT_CERT_SHA256=pin("governance"))
            if task_peer_only:
                identity.update(IDENTITY_TASK_VERIFY_CLIENT_CA_FILE=str(root / "task-verify.pem"),
                                IDENTITY_TASK_VERIFY_CLIENT_CERT_SHA256=pin("task-verify"))
            binary = root / "identity-api"
            checked("build", [tool("go"), "-C", str(service), "build", "-o", str(binary), "./cmd/identity-api"])
            proc = sup.spawn("identity-wire", [str(binary), "-listen", address, "-enable-local-password-login",
                             "-enable-platform-verification", "-enable-task-bff-credentials", "-enable-task-login-origins"], identity)

            def identity_ready():
                status, _ = request(origin + "/api/v1/identity/login-providers?tenant_hint=local-test", root / "server.pem")
                if status != 200:
                    raise StartupError(f"隔离身份入口返回 HTTP {status}")

            sup.wait_ready("identity-wire", identity_ready, proc)
            test_env = dict(ENV, IDENTITY_TEST_PASSWORD_PROCESS_ORIGIN=origin,
                IDENTITY_TEST_PASSWORD_PROCESS_ADMIN_DSN=admin, IDENTITY_TEST_PASSWORD_PROCESS_CERT_DIR=str(root))
            if task_peer_only:
                test_env.update(IDENTITY_TEST_PASSWORD_PROCESS_TASK_ORIGIN="1",
                                IDENTITY_TEST_PASSWORD_PROCESS_TASK_PEER="1")
                result = checked("task-peer-wire", [tool("go"), "-C", str(service), "test", "./internal/pgstore",
                                 "-run", "^TestLocalPasswordProcess$", "-count=1", "-v"], test_env)
                say(f"TASK_VERIFY_PEER_WIRE_READY=1 | 隔离 Identity 验证证书与旧证书回归通过：{result}")
                return 0
            if admin_only:
                with socket.socket() as listener:
                    listener.bind(("127.0.0.1", 0))
                    control_port = str(listener.getsockname()[1])
                control_origin = "https://127.0.0.1:" + control_port
                control_service = SERVICES / "access/dashu-control-panel"
                control_binary = root / "control-plane-api"
                checked("build", [tool("go"), "-C", str(control_service), "build", "-o", str(control_binary), "./cmd/control-plane-api"])
                control_env = dict(ENV, CONTROL_MODE="identity-pilot", CONTROL_LISTEN_PORT=control_port,
                    CONTROL_IDENTITY_ORIGIN=origin, CONTROL_IDENTITY_ENVIRONMENT_REF="local-managed", CONTROL_IDENTITY_TENANT_ID=TENANT,
                    CONTROL_IDENTITY_CA_FILE=str(root / "server.pem"), CONTROL_IDENTITY_CLIENT_CERT_FILE=str(root / "control.pem"),
                    CONTROL_IDENTITY_CLIENT_KEY_FILE=str(root / "control.key"), CONTROL_LOCAL_TLS_CERT_FILE=str(root / "server.pem"),
                    CONTROL_LOCAL_TLS_KEY_FILE=str(root / "server.key"), CONTROL_LOCAL_ADMIN_EMPLOYEE_ID="wire-admin-employee",
                    CONTROL_LOCAL_ADMIN_POLICY_REVISION="admin-wire-v1")
                control_proc = sup.spawn("control-admin-wire", [str(control_binary)], control_env)

                def admin_control_ready():
                    status, _ = request(control_origin + "/api/v2/environment", root / "server.pem")
                    if status != 200:
                        raise StartupError(f"隔离控制面返回 HTTP {status}")

                sup.wait_ready("control-admin-wire", admin_control_ready, control_proc)
                test_env.update(IDENTITY_TEST_LOCAL_ADMIN_WIRE="1", IDENTITY_TEST_PASSWORD_DESKTOP_CONTROL_ORIGIN=control_origin,
                                IDENTITY_TEST_PASSWORD_DESKTOP_CONTROL_CA=str(root / "server.pem"))
            else:
                test_env.update(IDENTITY_TEST_PASSWORD_PROCESS_TASK_ORIGIN="1", IDENTITY_TEST_PASSWORD_TASK_WIRE_DSN=governance,
                                IDENTITY_TEST_PASSWORD_TASK_LIST_WIRE="1",
                                TASK_WIRE_DESKTOP_MANIFEST=str(DESKTOP / "src-tauri" / "Cargo.toml"))
            model_wire = not admin_only and bool(os.environ.get("DASHU_TEST_HIGRESS_URL"))
            if model_wire:
                # 仅合成路由启动器提供地址和信任根；临时 Go workspace 不改变各模块依赖。
                cert = os.environ.get("DASHU_TEST_HIGRESS_CERT")
                if not cert or not Path(cert).is_file():
                    raise StartupError("缺少隔离 Higress 信任根")
                checked("model-workspace", [tool("go"), "-C", str(root), "work", "init",
                        str(SERVICES / "governance/dashu-governance"),
                        str(SERVICES / "execution/model-gateway-adapter"), str(service)])
                test_env.update(IDENTITY_TEST_PASSWORD_MODEL_WIRE="1",
                                GOWORK=str(root / "go.work"),
                                DASHU_TEST_HIGRESS_URL=os.environ["DASHU_TEST_HIGRESS_URL"],
                                DASHU_TEST_HIGRESS_CERT=cert)
            path = checked("wire", [tool("go"), "-C", str(service), "test", "-count=1", "-v", "./internal/pgstore",
                                     "-run", "^TestLocalPasswordProcess$"], test_env)
            output = path.read_text()
            if admin_only:
                if "isolated admin navigation: password employee allowed; ordinary password employee identity-only; revoked admin session denied" not in output:
                    raise StartupError(f"缺少双账号导航与撤销证据：{path}")
                say(f"ADMIN_WIRE_READY=1 | 双账号真实密码会话验证通过；未打开桌面窗口。日志：{path}")
                return 0
            if not all(marker in output for marker in ("isolated password BACKGROUND admission:", "visible: HTTP 200, task count=1",
                                                       "revoked: HTTP 200, task count=0", "list-revoked: HTTP 403/403001",
                                                       "native HTTPS task read detail passed", "native HTTPS task read visible passed",
                                                       "native HTTPS task read revoked passed",
                                                       "native HTTPS task read list-revoked passed")):
                raise StartupError(f"进程退出成功但缺少实际受理、详情、列表或撤权证据：{path}")
            if model_wire:
                if not all(marker in output for marker in ("native HTTPS task read completed passed",
                           "native HTTPS task read artifact-revoked passed", "预占 50、结算 17、余额占用 0",
                           "actual worker run command completed and stopped:",
                           "worker persisted and reopened model result bytes:",
                           "actual worker revoked config read passed")):
                    raise StartupError(f"缺少同一任务 Worker Runner、模型执行、计量或撤权证据：{path}")
                say(f"TASK_MODEL_COMPONENTS_READY=1 | Worker run 命令隔离装配完成领取、终态上报与信号退出,"
                    f"Higress 合成供应商、结算、成果文件校验与桌面原生读回通过；非正式装配。日志：{path}")
            else:
                say(f"TASK_LIST_WIRE_READY=1 | 平台密码受理、桌面原生 HTTPS 详情、授权列表与撤权验证通过；未打开桌面窗口，未验证 Worker 或成果文件。日志：{path}")
            return 0
        finally:
            sup.cleanup()


def full_mode(args):
    import full_stack

    STATE.mkdir(mode=0o700, exist_ok=True)
    logs_root = STATE / "logs"
    logs_root.mkdir(mode=0o700, exist_ok=True)
    logs = Path(tempfile.mkdtemp(prefix="full-stack-", dir=logs_root))
    with tempfile.TemporaryDirectory(prefix="compose-", dir=STATE) as staging:
        return run_full_mode(args, full_stack, logs, Path(staging))


def run_full_mode(args, full_stack, logs, staging):
    dependencies_only = args.dependencies_only or args.market_only
    scope = "市场三件套" if args.market_only else "全部第三方依赖" if args.dependencies_only else "真实全栈"
    say(f"大树{scope}启动 | 日志目录：{logs}")
    deps = full_stack.Dependencies(ROOT, STATE, ENV, logs, say)
    sup = Supervisor(logs)
    groups = ("market",) if args.market_only else tuple(full_stack.PROJECTS)
    errors = deps.preflight(groups, staging=staging)
    manifest = None
    certs = None
    if not dependencies_only:
        native_errors, manifest = full_stack.native_preflight(ROOT, STATE)
        errors.extend(native_errors)
        if manifest is None:
            errors.append("模型调用默认经 Higress 直达批准的供应商；未取得正式授权、硬额度和防重复发送证据，禁止生产放行")
        if manifest is not None:
            try:
                full_stack.validate_native(manifest, ROOT, deps.ports | {1420})
                certs = Path(manifest.get("desktop_cert_dir", ""))
                if not full_stack.within(certs, STATE) or not all((certs / n).is_file() for n in ("server.pem", "control-server.pem")):
                    raise StartupError("缺少隔离全栈桌面 TLS 信任文件，禁止复用不匹配证书")
                full_stack.check_ports({1420})
            except (RuntimeError, ValueError, KeyError, TypeError, OSError) as err:
                errors.append(str(err))
    if errors:
        (logs / "preflight.log").write_text("\n".join(errors) + "\n", encoding="utf-8")
        for error in errors:
            say(f"[阻塞] {error}")
        label = "MARKET_STACK_READY" if args.market_only else "THIRD_PARTY_READY" if dependencies_only else "FULL_STACK_READY"
        say(f"{label}=0 | 未启动或替换现有服务；全栈前置检查未通过")
        if not args.market_only:
            launcher = f'"{ROOT / "start.sh"}"'
            say(f"[可选] 仅检查市场依赖（不含 RAGFlow 或大树后端）：bash {launcher} --market-only --preflight")
            if not dependencies_only:
                say(f"[可选] 仅检查原账号登录（不打开桌面，不代表业务可用）：bash {launcher} --login-only --check")
        raise FullPreflightBlocked(f"{scope}启动前置检查未通过")
    if args.preflight:
        say("PREFLIGHT_READY=1 | 配置检查通过，尚未启动服务或验证真实业务")
        return 0
    try:
        deps.start()
        deps.check()
        ready_label = "MARKET_STACK_READY" if args.market_only else "THIRD_PARTY_READY"
        say(f"{ready_label}=1 | 本模式要求的 Compose 组件已就绪，通过容器及 HTTP 探针")
        if not dependencies_only:
            full_stack.start_native(manifest, sup, ENV, ROOT, say)
            # Enforce the real managed account/UI contract as well as per-process probes.
            identity_probe(certs)
            control_probe(certs)
            start_or_reuse(sup, "vite", 1420, frontend_probe, lambda: [tool("node"), str(DESKTOP / "node_modules/vite/bin/vite.js"),
                           "--host", "127.0.0.1", "--port", "1420", "--strictPort"], ENV, DESKTOP)
            desktop_env = client_env(certs)
            if args.rebuild or not compatible_binary(certs):
                with (logs / "desktop-build.log").open("w") as log:
                    result = subprocess.run([tool("cargo"), "build", "--locked", "--offline", "--manifest-path",
                        str(DESKTOP / "src-tauri/Cargo.toml"), "--features", "managed-login-ui"],
                        env=desktop_env, cwd=DESKTOP / "src-tauri", stdout=log, stderr=log)
                if result.returncode or not compatible_binary(certs):
                    raise StartupError(f"桌面编译或内置信任校验失败：{logs / 'desktop-build.log'}")
            say("FULL_STACK_PROCESSES_READY=1 | 已通过进程级就绪检查，不等于业务验收通过")
        say("FULL_STACK_READY=0 | 仍须真实平台账号交办、Worker、DeepSeek、结算和成果回读验收")
        if args.check:
            return 0
        desktop = None if dependencies_only else sup.spawn("desktop", [str(BINARY)], desktop_env, DESKTOP)
        while desktop is None or desktop.poll() is None:
            for name, proc, log in sup.children:
                if name != "desktop" and proc.poll() is not None:
                    raise StartupError(f"运行中 {name} 已退出（{proc.returncode}），日志：{log}")
            deps.check()
            time.sleep(5)
        if desktop.returncode:
            raise StartupError(f"桌面退出 {desktop.returncode}，日志：{logs / 'desktop.log'}")
        return 0
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError):
        say("FULL_STACK_READY=0 | 启动或运行检查失败，正在回收本轮自有进程")
        raise
    finally:
        try:
            sup.cleanup()
        finally:
            deps.stop()


def governance_peer_origin(value, reserved):
    match = re.fullmatch(r"https://127\.0\.0\.1:([1-9][0-9]{3,4})", value) if isinstance(value, str) else None
    if not match or not 1024 <= int(match[1]) <= 65535 or int(match[1]) in reserved:
        raise StartupError("Governance 对端必须是专用回环 HTTPS origin，不能使用旧登录或本服务端口")
    return value


def governance_peer_env(config, transport, state):
    required = {"schema", "tenant", "environment", "lane", "identity_origin", "authority_mode"}
    remote = config.get("authority_mode") == "remote"
    if remote:
        required.add("authority_origin")
    if (set(config) != required or type(config["schema"]) is not int or config["schema"] != 1 or
            config["authority_mode"] not in ("remote", "in-process")):
        raise StartupError("Governance 配置需提供显式范围、Identity origin 与权威模式；不接受额外参数")
    reserved = {1420, 55439, 55441, 55443, 55448, transport["LISTEN"][1]}
    identity = governance_peer_origin(config["identity_origin"], reserved)
    peers = state / "governance-peers"
    if not peers.is_dir():
        raise StartupError(f"缺少专用 Governance 对端证书目录：{peers}")
    transport["DB"]["private_dir"](peers)
    env = {"GOVERNANCE_TASK_AUTHORITY_MODE": config["authority_mode"], "GOVERNANCE_IDENTITY_ORIGIN": identity}
    for field, name in (("tenant", "TENANT_ID"), ("environment", "ENVIRONMENT_REF"), ("lane", "LANE")):
        value = config[field]
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
            raise StartupError(f"Governance 范围字段格式无效：{field}")
        env[f"GOVERNANCE_{name}"] = value
    files = {"IDENTITY_CA_FILE": "identity-ca.pem"}
    if remote:
        authority = governance_peer_origin(config["authority_origin"], reserved | {int(identity.rsplit(":", 1)[1])})
        env["GOVERNANCE_TASK_AUTHORITY_ORIGIN"] = authority
        files.update(TASK_AUTHORITY_CA_FILE="authority-ca.pem", TASK_AUTHORITY_CLIENT_CERT_FILE="authority-client.pem",
                     TASK_AUTHORITY_CLIENT_KEY_FILE="authority-client.key")
    for name, filename in files.items():
        path = peers / filename
        if not path.is_file():
            raise StartupError(f"缺少 Governance 对端挂载：{path}")
        transport["DB"]["private_file"](path)
        env[f"GOVERNANCE_{name}"] = str(path)
    try:
        ssl.create_default_context(cafile=env["GOVERNANCE_IDENTITY_CA_FILE"])
        if remote:
            context = ssl.create_default_context(cafile=env["GOVERNANCE_TASK_AUTHORITY_CA_FILE"])
            context.load_cert_chain(env["GOVERNANCE_TASK_AUTHORITY_CLIENT_CERT_FILE"],
                                    env["GOVERNANCE_TASK_AUTHORITY_CLIENT_KEY_FILE"])
    except ssl.SSLError:
        raise StartupError("治理对端 CA 或远程客户端证书/私钥无效") from None
    return env


def governance_pg_bin(major):
    found = shutil.which("postgres", path=ENV["PATH"])
    candidates = [Path(prefix) / f"postgresql@{major}/bin" for prefix in ("/opt/homebrew/opt", "/usr/local/opt")]
    if found:
        candidates.append(Path(found).parent)
    for path in candidates:
        if all((path / name).is_file() for name in ("postgres", "psql")):
            version = run([path / "postgres", "--version"], capture_output=True, text=True, timeout=4)
            if version.returncode == 0 and re.search(rf"\b{re.escape(major)}(?:\.|beta|rc|\s|$)", version.stdout):
                return path
    raise StartupError(f"缺少专用实例对应的 PostgreSQL {major} 工具")


def governance_preflight(transport):
    transport["DB"]["private_dir"](STATE)
    db = transport["DB"]
    path = STATE / "governance-runtime.json"
    if not path.is_file() and not path.is_symlink():
        raise StartupError(f"缺少正式 Governance 运行配置：{path}；需提供治理范围、独立 Identity 对端、"
                           "真实远程 Task Authority 或已注册的进程内事实提供方")
    transport_config = transport["prepare"](STATE, check_only=True)
    config = json.loads(db["private_file"](path))
    if not isinstance(config, dict):
        raise StartupError("Governance 运行配置必须为 JSON 对象")
    env = governance_peer_env(config, transport, STATE)
    bundle = json.loads(db["private_file"](transport_config))
    major = db["private_file"](STATE / "gdb/data/PG_VERSION").strip()
    if not re.fullmatch(r"[0-9]{1,3}", major):
        raise StartupError("专用 PostgreSQL 版本号无效")
    cluster = db["Cluster"](governance_pg_bin(major), STATE / "gdb")
    options = cluster.assert_stopped()
    tool("go")
    if not Path("/usr/sbin/lsof").is_file():
        raise StartupError("缺少监听进程归属检查工具 lsof")
    return bundle, dict(ENV, **bundle["governance_env"], **env), cluster, options


def governance_owned_listener(proc, address):
    port = address.rsplit(":", 1)[1]
    result = run(["/usr/sbin/lsof", "-a", "-nP", "-p", str(proc.pid), f"-iTCP:{port}", "-sTCP:LISTEN", "-Fp"],
                 capture_output=True, text=True, timeout=4)
    # lsof 的字段输出仍可能包含 f（描述符），只用 p 行判断监听者。
    owners = {line for line in result.stdout.splitlines() if line.startswith("p")}
    if proc.poll() is not None or result.returncode or owners != {f"p{proc.pid}"}:
        raise StartupError("Governance 监听端口尚未确认归属本轮进程")


def run_governance(args, sup, bundle, env, cluster, pg_options):
    import full_stack

    pg = sup.spawn("postgres-governance", [cluster.bin / "postgres", "-D", cluster.data, *pg_options], ENV, ROOT)

    def database_ready():
        pid_file = cluster.data / "postmaster.pid"
        if pid_file.read_text().partition("\n")[0] != str(pg.pid):
            raise StartupError("专用 PostgreSQL PID 不属于本轮进程")
        if cluster.psql("postgres", "SELECT current_user;") != cluster.owner:
            raise StartupError("专用 PostgreSQL 无法完成认证查询")

    sup.wait_ready("postgres-governance", database_ready, pg)
    args_go = ["-pilot", "-addr", bundle["listen"]]
    binary = sup.build_go("governance-api", full_stack.MODULES["governance-api"], "./cmd/governance-api",
                          output_dir=sup.logs)
    full_stack.check_governance_assembly(binary, args_go, env, ROOT, sup.logs)
    full_stack.check_ports({int(bundle["listen"].rsplit(":", 1)[1])})
    proc = sup.spawn("governance-api", [binary, *args_go], env, ROOT)
    control = bundle["control_env"]
    probe = {"url": control["CONTROL_GOVERNANCE_ORIGIN"] + "/healthz", "status": 204,
             "ca_file": control["CONTROL_GOVERNANCE_CA_FILE"], "cert_file": control["CONTROL_GOVERNANCE_CLIENT_CERT_FILE"],
             "key_file": control["CONTROL_GOVERNANCE_CLIENT_KEY_FILE"]}

    def health():
        governance_owned_listener(proc, bundle["listen"])
        full_stack.http_probe(probe)
        governance_owned_listener(proc, bundle["listen"])

    sup.wait_ready("governance-api", health, proc)
    say("GOVERNANCE_LOCAL_PROCESS_READY=1 | 正式装配与本轮进程 mTLS 健康检查通过，不代表业务验收")
    if args.check:
        return 0
    while True:
        for name, child, log in sup.children:
            if child.poll() is not None:
                raise StartupError(f"运行中 {name} 已退出（{child.returncode}），日志：{log}")
        time.sleep(0.5)


def governance_mode(args):
    transport = runpy.run_path(str(Path(__file__).with_name("governance-local-transport.py")))
    db = transport["DB"]
    db["private_dir"](STATE)
    log_root = STATE / "logs"
    db["private_dir"](log_root)
    logs = Path(tempfile.mkdtemp(prefix="governance-only-", dir=log_root))
    say(f"大树 Governance 单服务 | 日志目录：{logs}")
    try:
        if args.preflight:
            governance_preflight(transport)
            say("GOVERNANCE_LOCAL_PREFLIGHT_READY=1 | 配置检查通过，未启动服务或验证真实对端")
            return 0
        # 与治理数据库初始化互斥，但不占用桌面启动锁。
        if not (STATE / "gdb").is_dir():
            raise StartupError("缺少已初始化的 Governance 专用数据库目录")
        db["private_dir"](STATE / "gdb")
        with os.fdopen(os.open(STATE / "gdb/init.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+") as lock:
            if not try_launch_lock(lock):
                raise StartupError("Governance 专用数据库正在初始化或已由另一单服务会话使用")
            settings = governance_preflight(transport)
            sup = Supervisor(logs)
            try:
                return run_governance(args, sup, *settings)
            finally:
                sup.cleanup()
    except (db["InitError"], RuntimeError, StartupError, OSError, ValueError, subprocess.SubprocessError) as err:
        detail = str(err) if isinstance(err, (db["InitError"], RuntimeError, StartupError)) else type(err).__name__
        (logs / "failure.log").write_text(detail + "\n")
        say(f"GOVERNANCE_LOCAL_PROCESS_READY=0 | {detail}")
        raise StartupError(f"Governance 单服务未就绪；日志：{logs}") from None


def native_mode(args):
    """Validate and run native backends without taking ownership of Compose or the desktop."""
    import full_stack

    logs = Path(tempfile.mkdtemp(prefix="native-backends-", dir=STATE / "logs"))
    say(f"大树原生后端 | 不启动 Compose 或桌面 | 日志目录：{logs}")
    errors, manifest = full_stack.native_preflight(ROOT, STATE)
    if manifest is not None:
        try:
            full_stack.validate_native(manifest, ROOT, {1420})
        except (RuntimeError, ValueError, KeyError, TypeError, OSError) as err:
            errors.append(str(err))
    if errors:
        (logs / "preflight.log").write_text("\n".join(errors) + "\n", encoding="utf-8")
        for error in errors:
            say(f"[阻塞] {error}")
        raise StartupError(f"原生后端前置检查未通过；未启动或替换任何服务。日志：{logs / 'preflight.log'}")
    if args.preflight:
        say("NATIVE_PREFLIGHT_READY=1 | 配置检查通过，未启动服务或验证上游依赖")
        return 0
    sup = Supervisor(logs)
    try:
        full_stack.start_native(manifest, sup, ENV, ROOT, say)
        say("NATIVE_PROCESSES_READY=1 | 原生进程通过就绪探针，不代表全栈业务验收")
        if args.check:
            return 0
        while True:
            for name, proc, log in sup.children:
                if proc.poll() is not None:
                    raise StartupError(f"运行中 {name} 已退出（{proc.returncode}），日志：{log}")
            time.sleep(0.5)
    finally:
        sup.cleanup()


def main():
    parser = argparse.ArgumentParser(description="大树 Mac 一键启动（默认真实全栈，显式 --login-only 保留旧登录试点）")
    parser.add_argument("--check", action="store_true", help="启动并检查就绪，随后正常停止；不打开桌面窗口")
    parser.add_argument("--rebuild", action="store_true", help="强制重新编译原生客户端")
    wire = parser.add_mutually_exclusive_group()
    wire.add_argument("--desktop-auto", action="store_true", help="显式安全恢复仅依赖会话后尝试真实全栈；不回退到仅登录")
    wire.add_argument("--login-only", action="store_true", help="仅启动原平台账号登录，不代表真实业务可用")
    wire.add_argument("--dependencies-only", action="store_true", help="仅启动 HiMarket/Higress/Nacos/RAGFlow 隔离依赖")
    wire.add_argument("--market-only", action="store_true", help="仅启动市场三件套及其基础依赖，不启动 RAGFlow 或大树后端")
    wire.add_argument("--native-only", action="store_true", help="仅启动已装配的原生后端；不启动 Compose、Vite 或桌面")
    wire.add_argument("--governance-only", action="store_true", help="仅启动 Governance 与其专用 PostgreSQL")
    parser.add_argument("--preflight", action="store_true", help="仅检查选定模式的前置，不启动服务")
    wire.add_argument("--check-task-list-wire", action="store_true", help="不打开桌面，独立复测平台账号交办受理、授权列表和撤权")
    wire.add_argument("--check-task-model-wire", action="store_true", help="生成隔离测试数据，验证后台任务、Higress、结算和桌面原生读回")
    wire.add_argument("--check-admin-wire", action="store_true", help="不打开桌面，用隔离密码会话验证管理员导航")
    wire.add_argument("--check-task-peer-wire", action="store_true", help="仅隔离复测 Identity 任务验证证书")
    args = parser.parse_args()
    os.umask(0o077)
    if args.desktop_auto and (args.preflight or args.check or args.rebuild):
        parser.error("自动桌面入口不与 --preflight、--check 或 --rebuild 组合；请显式选择模式")
    isolated_wire = (args.check_task_list_wire or args.check_admin_wire or
                     args.check_task_model_wire or args.check_task_peer_wire)
    if args.preflight and (args.login_only or isolated_wire):
        parser.error("当前模式不支持 --preflight")
    if args.governance_only:
        if args.rebuild or (args.preflight and args.check):
            parser.error("Governance 单服务不支持 --rebuild，--preflight 与 --check 不可同时使用")
        return governance_mode(args)
    if isolated_wire:
        if args.rebuild or args.check:
            parser.error("隔离验收不与 --check 或 --rebuild 组合")
        if args.check_task_model_wire:
            return check_task_model_wire()
        return check_task_list_wire(admin_only=args.check_admin_wire, task_peer_only=args.check_task_peer_wire)
    if args.preflight:
        if args.check or args.rebuild:
            parser.error("--preflight 不与 --check 或 --rebuild 组合")
        if args.native_only:
            (STATE / "logs").mkdir(mode=0o700, parents=True, exist_ok=True)
            return native_mode(args)
        return full_mode(args)
    if (args.dependencies_only or args.market_only or args.native_only) and args.rebuild:
        parser.error("仅后端或依赖模式不编译桌面客户端")
    STATE.mkdir(mode=0o700, exist_ok=True)
    log_root = STATE / "logs"
    log_root.mkdir(mode=0o700, exist_ok=True)
    with (STATE / "launch.lock").open("a") as lock:
        if not acquire_launch_lock(lock, auto=args.desktop_auto):
            return 0
        if args.native_only:
            return native_mode(args)
        if not args.login_only:
            return full_mode(args)
        logs = log_root / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        logs.mkdir(mode=0o700)
        say(f"大树本机启动 | 日志目录：{logs}")
        sup = Supervisor(logs)
        try:
            if sys.platform != "darwin":
                raise StartupError("此启动脚本仅用于原 Mac 受管桌面试点。")
            for path in (DB_DIR / "PG_VERSION", ORIGINAL_CERTS / "recovery", ORIGINAL_CERTS / "fingerprint", DESKTOP / "node_modules/vite/bin/vite.js"):
                if not path.is_file():
                    raise StartupError(f"原环境文件缺失：{path}；不会新建账号库、重置密码或改用演示模式。")
            for name in ("postgres", "pg_ctl", "psql", "openssl", "go", "node"):
                tool(name)
            certs = select_certs(logs)
            # The original database is only accessible via its private Unix socket.
            status = run([tool("pg_ctl"), "-D", str(DB_DIR), "status"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if status.returncode == 0:
                sup.wait_ready("原 PostgreSQL（复用）", database_probe)
            else:
                pg = sup.spawn("postgres", [tool("postgres"), "-D", str(DB_DIR), "-k", str(DB_SOCKET),
                                           "-p", str(DB_PORT), "-c", "listen_addresses="])
                sup.wait_ready("postgres", database_probe, pg)
            pin = hashlib.sha256(run([tool("openssl"), "x509", "-in", str(certs / "control.pem"), "-outform", "DER"],
                                     capture_output=True, check=True).stdout).hexdigest()
            dsn = f"host={DB_SOCKET} port={DB_PORT} dbname=identity_password_managed user=identity_password_runtime sslmode=disable"
            identity_env = dict(ENV, IDENTITY_ENVIRONMENT_REF="local-managed", IDENTITY_TENANT_ID=TENANT,
                IDENTITY_PUBLIC_ORIGIN=IDENTITY, IDENTITY_LOCAL_PASSWORD_POSTGRES_DSN=dsn,
                IDENTITY_SESSION_RECOVERY_KEY_FILE=str(ORIGINAL_CERTS / "recovery"),
                IDENTITY_PASSWORD_FINGERPRINT_KEY_FILE=str(ORIGINAL_CERTS / "fingerprint"),
                IDENTITY_TLS_CERT_FILE=str(certs / "server.pem"), IDENTITY_TLS_KEY_FILE=str(certs / "server.key"),
                IDENTITY_CONTROL_CLIENT_CA_FILE=str(certs / "control.pem"), IDENTITY_CONTROL_CLIENT_CERT_SHA256=pin)
            start_or_reuse(sup, "identity-api", 55441, lambda: identity_probe(certs), lambda: [
                sup.build_go("identity-api", "access/dashu-identity", "./cmd/identity-api"),
                "-listen", "127.0.0.1:55441", "-enable-local-password-login", "-enable-platform-verification"], identity_env)
            control_env = dict(ENV, CONTROL_MODE="identity-pilot", CONTROL_LISTEN_PORT="55443",
                CONTROL_IDENTITY_ORIGIN=IDENTITY, CONTROL_IDENTITY_ENVIRONMENT_REF="local-managed", CONTROL_IDENTITY_TENANT_ID=TENANT,
                CONTROL_IDENTITY_CA_FILE=str(certs / "server.pem"), CONTROL_IDENTITY_CLIENT_CERT_FILE=str(certs / "control.pem"),
                CONTROL_IDENTITY_CLIENT_KEY_FILE=str(certs / "control.key"), CONTROL_LOCAL_TLS_CERT_FILE=str(certs / "control-server.pem"),
                CONTROL_LOCAL_TLS_KEY_FILE=str(certs / "control-server.key"))
            # Pass only the explicit local navigation assignment to the control process.
            for name in ("CONTROL_LOCAL_ADMIN_EMPLOYEE_ID", "CONTROL_LOCAL_ADMIN_POLICY_REVISION"):
                if name in os.environ:
                    control_env[name] = os.environ[name]
            start_or_reuse(sup, "control-plane-api", 55443, lambda: control_probe(certs), lambda: [
                sup.build_go("control-plane-api", "access/dashu-control-panel", "./cmd/control-plane-api")], control_env)
            start_or_reuse(sup, "vite", 1420, frontend_probe, lambda: [tool("node"), str(DESKTOP / "node_modules/vite/bin/vite.js"),
                           "--host", "127.0.0.1", "--port", "1420", "--strictPort"], ENV, DESKTOP)
            desktop_env = client_env(certs)
            if args.rebuild or not compatible_binary(certs):
                say("[编译] 正在构建使用当前本机 TLS 信任的 Mac 客户端（首次或证书更新时较慢）")
                with (logs / "desktop-build.log").open("w") as log:
                    result = subprocess.run([tool("cargo"), "build", "--locked", "--offline", "--manifest-path",
                         str(DESKTOP / "src-tauri/Cargo.toml"), "--features", "managed-login-ui"],
                         env=desktop_env, cwd=DESKTOP / "src-tauri", stdout=log, stderr=log)
                if result.returncode or not compatible_binary(certs):
                    raise StartupError(f"Mac 客户端编译或内置信任校验失败：{logs / 'desktop-build.log'}")
            say("FULL_STACK_READY=0 | 显式仅登录模式，不尝试启动未装配的业务服务")
            # Recheck immediately before opening the WebView; no white-screen success.
            frontend_probe()
            identity_probe(certs)
            control_probe(certs)
            say("DESKTOP_LOGIN_READY=1 | 前端、原账号库、身份服务、控制面均已验证。")
            if args.check:
                say("[检查完成] 未打开客户端窗口。")
                return 0
            say("[启动] 正在打开大树客户端。请保持此终端窗口开启；关闭客户端或 Ctrl+C 将停止本次启动的服务。")
            desktop = sup.spawn("desktop", [str(BINARY)], desktop_env, DESKTOP)
            while desktop.poll() is None:
                for name, proc, log in sup.children:
                    if name in {"postgres", "identity-api", "control-plane-api", "vite"} and proc.poll() is not None:
                        raise StartupError(f"运行中 {name} 已退出（{proc.returncode}），日志：{log}")
                time.sleep(0.5)
            if desktop.returncode:
                raise StartupError(f"桌面进程退出 {desktop.returncode}，日志：{logs / 'desktop.log'}")
            return 0
        finally:
            sup.cleanup()


if __name__ == "__main__":
    def interrupt(_signum, _frame):
        raise KeyboardInterrupt

    for signum in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, interrupt)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        say("[停止] 本次启动已结束。")
        sys.exit(130)
    except (StartupError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        say(f"[启动失败] {exc}")
        sys.exit(1)
