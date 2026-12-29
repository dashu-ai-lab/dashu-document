# 大树 Harness Worker API 接口详细设计-正式版-V1.0

> 部署单元 `dashu-harness-worker`。2026-12-28 按项目确认转正式版 V1.0，**仅为 Harness Worker API 的设计定稿**，作为后续实现、联签与验收的现行设计基线；原节号与逐接口定义保留，字段、报文和状态仍以各权威分册为唯一详细正文。Worker 是主动领取的隔离执行器，不注册面向桌面、控制面或任务中心的业务 HTTP 入站 API。本文统一描述其消费接口及内部执行适配契约。核心后台时序以[总体方案 V3.5 图 2B](<../../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>)为基准；图中标为候选／待联签的后台动作不因本分册定稿而注册或启用。

**定稿范围与启用状态（本节为全篇状态解释的权威）：**

| 范围 | 定稿状态 | 启用约束 |
|---|---|---|
| §1–§2 消费接口目录、目标档／兼容稿分档、Header、参数、报文及跨服务交接 | 纳入正式 V1.0 设计基线；`P0_BG_TARGET_V1` 为唯一目标档，旧兼容形状不是目标档降级路径 | 各权威分册及机器契约仍待联签；机器稿文件名中的 `review`/`target` 为历史稳定文件坐标，不代表已联签或可部署；不新增 Worker 入站或公开路由 |
| §3 内部运行协议、沙箱管理内部语义、单向帧与领域报告规则 | 内部设计基线定稿 | 具体 Go/Rust 签名、运行时客户端及证据线规尚未冻结；不据此宣称能力已启用 |
| §4 后台执行契约档、联签包与首期时间档、部署承接、控制交接及首次出站顺序 | 设计规则、20 秒出口保护与 40 秒停止交付预留的期限候选、联签门禁定稿；`BG-J01–BG-J05` 仍为[已封版的文档候选版](<../../openspec/changes/archive/2026-12-27-harness-worker-api/design.md#joint-sign-off>)，不写成责任域结论 | 逐环境登记、双后端复验、20/40 秒实测、`REL-05` 及 `BG-S27`–`BG-S31` 仍待完成；候选默认禁用，未测不放行 |
| §5 验收状态与联签反例 | 设计侧验收判据定稿 | 静态判例不替代真实联验；实际路由、SDK、角色分层、受信出站、执行中取消、真实成果及计量仍按 P0-BG 逐项联调 |
| 控制面公开 `/api/v2` W1 目录 V1.0.10 | 按既有正式协议不变，仅作公开投影核验 | 不新增公开路由或正式操作；后台正式契约未冻结、未启用 |

本次定版不改变 §1–§5 既有正文、操作目录、字段与示例，不改变 W1 V1.0.10 公开目录、旧试点或兼容稿，也不改变 §4 契约档锁定与 C02.3 选档规则；已明确的设计不因待会签标记重新选择目标协议，原评审记录中的待会签、候选及待确认标记对上表已定稿范围仅表示尚待实现接线或真实验证。设计定稿不代表 `BG-J01–BG-J05` 责任域签认、契约冻结、真实联验、候选启用、路由注册或生产放行；`P0_BG_TARGET_V1` 的 D1–D18、逐环境登记及门禁仍按[归档材料](<../../openspec/changes/archive/2026-12-27-harness-worker-api/design.md#joint-sign-off>)执行，增量规格未合并进 `openspec/specs/`，主规格基线不变。实质性接口变更须另行评审并通过 OpenSpec 管理。

## 1. 任务中心消费接口

Worker 以真实工作负载身份、租户、环境、lane、短期动作受众主动消费任务中心；禁止使用员工会话或自报工号取得领取资格。任务中心统一维护实际尝试、租约、纪元及回执。详见[任务中心 API](<大树任务中心 API 接口详细设计-正式版-V1.0.md>)及[任务协调模块详细协议（原 §4.12、§5.6）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)。

### 1.1 主动领取

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-claims`
- 调用方：Worker → 任务中心
- 用途：主动请求分配后台任务。
- 前置条件：使用已登记的 Worker Workload mTLS。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | Worker 工作负载短期 `Bearer`，受众 `workerRuntime`，不替代领取窗口凭据。 |
| `Idempotency-Key` | — | 是 | 原领取请求键；目标档绑定窗口前缀。 |
| `X-Worker-Claim-Admission` | — | 目标档必填／兼容稿可选 | 绑定原 Workload mTLS 叶证书及登记的短期窗口凭据。[后台目标机器稿](<../../../dashu-ai-services/task/dashu-task/openapi.worker-task-background-target-v1-review.yaml>)要求必填；[任务协调兼容机器稿](<../../../dashu-ai-services/task/dashu-task/openapi.task-coordination-v1-review.yaml>)仅保留可选形状，不是目标档降级路径。 |
| `traceparent` | — | 否 | 链路追踪上下文。 |
| `tracestate` | — | 否 | 链路追踪扩展状态。 |
| `X-Request-ID` | — | 否 | 请求关联标识。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 请求体整体 | Body | object | 是 | 固定为 `{}`，不接受额外字段。 |

**响应约定**

- 响应：`200` 返回本轮领取决定；目标档非空领取锁定生效配置 v2；无任务返回原契约三个 null。

**行为与补充说明**

- 重放：仅原证书和原档窗口仍有效且有权限时可按原键恢复原决定；错绑、无权、超窗均不得回退试点。已有原坐标可按 §1.2 查当前领取资格；只持原键且已超窗交任务中心受限查证，无记录不等于确空。一个窗口可用于多次顺序轮询，不逐次签发。
- 首批 `REL-05` 仅接纳无材料、无企业模板、无工具、无显式企业上下文的单模型小文本任务。预览、提交、派发分别按既有业务规则拒绝超范围输入，不因结构校验通过而放行，也不裁剪原输入。

**调用示例**

按 `claimNextBackgroundTask` 目标报文构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-claims HTTP/1.1
Host: example.invalid
Authorization: Bearer <worker-runtime-token>
Idempotency-Key: aaaaaaaaaaaaaaaaaaaaaa_bbbbbbbbbbbbbbbbbbbbbb
Content-Type: application/json
X-Worker-Claim-Admission: <claim-window-token>

{}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "claim": {
      "claim_id": "claim_bg_001",
      "task_id": "task_bg_001",
      "attempt_id": "attempt_bg_001",
      "epoch": 2,
      "expires_at": "2026-12-27T00:01:30Z",
      "delegation_ref": "delegation_bg_001"
    },
    "input": {
      "kind": "OPEN_TASK",
      "project_ref": "project_001",
      "instruction": "写一段简短的团队协作提示",
      "material_refs": [],
      "execution_mode": "BACKGROUND",
      "runtime_config_ref": {
        "id": "runtime_config_001",
        "version_id": "runtime_config_v1",
        "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      },
      "runtime_resources": []
    },
    "effective_runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "v2",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

**确空响应示例**：仅在任务中心持久确认本轮无可分配任务时返回。拒绝、应答未知或无原决定记录不返回此形状。

```http
HTTP/1.1 200 OK
X-Request-ID: ref_002
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "claim": null,
    "input": null,
    "effective_runtime_config_ref": null
  }
}
```

### 1.2 查询原领取

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}`
- 调用方：Worker → 任务中心
- 用途：核对应答未知、恢复、冲突或其他需现时查证的原领取。
- 前置条件：使用已登记的 Worker Workload mTLS。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `workerRuntime`。 |
| `traceparent` | — | 否 | 链路追踪上下文。 |
| `tracestate` | — | 否 | 链路追踪扩展状态。 |
| `X-Request-ID` | — | 否 | 请求关联标识。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 原任务 ID。 |
| `claim_id` | Path | string | 是 | 原领取 ID。 |

**响应约定**

- 响应：`200` 返回原领取查证结果。

**行为与补充说明**

- 限制：正常确认领取后直接上报 `STARTED`，不例行查询。`readWorkerClaim` 仅查原领取的当前资格，不证明某个原事件已接纳。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/worker-tasks/task_bg_001/claims/claim_bg_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <worker-runtime-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "claim_id": "claim_bg_001",
    "task_id": "task_bg_001",
    "attempt_id": "attempt_bg_001",
    "epoch": 2,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_bg_001"
  }
}
```

### 1.3 续租

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/renewals`
- 调用方：Worker → 任务中心
- 用途：续期原租约并接收取消指示。
- 前置条件：使用已登记的 Worker Workload mTLS。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `workerRuntime`。 |
| `Idempotency-Key` | — | 是 | 本次续租的原请求键。 |
| `traceparent` | — | 否 | 链路追踪上下文。 |
| `tracestate` | — | 否 | 链路追踪扩展状态。 |
| `X-Request-ID` | — | 否 | 请求关联标识。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 原任务 ID。 |
| `claim_id` | Path | string | 是 | 原领取 ID。 |
| `epoch` | Body | integer | 是 | 原领取纪元，最小值为 1。 |

**响应约定**

- 响应：`200` 返回续租回执及当前动作。

**行为与补充说明**

- 限制：续租独立于准备、执行和 SDK 输出；仅满足 §4.1–4.2 的新 `CONTINUE` 才可更新保护，`CANCEL` 不延长。续租不证明实例停止，不延长原任务委托。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/claim_bg_001/renewals HTTP/1.1
Host: example.invalid
Authorization: Bearer <worker-runtime-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "epoch": 2
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "claim_id": "claim_bg_001",
    "task_id": "task_bg_001",
    "attempt_id": "attempt_bg_001",
    "epoch": 2,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_bg_001",
    "next_action": "CONTINUE"
  }
}
```

### 1.4 上报执行事件

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/events`
- 调用方：Worker → 任务中心
- 用途：按原围栏和顺序上报真实执行事件。
- 前置条件：使用已登记的 Worker Workload mTLS。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `workerRuntime`。 |
| `Idempotency-Key` | — | 是 | 本次事件提交的原请求键。 |
| `traceparent` | — | 否 | 链路追踪上下文。 |
| `tracestate` | — | 否 | 链路追踪扩展状态。 |
| `X-Request-ID` | — | 否 | 请求关联标识。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 原任务 ID。 |
| `claim_id` | Path | string | 是 | 原领取 ID。 |
| `event` | Body | object | 是 | 单条事件对象。 |
| `event.event_id` | Body | string | 是 | 事件标识。 |
| `event.epoch` | Body | integer | 是 | 原领取纪元。 |
| `event.sequence` | Body | integer | 是 | 按本次领取排序的事件序号。 |
| `event.type` | Body | string | 是 | `STARTED` 或 `PROGRESS`。 |
| `event.summary` | Body | string | 是 | 脱敏摘要，1–4096 字符。 |

