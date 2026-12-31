#!/usr/bin/env python3
"""在专用 Unix socket 上初始化本机 Governance 存储，不启动业务服务。"""

import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import pwd
import re
import secrets
import shlex
import stat
import subprocess
from urllib.parse import quote, urlencode


ROOT = Path(__file__).resolve().parents[2]
SERVICES = ROOT / "dashu-ai-services"
SCHEMA = SERVICES / "governance/dashu-governance/schema"
METER = SERVICES / "access/dashu-control-panel/schema/v4/metering_service.sql"
PORT = 55448
TASK = (
    "001_task_runtime.sql", "002_task_claims.sql", "003_task_results.sql", "004_worker_claims.sql",
    "005_task_list_cursors.sql", "grant_task_runtime.sql", "grant_task_results.sql",
    "grant_worker_runtime.sql", "grant_task_list_cursors.sql",
)
STORES = {
    "task": (TASK, ""),
    # 保留已安装只读授权的迁移校验和，追加权限版本而不重写历史。
    "meter": ((METER,), "GRANT USAGE ON SCHEMA meter TO :\"runtime_role\";\n"
              "GRANT SELECT ON meter.accounts, meter.ledger TO :\"runtime_role\";"),
    "tariff": (("007_task_tariffs.sql",), "GRANT USAGE ON SCHEMA task_tariff TO :\"runtime_role\";\n"
               "GRANT SELECT ON task_tariff.versions TO :\"runtime_role\";"),
    "bounds": (("008_execution_bounds.sql", "009_execution_bounds_publication.sql"),
               "GRANT USAGE ON SCHEMA execution_caps TO :\"runtime_role\";\n"
               "GRANT SELECT ON execution_caps.attestations TO :\"runtime_role\";"),
    "material": (("012_task_material_authority.sql", "grant_task_material_reader.sql"), ""),
}


class InitError(Exception):
    pass


def private_dir(path):
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise InitError(f"拒绝使用非本用户私有的运行目录：{path}")


def private_file(path, create=None):
    if create is not None and not path.exists():
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as handle:
            handle.write(create)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise InitError(f"拒绝使用非本用户私有的文件：{path.name}")
    return path.read_text()


def migration_text(text):
    # 现有 Governance SQL 自带事务；迁移和版本记录须在同一个外层事务提交。
    text = re.sub(r"(?m)^BEGIN;[ \t]*$", "", text, count=1)
    return re.sub(r"(?m)^COMMIT;[ \t]*$", "", text, count=1)


