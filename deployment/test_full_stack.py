import copy
import importlib.util
import json
import os
from pathlib import Path
import runpy
import socket
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlencode

import full_stack as stack

_launcher_spec = importlib.util.spec_from_file_location("start_desktop", Path(__file__).with_name("start-desktop.py"))
launcher = importlib.util.module_from_spec(_launcher_spec)
_launcher_spec.loader.exec_module(launcher)


@unittest.skipUnless(os.getenv("DASHU_TEST_GOV_PG_BIN"), "未启用治理发布身份 PostgreSQL 集成测试")
class GovernanceMaterialEnrollmentTests(unittest.TestCase):
    def test_scoped_material_source(self):
        module = runpy.run_path(str(Path(__file__).with_name("governance-local-db.py")))
        with tempfile.TemporaryDirectory(prefix="kw-gov-", dir="/tmp") as directory:
            cluster = module["Cluster"](Path(os.environ["DASHU_TEST_GOV_PG_BIN"]), Path(directory))
            cluster.start()
            try:
                self.check_material_source(cluster, module["InitError"])
            finally:
                cluster.stop()

    def test_real_assembly_failure_stops_only_its_postgres(self):
        module = runpy.run_path(str(Path(__file__).with_name("governance-local-db.py")))
        with tempfile.TemporaryDirectory(prefix="kw-gov-launch-", dir="/tmp") as directory:
            state = Path(directory)
            cluster = module["Cluster"](Path(os.environ["DASHU_TEST_GOV_PG_BIN"]), state)
            cluster.start()
            cluster.stop()
            sup = launcher.Supervisor(state)
            try:
                with self.assertRaisesRegex(stack.FullStackError, "正式装配检查失败"):
                    launcher.run_governance(Mock(check=True), sup, {"listen": "127.0.0.1:19092"},
                                            dict(launcher.ENV, GOVERNANCE_TASK_AUTHORITY_MODE="in-process"),
                                            cluster, cluster.assert_stopped())
                self.assertEqual([name for name, _, _ in sup.children], ["postgres-governance"])
                self.assertIn("in-process task authority has no deployed fact owners",
                              (state / "governance-api-assembly.log").read_text())
            finally:
                sup.cleanup()
            self.assertFalse((cluster.data / "postmaster.pid").exists())
            self.assertTrue((cluster.data / "PG_VERSION").is_file())

    def check_material_source(self, cluster, error):
        db = "gov_material"
        cluster.provision("material")
        # 正式初始化会先关闭运行角色到默认库的 PUBLIC 连接权限。
        cluster.psql("postgres", "REVOKE CONNECT ON DATABASE postgres, template1 FROM PUBLIC;")
        scope = ("fixture-tenant", "local", "main", "fixture-owner")
        role = cluster.enroll_material_source(scope)
        self.assertEqual(cluster.enroll_material_source(scope), role)
        self.assertEqual(cluster.psql(db, "SELECT count(*) FROM task_material.access_facts;"), "0")
        password = (cluster.state / f"{role}.password").read_text().strip()
        reader = (cluster.state / "material.password").read_text().strip()
        prefix = "SET control_plane.tenant_id='fixture-tenant';\n"
        insert = """
INSERT INTO task_material.access_facts
 (tenant,environment,employee,lane,project_ref,material_id,version_id,digest,source_ref,expires_at)
VALUES ('fixture-tenant','local','fixture-employee','main','','fixture-material','v1',
        'sha256:' || repeat('0',64),'fixture-owner',now()+interval '1 hour');
"""
        with self.assertRaises(error):
            cluster.psql(db, prefix + insert, user=db, password=reader)
        cluster.psql(db, prefix + insert, user=role, password=password)
        for original in ("fixture-tenant", "local", "main", "fixture-owner"):
            with self.subTest(outside=original), self.assertRaises(error):
                # 同时切换租户上下文，确保测试的不是仅有基础租户策略。
                sql = (prefix + insert).replace(f"'{original}'", "'outside'")
                cluster.psql(db, sql, user=role, password=password)
        visible = prefix + "SELECT count(*) FROM task_material.access_facts WHERE withdrawn_at IS NULL;"
        self.assertEqual(cluster.psql(db, visible, user=db, password=reader), "1")
        withdraw = prefix + "UPDATE task_material.access_facts SET withdrawn_at=statement_timestamp();"
        other = cluster.enroll_material_source((*scope[:3], "other-owner"))
        other_password = (cluster.state / f"{other}.password").read_text().strip()
        self.assertNotEqual(role, other)
        cluster.psql(db, withdraw, user=other, password=other_password)
        self.assertEqual(cluster.psql(db, visible, user=db, password=reader), "1")
        cluster.psql(db, withdraw, user=role, password=password)
        self.assertEqual(cluster.psql(db, visible, user=db, password=reader), "0")
        self.assertEqual(cluster.psql(db, "SELECT count(*) FROM task_material.access_facts;"), "1")
        for sql in (withdraw, prefix + "UPDATE task_material.access_facts SET version_id='v2';",
                    prefix + "DELETE FROM task_material.access_facts;"):
            with self.subTest(sql=sql), self.assertRaises(error):
                cluster.psql(db, sql, user=role, password=password)
        cluster.psql(db, f"GRANT SELECT (employee) ON task_material.access_facts TO {role};")
        with self.assertRaisesRegex(error, "列权限"):
            cluster.enroll_material_source(scope)