**响应约定**

- 响应：`200` 返回任务快照。

**行为与补充说明**

- 限制：`STARTED` 受理只表示进入执行准备，不授业务出站权。应答未知时按既有事件幂等规则核对同一 `event_id`、序号和原请求，仅在原契约许可且当前持有者有权时同键同参重放；领取 GET 不证明事件已接纳。未证接纳不申请读回凭据，保持封闭并进入结束路径；不新增事件查证 API。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/claim_bg_001/events HTTP/1.1
Host: example.invalid
Authorization: Bearer <worker-runtime-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "event": {
    "event_id": "event_001",
    "epoch": 2,
    "sequence": 1,
    "type": "STARTED",
    "summary": "示例说明"
  }
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "task_bg_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "RUNNING",
    "stage": "示例名称",
    "attempt_id": "attempt_bg_001",
    "execution_mode": "BACKGROUND",
    "operation_id": "operation_bg_001",
    "material_refs": [],
    "artifact_refs": [],
    "snapshot_sequence": 2,
    "updated_at": "2026-12-27T00:00:05Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "v2",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

### 1.5 提交结果报告

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/results`
- 调用方：Worker → 任务中心
- 用途：提交已知结果意图；不直接写入任务终态。
- 前置条件：已登记的原 Worker Workload mTLS 及绑定该证书的短期 `workerRuntime` Bearer；禁止 `X-Task-Delegation`。首次上报须原租约有效且仍有报告权限，查已持久原回执须另具现时查证权限。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `workerRuntime`。 |
| `Idempotency-Key` | — | 是 | 原结果报告键；丢回执不换键改报。 |
| `traceparent` | — | 否 | 链路追踪上下文。 |
| `tracestate` | — | 否 | 链路追踪扩展状态。 |
| `X-Request-ID` | — | 否 | 请求关联标识。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 原任务 ID。 |
| `claim_id` | Path | string | 是 | 原领取 ID。 |
| `epoch` | Body | integer | 是 | 原领取纪元。 |
| `outcome` | Body | string | 是 | `SUCCEEDED`、`FAILED` 或 `CANCELLED`。 |
| `artifact_refs` | Body | Ref[] | 是 | 版本化成果引用，最多 100 项；成功意图必须有非空、获准且已持久化的确切 Ref 集。 |
| `failure_code` | Body | integer | 条件必填 | `FAILED` 必填，取六位错误码；其他结果不传。 |

**响应约定**

- 响应：`200` 的 `data` 是原报告处理事实对应的既有 `Task` 形状，不另包回执对象；`RECONCILING` 不代表终态。

**行为与补充说明**

- 首次写入、恢复原回执、读取最新状态是不同操作语义。已持久原报告在现时仍有查证权限时，按原坐标、同键同报文读回原处理事实，旧租约失效不妨碍获准查证，也不复活领取或允许新写。无权或权威未知不披露，同作用域同键异参返回 `409002`。获准查询当前任务状态须另读任务权威，不在原回执中换入更新尝试的快照。
- 停止、容量、网关、计量及成果接纳保护由任务中心独立查证；不进入本请求体，不传成果提交证明，Worker 不申请接纳保护。
- 结果未知：不编造 `outcome`，按 §4.3 走恢复分支。

**调用示例**

按 `openapi.worker-task-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/claim_bg_001/results HTTP/1.1
Host: example.invalid
Authorization: Bearer <worker-runtime-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "epoch": 2,
  "outcome": "SUCCEEDED",
  "artifact_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ]
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "task_bg_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "SUCCEEDED",
    "stage": "示例名称",
    "attempt_id": "attempt_bg_001",
    "execution_mode": "BACKGROUND",
    "operation_id": "operation_bg_001",
    "material_refs": [],
    "artifact_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "snapshot_sequence": 3,
    "updated_at": "2026-12-27T00:00:50Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "v2",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

### 1.6 读取执行绑定

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding`
- 调用方：Worker → 任务中心（直读目标档）。
- 用途：核对原执行绑定。
- 前置条件：目标档使用绑定本次 Worker 叶证书的专用读回凭据。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `taskRecovery`。 |
| `X-Task-Delegation` | — | 禁止 | 直读凭据独立于模型委托；不得传入。 |
| `traceparent` | — | 否 | 链路追踪上下文。 |
| `tracestate` | — | 否 | 链路追踪扩展状态。 |
| `X-Request-ID` | — | 否 | 请求关联标识。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 原任务 ID。 |
| `attempt_id` | Path | string | 是 | 原执行尝试 ID。 |
| `claim_id` | Query | string | 是 | 原领取 ID。 |
| `epoch` | Query | integer | 是 | 原领取纪元。 |

**响应约定**

- 响应：`200` 返回原尝试的执行绑定；目标档生效配置引用须与领取完全一致且版本为 `v2`。

**行为与补充说明**

- 限制：读回不授予领取或出站权限；不接受 `workerRuntime` 替代。

**调用示例**

按 `openapi.worker-task-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/task_bg_001/attempts/attempt_bg_001/execution-binding?claim_id=claim_bg_001&epoch=2 HTTP/1.1
Host: example.invalid
Authorization: Bearer <task-recovery-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "task_id": "task_bg_001",
    "attempt_id": "attempt_bg_001",
    "claim_id": "claim_bg_001",
    "epoch": 2,
    "execution_mode": "BACKGROUND",
    "worker_ref": "worker_instance_001",
    "delegation_ref": "delegation_bg_001",
    "expires_at": "2026-12-27T00:01:30Z",
    "effective_runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "v2",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    },
    "tenant_ref": "tenant_001",
    "employee_id": "employee_001",
    "project_ref": "project_001",
    "environment_ref": "test",
    "lane_key": "main"
  }
}
```

### 1.7 读取锁定运行配置

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/runtime-configs/{config_id}/versions/{version_id}`
- 调用方：Worker → 任务中心运行配置模块（直读目标档）。
- 用途：读取原执行绑定锁定的配置版本。
- 前置条件：目标档使用绑定本次 Worker 叶证书的专用读回凭据。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `runtimeRead`。 |
| `X-Task-Delegation` | — | 禁止 | 直读凭据独立于模型委托；不得传入。 |
| `traceparent` | — | 否 | 链路追踪上下文。 |
| `tracestate` | — | 否 | 链路追踪扩展状态。 |
| `X-Request-ID` | — | 否 | 请求关联标识。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `config_id` | Path | string | 是 | 锁定配置 ID。 |
| `version_id` | Path | string | 是 | 锁定生效配置版本；目标档固定 `v2`。 |
| `digest` | Query | string | 是 | 原锁定配置摘要。 |
| `phase` | Query | string | 是 | Worker 执行读回使用 `EXECUTE`。 |
| `task_id` | Query | string | 是 | 原任务 ID。 |
| `attempt_id` | Query | string | 是 | 原执行尝试 ID。 |
| `claim_id` | Query | string | 是 | 原领取 ID。 |
| `epoch` | Query | integer | 是 | 原领取纪元。 |

**响应约定**

- 响应：`200` 返回精确匹配的生效配置 v2，必须包含完整 `harness_plan`；P0-BG 资源选集为空。

**行为与补充说明**

- 限制：目标操作仅接受 `phase=EXECUTE`，不恢复 `CONFIRM`；不因原 `preview_expires_at` 已过而拒绝已受理原尝试的执行读回。当前租约、锁版配置、发布围栏和现时权限仍须独立复验。不得读 `latest`，不接受 `workerRuntime` 替代。

Identity → 任务中心的执行授权判定不属于 Worker 消费操作，见 §2.4。

**调用示例**

按 `openapi.worker-task-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/runtime-configs/effective_bg_001/versions/v2?digest=sha256%3A1111111111111111111111111111111111111111111111111111111111111111&phase=EXECUTE&task_id=task_bg_001&attempt_id=attempt_bg_001&claim_id=claim_bg_001&epoch=2 HTTP/1.1
Host: example.invalid
Authorization: Bearer <runtime-read-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "effective_runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "v2",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    },
    "base_runtime_config_ref": {
      "id": "runtime_config_001",
      "version_id": "runtime_config_v1",
      "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    },
    "model_resource_ref": {
      "id": "res_model",
      "version_id": "model_v3",
      "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
    },
    "logical_model_id": "logical_model_001",
    "runtime_resources": [],
    "dependency_refs": [],
    "binding_fences": [
      {
        "resource_ref": {
          "id": "res_model",
          "version_id": "model_v3",
          "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
        },
        "binding_id": "binding_model",
        "generation": 2
      }
    ],
    "engine": "HARNESS",
    "execution_mode": "BACKGROUND",
    "project_ref": "project_001",
    "environment_ref": "test",
    "lane_key": "main",
    "binding_generation_ref": "generation_001",
    "preview_expires_at": "2026-12-20T04:10:00Z",
    "harness_plan": {
      "schema_version": 1,
      "runtime_profile_ref": {
        "id": "runtime_profile_demo",
        "version_id": "profile_v1",
        "digest": "sha256:2222222222222222222222222222222222222222222222222222222222222222"
      },
      "platform_prompt_ref": {
        "id": "platform_prompt_demo",
        "version_id": "prompt_v1",
        "digest": "sha256:3333333333333333333333333333333333333333333333333333333333333333"
      },
      "enterprise_template_ref": null,
      "template_vars": {},
      "builtin_tool_keys": [],
      "artifact_fences": [
        {
          "resource_ref": {
            "id": "runtime_profile_demo",
            "version_id": "profile_v1",
            "digest": "sha256:2222222222222222222222222222222222222222222222222222222222222222"
          },
          "binding_id": "binding_profile",
          "generation": 1
        },
        {
          "resource_ref": {
            "id": "platform_prompt_demo",
            "version_id": "prompt_v1",
            "digest": "sha256:3333333333333333333333333333333333333333333333333333333333333333"
          },
          "binding_id": "binding_prompt",
          "generation": 1
        }
      ]
    }
  }
}
```

