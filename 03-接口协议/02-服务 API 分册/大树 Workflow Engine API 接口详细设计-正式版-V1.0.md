# 大树 Workflow Engine API 接口详细设计-正式版-V1.0

> **领域服务拆分口径（优先适用）：** 目标不再部署综合 Governance 服务。按总体方案 §2 收敛为十二个核心部署单元：任务中心含计划调度，资源管理含资源、发布和评测，企业集成含办公与通知，企业知识含知识访问与上下文，研发协作含项目（代码索引能力本期延期，集中索引服务/模块与协调仅保留目标宿主归属，见总体方案 §13.3.3 与接口评审状态清单，`startIndexRun` 仅作兼容记录、不注册不调用）；控制面直连宿主，领域权威及 API 保持独立。设计态对象判权归统一权限，权限、审批、审计优先复用企业权威。原工程、代码符号、配置和实测记录均属于迁移前基线，实际宿主装配接线与身份受众切换尚未实施。详见总体方案 V3.5 §2、§6、图 2B 及分服务 API。

**内部 HTTP v1｜协议版本：V1.0 正式版｜定版日期：2026-12-26｜设计状态：已定稿（2026-12-27）｜所有者：Workflow Engine**

**定稿确认。** 2026-12-27 确认现行九项正式 API 及共同设计约束为已定稿基线；后续以该设计进入跨服务联签、机器契约同步和故障验收。单列候选和待签条件仍按原门禁办理，不因设计定稿而冻结、启用或视为验收通过。

**定版决定。** 本分册以 §2.0 的九项操作为正式协议目录，作为开发、联调和验收的设计依据。正式范围以本分册为准，不从机器评审稿反推。原事实查证、绑定前读权、正式输入、取消与恢复竞争、运行超时及写入排空的修订纳入 W1 联签依据；其中待签的路由、字段、错误码和授权规则不因本次定版而生效。

**效力与范围。** 正式版确定 §2.1–§2.9 的九项接口及其共同约束。§4.1–§4.2 细化九项规则，其中明确待签的参数、错误码及跨域条件不提前生效。§1A、§2.10–§2.12、§2A 和 §4.3–§4.10 为单列增量或验收条件，不扩大正式范围。正式设计不等于契约冻结、生产接线或发布许可。

**机器稿与正式范围的对应关系。** `openapi.workflow-engine.v1.yaml` 是九项加原事实查证的十项联评稿；`openapi.workflow-engine.target.v1.yaml` 再加能力批查，共十一项。两份均为评审稿，不能整体当作正式版发布清单。仅 §2.0 的九项列入正式设计，目标 DEBUG `scope` 是字段扩展，不增加路由。

实施状态：`../../../dashu-ai-services/execution/dashu-workflow-engine` 已装配九项内部 HTTP 路由、后台队列与持久仓，现行机器评审稿的覆盖范围见上文。隔离 PostgreSQL 19.0 与真实回环 HTTP 监听已验证；身份、治理、定义及对象端口使用测试替身。截至 2026-12-24，独立入口 `cmd/workflow-engine`、静态配置校验及装配预检已存在；默认构建未注入生产权威适配器时拒绝启动。正式宿主仅装配本地检查点调度，受管 MCP 候选调度尚未与其合并；真实跨域授权、资源调用、生产就绪及部署仍未验收。

依据[工作流引擎专项 §5–7](<../../01-技术方案/大树工作流引擎技术方案-正式版-V1.0.md>)、[接口与事件设计规范](<../../02-约束规范/03 - 接口与事件设计规范 V1.3.md>)、[统一错误码](<../../02-约束规范/05 - 平台统一错误码规范 V1.2.md>)和[任务中心 API §5.0](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)。草稿、封存和发布见独立的[Workflow Definition API](<大树 Workflow Definition API 接口详细设计-正式版-V1.0.md>)。

**W1 冻结前置条件（2026-12-26 修订，待联签）。** 九项保持正式设计范围；W1 正式链路必须同时签认 §2.10 原事实查证、§4.5.1 绑定前读权、Definition 的 EXECUTION_READ/VERSION、任务中心的 RELEASE INPUT_READ、§4.8 竞态及超时、§4.9C 写入排空、§4.5.1 未绑定取消、§4.5.3.1 成果原意图证据端及成果 A0 写入与接纳契约。以下修订优先于旧样本和历史记录。缺任一项不得冻结 W1 正式链路；§2.11–§2.12 及 W3 不并入此次门禁。

## 1. 边界与通用合同

- 任务中心（任务协调）先受理根任务、锁定输入和发布/调试依据，再以服务身份派发。引擎不创建根任务、不受理浏览器传来的 DSL、不经由 Dify，不把节点完成当审批。Engine 是运行、节点、事件、检查点和调用回执的权威；任务中心是根任务状态及派发决策的权威，审批服务持有审批决定。
- 除节点能力只读接口外，初版各路由只允许 任务中心 的对应工作负载访问。对外查询、取消和调试经 任务中心 验证用户权限后转成内部命令；BFF 不透传任意引擎路径或运行正文。Workflow Definition 可读取能力说明，不可派发。引擎只从 Definition 读不可变版本，只从获准的网关及资源适配器调用资源；`task_id`、`attempt_id`、`run_id`、命令 `operation_id` 不混用。
- `workflow_id,version_id,run_id,operation_id,node_execution_id,checkpoint_id` 为 UUID 字符串；`task_id,attempt_id` 按 任务中心 的非空业务标识接收，不假定同格式；`Ref` 是不可解析的非空业务引用。摘要为 `sha256:` 加 64 位小写十六进制。所有时间为 UTC RFC 3339；`execution_epoch`、`event_seq` 是十进制字符串，前者严格递增且不回退，后者按运行单调递增。字段默认必填且不可空；`?` 可省略，`| null` 必须返回字段但允许空。
- 普通响应 `{"code":0,"message":"success","data":{}}`；HTTP 错误 `data:null`，登记错误码为整数。异步运行失败仍可被 `200` 成功查到；错误事实通过 `failure_code`（登记整数）和安全描述展示，不改查询 HTTP 状态。JSON 严格校验请求、拒绝未知字段；新增可选响应字段可忽略。所有响应 `Cache-Control: no-store`。入口层 `405` 是无正文的协议例外，见 §4.2。

| 请求头 | 线上类型/格式 | 必填性与来源 |
|---|---|---|
| `Authorization` | `Bearer <token>` | 所有路由必带；验证工作负载、受众和动作，按对象核验作用域、任务和必要委托；不信任未验证身份头 |
| `X-Request-ID` | 字符串 | 可选；缺省或不合法时依规范生成；所有响应通过同名头返回 |
| `traceparent` | W3C 字符串 | 可选，缺省或不合法时按规范重建 |
| `tracestate` | W3C 字符串 | 可选；只随合法追踪上下文接受，不记录敏感值 |
| `Content-Type` | `application/json` | 有 Body 的 `POST` 必填 |
| `Idempotency-Key` | 非空不透明字符串 | Start、Cancel、Resume 必填；由 任务中心 为同一次动作生成并保留原键 |

**幂等。** 以租户、环境、稳定服务调用方和操作类型为范围，规范化摘要绑定路径、目标、输入、版本、纪元条件等业务字段；不含可刷新的认证头或追踪头。重放先鉴权，再查原键，同键同参返回原回执，同键异参 `409002`。Start 还有 `(tenant, environment, task_id, attempt_id)` 唯一约束：同尝试换键一律 `409001`，即使绑定相同也不登记别名、不返回原回执。建议普通命令回执至少保留 7 天并覆盖最大重试/恢复窗口，派发唯一约束至少保持至 任务中心 不再派发该尝试；不能仅靠 HTTP 幂等键有效期防重复。未确认的副作用或恢复记录不得按短期缓存清理。

### 1.1 对象结构

| 对象 | 数据结构 |
|---|---|
| `Run` | `run_id,task_id,attempt_id,workflow_id,version_id,definition_digest,manifest_digest,purpose,state,execution_epoch,created_at,updated_at,deadline_at,result_ref:Ref或null,failure_code:integer或null,checkpoint_id:UUID或null,events_cursor:string`。`events_cursor` 为本快照之后的尾游标；状态与游标取同一一致性视图 |
| `CommandReceipt` | `operation_id,run_id,kind:START/CANCEL/RESUME,status:ACCEPTED或NOOP`；只表示命令已持久受理或无需再次执行，不代表运行终态 |
| `NodeExecution` | `node_execution_id,node_id,attempt`（正整数）、`iteration_path:string[]`、`state`（`PENDING/RUNNING/WAITING/SKIPPED/SUCCEEDED/FAILED/CANCELLED/RECOVERY_REQUIRED`）、`updated_at,result_ref:Ref或null,failure_code:integer或null`；仅 `SUCCEEDED` 且已有获权成果时可返回非空 `result_ref`；无节点权隐藏整条 |
| `RunEvent` | `event_seq,kind,occurred_at,execution_epoch,node_execution_id:UUID或null,state:string或null,failure_code:integer或null,evidence_ref:Ref或null`。`kind` 首批是 `RUN_STATE/NODE_STATE/CHECKPOINT/RESULT_AVAILABLE`；仅状态类型填 `state`，`RESULT_AVAILABLE` 必须有非空 `evidence_ref` 且须当前成果授权。无输入全文、凭据或上游报文 |
| `NodeCapability` | `type,node_version,config_schema`（JSON Schema 文档）、`input_ports:string[]`、`output_ports:string[]`、`supported_resource_kinds:string[]`、`availability:AVAILABLE或DISABLED`；Schema 方言需独立冻结，不携带执行代码、凭据或市场资源清单 |

### 1.2 状态与恢复边界

`QUEUED → RUNNING ↔ WAITING`；从可取消状态进入 `CANCELLING`，只有已经阻断后续派发和确认在途结果可处理时才进入 `CANCELLED`；否则保留 `RECOVERY_REQUIRED`。确认完成或失败后仅进入 `SUCCEEDED/FAILED`，终态不可恢复。未查清外部调用结果不得标为取消成功或普通失败，也不得换键重跑。`WAITING` 是已知可恢复等待，`RECOVERY_REQUIRED` 是结果或执行纪元待核对。是否在产品端表现为待审核或待核对，由 任务中心 按其契约映射，不把引擎状态值直接写到根任务。

## 1A. 全局接入、资源与运行安全（目标补充）

- 桌面、企业 Web 管理端及创作台不直接访问本服务。用户身份经控制面及 任务中心 验证；Engine 使用专属工作负载身份、原派发授权及节点调用意图提供的最小委托。浏览器会话、桌面原生令牌、Worker 凭证不可替代。运行状态与节点证据由 Engine 保存，根任务由任务中心、审批由审批服务、生效绑定由发布服务保存。
- 派发继续使用 §2.1 的确切版本、双摘要、输入快照、期限、用途及预算引用；资源版本和动作通过封存依赖清单及当前治理授权解析，不接受任意 URL、客户端凭证或浮动最新版本。按正式专项 §6.5、§9.2，普通业务 MCP 由标准工具节点按获准连接直调，不默认经 Higress，也不额外交换大树工具令牌；明确要求任务委托的资源才走适用的受管路径，模型走批准的模型网关路由；Skill 通过受管 Nacos 技术制品读取入口（锁定版本待验收），插件经私有制品库；Agent 通过受批准的受管 API 或下述 Harness 子任务。包或正文不经过领域服务转发。执行环境按租户、资源版本、摘要及授权范围缓存制品，每次加载复核当前权限和摘要；已下载副本不能承诺追回。Skill 不等同可执行插件，脚本按实际宿主能力及隔离策略开放。
- 每次受管外部发送之前持久记录原调用意图及请求摘要，以实际运行、节点、纪元、调用 ID 申请相应受众的委托；网关或目标受管入口再次在线检查实际动作、额度和撤权。依赖失败、取消或纪元失效禁止新发送；如已发送结果未确认，保留待核对状态并按原调用标识查证，不能换键重发。受理、执行结束与根任务终态分别核验。
- 正式范围仅 §2.1–§2.9。待签增量见 §2.10–§2.12；W2/W3 不在本版开放。

## 2. 正式接口详细设计（九项）

### 2.0 正式接口清单与验证状态（2026-12-26）

**正式协议 9 项，历史样本回放通过 9/9，契约冻结 0/9。** 本次定版未重新执行报文回放，修订后的机器稿须按原验收矩阵复验。 通过仅指两份机器评审稿中对应操作的样本校验：验证成功响应、显式错误响应拒绝 `code:0`，有正文的操作另验请求。真实鉴权、跨服务时序和生产验收仍待验证。公共门禁见 §4.4、§4.9。

| 正式接口 | 基础评审稿回放 | 目标评审稿回放 | 已通过的主要样本 | 待联签或实测 |
|---|---|---|---|---|
| §2.1 启动运行 `startWorkflowRun` | 通过 | 通过 | DEBUG 请求、202 回执、额外字段拒绝 | 原键竞争、派发绑定、输入及确切版本读取 |
| §2.2 运行详情 `getWorkflowRun` | 通过 | 通过 | 失败码、结果引用、事件游标、诊断结构 | 结果、检查点、诊断和事件分别判权 |
| §2.3 运行事件 `listWorkflowRunEvents` | 通过 | 通过 | 事件页、失败码、游标边界 | 一致水位、隐藏事件推进及撤权 |
| §2.4 节点轨迹 `listWorkflowNodeExecutions` | 通过 | 通过 | 节点 ID 往返、筛选、分页及失败码 | 逐节点可见性、稳定排序及成果脱敏 |
| §2.5 取消 `cancelWorkflowRun` | 通过 | 通过 | 请求、202 回执、通用回执允许取消 NOOP | 终态竞争、在途副作用、决定消费 |
| §2.6 恢复 `resumeWorkflowRun` | 通过 | 通过 | 请求、202 回执、通用回执拒绝恢复 NOOP | 安全 WAITING、检查点及纪元互斥 |
| §2.7 命令回执 `getWorkflowRunOperation` | 通过 | 通过 | 原回执、命令种类与状态组合 | 当前读权、原键重放及过期处理 |
| §2.8 能力目录 `listWorkflowNodeCapabilities` | 通过 | 通过 | 目录页、非空修订及游标边界 | 真实能力登记、修订变化后重建分页 |
| §2.9 节点调用证明 `verifyWorkflowNodeProof` | 通过 | 通过 | ISSUE 请求、证明响应、额外字段拒绝 | 实际身份、调用意图、租约及撤权 |

上表保存历史回放口径。现行工作区未找到历史 `implement-workflow-engine/check_workflow_api.py`；本次对当前双档机器稿的独立复验、覆盖与限制见 §4.11，不沿用历史结果推断当前动态门禁已通过。

### 2.1 受理运行 · `startWorkflowRun`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-runs`
- 调用方：任务中心 派发身份，授权检查绑定根任务、派发尝试、业务主体、环境与用途。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |
| `Idempotency-Key` | `Ref` | 是 | minLength=1；maxLength=128 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：通用头、`Content-Type`、`Idempotency-Key`；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Body | `Ref` | 是 | minLength=1；maxLength=128 |
| `attempt_id` | Body | `Ref` | 是 | minLength=1；maxLength=128 |
| `workflow_id` | Body | string / uuid | 是 | format=uuid |
| `version_id` | Body | string / uuid | 是 | format=uuid |
| `definition_digest` | Body | `Digest` | 是 | — |
| `manifest_digest` | Body | `Digest` | 是 | — |
| `input_snapshot_ref` | Body | `Ref` | 是 | minLength=1；maxLength=128 |
| `deadline_at` | Body | string / date-time | 是 | format=date-time |
| `purpose` | Body | `DEBUG` / `RELEASE` | 是 | — |
| `dispatch_grant_ref` | Body | `Ref` | 是 | minLength=1；maxLength=128 |
| `budget_ref` | Body | `Ref` | 按 Schema 条件 | minLength=1；maxLength=128 |
| `release_ref` | Body | `Ref` | 按 Schema 条件 | minLength=1；maxLength=128 |

- Path/Query 无。

- Body：`task_id,attempt_id,workflow_id,version_id,definition_digest,manifest_digest,input_snapshot_ref:Ref,deadline_at,purpose:DEBUG或RELEASE,dispatch_grant_ref:Ref,budget_ref?:Ref,release_ref?:Ref`。

**响应约定**

- 成功响应：`202 data=CommandReceipt`，`Location` 指向 §2.7 原命令，并可由 `run_id` 查运行。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：原键竞争、派发绑定、输入及确切版本读取。

本版不接受 `scope`。

正式运行必须有 `release_ref` 且对应当前许可派发的激活版本；

调试必须为 DEBUG 版且不得给 `release_ref`。

涉及受预算约束资源时 `budget_ref` 必填。

`dispatch_grant_ref` 是 任务中心 的启动授权，只能走其 WORKFLOW 在线验权 `DISPATCH` 阶段，绑定作用域、主体、尝试、版本、输入及期限。

此时不存在 `run_id`，不申请节点网关委托。

运行接纳后，在节点调用意图已持久化并带确切运行、纪元和调用 ID 时，才向 Identity 申请最小范围短期委托。

引擎不接受用户自报身份或供应商令牌。

接纳阶段校验权威派发绑定、引用和用途；

持久写入运行、命令及初始事件后才回 `202`。

任务中心持久绑定原任务、尝试和 `run_id` 后，Engine 才能按 §4.1 读取封存版本及原输入；

未绑定不得加载执行内容或调度。

Engine 读取后复核两个摘要、校验输入及编译，运行时逐次验权；

读权不可证时不进入节点执行。

已知版本用途/派发冲突 `409001`；

已撤权 `403001`，身份依赖不可用 `503002`；

不得因超时创建新任务或新引擎运行尝试。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `202`；响应体见本接口定义。

```http
POST /internal/v1/workflow-runs HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "task_id": "task_id_demo_001",
  "attempt_id": "attempt_id_demo_001",
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "input_snapshot_ref": "input_snapshot_ref_demo_001",
  "deadline_at": "2026-12-26T12:00:00Z",
  "purpose": "DEBUG",
  "dispatch_grant_ref": "dispatch_grant_ref_demo_001"
}
```

### 2.2 查询运行 · `getWorkflowRun`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-runs/{run_id}`
- 调用方：任务中心 运行查询身份，按根任务、尝试、对象以及当前访问授权核验。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `run_id` | Path | string / uuid | 是 | format=uuid |

**响应约定**

- 成功响应：`200 data=Run`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：结果、检查点、诊断和事件分别判权。

Query/Body 无。

结果或检查点无查看资格时对应引用去除（返回 `null`），状态仍按可见范围提供。以上是普通视图；W1 接纳专用视图及其独立身份见 §4.5.3.2，未联签不启用，不改变普通视图报文。

运行不可见 `404001`。

`events_cursor` 可在事件保留边界失效时用来重新建立基线，不触发新运行。

正式版不返回 `scope`。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/workflow-runs/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
```

### 2.3 增量读取运行事件 · `listWorkflowRunEvents`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-runs/{run_id}/events`
- 调用方：任务中心 事件消费身份。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `run_id` | Path | string / uuid | 是 | format=uuid |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | `AvailableCursor` | 否 | 以身份、作用域、权限修订、目标和筛选绑定的防篡改游标；越过保留窗口返回 409001。 |

- Query：`cursor?:string`、`limit?:integer`（建议默认 50、最大 100）；

- 无 Body。

**响应约定**

- 成功响应：`200 data={items:RunEvent[],next_cursor:string或null,resume_cursor:string}`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：一致水位、隐藏事件推进及撤权。

按 `event_seq` 升序读取，`cursor` 为排他起点；

首次缺省从当前运行仍可回放的最早事件开始。

`next_cursor` 仅有更多历史页时返回；

`resume_cursor` 是扫描水位，即使无更新也返回，用于下一轮轮询。

游标与运行、读取身份和可见范围绑定；

不能跨运行或读取主体使用。

保留边界越过原游标返回 `409001`，客户端重读 §2.2 后从 `events_cursor` 恢复；

旧事件不保证能补回。

推送与 SSE 不作为 W1 依赖。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-runs/00000000-0000-4000-8000-000000000001/events HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
X-Content-Type-Options: nosniff
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "items": [],
    "next_cursor": "next_cursor_demo_001",
    "resume_cursor": "resume_cursor_demo_001"
  }
}
```

### 2.4 查询节点执行 · `listWorkflowNodeExecutions`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-runs/{run_id}/node-executions`
- 调用方：任务中心，要求可看该运行的节点轨迹。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `run_id` | Path | string / uuid | 是 | format=uuid |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | `AvailableCursor` | 否 | 以身份、作用域、权限修订、目标和筛选绑定的防篡改游标；越过保留窗口返回 409001。 |
| `node_id` | Query | `DefinitionNodeId` | 否 | 原封存定义的节点 ID，逐字符匹配，不适用 Ref 限制。；minLength=1 |

- Query：`node_id?:string,limit?:integer,cursor?:string`，分页建议同 §2.3；

- 无 Body。

**响应约定**

- 成功响应：`200 data={items:NodeExecution[],next_cursor:string或null}`，按不可变 `(created_at,node_execution_id)` 稳定分页，保留当前读取视图允许的每次迭代和尝试。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：逐节点可见性、稳定排序及成果脱敏。

运行中的状态更新不重新排页。

它不是正文和成果下载接口。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-runs/00000000-0000-4000-8000-000000000001/node-executions HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
X-Content-Type-Options: nosniff
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "items": [],
    "next_cursor": "next_cursor_demo_001"
  }
}
```

### 2.5 受理取消 · `cancelWorkflowRun`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-runs/{run_id}/cancellations`
- 调用方：任务中心 持已验证取消决策。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |
| `Idempotency-Key` | `Ref` | 是 | minLength=1；maxLength=128 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：通用头、`Content-Type`、`Idempotency-Key`；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `run_id` | Path | string / uuid | 是 | format=uuid |
| `cancel_decision_ref` | Body | `Ref` | 是 | minLength=1；maxLength=128 |
| `expected_execution_epoch` | Body | `Decimal` | 是 | 正十进制 int64 字符串；服务另校验数值上界。；maxLength=19 |

- Query 无。

- Body：`cancel_decision_ref:Ref,expected_execution_epoch`。

**响应约定**

- 成功响应：新命令 `202 data=CommandReceipt` 并带 §2.7 `Location`。
- 成功响应：纪元匹配且已经 `CANCELLING` 或 `CANCELLED` 时返回 `200 NOOP` 并记录本次回执，不另派取消。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：终态竞争、在途副作用、决定消费。

新键命令先核对目标纪元，旧纪元 `409001`；

其他终态 `409001`。

取消受理禁止继续派发新节点，但不承诺立刻停止在途调用；

