"""Foreground supervisor and HTTP acceptance checks for isolated local fixtures."""

import hashlib
import http.client
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode


HOST = "127.0.0.1"
# deployment/ is inside dashu-ai-document, adjacent to dashu-ai-services.
ROOT = Path(__file__).resolve().parents[2] / "dashu-ai-services"
SERVICES = (
    ("control-plane-api", "access", 8081, "CONTROL_LISTEN_PORT"),
    ("identity-api", "access", 8083, "LOCAL_IDENTITY_PORT"),
    ("governance-api", "governance", 8092, "LOCAL_GOVERNANCE_PORT"),
    ("harness-worker", "execution", None, None),
)
REPOSITORIES = {
    "control-plane-api": "dashu-control-panel",
    "identity-api": "dashu-identity",
    "governance-api": "dashu-governance",
    "harness-worker": "dashu-harness-worker",
}
ROLES = ("owner", "reviewer", "publisher", "employee", "employee_2", "reviewer_2")


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def port_for(default, variable):
    value = os.environ.get(variable, str(default))
    require(value.isascii() and value.isdecimal() and 1024 <= int(value) <= 65535,
            f"{variable} must be a loopback TCP port in 1024–65535")
    return int(value)


def request(port, method, path, expected, headers=None, payload=None, code=None):
    # http.client connects directly: no proxy, redirect or automatic request replay.
    conn = http.client.HTTPConnection(HOST, port, timeout=2)
    try:
        conn.request(method, path, payload, headers or {})
        response = conn.getresponse()
        raw = response.read()
        require(response.status == expected,
                f"{method} {path}: expected HTTP {expected}, got {response.status}")
        if expected == 204:
            require(not raw, f"{method} {path}: HTTP 204 must have no body")
        data = None
        if code is not None or path.startswith("/api/v2/"):
            body = json.loads(raw)
            expected_code = code if code is not None else 0
            require(body.get("code") == expected_code and {"data", "message"} <= body.keys(),
                    f"{method} {path}: unexpected response envelope (code={body.get('code')})")
            data = body["data"]
            if expected >= 400:
                require(data is None, f"{method} {path}: error data must be null")
        return data, response.headers
    finally:
        conn.close()