## 2. 运行时及相关服务接口

| 权威服务 | 消费方式与详细契约 |
|---|---|
| Identity | [身份契约](<../01-平台权威契约/身份认证服务 API 协议-正式版-V1.md>)；绑定原工作负载及实际领取的短期委托，不保存员工令牌 |
| 资源管理 | [资源管理 API](<大树资源管理服务 API 接口详细设计-正式版-V1.0.md>)；受管 `GET /catalog`、精确 Ref、版本及受权包访问，不从 BFF 下载包 |
| Higress / 计量 | [网关适配](<企业复用与网关扩展/大树模型网关适配服务 API 接口详细设计 V1.0（评审稿）.md>)及[计量 API](<大树计量服务 API 接口详细设计-正式版-V1.0.md>)；实际调用经受管数据面，Worker 不直写计量或伪造真实发送回执 |
| 企业知识 | [企业知识 API](<大树企业知识服务 API 接口详细设计-正式版-V1.0.md>)；授权检索、精确材料与上下文候选 |
| 统一成果 | [统一成果 API](<大树统一成果服务 API 接口详细设计-正式版-V1.0.md>)；提交原执行坐标、分段上传、封存及原操作查证，终态上报只引用已校验成果 |

以下仅展开本分册涉及的后台目标档操作和跨服务交接接口；其他领域操作按上表权威分册定义。mTLS 是传输认证，不是 HTTP Header。

### 2.1 申请领取窗口

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/worker-claim-admissions`
- 调用方：Worker → Identity
- 认证：已登记 Workload mTLS。
- 用途：申请可用于多次顺序轮询的短期窗口。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `workerIssuance`。 |
| `Idempotency-Key` | — | 是 | 原窗口申请键。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 请求体整体 | Body | object | 是 | 固定为 `{}`。 |

**响应约定**

- 响应：`200` 返回领取窗口凭据和相关绑定。

**调用示例**

按 `openapi.worker-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/worker-claim-admissions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{}
```

**响应示例**

```http
HTTP/1.1 200 OK
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "window_id": "aaaaaaaaaaaaaaaaaaaaaa",
    "not_before": "2026-12-26T12:00:00Z",
    "expires_at": "2026-12-26T12:01:00Z",
    "admission_credential": "admission_credential_demo_001"
  }
}
```

### 2.2 申请执行读回凭据

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/worker-execution-read-credentials`
- 调用方：Worker → Identity
- 认证：已登记 Workload mTLS。
- 前置条件：原领取已确认且 `STARTED` 已受理。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `workerIssuance`。 |
| `Idempotency-Key` | — | 是 | 原凭据申请键。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `audience` | Body | string | 是 | `taskRecovery` 或 `runtimeRead`。 |
| `binding` | Body | object | 是 | 原执行坐标。 |
| `binding.task_id` | Body | string | 是 | 原任务 ID。 |
| `binding.attempt_id` | Body | string | 是 | 原执行尝试 ID。 |
| `binding.claim_id` | Body | string | 是 | 原领取 ID。 |
| `binding.epoch` | Body | integer | 是 | 原领取纪元。 |

**响应约定**

- 响应：`200` 返回本次申请的单一受众凭据。

**调用示例**

按 `openapi.worker-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/worker-execution-read-credentials HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "audience": "taskRecovery",
  "binding": {
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "claim_id": "claim_id_demo_001",
    "epoch": 1
  }
}
```

**响应示例**

```http
HTTP/1.1 200 OK
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "audience": "taskRecovery",
    "binding": {
      "task_id": "task_id_demo_001",
      "attempt_id": "attempt_id_demo_001",
      "claim_id": "claim_id_demo_001",
      "epoch": 1
    },
    "expires_at": "2026-12-26T12:00:00Z",
    "read_bearer": "example-placeholder-not-a-credential"
  }
}
```

### 2.3 在线验真（非 Worker 调用）

#### 2.3.1 验证领取窗口

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/worker-claim-admission-verifications`
- 调用方：任务中心 → Identity
- 认证：已登记 Workload mTLS。
- 用途：核验原窗口与实见 Worker 叶证书的绑定。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `taskVerification`。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `admission_credential` | Body | string | 是 | 本次待验的领取窗口凭据。 |
| `worker_certificate_thumbprint` | Body | string | 是 | 校验方实见的 Worker 叶证书指纹。 |

**响应约定**

- 响应：`200` 返回窗口验真结果。

**调用示例**

按 `openapi.worker-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/worker-claim-admission-verifications HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "admission_credential": "admission_credential_demo_001",
  "worker_certificate_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "window_id": "aaaaaaaaaaaaaaaaaaaaaa",
    "not_before": "2026-12-26T12:00:00Z",
    "expires_at": "2026-12-26T12:01:00Z",
    "checked_at": "2026-12-26T12:00:00Z",
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "lane_ref": "lane_ref_demo_001",
    "worker_ref": "worker_ref_demo_001",
    "registration_ref": "registration_ref_demo_001",
    "worker_certificate_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

#### 2.3.2 验证执行读回凭据

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/worker-runtime-verifications`
- 调用方：目标机器契约登记的任务中心验真方 → Identity
- 认证：已登记 Workload mTLS。
- 用途：核验读回凭据与证书、受众及原执行坐标的绑定。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `taskVerification`。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `read_bearer` | Body | string | 是 | 本次待验的专用读回凭据。 |
| `reader_certificate_thumbprint` | Body | string | 是 | 校验方实见的读取方叶证书指纹。 |
| `audience` | Body | string | 是 | `taskRecovery` 或 `runtimeRead`。 |
| `binding` | Body | object | 是 | 原执行坐标。 |
| `binding.task_id` | Body | string | 是 | 原任务 ID。 |
| `binding.attempt_id` | Body | string | 是 | 原执行尝试 ID。 |
| `binding.claim_id` | Body | string | 是 | 原领取 ID。 |
| `binding.epoch` | Body | integer | 是 | 原领取纪元。 |

**响应约定**

- 响应：`200` 返回执行读回验真结果。

**调用示例**

按 `openapi.worker-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/worker-runtime-verifications HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "read_bearer": "example-placeholder-not-a-credential",
  "reader_certificate_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "audience": "taskRecovery",
  "binding": {
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "claim_id": "claim_id_demo_001",
    "epoch": 1
  }
}
```

**响应示例**

```http
HTTP/1.1 200 OK
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "reader_kind": "WORKER_DIRECT",
    "subject_kind": "WORKER",
    "audience": "taskRecovery",
    "binding": {
      "task_id": "task_id_demo_001",
      "attempt_id": "attempt_id_demo_001",
      "claim_id": "claim_id_demo_001",
      "epoch": 1
    },
    "reader_certificate_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "lane_ref": "lane_ref_demo_001",
    "worker_ref": "worker_ref_demo_001",
    "checked_at": "2026-12-26T12:00:00Z",
    "expires_at": "2026-12-26T12:00:00Z"
  }
}
```

### 2.4 判定当前执行授权（非 Worker 调用）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-runtime-authorizations`
- 调用方：Identity → 任务中心
- 认证：Identity 专用服务 mTLS；不使用 Worker 协调凭据。
- 用途：判定当前执行及资源范围。本接口不签发凭据；目标档首次 `EXCHANGE` 另按 §4.4 在任务中心持久绑定原委托，并仅在网关 `OPEN` 已确认时登记 `EXECUTE` 决定。授权响应不能代替部署方的实际放行事实。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | — | 是 | 请求关联标识。 |
| `traceparent` | — | 否 | 链路追踪上下文。 |
| `tracestate` | — | 否 | 链路追踪扩展状态。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_ref` | Body | string | 是 | 租户引用。 |
| `environment_ref` | Body | string | 是 | 环境引用。 |
| `lane_key` | Body | string | 是 | 泳道键。 |
| `worker_ref` | Body | string | 是 | Worker 引用。 |
| `holder_proof_ref` | Body | string | 是 | 工作负载持有证明引用。 |
| `employee_id` | Body | string | 是 | 原执行关联员工 ID，非 Worker 自报身份。 |
| `project_ref` | Body | string / null | 是 | 项目引用；允许 `null`。 |
| `task_id` | Body | string | 是 | 原任务 ID。 |
| `attempt_id` | Body | string | 是 | 原执行尝试 ID。 |
| `claim_id` | Body | string | 是 | 原领取 ID。 |
| `epoch` | Body | integer | 是 | 原领取纪元。 |
| `effective_runtime_config_ref` | Body | RuntimeConfigRef | 是 | 本次执行的锁定配置引用。 |
| `audience` | Body | string | 是 | 待核验的目标受众。 |
| `credential_id` | Body | string | 是 | 凭据标识；按阶段使用真实标识或显式空字符串，禁止 null。 |
| `delegation_ref` | Body | string | 是 | 委托引用；按阶段使用真实标识或显式空字符串，禁止 null。 |
| `expected_policy_revision` | Body | string | 是 | 预期策略版本；按阶段使用真实标识或显式空字符串，禁止 null。 |
| `phase` | Body | string | 按阶段 | `ISSUE`、`EXCHANGE`、`RENEW` 必填；网关在线核验省略。 |
| `delegation_expires_at` | Body | date-time | 目标档条件必填 | EXCHANGE、RENEW、网关核验必填，从 Identity 原持久委托取得；ISSUE 禁止传入。 |
| `target_kind` | Body | string | 是 | 目标 P0-BG 固定 `MODEL_GATEWAY`。 |
| `resource_ids` | Body | string[] | 是 | 目标 P0-BG 模型网关传空数组；旧兼容档 MCP 分支不属于本目标。 |

**响应约定**

- 响应：`200` 返回授权判定结果；目标 ISSUE 另返回固定 `delegation_not_after`，其他阶段不返回该字段。

**行为与补充说明**

- 限制：不签发凭据，不是 Worker 领用接口。

**调用示例**

按 `openapi.worker-task-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-runtime-authorizations HTTP/1.1
Host: example.invalid
X-Request-ID: req-demo-001
Content-Type: application/json

