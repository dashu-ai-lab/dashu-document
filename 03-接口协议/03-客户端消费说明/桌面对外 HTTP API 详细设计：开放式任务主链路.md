# 桌面对外 HTTP API 详细设计：开放式任务主链路

> **领域服务拆分口径（优先适用）：** 目标不再部署综合 Governance 服务。按总体方案 §2 收敛为十二个核心部署单元：任务中心含计划调度，资源管理含资源、发布和评测，企业集成含办公与通知，企业知识含知识访问与上下文，研发协作含项目（代码索引能力本期延期，集中索引服务/模块与协调仅保留目标宿主归属，见总体方案 §13.3.3 与接口评审状态清单，`startIndexRun` 仅作兼容记录、不注册不调用）；控制面直连宿主，领域权威及 API 保持独立。设计态对象判权归统一权限，权限、审批、审计优先复用企业权威。原工程、代码符号、配置和实测记录均属于迁移前基线，实际宿主装配接线与身份受众切换尚未实施。详见总体方案 §2、§6 及分服务 API。

**文档状态：V1.0.10 目标契约对齐稿（2026-12-21；依据的控制面协议已于 2026-12-25 转正式版）。** 以[控制面 API 正式版 V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)、其 `openapi.control-v2-target.yaml`（`1.0.10-review`）、[任务中心 API](<../02-服务 API 分册/模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>) §4.12、§7.3 及总体 V3.5 §14.2 为准。本细稿解释消费和查证约束，不重复创设 Schema 或路由，不表示已上线。既有 `/api/v1` 仅作本机过渡，旧平铺请求、单数材料引用及裸对象/问题详情响应不在原版本改写，也不作为新接口示例。

> **文档性质与格式标注：** 标题中的「对外」指平台控制面对客户端公开的 `/api/v2` 契约（相对 `/internal/v1` 私有领域接口），桌面是调用方；桌面进程不对外提供业务 HTTP 服务，本机临时回环监听属原生宿主内部通道，不在本文定义范围。本文为客户端业务消费说明，按协议目录的「原目录条目展开」索引体例编写；各接口的逐项定义只作操作、路径与消费约束的导航，不是《03 - 接口与事件设计规范 V1.3》§3 所要求的对外协议详细设计正文。字段表、Schema、错误码及完整示例不在此重复创设，以[控制面 API 正式版 V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)、[任务中心 API](<../02-服务 API 分册/模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)等权威正文为准。

## 1. 统一消费入口与执行批次

| 操作 | 外部目标路径 | 权威责任 |
|---|---|---|
| previewTask | `POST /api/v2/task-drafts/preview` | 任务协调解析精确配置、权限、材料和预算，不创建任务、不预占 |
| startTask | `POST /api/v2/tasks` | 任务中心 原子受理，返回独立操作及任务标识 |
| getTaskOperation | `GET /api/v2/task-operations/{operation_id}` | 读原操作回执及归属任务，不启动执行 |
| getTask | `GET /api/v2/tasks/{task_id}` | 读任务当前快照及事件水位 |
| listTaskEvents / listTaskArtifacts | `GET /api/v2/tasks/{task_id}/events`、`GET /api/v2/tasks/{task_id}/artifacts` | 逐次验权的事件及成果索引 |
| issueArtifactTicket | `POST /api/v2/artifacts/{artifact_id}/access-tickets` | 制品域签发指定版本及动作票据，桌面直读制品域 |

- P0-BG：先验 `BACKGROUND + 单模型 + runtime_resources=[]`，无 MCP/Skill/插件。桌面只提交、查证、显示结果，不领取后台租约。Harness Worker 主动领取，身份绑定当前工作负载；桌面离开不自动扩大或改变其授权。
- P0-LOCAL：独立验收显式 `LOCAL`，由受管设备走现有 `/api/v2/tasks/{task_id}/claims` 及其续租、事件和结果接口，原生 Harness 执行。不能复用后台租约或通过证据。断线或权限不足不得自动改模式。
- 提交者、租户、环境、设备和项目范围由可信会话确定，客户端不自报员工身份；BFF 无任务状态、全局幂等表、模型代理或成果正文代理。

## 2. 公共和输入字段