class Stack:
    def __init__(self, directory):
        self.directory = directory
        self.procs = {}
        self.ports = {name: port_for(port, var) for name, _, port, var in SERVICES if var}
        require(len(set(self.ports.values())) == len(self.ports), "loopback ports must differ")
        require("CONTROL_DATABASE_URL" not in os.environ, "remove CONTROL_DATABASE_URL before deploying")
        self.env = dict(os.environ)
        self.env.update(CONTROL_MODE="local-target", CONTROL_MOCK_UNKNOWN_RECEIPT="true",
                        CONTROL_LISTEN_PORT=str(self.ports["control-plane-api"]))
        self.env.pop("CONTROL_DIFY_STUDIO_URL", None)
        self.tokens = {}
        for role in ROLES:
            variable = f"CONTROL_{role.upper()}_TOKEN"
            token = os.environ.get(variable) or secrets.token_hex(32)
            require(len(token) >= 24 and all(33 <= ord(ch) <= 126 for ch in token),
                    f"{variable} must contain at least 24 visible ASCII characters")
            self.tokens[role] = self.env[variable] = token
        require(len(set(self.tokens.values())) == len(ROLES), "development tokens must differ")

    def check_ports(self):
        for name, port in self.ports.items():
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                try:
                    sock.bind((HOST, port))
                except OSError as exc:
                    raise RuntimeError(f"{name}: {HOST}:{port} unavailable; no existing process was stopped") from exc

    def build(self):
        for name, area, _, _ in SERVICES:
            print(f"[build] {name}", flush=True)
            with (self.directory / f"{name}.build.log").open("wb") as log:
                result = subprocess.run(["go", "build", "-o", str(self.directory / name), f"./cmd/{name}"],
                                        cwd=ROOT / area / REPOSITORIES[name], stdout=log, stderr=subprocess.STDOUT,
                                        check=False)
            require(result.returncode == 0, f"{name} build failed; see its build log")

    def start(self):
        self.check_ports()
        self.build()
        self.check_ports()
        for name, _, _, _ in SERVICES[:3]:
            port = self.ports[name]
            args, probe = {
                "control-plane-api": ([], ("/healthz", 200, 0)),
                "identity-api": (["-listen", f"{HOST}:{port}"], ("/api/v1/identity/login-providers", 200, 0)),
                "governance-api": (["-local", "-addr", f"{HOST}:{port}"], ("/healthz", 204, None)),
            }[name]
            env = self.env if name == "control-plane-api" else {
                k: v for k, v in os.environ.items() if not k.startswith(("CONTROL_", "IDENTITY_"))
            }
            with (self.directory / f"{name}.log").open("wb") as log:
                self.procs[name] = subprocess.Popen([str(self.directory / name), *args], env=env,
                                                    stdout=log, stderr=subprocess.STDOUT)
            path, status, code = probe
            deadline = time.monotonic() + 10
            while True:
                self.check_processes()
                try:
                    data, _ = request(port, "GET", path, status, code=code)
                    if name == "control-plane-api":
                        require(data == {"status": "ok", "mode": "local-target"}, "unexpected Control mode")
                    if name == "identity-api":
                        require(data == {"items": [], "next_cursor": None}, "unexpected Identity providers")
                    break
                except (OSError, http.client.HTTPException):
                    require(time.monotonic() < deadline, f"{name} startup probe timed out")
                    time.sleep(0.15)
            self.check_processes()
            print(f"[probe] {name} http://{HOST}:{port}{path} → {status}", flush=True)

    def check_processes(self):
        for name, proc in self.procs.items():
            status = proc.poll()
            require(status is None, f"{name} exited ({status}); see its runtime log")

    def stop(self):
        for proc in reversed(tuple(self.procs.values())):
            if proc.poll() is None:
                proc.terminate()
        for proc in self.procs.values():
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if self.procs:
            print("[stop] all child API processes exited", flush=True)

    def verify_closed_paths(self):
        identity = self.ports["identity-api"]
        governance = self.ports["governance-api"]
        request(identity, "POST", "/internal/v1/identity/runtime-delegations", 503, payload=b"{}", code=503002)
        request(governance, "GET", "/readyz", 503)
        request(governance, "POST", "/internal/v1/tasks", 404, payload=b"{}")
        with (self.directory / "harness-worker.log").open("wb") as log:
            result = subprocess.run([str(self.directory / "harness-worker"), "run"], env={},
                                    stdout=log, stderr=subprocess.STDOUT, timeout=3, check=False)
        require(result.returncode == 1 and "run disabled:" in (self.directory / "harness-worker.log").read_text(),
                "worker did not fail closed as expected")
        print("[boundary] Identity delegation 503; Governance readiness 503 / task route 404; Worker run closed",
              flush=True)