{
  "tenant_ref": "tenant_001",
  "environment_ref": "test",
  "lane_key": "main",
  "worker_ref": "worker_instance_001",
  "employee_id": "employee_001",
  "project_ref": "project_001",
  "task_id": "task_bg_001",
  "attempt_id": "attempt_bg_001",
  "claim_id": "claim_bg_001",
  "epoch": 2,
  "effective_runtime_config_ref": {
    "id": "effective_bg_001",
    "version_id": "v2",
    "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
  },
  "holder_proof_ref": "holder_001",
  "audience": "models",
  "credential_id": "",
  "delegation_ref": "runtime_delegation_001",
  "phase": "EXCHANGE",
  "delegation_expires_at": "2026-12-27T00:20:00Z",
  "expected_policy_revision": "policy_001",
  "target_kind": "MODEL_GATEWAY",
  "resource_ids": []
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "request": {
      "tenant_ref": "tenant_001",
      "environment_ref": "test",
      "lane_key": "main",
      "worker_ref": "worker_instance_001",
      "employee_id": "employee_001",
      "project_ref": "project_001",
      "task_id": "task_bg_001",
      "attempt_id": "attempt_bg_001",
      "claim_id": "claim_bg_001",
      "epoch": 2,
      "effective_runtime_config_ref": {
        "id": "effective_bg_001",
        "version_id": "v2",
        "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
      },
      "holder_proof_ref": "holder_001",
      "audience": "models",
      "credential_id": "",
      "delegation_ref": "runtime_delegation_001",
      "phase": "EXCHANGE",
      "delegation_expires_at": "2026-12-27T00:20:00Z",
      "expected_policy_revision": "policy_001",
      "target_kind": "MODEL_GATEWAY",
      "resource_ids": []
    },
    "authorization_ref": "decision_001",
    "policy_revision": "policy_001"
  }
}
```

## 3. 本部署单元内部运行协议

[Harness Worker 技术方案 §3.1–3.3](<../../01-现行技术方案/Harness Worker 技术方案-正式版-V1.0.md#harness-adapter-contract>) 是 Go 可信宿主、Node.js 一次性执行入口及 Harness Runtime 的唯一目标内部契约（2026-12-26 Harness Worker 技术方案正式版 V1.0 已定版，本接口分册的跨服务签认及实际验收独立进行）：一次 JSON 执行描述输入，逐行 JSON 单向事件及最多一个最终结果输出；由可信 Sandbox Runtime 停止原实例。取消原自研双向 JSON-RPC 握手、启动请求关联及取消 RPC；官方 SDK 原生协议不变。`run_key=(task_id,attempt_id,claim_id,epoch)` 及锁定配置绑定全部输入、输出与实例；断流或未知不重传、不另启。版本、实际就绪、大小、事件序号、角色分层、工具门禁、停止证明详见主方案。不新增公开 API 或任务中心操作 ID。

### 3.1 沙箱管理内部契约（目标评审增量）

统一 Sandbox Runtime 管理契约供 Go Worker 与桌面 Rust 原生宿主分别实现，非 HTTP，仅共享生命周期及证据语义，不要求桌面和后台共用输入输出协议；不改变业务提交报文。Worker 支持 Docker（本机开发）、Docker + gVisor（单机 Linux 生产）、Kubernetes + gVisor（集群生产）；桌面采用经验证的原生 OS 沙箱或轻量 VM，不要求 Docker/K8S。以下为共用内部语义，具体 Go/Rust 签名、运行时客户端及证据线规尚未冻结。表中 run_key 为后台或 LOCAL 的真实领取围栏；INTERACTIVE 使用可信租户、环境、员工、原生会话、对话及本轮请求绑定，不新增虚假领取。Pod UID/RuntimeClass 分别对应 Docker 容器 ID/OCI runtime 或桌面的可信运行实例 ID/实际隔离机制。

以下为本地接口语义，非 HTTP，无 Header。参数名称为语义说明，不是已冻结的 Go/Rust 签名。

#### 3.1.1 Ensure

**操作约定**

- 用途：为本次运行创建或查回原实例。
- 前置条件：原领取或交互会话本轮授权已确认且有效。
- 返回：原沙箱引用和不可变实例标识，或 `UNKNOWN`。
- 幂等：同键同配置查原对象；同键异配置拒绝；未知不另建。

| 参数 | 说明 |
| --- | --- |
| `run_key` 或交互轮次绑定 | 原执行围栏。 |
| 锁定配置 Ref | 精确配置引用。 |
| 镜像摘要 | 锁定的沙箱镜像。 |
| 隔离策略摘要 | 锁定的隔离策略。 |
| 档位资源配置 | 本次运行资源限制。 |

**调用示例**

以下 JSON 仅演示输入和观察结果的语义，不是 HTTP 报文或已冻结的 Go/Rust 签名。

```json
{
  "input": {
    "operation": "Ensure",
    "run_key": {
      "task_id": "task_demo",
      "attempt_id": "attempt_demo",
      "claim_id": "claim_demo",
      "epoch": 1
    },
    "locked_config_ref": "config_version_demo",
    "image_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "isolation_policy_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "resource_profile": "P0-BG"
  },
  "observation": {
    "sandbox_ref": "sandbox_demo",
    "instance_uid": "instance_demo"
  }
}
```

#### 3.1.2 Inspect / Ready

**操作约定**

- 用途：核验真实隔离和运行就绪。
- 返回：实际运行时类型、镜像、资源、隔离、装配及通道核验结果。
- 限制：Pod Running 或 SDK 自报不能代替就绪证据。
- 可信来源：Sandbox Runtime 直接读取部署门禁实际应用记录；不接受沙箱、SDK、Worker journal 或控制 PUT 的受理回执作为生效证明。
- 门禁观察（后台联审候选）：返回完整 `run_key`、原不可变 `instance_uid`、实际应用的 `revision`、`decision`、`state`、`expires_at`（原租约截止）、`effective_until`（实际许可截止）和 `observed_at`；`state` 为 `APPLIED`、`PENDING`、`CLOSED` 或 `UNKNOWN`。仅 `EXECUTE + APPLIED` 且原实例、围栏、最新有效版本及期限均核验通过才满足独立门禁条件。
- 生效时序：EXECUTE 可先于实例绑定到达，但绑定及实际应用完成前只能为 PENDING；过期、CLOSE、版本冲突、观察不可证新鲜或权威不可用均失败关闭。可信 Runtime 持续强制实际门禁，不以一次观察延长许可。
- 期限：`effective_until` 不晚于 `expires_at`，还须受 §4.2 独立保护上限约束；不得以观察时间重新计算授权期限。
- 未决观察：PENDING、CLOSED、UNKNOWN 不提供放行资格；未绑定的实例 UID、未应用版本或不可证的期限可为空，不得补造。APPLIED 必须具备全部匹配字段，并确认没有更新的关闭或失效事实。
- 权限边界：该观察是可信 Runtime 内部能力，不新增 Worker HTTP 路由，也不授予任务中心专用证据 GET 的权限。

| 参数 | 说明 |
| --- | --- |
| 原实例引用 | 指向本次实例。 |
| 原执行围栏 | 限定本次运行。 |

**调用示例**

以下 JSON 仅演示输入和观察结果的语义，不是 HTTP 报文或已冻结的 Go/Rust 签名。

```json
{
  "input": {
    "operation": "Inspect",
    "instance_ref": "sandbox_demo",
    "run_key": {
      "task_id": "task_demo",
      "attempt_id": "attempt_demo",
      "claim_id": "claim_demo",
      "epoch": 1
    }
  },
  "observation": {
    "instance_uid": "instance_demo",
    "runtime_class": "gvisor",
    "isolation_verified": true,
    "assembly_verified": true,
    "execution_gate": {
      "run_key": {"task_id": "task_demo", "attempt_id": "attempt_demo", "claim_id": "claim_demo", "epoch": 1},
      "instance_uid": "instance_demo",
      "revision": 2,
      "decision": "EXECUTE",
      "state": "APPLIED",
      "expires_at": "2026-12-26T12:01:30Z",
      "effective_until": "2026-12-26T12:00:20Z",
      "observed_at": "2026-12-26T12:00:05Z"
    }
  }
}
```

#### 3.1.3 Attach

**操作约定**

- 用途：连接原实例的受控执行通道。
- 后台协议：一次执行描述输入，单向输出；桌面内部 I/O 协议独立。
- 安全限制：不交付宿主管理凭据。
- 失败处理：不重传描述，不重启原领取。

| 参数 | 说明 |
| --- | --- |
| 原实例引用 | 指向本次实例。 |
| 原执行围栏 | 限定本次运行。 |
| 专用输入通道 | 向执行入口交付描述。 |
| 专用输出通道 | 读取事件和结果。 |
| 受控内容通道 | 仅访问本次获准内容。 |

**调用示例**

以下 JSON 仅演示输入和观察结果的语义，不是 HTTP 报文或已冻结的 Go/Rust 签名。

```json
{
  "input": {
    "operation": "Attach",
    "instance_ref": "sandbox_demo",
    "run_key": {
      "task_id": "task_demo",
      "attempt_id": "attempt_demo",
      "claim_id": "claim_demo",
      "epoch": 1
    },
    "input_channel": "input_demo",
    "output_channel": "output_demo",
    "content_channel": "content_demo"
  },
  "observation": {
    "attachment_ref": "attachment_demo"
  }
}
```

#### 3.1.4 Stop

**操作约定**

- 用途：先封闭出站，再停止原实例。
- 返回：受理事实及实际停止证据，或 `UNKNOWN`。
- 限制：受理不等于停止。

| 参数 | 说明 |
| --- | --- |
| 原实例引用 | 指向本次实例。 |
| 原执行围栏 | 限定本次运行。 |
| 停止原因 | 本次停止操作的原因。 |

**调用示例**

以下 JSON 仅演示输入和观察结果的语义，不是 HTTP 报文或已冻结的 Go/Rust 签名。

```json
{
  "input": {
    "operation": "Stop",
    "instance_ref": "sandbox_demo",
    "run_key": {
      "task_id": "task_demo",
      "attempt_id": "attempt_demo",
      "claim_id": "claim_demo",
      "epoch": 1
    },
    "reason": "CANCELLED"
  },
  "observation": {
    "accepted": true,
    "stop_evidence": "UNKNOWN"
  }
}
```

#### 3.1.5 Reclaim

**操作约定**

- 用途：仅回收原实例及本次占用资源。
- 返回：停止、专属卷及容量回收证据，或 `UNKNOWN`。
- 限制：不按可复用名称回收；失联时不以删除受理作证。

| 参数 | 说明 |
| --- | --- |
| 原对象 ID / UID | 必须为不可变实例标识。 |
| 原执行围栏 | 限定本次运行。 |

所有操作由对应可信宿主执行：后台为 Worker，桌面为原生宿主；Ensure 对 INTERACTIVE 须在本轮原生会话及工作区授权确认后执行，不要求任务领取。沙箱不调用任务中心或 Identity，不接收宿主证书、员工会话、模型网关令牌、Docker 管理 socket 或 Kubernetes token。后台沙箱仅取得本次可信宿主代理的获准私网 HTTPS 地址与访问密钥，经受控网络直接访问，不增设沙箱内转接服务或 sidecar；可信 adapter 须证明原实例的连接绑定、固定目标及 TLS 身份校验。桌面独立保留原回环方案。脚本不得借用该通道，未验证则禁用对应能力。任务中心沿用 events/results 和 recovery 接口，证据内容及校验规则须在协调模块详细契约冻结，不擅加现有严格报文字段。UNKNOWN 保留原键和占位直至安全核对，不自动重试执行；物理回收不代替副作用、计量或成果对账。

**双部署适配器约束。** 版本以总体 §11.3 为准。Worker 启动时锁定一个 backend，预检 Docker Engine / Kubernetes CRI 和实际 gVisor、镜像、隔离策略及档位容量，合格才经原 `worker-claims` 领取。不新增按 backend 的 HTTP 路由。Ensure/Inspect 结果须带可信不可变实例标识和实际后端证据，K8S Pending 不算 Ready；Stop/Reclaim 按原实例核对。不同 backend 实例在同一任务中心调度；容量须避免跨实例重复申报，原领取未知不得换 backend 重跑。协调报文尚待冻结，禁止直接向当前严格接口添加字段。

**主动领取丢回执（联评，未冻结）。** 按[任务中心 C02.1](<./大树任务中心 API 接口详细设计-正式版-V1.0.md#c02-1-worker-claim-recovery-review>) 将首次发送和原键保留在实例独占 journal。窗口内仅在原可信作用域、原叶证书及原窗口凭据有效时查证，不刷新首次发送计时；窗口外、换证或身份连续性不明时停止写式重放，不通过更换 backend、实例、泳道或共享 journal 恢复。已知原领取坐标只能按现时权限检查当前资格；仅有原键时交任务中心权威受限查证，Worker 不把缺记录视为确认空领取。

**调用示例**

以下 JSON 仅演示输入和观察结果的语义，不是 HTTP 报文或已冻结的 Go/Rust 签名。

```json
{
  "input": {
    "operation": "Reclaim",
    "instance_uid": "instance_demo",
    "run_key": {
      "task_id": "task_demo",
      "attempt_id": "attempt_demo",
      "claim_id": "claim_demo",
      "epoch": 1
    }
  },
  "observation": {
    "stop_evidence_ref": "stop_proof_demo",
    "volume_evidence_ref": "volume_proof_demo",
    "capacity_evidence_ref": "capacity_proof_demo"
  }
}
```

### 3.2 内部 RESULT 与领域报告

机器约束见 [单向帧 Schema V1](<harness-worker-output-v1.schema.json>)。

**状态与原因约束（目标档）：** 状态及原因组合由单帧 Schema 校验；宿主再验原围栏、READY、唯一末帧和 EOF。沙箱结果只是候选意图，原因枚举不是平台错误码，不能替代取消、实际停止、成果、计量权威。

| 本地状态 | 合法 reason | 宿主报告条件 |
| --- | --- | --- |
| `COMPLETED` | `null` | 已知完成意图且成果服务已持久化非空确切版本引用，原租约及报告权限有效，才报告 `SUCCEEDED`。接纳保护未决可由任务中心置 RECONCILING。 |
| `FAILED` | `PREPARE_FAILED` 或 `RUNTIME_FAILED` | 可信宿主确认真实失败原因、意图明确且有报告权，才报告 `FAILED` 并传实际平台错误码。 |
| `STOPPED` | `STOP_REQUESTED` | 不自动映射取消；若有权威取消决定且意图明确，可报告 `CANCELLED`；若可信宿主确认非取消的确定失败，按真实失败报告；失租、失权、原因未知或无法确认意图时不补报。 |
| `UNKNOWN` | `OUTCOME_UNKNOWN` | 不提交领域结果，保留原意图并由任务中心恢复。 |

`failure_code` 使用平台统一错误码规范的已登记六位码，由可信宿主按实际原因选取：明确内部异常用 `500001`，确认必需授权服务不可用用 `503002`，确定权限拒绝用 `403001`（仍需有效报告权限）；不得把网络超时、未决外部副作用或未收到结果直接当作确定失败，不借用 Workflow Engine 专属码。不要求停止或接纳已完成才报告已知意图；任务中心确认终态另核验停止、计量、成果和取消竞争。

## 4. V1.0 联签修订：后台执行契约档

2026-12-26 采用以下唯一目标档；各权威分册和机器契约仍待签认，现有评审／试点形状不是目标档的降级路径。

**契约档锁定（2026-12-27）：** 本分册目标为 `P0_BG_TARGET_V1`。任务中心按实际认证工作负载及不可变登记选档，原轮询决定（含确空）和原 run_key 持久锁定契约档。后续所有读取、授权及写入按原档核验；缺目标头、缺字段、错版本或依赖未知失败关闭，不尝试 PILOT。原键作用域不因档位切换而变化。迁移只能在旧意图及占位已查清后对新登记、新意图启用；目标回滚停止派发并保留原档恢复。具体见任务中心 C02.3，非客户端 Header 或 HTTP 字段。

1. **Worker 直读。** 领取确认并受理 `STARTED` 后，Go 宿主用本次已登记 Workload mTLS 向 Identity 申请目标档专用执行读回凭据；分别读取 `execution-binding` 和锁定配置，再申请模型委托。读回凭据绑定原 Worker 叶证书、精确四元组和独立受众，不能使用 Identity 代读凭据、模型委托或 `workerRuntime` 替代。凭据签发不能以已取得模型委托为前置。见 [Identity §3.4.1](<../01-平台权威契约/身份认证服务 API 协议-正式版-V1.md>)。
2. **停止与接纳。** `/results` 请求不加字段，Worker 仅提交报告。任务中心按原 `run_key` 向部署权威的只读证据能力独立核对不可变实例、停止及隔离；证据缺失时不得确认终态或重新派发，容量不得提前释放。对于已受理的有效报告，`200 + RECONCILING` 仅是持久处理回执；旧回执查证不恢复执行权。详细约束见[协调附件 §4.12](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md#worker-coordination>)。
3. **领取首次执行有时限。** 按[任务中心 C02](<大树任务中心 API 接口详细设计-正式版-V1.0.md#c02-1-worker-claim-recovery-review>)，目标档领取携带短期窗口凭据 `X-Worker-Claim-Admission`，与原幂等键的固定窗口前缀绑定。每个窗口可用于多次顺序轮询，不逐次申请。正文仍是 `{}`。未见旧键超窗不得首次执行；已见键只在合法重放窗口查原回执。只有原键且超窗走现有设计的受限内部查证，不给 Worker 新增诊断路由。
4. **运行和取消窗口。** 首期不轮换任务委托。目标档原委托按任务及授权等固定绝对上界签发，不以首次滚动租约截断；ISSUE 只授签发资格，EXCHANGE 绑定真实原委托期限并在网关 OPEN 后登记 EXECUTE，见 §2.4。网关凭据续签不得突破当前租约或原委托。有效执行截止取任务截止、当前租约及原委托到期的最早值，预留停止和成果交付预算；续租、续签网关凭据均不突破原委托。收到取消／明确撤权、无足够剩余安全时间、无法证明当前可执行时关闭新出站，按主方案中止在途并查证。续租失败不能推定租约延长。部署审批须登记续租、取消感知和停止时限，未登记或未验证不开放。

**目标委托权威交接：** §2.4 定义签发上界、实际委托截止和认证字段。任务中心按[协调附件 §4.12](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md#worker-coordination>) 持久绑定原委托并产生独立部署许可；旧兼容档不变。

### 4.1 联签包及首期时间档（2026-12-26，期限交接 2026-12-27 修订，候选）

对应机器稿：[任务中心后台目标档](<../../../dashu-ai-services/task/dashu-task/openapi.worker-task-background-target-v1-review.yaml>)、[Identity 签发与验真](<../../../dashu-ai-services/access/dashu-identity/openapi.worker-background-target-v1-review.yaml>)、[部署控制与停止证据](<openapi.worker-deployment-evidence-v1-review.yaml>)、[执行输入](<harness-worker-input-v1.schema.json>)及[输入夹具](<harness-worker-input-v1.fixtures.json>)、[单向帧](<harness-worker-output-v1.schema.json>)。Identity 和部署方的新操作均为私有候选，Worker 不增加监听。现有兼容报文不变；目标 Identity 授权交接增加期限条件字段，不新增路由。不能把机器稿视为已联签或可部署的服务。

| 边界 | P0-BG 联调起始值（不是生产承诺） | 到期或证据不足 |
|---|---|---|
| 首次领取与重放 | 领取窗口 60 秒，不超过登记及原证书上界；单次网络请求 3 秒。客户端按可信窗口剩余时间及本地单调时长取更早截止，重启不刷新窗口。权威时钟最大绝对偏差预算 1 秒，任务中心对签发窗口两端各收紧 2 秒；调用验真距本域提交不得超过单次 3 秒预算。 | 偏差不能证明、凭据错绑或超窗，不首执行；只在同一有效原窗口恢复已见键。记录保留覆盖开放窗口及在途边界，未决继续保留；仅键窗外查证不因留存到期得出确空。 |
| 续租与取消感知 | 任务中心租约 90 秒；Worker 确认领取即启动独立续租，随后按 §4.2 每 10 秒发起一次，单次 3 秒；以最近一次可信领取／续租的权威计时基准起算，20 秒内未完成有效门禁更新则封闭出站；不从收到回执时重新计时，详见 §4.2。续租按原租约绝对期限减去 2 秒偏差预算，并受任务及委托绝对截止约束；同一门禁判定的偏差预算只扣一次。`CANCEL` 或明确撤权立即封闭，不等下次轮询。同一纪元内，只有当前动作 `CONTINUE` 且新回执的租约截止严格前进、原请求从首次发送起仍在 3 秒预算内，才更新 20 秒保护计时；历史、迟到续租不得续活已封闭执行。 | 20 秒为首期正常负载取消感知及续租失联保护的验收上界，不靠 Worker 线程独自承诺。须证明两种后端在宿主失联、挂起或时钟异常时受信出口同样按时闭合；未证明不得放行。 |
| 运行、停止与交付 | 从实际有效截止倒推至少 40 秒停止和交付预算：优雅停止最多 10 秒，随后强制停止及证据确认预算 10 秒，成果及结果提交预算 20 秒。预算从有效窗口扣除，不推迟权威截止；时间不足不开新调用。短期网关凭据还受独立到期约束，续签不能延长原委托。 | 预算不是实际完成证明。停止或结果不可确认转原坐标恢复，不贸然释放容量或补交新终态；大成果不承诺在此档交付，需另行测量和签认。 |

**长任务时限验收：** 任务总时限、Identity 固定委托 TTL 与持有者/证书有效上界须支持已批准的任务时长及停止、交付预算；目标档至少实测持续运行跨过首次 90 秒租约。按续租刷新当前许可并在原委托内续签网关凭据；上界不足的任务须在准入或准备阶段明确阻断，不以隐式截断完成长任务承诺。

**联签分工：** Identity 签认签发／核验权限、叶证书与登记连续性；任务中心签认首执行事务、读回和结果接纳；Worker 与部署权威签认出口时限、容器／Pod 证据、专用只读路由及未决容量；Higress 和成果权威复核在途调用与提交截止。每方须登记环境、后端、版本、实测证据和未满足项，不能用一方签字或静态校验代替真实联验。

### 4.2 部署承接与故障注入判据（2026-12-26，待联签）

**容量登记：** 目标 P0-BG 以任务协调 API 附件 §4.12 的部署权威登记及独占 slot_ref 为准。任务中心原子锁定原不可变 registration_ref、revision、slot、契约档；部署方只解析原修订并绑定 run_key，预检事实独立刷新，不改变登记或占位。迟到预检不能恢复 DISABLED；实际隔离不安全即封闭原运行。控制和停止证据不能引用最新修订代替原实例；原登记停用或到期后，具备独立权限且原坐标可证的 CLOSE、停止、回收及证据读取继续有效，不恢复执行权。不新增 Worker 自报接口。

**承接建议：** 由每个环境的现有部署运行管理方负责创建准入、独立观察、证据留存及出口失效保护。Docker 由受管 Linux 节点的运行管理边界承接，Kubernetes 由集群运行管理边界承接，均须有独立于 Worker 进程的受信观察者和可跨节点故障读取的持久记录。任务中心只读事实并裁决，不持容器管理权限；Worker 仅提交原意图及报告。不得以控制面发布记录或 Worker 自报替代。联签须逐环境填写实际责任人、受管资产、证据存储与只读地址、凭据签发方、故障域和版本；缺任一项不开放。此处为责任分配建议，不表示现有环境已经具备能力。

**创建与恢复互斥。** 受管创建入口须在任何实际创建前持久登记原坐标，禁止绕过。部署方在取消、失租或恢复时按任务中心权威决定封闭原创建准入，封闭与创建提交在同一坐标串行裁决；即使 Worker 在登记前崩溃，也要能持久封闭该坐标，拒绝迟到创建。仅当原坐标已不可逆封闭且权威记录证明从未提交创建，才可出具 `NEVER_CREATED`。若提交已发出但回执丢失，先按原意图还原 ID/UID，不重建、不以查无记录作证。封闭由部署管理流程执行，不由证据 GET 触发。

**停止、取证与清理。** 宿主在线时由可信 Worker 受控停止原实例，保护必要证据与待交付内容，再清理。宿主失联时部署方依据原 `CLOSE` 或独立到期机制先封闭，再按原 UID 独立停止并持久取证，确认进程树退出、出站封闭；证据及必须保留的待交付内容安全保护后才清理，不能确认则保持未决及原占位。部署方不代写成果、不代报 `/results`；容量独立查证，不以超时自动解锁。

**出口保护。** §4.1 的 20 秒是上界，不能把回执网络延迟、时钟误差或规则传播时间另加在上界之后。部署方须在放行前启用独立于 Worker 的限时出口门禁，覆盖模型代理及启用的 MCP 直连、存量连接和新请求；失联、无法核验时间或门禁不可用时默认拒绝。门禁只接受可独立验证的原坐标、原实例和当前权威许可，不以进程心跳或 Worker 自报延长。首期候选按以下规则验证：

1. 以任务中心最近一次有效领取或续租**提交时点**为保护上界的起算点。现有回执只有 `expires_at`，不新增报文字段：联签须保证租约截止不晚于权威提交时点加 90 秒，精度只向下取整；门禁用 `expires_at − 90 秒` 作为不晚于提交时点的保守计时基准。短租约只会缩短窗口，不能倒推出实际提交时点；真实提交时点由任务中心审计提供。有效领取只建立准备保护；首次执行许可不得刷新原计时。仅任务中心基于当前 `CONTINUE` 和前进的租约签发的新决定可延长部署侧期限，Worker 本地仍须在原请求预算内收到有效回执；两侧均须在旧保护期内完成更新，过期或已封闭不复活。承接方须证明门禁可独立核验当前权威许可及其原坐标，不得仅信任 Worker 转述的截止时间。无法证明上述约束时不放行。
2. 保护上界取保守计时基准加 20 秒与实际有效截止减 40 秒的较早者。按双方各 1 秒偏差，门禁本地最晚触发时点还须提前 2 秒及实测最坏阻断耗时。时钟回拨、挂起恢复或偏差不可证时先拒绝，不能依赖暂停的进程定时器。收到取消或撤权立即封闭；正常负载另从权威取消提交时刻量到实际阻断，不超过 20 秒。过期后不得发起新调用，存量连接须中止；外部已发送的请求仍按原键查证。
3. 联调按保守计时基准安排下一次续租，最迟在 `expires_at − 90 秒 + 10 秒` 发起。若可信领取／续租回执到达时已超过该发起上界，或不能在旧保护期内完成门禁更新，不启动或续活业务出站，封闭并按原围栏收口；不从回执到达重计、不补发追赶。完整窗口下，调度、请求、控制交付、门禁生效及最坏阻断耗时之和须严格小于 8 秒（20−10−2），其中单次请求仍不超过 3 秒。窗口被截短时不能固定使用 8 秒。40 秒预留只约束运行出站，受权的停止、查证和成果交付仍按各自权限及截止执行。

**复核口径。** 同一 `run_key` 分别记录权威提交、原回执、门禁生效、最后成功请求、首次拒绝、连接断开、停止证据、容量证据及结果接纳时点。按可信时钟误差区间计算最坏耗时，不能只看平均值或 Worker 日志。无独立时间线、无实际隔离证据或不能证明截止后无新调用，均判未通过。具体反例见全产品验收清单 BG-S10–S15。

### 4.3 任务中心与部署方的控制交接（目标档，待联签）

两条部署接口复用现有部署运行管理边界，定义见[部署控制与证据 OpenAPI](<openapi.worker-deployment-evidence-v1-review.yaml>)。

#### 4.3.1 投递执行控制决定

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/worker-execution-control`
- 调用方：任务中心 → 原登记绑定的部署方；Worker 不调用。
- 认证：已登记的任务中心服务 mTLS。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `taskControlWrite`；不能用于读取证据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_id` | Body | string | 是 | 原登记租户。 |
| `environment_ref` | Body | string | 是 | 原登记环境。 |
| `lane_ref` | Body | string | 是 | 原登记泳道。 |
| `worker_ref` | Body | string | 是 | 原 Worker 引用。 |
| `registration_ref` | Body | string | 是 | 原不可变部署登记修订的精确引用，通过它定位原 revision、slot 及契约档，不是最新登记指针。 |
| `backend` | Body | string | 是 | `DOCKER_GVISOR` 或 `KUBERNETES_GVISOR`。 |
| `task_id` | Body | string | 是 | 原任务 ID。 |
| `attempt_id` | Body | string | 是 | 原执行尝试 ID。 |
| `claim_id` | Body | string | 是 | 原领取 ID。 |
| `epoch` | Body | integer | 是 | 原领取纪元。 |
| `revision` | Body | integer | 是 | 原坐标下的递增决定版本。 |
| `decision` | Body | string | 是 | `PREPARE`、`EXECUTE` 或 `CLOSE`。 |
| `expires_at` | Body | date-time | 条件必填 | `PREPARE`、`EXECUTE` 必填，表示原租约截止；`CLOSE` 禁止传入。 |
| `effective_until` | Body | date-time | 条件必填 | `PREPARE`、`EXECUTE` 必填，表示实际有效截止；`CLOSE` 禁止传入。 |

**响应约定**

- 响应：`200` 返回受理事实；不代表门禁已生效、实例已停止或容量已回收。

**行为与补充说明**

- 权限动作：`worker.execution-control.apply`。
- 路由限制：不得转交其他部署域。

**调用示例**

按 `openapi.worker-deployment-evidence-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 时间仅用于说明字段，不代表有效许可。