不得用取消操作代替外部回执核对。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/workflow-runs/00000000-0000-4000-8000-000000000001/cancellations HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "cancel_decision_ref": "cancel_decision_ref_demo_001",
  "expected_execution_epoch": "1"
}
```

### 2.6 受控恢复 · `resumeWorkflowRun`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-runs/{run_id}/resumptions`
- 调用方：任务中心 持权威恢复决策。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |
| `Idempotency-Key` | `Ref` | 是 | minLength=1；maxLength=128 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：通用头、`Content-Type`、`Idempotency-Key`；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `run_id` | Path | string / uuid | 是 | format=uuid |
| `checkpoint_id` | Body | string / uuid | 是 | format=uuid |
| `expected_execution_epoch` | Body | `Decimal` | 是 | 正十进制 int64 字符串；服务另校验数值上界。；maxLength=19 |
| `decision_ref` | Body | `Ref` | 是 | minLength=1；maxLength=128 |

- Query 无。

- Body：`checkpoint_id,expected_execution_epoch,decision_ref:Ref`。

**响应约定**

- 成功响应：事务内消费一次恢复决定，分配新执行纪元、写恢复命令与事件，然后 `202 data=CommandReceipt` 和 §2.7 `Location`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：安全 WAITING、检查点及纪元互斥。

W1 仅安全 `WAITING` 可通过本接口恢复；

`RECOVERY_REQUIRED` 即使已取得原调用证据，也不得直接调用本接口，须按 §4.8 独立完成治理对账与后续扩展评审；

校验检查点绑定原版本/输入、当前治理决定、回执、截止及未撤销权限。

新纪元下的节点委托须在可信调用意图成立之后重新申请，旧纪元的委托不能使用。

过期检查点、无法证实副作用、已消费决定、取消竞争或终态 `409001`。

恢复后需重载时按 §4.1 使用新纪元重新核验读权。

不得通过本接口修改输入或选择另一版本，不提供单节点强制重跑。

W1 本地根图切片只受理无受管调用、无成果写入意图的 `WAITING`。

小型内部检查点对象仓已使用专用数据库连接及 AES-256-GCM 实现持久读回；

两个独立测试进程使用原对象与原纪元完成暂停、退出、恢复。

未知密钥、损坏对象或跨坐标引用拒绝恢复且不消费决定。

生产密钥管理和真实跨域授权仍待验收。

检查点状态体与运行、原纪元、版本双摘要和输入引用绑定；

恢复事务选择最后一个本纪元检查点，新纪元只执行剩余节点，不重放已完成前缀。

未接入原调用和成果对账前，`RECOVERY_REQUIRED` 不受理恢复；

已有同键回执仍须通过当前治理授权才可读回。

**内部成果对账与恢复 API 不同。** 本地基础根图成果写入响应未知时，内部编程接口可凭原字节摘要、成果服务的不可变提交证明、治理决定和原执行纪元收口为 `SUCCEEDED`，不补写成果、不重派节点。证据不足、有外部调用或取消已受理时不发布。该能力不新增 HTTP 路径、不扩大 `resumeWorkflowRun` 的受理范围，也不通过 `getWorkflowRunOperation` 暴露 `RECONCILE_RESULT` 内部回执及证明。已发布的成果仍走现有可见性规则，生产权威适配待联调。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `202`；响应体见本接口定义。

```http
POST /internal/v1/workflow-runs/00000000-0000-4000-8000-000000000001/resumptions HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "checkpoint_id": "00000000-0000-4000-8000-000000000001",
  "expected_execution_epoch": "1",
  "decision_ref": "decision_ref_demo_001"
}
```

### 2.7 查询命令回执 · `getWorkflowRunOperation`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-run-operations/{operation_id}`
- 调用方：任务中心，要求有对应操作及运行访问范围。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | string / uuid | 是 | format=uuid |

**响应约定**

- 成功响应：`200 data=CommandReceipt`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：当前读权、原键重放及过期处理。

Query/Body 无。

`operation_id` 只在引擎命令域解析，不是 任务中心 的受理操作。

未拿到 ID 时，仅在当前授权有效且符合原键重放条件时重放；

否则保持待核对，不换键、不推定未受理。

§2.10 待签查证接口不能作为正式依赖。

进度及最终证据读 §2.2、§2.3。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-run-operations/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
X-Content-Type-Options: nosniff
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "00000000-0000-4000-8000-000000000001",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "kind": "START",
    "status": "ACCEPTED"
  }
}
```

### 2.8 读取节点能力 · `listWorkflowNodeCapabilities`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-node-capabilities`
- 调用方：Workflow Definition、控制面 BFF 的只读服务身份；

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | `AvailableCursor` | 否 | 以身份、作用域、权限修订、目标和筛选绑定的防篡改游标；越过保留窗口返回 409001。 |
| `type` | Query | `Ref` | 否 | minLength=1；maxLength=128 |

- Path 无。

- Query：`type?:string,limit?:integer,cursor?:string`；

- 无 Body。

**响应约定**

- 成功响应：`200 data={registry_revision:string,items:NodeCapability[],next_cursor:string或null}`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：真实能力登记、修订变化后重建分页。

按当前环境及功能范围返回。

按 `type,node_version` 稳定排序，游标绑定注册表修订，修订变化重读。

它不是市场资源搜索 API，也不承诺资源调用资格；

注册表通过能力审核才能把对应版本用于发布、编译和调度。

目标实现由实际装配的节点执行器、编译器兼容性、环境开放策略及调用者当前授权共同产生目录，不以设计列表替代运行能力。

对已知但未准入节点返回 `DISABLED`（仅在有权发现时）；

未能读取权威事实返回依赖错误，不返回假空或沿用旧正向缓存。

`registry_revision` 必须标识一致的能力快照/视图，分页游标绑定授权范围、筛选、修订及最后 `(type,node_version)` 组合；

不得只按 type 递进而漏掉同类型多个版本，修订不一致按 `409001` 重读。

Definition、创作台、引擎编译与调度同验。

既有 `workflow-local-v1` 常量及只按 type 游标属于本地单版本切片，未完成上述改造前不开放多版本目录或受管 MCP。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-node-capabilities HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
X-Content-Type-Options: nosniff
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "registry_revision": "registry_revision_demo_001",
    "items": [],
    "next_cursor": "next_cursor_demo_001"
  }
}
```

### 2.9 在线核对节点调用证明 · `verifyWorkflowNodeProof`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-node-proof-verifications`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |
| `Content-Type` | 见原约定 | 见原约定 | 通用头和 `Content-Type` |

- 适用约定：通用头和 `Content-Type`；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `phase` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `authorization_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `task_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `attempt_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `run_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `node_execution_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `execution_epoch` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `version_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `invocation_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `resource_version_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `action` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `tool_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |

- Body：`phase,authorization_ref,task_id,attempt_id,run_id,node_execution_id,execution_epoch,version_id,invocation_id,resource_version_ref,action,tool_ref?`；

**响应约定**

- 成功响应：`200 data` 回显校验后的字段，并返回 `execution_subject_ref`（Engine 已登记的持有工作负载引用）和 `checked_at`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.v1.yaml`；原分册的阶段和分支约束仍适用。

**正式设计｜两份评审稿样本回放通过｜未冻结。** 待验：实际身份、调用意图、租约及撤权。

仅 任务中心 专用受信工作负载可读，供其处理 Identity 的节点委托签发、兑换和预上游验权请求；

不允许 BFF 调用。

Path/Query 无，只读不需幂等键。

工具调用时 `tool_ref` 必填。

`phase` 仅由受信 任务中心 传入：`ISSUE`、`EXCHANGE` 要求原意图尚为 `INTENT`；

`VERIFY` 要求同一原调用已持久登记为 `DISPATCHED` 且尚未确认结果。

节点租约过期、已结束或进入待核对均不得继续返回正向证明。

`authorization_ref` 是 Engine 持久调用意图后生成、受众限定的非秘密业务引用。

核对当前运行/节点、纪元、受管的持有工作负载绑定、调用意图及资源/动作，不能把历史记录当作当前仍准。

取消、过期、纪元不符或不允许再发出时 `403001`，不可见 `404001`，状态存储不可用 `503001`。

此检查既不授权最终物理发送、不代替撤权复核，也不创建二次调用。

**调用示例**

按 `openapi.workflow-engine.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-node-proof-verifications HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
Content-Type: application/json

{
  "phase": "ISSUE",
  "authorization_ref": "authorization_ref_demo_001",
  "task_id": "task_id_demo_001",
  "attempt_id": "attempt_id_demo_001",
  "run_id": "00000000-0000-4000-8000-000000000001",
  "node_execution_id": "00000000-0000-4000-8000-000000000001",
  "execution_epoch": "1",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "invocation_id": "invocation_id_demo_001",
  "resource_version_ref": "resource_version_ref_demo_001",
  "action": "action_demo_001"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
X-Content-Type-Options: nosniff
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "phase": "ISSUE",
    "authorization_ref": "authorization_ref_demo_001",
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "node_execution_id": "00000000-0000-4000-8000-000000000001",
    "execution_epoch": "1",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "invocation_id": "invocation_id_demo_001",
    "resource_version_ref": "resource_version_ref_demo_001",
    "action": "action_demo_001",
    "execution_subject_ref": "execution_subject_ref_demo_001",
    "checked_at": "2026-12-26T12:00:00Z"
  }
}
```

## 2.10–2.12 待签增量（不计入正式九项）

以下两条候选路由和一项字段扩展均未生效。独立监听的成果原意图证据端见 §4.5.3.1，另行联签，不纳入两份引擎业务机器稿。基础评审稿 10/10、目标评审稿 11/11 为修订前已列样本记录，不代表增量获准。本次绑定前读权、命令未提交证明、排空证据、取消竞态及 408003 须重新回放和联验；未绑定取消、成果证据端、节点结果及版本读权见全产品验收清单 P1-10-26–34。第十项未联签前，不能用它替代 §2.7 或绕过原键限制。

| 增量 | 基础评审稿回放 | 目标评审稿回放 | 已通过的主要样本 | 待联签或实测 |
|---|---|---|---|---|
| §2.10 原事实查证 `getWorkflowRunDispatchReceipt` | 通过 | 通过 | 派发与命令两模式、原绑定、跨字段语义反例 | 第十项联签、A10 判权、提交与关闭互斥 |
| §2.11 能力批查 `checkWorkflowNodeCapabilities` | 不适用 | 通过 | 请求、结果、重复项及错误码反例 | Definition 专用身份、版本摘要与沙箱实测 |
| §2.12 DEBUG 范围 `scope`（字段） | 不适用 | 通过 | GRAPH、NODE、节点路径与分档约束 | 可信快照、范围授权及单节点调度 |

### 2.10 原派发及原命令查证 · `getWorkflowRunDispatchReceipt`（W1 新增评审操作）

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-run-dispatch-receipts`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workloadBearer`。 |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Query | `Ref` | 是 | minLength=1；maxLength=128 |
| `attempt_id` | Query | `Ref` | 是 | minLength=1；maxLength=128 |
| `run_id` | Query | string / uuid | 条件 | 命令模式必填；派发模式禁止 |
| `command_kind` | Query | `CANCEL` / `RESUME` | 条件 | 与 `run_id`、`decision_ref` 全有或全无 |
| `decision_ref` | Query | `Ref` | 条件 | 命令模式取原决定；取消来自原 `cancel_decision_ref`，不是新字段或新决定 |

**响应约定（W1 待签）**

- `200` 响应使用通用成功信封。派发模式 `data` 固定含 `task_id,attempt_id,status,receipt,binding,checked_at`；只有 `ACCEPTED` 返回原 Start 回执和完整绑定，其余状态两字段均为 null。见 §4.5.1 的状态与负证条件。
- 命令模式 `data` 固定含 `task_id,attempt_id,run_id,command_kind,decision_ref,status,receipt,expected_execution_epoch,checked_at`；只有 `RECORDED` 返回原命令回执和原预期纪元，其余状态两字段均为 null。见 §4.9B–§4.9C 的原决定判权、证据保留和封闭条件。
- 封闭证明仅按 §4.9C 的适用范围返回；未确认判权或依赖失败返回协议错误，不以 `200 UNKNOWN` 掩盖错误。`UNKNOWN` 不授权重派或重发。

**行为与补充说明**