@unittest.skipUnless(os.getenv("DASHU_TEST_GOV_PG_BIN"), "未启用执行上界发布身份 PostgreSQL 集成测试")
class GovernanceBoundsEnrollmentTests(unittest.TestCase):
    def test_scoped_bounds_publisher(self):
        module = runpy.run_path(str(Path(__file__).with_name("governance-local-db.py")))
        with tempfile.TemporaryDirectory(prefix="kw-bounds-", dir="/tmp") as directory:
            cluster = module["Cluster"](Path(os.environ["DASHU_TEST_GOV_PG_BIN"]), Path(directory))
            cluster.start()
            try:
                self.check_bounds_publisher(cluster, module["InitError"])
            finally:
                cluster.stop()

    def check_bounds_publisher(self, cluster, error):
        db = "gov_bounds"
        cluster.provision("bounds")
        cluster.psql("postgres", "REVOKE CONNECT ON DATABASE postgres, template1 FROM PUBLIC;")
        scope = ("fixture-tenant", "local", "main", "sha256:" + "a" * 64)
        other = (*scope[:3], "sha256:" + "b" * 64)
        with self.assertRaisesRegex(error, "配置摘要格式"):
            cluster.enroll_bounds_publisher((*scope[:3], "wrong"))
        role = cluster.enroll_bounds_publisher(scope)
        other_role = cluster.enroll_bounds_publisher(other)
        self.assertNotEqual(role, other_role)
        self.assertEqual(cluster.enroll_bounds_publisher(scope), role)
        password = (cluster.state / f"{role}.password").read_text().strip()
        reader = (cluster.state / "bounds.password").read_text().strip()
        keys = ":'tenant',:'env',:'lane',:'profile'"
        publish = f"SELECT execution_caps.publish_bounds({keys},0,clock_timestamp(), '[{{}}]'::jsonb);"
        revoke = f"SELECT execution_caps.revoke_bounds({keys});"
        live = "SELECT count(*) FROM execution_caps.attestations WHERE revoked_at IS NULL;"
        state = f"SELECT * FROM execution_caps.publication_state({keys});"

        def as_publisher(sql, values=scope):
            return cluster.psql(db, sql, user=role, password=password, variables=tuple(
                f"{k}={v}" for k, v in zip(("tenant", "env", "lane", "profile"), values)))

        self.assertEqual(cluster.psql(db, live, user=db, password=reader), "0")
        self.assertEqual(as_publisher(state), "0|f")
        self.assertEqual(as_publisher(state, other), "")
        for sql, values in ((publish, other), (revoke, other), (live, scope)):
            with self.subTest(sql=sql), self.assertRaises(error):
                as_publisher(sql, values)
        with self.assertRaises(error):
            cluster.psql(db, f"SELECT execution_caps.revoke_bounds('fixture-tenant','local','main','{scope[3]}');",
                         user=db, password=reader)
        self.assertEqual(as_publisher(publish), "1")
        self.assertEqual(cluster.psql(db, live, user=db, password=reader), "1")
        self.assertEqual(as_publisher(revoke), "2")
        self.assertEqual(cluster.enroll_bounds_publisher(scope), role)
        self.assertEqual(as_publisher(state), "2|t")
        self.assertEqual(cluster.psql(db, live, user=db, password=reader), "0")
        with self.assertRaises(error):
            as_publisher(publish.replace(",0,", ",2,"))
        cluster.psql(db, f"GRANT UPDATE (blocked) ON execution_caps.publication_heads TO {role};")
        with self.assertRaisesRegex(error, "权限发生变化"):
            cluster.enroll_bounds_publisher(scope)


class GovernanceLocalTransportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.runtime = Path(temp.name)
        module = runpy.run_path(str(Path(__file__).with_name("governance-local-transport.py")))
        self.prepare = module["prepare"]
        self.error = module["InitError"]
        self.db = self.runtime / "gdb"
        self.db.mkdir(mode=0o700)
        legacy = self.runtime / "legacy-login"
        legacy.write_text("old-settings")
        self.legacy = legacy
        query = urlencode({"host": str(self.db), "port": module["DB"]["PORT"], "sslmode": "disable"})
        for slot in module["DB"]["STORES"]:
            path = self.db / f"{slot}.dsn"
            path.write_text(f"postgresql://gov_{slot}:fixture@/gov_{slot}?{query}\n")
            path.chmod(0o600)
        self.enterContext(patch.dict(self.prepare.__globals__, {"LISTEN": ("127.0.0.1", 0)}))
        old_umask = os.umask(0o077)
        self.addCleanup(os.umask, old_umask)

    def test_prepared_bundle_is_reused_and_cannot_swap_client_identities(self):
        config = self.prepare(self.runtime)
        payload = config.read_bytes()
        self.assertEqual(self.prepare(self.runtime, check_only=True).read_bytes(), payload)
        self.assertEqual(self.prepare(self.runtime).read_bytes(), payload)
        self.assertEqual(self.legacy.read_text(), "old-settings")
        self.assertFalse((config.parent / "ca.key").exists())
        self.assertEqual(config.stat().st_mode & 0o777, 0o600)
        for suffix in ("pem", "key"):
            first = config.with_name(f"control-client.{suffix}")
            second = config.with_name(f"identity-client.{suffix}")
            first_bytes, second_bytes = first.read_bytes(), second.read_bytes()
            first.write_bytes(second_bytes)
            second.write_bytes(first_bytes)
        with self.assertRaisesRegex(self.error, "指纹或路径不一致"):
            self.prepare(self.runtime, check_only=True)

    def test_rejects_mismatched_private_key_and_wrong_database_role(self):
        config = self.prepare(self.runtime)
        key = config.with_name("control-client.key")
        key.write_bytes(config.with_name("identity-client.key").read_bytes())
        with self.assertRaisesRegex(self.error, "证书与私钥不匹配"):
            self.prepare(self.runtime, check_only=True)
        task_dsn = self.db / "task.dsn"
        task_dsn.write_text(task_dsn.read_text().replace("gov_task:fixture", "gov_meter:fixture"))
        with self.assertRaisesRegex(self.error, "TASK DSN"):
            self.prepare(self.runtime, check_only=True)

    def test_occupied_port_refuses_preparation_without_writing_bundle(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            with patch.dict(self.prepare.__globals__, {"LISTEN": listener.getsockname()}):
                with self.assertRaisesRegex(self.error, "未接管已有进程"):
                    self.prepare(self.runtime)
            self.assertFalse((self.runtime / "governance-transport-v1").exists())


class GovernanceLauncherTests(unittest.TestCase):
    def test_governance_entry_dispatches_without_desktop_or_native(self):
        for flags in ([], ["--preflight"], ["--check"]):
            with (self.subTest(flags=flags), patch.object(launcher.sys, "argv", ["start", "--governance-only", *flags]),
                  patch.object(launcher, "governance_mode", return_value=0) as run_mode,
                  patch.object(launcher, "acquire_launch_lock") as desktop_lock):
                self.assertEqual(launcher.main(), 0)
                args = run_mode.call_args.args[0]
                self.assertEqual(args.preflight, "--preflight" in flags)
                self.assertEqual(args.check, "--check" in flags)
                desktop_lock.assert_not_called()

    def test_single_service_assembly_failure_only_starts_owned_database(self):
        for fail in (False, True):
            with (self.subTest(fail=fail), tempfile.TemporaryDirectory() as tmp,
                  patch.object(stack, "check_governance_assembly",
                               side_effect=stack.FullStackError("assembly blocked") if fail else None) as check,
                  patch.object(stack, "check_ports") as bind_check,
                  patch.object(launcher, "governance_owned_listener") as owner,
                  patch.object(stack, "http_probe") as http):
                base = Path(tmp)
                (base / "postmaster.pid").write_text("42\n")
                cluster = Mock(bin=base, data=base, owner="test_owner")
                cluster.psql.return_value = "test_owner"
                sup = Mock(logs=base)
                sup.spawn.return_value = Mock(pid=42)
                sup.wait_ready.side_effect = lambda _name, probe, _proc: probe()
                bundle = {"listen": "127.0.0.1:19092", "control_env": {
                    "CONTROL_GOVERNANCE_ORIGIN": "https://127.0.0.1:19092", "CONTROL_GOVERNANCE_CA_FILE": "ca",
                    "CONTROL_GOVERNANCE_CLIENT_CERT_FILE": "cert", "CONTROL_GOVERNANCE_CLIENT_KEY_FILE": "key"}}
                if fail:
                    with self.assertRaisesRegex(stack.FullStackError, "assembly blocked"):
                        launcher.run_governance(Mock(check=True), sup, bundle, {}, cluster, [])
                    bind_check.assert_not_called()
                    http.assert_not_called()
                else:
                    self.assertEqual(launcher.run_governance(Mock(check=True), sup, bundle, {}, cluster, []), 0)
                    self.assertEqual(owner.call_count, 2)
                    self.assertEqual(http.call_args.args[0]["url"], "https://127.0.0.1:19092/healthz")
                self.assertEqual(check.call_args.args[1], ["-pilot", "-addr", "127.0.0.1:19092"])
                expected = ["postgres-governance"] if fail else ["postgres-governance", "governance-api"]
                self.assertEqual([call.args[0] for call in sup.spawn.call_args_list], expected)

    def test_listener_probe_rejects_foreign_or_exited_process(self):
        for pid, status in ((42, None), (43, None), (42, 1)):
            with (self.subTest(pid=pid, status=status), patch.object(launcher, "run", return_value=Mock(
                    returncode=0, stdout=f"p{pid}\nf5\n"))):
                proc = Mock(pid=42)
                proc.poll.return_value = status
                if pid == 42 and status is None:
                    launcher.governance_owned_listener(proc, "127.0.0.1:19092")
                else:
                    with self.assertRaisesRegex(launcher.StartupError, "归属本轮进程"):
                        launcher.governance_owned_listener(proc, "127.0.0.1:19092")

    def test_peer_origin_rejects_legacy_remote_and_ambiguous_endpoints(self):
        for origin in ("https://127.0.0.1:55441", "https://127.0.0.1:19091/path", "https://example.com:19091",
                       "http://127.0.0.1:19091", "https://user@127.0.0.1:19091", "https://127.0.0.1:100000"):
            with self.subTest(origin=origin), self.assertRaisesRegex(launcher.StartupError, "专用回环"):
                launcher.governance_peer_origin(origin, {55441})
        self.assertEqual(launcher.governance_peer_origin("https://127.0.0.1:19091", {55441}),
                         "https://127.0.0.1:19091")


class LauncherRecoveryTests(unittest.TestCase):
    def test_model_wire_reports_success_only_after_isolated_route_accepts(self):
        for route_exit in (0, 1):
            with (self.subTest(route_exit=route_exit),
                  patch.object(launcher.sys, "argv", ["start-desktop.py", "--check-task-model-wire"]),
                  patch.object(launcher.subprocess, "run", return_value=Mock(returncode=route_exit)) as run,
                  patch.object(launcher, "say") as say):
                if route_exit == 0:
                    self.assertEqual(launcher.main(), 0)
                    self.assertIn("TASK_MODEL_WIRE_READY=1", say.call_args.args[0])
                else:
                    with self.assertRaisesRegex(launcher.StartupError, "隔离模型链路检查失败"):
                        launcher.main()
                    say.assert_not_called()
                args, kwargs = run.call_args
                self.assertEqual(Path(args[0][1]).name, "test_higress_model_route.py")
                self.assertEqual(args[0][-1], "--check-task-list-wire")
                self.assertNotIn("DASHU_TEST_HIGRESS_URL", kwargs["env"])

    def test_local_tls_rejects_ca_marked_server_certificates(self):
        with tempfile.TemporaryDirectory() as directory:
            certs = Path(directory)
            names = ("server", "control-server", "control")
            for name in names:
                for suffix in ("pem", "key"):
                    (certs / f"{name}.{suffix}").touch()
            for legacy in (None, "server", "control-server"):
                results = [Mock(returncode=0, stdout=b"CA:TRUE" if name in (legacy, "control") else b"CA:FALSE")
                           for name in names]
                with (self.subTest(legacy=legacy), patch.object(launcher, "tool", return_value="openssl"),
                      patch.object(launcher, "run", side_effect=results)):
                    self.assertEqual(launcher.valid_cert_set(certs), legacy is None)

    def test_verified_existing_dependency_session(self):
        owner = (12345, "--market-only")
        with (patch.object(launcher, "try_launch_lock", side_effect=[False, False, True]),
              patch.object(launcher, "launch_owner", return_value=owner),
              patch.object(launcher.os, "kill") as kill):
            self.assertTrue(launcher.acquire_launch_lock(Mock(), auto=True))
        kill.assert_called_once_with(owner[0], launcher.signal.SIGTERM)

    def test_explicit_mode_does_not_stop_dependencies(self):
        with (patch.object(launcher, "try_launch_lock", return_value=False),
              patch.object(launcher, "launch_owner", return_value=(12345, "--market-only")),
              patch.object(launcher.os, "kill") as kill):
            with self.assertRaisesRegex(launcher.StartupError, "双击一键启动可自动恢复"):
                launcher.acquire_launch_lock(Mock())
        kill.assert_not_called()

    def test_existing_desktop_session_is_activated_not_stopped(self):
        with (patch.object(launcher, "try_launch_lock", return_value=False),
              patch.object(launcher, "launch_owner", return_value=(12345, "--desktop-auto")),
              patch.object(launcher, "focus_existing_desktop", return_value=True) as focus,
              patch.object(launcher.os, "kill") as kill):
            self.assertFalse(launcher.acquire_launch_lock(Mock(), auto=True))
        focus.assert_called_once_with(12345)
        kill.assert_not_called()

    def test_unknown_running_or_changed_owner_is_never_stopped(self):
        for owners in ([None], [(12345, "--full-stack")],
                       [(12345, "--market-only"), (23456, "--market-only")]):
            with (self.subTest(owners=owners),
                  patch.object(launcher, "try_launch_lock", return_value=False),
                  patch.object(launcher, "launch_owner", side_effect=owners),
                  patch.object(launcher, "focus_existing_desktop", return_value=False),
                  patch.object(launcher.os, "kill") as kill):
                with self.assertRaises(launcher.StartupError):
                    launcher.acquire_launch_lock(Mock(), auto=True)
                kill.assert_not_called()

    def test_legacy_lock_owner_identity_and_mode(self):
        script = Path(launcher.__file__).resolve()
        for command, expected in (
            (f"/opt/homebrew/bin/python3 {script} --market-only", (12345, "--market-only")),
            (f"python3 {script} --dependencies-only", (12345, "--dependencies-only")),
            (f"python3 {script} --market-only --check", (12345, "--other")),
            (f"python3 {script} --desktop-auto", (12345, "--desktop-auto")),
            ("python3 /unrelated/start-desktop.py --market-only", None),
        ):
            with (self.subTest(command=command), patch.object(launcher, "run", side_effect=[
                    Mock(stdout=f"{os.getpid()}\n12345\n"),
                    Mock(returncode=0, stdout=f"{os.getuid()} {command}\n")])):
                self.assertEqual(launcher.launch_owner(), expected)

    def test_failed_full_stack_never_falls_back_to_login(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for file in (root / "PG_VERSION", root / "recovery", root / "fingerprint",
                         root / "node_modules/vite/bin/vite.js"):
                file.parent.mkdir(parents=True, exist_ok=True)
                file.touch()
            for flags, initial_error, expected, login in (
                (["--desktop-auto"], launcher.FullPreflightBlocked("blocked"), "blocked", False),
                (["--login-only"], None, "login reached", True),
                ([], launcher.FullPreflightBlocked("blocked"), "blocked", False),
                (["--desktop-auto"], launcher.StartupError("runtime failure"), "runtime failure", False),
            ):
                with (self.subTest(flags=flags, error=str(initial_error)),
                      patch.object(launcher.sys, "argv", ["start-desktop.py", *flags]),
                      patch.object(launcher, "STATE", root / "state"),
                      patch.object(launcher, "DB_DIR", root),
                      patch.object(launcher, "ORIGINAL_CERTS", root),
                      patch.object(launcher, "DESKTOP", root),
                      patch.object(launcher.sys, "platform", "darwin"),
                      patch.object(launcher, "tool"),
                      patch.object(launcher, "full_mode", side_effect=initial_error),
                      patch.object(launcher, "select_certs", side_effect=launcher.StartupError("login reached")) as select):
                    with self.assertRaisesRegex(launcher.StartupError, expected):
                        launcher.main()
                    self.assertEqual(select.called, login)

    def test_native_mode_never_calls_compose_and_cleans_up_failed_launch(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory)
            (state / "logs").mkdir()
            manifest = {"services": {}}
            for errors, preflight, launch_error, expect_launch in (
                (["missing config"], True, None, False),
                ([], True, None, False),
                ([], False, None, True),
                ([], False, stack.FullStackError("unready service"), True),
            ):
                with (self.subTest(errors=errors, preflight=preflight, launch_error=launch_error),
                      patch.object(launcher, "STATE", state),
                      patch.object(stack, "native_preflight", return_value=(errors, None if errors else manifest)),
                      patch.object(stack, "validate_native"),
                      patch.object(stack, "Dependencies") as compose,
                      patch.object(stack, "start_native", side_effect=launch_error) as start,
                      patch.object(launcher, "Supervisor") as supervisor):
                    args = Mock(preflight=preflight, check=True)
                    if errors:
                        with self.assertRaisesRegex(launcher.StartupError, "未启动或替换任何服务"):
                            launcher.native_mode(args)
                    elif launch_error:
                        with self.assertRaisesRegex(stack.FullStackError, "unready service"):
                            launcher.native_mode(args)
                    else:
                        self.assertEqual(launcher.native_mode(args), 0)
                    self.assertEqual(start.called, expect_launch)
                    self.assertEqual(supervisor.return_value.cleanup.called, expect_launch)
                    compose.assert_not_called()

    def test_preflight_failure_is_distinct_from_runtime_failure(self):
        args = Mock(dependencies_only=False, market_only=False, preflight=False)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dep = Mock()
            dep.preflight.return_value = ["missing isolated configuration"]
            with (patch.object(stack, "Dependencies", return_value=dep),
                  patch.object(stack, "native_preflight", return_value=([], None))):
                with self.assertRaises(launcher.FullPreflightBlocked):
                    launcher.run_full_mode(args, stack, root, root)
            dep.start.assert_not_called()
            dep.stop.assert_not_called()


class StackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state = self.root / "state"
        self.state.mkdir()
        self.sources = self.root / "sources"
        self.sources.mkdir()

    def compose(self, kind):
        name, required, probes = stack.PROJECTS[kind]
        image = "example.invalid/fixture:1@sha256:" + "a" * 64
        services = {service: {"image": image} for service in required}
        if kind == "market":
            services["mysql"]["environment"] = dict(MYSQL_ROOT_PASSWORD="fixture-password-a", MYSQL_PASSWORD="fixture-password-b")
            services["nacos"]["environment"] = dict(MYSQL_SERVICE_PASSWORD="fixture-password-a", NACOS_AUTH_TOKEN="fixture-token-value", NACOS_AUTH_IDENTITY_VALUE="fixture-identity-value", NACOS_AUTH_ENABLE="true", NACOS_AUTH_ALLOW_ANONYMOUS_AI_ENABLED="false")
            services["himarket-server"]["environment"] = dict(DB_PASSWORD="fixture-password-b", JWT_SECRET="fixture-jwt-secret")
        else:
            for service, key in (("mysql", "MYSQL_ROOT_PASSWORD"), ("es01", "ELASTIC_PASSWORD"),
                                 ("minio", "MINIO_ROOT_PASSWORD"), ("kvrocks", "REDIS_PASSWORD")):
                services[service]["environment"] = {key: "isolated-test-password"}
        for index, (service, (target, _)) in enumerate(probes.items()):
            services[service]["ports"] = [{"host_ip": "127.0.0.1", "target": target,
                                             "published": str(28000 + index)}]
        return {"name": name, "services": services}

    def test_compose_policy(self):
        base = self.compose("market")
        mutations = {
            "missing service": lambda d: d["services"].pop("nacos"),
            "mutable image": lambda d: d["services"]["nacos"].update(image="nacos:latest"),
            "public port": lambda d: d["services"]["nacos"]["ports"][0].update(host_ip="0.0.0.0"),
            "global container": lambda d: d["services"]["nacos"].update(container_name="nacos"),
            "foreign bind": lambda d: d["services"]["nacos"].update(volumes=[{"type": "bind", "source": "/"}]),
            "privileged": lambda d: d["services"]["nacos"].update(privileged=True),
            "external volume": lambda d: d.update(volumes={"v": {"external": True}}),
            "missing probe": lambda d: d["services"]["nacos"].pop("ports"),
            "anonymous Nacos": lambda d: d["services"]["nacos"]["environment"].update(NACOS_AUTH_ALLOW_ANONYMOUS_AI_ENABLED="true"),
            "default password": lambda d: d["services"]["mysql"]["environment"].update(MYSQL_PASSWORD="himarket_app_2024"),
        }
        for case, mutate in mutations.items():
            with self.subTest(case=case):
                data = copy.deepcopy(base)
                mutate(data)
                with self.assertRaises(stack.FullStackError):
                    stack.validate_compose(data, "market", self.state, self.sources)
        ports, probes = stack.validate_compose(base, "market", self.state, self.sources)
        self.assertEqual(len(ports), len(probes))
        self.assertEqual(len(probes), 5)

    def test_private_config(self):
        path = self.state / "config.json"
        path.write_text("{}")
        path.chmod(0o644)
        with self.assertRaises(stack.FullStackError):
            stack.private_json(path)
        path.chmod(0o600)
        self.assertEqual(stack.private_json(path), {})

    def test_no_remote_or_untrusted_probe(self):
        for url in ("http://example.com:1234/readyz", "https://127.0.0.1:1234/readyz",
                    "http://127.0.0.1:1234/readyz?token=x"):
            with self.subTest(url=url), self.assertRaises(stack.FullStackError):
                stack.validate_probe({"url": url})
        self.assertEqual(stack.validate_probe({"url": "http://127.0.0.1:1234/readyz"}), 1234)

    def test_occupied_port(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            with self.assertRaises(stack.FullStackError):
                stack.check_ports({listener.getsockname()[1]})

    def test_missing_docker_and_config_do_not_launch(self):
        dep = stack.Dependencies(self.root, self.state, {"PATH": os.environ["PATH"]}, self.state, lambda _: None)
        with patch.object(stack, "docker_command", side_effect=stack.FullStackError("Docker unavailable")):
            errors = dep.preflight()
        self.assertTrue(any("Docker unavailable" in err for err in errors))
        self.assertTrue(any("market.compose.json" in err for err in errors))
        self.assertTrue(any("knowledge.compose.json" in err for err in errors))
        self.assertEqual(dep.owned, [])

    def test_market_preflight_does_not_require_ragflow(self):
        root = self.state / "third-party"
        root.mkdir()
        path = root / "market.compose.json"
        data = self.compose("market")
        source = self.root / "dashu-ai-services/third-party/higress"
        source.mkdir(parents=True)
        data["services"]["higress"]["volumes"] = [
            {"type": "bind", "source": str(source), "target": "/higress", "read_only": True},
        ]
        path.write_text(json.dumps(data))
        path.chmod(0o600)
        dep = stack.Dependencies(self.root, self.state, {"PATH": os.environ["PATH"]}, self.state, lambda _: None)
        with (patch.object(stack, "docker_command", side_effect=stack.FullStackError("Docker unavailable")),
              patch.object(stack.shutil, "disk_usage", side_effect=AssertionError("只在知识库模式检查磁盘"))):
            errors = dep.preflight(groups=("market",))
        self.assertEqual(errors, ["Docker unavailable"])
        self.assertEqual([plan[0] for plan in dep.plans], ["dashu-market-local"])

    def test_effective_ports_and_private_snapshot(self):
        dep = stack.Dependencies(self.root, self.state, {"PATH": os.environ["PATH"]}, self.state, lambda _: None)
        dep.config_dir.mkdir()
        staging = self.state / "staging"
        staging.mkdir()
        path = dep.config_dir / "market.compose.json"
        raw = self.compose("market")
        path.write_text(json.dumps(raw))
        path.chmod(0o600)
        actual = copy.deepcopy(raw)
        actual["services"]["nacos"]["ports"][0]["published"] = "29000"

        def compose(cmd, **_):
            snapshot = Path(cmd[cmd.index("-f") + 1])
            self.assertEqual(snapshot.parent, staging)
            self.assertEqual(stack.private_json(snapshot), raw)
            self.assertEqual(cmd[cmd.index("--env-file") + 1], os.devnull)
            path.write_text("{}")
            stdout = json.dumps(actual) if "config" in cmd else ""
            return stack.subprocess.CompletedProcess(cmd, 0, stdout=stdout)

        with (patch.object(stack, "docker_command", return_value=["docker"]),
              patch.object(dep, "needs_pull", return_value=False),
              patch.object(stack.subprocess, "run", side_effect=compose),
              patch.object(stack, "check_ports") as check):
            self.assertEqual(dep.preflight(("market",), staging=staging), [])
        check.assert_called_once_with(dep.ports)
        self.assertIn(29000, dep.ports)
        self.assertIn(("nacos", 29000, "/v3/console/health/readiness"), dep.plans[0].probes)
        self.assertEqual(stack.private_json(dep.plans[0].path), raw)

    def test_reuse_start_and_cleanup(self):
        running = ("one", "running")
        stopped = ("two", "exited")
        cases = (
            ("running", {"a": running, "b": running}, (), [], []),
            ("stopped", {"a": running, "b": stopped}, (), ["start"], ["b"]),
            ("cached", {"a": running}, (), ["up"], ["b"]),
            ("missing", {"a": running}, ("b",), ["pull", "up"], ["b"]),
        )
        for case, containers, missing, actions, stopped_services in cases:
            with self.subTest(case=case):
                dep = stack.Dependencies(self.root, self.state, {}, self.state, Mock())
                dep.base = ["docker"]
                plan = stack.ComposePlan("fixture", self.state / "fixture.json", [("app", 20080, "/health")],
                                         {"a": {}, "b": {}}, containers, missing)
                dep.plans = [plan]
                with (patch.object(dep, "existing_containers", return_value=containers),
                      patch.object(dep, "capture", return_value=json.dumps([
                          {"Service": name, "State": "running"} for name in plan.services])),
                      patch.object(stack, "wait_http") as wait,
                      patch.object(stack.subprocess, "run") as run):
                    dep.start()
                    dep.check()
                    dep.stop()
                wait.assert_called_once()
                prefix = dep.compose(plan.project, plan.path)
                commands = [call.args[0][len(prefix):] for call in run.call_args_list]
                self.assertEqual([c[0] for c in commands], actions + (["stop"] if stopped_services else []))
                for command in commands:
                    if command[0] == "up":
                        self.assertEqual(command[command.index("--pull") + 1], "never")
                        self.assertIn("--no-recreate", command)
                    if command[0] == "pull":
                        self.assertEqual(command, ["pull", "--policy", "missing", "b"])
                    if command[0] in ("start", "stop"):
                        self.assertEqual(command[-1:], stopped_services)

    def test_existing_container_must_match_project_config_and_origin(self):
        dep = stack.Dependencies(self.root, self.state, {}, self.state, Mock())
        dep.base = ["docker"]
        project, prefix = "fixture", "com.docker.compose."
        valid = {prefix + key: value for key, value in {"service": "app", "project": project,
                 "project.working_dir": str(dep.config_dir), "oneoff": "False", "config-hash": "hash"}.items()}
        for key, value in ((None, None), ("project", "other"), ("project.working_dir", "/other"),
                           ("oneoff", "True"), ("config-hash", "old")):
            with self.subTest(key=key):
                labels = valid if key is None else {**valid, prefix + key: value}
                with patch.object(dep, "capture", side_effect=["id", "app hash", json.dumps(["id", labels, "running"])]):
                    if key is None:
                        self.assertEqual(dep.existing_containers(project, [], {"app": {}}), {"app": ("id", "running")})
                    else:
                        with self.assertRaisesRegex(stack.FullStackError, "不匹配"):
                            dep.existing_containers(project, [], {"app": {}})

    def test_running_ports_are_reserved_but_not_rebound_and_disk_checks_only_download(self):
        dep = stack.Dependencies(self.root, self.state, {}, self.state, Mock())
        dep.config_dir.mkdir()
        path = dep.config_dir / "knowledge.compose.json"
        raw = self.compose("knowledge")
        path.write_text(json.dumps(raw))
        path.chmod(0o600)
        ports, probes = stack.validate_compose(raw, "knowledge", dep.config_dir, dep.sources)
        for needs_image in (False, True):
            with self.subTest(needs_image=needs_image):
                containers = {name: (name, "running") for name in raw["services"]}
                missing = ("ragflow-cpu",) if needs_image else ()
                for name in missing:
                    del containers[name]
                plan = stack.ComposePlan(stack.PROJECTS["knowledge"][0], path, probes, raw["services"],
                                         containers, missing)
                with (patch.object(stack, "docker_command", return_value=["docker"]),
                      patch.object(dep, "plan", return_value=(plan, ports)),
                      patch.object(stack, "check_ports") as check,
                      patch.object(stack.shutil, "disk_usage", return_value=Mock(free=0)) as disk):
                    errors = dep.preflight(("knowledge",))
                self.assertEqual(dep.ports, ports)
                check.assert_called_once_with(ports if needs_image else set())
                self.assertEqual(disk.called, needs_image)
                self.assertEqual(bool(errors), needs_image)

    def test_image_lookup_distinguishes_absence_from_docker_error(self):
        dep = stack.Dependencies(self.root, self.state, {}, self.state, Mock())
        dep.base = ["docker"]
        for stderr, policy, expected in ((None, "missing", False), ("No such image", "missing", True),
                                         ("No such image", "never", "配置禁止拉取"),
                                         ("cannot connect", "missing", "无法确认本机镜像")):
            with self.subTest(stderr=stderr, policy=policy):
                failure = stack.subprocess.CalledProcessError(1, ["docker"], stderr=stderr) if stderr else None
                with patch.object(dep, "capture", return_value="cache-id", side_effect=failure):
                    spec = {"image": "fixture", "pull_policy": policy}
                    if isinstance(expected, bool):
                        self.assertEqual(dep.needs_pull("example", "app", spec), expected)
                    else:
                        with self.assertRaisesRegex(stack.FullStackError, expected):
                            dep.needs_pull("example", "app", spec)

    def test_ps_formats(self):
        row = {"Service": "mysql", "State": "running"}
        self.assertEqual(stack.decode_ps(json.dumps([row])), [row])
        self.assertEqual(stack.decode_ps(json.dumps(row) + "\n" + json.dumps(row)), [row, row])

    def test_governance_assembly_gates_listener(self):
        name = "governance-api"
        args = ["-pilot", "-addr", "127.0.0.1:28992"]
        ready = {"url": "http://127.0.0.1:28992/healthz"}
        manifest = {"services": {name: {"args": args, "env": {"DEPLOYMENT_SCOPE": "isolated"}, "ready": ready}}}
        initial_env = {"PATH": "/test-bin", "DEPLOYMENT_SCOPE": "base"}
        expected_env = {**initial_env, "DEPLOYMENT_SCOPE": "isolated"}
        marker = b"GOVERNANCE_PILOT_ASSEMBLY_READY=1 | no listener\n"
        cases = (("ready", 0, marker), ("missing marker", 0, b"other mode\n"),
                 ("dependency failed", 1, b"dependency unavailable\n"),
                 ("exit takes precedence", 1, marker), ("timeout", None, b""))
        for case, code, output in cases:
            with self.subTest(case=case):
                sup = Mock(logs=self.state)
                sup.build_go.return_value = "/test-bin/governance-api"

                def check(cmd, *, env, cwd, stdin, stdout, stderr, timeout):
                    sup.spawn.assert_not_called()
                    self.assertEqual(cmd, [sup.build_go.return_value, "-check-pilot", *args])
                    self.assertEqual((env, cwd, stdin, stderr, timeout),
                                     (expected_env, self.root, stack.subprocess.DEVNULL, stack.subprocess.STDOUT, 30))
                    stdout.write(output)
                    if code is None:
                        raise stack.subprocess.TimeoutExpired(cmd, timeout)
                    return stack.subprocess.CompletedProcess(cmd, code)

                say = Mock()
                with (patch.object(stack, "NATIVE", (name,)), patch.object(stack, "check_ports"),
                      patch.object(stack.subprocess, "run", side_effect=check) as run,
                      patch.object(stack, "wait_http") as wait):
                    if case == "ready":
                        stack.start_native(manifest, sup, initial_env, self.root, say)
                        sup.spawn.assert_called_once_with(name, [sup.build_go.return_value, *args], expected_env, self.root)
                        wait.assert_called_once_with(name, ready, say, sup.spawn.return_value)
                    else:
                        with self.assertRaisesRegex(stack.FullStackError, "governance-api-assembly.log"):
                            stack.start_native(manifest, sup, initial_env, self.root, say)
                        sup.spawn.assert_not_called()
                        wait.assert_not_called()
                    run.assert_called_once()
                self.assertEqual((self.state / "governance-api-assembly.log").read_bytes(), output)

    def test_governance_manifest_rejects_non_business_modes(self):
        for flag in ("-check-pilot", "--check-pilot=true", "--local=true", "-task-list-pilot=true"):
            manifest = {"services": {"governance-api": {"args": ["-pilot", flag],
                        "ready": {"url": "http://127.0.0.1:28992/healthz"}}}}
            with (self.subTest(flag=flag), patch.object(stack, "NATIVE", ("governance-api",)),
                  self.assertRaisesRegex(stack.FullStackError, "代替正式运行")):
                stack.validate_native(manifest, self.root)

    def test_native_preflight_finds_workflow_source_in_renamed_root(self):
        services = self.root / "dashu-ai-services"
        for name, module in stack.MODULES.items():
            command = services / module / "cmd" / name
            command.mkdir(parents=True)
            (command / "main.go").write_text("package main\n")
        path = self.state / "full-stack.json"
        path.write_text("{}")
        path.chmod(0o600)
        self.assertEqual(stack.native_preflight(self.root, self.state), ([], {}))

        workflow = services / "execution/dashu-workflow-engine/cmd/workflow-engine"
        (workflow / "main.go").unlink()
        errors, _ = stack.native_preflight(self.root, self.state)
        self.assertEqual(errors, [f"workflow-engine 缺少真实 cmd 入口：{workflow}"])

    def test_workflow_build_uses_renamed_source_root(self):
        name = "workflow-engine"
        supervisor = launcher.Supervisor(self.state)
        with (patch.object(launcher, "tool", return_value="/test-bin/go"),
              patch.object(launcher, "run", return_value=Mock(returncode=0)) as run):
            output = supervisor.build_go(name, stack.MODULES[name], "./cmd/" + name, output_dir=self.state)
        module = launcher.ROOT / "dashu-ai-services/execution/dashu-workflow-engine"
        self.assertEqual(output, str(self.state / name))
        self.assertEqual(run.call_args.args[0], ["/test-bin/go", "-C", str(module), "build", "-o", output,
                                                 "./cmd/workflow-engine"])

    def test_workflow_manifest_requires_own_readiness_probe(self):
        for path, listen_port, accepted in (("/readyz", 28804, True), ("/healthz", 28804, False),
                                            ("/readyz", 28805, False)):
            with (self.subTest(path=path, listen_port=listen_port),
                  patch.object(stack, "NATIVE", ("workflow-engine",)), patch.object(stack, "check_ports")):
                spec = {"env": {"DASHU_WORKFLOW_LISTEN": f"127.0.0.1:{listen_port}"},
                        "ready": {"url": f"http://127.0.0.1:28804{path}", "status": 200}}
                manifest = {"services": {"workflow-engine": spec}}
                if accepted:
                    self.assertEqual(stack.validate_native(manifest, self.root), manifest["services"])
                else:
                    with self.assertRaisesRegex(stack.FullStackError, "不能用 /healthz 代替"):
                        stack.validate_native(manifest, self.root)

    def test_workflow_client_ca_requires_mtls_readiness_probe(self):
        address = "127.0.0.1:28804"
        settings = {"DASHU_WORKFLOW_LISTEN": address, "DASHU_WORKFLOW_TLS_CLIENT_CA": "engine-client-ca"}
        for scheme, cert, key, error in (
            ("http", "", "", "Workflow Engine mTLS"),
            ("http", "client-cert", "client-key", "Workflow Engine mTLS"),
            ("https", "", "", "Workflow Engine mTLS"),
            ("https", "client-cert", "", "成对配置"),
            ("https", "", "client-key", "成对配置"),
            ("https", "client-cert", "client-key", None),
        ):
            with (self.subTest(scheme=scheme, cert=cert, key=key), patch.object(stack.Path, "is_file", return_value=True),
                  patch.object(stack, "NATIVE", ("workflow-engine",)), patch.object(stack, "check_ports")):
                ready = {"url": f"{scheme}://{address}/readyz", "ca_file": "engine-server-ca",
                         "cert_file": cert, "key_file": key}
                manifest = {"services": {"workflow-engine": {"env": settings, "ready": ready}}}
                if error:
                    with self.assertRaisesRegex(stack.FullStackError, error):
                        stack.validate_native(manifest, self.root)
                else:
                    self.assertEqual(stack.validate_native(manifest, self.root), manifest["services"])

    def test_https_probe_does_not_fall_back_if_client_certificate_cannot_load(self):
        for scheme in ("https", "HTTPS"):
            with (self.subTest(scheme=scheme), patch.object(stack.Path, "is_file", return_value=True),
                  patch.object(stack.ssl, "create_default_context") as context,
                  patch.object(stack.urllib.request, "build_opener") as opener):
                context.return_value.load_cert_chain.side_effect = stack.ssl.SSLError("invalid client credential")
                probe = {"url": f"{scheme}://127.0.0.1:28804/readyz", "ca_file": "engine-server-ca",
                         "cert_file": "client-cert", "key_file": "client-key"}
                with self.assertRaises(stack.ssl.SSLError):
                    stack.http_probe(probe)
                context.assert_called_once_with(cafile="engine-server-ca")
                context.return_value.load_cert_chain.assert_called_once_with("client-cert", "client-key")
                opener.assert_not_called()

    def test_worker_manifest_requires_own_business_readiness_probe(self):
        address = "127.0.0.1:28802"
        for path, status, bind, accepted in (
            ("/readyz", 204, address, True),
            ("/healthz", 204, address, False),
            ("/readyz", 200, address, False),
            ("/readyz", 204, "127.0.0.1:28803", False),
        ):
            with (self.subTest(path=path, status=status, bind=bind),
                  patch.object(stack, "NATIVE", ("harness-worker",)), patch.object(stack, "check_ports")):
                spec = {"args": ["run"], "env": {"HARNESS_WORKER_READY_ADDR": bind},
                        "ready": {"url": f"http://{address}{path}", "status": status}}
                manifest = {"services": {"harness-worker": spec}}
                if accepted:
                    self.assertEqual(stack.validate_native(manifest, self.root), manifest["services"])
                else:
                    with self.assertRaisesRegex(stack.FullStackError, "回环 GET /readyz"):
                        stack.validate_native(manifest, self.root)

    def test_no_partial_native_config(self):
        with self.assertRaises(stack.FullStackError):
            stack.validate_native({"services": {"identity-api": {}}}, self.root)


if __name__ == "__main__":
    unittest.main()