**请求示例**

```http
PUT /internal/v1/worker-execution-control HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "tenant_id": "tenant_id_demo_001",
  "environment_ref": "environment_ref_demo_001",
  "lane_ref": "lane_ref_demo_001",
  "worker_ref": "worker_ref_demo_001",
  "registration_ref": "registration_ref_demo_001",
  "backend": "DOCKER_GVISOR",
  "task_id": "task_id_demo_001",
  "attempt_id": "attempt_id_demo_001",
  "claim_id": "claim_id_demo_001",
  "epoch": 1,
  "revision": 1,
  "decision": "PREPARE",
  "expires_at": "2026-12-26T12:00:00Z",
  "effective_until": "2026-12-26T12:00:00Z"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "control": {
      "tenant_id": "tenant_id_demo_001",
      "environment_ref": "environment_ref_demo_001",
      "lane_ref": "lane_ref_demo_001",
      "worker_ref": "worker_ref_demo_001",
      "registration_ref": "registration_ref_demo_001",
      "backend": "DOCKER_GVISOR",
      "task_id": "task_id_demo_001",
      "attempt_id": "attempt_id_demo_001",
      "claim_id": "claim_id_demo_001",
      "epoch": 1,
      "revision": 1,
      "decision": "PREPARE",
      "expires_at": "2026-12-26T12:00:00Z",
      "effective_until": "2026-12-26T12:00:00Z"
    },
    "accepted_at": "2026-12-26T12:00:00Z"
  }
}
```