- 补充表来源：`openapi.workflow-engine.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**待签增量｜两份评审稿样本回放通过｜未冻结。** 待验：第十项联签、A10 判权、提交与关闭互斥。

`GET /internal/v1/workflow-run-dispatch-receipts`，仅任务中心事实查证专用身份；

必填 Query `task_id,attempt_id`，无 Body、无幂等头。

默认查询 Start；

成组提供 `run_id,command_kind,decision_ref` 时查原取消／恢复命令。

判权、分支和保留规则见 §4.5.1、§4.7、§4.9B–§4.9C。

两个查询模式均不授执行许可。

**调用示例**

按 `openapi.workflow-engine.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/workflow-run-dispatch-receipts?task_id=task_id_demo_001&attempt_id=attempt_id_demo_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <workload-token>
```

### 2.11 目标能力批查 · `checkWorkflowNodeCapabilities`（待签）

**与 Definition 目标契约的分工：** 上述 GET 为早期线规；目标候选新增只读 `POST /internal/v1/workflow-node-capability-checks`，仅 Definition 专用服务身份可调用。无 Path/Query、不需幂等键；Body `{components:[{type,node_version,contract_digest}]}`（1–100 个互异键），目标环境取受信上下文。`200 data={engine_revision,items:[{type,node_version,contract_digest,handler,environment,sandbox}]}` 按输入顺序逐项回显；结果必须与请求同长度、同顺序、全量匹配键，不得缺项、重复或补项。`handler`、`environment` 只接受 `PASS/FAIL`，没有同摘要兼容处理器为 `handler:FAIL`；仅在权威组件声明及当前策略确认无需沙箱时返回 `sandbox:NOT_APPLICABLE`，代码组件或策略要求沙箱时只返回 `PASS/FAIL`。任一项权威事实未知返回整批 `503002/503003`，不得部分成功、从历史缓存推出 PASS，或把旧版不符合枚举的值当成 PASS。员工和资源判权不由此接口承担；组件声明只从 Definition 精确读回，不复制 Schema。批量查询未冻结、未接线。

### 2.12 目标 DEBUG 范围（待签，仅字段扩展）

**调试启动目标增量：** 独立 `openapi.workflow-engine.target.v1.yaml` 增加 `DEBUG` 启动范围及组件能力批查，既有 Engine 基础 OpenAPI 不变。范围形状与 Definition、BFF 和任务中心目标一致。`NODE` 启动必须显式传同一节点路径，只有权威快照和 `DISPATCH` 都指向无歧义整图才允许省略范围；正式运行禁止传 `scope`。新链路不能用旧的不带范围的授权响应补成单节点许可。在 `DISPATCH` 在线判定、快照与封存版本核对后，`NODE` 只执行唯一节点，不走整图/子图调度，不批准额外副作用。客户端字段不得扩张任务中心许可；不同范围不得复用既有启动操作。Engine 对 1.1 依据 Definition API §2B.5 从完整封存版本重算双摘要并验证全部节点路径及组件锁的一一对应；单节点从完整封存版本按 `node_path` 核对 `node_dependency_keys` 和实际配置，只消费已派发范围，不用其他节点的依赖补权，也不把调试子投影当成整版清单。旧 1.0 按原规则读回。

目标 `Run` 对 DEBUG 必须回显运行创建时持久化的规范 `scope`（整图也返回 `GRAPH`），RELEASE 不得返回该字段。Engine 不从查询请求或当前画布补写。任务中心在重试、重启或接管后绑定运行前，须把读回范围与原快照、原派发范围和确切尝试核对；缺失或不符进入待核对，不能视为已绑定、不能换键重派。旧无范围整图记录只能按基线查证，不作为目标单节点绑定证据。

## 2A. 跨引擎子任务协作（W2/W3 候选，不新增现行 Engine 路由）

**等待机制统一（2026-12-26 待联签，见引擎方案 §5.4、§5.7）。** 补参、审批与子任务均沿原等待键关联权威结果，由任务中心核验并形成一次有效续办决定，Engine 负责原节点出口和依赖推进。对 W3 尚有活动分支的运行，拟允许决定持久登记后由当前持租实例在同纪元消费对应等待；不递增整次运行纪元或重启其他分支。仅无活动或在途工作且已安全停驻的运行才按 WAITING 恢复并增加纪元。两种路径按同一等待身份、决定及当前取消/截止条件互斥；活动运行消费属于待签扩展，不改变 §2.6 当前 WAITING 专用契约，不新增公开路由。

**跨引擎子任务恢复（目标契约，待扩展评审及联调）。** 子任务的权威终态及成果引用须与原运行、节点执行、调用意图、子任务 ID/尝试和检查点绑定。Workflow Engine 异步查询结果；任务中心经核验后给出原等待键的有效决定，其引用须证明该绑定及当前治理资格。仅原运行安全停驻时，才以原 `run_id` 提交 §2.6 恢复命令并在新纪元推进；W3 活动运行按本节待签契约在原纪元消费，不调用 §2.6。两者均不调用 §2.1 新建后段运行，也不将受理回执视为子任务完成。重复通知或请求超时按原键查证，不重复消费结果。当前 W1 本地恢复限制保持不变，真实跨域结果关联、取消竞争及恢复契约须另行完成验证后方可启用。

当节点需要自主分析时，由 Engine 持久登记调用意图、原幂等键、父 `run_id/node_execution_id/execution_epoch` 与检查点坐标，再向 任务中心 提交结构化 Harness 子任务。任务中心 负责子任务准入、预算、限定访问范围与真实路由；Harness 执行其自主循环，Engine 不实现第二套 Agent 循环，不直接调 Worker。受理的子 `task_id` 与原节点关联；受理未知先按原键查证，不重复创建。受理不是完成，Engine 持久等待并按可信子任务状态/成果引用继续查证。

| 情形 | Engine/任务中心 处理 |
|---|---|
| 等待子任务 | 节点持久保存原关联、检查点及当前纪元；仅运行无其他活动工作时进入现有 `WAITING`。节点/事件读侧只返回受权的状态与证据引用；事件扩展字段、专属子任务引用和治理受理线规须另行冻结，不新增 W1 枚举。 |
| 子任务结果确认 | 任务中心 校验子任务及尝试、父节点、原调用意图、输入输出版本、当前权限与成果可见性后签发恢复决定；停驻运行通过 §2.6 的受控恢复原 `run_id`，事务消费决定一次并推进纪元；活动运行按本节待签同纪元消费路径处理。禁止从起点重派完整流程或重复子任务。 |
| 取消、超时或撤权 | 通过 任务中心 协调子任务取消或阻断新执行，不能把请求受理当停止成功；未知结果保留 `RECOVERY_REQUIRED` 并核对在途调用和成果，旧纪元不能恢复或新增副作用。 |
| DEBUG | 仅接收 任务中心 针对确切 DEBUG 版本的任务派发，不带正式 `release_ref`，材料、预算、隔离及节点逐次验权同样适用；不由 Engine 创建正式流程实例或直接执行未封存草稿。 |

现有 §2.6 仍只开放已验证安全 WAITING 的本地恢复；真实子任务受理、查询、取消、结果绑定及新纪元恢复须和 任务中心、Identity、Harness、Definition 联合验收，不以新增 Engine 路由替代治理权威。

## 3. 集成、错误与验收

**发送围栏与状态投影（设计联评，不增路由或枚举）。** Engine 按引擎方案 §5.6.3 使用原调用意图、原键和运行纪元授予唯一发送资格，取消与接管不得将已授予但结果未确认的资格视为未发送；外部系统不支持围栏时，无法证实旧发送路径封闭且无未决动作就保持待核对。活动并行分支中的等待不使整个运行进入 WAITING；安全停驻后由任务中心依据受权等待事实映射根任务状态（任务中心方案 §4.1）。现行 W1 Resume 仍限安全 WAITING，W3 等待明细与决定消费线规另行联签。

```json
{"code":0,"message":"success","data":{"operation_id":"ea8b0e9f-c6be-4670-8b76-bf73e21a3231","run_id":"a0ba2ee2-c8b2-4aac-8db2-3a1ec2026734","kind":"START","status":"ACCEPTED"}}
```

- 两册通用错误：`400001/400002/400003` 请求、`401001/401002` 认证、`403001` 权限、`404001/404002` 不可见或版本不存在；`409001` 状态冲突、`409002` 同键异参，`503001/503002/503003/503004` 区分数据、身份、其他依赖与容量。已知网关等待上游超时 `504001` 不证明未执行；用原键或已有 `Location` 查证。额度限制使用现有项目登记码，根据责任域与真实原因选择。
- 运行详情的 `events_cursor` 使用同一运行快照的尾水位，但绑定独立核验的当前事件读取视图，而非详情动作视图。有详情权限但明确无事件权限时，保留运行详情及字符串字段，游标仅作不可用占位，不携带事件位置；后续获权须重读运行。事件权限不可判定时按权威依赖故障处理，不签发可用游标。
- 普通异步运行失败以已确认的安全分类写入运行及同一事务的 `RUN_STATE` 终态事件；快照冲突、无效输入、显式撤权、身份和其他依赖故障不混用。查询仍返回 `200`，不回传上游错误原文，不用这些分类收口未知副作用。
- `408001` 表示首纪元运行一直未执行，在排队中达到 `deadline_at`。引擎将运行及同一状态事件记为 `FAILED` 并填写该 `failure_code`，查询仍返回 `200`；无法排除既有执行或成果写入时进入 `RECOVERY_REQUIRED`，不使用此码。该事实不同于网关 `504001`。
- `408002`（W1 评审）表示已执行本地前缀的安全 `WAITING` 达到业务截止：主库在运行父行锁下核对原纪元最后检查点、已结束节点及无调用/成果意图，原子写 `FAILED` 与同码状态事件；保留原检查点、纪元及已结束节点，拒绝恢复，不消费新的治理决定。不能确认上述事实时只转 `RECOVERY_REQUIRED`。该码只用于异步运行失败，不作为 HTTP 408 返回。
- `408003`（W1 评审）仅用于已确认停止且无未决事实的 RUNNING 业务截止，见 §4.8；仅写运行及终态事件，查询仍为 200，不用于节点或同步 HTTP 错误。登记及联签前不得产生。
- W1 建议 任务中心 按 `run_id + event_seq` 幂等消费，按运行引用读取可信状态或结果；不在本册增设回调协议。引擎在同一事务更新运行与事件，租约纪元约束写入；调用前保存 `call_id` 与请求摘要，恢复先查上游回执。断线、进程重启不创建第二次派发，不引入第二套根任务表。
- 必测：同尝试多键并发只产生一条运行；入参版本摘要错配拒绝执行；调试不能使用正式发布凭据；撤权后阻断新调用；重放旧纪元不能推进节点；取消与恢复并发只可有一个权威推进结果；派发后崩溃未知不重发；节点事件断线可按游标续读；引擎终态不替代人工审批。
- W1 本地切片实际实现：请求正文最大 32 KiB，内部受保护请求处理期限 6 秒，分页默认 50、最大 100，引用长度最大 128，游标最大 384；省略可选引用与显式空值不同，后者拒绝。运行游标使用 HMAC-SHA256 签名且绑定当前读取范围，每次查询仍需重新授权。当前能力目录仅 `start/end/assign/if_else` 可调度，`mcp_tool` 为 `DISABLED`。
- 本地验收：九项路由及四个请求 DTO 与独立 OpenAPI 静态一致，PG19 三轮全模块测试、vet、race 均通过，语句覆盖率 80.6%。`/healthz` 只表示 HTTP 存活，`/readyz` 检查六张运行表及关键迁移字段的读取能力；采用受保护 PostgreSQL 检查点适配器时，额外核验独立对象表读取及插入资格，不写临时对象。不声明所有真实依赖就绪。探针不属上述九项业务接口。
- 发布门禁：独立 OpenAPI 3.1 已有规范校验记录，正式契约冻结、真实工作负载认证与治理授权、Definition 及对象存储联调、生产宿主权威适配、标准工具节点的普通 MCP 正式路径与真实依赖就绪检查仍未完成。请求截止、事件保留、游标生命周期和命令保留须在 W1 集成实测后冻结；不得把本地替身证明为生产可用。

## 4. 九项共同规则与 W1 联签门禁

§4.1–§4.2 为正式九项的共同规则；§4.3 起为未冻结的联合评审、验收与历史记录，不授予新增操作或跨域授权。

### 4.1 九项操作的规范补充

| 操作 | 正式约束及待签边界 |
|---|---|
| `startWorkflowRun` | 当前 `DISPATCH` 通过且运行、初始事件和命令原子提交才回 `202 ACCEPTED`。同键摘要含请求内的派发授权引用，不含可刷新的 Bearer、证书或追踪信息。原键已登记且同参、当前调用授权通过时才重放原 `202` 和原 `Location`；原键异参为 `409002`。同尝试换键一律 `409001`，即使完整绑定相同也不登记别名键、不发回执，由任务中心核对原事实，未获准的查证入口不可调用。并发不同键由尝试唯一围栏裁决，只有胜出的原键可以提交。与任务中心按 UTC 微秒比较截止，拒绝不能无损表示到微秒的值；派发授权有效期、服务凭据有效期、运行截止分别判定。原派发引用过期不等于未受理，证据不足时保持待核对，不换键。预算条件由批准资源和派发权威决定，不以字段缺失推定免预算。 |
| `getWorkflowRun` | 运行不可见 `404001`；运行可见而成果或检查点明确不可见时对应引用为 `null`；必要授权事实不可判定按依赖失败，不伪装成拒绝。`events_cursor` 与同快照水位一致，绑定独立事件读视图；明确无事件权限使用保留占位值 `UNAVAILABLE`，它不是分页令牌，获权后须重新查运行。`Run.result_ref` 只能在 `SUCCEEDED` 且有可见成果时非空；已确认普通 `FAILED` 记录登记失败码，同一终态事件同码；不把未知外部结果写成普通失败。`checkpoint_id` 是可见的原检查点证据，不证明此刻可以恢复。 |
| `listWorkflowRunEvents` | 按 `event_seq` 升序。隐藏记录推进扫描水位；空页如仍有 `next_cursor` 必须继续，历史页扫完后使用 `resume_cursor` 轮询，不把序号跳跃当丢失，不回显隐藏记录或隐藏计数。原位置越过保留边界、授权视图变化或令牌过期时 `409001`，获权后从新 `events_cursor` 建基线，不承诺补齐旧事件。请求不合法、语义冲突及当前授权拒绝按 §4.2 区分。事件序号缺口可能暴露发生过活动；事件读取权限须涵盖同一运行的顺序元数据，否则不开放该事件视图。 |
| `listWorkflowNodeExecutions` | 采用不可变 `(created_at,node_execution_id)` 排序，不以写入完成顺序、状态更新时间或 UUID 单独决定次序。`node_id` 筛选、运行、调用主体和授权视图绑定游标。无权节点整条隐藏，节点事件同样适用；仅 `SUCCEEDED` 且在节点提交事务中已绑定确切不可变成果版本、当前有对应成果读权时，`result_ref` 才可非空。其他状态、纯值、内部输出引用、无成果或无成果权均为 `null`；不得用运行根结果、检查点或调用回执填充。空页如有 `next_cursor` 继续；授权视图变化后 `409001`，有权时从第一页重读。节点普通 `FAILED` 写已登记安全原因，若生成对应 `NODE_STATE` 则同事务同码；未知外部结果用待核对状态，不填确定失败码。 |
| `cancelWorkflowRun` | 当前授权后先查同键回执；同键同参重放原 HTTP 状态、`Location` 和回执，不重新执行或比较现时纪元。新键先比纪元；错纪元 `409001`，同纪元 `CANCELLING/CANCELLED` 持久记录 `200 NOOP` 及 `Location`，可取消状态为 `202 ACCEPTED`，`FAILED/SUCCEEDED` 为 `409001`。`RECOVERY_REQUIRED` 可登记取消意图，但未知副作用仍待核对，不可跳到 `CANCELLED`；此场景的权威决定及状态不变回执语义待任务中心联签。 |
| `resumeWorkflowRun` | 本版只对安全 `WAITING` 提供 `202 ACCEPTED`，在运行写入围栏内以原检查点、纪元、当前治理决定、期限和取消状态原子决策；首次命令只消费一次决定并增加纪元。已验权同键重放仍返回原回执，不再消费。`RECOVERY_REQUIRED` 的事实核对与原纪元补记不是 Resume；正式扩大范围须另行联签和验证。 |
| `getWorkflowRunOperation` | 查询只给可见的原命令事实，内部对账回执不暴露。不可见或已不保留 `404001`，都不能作为未受理证据。命令、尝试唯一防重记录、事件、检查点与未决外部调用证据分开管理：命令候选下限为 7 天且不短于任务中心最大自动重试窗；尝试唯一记录至少覆盖任务中心仍可能重试的整个生命周期；未决证据不按普通 TTL 删除。实际窗口与过期后的权威查证待联签。 |
| `listWorkflowNodeCapabilities` | 正式 W1 用实际处理器、编译兼容、环境和当前授权共同生成能力修订，按 `(type,node_version)` 排序、分页及校验修订。标准 `tool` 可用须有确切组件契约及实际能力，目录不是资源授权。旧 `mcp_tool` 不是正式组件。基础 GET 保留 `config_schema` 线上字段，其来源、方言和组件版本绑定待 Engine 与 Definition 联签，不允许 Engine 据代码另创一份正式 Schema。目标能力批查不替代基础目录。 |
| `verifyWorkflowNodeProof` | `tool_ref` 是否必填由 Engine 持久原意图所绑定的获批资源类型判定，不由请求自己声明；MCP 意图必须提供且精确回显，禁止用另一个引用替代。证明限制当前实例持有者、原调用、纪元、阶段、租约及业务截止；`ISSUE/EXCHANGE` 仅 `INTENT`，`VERIFY` 仅 `DISPATCHED` 且未确认。明确无权/过期返回 `403001`；对象不可见 `404001`；权威不可用用依赖码。任务中心与 Identity 联签最大证据时窗、绑定尚未落账的有限重查策略及各阶段受众；不把绑定未落账解释成调用证明成功。 |

**启动与执行读取分离（§2.1、§2.6）。** `DISPATCH` 只用于首次受理，不授予执行内容读权。`dispatch_grant_ref` 仍在启动请求、幂等摘要和原绑定中，过期后只作历史核对。任务中心持久绑定原任务、尝试与运行后，Engine 首次加载、重启重载和获准恢复重载均按当前执行资格读取；恢复采用新纪元。未绑定不读、不调度。原派发授权仍有效也不能替代当前读权。

- 版本：Engine 以专用服务身份调用 Definition §2.9，路径使用原 `workflow_id/version_id`，同时带 `X-Workflow-Task-ID`、`X-Workflow-Attempt-ID`、`X-Workflow-Run-ID`、`X-Workflow-Execution-Epoch`。Definition 从认证上下文提取 Engine 主体，向任务中心 A10 核验 `EXECUTION_READ`、`read_kind=VERSION`。不传 `X-Workflow-Dispatch-Grant`，不要求节点委托。`VERSION_READ` 仅限隔离历史迁移，不能作为 W1 回退。
- 输入：按用途走任务中心独立 `INPUT_READ` 端口，核对当前运行和纪元，不复用版本核验结果。两类读取均核对原绑定及当前权限；版本重算双摘要，输入核对原快照。读取后及调度前重验本地状态、纪元、取消与截止条件。权限撤销、旧纪元或原绑定不符不得用旧结果继续执行。
- 基础与目标档执行同一规则。跨域身份、报文和时窗见 §4.5.1、§4.7；未联签或核验不可用不得开放执行读取，不延长原派发授权，不切换版本。

**事件字段矩阵。** `RUN_STATE`：`node_execution_id:null`，`state` 使用运行枚举；`NODE_STATE`：节点执行 ID 必填，`state` 使用节点枚举。两种状态事件的 `evidence_ref` 为 `null`，仅已确认 `FAILED` 使用对应登记失败码。`CHECKPOINT` 与 `RESULT_AVAILABLE` 的 `state/failure_code` 均为 `null`；检查点引用可按读权裁剪，成果事件无当前成果授权则整条隐藏。后两类如含节点坐标还须通过节点授权。`RESULT_AVAILABLE` 仅在对应成功状态与已提交成果引用同事务落账时产生，`evidence_ref` 必须为相同的确切成果版本引用；`node_execution_id:null` 对应运行根结果，否则对应该节点结果。无成果、不具备读权或原引用不可核验时不返回该事件，不降级为空引用通知。事件不授予内容读权或根任务接纳资格，消费方须按当前权限回读。运行成功、成果存在、成果可见是三个独立事实。

**状态与并发。** 普通路径为 `QUEUED → RUNNING ↔ WAITING`，到 `SUCCEEDED/FAILED` 后不可恢复；待核对不是终态。取消一旦先于终态在权威围栏中生效，即阻断新调用、恢复推进及新成果发布；若外部事实不明则进入或保留 `RECOVERY_REQUIRED`，直至证据允许收口。若权威终态先提交，后到取消不得覆盖它。旧纪元的迟到响应只能作为查证证据，不能提交节点、解锁后继或公布成果。`408001/408002/408003` 各自只表达 §3 已确认的异步事实，`408002`、`408003` 保持评审状态。

### 4.2 通用线规和调用方动作

- 请求 JSON 拒绝未知、重复、类型错误和不允许的 `null` 字段；未声明的参数不构成授权。`Ref` 和命令键均为 1–128 字符的 `[A-Za-z0-9_.:-]` 不透明值，不能解析为业务事实；任务与尝试 ID 沿用权威域生成并在 W1 联签该线上约束。新增可选响应字段可忽略。所有适用响应回 `X-Request-ID` 与 `Cache-Control: no-store`；`202` 及取消 `200 NOOP` 的 `Location` 指向原 Engine 命令查询。认证 `401` 必带 `WWW-Authenticate`，缺凭据只回 `Bearer`，明确无效或过期可加 `error="invalid_token"`。`405` 无正文，返回 `Allow`、`X-Request-ID`、`Cache-Control: no-store`；不是某个已声明操作的业务错误。
- 同步错误按已登记码处理：`400001` 报文/参数格式非法，`400002` 缺必填项，`400003` 值或组合非法；先修请求，不循环重试。`401001/401002` 区分未认证或无效、确认过期；重新认证不改变命令键。`403001` 是已知拒绝；`404001` 不承诺对象不存在；`404002` 只可能是有权披露版本存在范围的确切版本读取结果，不是 Engine 路由同步错误。`409001` 是状态、绑定或有效游标语义冲突（分别查权威状态或重建读基线）；`409002` 是同键异参，不覆盖原命令。`503001/503002/503003/503004` 分别是确认的数据存储、身份/授权、其他依赖、系统容量故障；写入结果不明先查原事实。网关 `504001` 不表示 Engine 未受理。未知副作用不用这些同步错误合成终态。
- 本地 32 KiB／6 秒仍是参考切片，不是正式生产承诺；联合评审须登记入站限额、同步超时与业务截止、系统容量拒绝及退避、事件窗口、游标时效、命令和诊断记录的留存。可信同步边界传播请求号并接续 W3C Trace；后台通过持久关联保存入口请求号与 `task_id/attempt_id/run_id/operation_id/node_execution_id/invocation_id` 的关系，接续或以 Span Link 关联；不因未采样丢失业务查证能力，不把凭据或未获准的内部追踪上下文发给外部资源。

### 4.3 跨域联签项（尚未通过；新增发现端口已并入机器评审稿，见 §4.5.1）

| 编号 | 权威与拟锁定规则 | 关闭证据 |
|---|---|---|
| W1-C1 正式输入、版本及派发查证 | 任务中心拥有原尝试、快照和派发事实；Definition 持有确切版本。现有 `INPUT_READ` 候选仅纯值 DEBUG，不扩用到 RELEASE。联合指定正式值/材料端口与受众、绑定字段、撤权和引用/凭据生命周期；明确派发过期后独立只读查证路径，只读既有事实，绝不借此受理或续跑。不可查证时保持原尝试待核对。1.0 保留历史摘要，1.1 依 Definition §2B.5 独立启用，不混算。 | 任务中心、Definition、Identity、Engine 对同一封存版本、原输入、原尝试在正常、重启、过期、撤权、越权场景给出唯一请求/回显/错误与调用方下一步。 |
| W1-C2 普通 MCP 原调用查证 | 资源/发布权威锁定标准 `tool` 的获准连接、确切版和动作，业务服务按自身契约鉴权。发前落原 `invocation_id`、键、请求摘要及资源版；失败未知时只查原坐标。首个 W1 动作须能提供可信正反证据来区分未发送、已确认和未知；查证权不是重新调用许可。 | 资源/发布、任务中心、Engine 和首个 MCP 业主签认连接复核及业务回执查询，提交一次成功、一次发送后响应丢失和一次撤权的原键轨迹；不能回查的动作不充作 W1 闭环证据。 |
| W1-C3 成果与任务接纳 | 成果服务证明原 WORKFLOW 提交坐标及不可变成果；Engine 以原证据决定运行终态；任务中心依接纳保护和决定推进根任务；正常成果读取另验现时权限。`FACT` 查事实、`ACCEPTANCE` 给完整性证据，不代替版本留存保护。 | 成果服务、任务中心、Engine 锁定 `result_ref` 的引用目标、证明绑定、保护保留/释放和失败行为；按原提交查清响应丢失，不生成第二个成果、不靠查询者权限替代权威证据。 |
| W1-C4 正式准入及阶段兼容 | 联签生产工作负载身份/受众和必要 mTLS、真实能力目录、节点/事件可见及前述时窗；联合发布基础和目标能力时不得把目标 `scope` 作为旧记录缺省补写。 | 按十项基础机器评审协议做正反向报文回放，另签准入和部署；原九路由保留、新增发现一项，目标两项扩展另验。 |

### 4.4 冻结前桌面推演用例

| 故障注入 | 协议唯一下一步及禁止事项 |
|---|---|
| Start 已受理、响应丢失、原授权随后过期 | 保留原尝试、原键。不得用过期授权重放写操作；使用 W1-C1 待联签的获准只读查证渠道。尚不可查或结果不明，保留待核对；不建第二个运行。 |
| RELEASE 读取原输入被拒 | 不发任何节点调用。确知撤权分类为权限拒绝；身份或依赖不可用走对应故障分类。绝不用 DEBUG 读口、当前画布或另一个快照补值。 |
| 普通 MCP 已发送而响应丢失 | 阻断受影响后继，保存原键、调用 ID、摘要及坐标；按 W1-C2 查询原回执。未查清继续待核对，不换键、不伪造成功或失败。 |
| 取消与完成并发 | 以同一权威围栏的先提交事实为准；先完成则取消冲突，先取消则禁止新派发和新成果发布；在途事实不明保留待核对。 |
| 事件续读时权限版本变化 | 权限仍可用但令牌视图失效时返回 `409001`，重读详情并用新的有效基线；明确失权时不提供可用游标。禁止沿用旧窗口、补发隐藏事件或创建新运行。 |
| 成果提交已完成但响应丢失 | 查询原提交和 `FACT`，证明及当前治理条件满足才在原运行收口；任务中心另确认接纳保护和权威决定。证据不足待核对，不补提交、不重发节点。 |

以上属于协议候选及待联签清单，不是实现测试、部署或正式冻结的证明。

### 4.5 跨域交接详细候选（2026-12-25，供联合评审）

本节在 §4.3 基础上提出可独立实现的接口语义，不直接修改其他权威域正式协议。下列新增能力均为建议；评审通过前不纳入已生效 OpenAPI。不能为了维持既有路由数量而牺牲可查证性。

#### 4.5.1 W1-C1：原派发查证及运行输入

**版本读取联签（设计已确定，接入待验）。** 按 §4.1 执行，§4.7 负责跨域报文、专用受众及证据时窗联签。

**启动与绑定时序。** 任务中心先持久化原尝试、输入、派发引用和键；Engine 验证 DISPATCH、提交唯一运行及回执，不等待任务中心写回绑定才返回 202。任务中心读回原回执及 Run，核对全部派发坐标后写绑定。Engine 在绑定及当前准入可证前只保持 QUEUED，不进入节点执行；绑定缺失是暂时不可执行，不是派发不存在。截止时按已确认事实处理，不以新尝试解除未知结果。

**绑定前读权（W1 必签）。** 任务中心无论是否收到 202，均以原尝试调用 §2.10；仅 ACCEPTED 且完整 binding、原回执与本地派发记录相符时，才按其中的 run_id 读 §2.2。Engine 从自身持久 Start 记录反查 task_id、attempt_id，核验查证专用身份、租户、环境及 A10 DISPATCH_FACT_READ 派发模式的当前读权和原绑定；再核对请求 run_id 与原回执一致。此分支不要求任务中心已写入 run_id，不接受客户端自报坐标，不要求原 DISPATCH 仍有效。仅投影 Run 的绑定坐标、状态等必要字段，result_ref 和 checkpoint_id 为 null、events_cursor 为 UNAVAILABLE，不返回诊断；不得读取输入、定义正文或节点。不匹配或无权按 §4.2 拒绝，禁止降级。任务中心核对 Run 与原派发、回执后原子写唯一绑定；已绑定同值幂等，异值待核对。绑定不恢复执行资格。普通运行详情仍按 §2.2 独立判权。

**原派发发现的协议缺口（W1 必签）。** 现有回执和运行 GET 都依赖 Engine 生成的 ID；Start 是写命令，原 DISPATCH 到期或撤销后不能安全重放。如果首次响应丢失且两个 ID 均未知，九项现有操作没有满足要求的只读发现路径。建议补充独立内部只读操作 `GET /internal/v1/workflow-run-dispatch-receipts?task_id=...&attempt_id=...`（候选 operationId `getWorkflowRunDispatchReceipt`），仅任务中心查证专用服务身份及当前对象级事实读取许可可调用，不接收过期派发引用作为凭据、不授执行权。备选是改造 Start 让调用方预先持有可查询 ID，但会修改原启动报文及唯一性模型，且仍须规定未受理证明；优先独立只读查询。九项原操作保留，选定独立发现路径并同步到双方机器评审稿，不与目标能力批查合并；待双方联签后才生效。

**派发发现完整报文候选。** Header：Authorization（专用事实查证服务凭据）、批准的 mTLS、通用请求/追踪头；无 Body、无幂等键、无分页。Start 查询模式仅 `task_id,attempt_id`，均必填且沿用 §4.2 Ref 格式；取消／恢复查询的成组参数见 §4.9B。两模式均不接受重复、空值、自报租户/环境、未声明参数或 grant。调用者仅任务中心；Engine 在线向任务中心核对当前事实读取资格及原尝试不可变绑定，不使用历史 DISPATCH 许可。建议在现有任务中心 `workflow-runtime-authorizations` 增加互斥阶段 `DISPATCH_FACT_READ`（§4.7），不增加第二事实源。各域不得持有写锁跨域等待，任务中心发起发现前完成自身事务。

Start 模式成功基本字段为 `200 data={task_id,attempt_id,status,receipt,binding,checked_at}`，字段全部出现；仅允许本节与 §4.9C 的待签证据扩展。checked_at 是 Engine 主库一致性检查时刻 UTC RFC 3339（微秒）。binding 为已接纳时的原不可变业务绑定对象 `{workflow_id,version_id,definition_digest,manifest_digest,input_snapshot_ref,purpose,deadline_at,dispatch_grant_ref,budget_ref?,release_ref?}`，与原 Start 字段同型；RELEASE 必有 release_ref，DEBUG 禁止该字段。不得以当前发布、预算、输入或新的 grant 重新构造旧绑定。目标 `OriginalBinding` 在 DEBUG 下必须回显原持久化 `scope`（整图也须回显 `GRAPH`），RELEASE 禁止该字段。启动请求的整图省略例外不适用于绑定证据。基础契约保留历史形状；缺范围的旧记录不得补写或用于目标绑定，保持待核对。本对象只向查证专用调用方返回，不进入普通 Run 详情或 BFF。

| 条件 | status / receipt / binding | 调用方动作 |
|---|---|---|
| 已受理且获准查证 | `ACCEPTED`；原 CommandReceipt（kind=START,status=ACCEPTED）；原 binding | 核对完整原派发，再查 Run 当前事实；不恢复失效执行许可。 |
| 尚无受理记录但无法证明不再受理 | `UNKNOWN`；null；null | 原尝试待核对，有限退避只读重查。 |
| 权威证明原派发永久关闭且从未受理 | `NOT_ACCEPTED`；null；null | 任务中心可据证据收口原尝试，另按当前权限和规则决定是否新尝试；不重用旧尝试。 |
| 对账关闭且保留期满，只剩可信已受理墓碑 | `ACCEPTED_EVIDENCE_EXPIRED`；null；null | 证明历史已受理，但不能重建绑定、补写回执或重派。见 §4.9B。 |
| 无查证权、对象隐藏或依赖不可用 | 非 200，无上述 data | 依 §4.7 错误表处理，不推断未受理。 |

**NOT_ACCEPTED 的可执行判定（§2.10、§4.9C 共用）。** 原 `deadline_at` 不可延长。所有首次 Start 在同一尝试围栏内按可信主库时钟裁决，达到截止不得首次受理；查证先核对原接纳事实、回执和墓碑。已受理事实优先，不能被负向证明覆盖。查询只读，不封闭、不消费、不补写。

| 条件 | 派发查证结果 |
|---|---|
| 截止未到，或历史、时钟、主库、在途裁决或权威证据不完整 | `UNKNOWN` 或真实依赖错误；即使已撤销、已停止签发或已封闭也不能提前返回 `NOT_ACCEPTED`。 |
| 截止已到，完整历史证明从未受理，严格时限档 | 仅在所有副本均保证首次不可逆提交严格早于原截止与本次授权到期、无可迟到提交时返回 `NOT_ACCEPTED`；不要求先封闭整尝试。 |
| 截止已到，完整历史证明从未受理，持久围栏档 | 还须取得 §4.9C 尝试级 A10 封闭时间对及 `write_sealed_at` 或严格限定的 `write_scope_empty:true`，否则 `UNKNOWN`。未绑定取消时先按下述预核对取得封闭依据。 |

**持久档预核对（另签字段）。** 仅在原截止已到、历史完整、无已受理事实或墓碑、全部已登记 Start 已裁决且所有副本均在同一围栏禁止截止后新登记及新受理时，§2.10 派发模式可返回 `UNKNOWN` 并附 `start_drained_at`（UTC RFC 3339 微秒，`deadline_at <= start_drained_at <= checked_at`）。该时刻为主库一致性核验时刻，仅证明原 Start 不再可能受理，不是整尝试排空或未受理终局证明。与 `write_sealed_at`、`write_scope_empty` 互斥；不适用于命令模式。无此证据继续查证，不得提前封闭。任务中心验明原尝试、权威时间及该证据后，若仍无绑定、无其他需签决定，才可进入 `DRAINING` 封闭整次尝试，按 §4.9C 取得封闭证据后重新查证。只有最终 `NOT_ACCEPTED` 可按未启动收口。

**未绑定时取消（W1 必签）。** 任务中心先按原尝试持久记录取消意图，拒绝新派发、执行读权、续办和新成果写资格；保留原事实读权及必要的取消决定核验，暂不进入整尝试 `DRAINING`。与绑定写入按同一尝试串行，重启从原意图继续，不按是否收到 202 分流。

| §2.10 派发查证 | 任务中心处理 |
|---|---|
| `ACCEPTED` | 按本节绑定前读权核验原回执、完整 binding 和 Run，仅落历史绑定，不恢复执行。若仍可取消，按当前纪元向原运行提交 §2.5；A10 仅核验该取消决定，不要求重新取得执行权。已终态只核对真实终态，不覆盖。命令丢回执或冲突依 §4.8、§4.9C，不能用 202 代替停止证据。 |
| `NOT_ACCEPTED` | 仅在下表条件全部满足时，按未启动收口，不发取消命令。 |
| `UNKNOWN`、`ACCEPTED_EVIDENCE_EXPIRED`、读失败或绑定不符 | 保留 `RECONCILING`，按原坐标有限重查或转人工核对；不换键、不重派、不宣告取消、不清理。 |

除上述持久档预核对例外，仅在已确认未受理，或已核对原运行终态、取消命令及在途事实且不再需要新决定时，才封闭整次尝试并按 §4.9C 排空、复查和关闭。已签发的在途 Start 仍可能受理，但不因此获得执行权。

**正式输入读取（W1 必签，任务中心端口）。** 正式派发前须确认 RELEASE 读取、Definition §2.9 执行读取及其专用身份、受众与授权链已联合启用。任一未获准不得新派发，不以 DEBUG 或旧授权替代。首条正式链路仅纯值，`material_refs` 必须为 `[]`。 保留任务中心 §5.0.3.1 纯值 DEBUG 专用路径（现行坐标按 §4.9A）；新增 `POST /internal/v1/workflow-release-inputs/read`（`readWorkflowReleaseInput`），仅 Engine 的 RELEASE 输入读取专用服务身份，独立 mTLS 与在线 Identity 核验，不接受员工委托、启动授权作为 Bearer 或节点工具凭据。Header：通用头、Authorization、Content-Type: application/json；Path/Query 无；只读不需 Idempotency-Key，禁止未知、重复及 null 字段。Body 全部必填且不可空：

| 字段 | 线上类型 / 约束 |
|---|---|
| phase | 固定 INPUT_READ，由独立受众区分正式输入与 DEBUG |
| task_id | Ref，原尝试关联的不可变输入快照 |
| attempt_id | Ref，原尝试关联的不可变输入快照 |
| input_snapshot_ref | Ref，原尝试关联的不可变输入快照 |
| run_id | UUID，已落账运行绑定及确切版本 |
| workflow_id | UUID，已落账运行绑定及确切版本 |
| version_id | UUID，已落账运行绑定及确切版本 |
| execution_epoch | 正十进制 int64 字符串，当前执行围栏；恢复后不得沿用原纪元读资格 |

`200 data` 回显全部请求字段，另有 `purpose:RELEASE,definition_digest,manifest_digest,input_values,material_refs`；input_values 为 Schema 校验后的 JSON 对象，保持数值保真，不从字符串重新猜类型；material_refs 为去重的锁定材料 Ref 数组（允许空）。双摘要取原派发记录，不由输入正文推导；Engine 核对全量回显与持久运行绑定后才使用。任务中心先验工作负载和对象策略，再读取原快照，返回前复核绑定、期限、当前策略及撤销；失败无部分输入、不缓存。对正式材料的正文读取仍由实际材料权威按确切版本及独立资格处理，禁止任意 URL。W1 首条正式路径允许纯值；在材料权威与读取协议未冻结前，对于非空材料快照在任务受理阶段明确拒绝而不是接受后静默丢弃，历史此类快照读回返回 409001 并停住。材料并非永久排除项，另行按正式方案完成其准入。

**调度读取资格与重启。** 将启动有效期与执行读权拆开：DISPATCH 仅首次受理；绑定后首次加载、进程重启及获准恢复，通过既有任务中心授权入口的 `EXECUTION_READ` 阶段（§4.7），按确切 run/epoch、原绑定及当前治理资格核对，不再要求旧短期 grant 仍有效。Definition 的确切版本 GET 保持路径，新增单独授权分支使用四个必带坐标头 `X-Workflow-Task-ID`、`X-Workflow-Attempt-ID`、`X-Workflow-Run-ID`、`X-Workflow-Execution-Epoch`（Ref/Ref/UUID/正十进制 int64），由 Definition 从真实 Engine 身份提取 engine_subject_ref 并请求 EXECUTION_READ/VERSION；workflow_id/version_id 取路径。四头必须同时出现，不与旧 X-Workflow-Dispatch-Grant 混传，非 Engine 主体不得携带。旧 grant 只在历史迁移链单独使用，不作为 W1 回退；原 grant 仍是权威不可变绑定的一部分。任务中心的 RELEASE 输入端口在本域按 INPUT 用途核对同等执行资格。Engine 保持原双摘要，读取后再次检查本地纪元、运行状态和取消围栏，后续发送逐次验权。取消、撤权、截止及未决恢复时拒绝执行内容读取；仅独立 FACT 查询可继续查证。原启动授权过期但当前运行合法时，可重新取得短期服务凭据及执行读资格，而不是延长 DISPATCH。联签和接入验收前不开放执行读取，不回退旧链。

#### 4.5.2 W1-C2：普通 MCP 的原调用查证合同

普通 MCP 标准工具节点仍使用正式专项批准的连接。MCP JSON-RPC 请求 ID 只用于请求响应关联，不能假定服务具备持久幂等或原结果查询能力。资源/发布权威应针对确切资源版本及动作登记其业务回执能力、原键传递位置、查询协议、保留窗及连接权限；不定义通用 MCP 扩展为所有服务的既有能力。首个完整 W1 验收动作必须明确这些事实。

| 原调用事实 | 唯一允许动作 |
|---|---|
| 原意图已登记，确知尚未发送且仍持当前运行围栏及授权 | 按原调用 ID、原键、原请求摘要发送；每次物理发送前复核取消、截止、资源版本与当前许可。 |
| 已确认原调用成功或失败 | 核对服务权威回执与原资源版本、动作、调用 ID、业务键及请求摘要；持久登记原结果证据。旧纪元只作对账证据，不直接推进。 |
| 已发出但响应丢失、连接断开、发送边界不可判定 | 停止自动发送，保留 RECOVERY_REQUIRED；用独立事实读取权查原业务回执。网络超时、HTTP 状态或 MCP 请求 ID 单独均不足以证明未执行。 |
| 查证无结果、服务不支持查证或权限撤销 | 保持待核对；不得以只读动作名、空返回或新连接推断安全重发。 |
| 可信未执行且原请求已不可再产生副作用 | 由任务中心另作恢复/终止决定；未经新合法决定不执行。W1 安全 WAITING Resume 不承担此类未知结果恢复。 |

每个外部意图须锁定原 `run_id,node_execution_id,execution_epoch,invocation_id,resource_version_ref,action`、业务键和请求摘要；查证结果由资源实际权威出具，不采用客户端自报结论。对接资源若不能产生可信关联证据，只能维持歧义状态，不能宣称该动作已通过 W1 故障闭环。

**W1 资源准入合同评审选择（不是 MCP 标准字段）**：由资源发布权威为确切版本和动作登记不可变查证配置，至少包含 `resource_version_ref,action,profile_revision,key_binding,request_digest_rule,lookup_binding,receipt_mapping,retention_policy_ref,fact_read_permission_ref`。key_binding 和 lookup_binding 指实际服务认可的传参及查证端口/工具，不允许 Engine 猜测通用 HTTP 路径或修改业务 Schema；摘要规则必须给出规范字节和向量。未登记完整合同的动作不得作为 W1 正式可执行工具开放（其他阶段另评审）。

| 规范化查证分支 | 权威证据及动作 |
|---|---|
| COMMITTED | 原绑定全量匹配，结果为不可变输出或其确切可验证引用、输出摘要、原回执引用；持久登记，不再次发送。 |
| REJECTED | 权威确认原调用已终结且结果明确失败、无未决副作用，返回原回执及安全失败分类；不将传输异常当作此分支。 |
| NOT_EXECUTED | 只有原业务键已被权威永久关闭、迟到请求不可能执行时成立；仅允许任务中心作新的治理决定。 |
| PENDING / UNKNOWN | 已知在途或证据不足；均不返可用于推进的结果，不新发，不自动恢复。 |

查证响应必须回显原业务键、invocation_id（可经已登记的双向映射取得）、资源确切版本、动作、请求摘要、状态和 checked_at；终结分支必有可验证原回执/关闭证据。原结果正文不可读时只登记事实，不凭摘要推造输出；事实查证与结果内容访问分别判权。超时、空结果、未登记映射、权威不可用或返回坐标冲突都不产生肯定结论。服务无法保持原证据直到未决关闭时不得准入；本节不要求普通 MCP 经 Higress 或兑换平台工具令牌。

**首个真实资源的准入验收（待资源权威确认）。** 必须提交确切资源版本、动作、实际传输协议和受信连接、原键传递样例、摘要正反向向量、权威查证请求/响应样例及保留策略修订。逐项演练：① 原请求未到达；② 请求已到达但回执丢失；③ 请求重复到达；④ 查证先于迟到原请求；⑤ 原执行凭据撤权但独立事实读许可仍有效；⑥ 事实读许可也被撤销；⑦ 原结果正文不可读或已清理；⑧ 查证证据过期、坐标冲突或服务不可用。特别是④：只有资源权威能原子关闭原业务键并阻止迟到执行，才可返回 NOT_EXECUTED；单次查不到记录只能返回 UNKNOWN。COMMITTED/REJECTED 均不能自动授权后继节点，查证先保留原纪元事实，再按现时治理决定、检查点与执行围栏处理。保留期至少覆盖未决查证，不能以固定 TTL 抹除仍可能发生的原操作。没有实际资源合同及这八类证据，W1-C2 保持未通过；不凭 MCP 协议版本、工具名或本地模拟结果认定通过。

#### 4.5.3 W1-C3：成果封存、运行成功与根任务接纳

按[统一成果服务 API 接口目录](<大树统一成果服务 API 接口详细设计-正式版-V1.0.md>)操作 07 `GET /internal/v1/artifact-commitments`，W1 联签要求 Engine 的 Run.result_ref 直接取 WORKFLOW 原 `proof.root_result_ref`（确切根成果 `version_id`），不是 `proof_ref`、批次 ID、逻辑成果头或下载票据。Engine 内部另保留原 proof 及 `output_digest`；不从当前逻辑头推断原版本。

1. Engine 按原 WORKFLOW 坐标提交成果；响应丢失使用原 `task_id,attempt_id,source_kind=WORKFLOW,execution_id=run_id,epoch,purpose,evidence_use=FACT` 查询操作 07；已知 proof_ref 时只查精确证明。`404001`、非 COMMITTED 或空操作均不证明没有物理写入。
2. 在原运行围栏内核对 COMMITTED 证明、原 submission/commit 键、请求摘要、绑定、根结果版本、输出摘要及当前治理条件，才允许 Engine 写 SUCCEEDED/RESULT_AVAILABLE；取消先提交或纪元不符不能直接发布。证明不明保持原运行待核对，不重复上传或提交。
3. 任务中心以 §4.5.3.2 专用视图核对原 Run 成功、原证明纪元和原 result_ref，以独立权限查询 `ACCEPTANCE`，比对同一 proof 和全部版本集合；取得独立 `acceptance_id` 精确保护回执后才可在权威事务写成功及接纳决定。接纳保护失败、过期或结果未知不得宣布根任务成功；按原 acceptance_id 查证，不换决定键。保护只在成果服务确认原持久决定收口后释放。保护交换路径与报文采用[统一成果服务 API 接纳保护补充约定](<大树统一成果服务 API 接口详细设计-正式版-V1.0.md>)所列 A0 待签范围：成果保护申请、原保护查证、任务中心原关闭决定查证三项，均不属于 Engine API。接纳期限不可延长；过期只阻断新接纳，不自动释放保护。
4. Engine 权威终态证据只交给任务中心用于首次或恢复接纳，不进入员工成果读链；员工读取由成果服务核对任务中心已接纳的确切 Ref 和当前可见性，并逐次核对主体、对象及来源权限。Engine 暂不可用不阻断既有已接纳成果，确认证据异常则由任务中心冻结披露。运行成功、原封存事实、根任务接纳与员工可读彼此独立。成果清理后不得虚构可读引用或回退到其他版本。

##### 4.5.3.1 成果原意图证据端（W1 必签，独立只读监听）

`POST /internal/v1/workflow-result-intents/verify`（`verifyWorkflowResultIntent`）只供统一成果服务专用工作负载核验 WORKFLOW 写入资格。独立监听、受限主库只读池、mTLS 与专用受众 Bearer 在线验证，按 §1 通用头和响应封装；无 Path 参数、Query 或幂等头。禁止员工、任务中心、BFF、普通 Engine 路由及节点证明凭据调用。无写入、续租、签发、调度、回调成果或任务中心行为。该端不提供终态接纳证明，也不替代成果操作 07。

请求为严格 JSON，Body 不超过 16 KiB，以下字段全部必填、非空；租户和环境取自已验证身份并与原记录比对，禁止请求覆盖。仅允许原调用方从可信写入绑定和锁定清单组装，不接受员工自报。

| 字段 | 类型及核验 |
|---|---|
| `task_id,attempt_id,lease_owner_ref,input_snapshot_ref` | Ref，原任务、尝试、实际持租者和锁定输入 |
| `run_id,workflow_id,workflow_version_id` | UUID，原运行、工作流及封存版本；后者映射 Engine `version_id` |
| `execution_epoch,purpose` | 正十进制 int64 字符串、`RELEASE` 或 `DEBUG`；必须匹配原运行及隔离域 |
| `definition_digest,dependency_manifest_digest,manifest_digest,result_write_digest` | 四个 SHA-256 摘要，依次为定义、依赖清单、成果清单及根 JSON 实际字节；依赖清单映射 Engine Start 的 `manifest_digest`，不得混用 |
| `submission_key,commit_key` | 原提交键、封存键；按成果方案 §3.2 派生并与登记值逐字核对。W1 候选封存键为 `artifact-commit-v1-` 加原提交键 UTF-8 字节 SHA-256 的小写十六进制，不用本次随机值 |
| `phase` | `CREATE`、`UPLOAD_PART`、`COMMIT_ACCEPT`、`COMMIT_FINAL`，分别对应创建、每段上传、封存受理和后台最终提交 |

Engine 首次出站前在运行围栏内持久登记 `result_write_started`、原绑定、两键与全部摘要；无完整记录的旧运行不补造。主库同一一致性读核验原意图未结束、运行仍可写、当前纪元与持有者相符、租约有效、无本地已知取消或撤权、业务未截止。任务中心当前资格由成果服务独立核验，不依赖 Engine 本地状态代替。不可见 `404001`，已知无权、失租、旧纪元或过期 `403001`，可见对象的意图或绑定不符 `409001`，格式错误 `400001`，认证失败 `401001/401002`，存储、身份或其他权威不可用分别 `503001/503002/503003`。失败 `data:null`，不得以缺证推定未写。

仅核验通过返回 `200`，`data` 精确回显全部请求字段及 `checked_at,expires_at`（UTC RFC 3339）。须满足 `checked_at < expires_at`，上界取当前租约、业务截止、身份授权和 `checked_at` 加联签最大时窗的最早值（建议至多 5 秒）；未定时窗不启用。响应不是可转授凭据。成果服务每阶段独立核对回显、原调用者、原批次、段坐标和任务中心当前资格；不得跨阶段、跨段或跨请求复用。锁外查证，锁后按主库时钟复核两份证据及本地围栏，任一失效即停止，禁止持锁联网。已在途写入仅查原事实；即使成果已提交，Engine 仍须按 §4.5.3 在自身围栏内复核，旧纪元或已取消不得发布，未知不得重写。跨服务短时证据不保证撤权瞬间撤回已发写入。

##### 4.5.3.2 任务中心终态证据视图（W1 联签候选）

复用 §2.2 `GET /internal/v1/workflow-runs/{run_id}`，仅任务中心接纳专用工作负载以 mTLS 和专用受众，显式带 `X-Workflow-Run-View: ACCEPTANCE_EVIDENCE` 调用。无此头仍是原视图；未知头值为 `400003`；该视图错身份、无权或对象不可见按 §4.2 拒绝，不回退普通视图。证据读取权独立于员工成果读权和当前执行租约，不授内容读取、接纳或推进权。禁止 BFF、员工、普通运行读取和启动查证身份使用。

成功仅返回同一主库快照中已持久提交的 `SUCCEEDED` 事实：`{task_id,attempt_id,run_id,workflow_id,version_id,purpose,state,execution_epoch,proof_epoch,result_ref,proof_ref,output_digest,reconciliation_decision_ref,terminal_evidence_ref,terminal_committed_at,checked_at}`。`execution_epoch` 是终态推进纪元，`proof_epoch` 是原成果证明纪元；`result_ref` 为原根成果确切版本，`terminal_evidence_ref` 是 Engine 不可变终态记录标识。两纪元不同时必须返回批准该跨纪元对账的原决定引用；普通原纪元提交时该字段为 null，对账提交则回显实际决定，即使两纪元相同。其他字段必填且非空；ID、摘要及时间沿用本分册类型。可见但非成功或无法提供完整证据时不给部分成功数据：尚不具备成功证据为 `409001`，权威依赖故障按 §4.2，已提交事实违背契约为 `500001`。

任务中心用此视图取得 `proof_epoch/proof_ref` 查成果 `ACCEPTANCE`，比对确切坐标、根版本、证明与输出摘要，完成同一 `acceptance_id` 的版本保护，再按任务围栏校验取消、资格与期限；同事务固化终态证据与接纳决定。禁止从普通 Run 的空投影、员工读权、最新版本或当前运行纪元推定原证明。若 Engine 已成功但任务中心取消先于根任务接纳，则关闭接纳决定并核对原运行已停止及在途事实；保留 Engine 原成功及私有封存，不覆盖为 Engine 取消成功，不发布根成果。接纳先提交时不得被迟到取消改写。若无生效根取消但原接纳永久不可能（资格确定拒绝、原证明或保护永久不可得、不可延长接纳期限耗尽），由任务中心按其任务协调 API 的 WORKFLOW 根接纳终态矩阵关闭原决定；只有原执行与全部未决事实已收口才落根 FAILED，否则 RECONCILING。根接纳总截止在原运行绑定时锁定，首次远程取证失败不延后起算；到期时即使无接纳 ID 也由任务中心封闭原运行接纳入口。临时故障在期限内按原键核对，资格暂失按任务协调 API 的关闭层级处理，不重派、不重新封存；根任务接纳截止候选 408004 不属于 Engine 运行错误码，也不限制 Engine 原事实对账。根失败或取消不改写 Engine SUCCEEDED 及原私有封存，不发布根成果；保护释放独立按权威关闭事实处理。

##### 4.5.3.3 停止后成果收口（W1 联签候选）

在引擎运行围栏内切断新成果发布后，若已有原成果写入意图，Engine 仍须沿[成果 API 的原写入关闭与查证协议](<大树统一成果服务 API 接口详细设计-正式版-V1.0.md#原写入关闭与查证w1-联签候选>)，凭任务中心独立的原停止决定提交关闭请求，并以操作 07 `FACT` 查原关闭回执。仅比对原尝试、运行、原写入纪元、两键和决定后，方采信 `DRAINED`；原 `COMMITTED` 必须同时保留为独立事实。截止、撤权、失租、拒绝新写、`202`、非 COMMITTED 或空查询均不能证明物理写入已排空。无法取得停止决定、权威证据冲突或仍有未决调用时，保持 `RECOVERY_REQUIRED`；非写意图场景由 Engine 持久事实证明从未出站，不要求制造成果记录。此处成果排空不使用 §4.9C 的 Engine 命令排空字段。

##### 4.5.3.4 原停止决定发现与对账证据交接（W1 联签候选）

- 停止决定发现复用任务中心 A10，新增独立只读阶段 `ARTIFACT_STOP_DECISION_READ`，仅 Engine 停止专用 mTLS 身份和受众。严格请求为 `{phase,task_id,attempt_id,run_id,epoch,purpose,submission_key,commit_key}`，`epoch` 为原写入纪元，不是当前推进纪元。任务中心依已持久绑定及原停止治理事实（取消、截止或已确定的失败停止）登记唯一不可逆的原写入关闭决定；不凭读请求创建决定，不要求原执行权仍有效。引擎通过下述证据视图提供原写入意图及停止事实，任务中心主动核对并登记，不等待成果排空才签发。成功 200 回显全部坐标及 `stop_decision_ref,policy_revision,checked_at,expires_at`；无决定为 `409001`、不可见或无权及依赖错误沿用 A10，均无正向数据。同坐标重复读取或应答丢失后重查返回同一决定标识，查证资格可重新核验，不能重建决定或改用当前纪元。再按成果关闭协议提交；成果服务仍独立验决定。
- 任务中心对账专用身份复用 §2.2 GET 路径，显式 `X-Workflow-Run-View: RECONCILIATION_EVIDENCE`；mTLS、独立受众及原任务运行归属校验，不要求当前执行租约。普通详情、接纳证据与此视图互不回退。200 返回同一主库快照的 `{task_id,attempt_id,run_id,workflow_id,version_id,purpose,definition_digest,manifest_digest,execution_epoch,state,evidence_ref,evidence_digest,deadline_at,stop_reason,stop_at,execution_stopped,graph_completed,node_facts,call_facts,result_intent,consumed_decision_ref,checked_at,read_at}`；适用于已进入停止处理、已截止或待核对的原运行及其终态。若尚无对应治理事实返回 `409001`；不可见、无权、权威故障按 §4.2，错误 `data:null`。
- `stop_reason` 为 `CANCEL|DEADLINE|FAILURE|null`，`stop_at` 为原停止事实持久时间（无停止事实则为 null）；两个布尔量仅在有持久事实时为 true。所有顶层字段必填；`deadline_at` 为原运行不可延长的业务截止。双摘要取原不可变绑定；`consumed_decision_ref` 为已原子消费的终态决定引用，未消费为 null。`node_facts` 为 `{node_instance_key,node_execution_id,node_path,state,epoch,evidence_ref}` 的数组（仅持久节点事实，state 沿用节点枚举）；`call_facts` 为 `{node_instance_key,node_execution_id,execution_epoch,invocation_id,resource_version_ref,action,call_key,request_digest,profile_revision,receipt_ref,state}` 的数组；run_id 取外层原运行，call_key 是 §4.5.2 登记的原业务键，profile_revision 锁定原查证合同，其他字段与该节原坐标逐字一致。state 严格为 `COMMITTED|REJECTED|NOT_EXECUTED|PENDING|UNKNOWN`；前三个终结分支必须提供原权威回执或永久关闭证据引用，后两个允许 receipt_ref 为 null，不构成终结证明。已持久登记但未取得权威查证的调用保留 UNKNOWN，不从本地发送状态推导 NOT_EXECUTED。任务中心以原资源版本和合同修订找到登记的实际查询绑定，以独立事实读资格查询，不能复用执行凭据；查证合同历史不可用则保持待核对。数组元素字段均必填，ID、纪元、摘要及时间沿用本分册类型，未知属性拒绝；`result_intent` 为 null（持久证明从未出站）或原 `epoch,submission_key,commit_key,output_digest,proof_ref,closure_ref`，后两引用未取得时为 null。历史不全不得伪造空数组或无意图证明，返回权威故障。仅传坐标与事实引用，不含业务正文或凭据。证据快照不可变，重复查证可返回更新的快照；决定锁定确切 `evidence_ref/evidence_digest`，不得以最新快照替换。仅该专用视图允许可选 Query `evidence_ref`，省略取当前快照，指定时按原 run_id 与引用精确读回已持久封存的同一快照（含原 checked_at、原摘要）；read_at 为本次主库一致性读时间，不纳入快照摘要，只有省略 evidence_ref 且读取当前事实时才可用于证明当前未消费。每次独立复核当前查证权；其他视图携带该参数返回 400003。可见运行下不存在或已按保留规则清理的引用返回 404002，不回退最新；权威不可用返回 503，不伪造缺失事实。快照在停止或待核对事实发生实质变化时由 Engine 在运行围栏内与相关事实同事务持久登记（含决定消费及终态），当前视图只读主库同一一致性快照，不返回异步滞后的快照作为当前事实；GET 不创建或修改快照；原决定、未决尝试和审计保留期未收口前不得清理或改写，后续快照不覆盖原引用。摘要按联签的 A10 规范化编码及向量校验，覆盖原坐标及所有事实字段，不含自身摘要或本次读回时间。
- 任务中心按快照原坐标独立查询 MCP 原事实及成果 `FACT`（含关闭记录），通过 Definition §2.9 的 `RECONCILIATION_POLICY` 治理视图核验确切封存节点失败策略（运行绑定、双摘要、节点路径及策略规则版本一致），核验运行截止和自身取消意图后签发 §4.8 决定；封版后 [D2 待联签候选](<../../../openspec/changes/archive/2026-12-28-workflow-definition-api-joint-contracts/design.md>)要求 Definition 额外回传不可延长的治理 `expires_at`，签发前核对原检查时刻及实际有效截止，过期须重查。该字段仅属于未启用的 Definition 治理视图，不改变 Engine 活动契约。Engine 同样必须取得权威原事实。快照不是外部权威证明，不能仅凭 Engine 自报或缺失证据签发终态。若无合适决定、证据不全或改变则重新核对；禁止因此新派发、新写或恢复。

#### 4.5.4 W1-C4：准入、错误和生命周期收口

| 交接 | 候选确定规则及须签认的边界 |
|---|---|
| 节点委托 | 普通 MCP 不走默认平台委托链。确需委托时按 Identity §3.4.2 与任务中心 §5.0.3 路径；Engine 用持久意图判断 `tool_ref` 必填及值，任务中心从可信 target 与证据核对，不靠请求自报。绑定尚未写回按任务中心协议 `409001` 有限重查，不等同 Engine 已发正向证明。 |
| 读权限 | 运行、顺序元数据、节点、成果、检查点与命令回执为不同判权对象；授权事实不可用失败关闭。节点不可见时整条及所属事件隐藏；有运行详情但明确无事件权返回 UNAVAILABLE。游标只绑定获准视图，不携带认证许可。 |
| 能力目录 | Definition 持有精确组件声明及 Schema；Engine 基础 GET 仅投影权威声明并叠加真实执行兼容、环境及授权事实。建议采用 Definition 组件契约已经声明的 Schema 方言；不得另造 Schema 或混用 1.0/1.1 双摘要。目标批查只给兼容事实，不代替声明来源。 |
| 错误生命周期 | 接纳前同步拒绝不写假运行终态；接纳后可证失败才写安全失败码。身份故障不伪装成撤权，未知副作用不因 deadline 或 5xx 自动变为 FAILED/CANCELLED。 |
| 命令及尝试 | 命令回执候选 ≥7 天且覆盖自动重试；原尝试查证记录须覆盖任务中心派发及未决期。到期前未决自动延续保留，确认关闭后按治理策略删正文、留必要防重/墓碑事实。墓碑不能证明未受理。 |
| 事件和游标 | 建议独立登记事件最短回放窗、游标最大有效期及权限修订策略；游标失效按 409001 从授权基线重建。禁止因普通 TTL 清除未决调用/接纳/恢复证据。各时间数值和容量拒绝/退避上限待跨域实测签认，不采用本地默认值作为承诺。 |

### 4.6 协议级验收矩阵（补充 §4.4，不是实测结果）

| 编号 | 必测的协议路径 | 判定通过的唯一条件 |
|---|---|---|
| P01 | Start 响应丢失、授予到期、并发迟到请求 | 原尝试发现返回原回执或可信 UNKNOWN；只有互斥永久关闭证据才返回 NOT_ACCEPTED。 |
| P02 | Start 受理与任务中心写绑定之间 Engine 重启 | 原绑定可恢复，不重复运行；无绑定无节点发送。 |
| P03 | RELEASE 输入、材料权限、版本摘要、读取凭据过期 | 原坐标全量匹配且现时授权通过才读；任何禁止条件不出正文、不降级 DEBUG、不加载新版本。 |
| P04 | 普通 MCP 请求丢失与回应丢失两类边界 | 不把网络错误当未发送；只按原坐标查证，无证据保持歧义，不换键发送。 |
| P05 | 在途取消、旧纪元迟到结果、恢复决定重复 | 取消和恢复围栏互斥，旧结果只作证据，同决定不重复消费。 |
| P06 | 成果提交未知、保护响应未知、清理竞争 | 根结果版本与原 proof 一致，无重复提交；无确认保护不接纳，保护释放有原决定证据。 |
| P07 | 节点隐藏、成果撤权、事件序号差距、空页续读 | 无隐藏节点/成果泄漏，允许的顺序元数据不误判丢失，视图改变重建基线。 |
| P08 | 能力目录多版本、修订变化、Schema 方言冲突 | 按组合键不漏项，修订冲突不翻旧页，未知能力不返回假 AVAILABLE，双摘要不混算。 |
| P09 | 委托阶段、持有者、tool_ref、绑定时窗不一致 | 不返回正向证明，不放行发送；普通直连不被强制套用此链。 |
| P10 | 过期回执、游标、未决证据及历史 DEBUG | 过期不是未受理；保留未决证据；旧无范围记录不推定新 NODE 范围。 |

**本轮评审选择：** W1-C1 派发发现及 RELEASE 输入是接口覆盖缺口，不是现有实现故障；采用上述独立只读端口作为技术评审选择，并同步 Engine、任务中心与 Definition 机器评审稿。Identity 受众及实际权威线规尚待联签。W1-C2 至 C4 的原坐标、证明、动作与时窗仍由实际权威确认。本轮不关闭任何未通过门禁。

### 4.7 授权交换、调用时序与责任归属（联签候选）

**身份及判权分层。** 所有新增私有端口沿用平台 TLS/工作负载身份协议（批准的 mTLS、短期专用 Bearer）；受众必须绑定接收宿主及操作，以下动作符号是逻辑用途而非已登记 audience 字符串。每跳使用本服务真实身份与接收方专用凭据，不转发其他服务 Bearer。租户、环境、实际主体取已验真的上下文，不接受自报身份。除持久原引用及关联证据外不保存或记录凭据、输入全文及材料正文。

| 逻辑动作 | 调用方 → 权威 | 资格与返回边界 |
|---|---|---|
| DISPATCH | Engine → 任务中心 | 现有阶段；授予首次接纳，不发节点令牌。原尝试截止、grant 期限不可混为一项。 |
| DISPATCH_FACT_READ（新增阶段） | Engine → 任务中心 | 请求 `{phase,task_id,attempt_id,reader_subject_ref}`，reader_subject_ref 由 Engine 从已验证的原任务中心查证调用者取得，任务中心复核其登记身份、环境、对象级事实读取资格。响应回显全部坐标及原完整 Start 业务绑定、policy_revision、checked_at、expires_at。只读取原尝试事实，即使 DISPATCH 已过期仍可按独立许可核验；不授重新执行。Engine 对事实查询授权有效期内返回，必要时重查。 |
| EXECUTION_READ（新增阶段） | Definition → 任务中心（VERSION）；任务中心本域判定（INPUT） | 消费者均为 Engine；VERSION 请求 `{phase,read_kind:VERSION,task_id,attempt_id,run_id,execution_epoch,workflow_id,version_id,engine_subject_ref}`；最后一项仅取已验证调用身份。响应回显这些坐标及原完整 Start 业务绑定、policy_revision、checked_at、expires_at。INPUT 以 §4.5.1 正式读回坐标及真实 Engine 上下文取得同等判定。核对当前尝试及实际绑定、合法执行/恢复决定、当前纪元及现时资源、版本/发布、输入权限、期限；不以启动 grant 延期替代。 |
| NODE_PROOF（现有） | 任务中心 → Engine | 仅受管委托链，使用现有 §2.9；绑定缺失不先放行。Identity 保持 ISSUE/EXCHANGE/VERIFY 三阶段，不接受事实查证/执行内容读资格作为节点委托。 |
| ARTIFACT_FACT / ACCEPTANCE | Engine 或任务中心 → 成果 | 取实际专用事实读取/完整性证据；不提供下载票据，不授重新执行或接纳保护。 |

两个新增授权阶段均在任务中心现有 `POST /internal/v1/workflow-runtime-authorizations` 下按 phase 互斥扩展：无 Path/Query、无幂等键、严格 JSON；200 data 按阶段完整回显请求字段，另必返 `binding:OriginalBinding,policy_revision:Ref,checked_at:Time,expires_at:Time`，均不可空。binding 由任务中心原记录读取，与请求重复的字段必须一致；Engine 或 Definition 校验回显。`expires_at` 是此次判定最迟使用时刻，不是运行 deadline，不是令牌有效期；不得超过所依赖凭据、政策及许可允许的最早到期，对 EXECUTION_READ 还不得超过原运行 deadline。权威不确定不返回正向许可，重复读取不延长此前判定。任务中心以原绑定与治理决定核对执行围栏，必要时独立读 Engine Run 当前 epoch/state；该读取只用事实/对象读取权，禁止递归申请 EXECUTION_READ，避免授权回路。Engine 是实际运行纪元最终权威；加载和发送前再核对本地围栏。不同 phase/用途/实际主体、环境或原坐标的正向结果均不得互用。

**新增动作登记矩阵（Identity/权限域联合评审输入）。** 以下为用途标签，不是已经颁发的 token scope 或部署 audience；实际登记值由平台权威填写。每行单独验证接收宿主、工作负载主体和对象权限，禁止一个通用运行凭据覆盖全部用途。

| 用途 | 唯一 W1 调用方向 | 不授予 |
|---|---|---|
| 派发发现 | 任务中心 → Engine | Start、取消、恢复 |
| DISPATCH_FACT_READ | Engine → 任务中心 | 内容读权、启动或节点发送 |
| 确切版本执行读回 | Engine → Definition | 编辑、发布、任意版本读取 |
| EXECUTION_READ:VERSION | Definition → 任务中心 | INPUT、节点委托 |
| RELEASE 输入读回 | Engine → 任务中心 | DEBUG、材料正文、节点发送 |
| 原调用事实查证 | Engine → 登记的资源权威 | 新调用、结果正文读取（须另有权限） |
| 成果保护申请/查证 | 任务中心 → 成果 | 用户阅读、直接任务终态写入 |
| 原接纳决定查证 | 成果 → 任务中心 | 根任务写入、新接纳 |

所有行须通过错误受众、其他服务主体、跨租户/环境、旧纪元（适用执行许可）、撤权、过期及证据依赖故障的负向校验。事实读取可以在授权失效前提下按独立现时许可继续查原事实，不能据此放行执行数据。任务中心机器稿含原七个阶段及 §4.9A 的命令决定核验阶段；不新增 Identity 节点委托阶段。命令决定与成果保护交换候选均待实际权威签认。

**授权登记查缺表（本轮，非正式登记）。** 以 Identity 正式 API §3.4.2、§3.4.3 及任务中心 API 的 A09–A14 为准，不创造已登记的部署值。`workloadBearer`、`ServiceBearer` 等 OpenAPI security scheme 名仅是认证机制名称，不能当作 audience 或权限动作。以下是 Engine 全操作覆盖清单；每一逻辑用途必须由平台权威为实际宿主、稳定服务主体、接收方受众和动作配置建立登记记录，尚无证据时标记待联签。

| Engine operationId | 调用者 | 独立动作或判权边界 |
|---|---|---|
| startWorkflowRun | 任务中心 | 派发；原尝试及 DISPATCH |
| getWorkflowRun | 任务中心 | 普通运行读权与员工可见投影独立核验；绑定前仅允许 §4.5.1 查证专用身份及 mTLS，限元数据 |
| listWorkflowRunEvents | 任务中心 | 事件读取；逐节点/成果可见性 |
| listWorkflowNodeExecutions | 任务中心 | 节点轨迹读取；逐节点判权 |
| cancelWorkflowRun | 任务中心 | 取消；现时治理决定和纪元 |
| resumeWorkflowRun | 任务中心 | 安全等待恢复；现时决定、检查点和纪元 |
| getWorkflowRunOperation | 任务中心 | 原命令读取；运行及对应命令范围 |
| getWorkflowRunDispatchReceipt | 任务中心 | 原派发或原取消／恢复事实；共用事实查证身份及 mTLS，按查询模式分别核验当前对象许可；均不授写权 |
| listWorkflowNodeCapabilities | Definition、控制面 BFF | 能力目录读取；环境、视图，不授发布或执行 |
| verifyWorkflowNodeProof | 任务中心 | 受管调用证明；实际调用坐标与当前围栏 |
| checkWorkflowNodeCapabilities（仅目标） | 仅 Definition 专用工作负载 | 能力批查；逐项对象及确切版本，不授调用 |

跨域登记补充：任务中心 A10 的八阶段按实际调用方及用途逐一授权，不因共用路径互认；A12 DEBUG 和 A13 RELEASE 输入使用各自专用受众及证书绑定，任务中心按 `POST /internal/v1/identity/workflow-input-verifications` 的受信 mTLS profile 在线验真。核验身份成功仍须任务中心独立判定原快照及执行资格；不得用旧 DEBUG 凭据、通用 Bearer 或另一个 profile 回退。Identity 归档机器稿已有该路径，但其请求 Schema 仅有 `type: object` 与 `additionalProperties: false`、未声明任何业务属性，成功响应仍引用通用 Success；不能覆盖任务中心 A12/A13 的严格核验报文。该历史缺口已由 Identity 现行权威机器评审稿 `dashu-ai-services/access/dashu-identity/openapi.workflow-input-identity-target.yaml` 补齐，Identity 分册 §3.4.2a 已增加两个受信 profile、字段、响应及错误映射的联合评审增量。保持历史归档不变；五个对端 Schema 须与任务中心快照等价。实际受众、证书映射及 RELEASE profile 仍待三方联签，不以 Schema 补齐替代登记、签发或联验。Definition 旧 VERSION_READ 与新增 EXECUTION_READ 使用互斥头组及身份用途；正式 Identity 分册仍须联合确认新分支，不把旧 grant 当作运行期凭据。普通 MCP 资源事实读权由实际资源权威登记，不默认兑换平台节点令牌；受管路径继续复用 Identity 三阶段。成果保护申请、原保护读取及原接纳决定读取区分三种权限。

登记交付必须逐行写明：稳定主体、接收宿主、实际 audience、动作标识、证书/凭据约束、对象坐标、授权来源、策略修订、有效截止、撤权与错误映射、正反验收证据。没有实际登记值与证据不得勾选 W1-C4。认证机制与 mTLS 的最终联合配置应与机器安全声明一致；当前 Engine/Definition 通用 Bearer 声明不证明全部端口已完成证书约束登记，不能自行扩大或降低正式要求。

**全链路时序（事务边界）。** 无跨服务长事务：每个服务只提交本域事实；远端调用在锁外执行，提交前以本域围栏复核。跨域回执丢失均从原坐标查证，不通过复写并覆盖本域事实达成所谓一致。

| 顺序 | 持久事实及下一步授权 |
|---|---|
| 1 任务受理 | 任务中心验证当前发布/确切版本、输入及预算，持久尝试和原截止；Binding 尚无 Engine run_id。 |
| 2 Engine Start | 在线 DISPATCH，接纳围栏检查期限及唯一性，原子保存 run/原命令/初始事件；回 202。 |
| 3 确认绑定 | 任务中心读原派发发现及 Run，核对所有不可变坐标再提交单一绑定；如果原授权失效，历史绑定可以在独立事实许可下登记，但禁止把它解释为执行许可。 |
| 4 调度加载 | Engine 确认绑定与现时执行资格，读确切封存版及原输入；重算双摘要，校验输入，再以实际纪元取得节点执行资格。 |
| 5 外部调用 | 持久化原调用意图后，以当前获准资源连接直接调用普通 MCP；明确要求委托的动作才经过 Identity/治理/网关相应链。结果不明按原业务事实查证。 |
| 6 成果及运行终态 | 成果服务按原坐标保存不可变证明，Engine 在运行围栏复核后写终态及事件；取消先于终态生效则不得后发成果。 |
| 7 根任务接纳 | 任务中心独立取得 ACCEPTANCE 与保护回执，按根任务围栏作持久接纳决定；正常读侧仍核对员工权限。 |

**逐操作错误决策表（新增端口及授权阶段）。** 以下为 HTTP/业务码组合，错误统一 `data:null`；未知响应、5xx 或网络中断都不证明写命令失败。400001/400002/400003 的适用细分沿用 §4.2（格式、必填、值/组合），401001/401002 区分凭据无效与证实过期，401 必带认证挑战。

| 状态/错误码 | 派发发现 | 正式输入 / 新授权阶段 |
|---|---|---|
| 400 / 400001,400002,400003 | Query 严格解析、缺项、非法值 | 严格 JSON、缺项、互斥字段或非法值 |
| 401 / 401001,401002 | 原事实查证身份无效或过期 | 相应独立身份无效或过期 |
| 403 / 403001 | 已知拒绝事实读取 | 已知撤权、实际主体不符或执行资格到期 |
| 404 / 404001 | 尝试不在可见范围；不区分真实不存在 | 输入/授权对象不可披露；不返正文 |
| 409 / 409001 | 可见权威绑定矛盾，禁止落账 | 可披露的绑定冲突、未完成必要绑定、未准入输入类型或当前围栏冲突 |
| 500 / 500001 | 内部不可继续的契约不变量破坏 | 同左；禁止返回部分正向证据 |
| 503 / 503001,503002,503003,503004 | 数据、身份/策略、其他权威、系统容量失败 | 同左；不伪装已拒绝，不从历史缓存出许可 |

只读接口不产生 409002（无幂等写入）。明确不存在但允许查询原尝试，不用 404 硬猜未接纳，由派发发现状态分支描述证据。服务或网关的超时按责任域真实分类；网关 504001 只表达等待超时，不在查询内部编造异步失败。不存在新的未登记错误码。

### 4.8 完整运行状态与命令决策表（W1 联签候选）

先做当前鉴权、同键重放和同键异参检查；下表仅针对尚未接纳的新键命令，并在同一运行围栏比较 expected_execution_epoch。纪元错 `409001`，同键同参不重新消费决定、不重新比较现时状态；已拒绝的请求不是持久受理回执。取消/恢复决定本身必须来自任务中心且未消费或已明确绑定同一次命令。正常运行推进只由 Engine 执行权威写入。

| 当前状态 | 新取消（同纪元，现时决定合法） | 新恢复（同纪元，现时决定合法） | 普通推进 / 业务截止 |
|---|---|---|---|
| QUEUED | 202；阻断调度进入取消处理 | 409001 | 绑定及资格通过后 RUNNING；确认首纪元未执行且截止到达才 FAILED/408001；否则待核对 |
| RUNNING | 202；进入 CANCELLING 或保留未知事实 | 409001 | WAITING、SUCCEEDED、已确认 FAILED 或 RECOVERY_REQUIRED；截止后停新动作，不能用排队/安全等待码冒充实际运行超时 |
| WAITING | 202；阻断恢复，进入取消处理 | 安全检查点满足条件才 202 并推进纪元 | 已确认安全等待截止才 FAILED/408002（登记评审通过后启用）；不能证明则待核对 |
| CANCELLING | 200 NOOP | 409001 | 阻断全部新推进；确认已停止且在途事实收口后 CANCELLED，否则 RECOVERY_REQUIRED |
| RECOVERY_REQUIRED | 首次合法取消意图 202，保持待核对；已有同纪元取消意图的新键 200 NOOP | W1 HTTP 恢复拒绝 409001 | 只允许原事实查证与经治理决定的对账；未决期间不因 deadline 或 TTL 自动终态 |
| SUCCEEDED / FAILED | 409001 | 409001 | 终态不可复写或恢复 |
| CANCELLED | 200 NOOP | 409001 | 保持终态，外部历史证据仍按事实读取权限查证 |

取消意图是持久事实，与运行状态不同：RECOVERY_REQUIRED 可带已接纳的取消意图，必须阻断任何新节点/恢复/成果发布；重复新键 NOOP 只记录原意图已生效的命令事实，不表示取消已完成。原外部副作用已发生且可确认不再在途时，治理可据真实证据决定收口取消，不能承诺撤销历史副作用。未知成果事实与外部调用事实共同受围栏约束。

**取消与恢复竞争（W1 必签）。** Engine 在同一运行围栏内裁决。取消先提交则阻断恢复；恢复先提交则递增纪元，旧纪元新取消命令返回 409001，不消费决定。任务中心持续保留根任务取消意图并阻断新派发、续办及新授权；按原键或 §2.10 查证未知命令，再读当前 Run。仅在原命令明确未受理、取消仍有效且当前运行可取消时，按现纪元签发新决定和新键；若已受理或 NOOP 则跟踪停止证据，不重发。若再次换纪元则重新核对，有限重查耗尽转待核对；终态按原事实处理。不得把冲突、NOOP 或已受理等同已停止。原取消决定不得跨纪元复用。

**已知正常失败与待核对的分界。** RUNNING 达到 deadline_at 时阻断新推进。在同一运行围栏内确认无先行终态或取消意图、执行已止、无未决调用及成果写入且无待接纳成功证据，原子提交 FAILED 与同码 RUN_STATE，使用 `408003`（W1 评审，登记获准后启用）。已有取消或成功证据按各自路径处理；事实不明为 RECOVERY_REQUIRED，不用超时代替查证。节点 FAILED 及 NODE_STATE 同事务保存安全原因；节点不得使用运行超时码，SKIPPED/CANCELLED 不伪造失败码。

**待核对收口与后续执行分离（正式 W1 候选，不复用 §2.6 本地切片限制）。** 原事实在截止后仍可独立查证，旧纪元只能附证。Engine 汇集原 MCP 权威回执、成果原证明或排空证据、已提交节点事实；任务中心按这些证据作独立治理决定。不得从不存在、超时或单项已确认推断其他在途事实已收口。

| 已证实的原事实 | 原运行允许的收口 |
|---|---|
| 合法取消、已停止，原调用及成果均已裁决 | `CANCELLED`；保留已发生的副作用和私有封存，不公布成果。 |
| 无生效取消，原图已完成、原 MCP 事实全部查清、已有确切原封存证明 | 经决定原子提交 `SUCCEEDED` 及结果事件；根任务仍须独立接纳。 |
| 无生效取消，原 MCP 为可信 `REJECTED` 且封存图失败策略确定该错误已使整图不可继续，执行和全部在途事实已收口、无待接纳成功证据 | 经决定提交 `FAILED` 及同事务运行失败事件；按已登记安全失败码映射，不用传输错误替代。 |
| 原停止原因确为 RUNNING 业务截止，后来取得执行停止、全部原调用及成果已裁决的证据，无生效取消、无先行终态、无可接纳成功证据，且错误码已登记联签 | 经 `FAILED` 对账决定（`failure_code=408003`）原子提交运行 FAILED 与同码 RUN_STATE；保留原事实，不重新开始执行。截止本身不证明停止。 |
| 原 MCP 为可信 `NOT_EXECUTED`，原键永久关闭且迟到调用不能执行 | 有生效取消且全部事实收口时按取消分支；原因为截止时按超时分支；其他情形仅当封存失败策略明确允许以已登记的终止原因收口、全部事实已裁决且无可接纳成功证据时，经决定落 FAILED。不得将未执行虚构为 REJECTED 或成功。仍需重新执行或推进后继时保持 RECOVERY_REQUIRED，另行评审恢复。 |
| 仍需要推进后继（且不存在已证实的终止条件）、任一原调用 PENDING/UNKNOWN、仍有其他未知事实、证据冲突或缺少决定 | 保持 `RECOVERY_REQUIRED`；不发新调用，不重写成果，不开放 W1 `Resume`。 |

**决定交付。** 在既有 A10 授权入口增加只读候选阶段 `RECONCILIATION_DECISION_READ`，仅 Engine 专用 mTLS 与独立受众，按 `{phase,task_id,attempt_id,run_id,execution_epoch}` 查任务中心为该推进纪元登记的唯一有效决定。无决定不返回正向证明。成功回显请求，并返回 `decision_ref,expected_state:RECOVERY_REQUIRED,outcome,proof_epoch,failure_code,snapshot_ref,snapshot_digest,evidence_refs,evidence_digest,policy_revision,checked_at,expires_at`。`outcome` 仅 `CANCELLED|SUCCEEDED|FAILED`；仅 `SUCCEEDED` 的 `proof_epoch` 为原成果证明纪元，其他分支为 null。仅 `FAILED` 的 `failure_code` 必须为已登记的安全运行失败码，其他分支为 null；截止分支只允许 408003。证据集合锁定 §4.5.3.4 的快照引用及摘要、独立权威原调用、成果及原纪元，不带业务正文。证据摘要规则与错误复用 A10 公共线规，具体编码及向量联签；不匹配、撤销或过期不推进。Engine 锁外查决定，取得原证据后在运行围栏内原子比对决定、证据、状态、纪元和适用的取消条件，记录唯一消费、终态与事件；重放只能核对原消费结果。跨纪元接纳还须由决定明示原成果纪元与允许的当前推进纪元。该读阶段不授新写或发起恢复资格，未联签只能登记事实。

**对账决定竞争与重放（同一 W1 候选）。** 任务中心在原尝试围栏串行登记取消意图及终态对账决定；登记不是 Engine 已消费。取消先于非取消决定登记则不得签发该决定。决定先登记而后取消时，任务中心立即封闭后续非取消决定及其证据刷新、保留根取消意图并按原命令查证路径处理 Engine 停止；已发短时证据不能保证即时撤回。Engine 在同一运行围栏内串行裁决本地取消与决定消费：本地取消先提交则拒绝非取消消费，非取消终态先提交则保留原终态，迟到取消不改写。根接纳仍由任务中心围栏独立裁决，根取消先于接纳则不得发布，即便 Engine 已成功。禁止承诺跨库同时原子提交。

决定响应明确增加 `snapshot_ref,snapshot_digest`（指 §4.5.3.4 原快照），与 `evidence_digest`（覆盖完整外部证据集合）分开。Engine 在锁外按确切引用核验历史快照及外部证据，在本地围栏比对当前全部相关事实与原快照所锁定的语义事实；时间戳刷新本身不构成事实变化。决定未消费、仍有效且事实相同时重复读取原决定；响应丢失或过期先按原决定及原运行查证消费。过期证据仅在任务中心重新核权、确认原决定未消费且事实未变时按下表刷新同一决定的查证时窗，不改决定内容。欲替换决定（含改为 CANCELLED），须先确认旧决定未消费且旧证据已到期、Engine 不可逆提交点严格拒绝过期证据；任务中心在原尝试围栏停止签发及刷新，并固化此前持久累计的最大 expires_at；到期后以原 run_id 重新取当前对账视图，并查证原终态消费事实。仅当 Engine 主库一致性读证明仍为原推进纪元 RECOVERY_REQUIRED、原决定未消费且当前一致性读的 read_at 不早于该最大期限（含联签时钟误差界）时，才可换决定；时限档不能保证提交点约束时不得使用本替换规则。若不能证明，则等待原事实，不并发签发冲突决定。原已提交终态以 Engine 权威记录为准。此过程不新增命令、不启用 Resume。

**决定查证时窗矩阵（同一 W1 候选）。** 首次出具、尚有效的重读及过期续期均按同一资格判断；续期仅延长查证证据时窗，不延长业务截止或恢复执行租约。已消费或终态先发生时只查原消费事实，不出新证据。

| 原决定 outcome | 原取消事实 | 其他前置条件 | A10 动作 |
|---|---|---|---|
| CANCELLED | 原同一合法取消持续生效，且仍适用于原运行推进纪元 | 决定未消费、未封闭、当前查证资格有效，锁定的原证据语义不变，执行与在途事实已收口 | 按原 decision_ref 出具或刷新证据；不因取消本身拒绝续期，不要求执行资格仍有效 |
| CANCELLED | 原取消不存在、不再适用或事实冲突 | 任意 | 拒绝正向证据，重新核对；不得新造取消或复用旧纪元决定 |
| SUCCEEDED / FAILED | 无优先生效的取消意图 | 决定未消费、未封闭、当前查证资格及对应终态条件仍成立，锁定证据语义不变 | 按原 decision_ref 出具或刷新证据 |
| SUCCEEDED / FAILED | 已生效取消 | 任意 | 停止出具及刷新，保留原已发证据期限，按原消费查证路径裁决 |
| 任意 | 任意 | 已消费、已封闭、资格失效、事实变化或无法确认 | 不出具正向证据；已消费查原终态，其他按已知拒绝/权威故障或待核对处理 |

**签发期限围栏。** A10 `RECONCILIATION_DECISION_READ` 不创建业务决定、不消费决定、不推进运行；但为保证短时证据可安全替换，允许且必须持久登记安全元数据。任务中心在原尝试同一短事务内核对决定、取消、查证资格、当前签发闸及锁定证据，确定本次 checked_at/expires_at，并将 `issued_until=max(issued_until,expires_at)` 写入原决定记录；成功提交后才能返回证据。`issued_until` 初始为空，无论响应是否送达都计入，事务失败不返回正向证据。关闭签发闸（包括取消使非取消决定停刷）与该事务串行，关闭时永久固化 `issued_until`，不得降低、重开或在锁外续签；正在发送的已登记响应纳入该上界。替换只使用已关闭闸的持久上界（从未签发则以关闭事务事实证明无证据），严格按前述 Engine 不可逆提交截止及当前未消费查证进行。时钟误差、事务提交上界或历史完整性无法保证时禁止替换，保留待核对。已关闭的旧决定不再刷新，若需新决定须按替换条件另行登记。除该安全元数据例外，A10 其他只读阶段的业务无写入原则不变。

**终态治理桌面推演（文本规则核对，不是实现验收）。** 下列组合覆盖本次续期、签发围栏和根接纳的竞争边界；完整根状态矩阵见任务协调 API，真实故障验收为 P1-10-44～46。

| 场景 | 预期裁决 |
|---|---|
| CANCELLED 证据丢失或过期，原取消仍有效且原事实不变 | 按原决定续期，Engine 可在当前有效时窗内消费；不借续期恢复执行 |
| 非取消决定尚未出具证据，根取消先登记 | 同围栏关闭签发闸，无证据可迟到；按原消费查证及取消路径处理 |
| 非取消证据先签发并持久登记期限，随后停刷，响应迟到 | 迟到证据仍计入固化上界；已过期不可提交，尚有效时本地取消与消费串行裁决；不可提前换决定 |
| 签发事务失败或响应丢失 | 失败无正向证据；已提交但丢响应仍保留期限上界，同决定按矩阵重查 |
| 旧期限已到但无法证明 Engine 当前未消费 | 保持待核对，不签发冲突决定；仅满足严格提交点与当前一致性读才替换 |
| Engine 成功，保护查证临时不可用且接纳尚未截止 | 根 RECONCILING，按原 acceptance_id 重查，不新派发 |
| Engine 成功，接纳期限耗尽或确定永久失败，但仍有未决事实 | 持久关闭接纳，根 RECONCILING；后续全部收口且无优先取消才根 FAILED |
| Engine 成功后根取消先于根接纳，全部事实收口 | 根 CANCELLED，Engine 原 SUCCEEDED 保留，不发布成果 |
| 根接纳已先提交，后到取消或保护释放应答丢失 | 根 SUCCEEDED 不变；按原决定核对保护释放，不改写终态 |

### 4.9 W1 联合配置档与签认规则

**参数采用一个跨域配置档，不在各 API 私自设默认。** 下表为工程评审建议值（不是生产承诺），取可复核的本地切片参考和清晰的依赖关系作为初始联调基线。所有服务部署需读取同一获准修订，并验收边界值；若容量实测不满足，联合调整修订，不单方面放宽。业务值/材料的领域限制可更严，不能扩大接收方限制。

| 参数 | 建议初始值 / 约束 |
|---|---|
| Engine 有 Body 命令上限；正式输入读取请求上限 | 32 KiB；16 KiB；按 UTF-8 实际字节计，读取前有界；超限按平台报文格式/值规则拒绝，未定独立状态不私设错误码。 |
| 输入读回上限 | input_values 候选 1 MiB；整体响应含回显和材料引用必须另有一致总字节上限，W1 纯值候选 2 MiB；不在 JSON 内嵌材料或二进制正文。 |
| 内部同步请求预算 | 候选 6 秒（包括认证、权威查询、读取和提交）；调用者分配剩余预算，禁止每跳重新开始 6 秒。超时查事实；业务 deadline 不因续读重置。 |
| 判定有效期/时钟 | 初始联调选择最大证据年龄 5 秒（与成果 A0 §1 的候选对齐）；执行授权的 expires_at 取 checked_at+5 秒、凭据有效期、当前政策界限及适用执行截止的最早值。`RECONCILIATION_DECISION_READ` 的治理证据取 checked_at+5 秒、专用凭据有效期、治理政策或决定自身另设的更早有效边界的最早值，不纳入原运行 deadline_at 或执行租约到期；其他历史事实读证也不因执行截止本身失效，按各自阶段核验。治理证据不得用于新执行、写入授权或恢复，签发仍受 §4.8 的签发闸和 outcome 约束，消费仍在 Engine 不可逆提交点严格拒绝过期证据。到期或策略修订已知变化重新核验，不能靠缓存续期；提交/发送前复核实际围栏。时间使用 UTC 微秒，以权威时钟为准，时钟不可信停止放行，不扩大容差。此数值待联合签认。 |
| 根接纳总截止 | 任务中心在首次派发前按原尝试持久锁定接纳配置修订及计算输入；正常绑定或回执丢失后补绑定均按 §2.10 回执核对原派发 binding.deadline_at，按原值持久化 accept_before：原运行 deadline_at 加有限 root_acceptance_grace，与原策略独立适用的接纳硬截止取最早值。宽限值须联签，无生产默认值；原记录缺失或冲突时待核对，不以最新配置重算。锁定截止不冻结当前资格或撤权，且根接纳截止不约束 Engine 对账治理证据。 |
| 读侧分页 | 默认 50、最大 100；游标传输最大 384 字符为初始候选。权限视图/筛选/修订/保留位变化返回 409001 并重建基线。 |
| 只读重查 | 候选指数退避 1s、2s、4s…上限 30s，带抖动（遵守较长的获准 Retry-After）；自动查证预算候选 5 分钟，耗尽后登记待核对并转后台治理计划，不循环占用同步请求。未决事实仍保留。 |
| 同步写命令重试 | 仅在当前授权及同键同参条件下有限重放；Start 未受理响应时优先派发发现，不靠换键；任何未决外部副作用仅查证。确认拒绝、参数错误、冲突和额度耗尽不盲重发。 |
| 普通命令回执 / 事件回放窗 / 游标时效 | 初始提议各为 ≥7 天 / ≥7 天 / ≤24 小时；同时命令须覆盖最大自动重试期，游标不得突破实际保留边界。实际保留修订需结合租户隔离、数据治理、存储容量签认；独立清理不得丢失未决事实。 |
| 尝试防重及原证据 | 至任务中心确认无后续派发且所有调用、恢复、成果接纳和审计保留条件关闭；保留必要的最小防重证据，查证完整性不足只返 UNKNOWN。不能用 7 天命令 TTL 取代本约束。 |

**签认清单。** 合同选择由各权威正式协议记录，不能用本表的候选值替代：任务中心/Engine 签认原截止围栏、发现报文和完整绑定；任务中心/Identity/Definition/Engine 签认 EXECUTION_READ 及 RELEASE 输入授权与回显；资源发布和 MCP 业主签首个动作原证据；成果和任务中心签接纳保护；平台规范所有者签错误、容量、时钟、证据期限及保留配置档。基础 Engine 机器评审稿现为 10 项、目标 11 项（同一新增发现操作加上原目标能力批查；DEBUG scope 仍是字段扩展）；新增正式输入属于任务中心，不计作 Engine 操作。先完成各域机器协议全量请求/响应 Schema 校验及 P01–P10（含新增的无 ID、全绑定、期限围栏、授权阶段互斥分支），然后才冻结。不宣称上述候选已联签或实现。

#### 4.9.1 W1 跨服务联合确认台账（2026-12-27 启动）

跨服务联签为必做交付门禁，不作为可选优化。九项正式设计已定稿，联合确认只针对跨域契约及其必要增量，不重新评审已确定的服务分工。由相关领域的权威分册共同记录确认结果；统一维护的设计可集中确认，不额外引入人工审批流程。设计规则对齐、完整线规确认、机器契约复验、真实联验及生产放行分别记录，不相互替代。

| 编号 | 责任域 | 设计确认基线 | 当前未闭合事项 |
|---|---|---|---|
| W1-J01 | Engine / 任务中心 | 先受理、原尝试查证、完整绑定；取消与恢复按原决定和纪元裁决 | §2.10、A10 授权阶段完整报文及双端验收；首期持久围栏设计已选定，实施生效点、撤权边界及全副本证明待签验（§4.9C） |
| W1-J02 | Engine / Definition / 任务中心 / Identity | 绑定后按当前资格读取封存版本与纯值输入；历史治理读权独立于执行权 | 版本、输入及封存策略视图完整线规、授权主体与受众登记、策略枚举及编码向量 |
| W1-J03 | Engine / 资源发布 / MCP / 任务中心 | 原调用键、五档权威事实、禁止未知副作用重发 | 首个真实资源动作的查证合同、确切资源版本、授权及权威回执样本 |
| W1-J04 | Engine / 成果 / 任务中心 | 四阶段写入证据、原写入止写与排空；无批次亦可查关闭事实 | A0 完整 WORKFLOW 请求响应、关闭变体及独立意图证据端的机器契约 |
| W1-J05 | Engine / 成果 / 任务中心 / Definition | 原证据快照、决定续期围栏、根接纳保护与终态矩阵 | A0 接纳保护三项交换、原策略查证、根接纳宽限值及重取规则的完整线规 |
| W1-J06 | 平台规范 / 上述领域 | 独立治理时窗、统一错误及保留原则 | 统一配置档实际值、候选错误码登记、时钟及证据期限验证；不得以建议值当生产配置 |

**第一阶段设计联合确认记录（2026-12-27）。** 以总体 V3.5 §14.10 和各权威分册为依据，集中确认下列共同业务规则，作为下一阶段补齐线规的唯一设计输入；不等于各域完整契约联签通过。

| 编号 | 已确认设计规则及权威依据 | 下一阶段必须产出 |
|---|---|---|
| J01 | Engine §4.5.1、§4.8、§4.9C 与[任务协调 API §5.0](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)：原尝试唯一、先绑定后执行、两档负证不得混用；采用哪一提交模式由存储可证明的提交语义决定，不预设已能满足严格物理时限。 | §2.10 与 A10 完整双向契约、§4.9C 的首期选型及实施证明、原坐标正反向量（首期选型已确认） |
| J02 | [Definition API §2.9](<大树 Workflow Definition API 接口详细设计-正式版-V1.0.md>)、任务协调 API 和[Identity API §3.4.2–3.4.3](<../01-平台权威契约/身份认证服务 API 协议-正式版-V1.md>)：当前执行读权、原事实读权和封存失败策略读权隔离；W1 仅纯值输入；普通 MCP 不默认兑换平台令牌。 | A10/Definition/Identity 的请求响应、策略枚举和实际授权登记；不扩大普通读权 |
| J03 | Engine §4.5.2 与[发布模块 API](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)：发布权威锁定查证配置，业务服务持有原调用裁决权；五档状态、历史合同保留、独立查证，不发明通用 MCP 查证路径。 | 资源所有者提供首个确切动作合同和八类故障证据；在此之前不宣称该资源已准入 |
| J04 | Engine §4.5.3.1、§4.5.3.3 与[成果 API](<大树统一成果服务 API 接口详细设计-正式版-V1.0.md>)：四阶段证据独立核验；受理止写不等于排空；无批次关闭为独立 FACT 变体；原提交事实不改写。 | A0 WORKFLOW 全量报文及关闭协议、证据端、键派生向量与权限矩阵 |
| J05 | Engine §4.5.3.2、§4.5.3.4、§4.8，任务协调 API 的 WORKFLOW 根接纳矩阵及成果 API 接纳保护：根接纳独立于运行成功；原尝试锁定总截止；旧决定关闭不重开；原快照、证据续期和消费受同一决定围栏裁决。 | 三项保护交换的完整线规、根接纳宽限修订、快照摘要向量、资格暂失与永久关闭反例 |
| J06 | Engine §4.9 与[平台错误码规范](<../../02-约束规范/05 - 平台统一错误码规范 V1.2.md>)：执行授权与终态治理时窗独立；408003 为运行超时候选、408004 为根接纳超时候选；统一档不私设生产默认。 | 配置档明确值及适用范围、错误码正式登记、保留与时钟验收；候选值维持禁用直至确认 |

第一阶段结论：上述六组的职责、事实来源、顺序和失败关闭原则已作为现行设计共同基线确认；发现 J03 原发布分册缺少反向准入约束，本轮已补齐。完整报文和外部资源证据仍有缺口，因此不标记任何 J 项完整契约通过。下一阶段优先处理 A0 与 A10 的全量线规，再合并其余分面，不能直接跳到冻结。先闭合 J01–J06 的权威报文与配置，再同步各域 OpenAPI 并执行正反例与 P1-10 对应故障验收。实际登记、验证或责任域确认缺失时保留待确认状态，不以历史 9/9 回放替代。完成情况以本台账及各权威分册记录为准。

**第二阶段 W1 报文进度。** J04/J05 已形成[成果 A0 WORKFLOW/RELEASE 首条链路与保护交换](<大树统一成果服务 API 接口详细设计-正式版-V1.0.md>)；J01/J02/J04/J05 的任务中心侧报文见[任务协调 A10 §5.0.3 与 A14 WORKFLOW 增量](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)。成果每阶段独立向 A10 `ARTIFACT_WRITE_VERIFY` 核实当前任务资格，再与 Engine §4.5.3.1 原意图证据配合；不是新的 Engine 路由。A14 查原接纳决定，不借用员工读权或 Engine 终态。剩余工作：全域 A0 原定归档、完整权威编码与生产配置值、Definition/Identity/MCP 实际登记及权威样本、各域机器稿与联验。未将任一联合确认项标为完整联签通过。

#### 4.9.1a J02/J03/J06 第二阶段补充（联调候选，不是生产登记）

本轮新增 [Definition §2.9 策略投影](<大树 Workflow Definition API 接口详细设计-正式版-V1.0.md>)、[Identity §3.4.2a 受众矩阵](<../01-平台权威契约/身份认证服务 API 协议-正式版-V1.md>)、[资源发布 J03 查证映射](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)。A10 绑定档回显与 §4.9A 对齐。尚未取得实际部署登记、首个真实 MCP 动作合同及权威故障样本；本节仅用于双端复验，未通过全量联签。

**联调档 `W1-TEST-01`。** 沿用 §4.9 的 6 秒总预算、5 秒最大证据年龄；仅测试取 `root_acceptance_grace=60s`、权威时间区间相对估计值最大单侧误差 `100ms`。生产须另行签认配置修订、时间源、误差上界、保留窗及受众映射。各服务按同一修订验证，缺值、超界、失同步或无法证明提交点时间时停止放行，不推延期限。提交用权威时间上界严格小于 `expires_at`，排空用下界大于或等于全部已签期限；不以本机时间或误差补偿延长证据。

| 测试条件 | 必须得到的结果 |
|---|---|
| `checked_at=02:00:00.000000Z`，治理证据其他有效界限均晚于 02:00:05 | `expires_at=02:00:05.000000Z`；即使原运行已截止也不缩短治理时窗。 |
| 估计时刻 02:00:04.900000Z，误差 ±100ms | 上界等于截止，拒绝提交；下界仍未达截止，不得确认排空。估计时刻 02:00:05.100000Z 时下界已达截止，其他排空条件齐备才可确认。 |
| 原运行截止 02:00:00，独立接纳硬截止 02:00:30 | `accept_before=02:00:30`；无独立硬截止则为 02:01:00。补绑定跨修订仍用首次派发前锁定值。 |

**A10 与 Engine 摘要候选。** 采用 RFC 8785 JCS 的 UTF-8 字节，无 BOM、无尾换行，摘要为 `sha256:` 加 SHA-256 小写十六进制。拒绝重复键、非有限数、非安全整数、无效 Unicode；不做 Unicode 归一化。时间统一 UTC 六位小数 `Z`，纪元为无前导零的正十进制字符串。只对已校验的完整投影计算，不补缺失字段、不删除显式 null。

- 策略投影取 `policy_schema_version,policies`，排序见 Definition §2.9。原版本及双摘要仍须独立核对。快照摘要取 §4.5.3.4 完整 `data` 去掉 `evidence_digest,read_at`，保留原 `checked_at` 和 `evidence_ref`；`node_facts` 按 `node_instance_key,node_execution_id`，`call_facts` 按 `node_execution_id,invocation_id` 逐项 UTF-8 字节升序，重复键拒绝。仅刷新 `read_at` 不改变摘要。规范化前须核对节点与调用归属、原纪元和路径，不能仅按排序键认定事实相同。
- 决定的 `snapshot_digest` 等于原快照摘要；`evidence_digest` 取 `task_id,attempt_id,run_id,execution_epoch,snapshot_ref,snapshot_digest,evidence_refs`。候选 `evidence_refs` 为 `{kind,ref,digest}` 数组，按 `kind,ref` UTF-8 字节升序，重复键拒绝。`kind=MCP|POLICY|ARTIFACT_PROOF|ARTIFACT_CLOSURE`，引用须能定位原权威证据；策略引用由任务中心持久保留原版本、双摘要及投影的对应关系。每项摘要按所属权威合同计算，缺失或无法重查不得签发。每个原调用、实际成果证明及关闭记录须逐项覆盖；策略按原版本重读并比对投影，不能以任务中心自报替代 Definition。无对应事实时不造引用；须有原快照及独立权威证据支持缺项。续期不更换证据集合；不得用测试摘要代替权威证明。

**编码向量。** 以下为纯编码测试，示例引用及外部摘要不代表真实业务事实。每行 JSON 即规范字节，另见资源发布 J03 的 `{}` 请求摘要。修改任一原坐标、策略或事实后保留旧摘要须拒绝；对象键重排不改变摘要，数组乱序在验形阶段拒绝。

**策略投影**：`sha256:c3fd43388004a6f854c1c21808cafe5b1531423e80b4134aaf5246f1484cb44a`

```json
{"policies":[{"ancestor_policies":[],"failure_policy":{"max_retries":0,"not_executed":"UNRESOLVED","rejected":"FAIL_GRAPH"},"node_path":["mcp"]}],"policy_schema_version":"1.0"}
```

**原快照**：`sha256:a8687b6bf3e2c0279c7b7ae867bacefedc1258bfdbb620c6634ddddce4f8fb6a`

```json
{"attempt_id":"attempt-1","call_facts":[{"action":"demo","call_key":"key-1","execution_epoch":"1","invocation_id":"inv-1","node_execution_id":"00000000-0000-4000-8000-000000000002","node_instance_key":"instance-1","profile_revision":"rev-1","receipt_ref":"closure-1","request_digest":"sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a","resource_version_ref":"res-v1","state":"NOT_EXECUTED"}],"checked_at":"2026-12-27T02:00:01.000000Z","consumed_decision_ref":null,"deadline_at":"2026-12-27T02:00:00.000000Z","definition_digest":"sha256:e398848a61f020158676ca16bba062c68140e4d068a39df12497f477a20c4f73","evidence_ref":"snapshot-1","execution_epoch":"1","execution_stopped":true,"graph_completed":false,"manifest_digest":"sha256:57f9a16ec01fca7e00ef59d081f545d82aa56da1da9e3bf6b00e8f6e543730cc","node_facts":[{"epoch":"1","evidence_ref":"node-1","node_execution_id":"00000000-0000-4000-8000-000000000002","node_instance_key":"instance-1","node_path":["mcp"],"state":"FAILED"}],"purpose":"RELEASE","result_intent":null,"run_id":"00000000-0000-4000-8000-000000000001","state":"RECOVERY_REQUIRED","stop_at":"2026-12-27T02:00:00.000000Z","stop_reason":"DEADLINE","task_id":"task-1","version_id":"00000000-0000-4000-8000-000000000004","workflow_id":"00000000-0000-4000-8000-000000000003"}
```

**决定证据集合**：`sha256:653d687d92a66c380805df25d59493347981dbe16fe7b15c1303ef59d2b21874`

```json
{"attempt_id":"attempt-1","evidence_refs":[{"digest":"sha256:8b7acde78c83b5d82f59e971fbb96b4a6169d488703f2eb3eb991e7531a299fe","kind":"MCP","ref":"closure-1"},{"digest":"sha256:c3fd43388004a6f854c1c21808cafe5b1531423e80b4134aaf5246f1484cb44a","kind":"POLICY","ref":"policy-1"}],"execution_epoch":"1","run_id":"00000000-0000-4000-8000-000000000001","snapshot_digest":"sha256:a8687b6bf3e2c0279c7b7ae867bacefedc1258bfdbb620c6634ddddce4f8fb6a","snapshot_ref":"snapshot-1","task_id":"task-1"}
```

封存键单独按原提交键原始 UTF-8 字节计算，不加 JSON 引号。测试输入 `abc` → `artifact-commit-v1-ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`（仅测试派生函数，不验证提交键准入）。

**机器稿同步进度。** [A0 独立评审稿（已按设计交付封版归档）](<../../../openspec/changes/archive/2026-12-28-implement-unified-artifact-service/api.md>)已建立，归档不等于全域冻结或实施准入，机器草案覆盖 W1 写入与保护的 10 个方法（操作 07 两视图共用路径），另补 08–14 七项读取与访问候选；A14 仍归任务中心。Engine 基础/目标稿、Definition 基础/目标稿、任务中心 A10/A14、Identity 及资源发布的评审增量列在 `x-w1-joint-review`，不改既有 `paths`。这些扩展需单独复验，不会由常规路由生成自动启用。全域 A0、对账证据动态语义验收、MCP 实际合同和生产登记仍待闭合。

### 4.9A 全量复审修订（联合评审候选，仅在相应增量内优先于旧示例）

**绑定版本。** 任务中心在派发前以获准部署档持久锁定 `contract_profile: BASELINE|TARGET`，Engine 与 Definition 由受信宿主配置确认该档，从不由正文是否含 `scope` 推断。`DISPATCH` 正向结果及 `DISPATCH_FACT_READ`、`EXECUTION_READ/VERSION` 的 `200 data` 均回显由任务中心保存的 `contract_profile`，并按该值选择原绑定形状（`DISPATCH` 平铺字段，其他两阶段用 `binding` 对象）：基础版禁带 `scope`；目标 DEBUG 必返实际持久范围；RELEASE 两档均不得带范围。Engine §2.10 基础和目标响应保持各自原形状；调用方就原尝试所锁定的契约比较完整绑定，档位不符拒绝，不跨档回退。旧记录只有独立且可追溯的历史部署／派发事实才能归入 BASELINE；无证据保持待核对，绝不补造范围。

**DEBUG 当前读资格。** 复用原纯值 DEBUG 路径和独立 Identity DEBUG 核验档；现行 W1 调用成组携带 `run_id,execution_epoch`，并回显两项及原双摘要。任务中心按原绑定、可信 Engine 身份、实际当前纪元、用途、授权及有效期判定；可使用独立事实读查 Engine，不递归获取内容授权。旧无坐标报文仅允许明确配置的迁移档，现行档缺字段直接拒绝，不重试成旧报文。不扩展材料正文读取；基础历史不合成 `scope`。

**决定验真。** 任务中心先持久化取消／恢复决定，再以原命令键调用 Engine。Engine 复用任务中心 A10 的 `COMMAND_DECISION_VERIFY` 阶段，只允许专用 Engine 工作负载、mTLS 与专用受众；请求绑定命令种类、决定引用、原幂等键、稳定命令发起主体、task/attempt/run、expected epoch；恢复必带原检查点，取消禁止带检查点。租户环境来自认证上下文。任务中心从原决定及治理事实验真，拒绝未知、不符或已撤销决定；正向回显原坐标、政策修订、检查与到期时间。恢复证据同时受原业务及检查点期限限制；取消可在业务截止后按独立治理许可查证。依赖失效不得返回许可。A10 按 `403001` 拒绝已知撤销、已过有效期或无权的调用，`404001` 处理不可见决定，`409001` 仅表示可披露的原命令绑定或纪元冲突；不能验真按实际依赖故障处理。现行 DEBUG 输入同样用 `409001` 表达可披露的绑定或纪元冲突，不泄露原输入。

在当前命令调用授权下，同键同参优先返回原已提交回执，不用重取已消费或过期决定；同键异参按 `409002`。新命令只在短期证据有效内、实际运行围栏下原子比较纪元和检查点、登记原决定消费及命令回执；原决定不得支撑第二次生效。不同键只可凭绑定其自身的新合法取消决定在可 NOOP 的状态记 `200 NOOP`。A10 是只读，不代 Engine 写消费事实。远端核验不持有本地写锁；到期、已知撤销或纪元改变时失败关闭。已发短期证据可用窗口及撤权生效模型须由权威联签；不宣称分布式即时撤回或用快照掩盖并发撤权。

**节点定位诊断。** 在现有 `GET /internal/v1/workflow-runs/{run_id}` 的 `FAILED` 成功信封增加可选 `diagnostics`（最多 20 项）。失败事实先提交，然后在当前授权视图投影 `{stage,node_id,path}`；stage 为 `COMPILE|INPUT_VALIDATION|EXECUTION`，path 是相对不可变版本定义或输入快照的 RFC 6901 JSON Pointer。可定位且有权时必须返回节点和字段路径；全局问题可用 `node_id:null`。编译／输入校验失败可在零节点执行记录时提供定义节点定位；受限项整条过滤，不返回计数、原值、供应商报文、秘密或堆栈。非失败运行不返回该字段。接纳前仍按同步错误信封拒绝，不创建假运行；节点级编译、输入 Schema 校验按 W1 接纳后执行。事件不携带诊断详情，客户端凭运行 ID 授权查回。

**线规收紧。** NOOP 只属于 CANCEL；异步失败码使用平台登记的阶段白名单，排除客户端码，节点不得使用运行排队或安全等待超时码。`408002` 仅作评审样本，登记完成后方可产生。结果／证据引用及游标有值时必须非空，明确不可用时按原 `null`／`UNAVAILABLE` 规则。能力批查唯一键为 `(type,node_version)`，同版本多摘要是冲突输入 `400003`；JSON Schema 拒绝完全重复对象，组合键与回显顺序由跨字段规则另验。手册以逐状态错误枚举为准，目标批查不返回 `409002`。

### 4.9B 原命令查证、证据保留与读侧线规（联合评审候选）

- **只读查证。** 任务中心在发送前保留原任务、尝试、运行、命令种类、决定引用、原键及期望纪元。复用 §2.10，三个附加查询字段必须全有或全无，否则 `400003`。取消／恢复分支须验证专用 mTLS、当前事实读取动作、租户环境及原任务和决定的归属；A10 `DISPATCH_FACT_READ` 按 §4.9C 核对原决定及对应读权，不把它当成命令事实或当前写权。决定引用是公开程度受控的非秘密标识，不是许可；访问日志应过滤完整查询串。Engine 按原决定核对其事务内记录，不凭当前运行状态推断。普通回执查询仍只接受 `operation_id`。
- **命令查证结果。** `RECORDED` 回原回执和原期望纪元；任务中心对照其原决定坐标，`NOOP` 只属于取消，不代表运行已取消或决定一定产生了状态转换。`RECORDED_EVIDENCE_EXPIRED` 仅凭可信历史提交墓碑返回，不附原回执或纪元；`UNKNOWN` 表示无法确定，两字段为空。已授权且同一尝试内可披露的绑定冲突为 `409001`，跨边界统一不可见；依赖故障用对应 `503`，不伪造 UNKNOWN。后两态均不可据此补写消费事实、换键重发、启动新的恢复或宣布未受理；UNKNOWN 有限退避，超限进入人工治理核对。
- **独立保留。** 原命令事实须与接受或 NOOP 回执同事务提交；Start 同事务保存完整原绑定和受理回执的查证副本。普通回执到期不能删除查证副本。查证正文至少覆盖协定的重试／对账窗口，并延续到任务中心已持久确认对账关闭；关闭证据通过现有 A10 `DISPATCH_FACT_READ` 成功响应可选成对回显 `writes_drained_at` 与 `reconciliation_closed_at`；仅任务中心权威能在持久封闭该尝试全部对账且不再签发该尝试的治理决定后写入。该值不得晚于 `checked_at`，不能用任务终态或 A10 过期推定。关闭证据缺失、不可核验或依赖故障不得清理查证正文。仅在 §4.9C 对账关闭、有效关闭证据核验通过且保留窗口到期后，才可按治理策略删除正文，保留可证明事实和防重的最小墓碑。Start 只剩已受理墓碑时返回 `ACCEPTED_EVIDENCE_EXPIRED`，不附回执或绑定；该状态只证明历史受理，不能当作完整绑定，不得重派。`NOT_ACCEPTED` 按 §4.5.1 的两档判定：严格时限档证明无迟到提交，不要求先封闭整个尝试；持久围栏档须尝试级封闭证据。两档均须原截止已到、历史完整且明确从未受理；没有记录不等于未受理。后续对账关闭和清理仍按 §4.9C，不因严格时限档先取得负证而省略。
- **游标和目录。** 请求游标与分页响应使用同一非空、最长 384 字符的不透明类型，禁止 `UNAVAILABLE`。仅运行详情可使用该占位；分页结束用 `next_cursor:null`，事件页 `resume_cursor` 必为可用游标。目录修订非空；同一修订与授权视图内按 `(type,node_version)` 全序翻页，修订或可见视图改变时拒绝旧游标并重新建立基线。目标能力批查仅 Definition 专用工作负载可调用。
- **诊断文档根。** `COMPILE`、`EXECUTION` 的路径相对于该运行封存版本的定义 JSON 根；执行期只能映射回定义中的已声明字段或端口，不能传运行时载荷路径。`INPUT_VALIDATION` 相对于原输入快照的 `input_values` 对象根，不包括信封、范围和材料。按 RFC 6901 编码；仅可投影授权可见的结构字段、已登记的端口名与固定结构索引。遇动态键、受限段或无法安全映射时，截断到最长可安全披露的结构路径；只有全局且根可见才允许空指针。无安全定位则过滤整条，不回传动态段、替换标记、原值或隐藏数量。

### 4.9C 原事实查证与关闭边界（联合评审候选，优先于历史示例）

**节点标识。** 两档均以 Definition 封存 `Node.id` 为准，非空字符串，按原 Unicode 序列精确匹配。轨迹、筛选、诊断和目标 DEBUG 的入口及路径各段沿用同一值，不套用业务 Ref、128 或 256 字符上限。查询按 UTF-8 百分号编码一次，解码一次，不裁剪、折叠大小写或规范化；原值超出传输预算时显式拒绝该次请求，不替换 ID 或扩大筛选。不得把路径拼接成单个 ID。无可披露节点时诊断仍按 §4.9B 过滤或置空。

**原绑定。** 仅允许 §4.5 中 Start 查证成功报文列出的八项必填字段和原有 `budget_ref`、条件 `release_ref`、目标 DEBUG 原 `scope`。已持久字段逐项比较存在性和值，未声明字段、显式 null、补造范围及跨档推断一律拒绝。扩展须随新契约版本双方确认，不能借原证据携带任意属性。

**读权与事实分离。** Engine 先认证任务中心查证主体，再用自身专用身份调用 A10。`DISPATCH_FACT_READ` 请求和成功回显均包含 `phase,task_id,attempt_id,reader_subject_ref`；命令模式额外完整携带 `run_id,command_kind,decision_ref`，派发模式三项全无。任务中心按受信租户、环境、读者、尝试及原决定登记逐项核准对应对象的当前事实读权，包括墓碑查询。原写权已撤销不影响独立读权；仅有尝试读权不得读命令。缺项或混用为 `400003`，已知动作拒绝为 `403001`，跨界或不可披露对象统一 `404001`，获准可披露的同尝试冲突为 `409001`。核验失败不降级到尝试模式，不返回事实状态。

**双端验收。** Engine 在授权有效期内按原坐标一致读取，再核对 A10 回显、原绑定及事务记录后发出响应。任务中心接收时独立核对原查询模式、全部坐标、原决定和回执。命令 `RECORDED` 必须满足 `query.run_id = data.run_id = receipt.run_id`、命令种类等于 `receipt.kind`，原期望纪元与决定一致，不能用当前纪元替代。其他状态仍须回显全部查询坐标。派发 `ACCEPTED` 的原运行与已知绑定一致。错分支、错坐标、缺字段或证据冲突不得对账、消费、重派或清理；生产方发现内部不一致返回 `500001`，消费方拒收并隔离核对，依赖不可用按 §4.2 处理。跨字段相等是强制语义检查，不由 Schema 自动保证。

**写入与关闭的顺序。** 仅针对新 Start、取消、恢复提交（含取消 NOOP），不阻断获准的只读查证或原回执重放。任务中心按租户、环境、任务和尝试串行化下列步骤：

1. `OPEN`：签发每份 `DISPATCH` 或 `COMMAND_DECISION_VERIFY` 正向证据前，在同一持久事务登记其 `expires_at` 并推进该尝试的最大有效期；提交后才可回包。包括重试、丢包及所有 Engine 副本。首期持久围栏按下文在同一围栏内以不可逆裁决核对有效证据、原围栏及截止；后续严格时限档（首期不启用）则要求 Engine 在原事务不可逆提交点证明仍严格早于本次证据到期，且原围栏有效；到点、超时、时钟不可信或无法保证所选边界均不得新提交。严格档仅在事务开始或发出 COMMIT 前检查不够。
2. `DRAINING`：任务中心原子封闭新派发、治理决定及写入核验签发，保留已签发上界。已验真命令仅可按所选档的授权及围栏边界裁决；持久围栏封闭后不得生效，不能仅因停签就登记排空或对账关闭。新核验返回 `409001`，已知拒权仍按拒权处理。重启恢复原状态与上界，不以进程内计时替代。
3. 排空：权威时间下界达到全部已登记有效期上界，且能证明所有副本均执行上述提交限制，方可持久记录 `writes_drained_at`。没有已签证据时以封闭时刻为下界。未登记的历史证据、时钟偏差或提交边界无法证明时停在 `DRAINING`，不得仅等待固定时长。首期持久围栏还须取得下述原尝试封闭证据。

4. `CLOSED`：排空后重新按原坐标读取并核对全部派发及命令事实，未决或依赖故障保持未关闭。原命令仍为 UNKNOWN 时转人工核对，不以排空推定未提交；没有可信结论继续保留。人工结案仅结束处置工单，不推进对账状态、不替代原事实或写入排空证明。即使保留期已满，也不得因人工结案签发关闭证据、删除查证正文或重派。后续取得可信事实时仍按本节重新对账，不以人工结案时间作为关闭时间。任务中心持久确认对账后才可回显成对时间，满足 `writes_drained_at <= reconciliation_closed_at <= checked_at`。关闭后迟到写入不提交、不消费、不补回执；已经提交的仍按原事实查证。清理还须满足 §4.9B 保留期、当前有效关闭证据及防重墓碑要求。旧版单独关闭时间不得作为清理依据。

**持久围栏（W1 首期唯一设计选型，实施待签，未启用）。** 以同一持久围栏内的不可逆裁决为拟定生效点，并由任务中心、Engine、存储及权限权威确认实施语义，明确授权时限、撤权与裁决的排序和生效边界。撤权发起时停止新签发并推进原范围封闭；已完成的不可逆裁决保留原回执，围栏封闭后的未裁决写不得生效。异步封闭不等于即时跨域撤权，外部节点及成果副作用仍须独立在线验权。不能证明或接受该语义时阻断 W1，不降级到严格档。每次新写须在请求 A10 前于 Engine 主库登记原尝试、命令及决定的待裁决记录；其本身不授执行权。所有副本在同一尝试围栏内核对有效证据和原键，原子裁决并保存回执或拒绝事实；封闭与裁决互斥，已封闭不得新增写入。未绑定取消按 §4.5.1 的 `start_drained_at` 预核对处理。任务中心先持久停止对应范围的签发，封闭证据经现有 A10 事实读返回；Engine 后台按持久待裁决记录及未封闭尝试有限退避查证，使用独立登记的内部对账身份在锁外核验 A10，再在同一围栏内持久封闭并核对原事实。若原范围从未在 Engine 登记且主库历史完整，按先登记后验权不变量可证明无旧写；须同时见到 A10 永久停止签发证据且无已签发记录。此时 Engine 以原范围无登记、无历史缺口且 A10 已封闭为依据，按 §2.10 只读返回 `write_scope_empty:true`，不写封闭时间；仅此例外可替代 `write_sealed_at`，两者互斥。已裁决写入必须可见，未裁决写入不得随后生效。不得用进程锁、提交前读时钟或单次空查询替代裁决。只读查证不得触发封闭。无可信证据、旧副本未隔离或裁决结果未知均保持待核对。

**J01 授权与存储实施验收口径（候选，待权威签认）。** 不以持久围栏改变 [Identity API §4、§4.1](<../01-平台权威契约/身份认证服务 API 协议-正式版-V1.md>) 的在线撤权约束：Identity 权威撤权提交后，须立即拒绝任何依赖该已撤许可的新准入，不能等待通知到达；A10 每次正向签发均按原调用阶段和实际权威重新验权，不以旧 grant、旧策略版本、缓存、签发上界或历史事实读权代验。`DISPATCH` 及 `COMMAND_DECISION_VERIFY` 的已签证据只允许相应已登记待裁决意图进入原范围围栏核验，不是 `ACCEPTED`/`RECORDED` 或新执行许可。已获正向证据但尚未完成裁决的写，与撤权的竞态需在实施签认中明确其权威顺序、有效期与可接受的在途边界；已知撤权、证据过期或无法证明所选排序时不得作为新准入放行，也不得改写已提交历史。若权限域要求不可逆裁决也严格先于权威撤权，必须证明两域间该顺序可强制执行，否则阻断本档启用；一次远程验权、异步通知、`policy_revision` 或两端墙钟先后单独均不足以证明。独立事实读、取消治理权与执行权分别判断，不因撤销执行权而一律拒绝仍获准的历史查证和停止处置。

存储逻辑边界见[引擎专项 §7.4](<../../01-技术方案/大树工作流引擎技术方案-正式版-V1.0.md#74-workflow-engine-独立运行数据库设计>)：尝试级父围栏须先于首次受理存在，无 `run_id` 仍可同范围唯一登记；登记、裁决和封闭均短事务、同锁序，权威验权在锁外，所有副本使用当前强一致权威库。故障转移若不能证明已确认写、围栏与历史完整或旧写端隔离，停止新写及发布可信负证。仅 J01 的 Start/Cancel/Resume 使用该候选；§4.8 终态对账决定及成果接纳等独立时窗和围栏不变。不增加线规字段；签认和实测复用原 Case，具体证据见 OpenSpec 逐字段核验表。

**封闭证据（W1 必签）。** A10 DISPATCH_FACT_READ 可按查询范围成对回显 `write_closed_at` 和 `write_expires_upper_at`，分别表示永久停止新签发的时刻和全部已签证据的最大有效期（无证据取封闭时刻）；封闭时刻不得晚于 checked_at，最大有效期可在未来。两种提交模式均使用此时间对，只有持久围栏模式使用下述 Engine 封闭证据（W1 首期必须按该模式核验）。Engine §2.10 可回显 `write_sealed_at`，仅在原范围已持久封闭、既有写入已裁决且 `write_closed_at <= write_sealed_at <= checked_at` 时提供。任务中心按原坐标核对该证据及有效期上界后才能登记排空，决定级封闭不得替代尝试级封闭。封闭原决定不影响同尝试的其他决定。该时间对和 Engine 封闭证据均为可选扩展，不替代原对账关闭时间对。未请求 A10 的新写不能提交；未登记的旧写不得纳入该档。

**原决定未提交（W1 待签）。** 取消或恢复应答未知时，任务中心可先永久封闭该决定的新签发，不关闭整个尝试。按选定的提交模式证明该决定的写入已排空后，Engine 在同一围栏内核对原决定、原键、历史记录及墓碑；仅证据完整且从未提交时，§2.10 命令模式返回 `NOT_RECORDED`，回执和期望纪元均为 null。严格时限模式须有 A10 原决定 `write_closed_at` 及该决定的全部正向证据有效期上界 `write_expires_upper_at`，并证明已越过上界且无迟到提交；持久围栏模式须有 `write_sealed_at` 或上文严格限定的 `write_scope_empty:true`。缺证仍为 UNKNOWN。任务中心不得复用已封闭决定；是否另发命令按 §4.8 重新裁决。Start 仍按 §4.5.1 处理，首期持久围栏须额外证明尝试已封闭。

**J01 首期设计选型记录（2026-12-27，本地设计已确认，实施未签、未启用）。** 用户确认[设计决策](<../../../openspec/changes/archive/2026-12-27-workflow-engine-api/design.md#待签决策建议>)采用持久围栏作为 W1 唯一首期提交模式，严格物理提交时限仅保留后续评审，不再重复首期选型、不允许静默降级。该决定覆盖 Engine/任务中心的设计选型，不代替存储、权限及实际部署的实施签认与全副本证明。严格档原命令上文“越过”建议在联签时明确为权威时间下界不早于同一原决定的全部签发上界；包括等值，但还须证明同一决定永久停签、全副本均按严格截止提交、历史完整且从未提交、无迟到写。等值在签认前继续待核对，缺证不出负证、不清理。

### 4.10 机器评审稿合并记录

**已可见于机器评审稿，但未启用。** Engine 两档的 `x-w1-joint-review` 已列原成果写意图核验及 `ACCEPTANCE_EVIDENCE`、`RECONCILIATION_EVIDENCE`（含原 `evidence_ref` 重查）；任务中心 A10、A14 及 Definition 两档已列对应候选授权/视图片段。候选扩展不进现行 `paths` 或普通 Run 的成功响应结构，不增加 9/10/11 的操作数；不得按普通详情解码候选证据。A10 的既有阶段与附加的治理候选阶段分开核验；不因文件里有 Schema 就认定已签认或已开放。

**仍待补证或联合决策。** 现已有[新编成果 A0 独立评审稿](<../../../openspec/changes/archive/2026-12-28-implement-unified-artifact-service/api.md>)，其中 WORKFLOW 单根 JSON 与 Engine 候选子集已静态对齐；历史原稿及全域冻结不因此恢复或完成。Worker 成果评审稿不覆盖 WORKFLOW。任务中心 A14 现行路径的 `AcceptanceDecisionSnapshot` 未表达保护申请前所需的 `PENDING` 与原 `accept_before`；两者已在 A14 的 WORKFLOW 候选 Schema 中定义，但未并入现行路径。`UNKNOWN` 不能代替 PENDING；须由任务中心与成果域联签接入及原决定、截止与释放证据的双端线规。节点证明的 `action` 在 Engine `Ref` 与任务中心 A10 较宽的字符串域之间有差异；按原登记值逐值比对，不能截断或重写，不在本轮收紧对端或放宽 Engine。其余提交与撤权围栏、MCP 真实权威回执、A0 无批次关闭、根接纳、候选错误码及生产配置按 §4.9.1 联签；历史样本回放不覆盖这些增量。

以下为历史记录；本次新增的 `start_drained_at` 与节点结果、事件约束以两档评审稿及 §4.1、§4.5.1 为准。此前已将字段级片段合入 Engine 基础/目标、任务中心工作流评审文件及 Definition 基础/目标文件（五份 YAML）；以下片段只保留为历史合并输入，不再作为当前线上 Schema 来源。以实际机器评审稿为准。查询参数 `DispatchQuery` 已拆为两个必填 Query 参数；严格重复/未知参数、JSON 重复键、UTC 微秒、int64 上界、动态权限和截止围栏仍由语义校验层实施。成功报文套用 `code=0,message=success,data`；错误和响应头按 §4.7、§4.2。新增授权阶段已并入任务中心现有判定操作，不新增其路径。

```yaml
$schema: 'https://json-schema.org/draft/2020-12/schema'
$defs:
  Ref: {type: string, minLength: 1, maxLength: 128, pattern: '^[A-Za-z0-9_.:-]+$'}
  UUID: {type: string, format: uuid}
  Time: {type: string, format: date-time}
  Digest: {type: string, pattern: '^sha256:[0-9a-f]{64}$'}
  Epoch: {type: string, pattern: '^[1-9][0-9]*$', maxLength: 19}
  DispatchQuery:
    type: object
    additionalProperties: false
    required: [task_id, attempt_id]
    properties: &attempt
      task_id: {$ref: '#/$defs/Ref'}
      attempt_id: {$ref: '#/$defs/Ref'}
  OriginalBinding:
    type: object
    required: [workflow_id, version_id, definition_digest, manifest_digest, input_snapshot_ref,
               purpose, deadline_at, dispatch_grant_ref]
    properties:
      workflow_id: {$ref: '#/$defs/UUID'}
      version_id: {$ref: '#/$defs/UUID'}
      definition_digest: {$ref: '#/$defs/Digest'}
      manifest_digest: {$ref: '#/$defs/Digest'}
      input_snapshot_ref: {$ref: '#/$defs/Ref'}
      purpose: {enum: [DEBUG, RELEASE]}
      deadline_at: {$ref: '#/$defs/Time'}
      dispatch_grant_ref: {$ref: '#/$defs/Ref'}
      budget_ref: {$ref: '#/$defs/Ref'}
      release_ref: {$ref: '#/$defs/Ref'}
    if: {properties: {purpose: {const: RELEASE}}}
    then: {required: [release_ref]}
    else: {not: {required: [release_ref]}}
  OriginalStartReceipt:
    type: object
    required: [operation_id, run_id, kind, status]
    properties:
      operation_id: {$ref: '#/$defs/UUID'}
      run_id: {$ref: '#/$defs/UUID'}
      kind: {const: START}
      status: {const: ACCEPTED}
  DispatchFact:
    type: object
    required: [task_id, attempt_id, status, receipt, binding, checked_at]
    properties:
      <<: *attempt
      status: {enum: [ACCEPTED, UNKNOWN, NOT_ACCEPTED]}
      receipt: {}
      binding: {}
      checked_at: {$ref: '#/$defs/Time'}
    if: {properties: {status: {const: ACCEPTED}}}
    then:
      properties:
        receipt: {$ref: '#/$defs/OriginalStartReceipt'}
        binding: {$ref: '#/$defs/OriginalBinding'}
    else:
      properties:
        receipt: {type: 'null'}
        binding: {type: 'null'}
  ReleaseInputRequest:
    type: object
    additionalProperties: false
    required: [phase, task_id, attempt_id, run_id, workflow_id, version_id,
               input_snapshot_ref, execution_epoch]
    properties: &input_coordinates
      <<: *attempt
      phase: {const: INPUT_READ}
      run_id: {$ref: '#/$defs/UUID'}
      workflow_id: {$ref: '#/$defs/UUID'}
      version_id: {$ref: '#/$defs/UUID'}
      input_snapshot_ref: {$ref: '#/$defs/Ref'}
      execution_epoch: {$ref: '#/$defs/Epoch'}
  ReleaseInputResult:
    type: object
    required: [phase, task_id, attempt_id, run_id, workflow_id, version_id,
               input_snapshot_ref, execution_epoch, purpose, definition_digest,
               manifest_digest, input_values, material_refs]
    properties:
      <<: *input_coordinates
      purpose: {const: RELEASE}
      definition_digest: {$ref: '#/$defs/Digest'}
      manifest_digest: {$ref: '#/$defs/Digest'}
      input_values: {type: object}
      material_refs: {type: array, uniqueItems: true, items: {$ref: '#/$defs/Ref'}}
  DispatchFactAuthorizationRequest:
    type: object
    additionalProperties: false
    required: [phase, task_id, attempt_id, reader_subject_ref]
    properties: &fact_coordinates
      <<: *attempt
      phase: {const: DISPATCH_FACT_READ}
      reader_subject_ref: {$ref: '#/$defs/Ref'}
  DispatchFactAuthorizationResult:
    type: object
    required: [phase, task_id, attempt_id, reader_subject_ref, binding,
               policy_revision, checked_at, expires_at]
    properties:
      <<: *fact_coordinates
      binding: {$ref: '#/$defs/OriginalBinding'}
      policy_revision: {$ref: '#/$defs/Ref'}
      checked_at: {$ref: '#/$defs/Time'}
      expires_at: {$ref: '#/$defs/Time'}
  VersionExecutionReadRequest:
    type: object
    additionalProperties: false
    required: [phase, read_kind, task_id, attempt_id, run_id, execution_epoch,
               workflow_id, version_id, engine_subject_ref]
    properties: &version_coordinates
      <<: *attempt
      phase: {const: EXECUTION_READ}
      read_kind: {const: VERSION}
      run_id: {$ref: '#/$defs/UUID'}
      execution_epoch: {$ref: '#/$defs/Epoch'}
      workflow_id: {$ref: '#/$defs/UUID'}
      version_id: {$ref: '#/$defs/UUID'}
      engine_subject_ref: {$ref: '#/$defs/Ref'}
  VersionExecutionReadResult:
    type: object
    required: [phase, read_kind, task_id, attempt_id, run_id, execution_epoch,
               workflow_id, version_id, engine_subject_ref, binding,
               policy_revision, checked_at, expires_at]
    properties:
      <<: *version_coordinates
      binding: {$ref: '#/$defs/OriginalBinding'}
      policy_revision: {$ref: '#/$defs/Ref'}
      checked_at: {$ref: '#/$defs/Time'}
      expires_at: {$ref: '#/$defs/Time'}