class Fixture:
    def __init__(self, stack):
        self.port = stack.ports["control-plane-api"]
        self.tokens = stack.tokens
        self.prefix = secrets.token_hex(8)

    def call(self, method, path, expected=200, role="employee", key=None, body=None, headers=None, code=None):
        request_headers = {"Authorization": f"Bearer {self.tokens[role]}", "X-Request-ID": secrets.token_hex(16)}
        if key:
            request_headers["Idempotency-Key"] = f"local-smoke-{self.prefix}-{key}"
        payload = None
        if body is not None:
            request_headers["Content-Type"] = "application/json"
            payload = json.dumps(body, ensure_ascii=False).encode()
        request_headers.update(headers or {})
        return request(self.port, method, f"/api/v2{path}", expected, request_headers, payload, code)

    def task(self):
        def ref(identifier, version):
            raw = json.dumps([identifier, version], separators=(",", ":")).encode()
            return {"id": identifier, "version_id": version, "digest": "sha256:" + hashlib.sha256(raw).hexdigest()}

        def submit(instruction, key):
            inp = {"kind": "OPEN_TASK", "project_ref": "demo-project", "instruction": instruction,
                   "material_refs": [ref("demo-material", "demo-material-v1")], "execution_mode": "LOCAL",
                   "runtime_config_ref": ref("demo-model-config", "demo-model-v1"), "runtime_resources": []}
            preview, _ = self.call("POST", "/task-drafts/preview", body={"input": inp})
            body = {"submission": {"input": inp, "preview_digest": preview["preview_digest"]}}
            receipt, head = self.call("POST", "/tasks", 202, key=key, body=body)
            location = f"/api/v2/task-operations/{receipt['operation_id']}"
            require(head.get("Location") == location and receipt["task_id"] != receipt["operation_id"],
                    "invalid acceptance receipt")
            return receipt, location, body

        receipt, location, body = submit("本地冒烟：模拟任务执行", "submit")
        replay, replay_head = self.call("POST", "/tasks", 202, key="submit", body=body)
        require(replay == receipt and replay_head.get("Location") == location, "original receipt was not replayed")
        self.call("POST", "/tasks", 409, key="new-submit", body=body, code=409001)
        path = f"/tasks/{receipt['task_id']}"
        self.call("GET", path, 404, role="employee_2", code=404001)
        task, _ = self.call("GET", path)
        claim, _ = self.call("POST", f"{path}/claims", 201, key="claim", body={"attempt_id": task["attempt_id"]})
        claim_path = f"{path}/claims/{claim['claim_id']}"
        epoch = {"epoch": claim["epoch"]}
        self.call("POST", f"{claim_path}/renewals", key="renew", body=epoch)
        for i, kind in enumerate(("STARTED", "PROGRESS"), 1):
            event = {**epoch, "event_id": f"smoke-event-{i}", "sequence": i, "type": kind, "summary": kind}
            self.call("POST", f"{claim_path}/events", key=f"event-{i}", body={"event": event})
        page, _ = self.call("GET", f"{path}/events?limit=1")
        query = urlencode({"cursor": page["next_cursor"]})
        next_page, _ = self.call("GET", f"{path}/events?{query}")
        require([e["type"] for e in page["items"] + next_page["items"]] == ["STARTED", "PROGRESS"],
                "wrong event order or pagination")
        self.call("POST", f"{claim_path}/results", key="result",
                  body={**epoch, "outcome": "SUCCEEDED", "artifact_refs": []})
        for readback in (path, location[len("/api/v2"):]):
            record, _ = self.call("GET", readback)
            require(record["status"] == "SUCCEEDED", "task or operation did not reflect completion")
        cancelled, cancel_location, _ = submit("本地冒烟：取消未领取任务", "submit-cancel")
        result, _ = self.call("POST", f"/tasks/{cancelled['task_id']}/cancellations", key="cancel",
                              body={"reason": "冒烟取消"})
        operation, _ = self.call("GET", cancel_location[len("/api/v2"):])
        require(result["status"] == operation["status"] == "CANCELLED", "cancellation readback failed")
        print("[fixture] task: preview → acceptance/replay → claim/renew → events → result; cancellation verified",
              flush=True)

    def approve(self, approval, key):
        path = f"/approvals/{approval['id']}"
        _, head = self.call("GET", path, role="reviewer")
        decision = {"action": "APPROVE", "object_version": approval["object_version"],
                    "input_digest": approval["input_digest"], "reason": "本地冒烟批准"}
        _, approved = self.call("POST", f"{path}/decisions", role="reviewer", key=key, body=decision,
                                headers={"If-Match": head["ETag"]})
        return path, decision, approved

    def resource(self):
        path = "/resources/demo-resource"
        _, head = self.call("GET", path, role="owner")
        before = {"If-Governance-Revision": head["X-Governance-Revision"]}
        patch = {"name": "本机冒烟资源"}
        _, head = self.call("PATCH", path, role="owner", key="edit", body=patch, headers=before)
        revision = {"If-Governance-Revision": head["X-Governance-Revision"]}
        require(revision != before, "resource revision did not advance")
        self.call("PATCH", path, 412, role="owner", key="edit-stale", body=patch, headers=before, code=412001)
        approval, _ = self.call("POST", f"{path}/transfers", 201, role="owner", key="transfer", headers=revision,
                                body={"new_owner_ref": "demo-employee", "reason": "本机移交"})
        decision_path, decision, head = self.approve(approval, "approve-transfer")
        self.call("POST", f"{decision_path}/decisions", 409, role="reviewer_2", key="approve-again", body=decision,
                  headers={"If-Match": head["ETag"]}, code=409001)
        result, _ = self.call("POST", f"{path}/transfer-fulfillments", role="owner", key="fulfill", headers=revision,
                              body={"approval_id": approval["id"], "input_digest": approval["input_digest"]})
        require(result["owner_ref"] == "demo-employee", "resource owner was not transferred")
        print("[fixture] resources: revision conflict, one-reviewer approval, second decision denied, transfer readback",
              flush=True)

    def publication(self):
        def owner(path, status, key, body):
            return self.call("POST", path, status, role="owner", key=key, body=body)[0]

        binding = owner("/delivery-bindings", 201, "binding",
                        {"resource_id": "demo-resource", "environment_ref": "test", "lane_key": "default"})
        path = f"/delivery-bindings/{binding['id']}"
        target = {"target_ref": "demo-target", "connection_id": "demo-connection", "required": True}
        version = owner(f"{path}/versions", 201, "version", {"config": {"targets": [target]}})
        plan_input = {"action": "DISABLE", "resource_version_id": "demo-resource-v1",
                      "binding_version_id": version["id"], "evidence_refs": [], "reason": "模拟停用"}
        plan = owner(f"{path}/plans/preview", 200, None, {"input": plan_input})
        submission = {k: plan[k] for k in ("input", "input_digest", "expected_generation", "preview_digest")}
        approval = owner(f"{path}/submissions", 201, "plan-submit", {"submission": submission})
        self.approve(approval, "approve-plan")
        pub = {k: plan_input[k] for k in ("action", "resource_version_id", "binding_version_id")}
        pub.update(approval_id=approval["id"], input_digest=plan["input_digest"],
                   expected_generation=plan["expected_generation"])
        # The fixture intentionally loses the target receipt, so never claim publication succeeded.
        _, head = self.call("POST", f"{path}/operations", 503, role="publisher", key="publish",
                            body={"publication": pub}, code=503003)
        operation = head.get("X-Operation-ID")
        _, head = self.call("POST", f"{path}/operations", 503, role="publisher", key="publish",
                            body={"publication": pub}, code=503003)
        require(operation and operation == head.get("X-Operation-ID"), "original publication operation was not reused")
        self.call("POST", f"{path}/operations", 409, role="publisher", key="publish-new",
                  body={"publication": pub}, code=409001)
        record, _ = self.call("GET", f"/operations/{operation}", role="publisher")
        require(record["status"] == "RECONCILING", "unknown publication should remain RECONCILING")
        print("[fixture] publication: approved plan, unknown target receipt, original operation remains RECONCILING",
              flush=True)