#### 4.3.2 查询部署执行证据

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/worker-execution-evidence`
- 调用方：任务中心 → 原登记绑定的部署方；Worker 不调用。
- 认证：已登记的任务中心服务 mTLS。
- 用途：分别查询原实例的停止事实和容量回收事实。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | `Bearer`，受众 `taskEvidenceRead`；不能用于发送控制决定。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Query | string | 是 | 原任务 ID。 |
| `attempt_id` | Query | string | 是 | 原执行尝试 ID。 |
| `claim_id` | Query | string | 是 | 原领取 ID。 |
| `epoch` | Query | integer | 是 | 原领取纪元。 |

**响应约定**

- 响应：`200` 返回证据状态。`RUNNING`、`STOPPED` 必须带可信原 `backend`、非空 `instance_uid` 及 `evidence_ref`；`NEVER_CREATED` 必须带原登记 `backend`、不可逆封闭及从未提交创建的证据，`instance_uid` 为 `null`。原作用域可定位但事实未齐时可返回 `UNKNOWN`，`instance_uid` 和 `backend` 可为 `null`；不释放、不再派。权威不可用仍按依赖错误处理，不用 `200 UNKNOWN` 遮盖。停止或未创建不替代独立容量释放证据。

**行为与补充说明**

- 权限动作：`worker.execution-evidence.read`。
- 副作用：无；不通过查询触发封闭、停止或回收。

**调用示例**

按 `openapi.worker-deployment-evidence-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/worker-execution-evidence?task_id=task_id_demo_001&attempt_id=attempt_id_demo_001&claim_id=claim_id_demo_001&epoch=1 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store