```

当前任务中心评审机器契约已将 W1 纯值 RELEASE 响应的 material_refs 固定为 `maxItems: 0`，保留既有 MaterialRef 类型作为不可启用的后续扩展位置；上述历史片段不定义将来非空材料的线上形状。真实材料读取协议获准前不得解除限制。各阶段回显和错误、响应头以五份机器评审稿为准；不把输入读回用于 DEBUG scope。

### 4.11 OpenSpec 协议复核记录

字段发现与取舍见 [逐字段核验表](<../../../openspec/changes/archive/2026-12-27-workflow-engine-api/field-review.md>)。本轮只补评审说明、例报文及方案时序。正式九项不改名、不删减，不扩大公开控制面；Engine 两档分别维持 10 和 11 个 `paths` 操作，`x-w1-joint-review` 不计入。正式设计的契约冻结状态仍为 0/9。

| 对照场景 | 核验结论 |
|---|---|
| 首次受理、重复、响应未知 | 任务中心先持久受理，202 不授执行权；相同尝试不得因响应未知换键重建。§2.10 先核对完整原绑定和回执，再按 §2.2 限制视图核对原 Run 元数据后才持久绑定；仅可信 `NOT_ACCEPTED` 可按未启动收口。已知命令 ID 查 §2.7，未知则以原命令坐标查 §2.10。 |
| 版本和输入拒绝、不可用或回显不符 | 经 A10 VERSION 取得原封存版本及清单，再按 A13 独立读取 RELEASE 纯值输入。无可信权限、坐标不一致或依赖不可用，不复用旧缓存、不调度；不退回 DEBUG 或旧 grant。 |
| 在途取消、自动超时或恢复冲突 | 先阻断新发送；原决定和当前纪元控制提交与消费，受理不是停止。未知外部事实保持 `RECOVERY_REQUIRED`，禁止 W1 HTTP Resume；普通 MCP 仅按原动作及权威回执查证，不把空查询、期限已到或迟到回包当作未执行。 |
| 成果提交、失联及根接纳 | 止写受理不是排空，无批次仍需权威关闭证明；Engine 成功和获权结果引用不是根任务接纳证据。保护申请、查证与根任务裁决分离，未知时保留原决定和证据。 |

**本轮静态复验。** 两份 OpenAPI 3.1 文档均通过结构校验；每档回放 22 个接受、80 个拒绝向量，覆盖正式九项成功响应（含取消接受/NOOP）、有正文操作、显式 HTTP 错误拒绝成功码、版本条件、节点结果投影形状、事件游标及 §2.10 两种查询、命令坐标成组要求、回执与分支结构。候选 `dispatchUnknown` 与 `cancelRecorded` 样本保留在两档 §2.10 的响应示例中。静态拒绝不能证明动态读权、跨字段原坐标相等、迟到提交隔离、取消/恢复数据库竞争、真实撤权及根接纳；未执行这些真实跨域验收，也未用目标能力批查样本扩大 W1 范围。六份技术方案共 36 张时序图通过 Mermaid 解析；引擎调度流程图核对了读回门禁与恢复分支的连线，未做浏览器渲染验证。任务中心与 Identity 的五份输入核验对端 Schema 静态一致；双档原意图核验与证据视图、A14 的 WORKFLOW 增量仍仅在候选扩展。

**统一成果候选补验。** WORKFLOW/RELEASE 单根 JSON 机器稿通过 OpenAPI 3.1 结构、30 个 Schema 和本地引用检查；10 个候选动作只列于扩展，`paths` 为空。内置五条向量回放结果为 2 接受、3 拒绝：无批次且含关闭记录的 `DRAINING`、`DRAINED` 形状通过；`DRAINED` 缺排空时间、无批次缺关闭记录、将关闭事实作 `ACCEPTANCE` 证据均拒绝。这只验证报文形状，不证明关闭记录来源可信、全副本已排空或根任务已接纳；该稿不替代完整 A0 权威归档。

| 联签项 | 下一步及阻断条件 |
|---|---|
| J01 Engine、任务中心及存储权威 | 两个 Engine 契约档各完成 16 组可信负证及未绑定取消静态断言（逐字段核验表 §7）。整尝试排空的上界“达到”与严格档原命令的“越过”须在联签时明确等值口径；等值样本暂不作原命令负证。首期持久围栏已完成本地设计选型，严格档仅留后续评审；实施生效点、撤权边界、提交证据、全副本排空及真实竞态未签验前，不发布可信负证。 |
| J02 Engine、Definition、任务中心、Identity | 两个契约档各回放 25 个 A10/VERSION、A13 INPUT_READ 与调度前围栏组合断言（逐字段核验表 §9）；单份报文通过不能替代原绑定、双摘要、纯值类型和最终执行资格复核。仍须登记真实受众、证书及互斥用法，并联验过期、错坐标、撤权和依赖失败。 |
| J03 Engine、资源发布、MCP 业务方、任务中心 | 五档候选已完成 20 组消费回放、40 次双档快照形状检查和 18 个错坐标反例（逐字段核验表 §8）。Engine 快照不代权威回执；正文不可读只记事实，只有原键永久封闭且迟到不可执行才可重新裁决。首个实际版本/动作及回执、保留与八类故障证据仍缺，不得以通用查询或受管节点证明替代。 |
| J04 Engine、成果、任务中心 | [A0 独立评审稿](<../../../openspec/changes/archive/2026-12-28-implement-unified-artifact-service/api.md>)与 [Engine W1 单根 JSON 候选](<../../../openspec/changes/archive/2026-12-27-workflow-engine-api/openapi.artifact-workflow-w1-review.yaml>)的 10 个操作方法、路径、成功状态及 30 个 Schema 结构静态对齐；A0 的 34 组向量通过。两稿均不启用运行路由；A0 权威联签、四阶段写入双证据及有/无批次止写排空仍待验证，Worker 成果稿不作替代。 |
| J05 Engine、成果、任务中心、Definition | A14 候选与成果保护完成 12 组成对静态回放，3 组满足相应门禁、9 组被拦截（见逐字段核验表 §6）。两端形状通过不能替代原坐标、证明、版本、截止及保护引用比对；现行 A14 不接收候选 `PENDING`。版本标识类型、候选接入、真实保护与根接纳仍待联签和联验。 |
| J06 平台规范及上述各域 | 联调建议值不能作为生产配置；完成 `408003`/`408004` 登记、治理时窗、证据保留及可信时钟联验。 |

**本轮设计封版交接（2026-12-27）。** 本阶段交付为 Workflow Engine API 协议及流程设计，不是开发或真实联验。正式九项、逐字段核验、双档机器评审稿、六份技术方案时序、J01 首期持久围栏选型及静态正反向量已作为设计成果封版；不改变公开控制面 V1.0.10、部署或生产配置。设计封版与 §2.0 契约冻结 0/9、W1 跨域联签、真实联验及生产放行是不同状态，不相互替代。

待决契约按 [OpenSpec 设计封版交接 C1–C7](<../../../openspec/changes/archive/2026-12-27-workflow-engine-api/design.md#设计封版与后续交接2026-12-27>)逐项由责任域签认：C1 J01 持久围栏授权/撤权生效点及全副本实施语义，C2 严格档等值后续评审（首期不适用），C3 J02 实际受众、证书及 VERSION/A13 登记，C4 J03 首个真实 MCP 动作合同与八类故障证据，C5 J04/J05 止写 `202` 例外、A14 隔离接入及清单编码，C6 J06 时窗/时钟/错误码与生产配置，C7 相邻 Definition D1–D6 与 A0 全域归档。候选默认不启用，不并入现行九项或活动 A14。

实施门禁 G1–G5 同样列于该交接：签认实施边界、获准非生产装配与实际拓扑、按原 `P1-10-30` 等 Case 真实联验、解除 11 组联签／冻结阻断后归档，最后单独生产放行。本轮只读预检中默认 `--check-assembly` 返回“未装配生产权威适配器，拒绝启动”，`database/check_layout.py` 通过仅证明布局，不构成就绪或 Case 通过。OpenSpec 剩余 2.1、2.2、2.3、4.1 为后续阶段交接项，不是设计封版条件；静态结果、实施材料和签认记录分别留证，不以本轮设计定稿推断实施完成。

**C1–C7 送审口径已落地。** 逐条的本轮设计结论、落地载体、责任域首份材料及启用状态见[设计封版交接的落地结论](<../../../openspec/changes/archive/2026-12-27-workflow-engine-api/design.md#待决契约落地结论2026-12-27送审口径不是签认>)。本分册相应条款为 C1 §4.9C、C2 §4.9C 选型记录与 §7 静态样本、C3/C6 §4.9.1a、C4 §4.5.2、C5 §4.10 未合并清单；双档 `x-w1-joint-review.status` 仍为 `candidate-not-enabled`。落地是设计侧收敛，九项正式目录、活动响应结构和契约冻结记录未变。