所有业务 JSON 顶层为 `{code,message,data}`；成功 `0,success`，失败六位登记数字码、`data:null`。请求使用可信员工 Bearer、`X-Request-ID`、发送 JSON 时 `Content-Type: application/json`；写命令另必填 `Idempotency-Key`。所有读取和重放重新鉴权；身份失败 401 并按总纲返回 `WWW-Authenticate`，权限拒绝 403 或防枚举 404，权威不可用 503002。响应 `Cache-Control: no-store`；请求 ID 不是幂等键。

### 2.1 TaskInput（P0 仅 OPEN_TASK）

| 字段 | 类型 | 约束 |
|---|---|---|
| kind | OPEN_TASK | 明确开放式交办；其他任务类型按总协议 |
| instruction | string | 非空白，1–4096 字符 |
| project_ref | id，可省略 | 当前实际授权项目；不是授权来源 |
| material_refs | Ref[]，必填 | 每项 `{id,version_id,digest}`，最多 100 项；无材料 `[]` |
| execution_mode | LOCAL 或 BACKGROUND | 必填，显式选择，不自动降级 |
| runtime_config_ref | RuntimeConfigRef | `{id,version_id,digest}`，目录基础模型引用，精确封存版本 |
| runtime_resources | RuntimeResourceSelection[] | 必填，最多 100 项，明确选集；每项 `{kind,resource_ref,tool_keys}`；P0-BG 为 `[]` |

Ref 的 digest 使用 `sha256:` 加 64 位小写十六进制，ID 为不透明字符串，禁止由前缀判断身份和类别。以下示例中的 ID、摘要及报文均是结构示意，不作真实运行授权或 digest 计算证据。

**本机工作目录（客户端原生选择，不是公开业务字段）：** LOCAL 可指定获准本机目录，按桌面 UI-02、UI-03 与 §12.4 由原生宿主核验并锁定本地执行范围；没有显式目录时仅使用获准隔离临时工作区。目录选择不自动增加 `material_refs`，不上传目录或本机绝对路径，不改变 `TaskInput`。实际绑定和读写权限在 LOCAL 领取及执行前独立核验，无法确认不得启动；BACKGROUND 不使用本机路径，只接受现有授权材料引用并在服务端隔离执行。

## 3. 预览

`POST /api/v2/task-drafts/preview`，无 Path/Query；请求 Body `{input:TaskInput}`，续改另按总协议提供 continuation。无 Idempotency-Key 要求，不产生业务写入。

```json
{"input":{"kind":"OPEN_TASK","instruction":"整理非敏感的联调检查清单","material_refs":[],"execution_mode":"BACKGROUND","runtime_config_ref":{"id":"cfg_01","version_id":"v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},"runtime_resources":[]}}
```

200 的 `data` 为完整 TaskPreview：`input,input_digest,budget,allowed_execution_modes,missing_permissions,blocking_issues,expected_outputs,expires_at,preview_digest,continuation,effective_runtime_config_ref`，均按总协议返回；非续改 continuation 为 null，阻塞时合成引用可为 null。只有仍在确认窗口内、选定模式获准、预算可用、无阻塞且合成配置非空才能提交。预览不证明物理调用已获准，输入或配置变化重新预览。

## 4. 确认提交

`POST /api/v2/tasks`，无 Path/Query；Body 为 `{submission:{input:TaskInput,preview_digest}}`；同一业务意图及网络重放保持原环境、原输入、原幂等键。首次持久受理前复核原预览、确切配置、材料、资格、预算；P0-BG 须另取得 Identity 同一任务的来源登记回执。权威不能确认则拒绝受理，不发租约、不预占物理调用。

```http
POST /api/v2/tasks HTTP/1.1
Host: platform.example.invalid
Authorization: Bearer <employee-token>
Content-Type: application/json
Idempotency-Key: submit_01
X-Request-ID: req_01

{"submission":{"input":{"kind":"OPEN_TASK","instruction":"整理非敏感的联调检查清单","material_refs":[],"execution_mode":"BACKGROUND","runtime_config_ref":{"id":"cfg_01","version_id":"v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},"runtime_resources":[]},"preview_digest":"sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}}
```

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req_01
Location: /api/v2/task-operations/op_01