{
  "code": 0,
  "message": "success",
  "data": {
    "tenant_id": "tenant_demo",
    "environment_ref": "env_demo",
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "claim_id": "claim_id_demo_001",
    "epoch": 1,
    "backend": "DOCKER_GVISOR",
    "instance_uid": "instance_demo",
    "state": "STOPPED",
    "observed_at": "2026-12-26T12:00:30Z",
    "evidence_ref": "stop_evidence_demo",
    "capacity_state": "PENDING",
    "capacity_evidence_ref": null
  }
}
```

#### 4.3.3 控制决定与恢复规则

| 决定 | 任务中心产生条件 | 部署方执行规则 |
|---|---|---|
| `PREPARE` | 领取事务登记原归属和许可，当前领取有效，未取消。续租在准备期只刷新准备许可。 | 仅允许原 Worker 按唯一创建意图准备，不得开放业务出站。受管入口独占创建权，核验原登记及实际隔离，按原坐标持久绑定唯一 Docker ID 或 Pod UID。未绑定、未知或不匹配拒绝放行。 |
| `EXECUTE` | `STARTED` 已受理，现时执行授权有效，网关登记门禁已确认为 `OPEN`，已通过目标 EXCHANGE 绑定 Identity 持久原委托引用及真实截止（不晚于 ISSUE 上界），任务截止已知。ISSUE 不授 EXECUTE；后续仅有效续租可刷新，不得改绑原委托。 | 只对本地登记的原实例生效，不可按名称或 Worker 自报替换；尚无实例时不得开放。首次业务调用另须满足下述 READY 条件。 |
| `CLOSE` | 取消、撤权、失租、恢复、正常收口或接纳意图已登记。 | 永久拒绝创建和业务出站，终止在途连接，按原登记停止、取证并回收；无实例也持久封闭。不得把控制回执当作停止或回收证明。 |

**投递与幂等**

- 投递标识：原 `run_key` 加递增 `revision`。
- 事务边界：任务中心在权威决定事务内登记意图，事务外投递，不持写锁等待远端。
- 回执丢失：按原版本及原内容重投。
- 关闭恢复：任务中心重启后继续投递未决关闭，不依赖 Worker 在线。
- 串行裁决：部署方按原坐标处理，同版本同内容返回原受理事实，不延时；异参或旧版本拒绝。
- 版本顺序：许可首版为 1，后续许可连续；缺序时按原版本补投，不得放宽权限。
- 关闭优先：已决定关闭则只投 `CLOSE`；允许越过缺失版本，后续许可不得复活。
- 创建门禁：只有最后已应用且仍有效的 `PREPARE` 提供唯一原创建资格；与 `EXECUTE` 决定分开持久保留。`EXECUTE` 先到且原 UID 未绑时仅为 `PENDING`，其续租版本不刷新创建资格，也不回退为 `PREPARE`。
- 原创建许可过期且仍不能完成合法原实例绑定时，部署方独立封闭并按原创建意图查证，不重建、不续活。
- 持久证据：部署方保存最后版本、决定及不可逆封闭事实。
- 生效记录：控制受理不等于生效，门禁实际生效另行记录。
- 许可截止：`PREPARE` 取任务与租约的较早截止；`EXECUTE` 再取原委托截止；`CLOSE` 不带许可时间。
- 期限核验：部署侧按 §4.2 独立核算，不能延长任务或委托截止；过期或无法证明有效的许可不生效。
- 关闭未达：部署方独立到期封闭并停止，任务中心按原坐标查证未决事实。

**首次放行**

- 放行规则：部署侧限时许可与宿主本地业务门禁取交集。
- 许可来源：任务中心直接投递，不经 Worker 转发。
- 实例绑定：部署方按同一受管边界内的原实例 UID 绑定出口。
- 宿主检查：首个合法 `READY` 后按 §3.1.2 可信 Inspect 核对独立门禁实际生效事实，并复核原租约、授权、实例及锁定配置。
- 先到调用：仅有界等待；超时或任一条件不满足时拒绝并停止。
- 接口边界：`READY` 不授权限，单次提示不增加启动 RPC。
- 准备期流量：仅允许经核验的必要 MCP 发现，不允许工具业务调用；无法区分则禁用该能力。
- 网关验权：仍逐次验权，撤权或取消优先于迟到许可。

**首批装配（REL-05）**

- 只接受无材料、企业模板、工具及显式企业上下文的单模型任务；超范围不得裁剪为纯模型。
- `platform_prompt_ref` 对应原不可变登记修订随附的只读字节；不通过 `/catalog` 或 BFF 下载。`runtimeRead` 成功须已在线核对原 Ref、发布绑定及代次；宿主核对本机字节摘要后才装配。实际调用仍复验发布围栏。

**报告与恢复**

- 后台成果按[成果 API 的 BACKGROUND 小文本分支](<大树统一成果服务 API 接口详细设计-正式版-V1.0.md>)用独立受众写入；只复用原创建键、原段、原封存键。原段应答未知先 `getArtifactPart`，仅权威确证 `PENDING`、无在途且仍获权才续原段，`INTENT` 或 `UNKNOWN` 不重复物理写。失租停止写入，仅由任务中心恢复；Worker 不申请完整性证据或接纳保护。
- **网关调用关联（后台目标候选）：** Higress 仅在该目标档成功模型响应向可信宿主返回 `X-Dashu-Invocation-ID`（SSE 在响应头，非每帧）；宿主只从该受信响应取 `invocation_id`，不向沙箱透传。成果写入绑定保留 `invocation_id` 和 `model_ref`，Worker 不发送 `gateway_receipt_ref`。缺关联不猜测，不推进成果。
- **权威发送事实：** 仅授权的任务中心按现行 `readGatewaySendReceipt` 路径读取后台目标投影，核对原 `invocation_id`、发送 `CONFIRMED` 及 `background_binding={tenant_id,environment_ref,task_id,attempt_id,claim_id,epoch,model_ref}`。任务中心经既有 `getWorkerArtifactEligibility` 逐阶段返回 `gateway_fact={dispatch_ref,request_digest,state:CONFIRMED,model_ref}`，绑定既有 invocation、清单及过期字段；成果服务比较原提交与阶段事实。只可复用已验证的不可变发送事实，不缓存现时资格，不授 Worker／成果网关读权，不视为结算或终态。错调用、错模型或发送未知时不得推进成果；具体报文以各权威分册为准。
- **关闭与计量：** 任务中心不等 Worker 报告，独立登记并投递原部署 `CLOSE`，查停止与容量、网关原闭合集合及计量。若已初始化但未授执行权，须先原子封闭原坐标授权资格且确认从未提交 `EXECUTE`，再凭原初始化绑定、可信原 `CLOSED + gate_ref + items: []` 及原计量空集走未开始的取消或恢复。`OPEN` 回执丢失时，只有原网关权威按同一精确绑定返回唯一无冲突的门禁／关闭引用，才补记；不重开、不当作 `NEVER_OPENED`、不接纳成功，仍独立核验停止、容量与恢复条件。
- **证明与接纳：** 若无可信原 `proof_ref`，任务中心按原 `task_id/attempt_id/claim_id/epoch`（`execution_id=claim_id`）及成果用途查 `FACT`；确认原提交证明后，以其 `proof_ref` 查 `ACCEPTANCE`，核对确切 Ref 集，再按已登记的原 `acceptance_id` 核对接纳保护。已有可信原证明不必额外查 `FACT`。404、超时、证据不匹配或未决均不能推为未写或已完成，完整性证据不替代保护。
- **合法已知报告：** 按 §1.5 提交；成功必须有已持久化非空确切 Ref。停止、计量或接纳保护待核不阻止合法已知意图的持久受理，可返回 `RECONCILING` 并继续查证。未知、失租或无报告权不新写，不将未知映射为 `FAILED` 或 `CANCELLED`；报告应答丢失按 §1.5 查原决定，不换键改报。

### 4.4 控制面交接：P0-BG 首次出站顺序与签认项（推荐，待联签）

首次出站操作与方向见 [Worker 技术方案 §2](<../../01-现行技术方案/Harness Worker 技术方案-正式版-V1.0.md#2-唯一正常流程与异常闭环>)；本节只列联签门禁。沿用 `P0_BG_TARGET_V1` 及 §4.1 的期限候选，不增路由或新的签发档位。控制面只负责公开任务受理与查询；以下私有调用不经 BFF。正式入口启用仍须逐环境登记并完成联合签认与真实联验。

| 门禁 | 建议顺序和权威证据 | 失败或结果未知 |
|---|---|---|
| 原领取与 `STARTED` | Worker 用本次工作负载凭据经 §1.1 主动领取。收到可信有任务回执才使用原 `task_id/attempt_id/claim_id/epoch`，启动独立续租，并直接经 §1.4 上报 `STARTED`；不例行 GET 领取。`STARTED` 由任务中心确认受理，仅进入准备阶段。领取事务可登记 `PREPARE`，不需要等模型委托，它只允许受管部署方准备原实例，不允许业务出站。 | 确认空领取才用新键轮询；回执未知按 §1.2、§4.1 查原领取，未确认 `STARTED` 只查原事件，不申请读回凭据、不启动业务调用。 |
| 独立读回 | `STARTED` 确认后，Worker 经 §2.2 以原叶证书分别获得 `taskRecovery`、`runtimeRead`，依 §1.6 先读当前绑定，再依 §1.7 读取锁定 v2 配置。领取、绑定、配置三处引用和摘要一致；`phase=EXECUTE` 仅表示读取用途，不等于已获得部署执行许可。读回不依赖模型委托。 | 错受众、错持有者、缺计划、原坐标或摘要不符一律阻断，不用旧配置、试点档或 Identity 代读凭据补齐。 |
| `ISSUE`、`EXCHANGE` 与网关 `OPEN` | 读回完成后才申请模型委托。Identity 经 §2.4 `ISSUE` 得到固定 `delegation_not_after`，按自身上界持久签发唯一原委托；`ISSUE` 不授执行权。首次 `EXCHANGE` 使用 Identity 持久原委托及真实 `delegation_expires_at`，任务中心在原围栏内复核租约、权限、绑定与截止。网关原 `OPEN` 在原领取持久化后由任务中心域外发起、不持写锁，不要求等待 `ISSUE`。仅当真实原委托已绑定且网关原登记 `OPEN` 已确认，才在首次 `EXCHANGE` 中登记 `EXECUTE`；不加正常路径 GET，不把网关初始化接单、授权响应或 Worker 自报当作 `OPEN`。 | 缺截止、超过上界、原登记未确认、晚到或错绑均不登记执行许可。只按原委托及原决定查证，不换键签发第二委托，不重置窗口；`RENEW` 不改绑、不延长原委托。 |
| 部署实际放行与首调用 | 任务中心经 §4.3.1 直投原 `run_key + revision` 的控制决定，部署方只对原不可变实例应用；可先接收决定，但未绑定实例或实际未应用时不放行。宿主收到合法 `READY` 后通过可信 Inspect 核对原 UID 与实际许可，并与本地剩余期限、当前租约及授权取交集，随后才首次业务出站；网关仍逐次验权。 | `READY`、凭据、控制受理及实例存在单独均不足以放行。取消、撤权、失租或超时优先 `CLOSE`；迟到决定不复活。任务中心独立用 §4.3.2 查证停止与容量，未证不重派、不提前释放。 |

**期限和恢复：** 有效执行截止取任务截止、当前租约和原委托截止中最早者；网关凭据另受自身 TTL 限制。独立出口保护上界取保守计时基准加 20 秒与实际有效截止减 40 秒的较早者；40 秒用于停止和交付。两项均为待实测的首期候选，按 §4.1–4.2 提前扣除时钟偏差及最坏阻断耗时，不从回执到达重新起算。领取、事件、委托、控制与结果各保留其原标识；未知只查原事实，不新领、不重复首次调用、不伪造终态。

**待各方签认的交付证据：**

- **任务中心、Worker、Identity：** 同一原领取的 `STARTED` 受理、两类独立读回及 v2 配置一致性；`ISSUE` 上界、原委托引用、真实截止及 `EXCHANGE` 持久绑定可关联。复验 `BG-S01`、`BG-S06`、`BG-S08`、`BG-S16`、`BG-S17`。
- **任务中心、网关、部署方：** 原登记 `OPEN`、许可登记和实际应用使用同一原坐标；两种受管后端分别证明早到调用被挡、迟到许可不复活、撤权与失联能封闭出口。复验 `BG-S02`、`BG-S07`、`BG-S09`、`BG-S10`、`BG-S11`、`BG-S12`、`BG-S13`、`BG-S17`。
- **任务中心、网关、计量、成果：** 以 `REL-05` 串起同一真实任务的领取、首调用、计量与成果读回；停止或副作用未决时按原键核对。复验 `BG-S14`、`BG-S23`、`BG-S24`。`BG-S27`–`BG-S31` 分别覆盖未授执行权关闭、可信发送事实、原段恢复、独立停止和短租约／执行读回。每方登记实际环境、受众、部署边界、版本和证据，静态判例不替代联验。

## 5. 验收状态

**新增联签反例（真实执行待联验）**

| 场景 | 必须满足的验收结果 |
| --- | --- |
| 目标头缺失、错档登记、旧键或原领取在迁移／回滚后到达 | 按可信原档拒绝或只读查证，不回退，不重解释原决定。 |
| 原登记修订变化、迟到预检或 DISABLED 后刷新 | 原 run_key 与 slot 保持原绑定，旧预检不得覆盖新事实或恢复资格。 |
| 缺 v2 计划、三处引用不一致 | 不能装配或调用 SDK；禁止补默认计划。 |
| ISSUE 后直接投 EXECUTE，EXCHANGE 缺真实委托截止或超过签发上界 | 不登记 EXECUTE，不允许首调用。 |
| 持续续租超过初次 90 秒，原委托有效或已过期 | 前者可按有效门禁继续，后者不得续活；网关凭据仍按当前租约续签。 |
| 登记过期、重复 slot、实际容量不足 | 不新增领取或创建；旧未决容量不释放。 |
| EXECUTE 早于实例绑定；PUT 已受理但实际门禁未应用 | Inspect 不得报告 APPLIED；首个业务调用不出站。 |
| 原 UID、run_key 或版本错配，观察失效、实际许可过期 | 宿主拒绝放行，部署独立阻断，不另建实例。 |
| 迟到 EXECUTE 与 CLOSE 竞争 | CLOSE 永久优先，已关闭围栏不得复活。 |
| 成功引用空或未持久化；接纳保护未决 | 前两项不得报告成功；保护未决时仅持久受理有效意图并保持 RECONCILING。 |
| 超窗只持原键、查无记录或错作用域 | 不写式重放，不判确空；受限具名查证，越权不披露。 |
| 目标凭据缺窗口头、缺证书、错角色或缺执行坐标 | 目标档拒绝，不回退试点或代理。 |

后台四项 Worker 操作及一项 Identity 授权交接目标机器契约：`dashu-ai-services/task/dashu-task/openapi.worker-task-background-target-v1-review.yaml`（待联签）；与现行协调、运行配置试点稿独立，禁止降级为试点。

实际路由、SDK、角色分层、受信出站、执行中取消、真实成果及计量仍按 P0-BG 逐项联调；夹具、空闲子进程回收或仅有合同不证明生产运行。Worker 无业务数据库，独占 journal 仅保存原领取、实例、外部意图/调用关联与待核对引用，不能成为任务、账本或成果权威。模型调用仍须在出站前保留可查证关联，真实发送、计量和结算由原权威持久化；明确不计费且无副作用的普通只读 MCP 不要求逐次持久化写入意图。直接成果/Git 写入的原意图和原键仍持久保存。