def main():
    if sys.argv[1:] not in (["up"], ["smoke"]):
        return 2
    missing = [ROOT / group / REPOSITORIES[name] / "go.mod" for name, group, _, _ in SERVICES
               if not (ROOT / group / REPOSITORIES[name] / "go.mod").is_file()]
    if missing:
        for module in missing:
            print(f"Missing service module: {module}", file=sys.stderr)
        return 2
    os.umask(0o077)
    directory = Path(tempfile.mkdtemp(prefix="dashu-ai-local-")).resolve()
    print(f"[logs] {directory}", flush=True)
    stack = None

    def stop_on_signal(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop_on_signal)
    try:
        stack = Stack(directory)
        stack.start()
        stack.verify_closed_paths()
        if sys.argv[1] == "smoke":
            fixture = Fixture(stack)
            fixture.task()
            fixture.publication()
            fixture.resource()
            return 0
        print("[up] isolated local APIs running; Ctrl+C stops them. No real task execution.", flush=True)
        while True:
            stack.check_processes()
            time.sleep(1)
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError, subprocess.SubprocessError, http.client.HTTPException, ValueError, KeyError) as exc:
        print(f"[failed] {exc}; logs: {directory}", file=sys.stderr, flush=True)
        return 1
    finally:
        if stack is not None:
            stack.stop()


if __name__ == "__main__":
    sys.exit(main())