{"code":0,"message":"success","data":{"operation_id":"op_01","task_id":"task_01","status":"QUEUED"}}
```

`operation_id` 是独立持久受理操作 ID，`task_id` 是根任务 ID，二者不能等同或互相推导。`Location` 指向操作而非任务快照。治理私有回执使用 `/internal/v1/task-operations/op_01`；BFF 仅核对并改写为上述外部路径，禁止自造 ID 或接受任意 Location。202 不是任务开始、模型调用或交付成功。

### 4.1 超时与幂等

| 情况 | 客户端行为 |
|---|---|
| 收到可信且匹配的完整 202（含原 operation_id、task_id） | 保留两 ID 和 Location，直接按原 task_id 读取任务；任务暂不可读或受理状态仍需核对时，查原操作，不重复提交 |
| 响应未知，但已知原 operation_id | 查询原 Location／`GET /api/v2/task-operations/{operation_id}`；关联回执 task_id 再读任务 |
| 无 202，但非成功响应有已授权可见的 `X-Operation-ID` | 同上，失败体仍 `data:null`；不可换键 |
| 两个 ID 都未取得，确认仍在公布的幂等保留窗口 | 用原环境、原请求、原键重放 POST；权威重新验权后返回原 202、原 ID、原 Location，不重新评价已受理预览时效或再次派发 |
| 同键异参 | HTTP 409 / 409002；保留原命令查证 |
| 窗口未知/届满、原结果仍未知 | 不自动重放、不换键；原操作或具名人工查证，未决记录不淘汰 |
| 撤权、不可见或依赖故障 | 当前鉴权失败返回相应错误，不披露旧回执，不把故障解释为未受理 |

目标幂等保留基线至少 7 天且覆盖查证窗口；实际权威域公布并实测，客户端不把目标值当成已交付 TTL。400003 参数非法、409001 首次预览/配置冲突、429003/429004 额度不足及 503001/503002/503003 依赖故障依总协议区分，禁止盲重试。

## 5. 操作与任务分别读回

`GET /api/v2/task-operations/op_01` 无 Query/Body，按原操作及员工 ACL 读取，200 的 `data:TaskOperation` 形如：

```json
{"code":0,"message":"success","data":{"id":"op_01","task_id":"task_01","status":"RECONCILING","failure_code":null,"updated_at":"2026-12-21T08:10:00Z"}}
```

操作 ID 不接受 task_id 替代；异步 FAILED 的 `failure_code` 是业务事实，成功查询仍为 HTTP 200。RECONCILING 为未知待核对，禁止显示为成功或重新执行。

`GET /api/v2/tasks/task_01` 无 Query/Body，不使用 `?operation_id=...`。200 的 `data:Task` 必含 `id,kind,project_ref,status,stage,attempt_id,execution_mode,operation_id,material_refs,artifact_refs,snapshot_sequence,updated_at,allowed_actions,runtime_profile,runtime_config_ref`，按原 Schema 的可空及条件约束（OPEN_TASK 必须 MODEL 且锁定配置非空）。状态采用 `QUEUED/RUNNING/WAITING_APPROVAL/WAITING_EXTERNAL/RECOVERING/CANCEL_REQUESTED/RECONCILING/SUCCEEDED/FAILED/CANCELLED`。不得根据前端请求、HTTP 200、进度百分比或 SDK 停止请求推断终态；操作状态与当前任务状态独立。任务归属/尝试不匹配拒绝关联。

事件按单任务 sequence 升序。详情先读 `getTask`，从 `snapshot_sequence` 排他续读；有下一页时只传 `cursor`，不与 `after_sequence` 同传。末页用最后已应用序号续读，空页保留原下界，按 `event_id` 去重。正常进度不同时轮询整份详情、操作回执或成果；断档、游标失效、断线后水位无法确认或需要确认终态/成果可见性时重读权威快照。旧 attempt 事件和已切换作用域的迟到响应不得覆盖当前视图。

首页摘要和统一列表只消费现有列表响应，不逐行读取详情、事件或成果。`listTasks` 仅使用既有 `project_ref`、`status`、`kind`、`cursor`、`limit`；页内过滤不得伪装为全量筛选。概览中的 `artifact_refs` 仅作获准引用提示；打开成果区或发起实际 P0 读取时按 §6 核对确切版本，不为列表预签发票据。

## 6. 成果访问与 P0 验收

在授权任务的 `/artifacts` 取得确切版本引用后，用 `POST /api/v2/artifacts/{artifact_id}/access-tickets`（原签发幂等键）请求 `{version_id,digest,action:READ|DOWNLOAD}`；200 Ticket 为 `{url,expires_at,artifact}`。P0 试点票据有效期不超过 5 分钟，以权威 expires_at 为准；该 URL 只能是真实配置的制品域可信 HTTPS 入口，不接受任意转发或可脱离主体的对象存储直链，BFF 不代理字节。制品域须每次读、HEAD、Range、续传核验真实主体、环境、绑定版本/摘要、动作、期限及当前权限；撤权拒绝新读，已起流检测撤权后停止传输，不承诺追回已下载字节。有效同键恢复不延长 TTL，确证过期且仍有权才可用新键重新签发；未知不换键。具体部署入口、主体绑定及生产 TTL/SLA 须由制品域实装并验证，未完成不开放正式成果读取。

两个 P0 批次均需留存实际请求号、操作 ID、任务/attempt/claim/epoch、invocation/预占及真实回执、成果版本和摘要、权限撤销前后结果；不得记录凭据、原始票据或正文。P0-BG 首条必须真实 Worker/Harness 与受管模型执行，桌面读回实际成果；P0-LOCAL 另验本机原生 Harness。撤权、超时结果未知、重启同键不重建任务且不重复物理调用、票据过期及撤权后旧票据拒绝均为通过门槛。详见 任务中心 §7.3 逐跳表及本地部署手册 §6。

本细稿不承诺上述依赖已就绪。静态消费者校验、Mock、组件和本机启动检查均不是 E2E 验收；正式放行仍要求真实 Identity/治理/计量/SDK/成果依赖及受管网关排他出站。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。**本节为消费导航索引，字段、Schema、错误码及完整示例均不在此重复创设；权威正文见[大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)及对应模块附件。**下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `POST /api/v2/task-drafts/preview`

**接口概要**

- 方法：`POST`
- 路径：`/api/v2/task-drafts/preview`
- 原文归属：1. 统一消费入口与执行批次

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：previewTask
- 权威责任：任务协调解析精确配置、权限、材料和预算，不创建任务、不预占

**调用示例**

按 `openapi.control-v2-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v2/task-drafts/preview HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "input": {
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "instruction": "整理已授权的材料",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "execution_mode": "LOCAL",
    "runtime_config_ref": {
      "id": "runtime_config_001",
      "version_id": "runtime_config_v1",
      "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    },
    "runtime_resources": [
      {
        "kind": "MCP",
        "resource_ref": {
          "id": "res_orders",
          "version_id": "ver_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "tool_keys": [
          "orders.read"
        ]
      }
    ]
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
    "input": {
      "kind": "OPEN_TASK",
      "project_ref": "project_001",
      "instruction": "整理已授权的材料",
      "material_refs": [
        {
          "id": "material_001",
          "version_id": "material_v1",
          "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
        }
      ],
      "execution_mode": "LOCAL",
      "runtime_config_ref": {
        "id": "runtime_config_001",
        "version_id": "runtime_config_v1",
        "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      },
      "runtime_resources": [
        {
          "kind": "MCP",
          "resource_ref": {
            "id": "res_orders",
            "version_id": "ver_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "tool_keys": [
            "orders.read"
          ]
        }
      ]
    },
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "budget": {
      "status": "AVAILABLE",
      "estimated_units": "10",
      "unit": "TOKEN"
    },
    "allowed_execution_modes": [
      "LOCAL"
    ],
    "missing_permissions": [],
    "blocking_issues": [],
    "expected_outputs": [
      "摘要"
    ],
    "expires_at": "2026-12-20T04:10:00Z",
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "continuation": null,
    "effective_runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  }
}
```

### `POST /api/v2/tasks`

**接口概要**

- 方法：`POST`
- 路径：`/api/v2/tasks`
- 原文归属：1. 统一消费入口与执行批次

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：startTask
- 权威责任：任务中心 原子受理，返回独立操作及任务标识

**调用示例**

按 `openapi.control-v2-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v2/tasks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "submission": {
    "input": {
      "kind": "OPEN_TASK",
      "project_ref": "project_001",
      "instruction": "整理已授权的材料",
      "material_refs": [
        {
          "id": "material_001",
          "version_id": "material_v1",
          "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
        }
      ],
      "execution_mode": "LOCAL",
      "runtime_config_ref": {
        "id": "runtime_config_001",
        "version_id": "runtime_config_v1",
        "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      },
      "runtime_resources": [
        {
          "kind": "MCP",
          "resource_ref": {
            "id": "res_orders",
            "version_id": "ver_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "tool_keys": [
            "orders.read"
          ]
        }
      ]
    },
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "QUEUED",
    "task_id": "task_001"
  }
}
```

### `GET /api/v2/task-operations/{operation_id}`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/task-operations/{operation_id}`
- 原文归属：1. 统一消费入口与执行批次

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：getTaskOperation
- 权威责任：读原操作回执及归属任务，不启动执行

**调用示例**

复用同方法、同路径接口在《大树控制面 API 协议-正式版-V1.0.10》中的固定示例；本分册的身份与阶段约束仍适用。

```http
GET /api/v2/task-operations/operation_id_001 HTTP/1.1
Authorization: Bearer <example_access_token>

HTTP/1.1 200
X-Request-ID: req_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"id":"operation_id_001","task_id":"task_001","status":"QUEUED","failure_code":null,"updated_at":"2026-12-19T12:00:00Z"}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

### `GET /api/v2/tasks/{task_id}`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/tasks/{task_id}`
- 原文归属：1. 统一消费入口与执行批次

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：getTask
- 权威责任：读任务当前快照及事件水位

**调用示例**

复用同方法、同路径接口在《大树控制面 API 协议-正式版-V1.0.10》中的固定示例；本分册的身份与阶段约束仍适用。

```http
GET /api/v2/tasks/task_id_001 HTTP/1.1
Authorization: Bearer <example_access_token>

HTTP/1.1 200
X-Request-ID: req_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"id":"task_id_001","kind":"OPEN_TASK","project_ref":null,"status":"QUEUED","stage":"示例名称","attempt_id":null,"execution_mode":"LOCAL","operation_id":"operation_001","material_refs":[{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}],"artifact_refs":[],"snapshot_sequence":1,"updated_at":"2026-12-19T12:00:00Z","allowed_actions":["allowed_actions_001"],"runtime_profile":"MODEL","runtime_config_ref":{"id":"runtime_config_001","version_id":"runtime_config_v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"}}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

### `GET /api/v2/tasks/{task_id}/events`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/tasks/{task_id}/events`
- 原文归属：1. 统一消费入口与执行批次

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：listTaskEvents
- 权威责任：逐次验权的事件及成果索引

**调用示例**

复用同方法、同路径接口在《大树控制面 API 协议-正式版-V1.0.10》中的固定示例；本分册的身份与阶段约束仍适用。

```http
GET /api/v2/tasks/task_id_001/events?limit=50 HTTP/1.1
Authorization: Bearer <example_access_token>

HTTP/1.1 200
X-Request-ID: req_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"items":[{"event_id":"event_001","sequence":1,"task_id":"task_001","attempt_id":"attempt_001","type":"STARTED","occurred_at":"2026-12-19T12:00:00Z","summary":"示例说明","artifact_ref":null}],"next_cursor":null}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

### `GET /api/v2/tasks/{task_id}/artifacts`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/tasks/{task_id}/artifacts`
- 原文归属：1. 统一消费入口与执行批次

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：listTaskArtifacts
- 权威责任：逐次验权的事件及成果索引

**调用示例**

复用同方法、同路径接口在《大树控制面 API 协议-正式版-V1.0.10》中的固定示例；本分册的身份与阶段约束仍适用。

```http
GET /api/v2/tasks/task_id_001/artifacts?limit=50 HTTP/1.1
Authorization: Bearer <example_access_token>

HTTP/1.1 200
X-Request-ID: req_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"items":[{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","media_type":"示例名称","size_bytes":1}],"next_cursor":null}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

### `POST /api/v2/artifacts/{artifact_id}/access-tickets`

**接口概要**

- 方法：`POST`
- 路径：`/api/v2/artifacts/{artifact_id}/access-tickets`
- 原文归属：1. 统一消费入口与执行批次

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树控制面 API 协议-正式版-V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：issueArtifactTicket
- 权威责任：制品域签发指定版本及动作票据，桌面直读制品域

**调用示例**

复用同方法、同路径接口在《大树控制面 API 协议-正式版-V1.0.10》中的固定示例；本分册的身份与阶段约束仍适用。

```http
POST /api/v2/artifacts/artifact_id_001/access-tickets HTTP/1.1
Authorization: Bearer <example_access_token>
Content-Type: application/json
Idempotency-Key: demo-command-000001

{"version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","action":"READ"}

HTTP/1.1 200
X-Request-ID: req_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"url":"https://example.invalid/approved","expires_at":"2026-12-19T12:00:00Z","artifact":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}}

HTTP/1.1 409
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":409002,"message":"同一幂等键对应的请求内容不一致","data":null}
```