class Cluster:
    def __init__(self, bin_dir, state):
        self.bin = bin_dir
        self.state = state
        self.data = state / "data"
        self.owner = pwd.getpwuid(os.getuid()).pw_name
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", self.owner):
            raise InitError("本机账户名不符合专用 PostgreSQL peer 认证约束")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}

    def run(self, tool, *args, sql=None, env=None):
        proc = subprocess.run([str(self.bin / tool), *map(str, args)], input=sql, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env or self.env, timeout=90)
        if proc.returncode:
            # 不回显 SQL、命令参数或 PostgreSQL 错误上下文，避免泄漏凭据。
            raise InitError(f"{tool} 执行失败（退出码 {proc.returncode}）")
        return proc.stdout.strip()

    def psql(self, db, sql, *, user=None, password=None, transaction=False, variables=()):
        flags = ["-XqAtw", "-h", self.state, "-p", PORT, "-U", user or self.owner,
                 "-d", db, "-v", "ON_ERROR_STOP=1"]
        if transaction:
            flags += ["-1"]
        for value in variables:
            flags += ["-v", value]
        env = dict(self.env, PGCONNECT_TIMEOUT="4")
        if password is not None:
            env["PGPASSWORD"] = password
        return self.run("psql", *flags, "-f", "-", sql=sql, env=env)

    def start(self):
        marker = self.state / "instance"
        expected_marker = f"dashu-governance-local-v1:{self.state}\n"
        if self.data.exists() and not marker.is_file():
            raise InitError("已有数据目录缺少专用实例标记，拒绝接管")
        if private_file(marker, expected_marker) != expected_marker:
            raise InitError("专用实例标记不匹配")
        if not self.data.exists():
            self.run("initdb", "-D", self.data, "-U", self.owner, "--encoding=UTF8", "--no-locale",
                     "--auth-local=peer", "--auth-host=scram-sha-256", "--pwfile", "/dev/stdin",
                     sql=secrets.token_hex(32) + "\n")
        private_dir(self.data)
        private_file(self.data / "PG_VERSION")
        private_file(self.state / "postgres.log", "")
        private_file(self.state / "hba.conf", self.expected_hba())
        self.run("pg_ctl", "-D", self.data, "-l", self.state / "postgres.log",
                 "-o", shlex.join(self.server_options()), "-w", "-t", 20, "start")

    def expected_hba(self):
        # 系统用户仅 peer，应用角色只能走 SCRAM。
        return f'local all "{self.owner}" peer\nlocal all all scram-sha-256\n'

    def server_options(self):
        hba = self.state / "hba.conf"
        if private_file(hba) != self.expected_hba():
            raise InitError("专用 PostgreSQL 认证配置已变更，拒绝启动")
        return ["-k", str(self.state), "-p", str(PORT), "-c", "listen_addresses=",
                "-c", f"hba_file={hba}", "-c", "unix_socket_permissions=0700"]

    def assert_stopped(self):
        # 只接受已经初始化且未运行的专用库，残留文件也不接管、不清理。
        private_dir(self.state)
        if private_file(self.state / "instance") != f"dashu-governance-local-v1:{self.state}\n":
            raise InitError("专用实例标记不匹配")
        if not self.data.is_dir():
            raise InitError("缺少已初始化的专用 PostgreSQL 数据目录")
        private_dir(self.data)
        private_file(self.data / "PG_VERSION")
        for path in (self.data / "postmaster.pid", self.state / f".s.PGSQL.{PORT}",
                     self.state / f".s.PGSQL.{PORT}.lock"):
            if path.exists() or path.is_symlink():
                raise InitError("Governance 数据库已有进程或残留标记；不接管、不删除")
        return self.server_options()

    def stop(self):
        self.run("pg_ctl", "-D", self.data, "-w", "-t", 20, "-m", "fast", "stop")

    def verify_isolation(self):
        sql = """
REVOKE CONNECT ON DATABASE postgres, template1 FROM PUBLIC;
SELECT count(*) = 5 AND bool_and(r.rolname=d.datname) FROM pg_roles r CROSS JOIN pg_database d
WHERE r.rolname IN ('gov_task','gov_meter','gov_tariff','gov_bounds','gov_material')
  AND d.datallowconn AND has_database_privilege(r.oid,d.oid,'CONNECT');
"""
        if self.psql("postgres", sql) != "t":
            raise InitError("运行角色连接权限未限制到各自的逻辑库")

    def enroll_material_source(self, scope):
        # 角色由四元组稳定派生；不同范围不覆盖原角色，登记本身不创建授权事实。
        if any(not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value) for value in scope):
            raise InitError("材料发布范围格式无效")
        digest = hashlib.sha256("\0".join(scope).encode()).hexdigest()
        role = "gov_material_src_" + digest[:32]
        password = private_file(self.state / f"{role}.password", secrets.token_hex(32)).strip()
        if not re.fullmatch(r"[0-9a-f]{64}", password) or role == self.owner:
            raise InitError("材料发布身份或凭据无效")
        db = "gov_material"
        script = (SCHEMA / "grant_task_material_source.sql").read_text()
        variables = ("runtime_role=gov_material", f"publisher_role={role}", *(
            f"publisher_{key}={value}" for key, value in zip(("tenant", "environment", "lane", "source"), scope)))
        self.psql(db, """
CREATE TABLE IF NOT EXISTS local_governance_migration.material_sources (
  role_name name PRIMARY KEY, scope_digest text NOT NULL, policy text NOT NULL);
""", transaction=True)
        policy = self.material_policy_sql(role)
        receipt = self.psql(db, f"SELECT scope_digest FROM local_governance_migration.material_sources "
                                f"WHERE role_name='{role}';")
        if not receipt:
            # CREATE ROLE 不复用已有账号；角色、范围策略和登记记录在同一事务提交。
            self.psql(db, f"""
CREATE ROLE {role} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS PASSWORD '{password}';
GRANT CONNECT ON DATABASE {db} TO {role};
{migration_text(script)}
INSERT INTO local_governance_migration.material_sources VALUES ('{role}', '{digest}', ({policy}));
""", transaction=True, variables=variables)
        self.verify_material_source(db, role, password, digest, policy)
        self.write_dsn(role, db, role, password)
        return role

    @staticmethod
    def material_policy_sql(role):
        return f"""
SELECT jsonb_build_array(p.oid, pg_get_expr(p.polqual,p.polrelid),
                         pg_get_expr(p.polwithcheck,p.polrelid))::text
FROM pg_policy p JOIN pg_roles r ON p.polroles=ARRAY[r.oid]
JOIN pg_class c ON p.polrelid=c.oid
WHERE r.rolname='{role}' AND p.polname='material_source_' || r.oid
  AND c.oid='task_material.access_facts'::regclass AND c.relrowsecurity AND c.relforcerowsecurity
  AND NOT p.polpermissive AND p.polcmd='*' AND r.rolcanlogin
  AND NOT (r.rolsuper OR r.rolbypassrls OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication)
  AND NOT EXISTS (SELECT 1 FROM pg_auth_members m WHERE m.roleid=r.oid OR m.member=r.oid)
  AND NOT EXISTS (SELECT 1 FROM pg_database d WHERE d.datallowconn AND d.datname<>current_database()
                  AND has_database_privilege(r.oid,d.oid,'CONNECT'))
"""

    def verify_material_source(self, db, role, password, digest, policy):
        if self.psql(db, f"""
SELECT scope_digest='{digest}' AND policy=({policy})
FROM local_governance_migration.material_sources WHERE role_name='{role}';
""") != "t":
            raise InitError("材料发布身份的范围、角色或登记记录发生变化")
        if self.psql(db, """
SELECT NOT has_database_privilege(current_database(),'CREATE,TEMP')
   AND NOT has_schema_privilege('task_material','CREATE')
   AND NOT has_schema_privilege('local_governance_migration','USAGE')
   AND NOT has_table_privilege('task_material.access_facts','DELETE,TRUNCATE,TRIGGER')
   AND bool_and(has_column_privilege(attrelid,attnum,'SELECT') = (attname IN ('grant_id','withdrawn_at'))
       AND has_column_privilege(attrelid,attnum,'UPDATE') = (attname='withdrawn_at')
       AND NOT has_column_privilege(attrelid,attnum,'REFERENCES')
       AND has_column_privilege(attrelid,attnum,'INSERT') = (attname IN ('tenant','environment','employee',
           'lane','project_ref','material_id','version_id','digest','source_ref','expires_at')))
FROM pg_attribute WHERE attrelid='task_material.access_facts'::regclass AND attnum>0 AND NOT attisdropped;
""", user=role, password=password) != "t":
            raise InitError("材料发布身份的列权限不符合最小授权")

    def enroll_bounds_publisher(self, scope):
        # 只登记精确配置的发布者；不写证明，也不解除已有阻断或重置世代。
        if (len(scope) != 4 or any(not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value) for value in scope[:3])
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", scope[3])):
            raise InitError("执行上界发布范围或配置摘要格式无效")
        digest = hashlib.sha256("\0".join(scope).encode()).hexdigest()
        role, db = "gov_bounds_pub_" + digest[:32], "gov_bounds"
        password = private_file(self.state / f"{role}.password", secrets.token_hex(32)).strip()
        if not re.fullmatch(r"[0-9a-f]{64}", password) or role == self.owner:
            raise InitError("执行上界发布身份或凭据无效")
        variables = tuple(f"{k}={v}" for k, v in zip(("tenant", "environment", "lane", "profile"), scope))
        enrolled = self.psql(db, """
SELECT publisher FROM execution_caps.publication_heads
 WHERE (tenant_id,environment_ref,lane_key,profile_digest)=(:'tenant',:'environment',:'lane',:'profile');
""", variables=variables)
        if not enrolled:
            # 不接管旧角色。若相同配置已被登记，主键冲突会回滚角色创建和授权。
            self.psql(db, f"""
CREATE ROLE {role} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS PASSWORD '{password}';
GRANT CONNECT ON DATABASE {db} TO {role};
GRANT USAGE ON SCHEMA execution_caps TO {role};
GRANT EXECUTE ON FUNCTION execution_caps.publication_state(text,text,text,text),
    execution_caps.publish_bounds(text,text,text,text,bigint,timestamptz,jsonb),
    execution_caps.revoke_bounds(text,text,text,text) TO {role};
INSERT INTO execution_caps.publication_heads (tenant_id,environment_ref,lane_key,profile_digest,publisher)
VALUES (:'tenant',:'environment',:'lane',:'profile','{role}');
""", transaction=True, variables=variables)
        elif enrolled != role:
            raise InitError("执行上界配置已有其他发布者，拒绝接管")
        self.verify_bounds_publisher(db, role, password, variables)
        self.write_dsn(role, db, role, password)
        return role

    def verify_bounds_publisher(self, db, role, password, variables):
        probe = """
SELECT current_user=session_user AND r.rolcanlogin AND NOT r.rolinherit
   AND NOT (r.rolsuper OR r.rolbypassrls OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication)
   AND NOT EXISTS (SELECT FROM pg_auth_members m WHERE m.roleid=r.oid OR m.member=r.oid)
   AND NOT EXISTS (SELECT FROM pg_database d WHERE d.datallowconn AND d.datname<>current_database()
                  AND has_database_privilege(r.oid,d.oid,'CONNECT'))
   AND NOT has_database_privilege(current_database(),'CREATE,TEMP')
   AND NOT has_schema_privilege('local_governance_migration','USAGE')
   AND has_schema_privilege('execution_caps','USAGE') AND NOT has_schema_privilege('execution_caps','CREATE')
   AND (SELECT count(*)=2 AND bool_and(NOT pg_has_role(current_user,c.relowner,'MEMBER')
       AND NOT has_any_column_privilege(c.oid,'SELECT,INSERT,UPDATE,REFERENCES')
       AND NOT has_table_privilege(c.oid,'DELETE,TRUNCATE,TRIGGER'))
       FROM pg_class c WHERE c.oid IN ('execution_caps.attestations'::regclass,
                                     'execution_caps.publication_heads'::regclass))
   AND (SELECT count(*)=3 AND bool_and(NOT pg_has_role(current_user,p.proowner,'MEMBER')
       AND has_function_privilege(p.oid,'EXECUTE')) FROM pg_proc p WHERE p.oid IN
       ('execution_caps.publication_state(text,text,text,text)'::regprocedure,
        'execution_caps.publish_bounds(text,text,text,text,bigint,timestamptz,jsonb)'::regprocedure,
        'execution_caps.revoke_bounds(text,text,text,text)'::regprocedure))
   AND (SELECT count(*)=1 FROM execution_caps.publication_state(:'tenant',:'environment',:'lane',:'profile'))
FROM pg_roles r WHERE r.rolname=current_user;
"""
        if self.psql(db, probe, user=role, password=password, variables=variables) != "t":
            raise InitError("执行上界发布身份的范围或权限发生变化")
        if self.psql(db, f"SELECT count(*)=1 FROM execution_caps.publication_heads WHERE publisher='{role}';") != "t":
            raise InitError("执行上界发布身份绑定了额外配置")

    def provision(self, slot):
        db = role = "gov_" + slot
        password = private_file(self.state / f"{slot}.password", secrets.token_hex(32)).strip()
        if not re.fullmatch(r"[0-9a-f]{64}", password) or db == self.owner:
            raise InitError(f"{slot} 凭据或本机管理员与运行角色冲突")
        self.psql("postgres", f"""
SELECT 'CREATE ROLE {role} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS PASSWORD '
       || quote_literal('{password}') WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname='{role}')
\\gexec
SELECT 'CREATE DATABASE {db} TEMPLATE template0'
  WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname='{db}')
\\gexec
REVOKE ALL PRIVILEGES ON DATABASE {db} FROM PUBLIC;
GRANT CONNECT ON DATABASE {db} TO {role};
""")
        if self.psql(db, """
SELECT current_user=session_user AND NOT r.rolsuper AND NOT r.rolbypassrls
       AND NOT r.rolcreatedb AND NOT r.rolcreaterole AND NOT r.rolreplication
       AND NOT pg_has_role(current_user,d.datdba,'MEMBER')
FROM pg_roles r JOIN pg_database d ON d.datname=current_database() WHERE r.rolname=current_user;
""", user=role, password=password) != "t":
            raise InitError(f"{slot} 运行角色不满足最小权限")
        self.migrate(slot, db, role)
        self.verify(slot, db, role, password)
        if slot == "task":
            self.verify_task_rls(db, role, password)
        if slot == "meter":
            self.verify_meter_policy(db, role, password)
        self.write_dsn(slot, db, role, password)

    def write_dsn(self, name, db, role, password):
        dsn = "postgresql://" + role + ":" + quote(password, safe="") + "@/" + db + "?" + urlencode(
            {"host": str(self.state), "port": PORT, "sslmode": "disable"}) + "\n"
        if private_file(self.state / f"{name}.dsn", dsn) != dsn:
            raise InitError(f"{name} DSN 文件与隔离实例不一致")

    def migrate(self, slot, db, role):
        files, grants = STORES[slot]
        scripts = [(Path(f).name, (SCHEMA / f).read_text()) for f in files]
        if slot == "tariff":
            scripts.insert(0, ("tariff-prerequisite", "CREATE EXTENSION btree_gist;"))
        if grants:
            scripts.append(("runtime-grants", grants))
        if slot == "meter":
            name = "grant_meter_task_runtime.sql"
            scripts.append((name, (SCHEMA / name).read_text()))
        self.psql(db, """
CREATE SCHEMA IF NOT EXISTS local_governance_migration;
REVOKE ALL ON SCHEMA local_governance_migration, public FROM PUBLIC;
CREATE TABLE IF NOT EXISTS local_governance_migration.history (
  name text PRIMARY KEY, digest text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now());
""", transaction=True)
        actual = self.psql(db, "SELECT name || '=' || digest FROM local_governance_migration.history ORDER BY name;")
        stored = dict(line.split("=", 1) for line in actual.splitlines())
        plan = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in scripts}
        if any(plan.get(name) != digest for name, digest in stored.items()):
            raise InitError(f"{slot} 已应用迁移与当前源码不一致；未修改业务 schema")
        pending = []
        for name, text in scripts:
            if name not in stored:
                pending.append(migration_text(text))
                pending.append(f"INSERT INTO local_governance_migration.history VALUES ('{name}', '{plan[name]}');")
        if pending:
            self.psql(db, "\n".join(pending) + "\n", transaction=True, variables=(f"runtime_role={role}",))

    def verify(self, slot, db, role, password):
        namespace, table = {
            "task": ("task_runtime", "commands"), "meter": ("meter", "ledger"),
            "tariff": ("task_tariff", "versions"), "bounds": ("execution_caps", "attestations"),
            "material": ("task_material", "access_facts"),
        }[slot]
        mode = "has" if slot in ("task", "meter") else "NOT has"
        rls = "AND relrowsecurity AND relforcerowsecurity" if slot in ("task", "meter", "material") else ""
        probe = f"""
SELECT has_schema_privilege('{namespace}','USAGE') AND NOT has_schema_privilege('{namespace}','CREATE')
   AND NOT has_schema_privilege('local_governance_migration','USAGE')
   AND has_table_privilege(oid,'SELECT') AND {mode}_any_column_privilege(oid,'INSERT')
   AND NOT has_any_column_privilege(oid,'UPDATE') AND NOT has_table_privilege(oid,'DELETE,TRUNCATE,TRIGGER')
   AND NOT pg_has_role(current_user, relowner, 'MEMBER') AND relpersistence='p' {rls}
FROM pg_class WHERE oid=to_regclass('{namespace}.{table}');
"""
        if self.psql(db, probe, user=role, password=password) != "t":
            raise InitError(f"{slot} 数据库角色/RLS 检查失败")

    def verify_meter_policy(self, db, role, password):
        # 能锁账户不等于能改账户：每次复跑都核对禁止写入的限制性策略仍绑定该角色。
        probe = """
SELECT has_column_privilege('meter.accounts','id','UPDATE')
   AND NOT has_column_privilege('meter.accounts','hard_limit','UPDATE')
   AND NOT has_any_column_privilege('meter.accounts','INSERT')
   AND NOT has_table_privilege('meter.accounts','DELETE,TRUNCATE,TRIGGER')
   AND EXISTS (SELECT 1 FROM pg_policy p JOIN pg_class c ON c.oid=p.polrelid
       JOIN pg_roles r ON r.rolname=current_user
       WHERE c.oid='meter.accounts'::regclass AND c.relrowsecurity AND c.relforcerowsecurity
         AND r.oid=ANY(p.polroles) AND p.polname='task_runtime_account_lock_only'
         AND NOT p.polpermissive AND p.polcmd='w' AND pg_get_expr(p.polwithcheck,c.oid)='false');
"""
        if self.psql(db, probe, user=role, password=password) != "t":
            raise InitError("METER 预算账户行锁权限或禁止改写策略检查失败")

    def verify_task_rls(self, db, role, password):
        # 仅在隔离库的未提交事务中验证：本租户读到自己的行，切换租户和空上下文均读不到。
        marker = "rls-probe-" + secrets.token_hex(8)
        sql = f"""
BEGIN;
SET LOCAL control_plane.tenant_id = '{marker}';
INSERT INTO task_runtime.configs (tenant, environment, employee, id, version_id, digest, device, lane,
                                  expires_at, profile)
VALUES ('{marker}', 'local', 'probe', '{marker}', 'v1', 'sha256:' || repeat('0',64),
        'probe', 'local', now()+interval '1 minute', '{{}}');
SELECT count(*)=1 FROM task_runtime.configs WHERE id='{marker}';
SET LOCAL control_plane.tenant_id = 'other-rls-probe';
SELECT count(*)=0 FROM task_runtime.configs WHERE id='{marker}';
SET LOCAL control_plane.tenant_id = '';
SELECT count(*)=0 FROM task_runtime.configs WHERE id='{marker}';
ROLLBACK;
"""
        if self.psql(db, sql, user=role, password=password).splitlines() != ["t", "t", "t"]:
            raise InitError("TASK 租户 RLS 实测不通过")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-bin", type=Path, required=True, help="包含 PostgreSQL 二进制的绝对目录")
    parser.add_argument("--enroll-material-source", nargs=4, metavar=("TENANT", "ENV", "LANE", "SOURCE"),
                        help="为已确认的材料授权源登记独立数据库角色；不会发布授权事实")
    parser.add_argument("--enroll-bounds-publisher", nargs=4, metavar=("TENANT", "ENV", "LANE", "PROFILE_DIGEST"),
                        help="登记已批准的精确配置及其执行上界发布身份；不会发布或恢复证明")
    args = parser.parse_args()
    os.umask(0o077)
    if not args.pg_bin.is_absolute() or not all((args.pg_bin / t).is_file() for t in ("psql", "pg_ctl", "initdb")):
        raise InitError("请指定包含 psql、pg_ctl 和 initdb 的绝对目录")
    parent = ROOT / ".dashu-local-runtime"
    state = parent / "gdb"
    if len(os.fsencode(state / f".s.PGSQL.{PORT}")) >= 104:
        raise InitError("项目路径太长，无法在隔离目录绑定 Unix socket")
    private_dir(parent)
    private_dir(state)
    lock_path = state / "init.lock"
    with os.fdopen(os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        cluster = Cluster(args.pg_bin, state)
        cluster.start()
        try:
            for slot in STORES:
                try:
                    cluster.provision(slot)
                except InitError as exc:
                    raise InitError(f"{slot.upper()}：{exc}") from None
                print(f"[数据库] {slot.upper()} 迁移与基础权限已核验")
            cluster.verify_isolation()
            print("[数据库] 五个运行角色的数据库连接权限已隔离")
            if args.enroll_material_source:
                role = cluster.enroll_material_source(args.enroll_material_source)
                print(f"[数据库] 材料源身份 {role} 已核验；私有 DSN：{state / (role + '.dsn')}")
                print("[数据库] 未写入材料授权事实，实际来源仍须接入。")
            if args.enroll_bounds_publisher:
                role = cluster.enroll_bounds_publisher(args.enroll_bounds_publisher)
                print(f"[数据库] 执行上界发布身份 {role} 已核验；私有 DSN：{state / (role + '.dsn')}")
                print("[数据库] 未发布、续期或恢复任何执行上界证明。")
        finally:
            cluster.stop()
    print("[数据库] 隔离实例已停止，数据保留；已装配受限计量角色，未启动 Governance。")


if __name__ == "__main__":
    try:
        main()
    except (InitError, OSError, subprocess.TimeoutExpired) as exc:
        message = str(exc) if isinstance(exc, InitError) else type(exc).__name__
        raise SystemExit(f"[数据库初始化失败] {message}") from None
