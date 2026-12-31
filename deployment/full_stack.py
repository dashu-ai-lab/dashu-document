"""Strict local dependency orchestration; never substitute a fixture for a service."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import stat
import subprocess
import time
import urllib.request
from urllib.parse import urlsplit


# The upstream Compose files use global container names, default secrets, public
# ports and some latest images. Do not launch those unmodified files.
PROJECTS = {
    "market": ("dashu-market-local", {
        "mysql", "nacos", "redis-stack-server", "higress", "sandbox-shared",
        "himarket-server", "himarket-admin", "himarket-frontend",
    }, {
        "nacos": (8080, "/v3/console/health/readiness"),
        "higress": (8080, "/"),
        "himarket-server": (8080, "/admins/need-init"),
        "himarket-admin": (8000, "/api/v1/admins/need-init"),
        "himarket-frontend": (8000, "/api/v1/admins/need-init"),
    }),
    "knowledge": ("dashu-knowledge-local", {
        "mysql", "es01", "minio", "kvrocks", "nats", "ragflow-cpu",
    }, {"ragflow-cpu": (80, "/api/v1/system/healthz")}),
}
# Actual deployed service entrypoints, in dependency order. Higress is in the
# market Compose profile; the model gateway adapter is not a service and is not
# part of the default direct model route.
NATIVE = ("postgres", "identity-api", "governance-api", "workflow-definition",
          "workflow-engine", "harness-worker", "control-plane-api")
MODULES = {
    "identity-api": "access/dashu-identity",
    "governance-api": "governance/dashu-governance",
    "workflow-definition": "execution/dashu-workflow-definition",
    "workflow-engine": "execution/dashu-workflow-engine",
    "harness-worker": "execution/dashu-harness-worker",
    "control-plane-api": "access/dashu-control-panel",
}


class FullStackError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise FullStackError(message)


def private_json(path):
    require(path.is_file() and not path.is_symlink(), f"缺少已批准的本机配置：{path}")
    mode = path.stat()
    require(mode.st_uid == os.getuid() and not stat.S_IMODE(mode.st_mode) & 0o077,
            f"本机配置须归当前用户所有且权限为 600：{path}")
    try:
        value = json.loads(path.read_text())
    except (ValueError, OSError):
        raise FullStackError(f"配置不是可读取的 JSON：{path}") from None
    require(isinstance(value, dict), f"配置须为 JSON 对象：{path}")
    return value


def within(path, base):
    return Path(path).is_absolute() and Path(path).resolve().is_relative_to(base.resolve())


def docker_command(env):
    docker = shutil.which("docker", path=env["PATH"])
    require(docker, "Docker CLI 未安装")
    # Resolve the current context explicitly. Do not use inherited DOCKER_HOST
    # or a remote context, and do not change the user's default context.
    try:
        ctx = subprocess.run([docker, "context", "show"], env=env, capture_output=True,
                             text=True, check=True, timeout=10).stdout.strip()
        raw = subprocess.run([docker, "context", "inspect", ctx], env=env, capture_output=True,
                             text=True, check=True, timeout=10).stdout
        endpoint = json.loads(raw)[0]["Endpoints"]["docker"]["Host"]
        require(endpoint.startswith("unix://"), "Docker context 不是本机 Unix socket，拒绝部署到远端")
        base = [docker, "--context", ctx]
        subprocess.run([*base, "info", "--format", "{{.ServerVersion}}"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=15)
        subprocess.run([*base, "compose", "version"], env=env, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=True, timeout=10)
    except (subprocess.SubprocessError, KeyError, ValueError, OSError):
        raise FullStackError("本机 Docker 引擎或 Compose 不可用；请先安装并启动本机容器环境") from None
    return base


def validate_compose(data, kind, state, sources):
    project, required, checks = PROJECTS[kind]
    services = data.get("services", {})
    require(not any(data.get(k) for k in ("include", "secrets", "configs")),
            f"{kind} 必须是已经解析并审核的独立 Compose 文件")
    require(required <= services.keys(), f"{kind} 缺少服务：{', '.join(sorted(required - services.keys()))}")
    require(data.get("name", project) == project, f"{kind} Compose 项目名不匹配")
    for group in ("networks", "volumes"):
        for spec in (data.get(group) or {}).values():
            spec = spec or {}
            require(not spec.get("external") and not spec.get("driver_opts"),
                    f"{kind} 不得挂载外部网络/卷或自定义宿主卷")
            require(not spec.get("name") or spec["name"].startswith(project + "_"),
                    f"{kind} 网络/卷名称必须属于本项目")
    ports, probes = set(), []
    credentials = {
        "market": {"mysql": ("MYSQL_ROOT_PASSWORD", "MYSQL_PASSWORD"),
                   "nacos": ("MYSQL_SERVICE_PASSWORD", "NACOS_AUTH_TOKEN", "NACOS_AUTH_IDENTITY_VALUE"),
                   "himarket-server": ("DB_PASSWORD", "JWT_SECRET")},
        "knowledge": {"mysql": ("MYSQL_ROOT_PASSWORD",), "es01": ("ELASTIC_PASSWORD",),
                      "minio": ("MINIO_ROOT_PASSWORD",), "kvrocks": ("REDIS_PASSWORD",)},
    }
    for name, spec in services.items():
        settings = spec.get("environment") or {}
        require(isinstance(settings, dict), f"{kind}/{name} environment 必须为已解析对象")
        for key in credentials[kind].get(name, ()):
            value = settings.get(key)
            require(isinstance(value, str) and len(value) >= 16 and not value.startswith(("${", "himarket_")) and
                    value not in ("infini_rag_flow", "VGhpc0lzTXlDdXN0b21TZWNyZXRLZXkwMTIzNDU2Nzg="),
                    f"{kind}/{name} 的 {key} 未配置独立非默认凭据")
        if name == "nacos" and kind == "market":
            require(str(settings.get("NACOS_AUTH_ENABLE", "")).lower() == "true" and
                    str(settings.get("NACOS_AUTH_ALLOW_ANONYMOUS_AI_ENABLED", "")).lower() == "false",
                    "Nacos 必须启用鉴权并关闭匿名 AI 入口")
        image = spec.get("image", "")
        require(re.fullmatch(r"[^\s@]+@sha256:[0-9a-f]{64}", image) and ":latest@" not in image,
                f"{kind}/{name} 必须使用已审核的镜像摘要，禁止 latest")
        require(not any(spec.get(k) for k in ("build", "container_name", "privileged", "network_mode",
                                                 "pid", "ipc", "devices", "cap_add", "volumes_from",
                                                 "profiles", "env_file", "configs", "secrets", "extends")),
                f"{kind}/{name} 存在未隔离或未解析的 Compose 配置")
        require(spec.get("restart", "no") == "no", f"{kind}/{name} 禁止自动重启脱离启动器监管")
        require(spec.get("pull_policy", "missing") in ("missing", "never"),
                f"{kind}/{name} 不得强制拉取镜像")
        for mount in spec.get("volumes", []):
            require(isinstance(mount, dict), f"{kind}/{name} 卷须使用已解析的 long syntax")
            if mount.get("type") == "bind":
                src = mount.get("source", "")
                require(within(src, state) or (within(src, sources) and mount.get("read_only") is True),
                        f"{kind}/{name} bind mount 超出隔离目录")
            else:
                require(mount.get("type") in ("volume", "tmpfs"), f"{kind}/{name} 未批准的挂载类型")
        for port in spec.get("ports", []):
            require(isinstance(port, dict) and port.get("host_ip") == "127.0.0.1",
                    f"{kind}/{name} 端口只能绑定 127.0.0.1")
            published = str(port.get("published", ""))
            require(published.isdecimal() and 1024 <= int(published) <= 65535,
                    f"{kind}/{name} 端口须显式指定非特权固定端口")
            require(int(published) not in ports, f"{kind} 重复端口 {published}")
            ports.add(int(published))
            if name in checks and int(port.get("target", 0)) == checks[name][0]:
                probes.append((name, int(published), checks[name][1]))
        if name in checks:
            require(any(p[0] == name for p in probes), f"{kind}/{name} 未发布健康检查入口")
    return ports, probes


@dataclass
class ComposePlan:
    project: str
    path: Path
    probes: list
    services: dict
    containers: dict
    missing_images: tuple

    @property
    def inactive(self):
        return sorted(name for name in self.services if self.containers.get(name, (None, None))[1] != "running")


class Dependencies:
    def __init__(self, root, state, env, logs, say):
        self.root, self.state, self.env, self.logs, self.say = root, state, env, logs, say
        self.config_dir = state / "third-party"
        self.sources = root / "dashu-ai-services/third-party"
        self.base, self.plans, self.owned = None, [], []
        self.ports = set()

    def preflight(self, groups=tuple(PROJECTS), staging=None):
        errors, used = [], set()
        self.plans = []
        try:
            self.base = docker_command(self.env)
        except FullStackError as err:
            errors.append(str(err))
        for kind in groups:
            project = PROJECTS[kind][0]
            path = self.config_dir / (kind + ".compose.json")
            try:
                data = private_json(path)
                ports, probes = validate_compose(data, kind, self.config_dir, self.sources)
                require(not used & ports, f"{kind} 与其他组件端口冲突：{sorted(used & ports)}")
                used.update(ports)
                if staging is not None:
                    path = staging / path.name
                    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
                        json.dump(data, file)
                self.plans.append((project, path, probes))
            except (FullStackError, TypeError, ValueError, AttributeError, OSError) as err:
                errors.append(str(err))
        self.ports = used
        if errors:
            return errors
        effective, self.ports, ports_to_bind = [], set(), set()
        for project, path, _ in self.plans:
            try:
                plan, ports = self.plan(project, path)
                require(not self.ports & ports, f"{project} 与其他组件的实际端口冲突")
                self.ports.update(ports)
                ports_to_bind.update(int(p["published"]) for name in plan.inactive
                                     for p in plan.services[name].get("ports", []))
                effective.append(plan)
            except FullStackError as err:
                errors.append(str(err))
            except (subprocess.SubprocessError, OSError, ValueError, TypeError, AttributeError, KeyError):
                errors.append(f"{project} Compose 校验失败；未启动或接管")
        self.plans = effective
        # 60 GiB 是全依赖镜像下载保护线，不阻拦已有容器或缓存镜像的复用。
        if "knowledge" in groups and any(plan.missing_images for plan in effective):
            free = shutil.disk_usage(self.state).free
            minimum = 60 * 1024**3
            if free < minimum:
                errors.append(f"运行目录所在卷可用 {free / 1024**3:.2f} GiB，低于首次镜像下载保护线 60 GiB"
                              f"（尚差 {(minimum - free) / 1024**3:.2f} GiB；RAGFlow 单独建议 50 GB）")
        try:
            check_ports(ports_to_bind)
        except FullStackError as err:
            errors.append(str(err))
        return errors

    def capture(self, cmd, timeout=15):
        return subprocess.run(cmd, env=self.env, capture_output=True, text=True, check=True, timeout=timeout).stdout

    def plan(self, project, path):
        cmd = self.compose(project, path)
        actual = json.loads(self.capture([*cmd, "config", "--format", "json"], timeout=30))
        kind = next(k for k, v in PROJECTS.items() if v[0] == project)
        ports, probes = validate_compose(actual, kind, self.config_dir, self.sources)
        services = actual["services"]
        containers = self.existing_containers(project, cmd, services)
        missing = tuple(name for name, spec in sorted(services.items())
                        if name not in containers and self.needs_pull(project, name, spec))
        return ComposePlan(project, path, probes, services, containers, missing), ports

    def existing_containers(self, project, cmd, services):
        ids = self.capture([*cmd, "ps", "-a", "-q", "--orphans=true"]).split()
        if not ids:
            return {}
        hashes = dict(line.split() for line in self.capture([*cmd, "config", "--hash", "*"], timeout=30).splitlines())
        fmt = "[{{json .Id}},{{json .Config.Labels}},{{json .State.Status}}]"
        rows = self.capture([*self.base, "container", "inspect", "--format", fmt, *ids]).splitlines()
        require(len(rows) == len(ids), f"{project} 容器清单已变化；未启动或接管")
        found = {}
        for row in rows:
            ident, labels, status = json.loads(row)
            prefix = "com.docker.compose."
            name = labels.get(prefix + "service")
            require(name in services and name not in found and labels.get(prefix + "project") == project and
                    labels.get(prefix + "project.working_dir") == str(self.config_dir) and
                    labels.get(prefix + "oneoff", "").lower() == "false" and
                    name in hashes and labels.get(prefix + "config-hash") == hashes[name] and
                    status in ("running", "created", "exited"),
                    f"{project} 有容器来源、配置或状态不匹配；未启动或重建")
            found[name] = (ident, status)
        return found

    def needs_pull(self, project, name, spec):
        cmd = [*self.base, "image", "inspect", "--format", "{{.Id}}"]
        if spec.get("platform"):
            cmd.extend(["--platform", spec["platform"]])
        try:
            self.capture([*cmd, spec["image"]])
            return False
        except subprocess.CalledProcessError as err:
            require("no such image" in (err.stderr or "").lower(), f"{project}/{name} 无法确认本机镜像")
        require(spec.get("pull_policy") != "never", f"{project}/{name} 缺少本机镜像，且配置禁止拉取")
        return True

    def compose(self, project, path):
        return [*self.base, "compose", "--env-file", os.devnull, "--project-name", project,
                "--project-directory", str(self.config_dir), "-f", str(path)]

    def start(self):
        for plan in self.plans:
            cmd = self.compose(plan.project, plan.path)
            if plan.inactive:
                self.start_inactive(plan, cmd)
            else:
                self.assert_unchanged(plan, cmd)
                self.say(f"[复用运行中依赖] {plan.project}；不重启、不拉取镜像")
            for name, port, path_suffix in plan.probes:
                wait_http(name, {"url": f"http://127.0.0.1:{port}{path_suffix}"}, self.say, timeout=90)

    def assert_unchanged(self, plan, cmd):
        try:
            current = self.existing_containers(plan.project, cmd, plan.services)
        except (subprocess.SubprocessError, OSError, ValueError, TypeError, AttributeError, KeyError):
            raise FullStackError(f"{plan.project} 无法重新确认容器状态；未启动或接管") from None
        require(current == plan.containers, f"{plan.project} 容器在预检后发生变化；请重新启动")

    def start_inactive(self, plan, cmd):
        self.assert_unchanged(plan, cmd)
        log_path = self.logs / (plan.project + ".log")
        try:
            with log_path.open("w") as log:
                if plan.missing_images:
                    self.say(f"[仅拉取缺失镜像] {plan.project}：{', '.join(plan.missing_images)}")
                    subprocess.run([*cmd, "pull", "--policy", "missing", *plan.missing_images], env=self.env,
                                   stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                   timeout=1800, check=True)
                    self.assert_unchanged(plan, cmd)
                if set(plan.services) == plan.containers.keys():
                    self.say(f"[恢复已停止容器] {plan.project}；不重建、不拉取镜像")
                    action = ["start", "--wait", "--wait-timeout", "300", *plan.inactive]
                else:
                    self.say(f"[启动依赖] {plan.project}；保留既有容器，只创建缺失容器")
                    action = ["up", "-d", "--wait", "--wait-timeout", "300",
                              "--pull", "never", "--no-build", "--no-recreate"]
                self.owned.append((plan.project, plan.path, plan.inactive))
                subprocess.run([*cmd, *action], env=self.env, stdin=subprocess.DEVNULL,
                               stdout=log, stderr=subprocess.STDOUT, timeout=360, check=True)
        except (subprocess.SubprocessError, OSError):
            raise FullStackError(f"{plan.project} 启动失败，日志：{log_path}") from None

    def check(self):
        for plan in self.plans:
            cmd = self.compose(plan.project, plan.path)
            rows = decode_ps(self.capture([*cmd, "ps", "--format", "json"]))
            healthy = {row.get("Service") for row in rows if row.get("State") == "running" and
                       row.get("Health", "") in ("", "healthy")}
            require(plan.services.keys() <= healthy,
                    f"{plan.project} 有容器退出或不健康：{sorted(plan.services.keys() - healthy)}")

    def stop(self):
        for project, path, services in reversed(self.owned):
            # 只停止本轮启动的服务；保留容器、镜像和卷，原先运行的服务不受影响。
            with (self.logs / (project + "-stop.log")).open("w") as log:
                try:
                    subprocess.run([*self.compose(project, path), "stop", "--timeout", "25", *services],
                                   env=self.env, stdout=log, stderr=subprocess.STDOUT, timeout=90, check=True)
                except (subprocess.SubprocessError, OSError):
                    self.say(f"[警告] {project} 停止失败或异常，请检查日志；保留容器和数据卷")
        self.owned.clear()


def decode_ps(raw):
    try:
        value = json.loads(raw)
        return value if isinstance(value, list) else [value]
    except ValueError:
        return [json.loads(line) for line in raw.splitlines() if line.strip()]


def check_ports(ports):
    for port in ports:
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                raise FullStackError(f"端口 {port} 已占用；不会终止现有进程") from None


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_probe(probe):
    url = urlsplit(probe.get("url", ""))
    require(url.scheme in ("http", "https") and url.hostname == "127.0.0.1" and url.port and
            not url.username and not url.password and not url.fragment,
            "就绪检查必须是显式回环 HTTP(S) 地址")
    require(not url.query, "就绪检查 URL 不得包含查询凭据")
    if url.scheme == "https":
        require(probe.get("ca_file") and Path(probe["ca_file"]).is_file(), "HTTPS 就绪检查缺少 CA")
    require(probe.get("status", 200) in (200, 204), "就绪检查只接受 HTTP 200/204")
    require(bool(probe.get("cert_file")) == bool(probe.get("key_file")), "mTLS 探针需成对配置证书及密钥")
    return url.port


def http_probe(probe):
    validate_probe(probe)
    handlers = [urllib.request.ProxyHandler({}), NoRedirect()]
    if urlsplit(probe["url"]).scheme == "https":
        ctx = ssl.create_default_context(cafile=probe["ca_file"])
        if probe.get("cert_file"):
            ctx.load_cert_chain(probe["cert_file"], probe["key_file"])
        handlers.append(urllib.request.HTTPSHandler(context=ctx))
    with urllib.request.build_opener(*handlers).open(probe["url"], timeout=3) as response:
        require(response.status == probe.get("status", 200), f"HTTP {response.status}")
        if probe.get("body_contains"):
            require(probe["body_contains"].encode() in response.read(1024 * 1024), "就绪响应不符合契约")


def wait_http(name, probe, say, proc=None, timeout=60):
    end = time.monotonic() + timeout
    last = "未收到响应"
    while time.monotonic() < end:
        if proc is not None and proc.poll() is not None:
            raise FullStackError(f"{name} 进程已退出（{proc.returncode}）")
        try:
            http_probe(probe)
            say(f"[就绪] {name} HTTP {probe.get('status', 200)}")
            return
        except (OSError, ValueError, RuntimeError) as err:
            last = f"HTTP {getattr(err, 'code', '?')} / {type(err).__name__}"
            time.sleep(0.5)
    raise FullStackError(f"{name} 就绪超时：{last}")


def native_preflight(root, state):
    """Check the current checkout and approved deployment assembly independently."""
    errors = []
    path = state / "full-stack.json"
    try:
        manifest = private_json(path)
    except FullStackError as err:
        errors.append(str(err))
        manifest = None
    services = root / "dashu-ai-services"
    for name, module in MODULES.items():
        command = services / module / "cmd" / name
        if not any(command.glob("*.go")):
            errors.append(f"{name} 缺少真实 cmd 入口：{command}")
    if manifest is None:
        errors.extend(("Governance：配置真实远程 Task Authority，或部署进程内事实拥有者；两种模式均需独立持久库和 mTLS",
                       "Harness Worker：默认二进制未注册受治理运行时；待接入执行读侧、受治理 SDK/网关和可信成果存储",
                       "Workflow Engine：默认二进制未注册权威适配器；需要接入认证、派发、取消、恢复、执行来源与结果权威"))
    return errors, manifest


def validate_native(manifest, root, reserved_ports=()):
    """Validate the approved configuration before starting containers or processes."""
    specs = manifest.get("services", {})
    require(set(specs) == set(NATIVE), "full-stack.json services 必须包含全部正式进程且无额外命令")
    ports = set()
    for name in NATIVE:
        spec = specs[name]
        ready = spec.get("ready", {})
        if name == "postgres":
            # Real PostgreSQL readiness is an authenticated SELECT, not a TCP ping.
            require(ready.get("kind") == "postgres" and ready.get("database") and ready.get("user") and
                    Path(ready.get("socket", "")).is_absolute() and isinstance(ready.get("port"), int) and
                    1024 <= ready["port"] <= 65535, "postgres 需要独立 Unix socket 和受限角色查询")
        else:
            port = validate_probe(ready)
            require(port not in ports, f"{name} 就绪端口冲突")
            ports.add(port)
        require(isinstance(spec.get("args", []), list) and all(isinstance(x, str) for x in spec.get("args", [])),
                f"{name} args 非法")
        require(isinstance(spec.get("env", {}), dict) and all(isinstance(v, str) for v in spec.get("env", {}).values()),
                f"{name} env 非法")
        args = spec.get("args", [])
        arg_names = {arg.lstrip("-").partition("=")[0] for arg in args}
        require(not arg_names & {"local", "task-list-pilot", "check-config", "check-pilot"},
                f"{name} 不能用夹具、列表试点或配置检查代替正式运行")
        settings = spec.get("env", {})
        if name == "postgres":
            require(len(args) == 8 and args[0] == "-D" and args[2] == "-k" and args[4] == "-p" and
                    args[6:] == ["-c", "listen_addresses="] and args[3] == ready.get("socket") and
                    args[5] == str(ready.get("port")), "postgres 必须只监听指定独立 Unix socket")
            data = Path(args[1])
            require(within(data, root / ".dashu-local-runtime/full-db") and (data / "PG_VERSION").is_file(),
                    "全栈 PostgreSQL 必须是已经初始化的隔离库")
            sock = Path(ready["socket"]) / f".s.PGSQL.{ready['port']}"
            require(not sock.exists() and not Path(str(sock) + ".lock").exists(),
                    "全栈 PostgreSQL socket 已占用或残留，不接管既有数据库")
        if name == "control-plane-api":
            require(settings.get("CONTROL_MODE") == "task-bff-pilot", "必须启用实际交办 BFF，禁止演示/仅登录模式")
        if name == "governance-api":
            require("-pilot" in args, "Governance 必须启用真实权威装配模式")
        if name == "identity-api":
            require({"-enable-local-password-login", "-enable-platform-verification",
                     "-enable-task-bff-credentials", "-enable-task-login-origins"} <= set(args),
                    "Identity 必须启用真实平台密码、查证、交办来源和 BFF 凭据")
        if name == "workflow-engine":
            probe_url = urlsplit(ready["url"])
            require(probe_url.path == "/readyz" and ready.get("status", 200) == 200
                    and settings.get("DASHU_WORKFLOW_LISTEN") == f"127.0.0.1:{port}",
                    "Workflow Engine 必须探测自身监听的 /readyz（HTTP 200），不能用 /healthz 代替")
            if settings.get("DASHU_WORKFLOW_TLS_CLIENT_CA"):
                require(probe_url.scheme == "https" and ready.get("cert_file") and ready.get("key_file"),
                        "Workflow Engine mTLS 就绪探针必须使用 HTTPS 并配置客户端证书及密钥")
        if name == "harness-worker":
            require(args == ["run"], "Worker 必须运行实际受治理运行时")
            validate_worker_ready(ready, settings, port)
    require(not ports & set(reserved_ports), f"原生服务与依赖/前端端口冲突：{sorted(ports & set(reserved_ports))}")
    check_ports(ports)
    return specs


def validate_worker_ready(probe, settings, port):
    address = f"127.0.0.1:{port}"
    require(1024 <= port <= 65535 and probe == {"url": f"http://{address}/readyz", "status": 204}
            and settings.get("HARNESS_WORKER_READY_ADDR") == address,
            "Worker 必须配置与自身监听地址一致的回环 GET /readyz 探针（HTTP 204）")


def check_governance_assembly(binary, args, env, root, logs):
    """Use the same executable and settings as the listener, without binding it."""
    log_path = logs / "governance-api-assembly.log"
    try:
        with log_path.open("wb") as log:
            result = subprocess.run([binary, "-check-pilot", *args], env=env, cwd=root,
                                    stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, timeout=30)
    except subprocess.TimeoutExpired:
        raise FullStackError(f"Governance 正式装配检查超时；日志：{log_path}") from None
    except OSError:
        raise FullStackError(f"Governance 正式装配检查无法执行；日志：{log_path}") from None
    require(result.returncode == 0,
            f"Governance 正式装配检查失败（退出码 {result.returncode}）；日志：{log_path}")
    with log_path.open("rb") as log:
        ready = any(line.startswith(b"GOVERNANCE_PILOT_ASSEMBLY_READY=1 | ") for line in log)
    require(ready, f"Governance 未返回正式装配凭据；日志：{log_path}")


def start_native(manifest, sup, env, root, say):
    """Launch explicitly approved native builds, without any pilot/demo fallback."""
    specs = validate_native(manifest, root)
    for name in NATIVE:
        spec = specs[name]
        if name == "postgres":
            binary = shutil.which("postgres", path=env["PATH"])
            require(binary, "缺少 postgres")
            # The full deployment has its own data directory. Do not migrate or
            # overwrite the original password pilot database in this launcher.
            args = spec.get("args", [])
            require("-D" in args and args.index("-D") + 1 < len(args), "postgres 必须指定独立数据目录")
            data = Path(args[args.index("-D") + 1])
            require(within(data, root / ".dashu-local-runtime/full-db") and (data / "PG_VERSION").is_file(),
                    "全栈 PostgreSQL 必须是已经初始化的隔离库")
        else:
            binary = sup.build_go(name, MODULES[name], "./cmd/" + name)
        args = spec.get("args", [])
        effective_env = dict(env, **spec.get("env", {}))
        if name == "governance-api":
            check_governance_assembly(binary, args, effective_env, root, sup.logs)
            say("[装配通过] Governance；待正式监听和就绪探针")
        proc = sup.spawn(name, [binary, *args], effective_env, root)
        if name == "postgres":
            ready = spec["ready"]
            psql = shutil.which("psql", path=env["PATH"])
            require(psql, "缺少 psql")
            def probe():
                result = subprocess.run([psql, "-X", "-w", "-h", ready["socket"], "-p", str(ready["port"]),
                                         "-U", ready["user"], "-d", ready["database"], "-Atc",
                                         "SELECT current_user"],
                                        env=dict(env, **spec.get("env", {})), capture_output=True, text=True, timeout=4)
                require(result.returncode == 0 and result.stdout.strip() == ready["user"],
                        "隔离数据库受限角色不可查询")
            sup.wait_ready(name, probe, proc)
        else:
            wait_http(name, spec["ready"], say, proc)
