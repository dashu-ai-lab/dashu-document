# 大树任务协调模块 API 接口详细设计 V1.0（评审稿）

> **2026-12-25 研发范围调整：** `startIndexRun` 及集中 `index-runs` 的既有契约仅供兼容/延期评估，不作为首期实施或验收要求；不静默改变协议语义，退出或兼容另行冻结。实际代码检索在获准桌面/Worker 工作区按需进行。

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 任务中心 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树任务中心 API 接口详细设计-正式版-V1.0.md>)为准。

> 目标服务：`dashu-task`。从原 V1.2 综合契约迁出；逻辑领域归属已定，接口冻结、部署及真实联调尚未完成。原节号保留，跨章引用按[公共约定与索引](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)定位。

**物理部署归属（收敛定案）：** 任务中心 `dashu-task`（含计划调度）。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

任务中心持有根任务、尝试、领取、工作流实例/协调状态、运行配置快照及交互会话围栏。任务授权是内部决策模块，读取统一权限、资源、发布、计量等事实，不拥有通用授权表。`workflow-runtime-authorizations` 由任务中心提供组合执行判定，各阶段依原线规；真正对象权限由统一权限服务判定，节点证明由 Engine 持有。调试输入归任务中心。

**适用优先级：** 技术主方案与总体方案 V3.5 图 2B 优先；公开协议和私有契约须一致且符合方案。历史实现与旧协议不用于决定目标行为。未收入 OpenAPI 的候选仍待冻结。公共 HTTP、错误、受众及迁移门禁见[公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)。

## 4. 任务协调

**版本与验收说明：** 本文 §4.1–4.11 为目标评审正文，旧报文仅在版本历史追溯，不是目标依据。控制面 V1.0.10 与目标私有 OpenAPI 统一字段、成功状态及错误；存在未定规则时按主分册待决矩阵关闭。§4.8–4.11 是独立 P0-LOCAL 验收；首条 P0-BG 使用 §4.12 Worker 主动领取协议，显式 `BACKGROUND`、单模型、无 MCP；两个批次不共享租约，不自动切换。

治理层 `task-coordinator`。优先适配既有任务中心，不重做持久调度；自身只管理根任务、版本化实例、恢复和成果引用。总体方案 V3.5 图 2B：身份准入、受理、调度、查询是独立交互。

### SEQ-01 范围与逐跳接口清单

**本章当前修订范围：** SEQ-01 自然语言交办 → 本机执行 → 成果访问，供评审，不代表已实现、已联调或已完成 OpenAPI。SEQ-02 按单环节审批评审：任一有权审批人同意即通过；流程实例创建/查询、材料确认、派发核对的接口契约留待下一批；4.3–4.6 沿用原评审条目。桌面对外仍用[开放式任务三接口](https://www.workbuddy.cn/space/d/1123eTsse8SQ0nUe1hiE1t)的逻辑路径，不在本章原地改写对外协议、旧 Mock 或旧版响应；新字段及执行路由的对外映射另作兼容评审。

| 步骤 | 直接调用方 → 被调用方 | 请求或责任 | 回执与失败边界 |
|---|---|---|---|
| 预览 | 桌面面板 → 控制面 API | 保留 `POST /api/v2/task-drafts/preview` | 面板展示预览，用户确认前不建单。 |
| 领域预览 | 控制面 API → 任务协调 | 新增 4.7 `POST /internal/v1/task-drafts/preview` | 任务协调返候选方式、材料和授权工具给 BFF，再由 BFF 映射给面板。 |
| 确认与准入 | 桌面面板 → 控制面 API → 任务协调（两次独立 HTTP 调用） | 外部 `POST /api/v2/tasks` 不改路径；修订领域 4.1 `POST /internal/v1/tasks` | BFF 只映射员工上下文和输入。领域受理成功沿原路返回 `202`，不是执行成功。 |
| 权限与预算 | 任务协调 → 权限服务；任务协调 → 计量域 | 分别检查入口、材料、所选 MCP 和任务预算准入 | 仅当权威依赖同意才受理；预算准入不等于按物理调用预占。本章不新增计量 API，正式准入契约是联调前置。 |
| 本机领取 | 面板 → 控制面 API；控制面 API → 任务协调 | 专项方案的面板领取入口映射至领域 4.8 | 任务协调确认领取并返回引导引用；设备由 Identity 独立核验签发执行委托，未确认不可开工。 |
| 执行与工具 | 面板 → 本机 Harness；Harness → 受管 MCP 入口；入口 → 企业系统 | 面板按当前租约启动 Harness；只装配本任务选中的已授权版本 | BFF 不转发模型正文，不做 MCP 代理；受管入口逐次核验当前执行租约（任务、设备、`claim_id`、`epoch` 与有效期）、所选工具版本的当前权限及计量要求；租约失效或无法验证时不发起新的工具调用。 |
| 续租与上报 | 面板 → 控制面 API；控制面 API → 任务协调 | 领域 4.9 续租、4.10 启动与进度、4.11 结果；桌面对外映射单独评审 | 当前纪元结果先由任务协调确认，再由 BFF 返回给面板；旧执行端不得更新状态。 |
| 状态与成果 | 面板 → 控制面 API；控制面 API → 任务协调/成果服务（按动作选择） | 状态继续 `GET /api/v2/tasks/{tid}` 对应领域 4.2；按既有成果接口申请短期访问票据 | 审核引用及可见性；成果内容由面板凭票据向成果服务读取，不复制到治理后端。 |

### SEQ-01 状态、身份与查证规则

- **状态归属：** 提交命令 `202 data.status=QUEUED` 是原受理回执；读取 `200 data.status` 是任务权威状态；不返回旧 state。`QUEUED` 发出有效租约仍未开始；接纳 `STARTED` 后为 `RUNNING`。过期时进入 `RECONCILING` 并立即禁用该纪元；没有可靠停止或未执行证明，不重新领取。`RECONCILING` 可承载专项时序里的恢复核对，首批不新增对外状态枚举。
- **可信范围与纪元：** 写前依本次凭据重验租户、环境、服务调用方、员工、项目及设备；任务根、领取 ID 和纪元三者强绑定，使用服务端时间检查。租约类动作和新纪元授予用原子比较更新；到期或撤权使旧纪元不能续租、上报或被受管入口接受。只有确认旧尝试可安全重试且重新获准才发新纪元。`LOCAL` 不会因断线或不可用自动改成 `BACKGROUND`。
- **工具选择：** 预览只列可选项；确认时由调用方选定 `execution_mode` 及 MCP 版本引用，服务仅验证并保存精确选择，不代选、不把新版本静默换入。没有显式选择时工具列表为 `[]`。租约只允许装配已选且仍生效的工具；所选工具失权或失效则拒绝激活/续租，受管入口还须按调用再次验权。预览后的准入失败不派发，也不创建物理调用预占。
- **幂等与查证：** 写命令以租户、环境、可信客户端、委托员工、具体动作及目标路径为域，租约类另绑定可信设备。哈希经规范化的原输入，包括执行模式、工具版本、纪元及事件序号；同键异参 `409002`。提交查证：可信完整 `202 TaskAccepted` 可直接按原 `task_id` 读任务；受理未知时，有获权的原 `operation_id` 则查原操作，`Location` 仅定位、不授予读权；否则仅在可信重放窗口内按原范围、原报文和原键查证 §4.1。窗口未知或届满则保留待核对，不换键、不重新受理。领取/续租超时：可在同设备按原请求查证；只有仍有效且重新验权才允许重发可执行授权，不以旧回执延长时间；过期、撤权或被替代后拒绝，先查 4.2 再走恢复。事件和结果用原键恢复原接纳回执；若当前纪元已失效，不能把未接纳的旧写补进新尝试，历史成功回执也不授予执行权。事件超时未查明时不跳到下一序号。
- **联调待冻结：** 租约时长、续租间隔、幂等保留窗口和接口超时暂不定生产数值；均由服务端策略统一，示例时间不是默认值。幂等窗口需覆盖客户端重试及下游追账窗口，已过窗口不能把未知写视为未执行。预算准入适配、成果读回、身份签发与受管 MCP 撤权须用真实依赖联调，不在 BFF 新建领域表；按总体 §14.2 先验 P0-BG，再独立验 P0-LOCAL；共享只读 MCP 属于后续 P1-MCP。

### 类型与字段约定

目标依据为总体 V3.5 图 2B、任务中心正式方案 V1.0 与控制面 V1.0.10；原 OPEN、state、裸材料 ID、mcp_refs 等旧线值不属于目标协议。完整字段约束、固定请求及响应示例见本宿主 `openapi.task-coordination-v1-review.yaml`；以下各节唯一规定业务条件及跨域行为，不再复制旧字段表。`Ref={id,version_id,digest}`，任务、尝试、操作、领取及 Engine run ID 独立。`Task.status` 采用正式十状态枚举；`TaskOperation.status` 是操作状态，不推导任务终态。

### 4.0 任务读取：现有入口与分页约定

以下入口已在任务域实现，并已列入 `openapi.task-coordination-v1-review.yaml`。调用方为控制面服务及可信员工上下文，沿用既有成功封装；不透传桌面令牌。路由注册不等于生产装配完成，尤其不能以只读部署代替成果授权或真实任务执行验证。

| 入口 | 查询与返回 | 当前行为 / 验收要点 |
|---|---|---|
| `GET /internal/v1/tasks` | `project_ref`、`status`、`kind`、`cursor`、`limit` 均可选；`limit` 默认 50、范围 1–100。返回 `200 data:{items,next_cursor}` | 按权威任务 ID 稳定续页；游标绑定租户、环境、通道、员工、设备、筛选及页大小。页内先验证当前可见性和筛选，撤权后不继续暴露记录。列表游标失效或上下文不符按无效请求处理。只读部署的列表不证明具备成果访问权。 |
| `GET /internal/v1/tasks/{task_id}/events` | `after_sequence` 与 `cursor` 二选一或均省略（从 0 开始）；`limit` 默认 50、范围 1–100。返回 `200 data:{items,next_cursor}` | 先验 `task.read` 和 `task.event.read`，再在首次读取时固定 `snapshot_sequence` 水位；事件按任务级 `sequence` 递增。续页不混入之后写入的事件。游标失效、绑定不符或起点高于水位按冲突处理；重新读取任务快照再续读，不把冲突解释为空页。 |

两条读接口均拒绝未知、重复或空查询参数；权限或必要下游不可判定不返回成功空页。`next_cursor:null` 表示本次查询无后续页。任务来源、执行引擎和关联资源/计划筛选是后续字段增量，不接受客户端自报的触发来源，不在 BFF 分页后补筛，不另建任务 ID。操作查证 `GET /internal/v1/task-operations/{operation_id}` 和领取查证 `GET /internal/v1/tasks/{task_id}/claims/{claim_id}` 亦已有评审 OpenAPI；沿用各自对象 ID、范围及授权，不能用根任务 ID 代替操作 ID。

### 4.1 根任务创建并受理：`POST /internal/v1/tasks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | BACKGROUND 员工分支必填；使用 Identity 成对签发的受众限定提交凭据。其他分支仍须验证可信员工上下文，不因头可选而允许服务身份代办。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `submission` | Body | `TaskSubmit` | 是 | 确认客户端原样提交预览返回的规范化输入；服务端重新计算并比对摘要。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

调用方为 BFF + 已验证员工及设备上下文；

写入必填原 `Idempotency-Key`。

普通交办请求 `{submission:{input:TaskInput,preview_digest:digest}}`；

TaskInput 见 §4.7，REQUIREMENT 必须关联项目。

首次受理须核对原预览、当前材料、发布版本、执行位置、预算及可信来源登记，持久保存根任务、尝试、操作、原键和审计意图后才返回 `202 data:TaskAccepted={task_id,operation_id,status}`；

Location 指向 `/internal/v1/task-operations/{operation_id}`。

不预占实际调用、不授予领取、不转换执行位置。

同键已受理先验当前读权，再返回原回执，不重验原预览时效；

异参 409002，原预览失效 409001，撤权 403001/404001，依赖未知失败关闭。

按原键及原操作查证。

标准流程对外仅由 workflow-instances 创建，组内复用协调受理用例；

§5.0.1 要求的 WORKFLOW 内部受理分支须联合冻结，现有普通 TaskSubmit 不接受 WORKFLOW，不能冒用员工预览或添加第二个独立 HTTP 写入口。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks HTTP/1.1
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
Location: /internal/v1/task-operations/operation_001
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

### 4.2 查询根任务与可见成果引用：`GET /internal/v1/tasks/{task_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

BFF 代员工读取 `200 data:Task`；

字段采用公开 Task（含 id、kind、status、stage、attempt_id、operation_id、runtime_profile、runtime_config_ref、snapshot_sequence 等）。

不接收 operation_id 查询参数；

受理操作独立通过 `GET /internal/v1/task-operations/{operation_id}` 查询。

快照仅返回获准引用，成果列表和字节由成果服务独占。

FAILED/RECONCILING 仍可正常返回 HTTP 200。

撤权、不可见及依赖故障不得伪装成空数据。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/task_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "id": "task_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "QUEUED",
    "stage": "示例名称",
    "attempt_id": "attempt_001",
    "execution_mode": "LOCAL",
    "operation_id": "operation_001",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [],
    "snapshot_sequence": 1,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  }
}
```

### 4.3 请求业务取消：`POST /internal/v1/tasks/{task_id}/cancellations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/cancellations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

成功 `200 data:Task`，无新 Location。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

请求 `{reason:text}`，BFF 代员工、原幂等键；

同步持久记录取消意图，可返回 CANCEL_REQUESTED、RECONCILING 或已确认终态，不等于实际停止。

按主方案 §4.3 核验执行分支：仅能证明未授予资格且无在途派发时直接确认取消；

Harness 核对 attempt/claim/epoch，工作流按原派发键及绑定 run_id 核对。

禁止新副作用、未知不换键、取消不得覆盖已确认终态；

执行位释放与计量结清独立。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_id_001/cancellations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "reason": "示例说明"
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
    "id": "task_id_001",
    "kind": "OPEN_TASK",
    "project_ref": null,
    "status": "RECONCILING",
    "stage": "CANCEL_REQUESTED",
    "attempt_id": null,
    "execution_mode": "LOCAL",
    "operation_id": "operation_001",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "artifact_refs": [],
    "snapshot_sequence": 1,
    "updated_at": "2026-12-19T12:00:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "runtime_config_001",
      "version_id": "runtime_config_v1",
      "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    }
  }
}
```

### 4.4 基于原成果发起续改：`POST /internal/v1/tasks/{task_id}/continuations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/continuations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `artifact_refs` | Body | array<`Ref`> | 是 | maxItems=100 |
| `submission` | Body | `TaskSubmit` | 是 | 确认客户端原样提交预览返回的规范化输入；服务端重新计算并比对摘要。 |

**响应约定**

成功 `202 data:TaskAccepted`，Location 指向受理操作。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

请求 `{artifact_refs:Ref[],submission:TaskSubmit}`，BFF 代员工、原幂等键；

先按 §4.7 指定父任务及确切成果版本预览，再原样确认；

重新验权和锁定配置，禁止旧结果、迟到审批或未知副作用绕过门禁。

续改必须保留父任务及历史操作/尝试；

普通成果续改拟新建根任务，执行重试沿用原根；首次受理原子绑定父任务、原成果 Ref、新根、首个尝试及操作。见主分册待决矩阵与控制面 §3.9，未冻结前不承诺该分支可执行。

**D3 只读查证（待联签，不修改本节正式请求表）：** 对应控制面 13 `POST /api/v2/tasks/{task_id}/continuations` 的显式自动查证。任务中心必须在确认独立查证模式后，按原可信域、父任务、原键和原报文查权威记录，重新验当前命令查证权和整份原回执的可披露性，查证不消耗原预览。记录未命中、在途未知或档位不支持时，不得落入本接口普通首提处理，不得通过旧版本适配进行写式恢复。仅权威已持久受理且全部获准时返回原 202 与原操作定位，不从当前任务状态生成回执。权威查询不能给出可靠当次未命中时保留未知；可靠未命中也不授权桌面换键。参见[控制面交接契约联合评审稿 §6.3](<../../../01-平台权威契约/大树控制面 API 交接契约修订（联合评审稿）.md>)。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/continuations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "artifact_refs": [
    {
      "id": "material_001",
      "version_id": "material_v1",
      "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
    }
  ],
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
Location: /internal/v1/task-operations/operation_001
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

### 4.5 退回后提交新材料版本：`POST /internal/v1/workflow-instances/{workflow_instance_id}/resubmissions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-instances/{workflow_instance_id}/resubmissions`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_instance_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `returned_approval_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `material_refs` | Body | array<`Ref`> | 是 | maxItems=100 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |
| `submission_digest` | Body | string | 是 | — |

**响应约定**

成功 `200 data:ReviewConfirmation={current_approval}`，不返回新任务 Location。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

请求 `{returned_approval_id,material_refs:Ref[],reason,submission_digest}`，BFF 代员工、原幂等键及 If-Match；

确认旧审批及待办已关闭，锁新材料版本及策略，建立唯一新审批；

未知不返回空审批，不开放新办理；

迟到旧决定不能放行。

条件冲突 412001；

原键异参 409002；

其他按公共约定。

审批权威产生决定，任务中心仅协调一次续办，见主方案 §4.4。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-instances/ref_001/resubmissions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "returned_approval_id": "returned_approval_001",
  "material_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ],
  "reason": "示例说明",
  "submission_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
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
    "current_approval": {
      "approval_id": "approval_001",
      "resource_id": "resource_001",
      "material_version_id": "material_version_001",
      "policy_version_ref": "policy_version_ref_001",
      "status": "PENDING"
    }
  }
}
```

### 4.6 获取可发起模板：`GET /internal/v1/workflow-templates`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-templates`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `available` | Query | boolean | 否 | — |
| `q` | Query | string | 否 | minLength=1；maxLength=256 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

BFF 代员工；

可选 project_ref、available、q、cursor、limit（1–100，默认50）；

返回 `200 data:TemplateList`，每页验权，模板引用锁定 id/version_id/digest。

`GET /workflow-templates/{template_id}/versions/{version_id}` 读获准确切版本，`POST /workflow-templates/recommendations` 只读推荐，不建任务或授权。

发布及定义由相应权威提供，不另建模板版本权威。

私有路径均含 `/internal/v1` 前缀。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-templates HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "items": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "name": "示例名称",
        "description": "示例说明"
      }
    ],
    "next_cursor": null
  }
}
```

### 4.7 任务草稿预览（SEQ-01）：`POST /internal/v1/task-drafts/preview`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/task-drafts/preview`

**请求 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | `Bearer <短期服务凭据>` | 是／不可空 | 无 | 面向任务协调的 BFF 服务凭据；不得转发桌面会话令牌。 |
| X-Task-Delegation | 签名短期委托 | 代理员工／设备时必填 | BFF 受信代办 | 本接口为员工代办场景，由可信员工及设备会话派生；验证独立受众和委托链，正文不接受自报设备或身份。 |
| X-Request-ID | string（1–128） | 否／不可空 | 由入口生成 | 按公共约定回传；不是任务、租约或幂等凭据。 |
| traceparent | string | 否／不可空 | 可信上游 | 仅合法可信上下文接续；tracestate 与可信 traceparent 同用，均非授权依据。 |
| tracestate | string | 否／不可空 | 可信上游 | 仅合法可信上下文接续；tracestate 与可信 traceparent 同用，均非授权依据。 |
| Content-Type | application/json | 是／不可空 | 无 | 严格解析 JSON；拒绝未知字段和未允许的 null。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Path | — | — | 无。 |
| — | Query | — | — | 无。 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| input | Body | TaskInput | 是／不可空 | 完整显式选择，不接受旧顶层 `instruction` 等简化字段。 默认值或来源：无 |
| input.kind | Body | OPEN_TASK / REQUIREMENT | 是／不可空 | 内部线值也是 OPEN_TASK（不是 OPEN）。 默认值或来源：无 |
| input.project_ref | Body | id | `REQUIREMENT` 必填；`OPEN_TASK` 可选；不可空 | 仅允许缩小可信范围。 默认值或来源：仅 `OPEN_TASK` 可省略 |
| input.instruction | Body | string（1–4096 字符） | 是／不可空 | 员工指令，不得为空白。 默认值或来源：无 |
| input.material_refs | Body | Ref[]（最多 100） | 是／不可空 | 精确材料版本引用，允许显式 `[]`，逐项验权。 默认值或来源：无 |
| input.execution_mode | Body | LOCAL / BACKGROUND | 是／不可空 | 显式选择，不自动切换。 默认值或来源：无 |
| input.runtime_config_ref | Body | RuntimeConfigRef | 是／不可空 | 授权目录的基础模型配置，服务端解析；不是合成配置或凭据。 默认值或来源：无 |
| input.runtime_resources | Body | RuntimeResourceSelection[]（最多 100） | 是／不可空 | 显式选集，空数组表示不选，禁止静默装配；同资源 ID 不重复。 默认值或来源：无 |
| input.runtime_resources[].kind | Body | SKILL / MCP / PLUGIN | 是／不可空 | 精确类型。 默认值或来源：无 |
| input.runtime_resources[].resource_ref | Body | Ref | 是／不可空 | 精确资源版本及摘要。 默认值或来源：无 |
| input.runtime_resources[].tool_keys | Body | id[]（最多 100，唯一项） | 是／不可空 | MCP 至少一项；Skill、插件必须为 `[]`；依赖不能扩大工具权限。 默认值或来源：无 |
| continuation | Body | ContinuationContext | 否／不可空 | 目标续改上下文，当前 Go 接入缺口如上。 默认值或来源：不提供 |
| continuation.parent_task_id | Body | id | 是／不可空（适用时） | 父任务。 默认值或来源：无 |
| continuation.artifact_refs | Body | Ref[]（最多 100） | 是／不可空（适用时） | 锁定续改的确切成果版本，首次提交须完全匹配。 默认值或来源：无 |

`Ref` 与 `RuntimeConfigRef` 均为严格对象 `{id,version_id,digest}`，三字段均必填且非 null。

ID 长度 1–128、匹配 `^[A-Za-z0-9_.:-]+$`；

摘要匹配 `^sha256:[a-f0-9]{64}$`。

选集及工具键由任务域规范化排序，不能以 `latest`、名称或未批准替换版本。

**响应约定**

**响应 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128） | 是／不可空 | 入口确定 | 追踪标识。 |
| Content-Type | application/json | 是／不可空 | 无 | 成功和失败的统一 JSON 信封。 |
| Cache-Control | no-store | 是／不可空 | 固定 | 不得缓存身份相关结果、租约或执行委托。 |

**响应正文：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | int | 是／不可空 | 0 | 成功固定为 0。 |
| message | string | 是／不可空 | success | 固定成功文案，不用于逻辑判断。 |
| data | object | 是／不可空 | 服务端 | 本次结果。 |
| data.input | TaskInput | 是／不可空 | 服务端 | 规范化确认输入，客户端应原样用于确认；不返回材料正文。 |
| data.input_digest | sha256 摘要 | 是／不可空 | 服务端 | 规范化输入摘要。 |
| data.budget | Budget | 是／不可空 | 服务端 | 当前预算预检，不是已预占事实。 |
| data.budget.status | AVAILABLE / INSUFFICIENT / UNKNOWN | 是／不可空 | 服务端 | INSUFFICIENT 或 UNKNOWN 不能受理。 |
| data.budget.estimated_units | 十进制非负数字字符串 | 是／不可空 | 服务端 | 按当前费率与执行上限估算；不使用浮点数。 |
| data.budget.unit | string（1–256 字符） | 是／不可空 | 服务端 | 计量单位。 |
| data.allowed_execution_modes | LOCAL / BACKGROUND 数组（最多 2，唯一项） | 是／不可空 | 服务端 | 当前获准执行方式；所选方式不获准或存在阻塞时当前实现清空。P0-BG 优先，LOCAL 另验，不表示真实执行已验收。 |
| data.missing_permissions | id[]（最多 100） | 是／不可空 | [] | 缺失权限，须解决后重新预览。 |
| data.blocking_issues | TaskPreviewIssue[]（最多 100） | 是／不可空 | [] | 结构化阻塞项。 |
| data.blocking_issues[].kind | MISSING_MATERIAL / AMBIGUOUS_INTENT / UNSUPPORTED_OUTPUT | 是／不可空 | 服务端 | 按枚举处理。 |
| data.blocking_issues[].message | string（1–4096 字符） | 是／不可空 | 服务端 | 仅展示，不作为程序判定。 |
| data.blocking_issues[].choices | string[]（最多 100，单项 1–256 字符） | 是／不可空 | [] | 可修正候选，用户选择后重预览。 |
| data.expected_outputs | string[]（最多 100，单项 1–256 字符） | 是／不可空 | 服务端 | 预期输出，不是成果承诺。 |
| data.expires_at | RFC 3339 日期时间 | 是／不可空 | 服务端 | 原确认截止，提交前不得由客户端刷新。 |
| data.preview_digest | sha256 摘要 | 是／不可空 | 服务端 | 确认摘要，绑定可信范围、输入、原期限与合成配置等完整预览。 |
| data.continuation | ContinuationContext / null | 是／可空 | 服务端 | 续改上下文；普通新建为 null。 |
| data.effective_runtime_config_ref | RuntimeConfigRef / null | 是／可空 | 服务端 | 已核验且允许提交时为精确合成引用；阻塞时为 null，不得提交。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正 JSON 或字段类型 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或头 |
| 400 | `400003` | 请求参数不合法 | 修正枚举、值域或字段组合 |
| 401 | `401001` | 未提供有效凭据 | 获取有效凭据，不用正文补报身份 |
| 401 | `401002` | 凭据已过期 | 刷新凭据后重新鉴权 |
| 403 | `403001` | 当前主体无操作权限 | 核对设备、任务、项目或工具权限；不盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用，不能据此推断隐藏对象是否存在 |
| 409 | `409001` | 当前业务状态或确认输入不允许操作 | 核对当前配置与条件后重新预览 |
| 429 | `429002` | 请求频率超限 | 退避；若有 Retry-After 则遵循 |
| 500 | `500001` / `500002` | 服务内部异常／托管配置错误 | 按请求 ID 追查 |
| 502 | `502001` | 上游响应不符合契约 | 阻断，核对上游契约 |
| 503 | `503002` | 身份、权限或当前不支持的续改依赖不可用 | 阻断；依赖恢复后重验 |
| 503 | `503003` / `503004` | 必需依赖不可用／容量耗尽 | 阻断或退避，不降级 |
| 504 | `504001` | 等待上游超时 | 依赖恢复后重新预览 |

错误使用同一信封，`data:null`；

按上表保留实际 HTTP 状态。

表列 OpenAPI 目标错误集合，实际实现按已接入依赖和现有错误映射返回，不宣称所有能力可用；

可说明的业务阻塞也可返回 HTTP 200 的预览，但禁止据此提交。

**典型错误响应**：

```http
HTTP/1.1 503 Service Unavailable
Content-Type: application/json
X-Request-ID: req_seq01
Cache-Control: no-store

{"code":503002,"message":"授权服务不可用","data":null}
```

**执行上限来源（业务试点）：** 在运行权威主库依次应用 `schema/008_execution_bounds.sql`、`schema/009_execution_bounds_publication.sql`；

启动装配通过独立只读句柄读取 `execution_caps.attestations`，运行账号只授予 schema `USAGE` 与表 `SELECT`，禁止授予发布函数执行权或发布世代写权限。

确认由能实际限制物理调用的运行组件发布并续期，每次最多 2 分钟，不能由任务提交方、费率发布方或 任务中心 读角色自报；

尚无续期组件时不得用长期记录或测试数据代替。

按租户、环境、通道和规范化的精确配置查找确认，配置包含资源版本、绑定代次、所选工具及 Harness 计划等，但不替代员工授权。

确认须覆盖全部绑定，模型须明确调用次数与单次输入/输出 token 上限；

MCP 仅含已选工具，各自给出次数上限。

未找到、已撤销、过期、范围错配或主库不可用时拒绝估价和新调用前的预算计算；

不回退到基础配置或默认值。

调用前预算计算用可信运行组件对最终请求测得的输入和设置的输出上限，预占及放行仍须经过计量；

这项适配不等于已经接通模型网关或实测物理调用。

**运行权威发布协议（数据库内部，不新增公开 API）：** 迁移 009 先撤销已有未受发布世代约束的确认。

运行权威管理员在 `publication_heads` 中为每个租户、环境、通道、精确配置摘要预置唯一专用发布登录角色，初始世代为 0。

发布者没有确认表及世代表的直接写权；

仅授予 schema `USAGE` 及下列函数 `EXECUTE`，函数所有者使用独立不可登录角色，固定搜索路径，基于数据库真实登录身份校验范围。

| 权威操作 | 输入及并发约束 | 结果 |
| --- | --- | --- |
| `publication_state` | 精确配置范围 | 读取当前发布世代、阻断状态；读回不是放行许可 |
| `publish_bounds` | 精确范围、原世代、实际能力重新核验时刻、完整资源上限 | 锁定世代行后比较版本及阻断状态；观察须在数据库时间前 10 秒内、晚于既有确认且不早于配置授权时刻；有效期为观察后 2 分钟，成功世代加 1 |
| `revoke_bounds` | 精确范围，不依赖旧世代 | 同一行锁内持久阻断并撤销确认，首次发布前也可阻断；重复撤销读回同一世代 |

发布和撤销在同一权威数据库事务中排序。

撤销后普通续期不能复活确认；

恢复由管理员核验真实能力及发布者，在同一事务解除阻断、递增世代并更新 `observations_after` 为数据库当前时间，不得删除重建世代。

只有新的实际观察才可重新发布；

提交结果未知时只查证世代并重新观察，不能拿重放回执推断出站许可。

运行权威必须另行完成配置解析及实际限额执行，数据库不会证明网关具有相应能力。

网关候选组件已接入 PostgreSQL 权威发布、周期续期、停止撤销及逐次本地输入/输出上限门禁。

`CapabilityProfile` 必须由真实配置解析方提供 `ExecutionBoundsProfileKey` 对应精确配置，锁定 tokenizer 与供应商协议摘要。

`RuntimeInspector` 每轮须返回实际单模型完整绑定、可信分词、供应商输出封顶、真实任务级计量次数及排他网关路径的观察证据；

不能以配置存在或测试数据替代。

生产构造 `NewGateway` 强制要求 `Capability`，无确认时拒绝。

运行组件从发布主库取观察起点，再执行实际观察，8 秒内可靠提交原世代比较；

每 30 秒续期，截止为观察后 2 分钟。

首次或续期失败、分词异常及发现其他发布世代时立即停止本地新调用，使用独立 5 秒截止尽力撤销；

撤销不可用则原确认至多存续 2 分钟。

正常停机同样撤销，停止实例不可重新启动。

运行调用在准备与持久发送标记前用 2 秒截止重新读回权威世代，授权回执必须绑定此次世代且不超其截止；

旧世代不随续期获准重新发送。

上述是组件级连接及门禁，不是撤权与计量、物理发送的分布式原子顺序。

真实 `RuntimeInspector` 依赖、实际模型 tokenizer、身份计量 `Authority`、排他网络出口及进程装配尚未接通，因此不向正式环境发布可执行确认。

**行为与补充说明**

**费率数据源（业务试点）：** `-pilot` 从费率所有者的 PostgreSQL 通过专用只读账号连接 `task_tariff.versions`；

不允许注入静态报价。

由数据库管理员预装 `btree_gist`，在费率库应用 任务中心 的 `schema/007_task_tariffs.sql`，仅向运行账号授予 schema `USAGE` 和版本表 `SELECT`。

费率发布角色与运行角色分离，发布前应在隔离环境验证完整费率清单，不提供公开写入接口。

每个版本按租户与环境原子追加，禁止重叠生效和原位修改；

`resources` 中每项用 `fence`（精确资源引用、绑定、代次）匹配 `model`、`tools`、`call` 或明确的 `free`，有价费率由十进制字符串 `units` 与正整数 `quantity` 表示。

预览仅取当前生效版本，与权威执行上限计算；

历史结算适配器按预占时锁定的版本读回，过期版本可读，缺失或不可用拒绝，不退回当前版本。

缺费率库、专用只读权限、有效当前版本或执行上限来源时，业务试点不启动；

隔离 `-local` 不依赖该库。

**正式目标与试点区分：** 上述直连费率库仅为业务试点说明，不是目标授权路径。

正式任务中心通过 `dashu-metering` 的私有 `GET /internal/v1/task-tariffs/current` 读取当前有效费率，并调用 `POST /internal/v1/task-budget-checks` 获取获权预算预检；

目标候选按 `code/message/data` 封装，预算状态位于 `data.status`。

预检不占额、不派发、不授发送资格；

真实调用由计量重新计算完整账户集合。

任务中心提供可信根任务关系和预算，计量维护占额与账本；

根任务账户准备与恢复接口尚待联合冻结，不以已有试点直连实现定协议。

**直接调用方：** 控制面 API（BFF）；桌面不直接调用 `/internal/v1`。

**语义：** 只读解析和预算预检，不要求 `Idempotency-Key`。

按 `TaskInput` 显式基础配置和资源/工具选集，核验当前材料、项目、员工权限、生效版本、执行位置与预算，返回规范化输入、合成运行配置引用、两个摘要及原截止。

任务域可持久保存短期确认依据，但不建任务、操作或租约，不预占额度、不派发、不调用模型或 MCP。

响应不返回 `task_id` 或凭据。

有效预览绑定可信员工、租户、环境、设备、泳道、项目、原输入和合成配置，预览结果不是授权票据；

首次提交仍须重新验权、校验原预览及当前配置和预算。

目标契约允许续改上下文；

当前 Go HTTP 实现尚不支持续改预览，提供非 null `continuation` 返回 `503002`，不降级为新建任务。

以下字段以 `openapi.task-coordination-v1-review.yaml` 的 `previewTask`、`TaskInput`、`TaskPreview` 为机器约束对照，不将目标能力写成已接通事实。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/task-drafts/preview HTTP/1.1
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

**补充示例**

**请求**：

```http
POST /internal/v1/task-drafts/preview HTTP/1.1
Host: governance.example.com
Authorization: Bearer <bff-service-token>
X-Task-Delegation: <trusted-delegation>
X-Request-ID: req_seq01
Content-Type: application/json

{"input":{"kind":"OPEN_TASK","instruction":"整理上线前检查清单","material_refs":[],"execution_mode":"BACKGROUND","runtime_config_ref":{"id":"runtime_config_001","version_id":"runtime_config_v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},"runtime_resources":[]}}
```

**成功响应（P0-BG 单模型无工具，结构示例，摘要及预算非实际测量）**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req_seq01
Cache-Control: no-store

{"code":0,"message":"success","data":{"input":{"kind":"OPEN_TASK","instruction":"整理上线前检查清单","material_refs":[],"execution_mode":"BACKGROUND","runtime_config_ref":{"id":"runtime_config_001","version_id":"runtime_config_v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},"runtime_resources":[]},"input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","budget":{"status":"AVAILABLE","estimated_units":"10","unit":"TOKEN"},"allowed_execution_modes":["BACKGROUND"],"missing_permissions":[],"blocking_issues":[],"expected_outputs":["摘要"],"expires_at":"2026-12-20T04:10:00Z","preview_digest":"sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","continuation":null,"effective_runtime_config_ref":{"id":"effective_config_001","version_id":"effective_config_v1","digest":"sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"}}}
```

#### 4.7.1 根任务预算准备与恢复（M-01／M-02 业务已定，线规待会签）

**权威边界：** 任务中心给出实际领取任务到根任务的归属、可信租户及环境、预算适用性和获准预算依据；额度账户、配置修订、余额及账本归计量。`Claim.task_id`、`attempt_id`、`claim_id`、`epoch` 仍用于执行围栏，不能当成根预算账户标识。现有 `worker-runtime-authorizations` 仍走原 Identity 专用调用路径；不为取预算而放宽其受众，也不让 Worker、网关或 BFF 自报账户或预算上限。

**确定流程：** 预览仍只读 → 根任务已持久受理、获准预算事实已确定 → 任务中心在首次可执行派发前发起计量账户准备（仅在适用根任务费用预算时）→ 计量确认唯一账户可用或按政策明确不适用 → 允许继续派发准备。账户准备不是预占、执行许可或首次发送许可，模型出站前仍由计量按当前适用策略在准入事务内匹配并预占全部账户。不同域各自持久化并按引用核对，不引入共享事务。

| 事实或事件 | 建议裁决 |
|---|---|
| 根任务首次准备／并发准备 | 按可信租户、环境、根任务及预算种类识别同一逻辑账户；本轮针对根任务费用预算，不派生新的单位或币种账户。用稳定准备标识绑定原获准预算依据；同一意图重放只回原结果。相同标识异参拒绝，新键不得绕过根任务唯一约束。 |
| 已确认适用，但账户不可用、准备失败或结果未知 | 不放行首次可执行派发；查询原准备标识，或在契约确认允许时沿用原键和原报文恢复。查不到、超时或进程重启均不能推断未创建；不得为重试重建任务、换根任务标识、复制预算或视作没有根任务上限。 |
| 策略明确不适用 | 可仅按其余适用硬账户走正常准入；这是权威确认的政策结果，不是账户缺失、读失败或缓存过期。已有审批要求不得借账户准备绕开，新预算配置或变更遵循权威治理路径。 |
| 子任务、节点、领取换代或执行重试 | 核对各自的当前执行绑定，仍共享同一个根预算；只有另一次确实获准的新物理调用才使用其自身 `invocation_id`。旧调用状态未知不能借新领取或新尝试补发。 |
| 到期、取消和跨周期 | 对周期型账户按计量准入权威时点命中 UTC 左闭右开周期；自然周期切换不重置根任务预算。任务取消不自动释放未决预占；证据足够时结算/释放仍回原账户、原周期及费率。历史发生时间及投影 `as_of` 不用于重选账户。 |

**交接候选（仅 P0-BG）：** 以 `dashu-ai-services/task/dashu-task/openapi.task-metering-handoff-v1-review.yaml` 为联合评审报文；完整 11 项按 `x-owner` 列在主分册 §2.2。以下路径均相对 `/internal/v1`；按目标宿主分别调用，不注册路由、不修改 `Claim` 或合并准入 `ExecutionBinding`。所有操作复用 `components.parameters` 的 `Trace`（`traceparent`）、`TraceState`（`tracestate`）和 `Request`（`X-Request-ID`），请求均可省略；仅接续可信追踪，`tracestate` 不独立使用，追踪不参与权限、对象或原键判定。各操作均校验当前服务身份、独立动作、目标受众、可信租户环境及原对象；由任务、计量、网关、Identity 与权限责任域按 M-04 会签。以 `x-p0-bg-authorization.operations` 的主体／对象／权限模式作为登记建议输入，不把逻辑标签或 `operationId` 当作已批准动作；未确认映射时默认拒绝。

| 调用方向 | 操作及路径 | 交接条件 |
|---|---|---|
| 计量 → 任务 | `readRootBudgetBasis`：GET `/tasks/{task_id}/root-budget-basis` | 准备时 `task_id` 必须为已持久受理的根任务。强一致读取 `root_task_id`、`basis_ref`、`basis_version` 和适用性；适用时返回获准币种和绝对上限。尚未领取也可查，不读取执行凭据。 |
| 任务 → 计量 | `prepareRootBudget`：POST `/root-budget-preparations/{preparation_id}` | 任务中心先持久保存准备标识、原键及专属依据。只传 `root_task_id`、`basis_ref`、`basis_version`，不得自报金额、账户或审批结果。计量向任务权威核对后原子写唯一账户和回执；不回调写任务、不跨域持锁。 |
| 任务 → 计量 | `readRootBudgetPreparation`：GET `/root-budget-preparations/{preparation_id}` | 超时、重启或响应丢失先查原标识。仅 `READY` 且回显原标识、依据、账户和配置修订，任务在派发事务内再次核对当前依据、状态及取消围栏后才可继续。旧回执不使失效依据重新生效。 |
| 计量 → 任务 | `readExecutionRootBudgetBinding`：GET `/tasks/{task_id}/attempts/{attempt_id}/root-budget-binding?claim_id={claim_id}&epoch={epoch}` | 合并准入时按原四元组核对当前后台绑定并回读同一快照的根预算依据。子任务不能代替根任务；不扩展现有配置引导接口受众。不在出站路径建账。 |

**正常路径不重复查证。** 原准备命令返回可信、匹配的 `READY`，即可送入本域派发事务复验，不再调用 `readRootBudgetPreparation`。父子任务及重试沿用原根账户，不重复开户或重置额度；依据变化仍按原规则阻断，不用旧回执放行。

**恢复规则：** 只有权威明确 `NOT_APPLICABLE` 才跳过准备，不创建空账户。币种、限额、适用性或审批依据变化必须换依据版本，不能借准备命令改额。准备结果未知或查无记录均保持派发阻断；仅在当前权限及依据仍有效、原命令允许恢复时按原键原报文重放，仍以有效 `READY` 为准。不同准备标识或新键不得复制账户。任务侧保存原命令，不以新任务、预检或新额度修复未知。

### 4.8 本机执行领取（SEQ-01）：`POST /internal/v1/tasks/{task_id}/claims`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/claims`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `attempt_id` | Body | string | 是 | minLength=1；maxLength=128 |

**响应约定**

成功 `201 data:Claim={claim_id,task_id,attempt_id,epoch,expires_at,delegation_ref}`；

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

仅 BFF 代当前受管设备；

请求 `{attempt_id:id}`，原幂等键。

Location 指向同任务领取查询。

原子确认唯一当前领取及递增 epoch；

仅获准 LOCAL 任务可领，不能用领取代替真正开工。

delegation_ref 为身份域引导引用，不是访问令牌；

领取后由 Identity 独立核验并签发 TASK 委托。

领取未知按原键查证，不重发新领取。

`GET /internal/v1/tasks/{task_id}/claims/{claim_id}` 查当前资格；

失效、撤权、取消时不得开工。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/claims HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "attempt_id": "attempt_001"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/tasks/task_001/claims/claim_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "claim_id": "claim_001",
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "epoch": 1,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_001"
  }
}
```

### 4.9 本机执行续租（SEQ-01）：`POST /internal/v1/tasks/{task_id}/claims/{claim_id}/renewals`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/claims/{claim_id}/renewals`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `claim_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `epoch` | Body | integer | 是 | minimum=1；maximum=9007199254740991 |

**响应约定**

成功 `200 data:Claim`。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

请求 `{epoch:positive_int}`，BFF 代原设备、原幂等键；

服务端时间核对持有者、当前尝试、claim、epoch、期限及授权；

不递增 epoch、不产生新尝试、不续签 Identity 委托或网关凭据。

撤权、失效、旧纪元或取消不得延长执行资格；

权威未知按最后已确认截止停止新副作用并核对。

原响应重放不延长期限，Identity 独立核验续签。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/claims/claim_001/renewals HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "epoch": 1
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
    "claim_id": "claim_001",
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "epoch": 1,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_001"
  }
}
```

### 4.10 接纳本机启动与进度事件（SEQ-01）：`POST /internal/v1/tasks/{task_id}/claims/{claim_id}/events`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/claims/{claim_id}/events`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `claim_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `event` | Body | `ClaimEvent` | 是 | 当前租约的启动和进度；不能代替可信终局。 |

**响应约定**

成功 `200 data:Task`。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

请求 `{event:{event_id,epoch,sequence,type,summary}}`，`type` 为 `STARTED` 或 `PROGRESS`，`epoch` 为正整数。领取内 `STARTED` 的 `sequence` 固定为 `1`，`PROGRESS` 从 `2` 起并须与同一领取已接纳的序号连续。该编号不改变任务事件序号或查询快照水位。

STARTED 是已确认执行准备开始而非已发送模型请求。

事件按原纪元和序号去重，断档、旧纪元、同键异参拒绝。

任务级事件序号另行分配，与快照水位原子推进；

不返回模型正文。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/claims/ref_001/events HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "event": {
    "event_id": "event_001",
    "epoch": 1,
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
    "id": "task_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "RUNNING",
    "stage": "示例名称",
    "attempt_id": "attempt_001",
    "execution_mode": "LOCAL",
    "operation_id": "operation_001",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [],
    "snapshot_sequence": 2,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  }
}
```

### 4.11 回传本机终态和成果（SEQ-01）：`POST /internal/v1/tasks/{task_id}/claims/{claim_id}/results`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/claims/{claim_id}/results`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `claim_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `epoch` | Body | integer | 是 | minimum=1；maximum=9007199254740991 |
| `outcome` | Body | `SUCCEEDED` / `FAILED` / `CANCELLED` | 是 | — |
| `artifact_refs` | Body | array<`Ref`> | 是 | maxItems=100 |
| `failure_code` | Body | integer | 按 Schema 条件 | minimum=100000；maximum=999999 |

**响应约定**

成功 `200 data:Task` 表示报告已处理，可能 RECONCILING；

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

请求 `{epoch,outcome,artifact_refs,failure_code?}`，outcome=SUCCEEDED/FAILED/CANCELLED；

仅 FAILED 必传已登记六位异步错误码，非失败省略；

成果为确切 Ref[]，无成果传 []。

不是无条件接受终态。

只有当前有效执行报告及可信停止、计量、成果保护证据全部满足条件才接纳终态，按主分册 §1.1 联合门禁执行。

旧纪元不得新写；

已持久回执在当前查证权限下按原键恢复，不授权旧执行。

首次处理、待核对与历史回执的判定见任务中心 API 主分册 §6.4 C03；

最新任务状态另查权威快照。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/claims/ref_001/results HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "epoch": 1,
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
    "id": "task_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "SUCCEEDED",
    "stage": "示例名称",
    "attempt_id": "attempt_001",
    "execution_mode": "LOCAL",
    "operation_id": "operation_001",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "snapshot_sequence": 3,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  }
}
```

### SEQ-01 可追踪性协议走查

**关联契约（受限排障，不扩员工任务公开响应）：** 由网关/BFF 记录桌面可复制的请求号及对应路由、可确认的受理结果；任务域受理时保存初次受理请求号到 `operation_id`、`task_id` 的映射，之后保存任务到各次 `attempt_id`、`claim_id`、`epoch` 的关联。受管 MCP 入口以已核验的当前租约取得任务及执行身份，在首次向下游发出物理调用前保存 `attempt_id → invocation_id`；同一物理调用的核对、计量重放用同一 `invocation_id`，真实再次调用才新建调用号且重新验权和准入。计量域按 `invocation_id` 持有 `reservation_id` 及实际结算/释放事实；适配器按同一调用号保存实际回执或未观察到回执的事实。排障按上述所有者逐段查证；任务状态走 §4.2，计量状态由当前获权主体走计量 API §3.3 只读查证。受限排障汇总入口不在本批新增；不要求 BFF 直连领域数据库或建立全局追踪库。

**两个序号不混用：** §4.10 的 `sequence` 只在同一执行纪元内去重排序。任务域接纳事件时，若对外提供跨纪元事件查询，应分配稳定事件标识和任务级单调位置；查询游标只使用任务级位置，快照返回对应水位。跨纪元事件读取沿用 §4.0，不把上报序号解释成该接口的游标。

| 固定报文场景 | 逐段输入与应观察到的输出 |
|---|---|
| 正常交付 | 提交请求 `req-01` → §4.1 返回 `202` 及 `task-01`、`op-01`；适用根预算须先通过 §4.7.1 门禁，未确认不得可执行领取。本机用新请求号调用 §4.8，得到 `att-01`、`clm-01`、纪元 `1`。受管入口核准后，适配器记录 `att-01 → inv-01`；若本机计量链路已获准，关联原预占 `res-01`，收到可信用量后由获权主体按计量 API §3.6 结算。本例仅核对关联，不授出站权；本机准入另行冻结，不适用后台 WORKER/TASK §3.4.1，也不得回退兼容写接口。终态经 §4.11 上报，§4.2 查任务、由获权主体按计量 API §3.3 查计量，两种状态独立。 |
| 受理成功、响应丢失 | 原 `req-01` 没收到响应且无业务 ID；同一作用域、同一请求内容和原幂等键，用新请求号重放。确认仍是 `task-01/op-01`，不新建任务；已知任务 ID 时优先按 §4.2 查询。无法证实受理时不得宣称 `202` 已返回。 |
| MCP 超时且回执未知 | 独立于正常交付的 MCP 样例，受限排障由 `req-01 → task-01 → att-01 → inv-01-mcp → res-01-mcp` 找到超时位置；未收到回执并不证明下游未执行或零用量。由获权主体用原 `inv-01-mcp` 按计量 §3.3 GET 查证，既不自动释放预占，也不捏造结算；§4.2 返回任务自身的权威状态。 |
| 关闭技术采样 | 使用同一组业务样例，不读 Span；仍可凭各所有者的结构化关联记录及 任务 §4.2、计量 §3.3 GET 完成上面的查证。若任一映射只能从 Trace 后端得出，则协议走查不通过。 |

这些是设计样例，不是服务运行结果。当前修订解决字段语义及主要所有权断点；计量未知态进入对账的触发责任、关联留存期和排障访问的具体契约须在接口冻结前确认，独立审计的写入/查询协议尚未完成闭合验证。

### 模块验收与待决事项

**本批验收（SEQ-01）：**

| 场景 | 应观察到的结果 |
|---|---|
| 重复预览，不确认提交 | 无任务 ID、无任务/租约记录、无额度预占、无执行引擎调用；选项不授予权限。 |
| 相同提交重复或提交回执丢失 | 同作用域原键原输入返回同一 `task_id` 与 `operation_id`；`Location` 可读；异参 `409002`，只建一单。 |
| A 设备断线过期，确认可安全恢复后由 B 领取 | 新纪元严格大于旧纪元；A 的迟到续租、事件或结果不能改动 B 的状态或成果；没有自动后台派发。 |
| 旧执行在租约过期或被新纪元取代后再调用 MCP | 即使该工具仍在授权范围内，旧执行也不能发起新的调用；受管入口不能确认租约状态时同样阻断。本项与拒绝旧结果回传分别验收。 |
| 身份签发超时或授权不可用 | 不发可执行租约、不启动 Harness；恢复后按原领取操作核对，不能生成第二份有效授权。 |
| 选定只读 MCP、未选择、提交后撤权 | 正常用授权版本产出真实成果；未选不装配；撤权后新受管调用被阻断，不泄露源凭据。 |
| 晚到进度、重复结果、成果撤权 | 旧事件不回退状态；终态只写一次；成果访问须重新验权，撤权后不能签发新票据。 |

**下一批（SEQ-02：单环节审批，未在本轮新增路径或冻结接口）：** 审批只有一个环节，可以有多名有权办理的候选人。任意一名有权审批人同意，即通过该环节；不用等待其他候选人，也不进入下一审批环节。审批服务仍是权威决议来源，任务协调不另设投票、审批办理或人数门槛。否决、撤回等未确认的规则不由本条推定。下一批评审流程实例创建与查询、材料版本确认及派发原操作核对；续办、退回重提和流程定义锁版按大树工作流专项执行。

| 验收场景 | 应观察到的结果 |
|---|---|
| 两名有权候选人中仅一人同意 | 单环节立即通过，不等待第二人；无权人同意不能触发通过。 |
| 两名有权候选人同时同意或审批通知重复 | 审批只发生一次通过状态变更；任务协调只生成一条派发指令，不为第二次同意创建新派发。 |
| 材料更新后收到旧材料的通过决议 | 只认可绑定当前待执行材料版本及摘要的权威决议；旧审批不能放行新材料。 |
| 下游接单后回执丢失 | 保持待核对，按原 `operation_id` 查证；核对本身不派发，不换标识重派。 |

**保留的冻结提醒：** 任务提交中提到回显有效 `deadline_at`，原 `Task` 未定义该字段及可空性；本轮不扩展这部分响应契约。先评审本章，才做 OpenAPI 和代码。

<a id="worker-coordination"></a>

### 4.12 后台执行协调（Harness Worker）

**双部署沙箱目标（2026-12-25）**：Docker + gVisor 单机与 Kubernetes + gVisor 集群 Worker 可并存，使用同一领取、续租、事件、结果及恢复契约。每实例按可信登记及实际预检通过的档位资源参与领取，共享节点容量不得重复申报；当前领取正文 `{}` 不变，不相信调用方任意声明容量或隔离级别。目标容量登记及预检规则见下文，停止/回收证据仍按独立部署契约。持久领取后才创建本次独立容器/Pod，准备开始可以上报 STARTED，实际隔离和装配就绪之前不得发送用户指令。创建或回收未知按原实例及围栏查证，保留执行位，禁止重新创建、切换 backend 或将删除受理当成停止。新领取仅在安全恢复授权后派发；任务中心不直接管理 Docker/K8S。版本见总体 §11.3，实际联调尚未完成。

**P0-BG 容量及能力登记契约（2026-12-27，待联签）：** 复用现有部署运行管理及任务中心调度配置，不开 Worker 容量自报 API。部署权威按已登记的逻辑 Worker 与原租户、环境、泳道、后端、受管节点或容量池发布唯一 `registration_ref` 及不可变登记修订；每个 P0 实例只分配一个稳定 `slot_ref`，同一底层 CPU、内存、存储及 PID 预算不得在不同 slot 或容量池重复计入。登记记录必须有 `worker_ref,registration_ref,registration_revision,contract_profile,tenant_id,environment_ref,lane_ref,backend,capacity_pool_ref,capacity_asset_ref,slot_ref,runtime_profile_ref,eligible_tiers,resource_limits,status,registration_expires_at`。状态仅 `ACTIVE/DISABLED`；部署权威持久记录真实隔离、镜像、资源边界及探测引用 `preflight_evidence_ref,observed_at,valid_until`，`resource_limits` 使用 cpu_millis、memory_bytes、ephemeral_storage_bytes、max_pids、max_wall_seconds 正整数；`eligible_tiers` 为现行档位策略标识集合。结构见目标机器稿 `TargetWorkerRegistration`（非 HTTP 报文）。首期预检有效期候选不超过 60 秒、且不超过登记自身期限：`observed_at <= 权威当前时刻 < valid_until <= min(observed_at + 60秒, registration_expires_at)`。考虑时钟不确定区间及最坏传播延迟；过期或未知不得新领取。DISABLED 保留最近已取得的预检证据及历史期限，不要求续发有效预检。实际承接资产、预检带宽和时限待联签，未验证不启用。

**登记引用与预检版本边界（2026-12-27，待联签）：** `registration_ref` 是全局唯一、不可变登记修订的精确引用，不是逻辑 Worker 名称或可重定向的最新指针；同一逻辑 Worker 的 `registration_revision` 单调递增，不复用旧引用。身份范围、契约档、后端、资产／容量池、slot、运行时档位、资源限额和登记绝对截止属于固定修订事实，任何变更均生成新 registration_ref；`slot_ref` 表示稳定执行位，只有旧占位可靠释放或确证无在途领取才允许重分配。预检 `preflight_evidence_ref/observed_at/valid_until` 是绑定同一登记修订的独立可刷新事实，不改变固定修订或占位；只接纳来源可信且观察时点严格前进的有效事实，同一时点异参或可能冲突失败关闭，历史事实不覆盖新观察。DISABLED 对原修订不可逆，迟到预检不恢复资格；自然预检到期仅阻断新领取，登记撤销、固定登记绝对截止到期或实际隔离失效须关闭在途运行。原登记停用、到期不阻断经授权且原绑定可证的 CLOSE、停止、回收及证据读取，不能另绑新登记。任务中心持久锁定原 `registration_ref/registration_revision/slot_ref`；部署控制的既有 `registration_ref` 精确解析到该修订及唯一 slot，按 run_key 持久绑定，不能查 latest。后续 PREPARE、EXECUTE、CLOSE、Inspect、Stop、Reclaim 和证据只认原绑定；即使新登记已生效，也不得替换旧实例、旧 slot 或旧容量证据。原登记及必要预检、占位事实保留到恢复、计量、成果及审计允许清理。

契约档选择遵从任务中心主分册 C02.3：先按可信工作负载登记确定 PILOT 或 P0_BG_TARGET_V1，原键与 run_key 锁定原档，禁止从请求形状选择。任务中心仅消费经现有受管登记流程认证并版本化的权威快照，不信任 Worker 报文或进程心跳。领取事务按原登记版本、适配档位、有效预检、slot 唯一归属与当前占位原子校验，并锁定原 `registration_ref/registration_revision/slot_ref` 及 `contract_profile` 到 run_key；容量池共享资源的分配同事务裁决。注册变更不覆盖在途绑定；同名新逻辑实例须新登记；旧 slot 如已占位，未获独立容量 RELEASED 不得再分配；原未占位须权威确认无在途领取后才可调整。部署侧 PREPARE 按原登记、slot、实际空闲资源及唯一创建意图再次核验，不符拒绝创建；登记撤销、能力不再安全或实际隔离失败时关闭相关运行准入并停止，预检证据自然到期只阻断新领取，不自动释放在途占位。任务中心按原停止、容量、恢复规则处理，禁止以登记删除、租约到期、预检失效或配置替换当释放证据。领取正文仍为 `{}`，部署控制沿用 `registration_ref`，不增加正常领取请求字段或往返。

**接口提供方为任务中心，调用方为 Harness Worker。** Worker 主动轮询，不监听业务 HTTP，任务中心 不回调 Worker。本节是后台协调的唯一现行契约；不替代 §4.8–4.11 的员工本机执行接口，不开放旧评审稿的 `/internal/v1/worker/leases`。与 SDK 的进程通信不属于本 HTTP 契约。

**通用约定：** 试点使用 TLS 1.3 双向认证及 `Authorization: Bearer <短期凭据>`。`workerRuntime` 凭据与证书、工作负载、租户、环境和泳道绑定，在线校验；不接受员工令牌或 `X-Task-Delegation`。写请求用 `application/json` 和 `Idempotency-Key`（`[A-Za-z0-9_-]{16,128}`）；`X-Request-ID` 仅追踪。五条协调路由均不接受查询参数。成功为 HTTP 200 和 `{"code":0,"message":"success","data":{...}}`；失败按公共约定返回平台数字错误码及 `data:null`。缺必需参数 `400002`、无效凭据 `401001`、无权限 `403001`、不可见 `404001`、旧代次/无效状态 `409001`、同键异参 `409002`；依赖不可用返回 503。

**类型：** `Claim` 含 `claim_id`、`task_id`、`attempt_id`、`epoch`（1 至 `9007199254740991`）、`expires_at`（RFC 3339）和 `delegation_ref`（引用，不是凭据）。`Ref` 含 `id`、`version_id`、`digest`（`sha256:` 加 64 位小写十六进制）。下表 `{base}` 为 `/internal/v1/worker-tasks/{task_id}/claims/{claim_id}`。

| 方法和路径 | 请求 | 成功回执 `data` 与语义 |
|---|---|---|
| `POST /internal/v1/worker-claims` | `{}` | P0-BG 的 `200` 回包引用 `P0WorkerPullResult`：有任务时 `claim`、`input`、`effective_runtime_config_ref` 均非空，锁定 `BACKGROUND` 单模型，`input.runtime_resources=[]`；无任务时三项均为 `null`。确认空回执后才用新键轮询，不将依赖失败伪装为空。领取不等于开工。 |
| `GET {base}` | 无正文 | 当前 `Claim`；取消、过期或失去持有权后不得开工。 |
| `POST {base}/renewals` | `{"epoch":1}` | `Claim` 加必填 `next_action`。`CONTINUE` 表示续租；`CANCEL` 表示停止且不延长租约，仅可返回给已授权的当前有效持有者。 |
| `POST {base}/events` | `{"event":{"event_id":"event-1","epoch":1,"sequence":1,"type":"STARTED","summary":"execution starting"}}` | 任务快照。接纳事务核验当前租约、持有者、纪元及取消状态，先记录 `STARTED`，后续事件按序写入；当前可信领取正常路径无需先 GET。 |
| `POST {base}/results` | `epoch`、`outcome`、`artifact_refs`（必传 `Ref[]`，目标档成功必须非空，其他结果无成果传 `[]`）、`failure_code`（仅 `FAILED` 必传） | 任务快照，可按 `id`、`attempt_id`、`status`、`stage`、`snapshot_sequence` 和 `artifact_refs` 核对。 |

- 服务端先复验授权再判重放，按租户、环境、Worker 和动作隔离并核验泳道。同一意图使用原键和输入，响应未知不得换键重发。历史领取或 `STARTED` 回执不允许再次开工；执行前还需核对当前租约、执行绑定和配置，见[§5.6](#harness-execution-plan)。领取正文固定 `{}`，本操作不额外声明 `409002`；有业务参数的其他写操作仍适用上文的同键异参约定。换证、泳道与重登记的原键归属、空回执持久化及窗外查证见[任务中心 API 主分册 §6.4 C02.1](<../../大树任务中心 API 接口详细设计-正式版-V1.0.md#c02-1-worker-claim-recovery-review>)；未联签前不得用切换实例或泳道重试未知结果，不开放原键查询路由。
- 续租重放时复验当前持有权、有效期和取消状态；当前 `CANCEL` 覆盖旧 `CONTINUE`。取消指令不是终态。Worker 收到指令后停止执行，只有可信取消决定、原有效租约及报告权且意图明确才可上报 `CANCELLED`；实际停止作为独立终态门槛；运行时停止或外部调用尚未确认时，保留现场并查证原操作。
- `outcome` 为 `SUCCEEDED`、`FAILED` 或 `CANCELLED`。证据不确定时可返回 `RECONCILING`，并非终态确认。过期租约不得提交新终态；已提交可按原键查证。不承诺旧稿的 `workspace_ref`、`manifest_ref`、`progress` 或 `checkpoint_ref`。
- 最小协调试点仅开放领取、查询、续租；显式执行试点须装配在线 Identity 和结果权威，才开放事件与结果。恢复、运行配置及运行授权另行装配。协调端与 Worker 需同批升级，旧续租缺失 `next_action` 不被接受。验收覆盖空轮询、重放、身份与代次、取消覆盖历史续租、终态回执和未知结果；不等同于生产部署或真实运行时验收。

**P0-BG 目标档：领取窗口与停止查证（2026-12-26，待联签）。** 上表为当前试点线规；目标档 `worker-claims` 另按任务中心主分册 C02.3 验证 `X-Worker-Claim-Admission`、原键窗口和权威时刻，不变更正文或其它协调路由。`/results` 的严格输入不加入证据字段。

- REL-05 非空领取锁定有效 v2 引用，`input.material_refs=[]` 且 `input.runtime_resources=[]`。预览、提交和派发均拒绝材料、模板、工具及显式企业上下文，不裁剪输入；结构校验不替代准入。确空时 `claim`、`input`、`effective_runtime_config_ref` 同为 `null`。
- 可信领取或 `CONTINUE` 回执以 `expires_at−90s` 为保守基准，下一次续租最迟在基准后 10 秒发起。回执到达已超过该上界，或无法在旧保护期内完成门禁更新时，不启动或续活业务出站，封闭并按原围栏收口；不从回执到达重计、不补发追赶。

- 部署权威提供后台运行事实的私有只读端口，不是 Worker 回调或通用容器管理 API。部署准入在允许创建前按 `run_key` 持久登记唯一创建意图，在实际创建后绑定不可变对象 UID；须能按原登记查证创建提交未知。部署边界独立持久记录运行实例及终止／隔离、容量回收事实；Worker journal、Pod 对象消失、删除受理、退出码均不能单独出证。若已永久封闭原创建围栏且权威确证从未提交创建，可出具 `NEVER_CREATED`。
- 任务中心以独立读动作 `worker.execution-evidence.read`、专用工作负载 mTLS + 限定受众向部署权威按可信租户、环境及 `run_key` 读取，不持有容器管理权限。回执回显原坐标、`backend`、原实例 UID、状态、观察时点及证据引用。`RUNNING/STOPPED` 须有可信原后端、UID 和不可变证据；`STOPPED` 还须独立证实原实例及进程树退出、新出站已封闭。`NEVER_CREATED` 须有原登记后端、不可逆封闭及从未提交创建的证据，UID 为 `null`。已定位原作用域但事实未齐可返回 `200 UNKNOWN`，UID 和后端可空，不释放、不再派；权威不可用仍按依赖错误。`RUNNING/UNKNOWN`、错绑、缺证或仅有节点失联均不满足终态门槛。容量回收是单独事实；终态不自动释放容量，安全恢复新领取还须满足原隔离、容量与副作用对账条件。
- 首次结果须有现时报告权、有效租约及当前纪元，持久登记报告和接纳意图；成功须附非空确切 Ref，仅 `FAILED` 传六位 `failure_code`。停止或外部事实待核可返回 `200 data:Task` 且 `status=RECONCILING`。已持久处理的原报告仅按原坐标、原键原报文及现时查证权限读回原处理 `Task`，即使失租也不恢复旧写权；无权或权威未知不披露，同键异参 `409002`，最新状态另查任务权威；权威恢复由任务中心按原坐标处理，不接受旧 Worker 补交新终态。未登记有效报告而 Worker 已失联时，任务中心仍按原领取启动恢复，不以静默丢弃替代停止查证。可信停止只满足停止门槛，计量闭合、成果保护、取消竞争及终态事务仍按现有权威各自核验。只读传输候选为部署权威 `GET /internal/v1/worker-execution-evidence`，查询严格包含 `task_id,attempt_id,claim_id,epoch`，机器稿见[部署证据 OpenAPI](<../../openapi.worker-deployment-evidence-v1-review.yaml>)。它只读权威事实，不发起扫描、停止、回收或关闭创建。Docker 绑定原容器 ID，Kubernetes 绑定原 Pod UID；停止证明分别需要原可信运行时终止观察与隔离边界记录，节点失联、对象被删或退出码均不能代替。正常由可信 Worker 受控停止并保护待交付内容。宿主失联时原部署方按 `CLOSE` 或独立到期机制先封闭，再独立停止原 UID、持久取证后才清理；必要证据或待交付内容未安全保护时保留未决和占位，不删除唯一副本。部署方不代写成果或报告；证据已丢失且不可重建时保持 `UNKNOWN`。`NEVER_CREATED` 需要部署权威已永久封闭原创建意图且证明未提交，与创建互斥；不是该 GET 的副作用。容量若为 `RELEASED` 必须另有回收事实引用。证据对象保留到恢复、接纳、计量及审计均允许清理；未决不得按固定 TTL 删除。传输、实际部署承接者和保留期须联签后冻结，不新增 Worker 业务监听。

**部署控制交接（P0-BG 联审候选）：** 按 [Worker API §4.3](<../../大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)，任务中心按原登记绑定的部署方投递 `applyWorkerExecutionControl`，与现有证据 GET 分权。领取只签发 `PREPARE`，目标首次 EXCHANGE 授权事务在网关 `OPEN` 且 Identity 原委托引用与实际绝对截止已持久绑定后签发 `EXECUTE`（ISSUE 不授执行权），部署方只对实际绑定的原实例执行。部署方分别保留最后已应用的 `PREPARE` 创建资格与 `EXECUTE` 决定；绑定原 UID 前先到的 `EXECUTE` 仅为 `PENDING`，续租版本不刷新创建资格，也不回退为 `PREPARE`。未消费的原创建许可过期且仍不能合法绑定时，独立封闭并按原创建意图核对，不重建、不续活。只有绑定并实际应用才可放行；可信 Sandbox Runtime Inspect 按 Worker API §3.1.2 观察实际应用记录，不向 Worker 开放任务中心专用证据 GET。有效续租更新当前阶段，不以重放刷新许可。取消、撤权、失租、恢复或结果意图登记时一并登记 `CLOSE`；无报告也须按原领取扫描触发。控制投递不持业务写锁，不依赖 Worker；只读证据回执独立验真。已知意图在有效租约与报告权限内可先报告，未决事实由任务中心查证；意图未知、缺成功引用、失租或无权不提交伪结果。

**首次执行前的登记门禁（P0-BG 联审候选）：** 原领取持久化后且首次实际执行授权前，任务中心按当前四元组持久登记网关初始化意图及独立原键，在本域写事务之外调用 `initializeAttemptInvocationGate`。领取回包及隔离沙箱准备本身不等于执行授权；门禁未能确认为 `OPEN` 时不得执行用户指令。可信且匹配的首次 `OPEN` 回执可直接用于本域授权事务，不另作一次网关查证；仅响应丢失或结果不明时用原初始化键恢复，不为同一领取另建门禁。任务中心须在本域授权事务中绑定原 `gate_ref`，复验纪元、当前领取、取消和关闭意图；终态接纳或取消已登记关闭意图时，禁止迟到 `OPEN` 回执放行。此回执不替代 Identity 或原应用权限核验，不产生模型发送许可，也不修改现有五条 Worker 协调路由。

**终态计量交接（P0-BG 联审候选，未授新权限）：** 任务中心的接纳主体按原租户、环境及四元组直读计量 `readAttemptMeteringFacts`：GET `/internal/v1/tasks/{task_id}/attempts/{attempt_id}/metering-facts?claim_id={claim_id}&epoch={epoch}`。仅返回原绑定、读水位和逐调用 `invocation_id`、`dispatch_id`、`reservation_id`、账务状态及冲突标志。不读金额、账本或供应商正文，不授任务中心 §3.3 或写账权限。

1. 任务中心按原结果接纳或获权恢复意图持久绑定关闭键及原四元组，直接调用网关 `closeAttemptInvocations`。可信 `200 CLOSED` 且原四元组、门禁匹配、集合完整时，将首个权威 `closure_ref` 关联原关闭意图（已记录则必须一致），直接进入计量快照核对，不重复调用网关 GET。`202 CLOSING` 或响应未知才用 `readAttemptInvocationClosure` 查原绑定，必要时重放原键同参；只对可能已发起且原准入结果未知的成员走 H-03。两者按[网关适配 API §3.4.3](<../../企业复用与网关扩展/大树模型网关适配服务 API 接口详细设计 V1.0（评审稿）.md>) 独立授权，不将 Worker 自报清单、租约过期或普通发送回执用作闭合证明。还须独立确认执行及已启动发送的处置；关闭不等于停止。
2. 先验原四元组的网关 `CLOSED` 和稳定 `closure_ref`，再读取计量完整快照。`ADMITTED` 与计量行按调用、派发、预占一一匹配；`NO_ADMISSION` 不得有账务行。已授执行权的真实零调用必须同时有网关确证的 `CLOSED + items: []`、与首次实际执行授权同一 `gate_ref` 及计量空集。`NEVER_OPENED` 不是空集证明：仅当任务权威同时持久确证未授执行权，才走未开始执行的取消或恢复流程，不得接纳成功；本域证据缺失或冲突仍待核对。`CLOSING`、快照不可证完整、缺项、多项、重复、错绑、冲突或未决均保持 `RECONCILING`。需结算的调用必须 `SETTLED`，可信零同样如此；`RELEASED` 仅在独立、可信的处置规则确认该调用不要求结算且可释放时满足账务条件，不能决定任务成功。按原纪元分别查证，不以新纪元空集合掩盖旧纪元未决。
3. 计量对账主体负责按原调用核对未决事实，任务中心按原接纳标识复查，不调用写账接口，不重派。核验通过仅满足计量门禁；仍按主分册 §1.1 在本域事务校验当前纪元、取消、成果保护及证据有效性。读取历史不续租；已提交终态不因重放或迟到冲突被覆写。

**已 OPEN 但未授权（目标档待联签）：** 任务中心在原 `run_key` 围栏内与授权串行，原子封闭授权资格并持久确证从未提交 `EXECUTE`。只有原租户、环境、四元组和初始化绑定相符，原网关返回可信 `CLOSED + gate_ref + items: []` 及稳定 `closure_ref`，且原计量完整快照为空，才能按未开始取消或恢复。若 OPEN 回执丢失，只能从同一精确绑定的原网关权威补记唯一且无冲突的门禁及关闭引用；缺失或冲突保持 `RECONCILING`。不重开、不混作 `NEVER_OPENED`、不接纳成功；停止、容量和恢复条件仍独立核验。

**单模型后台目标验权的权威实现（候选组件）：** 沿用 `POST /internal/v1/worker-runtime-authorizations`，仅接受既有 Identity 专属 mTLS 入口的认证事实；增加可选 `phase` 用于签发、首次兑换及续签，不增加业务路径。`runtime.target.authorize` 是独立动作，不继承 `worker.claim`、`worker.claim.read` 或 `worker.claim.renew`。任务中心 在现有任务行锁内验证当前 claim、epoch、attempt、员工、项目、配置以及发布 Fence，重验员工和材料资格；之后 `RuntimeAuthorizationSource` 查询实际模型使用权。

四种线规共用同一权威读取及完整请求回显；三个标识字段始终存在且为字符串，不接受 null。空字符串只允许下列明确阶段，不能用领取引导代替真实委托。

| `phase` | `credential_id` | `delegation_ref` | `expected_policy_revision` |
| --- | --- | --- | --- |
| 省略（原网关核验） | 当前凭据 | 实际委托 | 原版本 |
| `ISSUE` | `""` | `""` | `""`（读取真实当前版本） |
| `EXCHANGE` | `""` | 实际委托 | 原版本 |
| `RENEW` | 原凭据 | 实际委托 | 原版本 |

**目标委托期限交接：** 目标 P0-BG（2026-12-27，待联签）沿用既有 Identity→任务中心授权路由和专用 mTLS。ISSUE 返回按原任务总截止及真实授权边界锁定的 `delegation_not_after`，只授签发资格，不产生 EXECUTE。Identity 按该固定上界与原持有者登记、证书、治理授权及自身 TTL 的较早截止持久签发唯一原委托；不以首次滚动租约截止截断，换签发键不得生成第二个委托或延时。签发仍要求当前租约及权限有效。EXCHANGE、RENEW 及省略 phase 的网关核验均由 Identity 从已验证的原持久委托提供真实 `delegation_expires_at`，不接受 Worker 自报；首次 EXCHANGE 在任务中心原围栏事务内复验当前租约、权限和真实截止（未过期、不晚于 ISSUE 上界），持久绑定唯一原委托引用及截止，网关 OPEN 已确认才登记 EXECUTE。后续必须匹配原绑定，不得更换或延长。实际许可截止取任务、当前租约、原委托三者最早值；独立 20 秒出口保护与 40 秒停止及交付预算不变。网关凭据不晚于当前租约、原委托及自身 TTL；持续续租可前移租约截止，续签网关凭据不延长原委托。原键恢复只查原决定；期限不足拒绝开工，不签第二委托。旧兼容档不变。目标授权机器稿：`dashu-ai-services/task/dashu-task/openapi.worker-task-background-target-v1-review.yaml`。

显式空、null、未知阶段及字段错配拒绝；新阶段仅支持 `MODEL_GATEWAY` 且 `resource_ids=[]`。除 ISSUE 外，权威版本与原版本不符返回 `403001`。Identity 负责原凭据及委托真实性和撤权重验；任务中心 负责当前任务与精确目标授权，不产生凭据或发送许可。

| 持久事实 | 精确授权范围 |
| --- | --- |
| `task_runtime.background_worker_actions` | 租户、环境、通道、Worker、目标验权动作 |
| `task_runtime.background_task_grants` | 同一动作、员工、项目、任务、attempt、锁定配置 ID／版本／摘要 |
| `task_runtime.background_model_authorizations` | 上述范围、claim、epoch、holder 证明、audience、模型 ID／版本／摘要、绑定及发布代次；当前授权引用、策略版本、有效期及撤销标记 |

- 先应用 `006_background_dispatch.sql` 的原有事实表，再应用候选 `010_background_model_authorization.sql`；旧动作授权保持原语义，不自动生成新动作或模型授权。`grant_background_model_authorization.sql` 单独授予治理事实专用只读角色 SELECT，禁止任务写角色和网关发布模型使用权。新表启用强制租户 RLS，与精确任务动作授权外键关联。
- `PostgresBackgroundDispatch.AuthorizeRuntime` 在独立主库只读事务内以同一次 SQL 联查三项事实，以数据库时刻检查有效期和撤销；不回调任务锁，不从历史版本或客户端自报策略版本合成决定。缺失、错范围、过期、撤销或版本不符返回禁止；缺表、异常数据、库故障返回权威不可用。仅支持单模型 `MODEL_GATEWAY`，无 MCP 与附加工具。
- 治理授权发布及撤销写入流程仍须接通实际资源使用权和审批权威，并保证策略版本不回退、不恢复已撤销旧凭据；不得将测试种子、静态配置或领取权转为正式目标授权。此处仅返回存储的授权引用与当前策略版本，不签发未来有效期的许可，不创建 HOLD、不消耗调用槽、不授权物理发送。后续首次计量准入仍需建立撤权和调用消耗的权威顺序；现有读回并非分布式锁。
- 显式单模型执行装配 `ManagedBackgroundModelPilotAPI` 在 `010` 后应用候选 `013_background_worker_reporting.sql`，增加 `task.execution-binding.read`、`runtime.configuration.read`、`worker.claim.event`、`worker.claim.complete` 四个独立动作。授予每个动作时，分别登记工作负载动作授权与精确任务／attempt／配置版本授权；领取授权不覆盖这些动作。绑定和配置读取分别使用 `taskRecovery` 和 `runtimeRead`，两者都查验当前领取和纪元；配置读取不借用绑定权限，且必须与锁定版本及摘要一致。终态仍须验证当前领取、纪元、可信结果和成果权限。迁移不生成授权、不扩大运行角色写权限；仅协调模式仍不开放这些动作。


## 5. 工作流任务接入

**原命令与派发对账候选（Engine §4.9B）。** 任务中心在发送前持久化原命令坐标和键；取消／恢复应答丢失且无法写重放时，以当前独立事实读取权限调用 Engine 原派发查证路径，成组提供 `run_id,command_kind,decision_ref`。A10 按原决定核准当前事实读权，不代 Engine 宣告命令已提交。`RECORDED` 须对照原任务、尝试、运行、决定、命令种类与期望纪元后对账；历史 NOOP 不等于取消完成。`UNKNOWN` 或仅剩已提交墓碑不能补记回执或触发新命令。Start 不换键、不登记别名；`ACCEPTED_EVIDENCE_EXPIRED` 不能补造完整绑定或重派。人工结案仅结束处置工单，记录经办人、时间、原因及未决坐标，不改变命令事实或对账状态。即使已结案，仍须按 §4.9C 确认写入排空、逐项查清原事实并持久完成对账，才能关闭对账。人工核对取得的可信证据也须走同一流程，不能直接签发关闭证据。

**W1 全量复审修订（联签候选，优先于本节历史切片）**：与 Engine API §4.9A 和 `openapi.workflow-debug-target.v1.yaml` 联评。派发尝试持久锁定受信部署契约档 `BASELINE|TARGET`；A10 的 `DISPATCH_FACT_READ`、`EXECUTION_READ/VERSION` 回显原档与对应绑定形状，禁止根据后来的请求或 `scope` 是否存在推定档位。纯值 DEBUG 现行输入端口要求当前运行及执行纪元，回显它们、原双摘要及原契约档；只在目标档回显原持久范围，旧无坐标仅隔离迁移，不作为 W1 回退。

A10 增加只读阶段 `COMMAND_DECISION_VERIFY`，不增加路由。任务中心在派发命令前持久签发决定并绑定原命令发起主体和键、原 task/attempt/run、预期纪元、命令种类，恢复额外绑定检查点。专用 Engine 工作负载和 mTLS 在线核验原记录、现时撤权、有效期与政策；返回带时间边界的正向证据，不在 A10 消费。Engine 按本地围栏消费决定并持久保存原回执；当前授权下同键重放以该回执为准。撤权时窗、实际受众、报文与跨服务竞争验收仍待联合签认。

**取消跨纪元处理（W1 必签，Engine §4.8）。** 任务中心持久保留取消意图，阻断新派发、续办及新执行授权。恢复先提交导致旧纪元取消明确被拒时，核对原决定无其他在途写入，读回当前 Run；仍可取消才以新纪元、新决定和新键提交。取消先提交则恢复不得推进。命令应答未知时先按原键查证；可单独封闭原决定的签发，按 §4.9C 取得 NOT_RECORDED 后才可重新裁决。RECORDED 含 NOOP 只跟踪停止证据，UNKNOWN 或证据过期不得换键。终态不覆盖；确认运行中超时按候选 408003 处理，未决保持 RECONCILING。

**未绑定取消（W1 必签，Engine §4.5.1）。** 先持久记录取消意图并停止新派发及执行授权，保留原事实读取和取消决定核验。`ACCEPTED` 只登记核对一致的历史绑定，按原运行取消或核对已确认终态；`NOT_ACCEPTED` 才能按未启动收口。未决、证据过期或冲突维持 `RECONCILING`。取消与绑定串行，不能先封闭整个尝试再尝试签发取消。持久档仅在原截止后收到 `UNKNOWN` 附 `start_drained_at` 时可按 Engine §4.5.1 预核对：核对原尝试、`deadline_at <= start_drained_at <= checked_at`、无绑定及无其他需签决定，方可封闭整尝试并按 §4.9C 重新查证。该字段不是未受理证明，不得直接收口；缺证保持待核对。查证不授执行权，确认无需新决定后方可完成排空与关闭。取消决定核验仅允许已核对的历史绑定及当前纪元，不要求恢复原执行资格；撤销执行权不得连带撤销专用查证和必要的取消权。

**原事实与关闭（联评，按 Engine §4.9C）。** 封闭尝试或单个决定时，A10 事实读取按同一范围成对回显 `write_closed_at` 和 `write_expires_upper_at`。W1 首期唯一设计选型为持久围栏（Engine §4.9C 本地设计确认，实施待签、未启用）；严格时限档仅留后续评审，不作首期回退。持久围栏须再核对 Engine `write_sealed_at`，仅在原范围从未登记、无已签发记录且历史完整时可用 `write_scope_empty:true`，不得混档。单决定封闭不阻断后续合法新决定，也不证明整次尝试排空。 任务中心按尝试串行登记写入核验有效期、封闭签发、排空、重新对账和关闭；Engine 须先登记待裁决写再请求 A10，在同一持久围栏内原子裁决状态及回执或拒绝事实。撤权停止新签发并推进原范围封闭，已裁决事实保留，封闭后的未裁决写不得生效。实施生效点、撤权排序及全副本能力仍待权威签验，不推断异步封闭为即时跨域撤权。不得把签发停止或任务终态当作关闭。A10 命令查证按原决定完整坐标授权，不能以尝试级读权代替；只有排空且完成对账才成对回显 `writes_drained_at`、`reconciliation_closed_at`。历史证据缺失、未决提交或时钟不可信时保留正文，不重派。人工结案、工单审计记录或保留期届满均不能单独触发清理。

**逐跳目标：** 控制面受理界面请求 → 任务中心 持久根任务/尝试并绑定模板、版本及定义摘要 → 独立派发大树工作流引擎 → 引擎从流程定义域读取不可变 DSL → 节点经 Identity/授权与受管访问接口逐次验权 → 执行域返回真实运行、结果引用和可信回执 → 任务中心 更新根任务及必要协调状态。流程定义域负责草稿、版本与发布衔接；引擎负责自身运行/节点和检查点；计量域保持全局员工硬额度权威。

目标工作流执行入口、启动/读回/取消/恢复、状态映射、可信节点证明及委托兑换字段须在工作流专项 API 中统一评审。保持根任务 ID 与操作 ID 独立、幂等原键、可信租约/尝试及撤权语义；不新造平行审批、权限或资源目录。原厂商专属运行路由不迁移（含旧节点执行绑定 `readDifyNodeExecutionBinding`，虽路径不含厂商名，仍不迁入目标）；通用连接读取/检查由集成服务提供。

#### 5.0.1 WORKFLOW 受理、派发与读回（现有根任务接口的增量）

- **正式运行：** 仅控制面 `POST /api/v2/workflow-instances` 对外新建标准流程；私有 `startFlow` 复用协调模块内部根任务受理用例，WORKFLOW 命令和绑定待联签；普通 `POST /internal/v1/tasks` 的 `TaskSubmit` 不接受 WORKFLOW，不增加第二个网络写入口。OPEN 分支及 Harness 的 `claim_id`、领取/续约接口不改。服务端从模板、绑定、发布权威读回确切 `workflow_id,version_id,definition_digest,manifest_digest,release_ref`；调用方不能自填这些字段。原子建立流程实例、根任务、独立受理操作以及相互关联，或以可恢复的持久受理意图实现同等单次语义；未建立可读实例不得让 BFF 返回实例 `201`。
- **派发：** 锁定 `input_snapshot_ref`、期限及预算策略，持久建立 `attempt_id` 和仅用于启动的 `dispatch_grant_ref` 后调用[Engine `Start`](<../../大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>)。派发键绑定 `task_id + attempt_id`；异常按原键查证，取得持久引擎回执后才绑定 `run_id`。若先收到节点验权请求但该绑定尚未落库，返回 `409001`，不得暂时放行；引擎可在期限内有限重查，根任务协调继续按原派发键补齐回执绑定。`dispatch_grant_ref` 由 任务中心 权威维护，限定 Engine 受众、任务尝试、工作流版本、输入、用途及期限，**不能兑换网关凭据**。后续节点委托另按 §5.0.3 核验。
- **读回与取消：** 沿用 §4.2–4.3 根任务查询/取消，主动读 Engine 状态及 `run_id + event_seq` 增量事件。引擎 `QUEUED` 不等于根任务已运行；`WAITING` 仅在安全停驻且实际有可办理的权威审批时映射为 WAITING_APPROVAL，否则明确业务等待映射 WAITING_EXTERNAL；W3 活动分支仍保持 RUNNING，多等待并存时待审优先，授权详情分别呈现等待项；取消及待核对优先按既有契约处理，不凭未知事实派发。详细规则见任务中心方案 §4.1（W3 联评，不扩展 W1 枚举）；`CANCELLING` 等引擎证据，`RECOVERY_REQUIRED` 映射既有待核对状态。读回批准结果、结果引用或取消回执后才推进权威任务状态；控制面只收到过滤后的事件和引用。恢复由治理决策触发 Engine Resume，不把现有任务续改误作断点恢复。W1 不新增回调，也不借用 Worker 的 `claims/*/results` 回传。

**联合协议评审入口（尚未定案）：** [Engine API §4.5–4.9](<../../大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>)是本轮候选字段、错误、状态矩阵及配置档的唯一评审正文；当前接口范围和实施口径不变。本轮已把以下技术选择合入 `openapi.workflow-debug-target.v1.yaml` 评审稿（文件名保留，W1 新增分支与 DEBUG 目标分开启用），仍须跨域联签、受众登记及实施，不能仅以 Engine 返回 run_id 作为绑定依据：

- 原派发 `deadline_at` 按 UTC 微秒锁定、不得延长。Engine 按 §4.5.1 共用决策表判定：两档均须截止已到、历史完整、从未受理且无迟到提交；持久档另须 §4.9C 尝试封闭证据。授权失效、历史缺失或读超时不能代替证明。新候选 GET `/internal/v1/workflow-run-dispatch-receipts` 返回原回执及完整不可变 Start 业务绑定。正常或异常收到回执均须核对该 binding，再读 Run 当前坐标后提交唯一绑定；历史绑定与现时执行资格彼此独立。
- **W1 异常收口（待联签）**：成果止写决定由任务中心在原尝试内持久登记，绑定 `task_id,attempt_id,run_id,epoch,purpose,submission_key,commit_key,stop_decision_ref`，其中 `epoch` 为原写入纪元；成果服务仅以专用工作负载和独立受众在锁外验原决定，不要求原写权仍有效。A10 新增待签 `ARTIFACT_STOP_DECISION_VERIFY`，仅成果服务专用身份；严格 JSON 请求含 `phase` 与上述绑定，成功完整回显，附 `policy_revision,checked_at,expires_at`。未登记、坐标不符或当前查证身份无权时不出具证据；原决定一经生效不得被后续执行许可反转。Engine 的 `RECONCILIATION_DECISION_READ` 按 Engine API §4.8 作为 A10 的独立候选阶段，不与命令、运行内容和原派发读取资格互用。根接纳只从 Engine §4.5.3.2 专用视图取得原推进事实，再与同一原成果证明及保护回执比对；根取消与接纳由任务中心自己的围栏裁决。
- **停止决定发现及证据交接（W1 待联签）**：按 Engine API §4.5.3.4, §4.8 增加独立 A10 只读阶段 `ARTIFACT_STOP_DECISION_READ`；请求、响应、专用身份及重查以该节为准。任务中心主动读取 `RECONCILIATION_EVIDENCE`，据原绑定、停止治理事实、原写入意图登记不可逆关闭决定，不等待成果排空；Engine 原坐标重查同一决定，成果侧另验。任务中心按快照引用独立核对原 MCP 与成果 FACT，禁止用普通 Run 投影代替；对账决定绑定快照与原权威证据，`FAILED` 必带安全 `failure_code`，其他为 null。原运行截止后迟到取得排空证明按 §4.8 收口，408003 未登记联签前禁用。A10 对应候选阶段已登记在 `openapi.workflow-debug-target.v1.yaml` 的隔离 `x-w1-joint-review`，未进入活动请求／响应；Engine 视图仍以其专项候选为准，不授新写或恢复权。
- **对账证据、策略与决定竞争（W1 待联签）**：按 Engine API §4.5.3.4、§4.8 独立核验原 MCP 五档状态及完整查证坐标；按原 evidence_ref 精确重读不可变快照，不能以最新快照代替原决定。Definition §2.9 `RECONCILIATION_POLICY` 及 A10 `RECONCILIATION_POLICY_READ` 为独立治理读权，A10 核验持久任务绑定、专用身份和六坐标，回显双摘要，不依赖执行租约、不回调 Definition/Engine。任务中心在尝试围栏串行登记取消和对账决定；签发非取消决定后若收到取消，停止刷新旧决定证据，追踪 Engine 原消费，待严格提交期限及未消费证明齐备才可换决定。Engine 本地取消与终态消费由自身围栏裁决；根接纳单独裁决，根取消先于接纳则不发布。A10 的 `RECONCILIATION_POLICY_READ` 与 `RECONCILIATION_DECISION_READ` 已纳入隔离评审扩展，未进入活动请求／响应；Engine 视图、错误和完整竞争规则仍以两份 API 主分册的候选正文为准，未冻结启用。
- 现有 §5.0.3 授权路径候选增加互斥 `DISPATCH_FACT_READ`（Engine 转交经验证的原任务中心查证者身份，返回原尝试绑定及事实读资格）与 `EXECUTION_READ`（Definition 转交经验证的 Engine 身份及原 run/epoch/version，返回现时调度读资格）。两者只读，不创建许可写入，不签令牌。不得转发原请求的 Bearer、持写锁等待远端或形成递归授权调用；具体报文和错误见 Engine §4.7。
- **W1 必签，未签不得正式派发。** 正常 202、原键重放及应答丢失均先按原尝试查 Engine §2.10，核对 ACCEPTED、完整绑定及回执，再以同一查证专用身份按原 run_id 读 §2.2。A10 按原尝试及当前事实读权判定，不以已绑定 run_id 为前置条件；Engine 核对自己持久的运行归属。只读元数据，不授执行权。两次读回均相符才持久绑定；冲突、缺证、不可见保持待核对。绑定后另验 Definition EXECUTION_READ/VERSION 与 RELEASE INPUT_READ，禁止旧授权回退。
- W1 必签的任务中心私有端口 `POST /internal/v1/workflow-release-inputs/read`，独立正式输入动作与服务凭据；正文 `phase=INPUT_READ,task_id,attempt_id,run_id,workflow_id,version_id,input_snapshot_ref,execution_epoch`，全部必填。响应回显坐标、RELEASE、原双摘要、`input_values` 和 `material_refs`。原绑定及当前执行资格、输入策略均通过才返回。不得复用纯值 DEBUG 端口。W1 首条纯值正式链路在材料读取协议未获准时明确拒绝含材料的正式受理，不静默丢弃材料。
- 绑定之前不准加载执行内容或调度节点。启动 grant 仅用于首次受理及原绑定核对。首次加载、重启及获准恢复重载均按当前运行和纪元核验，恢复使用新纪元；版本走 A10 EXECUTION_READ/VERSION，输入走独立 INPUT_READ，禁止混用或回退旧链。普通 MCP 的正式直连路径不默认走 Identity 节点委托链；原调用查证专用资格不批准新发。RECOVERY_REQUIRED 的取消意图持久保留，待核对未收口不宣告根任务已取消；W1 不把安全 WAITING Resume 用于未知副作用。
- 成果接纳采用[统一成果服务 API 接纳保护责任边界](<../../大树统一成果服务 API 接口详细设计-正式版-V1.0.md>)（完整 A0 报文仍待归档联签）：任务中心在原运行绑定时先锁定不可延长的 accept_before，申请保护前再持久登记 acceptance_id 并引用原截止；取得原保护回执后才允许在根任务事务内提交成功与 ACCEPTED 决定。受影响的原决定在同一围栏关闭为 CLOSED_WITHOUT_ACCEPTANCE；是否同时永久封闭原运行接纳入口，按下述关闭层级判断。未持有确定回执不得成功。成果服务专用只读 GET /internal/v1/artifact-acceptance-decisions/{acceptance_id} 查询原决定；不依赖员工授权、不回调成果服务。期限或超时不是关闭证据；最终关闭事实才允许释放迟到保护。该接口属于跨来源公共候选，已并入 openapi.task-coordination-v1-review.yaml（服务前缀 /internal/v1），不计入现有工作流机器协议五项，标记 JOINT_REVIEW_REQUIRED，待 A0 联签。
- 成果接纳必须核对原运行 SUCCEEDED、原 `result_ref=proof.root_result_ref`、A0 ACCEPTANCE 及精确版本保护，在任务中心权威围栏内持久化原接纳决定。原保护结果未知不换键，不以事实查询或员工读权限代替接纳。
- 对账证据的首次出具、重读和续期按 Engine API §4.8 的 outcome 矩阵；CANCELLED 原取消持续有效时允许刷新，不要求执行权仍有效。A10 `RECONCILIATION_DECISION_READ` 仅例外持久登记安全元数据 `issued_until`，与签发闸及取消同一原尝试围栏，提交后才返响应，关闭闸固化全部已签发证据的期限上界（含丢应答）。不创建或消费业务决定、不改变任务状态。替换旧决定必须按 Engine 严格提交时限、当前未消费查证执行；无法证明继续待核对。其他只读阶段不写入。

**WORKFLOW 根接纳总截止与关闭层级（W1 联签候选）。**

- 首次派发前，任务中心在原尝试记录持久锁定获准的接纳配置修订和用于计算总截止的原值：原不可延长的运行 `deadline_at`、该修订批准的有限 `root_acceptance_grace`、原策略独立适用于接纳的硬截止（无则明确记为空）。候选总截止取 `deadline_at + root_acceptance_grace` 与该硬截止的最早值，未联签或不能按获准档计算不得派发。确认原 `run_id` 时，在绑定事务内比对 Engine §2.10 原派发 `binding.deadline_at` 与原尝试记录，按锁定值落库 `accept_before`，早于首次 Engine 终态证据或成果接纳远程查证。
- 正常绑定、Start 回执丢失后的补绑定及重复绑定都只使用原尝试记录；配置升级、回滚或进程重启不得改用最新配置。原记录缺失、截止冲突或无法验证时保持待核对，不确认绑定、不计算替代截止。已绑定后的补证、重取保护及跨纪元结果核对都复用该总截止，不重新起算。锁定值仅用于总截止计算，不冻结当前资格或撤权规则；若当前政策已阻断接纳，按现时权威事实裁决，不以旧配置放行。运行截止或单次证据过期本身不等于根接纳截止。
- `acceptance_id` 标识一次保护及接纳决定，`CLOSED_WITHOUT_ACCEPTANCE` 永久关闭该 ID，不必然关闭原运行的接纳入口。根取消生效、原接纳资格或成果已证实永久不可恢复，或权威提交点达到 `accept_before` 且尚未 `ACCEPTED` 时，持久封闭原运行接纳入口；即便从未登记 `acceptance_id` 也能按原绑定封闭。关闭时禁止新建决定或迟到接纳；先行 `ACCEPTED` 不改写。关闭并不证明 Engine 已终止或原事实已收口；运行结果未知时继续按原事实查证，不凭关闭发布成果或宣布根终态。
- 接纳资格暂失且仍可能恢复时，按安全规则关闭已受影响的原决定（无原决定则不创建），保留原运行接纳入口及 `RECONCILING`；已确认资格暂失优先于保护回执未知；资格不可判定不冒充确定拒绝。资格在总截止前恢复且从未登记过决定时，按首次申请处理。已有关停的原决定时，只有 A0 已联签允许重取、能确证原决定已关闭且未接纳、且相同原证明及确切版本仍可接纳，才可用新 `acceptance_id` 重新申请，沿用原总截止。未知旧决定只按同 ID 查证；重取不要求旧保护已物理释放，但不得替换原证明、换版本、重派、重跑或重新封存。无获准重取线规时不启用重取，按原截止与终态矩阵处理。

**WORKFLOW 根接纳终态矩阵（W1 联签候选）。** 仅针对 Engine 已持久 SUCCEEDED 的原运行；根任务不直接映射该状态。任务中心在原尝试围栏串行处理根取消、接纳决定、根终态；先前已提交的根终态始终优先且不可修改。原运行成功及原私有封存永远保留，不因根任务未接纳而改写。自原绑定起的总截止及入口封闭不以已知 Engine SUCCEEDED 为前提；Engine 状态未知时不套用下表的根终态裁决。以下“事实已收口”指已确认原运行终态、执行已停止、原调用及写入均已裁决、适用的计量等独立门禁满足；接纳保护响应仍未知时按原 acceptance_id 查证，权威已持久关闭决定并阻断迟到接纳后，保护释放/物理清理为独立事实，不等待其实际完成才收口根终态。

| 根任务当前事实（按顺序匹配） | 原接纳决定处理 | 根任务状态 |
|---|---|---|
| 根终态已提交 | 只查原决定及原终态；不再创建决定 | 原 SUCCEEDED/FAILED/CANCELLED 不变 |
| 根取消先于根终态生效 | 持久封闭原运行接纳入口，不再申请保护；存在未关闭原决定时一并记 CLOSED_WITHOUT_ACCEPTANCE，无 ID 不补造决定 | 事实已收口且关闭确证时 CANCELLED；否则保留取消意图及 RECONCILING |
| 无生效取消，原接纳入口与当前决定均未关闭，当前接纳资格、期限、确切证明及保护均满足，事实已收口 | 同事务持久 ACCEPTED 与根终态 | SUCCEEDED；仅发布原已接纳确切版本 |
| 无生效取消，原接纳已永久不可能（确认执行/接纳资格被拒绝且按原策略不可恢复、确证原版本或保护永久不可用、或原 accept_before 已到且未提交 ACCEPTED） | 同一围栏持久封闭原运行接纳入口；存在未关闭原决定时一并记 CLOSED_WITHOUT_ACCEPTANCE，保留确定原因及原证据，无 ID 不补造决定 | 事实已收口且关闭确证时 FAILED；否则 RECONCILING，直到原事实收口后按当前根取消优先规则再裁决 |
| 无生效取消、尚未到总截止，权威已确认接纳资格暂失但仍可能恢复 | 即使原保护回执未知，也先在任务中心围栏关闭受影响的原决定；无 ID 不补造决定。保留原运行接纳入口，保护事实仍按原 acceptance_id 查证，不重放保护申请或换键 | RECONCILING，不提交接纳或根终态 |
| 无生效取消、尚未到总截止，资格尚不可判定或原保护/权威查证暂不可用、回执未知，且未确认存在应关闭的事由 | 按原键核对，既不换键、也不把未知当作资格拒绝或关闭证据；已关闭的旧决定不重开。达到期限转永久关闭分支 | RECONCILING；不得凭暂时失败判定接纳永久失败 |
| 无生效取消、尚未到总截止，当前接纳资格已确认有效，且旧保护尝试已确证关闭、未接纳，原接纳仍可依法完成 | 仅在 A0 联签允许重取时，按同一原证明、版本集合及原总截止登记后续接纳决定；无旧决定时按首次申请处理，不走重取 | RECONCILING，不重派、不重跑、不重写成果 |

确定失败原因按权威事实映射安全码：资格明确拒绝为 403001（仅原执行/接纳资格，不是员工读权）；原证明版本确证不存在为 404002（对外仍按可见性裁剪）；原保护因不可逆清理关闸或其他确定业务状态永久不可得为 409001；原接纳期限耗尽为仅根任务异步候选 408004，登记联签前禁用。其他确定失败沿用已登记语义映射，未知故障不冒充确定失败。不用 Engine 408003 代表根接纳截止。FAILED/CANCELLED 根任务不发布 artifact_refs，内部保留原证明、关闭及失败事实；根查询仍 200。关闭决定不是根失败本身，必须按上述矩阵验证全部收口条件。该矩阵不扩展根状态枚举，不新增 Engine 命令或正式路径。

上述均待任务中心与 Definition、Identity、Engine、资源/MCP、成果等实际权威分别签认；不得以本候选作为已接通接口或实施证据。

#### 5.0.2 受理调试任务 · `POST /internal/v1/workflow-debug-runs`（新增）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-debug-runs`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |
| `traceparent` | string | 否 | minLength=1；maxLength=256 |
| `tracestate` | string | 否 | minLength=1；maxLength=512 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：现有 Authorization、追踪头、`Content-Type: application/json`、`Idempotency-Key`；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Body | `UUID` | 是 | format=uuid |
| `version_id` | Body | `UUID` | 是 | format=uuid |
| `input_values` | Body | object | 是 | 仅普通 JSON 值；不得把受管材料引用藏在值中。按确切调试投影和材料类型规则验证。 |
| `material_refs` | Body | array<`MaterialRef`> | 否 | 首期仅纯值。允许省略或空数组；非空在持久受理前返回 400003。；maxItems=0；default=[] |
| `scope` | Body | `DebugScope` | 否 | — |

**响应约定**

- 成功响应：`200 data` 回显三项及 `environment_ref,employee_id,version_id,scope,outcome`（员工从原受理意图读回），`outcome=TASK_TERMINAL|PERMANENTLY_REJECTED`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-debug-target.v1.yaml`；原分册的阶段和分支约束仍适用。

调用方仅 BFF 受信身份与真实员工上下文。

无 Path/Query 参数。

Body：`workflow_id,version_id`（UUID）、`input_values`（对象）、`material_refs?`（锁定 Ref 数组，缺省 `[]`）。

以 任务中心专用服务身份及面向 Definition 的原员工受限上下文，调用 Definition §2.9 的调试受理校验只读分支；

此时不要求根任务或派发授权已存在。

重验作者权限、材料、环境和资源范围后，服务端生成受限快照、任务及派发授权；

不进入正式实例、发布或审批入口。

返回 `202 data={operation_id,task_id}`，`Location: /internal/v1/task-operations/{operation_id}`。

同键异参 `409002`，无权限 `403001`，非调试版或不允许调试 `409001`，依赖不可用失败关闭。

试运行不开放未批准外部副作用；

取消及读回走现有任务能力。

**Definition 目标增量（旧整图接口不变）：** Body 可增加 `scope`，缺省为 `GRAPH`，`NODE` 必须给 `node_path`；

改用 Definition §2B.3 的 `debug-projections` 判定输入 Schema 与按范围锁定的依赖。

任务中心在线校验完成前须经 Definition 同一设计态门禁登记受理意图，防止迁入/归档与新调试同时成功；

结果未核对不得释放。

持久化的输入快照、幂等摘要及派发授权均绑定规范化 `scope` 和整版双摘要。

任务中心自行校验沙箱、额度与材料，不能把投影视为授权；

单节点不调度其它节点。

首期目标仅允许纯值 DEBUG；

`material_refs` 只接受省略或空数组。

非空、确需材料的输入或变相携带受管引用，立即返回 `400003`，不登记受理门禁、不创建快照或任务。

BFF 预校验不能替代任务中心对投影的权威校验。

目标 DEBUG 的 `DISPATCH` 响应必须回显持久化的规范 `scope`；

若权威为 `NODE`，Engine 的请求必须显式给出相同节点路径。

原请求省略只允许在权威范围为 `GRAPH` 且入口无歧义时按整图处理；

正式运行禁止携带 `scope`。

Engine 核对授权、启动请求和受控输入快照的范围一致；

任何缺失或不匹配均拒绝，不能回退整图。

纯值 `INPUT_READ` 目标响应也回显已持久范围，仍不得用该入口读取含材料的快照。

门禁私有接线、数据一致性及受众必须联合冻结，缺失时不开放该目标分支。

**调试门禁收口：** `debug-admissions` 的 OPEN/CLOSED 按 Definition API §2B.4 使用同一受理意图、两个稳定键和不可变坐标。

任务中心以调试准入专用受众＋mTLS 调用，两阶段仅 OPEN 传原员工 `X-Task-Delegation`；

投影使用独立投影受众＋同一已登记工作负载及投影委托。

任务中心用持有 OPEN 的原意图、在本域事务内生成任务或永久拒绝；

永久拒绝与任务创建互斥。

根任务终态或永久拒绝与待关闭记录同事务持久化，响应未知不关闭。

仅对 Definition 查证专用受众＋mTLS 提供只读 `POST /internal/v1/workflow-debug-admission-checks`，Body `{workflow_id,admission_id,evidence_ref}`；

证据不是委托；

域、对象或意图不匹配返回 `404001`，权威未终结或不可用返回 `503002/503003`。

原 1.0 整图投影仅用于滚动读兼容，不免除目标启用后的门禁要求。

调试投影按 `dsl_schema_version` 解析依赖；

1.1 单节点校验 `node_dependency_keys` 路径与请求一致、依赖集合恰等于该归因引用，再逐项在线验权。

不从子投影重算整版摘要；

投影不匹配不受理，不回退到整图依赖。

**机器契约（仅目标候选）：** `dashu-ai-services/task/dashu-task/openapi.workflow-debug-target.v1.yaml` 单独声明调试受理、运行判定、调试门禁证据、纯值调试输入读回及 W1 正式发布输入读回（`readWorkflowReleaseInput`）。

两类输入均用 `INPUT_READ`，但用途与受众隔离；

正式输入仅限已绑定运行，见 Engine 专项 API 的 W1 交接及主分册 §6 A13。

目标受理的 `202 data={operation_id,task_id,status:"ACCEPTED"}` 与 BFF 公开回执一致；

内部 `Location` 仍指向任务域。

AUTHORITY 请求使用专用服务身份和 mTLS；

响应回显 `phase` 用于区分契约分支，不把员工委托用于 Engine 调度或输入读回。

**调用示例**

按 `openapi.workflow-debug-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-debug-runs HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "input_values": {}
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: demo_001
Cache-Control: no-store
Location: /internal/v1/task-operations/00000000-0000-4000-8000-000000000001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "00000000-0000-4000-8000-000000000001",
    "task_id": "00000000-0000-4000-8000-000000000001",
    "status": "ACCEPTED"
  }
}
```

#### 5.0.3 核验工作流执行授权 · `POST /internal/v1/workflow-runtime-authorizations`（新增）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-runtime-authorizations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`、`WorkflowCommandDecisionBearer`。 |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |
| `traceparent` | string | 否 | minLength=1；maxLength=256 |
| `tracestate` | string | 否 | minLength=1；maxLength=512 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：认证的专用工作负载（含部署批准的 mTLS）、`Authorization`、`Content-Type: application/json` 和追踪头；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `phase` | Body | — | — | 选择互斥阶段；不同发布档的候选分支见对应机器契约。 适用阶段：全部 |
| `dispatch_grant_ref` | Body | — | — | 原派发授权引用。 适用阶段：`DISPATCH`、历史 `VERSION_READ` |
| `task_id` | Body | — | — | 原任务 ID。 适用阶段：`DISPATCH`、节点阶段 |
| `attempt_id` | Body | — | — | 原尝试 ID。 适用阶段：`DISPATCH`、节点阶段 |
| `workflow_id` | Body | — | — | 原工作流 ID。 适用阶段：`DISPATCH`、历史 `VERSION_READ` |
| `version_id` | Body | — | — | 确切版本 ID。 适用阶段：`DISPATCH`、历史 `VERSION_READ`、节点阶段 |
| `definition_digest` | Body | — | — | 锁定定义摘要。 适用阶段：`DISPATCH` |
| `manifest_digest` | Body | — | — | 锁定清单摘要。 适用阶段：`DISPATCH` |
| `input_snapshot_ref` | Body | — | — | 原输入快照引用。 适用阶段：`DISPATCH` |
| `purpose` | Body | — | — | 原派发用途。 适用阶段：`DISPATCH` |
| `deadline_at` | Body | — | — | 原运行截止。 适用阶段：`DISPATCH` |
| `release_ref` | Body | — | — | 发布引用。 适用阶段：`DISPATCH`，按用途 |
| `budget_ref` | Body | — | — | 原预算引用。 适用阶段：`DISPATCH`，按预算约束 |
| `engine_subject_ref` | Body | — | — | 只能来自已验真的 Engine 服务上下文。 适用阶段：历史 `VERSION_READ` |
| `authorization_ref` | Body | — | — | 指向已持久化的原节点调用意图。 适用阶段：节点阶段 |
| `run_id` | Body | — | — | 原运行 ID。 适用阶段：节点阶段 |
| `node_execution_id` | Body | — | — | 原节点执行 ID。 适用阶段：节点阶段 |
| `execution_epoch` | Body | — | — | 执行纪元。 适用阶段：节点阶段 |
| `invocation_id` | Body | — | — | 原调用 ID。 适用阶段：节点阶段 |
| `resource_version_ref` | Body | — | — | 确切资源版本引用。 适用阶段：节点阶段 |
| `action` | Body | — | — | 资源动作。 适用阶段：节点阶段 |
| `tool_ref` | Body | — | — | 原工具引用。 适用阶段：节点阶段，MCP 必填 |
| `delegation_ref` | Body | — | — | 原委托引用。 适用阶段：`EXCHANGE`、`VERIFY` |
| `credential_id` | Body | — | — | 原凭据标识。 适用阶段：`VERIFY` |

**响应约定**

- 成功响应：`200 data` 返回已核验 `task_id,attempt_id,policy_revision,checked_at`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-debug-target.v1.yaml`；原分册的阶段和分支约束仍适用。

**A10 W1 阶段报文增量（第二阶段联签稿）。** 复用本路径，无 Path/Query、无幂等键。请求与成功 `data` 按 `phase` 唯一判型，拒绝额外或跨阶段字段；下表字段除明确可空者均必填非空，`200 data` 完整回显请求，再附每行响应增量与公共 `policy_revision,checked_at,expires_at`。`epoch` 是原成果写入纪元，`execution_epoch` 随阶段指执行或终态推进纪元，不能互换。认证取真实主体和租户、环境，不收自报员工或转发 Bearer；每行的 mTLS 与专用受众单独登记。

| phase / 实际调用方 | 请求（除 phase 外） | 成功增量与权威判定 |
|---|---|---|
| `DISPATCH_FACT_READ` / Engine 事实身份 | `task_id,attempt_id,reader_subject_ref`；命令模式额外全量提供 `run_id,command_kind,decision_ref`，派发模式三项均禁止 | 完整回显当前模式的查询坐标；`contract_profile,binding` 为原不可变 Start 绑定。分别核验已验证查证者的原尝试或原决定读权，命令核验失败不得降级派发查询。派发模式不要求已绑定；两模式均不要求旧派发授权有效。见 Engine API §2.10、§4.9C。 |
| `EXECUTION_READ` / Definition 执行核验身份 | `read_kind=VERSION,task_id,attempt_id,run_id,execution_epoch,workflow_id,version_id,engine_subject_ref` | 同一 `contract_profile,binding`；Engine 标识从 Definition 验真身份取得。核验当前尝试、授权、期限、纪元与确切版本；INPUT_READ 使用独立端口。 |
| `ARTIFACT_WRITE_VERIFY` / 成果服务写资格核验身份 | `write_phase,task_id,attempt_id,run_id,execution_epoch,lease_owner_ref,input_snapshot_ref,workflow_id,workflow_version_id,purpose=RELEASE,definition_digest,dependency_manifest_digest,manifest_digest,result_write_digest,submission_key,commit_key` | 仅公共字段。`write_phase=CREATE\|UPLOAD_PART\|COMMIT_ACCEPT\|COMMIT_FINAL`。成果服务把已验真的原写方与原坐标送核，任务中心按持久绑定、当前权限、取消、限额及截止核验。Engine 独立证明原意图、实际持租者、纪元和租约；请求回显的成果摘要不是任务中心对原字节的证明。不回调成果服务，四阶段不可互用。 |
| `ARTIFACT_STOP_DECISION_READ` / Engine 停止身份 | `task_id,attempt_id,run_id,epoch,purpose,submission_key,commit_key` | `stop_decision_ref`，只读原持久不可逆决定，重查同坐标回同一决定，不创建、不要求原写权。 |
| `ARTIFACT_STOP_DECISION_VERIFY` / 成果服务停止核验身份 | `task_id,attempt_id,run_id,epoch,purpose,submission_key,commit_key,stop_decision_ref` | 仅公共字段；必须核对同一原决定和现时查证资格，不接收 READ 响应代验。 |
| `RECONCILIATION_POLICY_READ` / Definition 治理核验身份 | `caller_workload_id,task_id,attempt_id,run_id,execution_epoch,workflow_id,version_id` | `purpose,definition_digest,manifest_digest`。调用方标识取 Definition 已验真的任务中心对账身份；不回调 Definition 或 Engine，不要求旧执行权。按[封版后 D2 候选](<../../../../openspec/changes/archive/2026-12-28-workflow-definition-api-joint-contracts/design.md>)，前 3 个引用使用 `WorkflowRef`（1–128 字符 `[A-Za-z0-9_.:-]`），公共 `checked_at/expires_at` 使用 UTC 六位微秒 `Z`。Definition 返回策略时保留原检查时刻，并不得延长原有效截止；任务中心签发终态前验证独立治理证据截止，过期同意图重查。仍为未启用扩展。 |
| `RECONCILIATION_DECISION_READ` / Engine 对账身份 | `task_id,attempt_id,run_id,execution_epoch` | `decision_ref,expected_state=RECOVERY_REQUIRED,outcome,proof_epoch,failure_code,snapshot_ref,snapshot_digest,evidence_refs,evidence_digest`。仅 SUCCEEDED 的原 `proof_epoch` 非空，仅 FAILED 的 `failure_code` 非空；CANCELLED 的两字段均为 null。按 Engine §4.8 核对原快照、权威事实、签发闸和期限。已消费只查原事实，不再出证。 |

**绑定档回显补充。** 按 Engine API §4.9A，`DISPATCH_FACT_READ` 与 `EXECUTION_READ/VERSION` 的成功增量均为 `contract_profile,binding`，不得仅回 `binding`。`DISPATCH` 正向结果也须回显 `contract_profile`，原绑定仍平铺；档位取原尝试持久值，禁止由请求推断。其他阶段不增加此字段。受众联调候选见 Identity §3.4.2a，不能代替实际登记。

`DISPATCH`、`COMMAND_DECISION_VERIFY` 与 `ISSUE/EXCHANGE/VERIFY` 保持现有报文及身份；历史 `VERSION_READ` 非 W1。执行读、成果写证据不得超过原运行截止，治理证据不继承原运行截止、租约或根接纳总截止，仍受各自用途时窗及现时权威许可约束；`checked_at < expires_at`。证据集合的规范编码、时钟误差、实际受众和配置值由 J06 联签，不设无依据默认值。`RECONCILIATION_DECISION_READ` 按原尝试围栏累计 `issued_until`；不因此创建或消费决定。相关治理阶段已在 `openapi.workflow-debug-target.v1.yaml` 的候选扩展中列出，未并入现行 A10 报文联合或启用；静态形状不能证明签发围栏和消费时序。

错误 `data:null`：非法形状/阶段 `400001`，认证 `401001/401002`，可见但无资格或执行纪元失效 `403001`，不可见 `404001`，可见原坐标冲突或尚无原决定 `409001`，权威不可用按 `503001/503002/503003`。失败不提供可消费证据，不代表原副作用未发生。

此接口是 **任务中心在线执行判定（依赖统一权限）**，不签令牌、不写网关预算、不改任务业务状态。W1-J01 首期持久围栏候选的 `DISPATCH`、`COMMAND_DECISION_VERIFY` 正向签发另须在本域按尝试、原决定范围持久累计实际签发有效期上界，与对应范围永久停签互斥；持久事务确认后才返回正向结果，包括重试及响应丢失。不将证据登记冒充任务受理、命令已提交或执行状态推进。当前权限核验在本域短事务之外完成，签发时须保证适用的权威准入顺序及权限有效性；Identity 权威撤权后的新准入不能依赖旧授权或等待异步通知。现有 `checked_at`、`policy_revision` 和证据上界仅为适用证据坐标，单独不能证明跨域撤权与裁决的顺序；已签在途写的授权期限、撤权边界及全副本能力按 Engine API §4.9C 实施签验，无法证明则不启用。已知拒权按拒权处理，依赖不明不发正向证据、不制造未提交证明；独立获准的事实读与停止治理不被执行权撤销自动取消。

**C1/C3 送审落地（2026-12-27）。** 按 [Workflow Engine 设计封版交接](<../../../../openspec/changes/archive/2026-12-27-workflow-engine-api/design.md#待决契约落地结论2026-12-27送审口径不是签认>)，本分册承接的 C1 设计口径为签发/停签互斥、持久累计上界、先登记后验权及撤权排序待签；C3 为 `DISPATCH_FACT_READ`、`EXECUTION_READ/VERSION`、`RECONCILIATION_POLICY_READ` 等阶段读权分立和纯值编码不替代资格登记。责任域须分别提交授权期限与撤权/裁决排序结论，以及实际受众、证书、互斥用法和 VERSION/A13 非生产登记标识；未交前不扩大普通读权、不启用候选阶段、不以形状静态一致当作授权登记。

无 Path/Query；

只读 POST 不需幂等键。

由受信上下文确定租户及环境；

Body 不接受自报员工或受众。

- 节点阶段：`ISSUE`、`EXCHANGE`、`VERIFY`。
- 各阶段调用方和在线证据如下。

| 阶段 | 调用方 | Body 业务字段与在线证据 |
| --- | --- | --- |
| `DISPATCH` | Engine | `dispatch_grant_ref,task_id,attempt_id,workflow_id,version_id,definition_digest,manifest_digest,input_snapshot_ref,purpose,deadline_at,release_ref?,budget_ref?`；核对授权范围、原实例/调试任务和有效尝试。此阶段不要求 `run_id` |
| `VERSION_READ`（仅历史迁移，非 W1 执行读取） | Definition | `dispatch_grant_ref,workflow_id,version_id,engine_subject_ref`；最后一项只能由 Definition 从已验真的 Engine 服务上下文提取。任务中心 从原派发记录恢复并在线核对 Engine 持有者、任务及当前尝试、用途、确切版本、两个摘要与有效期，正式运行另验当前派发许可及发布绑定。不要求 `run_id`，不授予网关或节点执行权限 |
| `ISSUE / EXCHANGE / VERIFY` | Identity | `authorization_ref,task_id,attempt_id,run_id,node_execution_id,execution_epoch,version_id,invocation_id,resource_version_ref,action,tool_ref?`；兑换及验证增加 `delegation_ref`，验证增加 `credential_id`。`tool_ref` 在 MCP 工具调用时必填。`authorization_ref` 必须定位信任 Engine 已持久的节点调用意图（由 Engine 提供引用），不是启动授权。在线检查 任务中心当前派发范围和[Engine 节点调用证明](<../../大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>)、策略与撤权；不信任节点自报事实 |

`DISPATCH` 增加已校验的 `dispatch_grant_ref`、绑定期限；

`VERSION_READ` 增加已核对的 `dispatch_grant_ref,engine_subject_ref,workflow_id,version_id,definition_digest,manifest_digest,purpose,expires_at`；

Definition 核对范围、对象及本域版本摘要后才返回定义。

节点阶段增加 `run_id,node_execution_id,execution_epoch,invocation_id,resource_version_ref,action,employee_id,environment_ref` 与受众绑定，并返回 Engine 证明的 `execution_subject_ref`，供 Identity 与实际持有者交叉核对；

MCP 时回显 `tool_ref`。

发布及调试均不得用历史策略恢复旧权限。

`403001` 已撤权、旧纪元或绑定不符，`404001` 隐藏授权对象，`503002/503003` 所需权威不可用；

无缓存正向许可。

Worker 原 `/internal/v1/worker-runtime-authorizations` 不变；

不得用 `claim_id` 伪装工作流节点。

**DISPATCH 实施约束：** `deadline_at` 与运行截止精确绑定，按 UTC 微秒精度比较；

`expires_at` 为原派发授权有效期，两者均未到期才允许启动。

成功证据回显这两个期限。

原派发迁移 015 增加 `input_snapshot_ref,deadline_at,budget_ref`，审批或调试受理须原子登记，不从 Engine 请求补写；

历史缺失材料的派发不得新启动。

Engine 与 Definition 使用各自的受信 mTLS 及专用服务凭据，启动判定不接受员工委托、节点授权或 Worker claim。

迁移前该私有入口和客户端组件已实现。

旧实现迁移 016 新增仅插入的 `workflow_run_bindings`，由内部派发用例以稳定 `task_id + attempt_id` 摘要键调用 Engine Start，并分别读回操作和运行坐标；

重新验权及父任务锁内复核后才提交。

每个尝试最多对应一条绑定，运行及 Engine 操作均不可跨尝试复用。

目标 DEBUG 恢复绑定须核对 Engine `Run.scope` 与原派发及输入快照的规范范围；

缺失或不一致只进入待核对，不落新绑定，不换键重派。

目标 RELEASE 读回不含范围字段；

旧整图的无范围读回只留给旧链路。

`DispatchPending` 提供有限候选扫描，缺少绑定不代表 Engine 未受理。

不得以绑定替代节点权限；

生产权威装配、调度退避及撤权后历史回执协调仍待联调。

**节点阶段实施约束：** 迁移前原任务判定处理器要求 Identity 独立 TLS 1.3 mTLS 对端和阶段专用工作负载凭据。

在当前租户环境按原尝试查不到绑定时返回 `409 / 409001`，仅允许原尝试有限重查；

不得换键重发。

返回前复查当前派发及 Engine 的精确节点意图；

两次证明须处于可接受时窗且持有者一致，不以新读回延长旧策略判定。

节点去 Engine 使用独立只读证明请求，不转发 Identity 的委托或凭据引用。

组件已实现，未接入生产私有监听或真实节点策略；

本接口不签发凭据、不可替代 Identity 的 WORKFLOW 验收。

**调用示例**

按 `openapi.workflow-debug-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-runtime-authorizations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "phase": "COMMAND_DECISION_VERIFY",
  "kind": "CANCEL",
  "decision_ref": "decision_ref_demo_001",
  "command_key": "command_key_demo_001",
  "command_subject_ref": "command_subject_ref_demo_001",
  "task_id": "task_id_demo_001",
  "attempt_id": "attempt_id_demo_001",
  "run_id": "00000000-0000-4000-8000-000000000001",
  "expected_execution_epoch": "1"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "policy_revision": "policy_revision_demo_001",
    "checked_at": "2026-12-26T12:00:00Z",
    "expires_at": "2026-12-26T12:00:00Z",
    "phase": "COMMAND_DECISION_VERIFY",
    "kind": "CANCEL",
    "decision_ref": "decision_ref_demo_001",
    "command_key": "command_key_demo_001",
    "command_subject_ref": "command_subject_ref_demo_001",
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "expected_execution_epoch": "1"
  }
}
```

##### 5.0.3.1 读取纯值调试输入 · `POST /internal/v1/workflow-debug-inputs/read`（候选）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-debug-inputs/read`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`WorkflowDebugInputBearer`。 |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |
| `traceparent` | string | 否 | minLength=1；maxLength=256 |
| `tracestate` | string | 否 | minLength=1；maxLength=512 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `run_id` | Body | `UUID` | 是 | format=uuid |
| `execution_epoch` | Body | `WorkflowEpoch` | 是 | 正十进制 int64 字符串，语义校验上界。；maxLength=19 |
| `phase` | Body | `INPUT_READ` | 是 | — |
| `task_id` | Body | `Ref` | 是 | minLength=1；maxLength=1024 |
| `attempt_id` | Body | `Ref` | 是 | minLength=1；maxLength=1024 |
| `workflow_id` | Body | `UUID` | 是 | format=uuid |
| `version_id` | Body | `UUID` | 是 | format=uuid |
| `input_snapshot_ref` | Body | `Ref` | 是 | minLength=1；maxLength=1024 |

**响应约定**

- 成功响应：`200 data` 回显上述六个字段及不超过 1 MiB 的 `input_values` JSON 对象，不返回员工、配置和材料。

**行为与补充说明**

- 补充表来源：`openapi.workflow-debug-target.v1.yaml`；原分册的阶段和分支约束仍适用。

调用方为 Engine。

使用 TLS 1.3 双向认证、已验证的专用客户端叶证书及在线核验的短期 `INPUT_READ` 服务凭据。

仅接收 `Content-Type: application/json`，不接收查询参数、`Idempotency-Key` 或员工委托。

请求正文最多 16 KiB，只含 `phase=INPUT_READ`、`task_id`、`attempt_id`、`workflow_id`、`version_id`、`input_snapshot_ref`。

租户、环境及持有者取自身份权威，不接收启动授权或正文自报身份。

身份查证使用 Identity 候选 `POST /internal/v1/identity/workflow-input-verifications`，由 任务中心 独立 mTLS 客户端发送实际已验证 Engine 叶证书摘要及短期凭据。

迁移前固定受众 `governance:INPUT_READ`；

Identity §3.4.2a 的单一目标候选 `dashu-task:INPUT_READ` 不足以证明 DEBUG 与 RELEASE 隔离。

按主分册 §6.2 提议分用途登记受众及独立核验客户端，待三方联签，不允许共用或失败回退。

严格核对证书回显和剩余时效，不缓存。

认证成功不代替原派发的输入策略；

该客户端已实现，生产监听、可信凭据登记及在线业务策略仍待联调。

任务中心 仅在自有主库按原尝试关联纯值 `DEBUG` 快照，在线检查输入读权限后复核撤销、尝试、状态和截止，不支持正式输入及含材料的快照。

拒绝范围、过期、撤权、歧义或缺失时统一 `403 / 403001`；

格式错误为 `400 / 400001`，权威不可用为 `503 / 503003`。

均禁止缓存，失败不返回输入。

Engine 校验回显和有界正文，不跟随重定向或重发；

凭据获取与调用共享 6 秒预算。

组件协议已实现、未冻结，生产监听、实际身份与策略装配及跨进程验收仍开放。

迁移前部署入口为 `governance-api -workflow-input -addr <私网或回环地址:端口>`，不与公用、任务、报表或本地模拟模式混挂；

附加 `-check-workflow-input` 仅检查同一套装配，不启动监听。

迁移前专用挂载配置前缀为 `GOVERNANCE_WORKFLOW_INPUT_`：`DSN_FILE`、`ENGINE_SHA256`、`ENGINE_CA_FILE`、`SERVER_CERT_FILE`、`SERVER_KEY_FILE`、`IDENTITY_ORIGIN`、`IDENTITY_CA_FILE`、`IDENTITY_CLIENT_CERT_FILE`、`IDENTITY_CLIENT_KEY_FILE`。

入站服务、Engine 调用及 Identity 出站身份须使用不同叶证书；

快照库角色按 `grant_workflow_debug_input_reader.sql` 限定到强制 RLS 的表及必要列。

默认构建缺生产 `INPUT_READ` 对象策略工厂，不读取挂载、不连接数据库、不监听；

装配检查成功也不代表跨进程读取或撤权已通过。

- §3 的预占、上游准入、结算和对账继续按真实 `invocation_id`，工作流候选渠道 `WORKFLOW` 按版本化扩展归因，记录可授权关联的运行和节点而不另增账本；历史 `DIFY` 保留原义。节点结果由 Engine 受管引用提供，任务中心 校验来源、运行绑定并挂接到现有可读任务成果；不经 `claim` 假造 Worker 结果。现有成果写入若只有 Worker 形状，扩展独立工作流来源分支后再开放，不在 W1 前承诺已支持。

<a id="harness-execution-plan"></a>

**调用示例**

按 `openapi.workflow-debug-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-debug-inputs/read HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "phase": "INPUT_READ",
  "task_id": "task_id_demo_001",
  "attempt_id": "attempt_id_demo_001",
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "input_snapshot_ref": "input_snapshot_ref_demo_001",
  "run_id": "00000000-0000-4000-8000-000000000001",
  "execution_epoch": "1"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "phase": "INPUT_READ",
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "input_snapshot_ref": "input_snapshot_ref_demo_001",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "execution_epoch": "1",
    "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "contract_profile": "BASELINE",
    "input_values": {}
  }
}
```

### 5.6 后台执行读回与 Harness 执行清单 V1

执行读回认证组件可接入 `IdentityWorkerRuntime.AuthenticateWorkerExecutionRead`：从已验真的读回连接提取叶证书指纹，从路由提取用途与领取坐标，在线调用 Identity 的现有验证入口。只读凭据与 `workerRuntime` 的报文及存储分离；验真后仍由当前任务权威核对领取和精确配置。详见 Identity 契约 §3.4.1。此组件不改变现有生产启动默认值。

**实现边界：** 双端计划结构、快照摘要、制品发布绑定校验和能力门禁已落地；正式计划来源、受管 Harness 运行时和工具调用端到端验收仍未装配，不开放生产流量。未获确认的 Worker 能力默认拒绝。以下读回均由 任务中心 提供，独立于[§4.12 后台协调](#worker-coordination)。Worker 读回配置以后如何通过沙箱内一次性执行入口调用 SDK，见[Harness Worker 技术方案 §3.1–3.4](<../../../../01-现行技术方案/Harness Worker 技术方案-正式版-V1.0.md#harness-adapter-contract>)；那是部署单元内部契约，不增加 任务中心 或 Worker 的 HTTP 路由。

| 方法和路径 | 受众 | 参数与回执 |
|---|---|---|
| `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding` | `taskRecovery` | 查询 `claim_id`、`epoch`；读回当前租约、主体、环境、泳道和生效配置引用。 |
| `GET /internal/v1/runtime-configs/{id}/versions/{version_id}` | `runtimeRead` | 后台读取使用 `phase=EXECUTE`，并携带 `digest`、`task_id`、`attempt_id`、`claim_id`、`epoch`；目标 P0-BG 必须读回生效配置 v2 和完整 `harness_plan`；旧无计划版本仅保留原兼容档。 |

目标 P0-BG 领取、执行绑定及锁版配置的 `effective_runtime_config_ref` 均须为同一 v2 引用，基础配置版本不受限制；缺计划、错版本、错摘要或资源非空均拒绝。两个受众不可混用。目标档明确区分 `WORKER_DIRECT` 与 `IDENTITY_PROXY`：Go 宿主在 `STARTED` 获受理后、模型委托签发前，按 Identity §3.4.1a 分别取得绑定自身叶证书及原四元组的读凭据；任务中心在线验真并核对实际读者、当前领取及配置。旧试点 Identity 代读不构成目标档 Worker 的准入，`CONFIRM` 和 `LOCAL` 不继承此档。目标 `readEffectiveRuntimeConfig` 仅接受 `EXECUTE`；已受理尝试不因原预览到期拒绝读回，仍独立复验现时租约、锁版配置、发布围栏和权限。预览解析版本、权限、运行能力和预算依据，启动时复验同一快照。领取只返回锁定输入和配置引用，不返回模板正文、制品地址、工具端点或供应商凭据。配置变化需重新预览或按治理恢复，不使用 `latest`、不清空选集、不降级为纯文本；控制面不转发模型流量。

`harness_plan` 字段如下，`Ref` 沿用 [§4.12](#worker-coordination)；不包含裸路径、命令、任意 URL 或明文凭据。

| 字段 | 类型 | 语义 |
|---|---|---|
| `schema_version` | `1` | 未知版本拒绝。 |
| `runtime_profile_ref` | `Ref` | 锁定 Harness 版本、接口能力和沙箱配置，须匹配 Worker 已部署的运行配置。 |
| `platform_prompt_ref` | `Ref` | 平台发布的系统指令，员工不能覆盖。 |
| `enterprise_template_ref` | `Ref` 或 `null` | 由已获批运行配置和任务类型决定；首批不接受员工提交任意模板引用。 |
| `template_vars` | 键到 `string`、`integer`、`boolean` 的映射 | 服务端按模板制品中的类型、长度、允许值和来源规则解析；无变量为 `{}`。拒绝缺项、多余键、类型错误，不填凭据、个人敏感信息或自由文本。 |
| `builtin_tool_keys` | 去重字符串数组 | 当前仅接受 `[]`，不开放默认 Shell、文件写入、任意网络或外部写操作。 |
| `artifact_fences` | `BindingFence[]` | 按运行时配置、平台提示词、企业模板（若有）的顺序给出精确资源引用、发布绑定 ID 和代次，与可计量模型/工具围栏分开。 |

用户指令沿用 `input.instruction`，材料沿用 `input.material_refs`，Skill、Plugin 和 MCP 的版本与选集沿用 `runtime_resources`、`resource_ref`、`tool_keys`；依赖不能扩大工具选集。无计划配置沿用原 `v1` 摘要；带计划使用配置版本 `v2`（不同于清单版本 `1`）。`v2` 为 Go JSON 协议投影的 SHA-256：域 `harness-plan-config-v2`，范围按租户、环境、员工、泳道排列；投影覆盖配置、清单与预览有效期，引用的摘要字段置空。设备由 任务中心 在数据库中核验，不作为 Worker 摘要输入。摘要不替代实时权限核验，两端使用同一固定测试向量。

**REL-05 首批单模型规则：** 预览、启动事务及领取事务均拒绝已启用企业上下文、材料、企业模板或工具的配置；已启用项不裁剪为无选项。任务配置权威保存经校验的有效执行选择；不能区分未启用与未知时不派发。任务中心向原 `runtimeRead` 调用者回 `200` 前，在线核对原领取与资源发布权威提供的确切 `platform_prompt_ref`、`binding_id`、`generation`、当前阻断和权限。部署权威的原不可变登记包含 `platform_prompt_ref`，该 Ref 必须匹配计划，且预检必须对应实际批准宿主制品的只读字节。Worker 不通过目录下载提示词。首次登记 `EXECUTE` 及后继模型逐次验权仍复核同一发布围栏，不把 `200` 配置读回当作后继授权。

**装配与执行要求：**

1. 正常领取回执已确认且无歧义时直接按 §4.12 报 `STARTED`（表示接受执行准备，不表示已调用模型或工具），事件接纳事务检查当前有效领取、租约、持有者、纪元及取消状态；受理后按独立受众读回执行绑定和配置，校验主体、项目、环境、泳道、任务、尝试、领取和 `epoch`。领取确认即开始独立续租，不因准备阻塞。仅回执未知、重启、冲突或需要现时查证时查询原领取；重放历史 STARTED 回执不得当作当前资格。不得超出租约执行。该精简不改变字段、路由、读回受众及错误语义。
2. 材料、模板和 Skill 仅从受管入口按确切版本读取、核对摘要和可见性；Skill 以只读方式加载，不从互联网安装，不执行制品脚本。首批拒绝需要动态安装或执行插件代码的任务，不静默跳过。隔离任务目录，关闭宿主默认插件、工具自动发现及不受管出口。SDK 无法关掉默认工具、分离消息角色或强制拦截调用时不得进入试点。
3. 平台系统指令优先；获批的企业模板按规则单次渲染变量，不执行表达式、不二次渲染、不把自由文本拼入系统模板。员工指令作为用户消息；材料、Skill 内容和工具结果不升格为系统指令。提示词不授予权限。
4. 只注册所选版本的 MCP 工具；模型、工具和内置能力从受控入口调用，逐次校验租约、主体、配置、精确目标、调用标识、实时策略、审批和预算。供应商凭据不下发 Worker/Harness；短期凭据仅限目标受众，不进入提示词、日志或工作目录。
5. 审计只记录任务、尝试、领取、配置/制品引用、工具键、调用标识、决策和结果引用等；默认不记录提示词正文、材料或工具结果。Worker journal 仅持久保存必要的恢复关联及其直接发起的外部写入意图，不复制任务、计量、成果权威记录；出站模型调用仍须保留原调用关联，明确无副作用且不计费的普通只读 MCP 不新增逐次持久写入意图（审计及运行时门禁不变）。恢复日志中的锁定输入 `instruction` 应限制访问和保留期限，不追加渲染结果或制品正文。

**失败与验收：** 非法变量、运行时能力不足或工具未获准在预览给出可修正问题；执行期发现则禁止调用。版本、摘要、绑定或 `epoch` 不符时拒绝装配并记录脱敏原因。撤权、取消、租约无效或权威未知时阻止新调用；可尝试停止运行时。无副作用的安全操作可在原有效租约内按原键重试，但一次性 Harness 启动描述不重传、不重启原领取；结果未知按原调用标识查证，不重放、不伪造终态。权威确认恢复条件后新领取必须新建 run_key 及隔离实例，即使 attempt_id 不变。先在专项泳道验证「用户指令 + 企业模板 + 无脚本 Skill + 只读 MCP 工具」和材料读取，再评估显式选择模板、可执行插件和受审批写工具。真实运行验收须覆盖提示词角色、精确加载、选集和依赖扩权、默认工具泄漏、摘要篡改、旧/未知版本、跨租户、开跑前/调用前撤权、取消后的未知回执及同键不重复执行；未验证前不开放试点流量。


## 原 §7.0.1 任务授权内部模块

| 边界 | 职责与限制 |
|---|---|
| 任务授权模块 | 拥有独立决策模型、规则及按需定义的事实查询端口。提供准入、执行、成果读权三个用例，区分允许、明确拒绝与无法判定；后两种均失败关闭。不写任务状态、不签发凭据、不预占或结算。 |
| 任务协调器 | 负责受理、状态机、执行尝试、领取和结果回执；在业务时点消费判定结果，不复制规则。预览不等于提交许可；领取持久化前不能签发该次执行凭据，过期不等于已具备安全恢复证明。 |
| 外部事实适配器 | 将身份、发布、材料、计量及成果各自权威的事实映射为模块自有类型；按最小权限调用所属模块契约，不直查跨域表、不复制外域数据。包依赖由适配器指向端口，授权模块不导入其他模块的实现和内部 DTO；启动层负责注入。 |

实施优先复用 `TaskEligibilitySource`、`TaskMaterialSource`、`RuntimeSource` 和现有领取、结果契约，在边界适配调用类型，不复制一套业务规则。任务协调器沿用自身持久化；不新增授权总库或独立 Task Authority 微服务。进程内装配为目标路径，必需事实依赖须显式配置并核验就绪。未设置模式或显式 `remote` 时，必须配置 `GOVERNANCE_TASK_AUTHORITY_ORIGIN` 并满足既有私有 mTLS 桥接门禁；显式 `in-process` 不接受远程桥接配置，由部署组合根注入绑定租户、环境和通道的正式资格、材料、发布、领取及成果事实端口并通过就绪探测。默认受管启动入口未注入该组合根，进程内模式会在监听前报 `in-process task authority has no deployed fact owners`。两种模式均不取消联机核验，不静默切换或降级放行。跨进程继续遵守既有 mTLS 与调用范围约束。

首期限定 P0-BG：平台账号、单模型 `BACKGROUND`、`runtime_resources=[]`。先验证真实准入和精确发布版本；已持久化的领取再按 Identity 契约 §3.4.1 接 WORKER/TASK 委托、兑换和在线判定，平台密码来源正式可签发单独核验。最终用同一 `task_id` 串联来源、受理、领取、真实模型调用、预占结算和授权成果回读；补验撤权、旧租约、跨账号读回和重试不重复扣费。隔离通过不得标记为真实链路通过。

## 消费者映射与收敛要求（原 §7.3）

**任务协调（P0）**：使用同名控制面 TaskInput/TaskSubmit、Task/TaskOperation、Claim、TaskEvent 等版本化结构，旧 OPEN/WAITING_REVIEW/CANCELLING 映射以任务权威状态为准，非机械重命名或 BFF 猜测。预览只读，提交校验 `preview_digest`、确切材料版本、授权与预算、执行位置，任务与操作独立 ID。`POST /tasks` 和 continuations 返回 `202 {operation_id,status,task_id}` plus `Location: /internal/v1/task-operations/{operation_id}`；不得继续使用 `GET /tasks/{task_id}?operation_id=...` 旧查证地址。任务列表、操作读取、事件读取和领取查询见 §4.0，按实际装配验收；成果索引、模板准确版本与推荐、流程发起/查询/确认材料/退回重提、派发核对及待办按各自契约核对，不由任务列表替代。任务级事件序号独立于单执行纪元；按快照水位与游标恢复。模板版本、材料摘要及审批策略锁定；任一有权负责人批准当前材料即通过，其余办理失效；任务协调复核并单次派发，迟到批准/旧材料/重复回执不放行。核对派发不得另起派发。单独额度预检仅为按需只读候选，按 §6.2 维护唯一请求口径，不是预览或提交的独立前置请求。预览和提交仍分别按其契约校验预算；预检回执不代替 §4.7.1 的根预算准备或实际出站预占。控制面 1.0.10 的 TaskInput 已使用基础 `runtime_config_ref` 及显式 `runtime_resources`（每项 `kind,resource_ref:{id,version_id,digest},tool_keys`）；两端以锁定配置和明确选集核对，空数组不装配，预览和确认摘要均包含选择，禁止静默添加、代选或降级。成果字节、票据由制品域负责，BFF 不转存。任务中心复用原任务协调持久组件，不建重复任务表，不再经综合治理服务转接。

**P0-BG 逐跳验收契约（单模型，非接口数量验收）**：本表为首条真实后台任务的实测计划，不新增公开路由。TaskBFF 签发、只读验真和来源登记按身份契约 §3.4.3a、§3.4.4、§3.5 的目标线规同步切换；旧私有报文只限隔离试点。合并预占与首次发送权交由计量 §3.4.1 的目标 `POST /internal/v1/usage/invocations/{invocation_id}/reservation-admissions`；计量和 Higress 联验前不开放。使用独立验收租户/env/lane、受管隔离身份、一个确切模型和 `runtime_resources=[]`。

| 顺序及责任方 | 既有入口／权威回执 | 必须保留的验收证据（脱敏） |
|---|---|---|
| 1. 桌面 → BFF → 任务中心 | `POST /api/v2/task-drafts/preview` → `/internal/v1/task-drafts/preview`；锁定 `effective_runtime_config_ref`、`preview_digest` 和精确费率/执行上限 | 预览可执行、无新任务或预占；错误配置或未知预算拒绝 |
| 2. 持久受理 | `POST /api/v2/tasks` → `/internal/v1/tasks`；`TaskSubmit` 锁原预览；目标链路先取得 Identity 已持久化的匹配 `task_id` 和有效格式的 `origin_ref`，再在任务事务中保存原样 `origin_ref`、尝试、原键、操作和审计意图，才提交队列可见性。仅含 `task_id` 的旧回执、缺字段、错绑、失败或结果未知均不得使目标任务可领取；按身份契约 §3.5 用原任务和原来源核对，不换键、不补造引用。该引用不是执行授权 | 202 仅受理，`task_id=task_01`、`operation_id=op_01` 独立；内层 Location `/internal/v1/task-operations/op_01`，外层 `/api/v2/task-operations/op_01`；重启/丢回执同键同参只恢复原记录，异参 409002 |
| 2a. 根预算门禁（首次可执行派发前） | 任务中心按 §4.7.1 在持久受理且获准依据确定后，向计量申请准备适用根预算；仅在账户可用或权威策略明确不适用时开放可执行派发及领取。队列可见不等于可领取。 | 保留原准备标识、根任务、预算依据版本及权威结果；失败、未知、查无记录均阻止派发，按原标识查证，禁止换键重建或以预检代替。准备及查证候选报文见 §4.7.1，待会签。 |
| 3. Worker 领取 | `POST /internal/v1/worker-claims`（仅工作负载），确认后直接 STARTED，异常时按原 claim 查证；以 `taskRecovery` 读 `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding`，`runtimeRead` 读 `GET /internal/v1/runtime-configs/{id}/versions/{version}?phase=EXECUTE` | 匹配 task/attempt/claim/epoch、worker、锁定配置及实际租约；错主体、旧纪元拒绝；STARTED 先于 PROGRESS |
| 4. Identity 委托及兑换 | `POST /internal/v1/identity/runtime-delegations`、`POST /internal/v1/identity/gateway-token-exchanges`，WORKER/TASK 线规见身份契约 §3.4.1 | 持有证明、委托/凭据 ID、实际受众、策略版本、截止；不含 token；旧领取或撤权后不能换取凭据 |
| 5. 受管网关验权及计量 | 同一 `invocation_id`：Higress 第一次调用 Identity `/gateway-token-verifications`（Identity 读 `/internal/v1/worker-runtime-authorizations`）→ 一次向计量申请并原子取得预占与首次发送权（计量 §3.4.1 目标）→ Higress 第二次在线复核同一绑定 → 独立持久提交 `SEND_INTENT` → 单次出站。旧 `/reservations`、`/admissions` 的分步用法仅限试点，不作目标或超时降级 | 实际模型、发布 Fence、能力世代、调用槽、预占、dispatch、请求摘要；权限/额度/准入未知均零新发送。上游真实调用日志只能留脱敏关联号，不保留正文、令牌 |
| 6. 执行及终态 | Worker 锁定真实 Harness/SDK 运行，经受管网关出站；计量依原 invocation 可信回执结算；Worker `/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/events`、`/results` | 按 §4.12 核对完整调用集合与计量事实、实际模型用量、原费率版本、单一账本结算、可信成果版本/摘要及当前纪元终态；断流未知保留 HOLD、进入 RECONCILING，不伪造 FAILED 或零用量 |
| 7. 桌面查证与成果读取 | `GET /api/v2/task-operations/{operation_id}`、`GET /api/v2/tasks/{task_id}`、`/events`、`/artifacts`，由原领域返回权威快照及页；`POST /api/v2/artifacts/{artifact_id}/access-tickets` 取指定版本和动作票据后直读制品权威 HTTPS 入口 | 操作/任务状态分别校验，按 snapshot_sequence 续读，实际读到与成果摘要一致的字节；同键有效票据不延长，过期、跨主体与撤权拒绝，读依赖失败不返回空成果列表 |

P0-BG 和 P0-LOCAL 的成果读取统一使用控制面 V1.0.10 §3.4：签发绑定 `artifact_id/version_id/digest/action`、真实主体、环境，试点 TTL 不超过 5 分钟，以制品域返回的 `expires_at` 为准。实际 HTTPS 入口、认证绑定与流中撤权检测必须由制品域在验收环境配置并记录；在其真实实现缺失时不放行该步，不造 URL、不用对象存储裸预签名链。生产 TTL 及流中检测 SLA 留待制品域冻结。

未知结果交接：任务中心负责人负责原 operation/task/attempt/claim 状态和恢复，计量域负责原 invocation/reservation/dispatch 与账本，网关负责实际发送意图及上游回执，Identity 负责撤权事实，制品域负责成果可见性；当班运维按 X-Request-ID 或原业务 ID 协调。无法从原标识获得可信终局、确认窗口超期或证据矛盾时升级具名人工对账；仍保留未决记录和占额，不换键重跑或重新扣费。具体人工时限与生产留存由各域责任人确认，BFF 无对账主责。P0-LOCAL 只替换第 3–4 步为受管设备领取及桌面原生凭据，另验原生 SDK 与断线处置，不复用 P0-BG 租约或通过结论。

| 原模块 | 控制面 operationId | 外部方法/路径（省略 /api/v2） | 私有目标（省略 /internal/v1） | 对照原设计 |
|---|---|---|---|---|
| 任务协调 | `listTasks` | `GET /tasks` | `GET /tasks` | 已有实现和评审 OpenAPI，详见 §4.0；正式装配另验 |
| 任务协调 | `previewTask` | `POST /task-drafts/preview` | `POST /task-drafts/preview` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `startTask` | `POST /tasks` | `POST /tasks` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `getTask` | `GET /tasks/{task_id}` | `GET /tasks/{task_id}` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `getTaskOperation` | `GET /task-operations/{operation_id}` | `GET /task-operations/{operation_id}` | 已有实现和评审 OpenAPI；按同一操作 ID 查证，正式装配另验 |
| 任务协调 | `listTaskEvents` | `GET /tasks/{task_id}/events` | `GET /tasks/{task_id}/events` | 已有实现和评审 OpenAPI，详见 §4.0；逐页验权、固定水位须实测 |
| 任务协调 | `cancelTask` | `POST /tasks/{task_id}/cancellations` | `POST /tasks/{task_id}/cancellations` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `continueTask` | `POST /tasks/{task_id}/continuations` | `POST /tasks/{task_id}/continuations` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `claimTask` | `POST /tasks/{task_id}/claims` | `POST /tasks/{task_id}/claims` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `getClaim` | `GET /tasks/{task_id}/claims/{claim_id}` | `GET /tasks/{task_id}/claims/{claim_id}` | 已有 LOCAL 实现和评审 OpenAPI；独立验证设备及领取绑定 |
| 任务协调 | `renewClaim` | `POST /tasks/{task_id}/claims/{claim_id}/renewals` | `POST /tasks/{task_id}/claims/{claim_id}/renewals` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `recordClaimEvent` | `POST /tasks/{task_id}/claims/{claim_id}/events` | `POST /tasks/{task_id}/claims/{claim_id}/events` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `completeClaim` | `POST /tasks/{task_id}/claims/{claim_id}/results` | `POST /tasks/{task_id}/claims/{claim_id}/results` | 原有语义，须收敛字段/门禁 |
| 成果服务（迁移目标） | `listTaskArtifacts` | `GET /tasks/{task_id}/artifacts` | 成果服务 `GET /internal/v1/tasks/{task_id}/artifacts` | BFF 直查成果域；任务中心提供同尝试终态事实，不持有第二份成果列表 |
| 任务协调 | `listTemplates` | `GET /workflow-templates` | `GET /workflow-templates` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `getTemplateVersion` | `GET /workflow-templates/{template_id}/versions/{version_id}` | `GET /workflow-templates/{template_id}/versions/{version_id}` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `recommendTemplates` | `POST /workflow-templates/recommendations` | `POST /workflow-templates/recommendations` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `listFlows` | `GET /workflow-instances` | `GET /workflow-instances` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `startFlow` | `POST /workflow-instances` | `POST /workflow-instances` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `getFlow` | `GET /workflow-instances/{workflow_instance_id}` | `GET /workflow-instances/{workflow_instance_id}` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `confirmMaterials` | `POST /workflow-instances/{workflow_instance_id}/material-confirmations` | `POST /workflow-instances/{workflow_instance_id}/material-confirmations` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `resubmitFlow` | `POST /workflow-instances/{workflow_instance_id}/resubmissions` | `POST /workflow-instances/{workflow_instance_id}/resubmissions` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `reconcileDispatch` | `POST /workflow-instances/{workflow_instance_id}/dispatch-reconciliations` | `POST /workflow-instances/{workflow_instance_id}/dispatch-reconciliations` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `listTodos` | `GET /todos` | `GET /todos` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `getTodo` | `GET /todos/{todo_id}` | `GET /todos/{todo_id}` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |
| 任务协调 | `getTodoCount` | `GET /todos/count` | `GET /todos/count` | 已有目标 OpenAPI 评审契约；冻结与实际装配见主分册 |

## 机器可读详细契约与路由清单

目标 OpenAPI 由任务中心所属契约维护（请求/响应 Schema、头、错误与固定示例）；不以迁移前工程为目标协议。路径均以 `/internal/v1` 为前缀，原厂商废止路由不迁入目标。

| 任务中心目标评审 OpenAPI 文件 | 方法与路径 |
|---|---|
| [openapi.task-coordination-v1-review.yaml](<../../../../../dashu-ai-services/task/dashu-task/openapi.task-coordination-v1-review.yaml>) | `GET /tasks`<br/>`POST /tasks`<br/>`POST /task-drafts/preview`<br/>`GET /tasks/{task_id}`<br/>`GET /task-operations/{operation_id}`<br/>`GET /tasks/{task_id}/events`<br/>`POST /tasks/{task_id}/cancellations`<br/>`POST /tasks/{task_id}/continuations`<br/>`POST /tasks/{task_id}/claims`<br/>`GET /tasks/{task_id}/claims/{claim_id}`<br/>`POST /tasks/{task_id}/claims/{claim_id}/renewals`<br/>`POST /tasks/{task_id}/claims/{claim_id}/events`<br/>`POST /tasks/{task_id}/claims/{claim_id}/results`<br/>`GET /workflow-templates`<br/>`GET /workflow-templates/{template_id}/versions/{version_id}`<br/>`POST /workflow-templates/recommendations`<br/>`GET /workflow-instances`<br/>`POST /workflow-instances`<br/>`GET /workflow-instances/{workflow_instance_id}`<br/>`POST /workflow-instances/{workflow_instance_id}/material-confirmations`<br/>`POST /workflow-instances/{workflow_instance_id}/resubmissions`<br/>`POST /workflow-instances/{workflow_instance_id}/dispatch-reconciliations`<br/>`GET /todos`<br/>`GET /todos/{todo_id}`<br/>`GET /todos/count`<br/>`GET /tasks/{task_id}/attempts/{attempt_id}/execution-binding`<br/>`POST /worker-claims`<br/>`GET /worker-tasks/{task_id}/claims/{claim_id}`<br/>`POST /worker-tasks/{task_id}/claims/{claim_id}/renewals`<br/>`POST /worker-tasks/{task_id}/claims/{claim_id}/events`<br/>`POST /worker-tasks/{task_id}/claims/{claim_id}/results`<br/>`POST /worker-runtime-authorizations`<br/>`GET /task-materials`<br/>`POST /quota-prechecks`<br/>`GET /artifact-acceptance-decisions/{acceptance_id}` |
| [openapi.runtime-config-v1-review.yaml](<../../../../../dashu-ai-services/task/dashu-task/openapi.runtime-config-v1-review.yaml>) | `POST /runtime-config-resolutions`<br/>`GET /runtime-configs/{config_id}/versions/{version_id}`<br/>`POST /interactive-runtime-config-resolutions`<br/>`POST /interactive-runtime-sessions/{session_id}/closures`<br/>`POST /non-task-runtime-config-checks` |

以上为本附件基础目录。另有 [Worker 后台目标档机器稿](<../../../../../dashu-ai-services/task/dashu-task/openapi.worker-task-background-target-v1-review.yaml>)，五项同宿主同路径替位见主分册 §2.1，仍按原持久档选契约，不新增或并挂路由；[计量交接机器稿](<../../../../../dashu-ai-services/task/dashu-task/openapi.task-metering-handoff-v1-review.yaml>) 的 11 项按实际接收宿主列于主分册 §2.2，不能归并为任务协调的挂载表。

`/non-task-runtime-config-checks` 在目标中只处理受管 `INTERACTIVE` 分支，原厂商节点分支不迁入；新工作流使用 §5.0.3 和 Engine 实际节点证明。标准流程创建只按独立大树引擎的确切版本受理。

**待冻结：** 工作流五项联评候选见 §5.0.3 和主分册 A09–A13。上表的任务来源材料、额度预检及成果接纳决定均已有评审契约，未联合冻结，不注册服务路由。真实计量额度由计量服务提供，成果保护由成果服务持有。跨引擎任务以持久父子关系及原等待键关联权威结果，不复制 Engine 节点状态。人工补参、审批及子任务由任务中心核验办理结果并形成一次有效决定；W3 活动分支在原纪元消费等待决定，安全停驻才递增纪元恢复。活动运行决定消费按 Engine API §2A 联评，W1 的 WAITING 专用恢复范围不变。旧专用部署参数仅为当前实现证据，不是目标服务配置。

运维查证复用公共约定中的 `GET /internal/v1/diagnostic-links`，仅返回本域获准事实。

## 独立服务交接增量（评审候选）

- `POST /internal/v1/scheduled-task-acceptances`：仅计划调度专用受众；必填 `plan_id:id`、`generation:positive_int`、`occurrence_id:id`、`occurrence_key:id`、`target_ref:Ref`、`input_ref:Ref`、`authorization_ref:id`。`Idempotency-Key` 使用稳定发生受理键；校验调度权威已持久准入的发生、当前员工委托、确切发布版本、额度及执行条件，不使用调度身份代替业务主体。成功 `202 TaskAccepted`，`Location=/internal/v1/task-operations/{operation_id}`；操作 ID 与任务 ID 独立。同发生异参 409002、失效计划或代次 409001、无权 403001、授权未知 503002。超时按原键和原请求查证，不新建任务；调度停止不取消已受理任务。
- `listProjectTasks`、`startDevTask`、`requestRequirementReview`、`startIndexRun` 已于 2026-12-25 补齐独立 `dashu-task/openapi.domain-projection-review.yaml` 机器可读候选，未注册服务路由或冻结；复用控制面公开字段投影，对应候选私有路径 `GET /internal/v1/projects/{project_id}/tasks`、`POST /internal/v1/dev-tasks`、`POST /internal/v1/requirements/{requirement_id}/reviews`、`POST /internal/v1/repositories/{repository_id}/index-runs`。前三者核验项目/规格权威；评审申请由任务中心持久编排并由审批服务创建，`201` 仅在审批对象已确知创建且公开 Location 可查时返回。`startIndexRun` 只保留历史兼容候选，首期不注册、不建立索引根任务或派发。
- 研发主线受理增量由任务中心执行，输入为已建档需求的确切版本、当前修订和获准只读范围，复用持久受理和原操作查证机制；业务唯一键不含版本，旧版本或换键不得二次派发。`startDevTask` 保留必填 `approval_id`，按原主线推进获准阶段；缺原主线或错绑不接受。评审前受理、技术评审与重复受理的唯一候选报文见任务中心 API 主分册 §5A；复用已有 task-operations 查证，阶段续办沿原任务及交付轮次，待联签。
- 成果列表由成果服务唯一提供；任务中心对成果域提供可信任务/尝试终态及独立查证/版本决定资格，不能自行映射未接纳的成果为公开成功。

这些增量不修改历史兼容消费者走查；正式私有 OpenAPI、受众和实际下游适配待联合冻结。

## 6. 两项只读交接契约（联合评审，禁止注册路由）

两项使用 `openapi.task-coordination-v1-review.yaml` 的 `JOINT_REVIEW_REQUIRED` 操作。私有入口只接受任务中心受众的 BFF 服务身份，必填 `X-Task-Delegation` 传递可信员工代办上下文，不接收员工原始令牌或自报身份；任务中心同进程调用应用端口，不回调自身 HTTP。无 `Idempotency-Key`、`If-Match` 或 `Location`；回包为平台三字段信封，成功和失败均 `Cache-Control: no-store`。暂不改变正式公开协议。

### 6.1 任务来源材料 `GET /internal/v1/task-materials`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/task-materials`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 是 | 员工代办必填；验证独立受众、主体与委托链。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `q` | Query | string | 否 | minLength=1；maxLength=256 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

- 目标动作 `material.list`。查询 `project_ref?`、`q?`、`cursor?`、`limit?`；分页默认 50、1–100。`project_ref` 只收窄已授权范围，不传不等于全租户；`q` 是对获权显示名称的字面筛选，不搜索正文。校验非法、空、重复参数和绑定不符的游标；游标失效或绑定不符为 `400/400003`，重新从第一页读，不继续旧游标。
- `200 data:MaterialList`，每项是获准作为材料的不可变 `id/version_id/digest`，加 `name/source_ref`；固定水位和稳定顺序按该分片游标保持。逐页复核对象及版本 ACL；若有权范围内确实无记录，才返回 `items:[]`，且 `next_cursor:null` 只表示本次分片已读完。不因读取列表授予后续使用或下载权；精确引用在预览和提交时再次验权。
- 只列任务来源明确可供选用的材料版本，不扫任务历史、不复制知识或成果列表、不从 `task_material.access_facts` 推导与任务的关联。知识、成果仍由各自服务提供；BFF 候选聚合游标绑定主体、范围、过滤条件及各源水位/游标。`403001` 为动作拒绝，显式项目不存在或不可披露时 `404001`，权限无法判定为 `503002`，来源不可用为 `503003`，超时为 `504001`。任一必需分片失败不能用 `200` 空页或其它分片的结果掩盖。
- **冻结前确认：** 任务来源实际登记权威、允许进入分片的对象及 `source_ref` 解释；跨源去重、排序、已取未消费记录的续页保证和部分分片失败策略。验收至少包括多页同名版本、页间撤权、游标跨员工/项目复用、上游故障及授权范围真实为空。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/task-materials HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Task-Delegation: <task-delegation>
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
    "items": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "name": "示例名称",
        "source_ref": "source_ref_001"
      }
    ],
    "next_cursor": null
  }
}
```

### 6.2 普通任务额度预检 `POST /internal/v1/quota-prechecks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/quota-prechecks`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 是 | 员工代办必填；验证独立受众、主体与委托链。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `input` | Body | `TaskInput` | 是 | runtime_config_ref是目录基础模型引用；runtime_resources为显式选集，空数组表示未选，禁止按latest、静默启用、替换或降级。REQUIREMENT必须关联项目。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

- 目标动作 `task.preview`；请求 `{input:TaskInput}`，仅 `OPEN_TASK/REQUIREMENT`，需求须带项目。调用方不传账户、分组、估算、费率或凭据正文。任务中心重新读取员工/项目归因、当前授权配置、执行上限及有效版本费率，按一致计量单位计算估算；计量服务 `POST /internal/v1/task-budget-checks` 复核账户覆盖及账本，私有窄工作负载身份不替代员工归因。
- `200 data:Budget={status,estimated_units,unit}`。仅在估算有可信来源且计量响应有效时返回：`AVAILABLE` 只是时点快照，不授执行许可；`INSUFFICIENT` 为确认额度不足；`UNKNOWN` 为计量明确返回的覆盖不足或账本不一致。后两者均不得受理。所需费率或计量服务不可用为 `503003`、权限依赖未知为 `503002`、超时为 `504001`、不合契约为 `502001`；不伪造估算、不把故障改写为 `INSUFFICIENT/UNKNOWN`。预检业务不足用 `200 INSUFFICIENT`，不将物理准入的额度拒绝码直接当作本接口响应。
- 不创建或续期预览、不创建任务/操作、不写预占或账本、不发网关凭据。提交复核当前权威事实；物理出站仍由网关及计量原子准入。标准流程、调试、计划及其它执行类型不能据本候选推定开放。
- **冻结前确认：** 多资源归因、估算单位及计量对账缺口；普通任务候选限现有计量请求能够逐资源表达的正数单单位估算。不把这一约束扩展到公开 `Budget`，也不表示免费能力本身不合法。验收至少覆盖可用、确认不足、账户未知、计量断连、费率缺失和并发预检不产生预占。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/quota-prechecks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Task-Delegation: <task-delegation>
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
    "status": "AVAILABLE",
    "estimated_units": "10",
    "unit": "TOKEN"
  }
}
```

### 6.3 联合评审决议表（R1–R4，建议项未获批准）

材料依据为领域服务公共约定的多源投影、公开控制面 V1.0.10 的 `Material` 与提交用 `Ref`；额度依据为计量正式方案 §4.3、§4.6 及计量 `checkTaskBudget` 评审契约。下表将可直接执行的权威不变量与待各域确认的协议选择分开。

| 编号 | 已有依据与实际缺口 | 建议口径及共同确认方 |
|---|---|---|
| R1 材料登记与引用 | `task_material.access_facts` 是授权事实，不是可选材料清单；成果按任务列出的 API 不是项目/员工材料分片。列表有 `source_ref`，而预览和提交的 `Ref` 无 `source_ref`；不能指望提交时再靠它消歧。 | 由来源登记可被任务使用的不可变版本，`source_ref` 是不透明的来源关联，不用它作提交权限或路由凭据。要求现有 `Ref` 可唯一解析到授权对象和权威；同内容、名称或 ID 不等于同一材料。若确为同一权威版本，仅其指定来源进入聚合；若不同权威对象产生不可区分的 `Ref`，阻断该投影，不能随意挑一份。由任务、知识、成果和控制面共同确认真实来源、引用解析与冲突映射。 |
| R2 跨源续页 | 每源须逐页验权并固定水位；各源的 `next_cursor` 按源页推进，不能代表聚合页已消费该源的所有条目。 | 建议首期采用版本化固定来源顺序，源内按实际契约的稳定排序；聚合游标同时保存各源水位、续读位置及已取未返回的位置，不透出内部源游标。来源只支持整页续读时，可使用有界的短期游标状态或等效恢复方式；不存材料正文或建立综合业务库。后续页重新核验未返回的候选，即便游标曾获权，也不得泄出已撤权条目；未完成的必需分片失败则整页失败且不推进游标。由控制面与三源确认候选顺序、重验机制、游标有效期及失效恢复。 |
| R3 归因、资源与单位 | 计量持有全部适用账户集合；任务中心给可信归因与估算，不选择或覆盖个人、项目、组织等账户。现契约只有一个 `unit`，每个 `resource` 只出现一次。 | 同一资源的分项仅在计价规则、单位、锁版费率与归因一致时按明确规则聚合，不把账户约束重复计成费用。不同单位或缺正式换算依据时不得合并或挑选部分结果。草稿尚无根任务，不造根任务预算账户；有根任务场景按其另定接入，实际物理准入重新命中账户。由任务与计量确认资源键、费率修订的可信绑定和正数单单位候选覆盖范围。 |
| R4 零估算与混合费率 | 计量 `estimates` 至少一项且 `units` 必须严格大于零。正式方案要求真实免费由锁定费率证明，仍受适用调用次数与授权约束，首期不开放额外免费发送分支。 | 首期不把全免费或需额外覆盖的零金额资源塞进当前正数接口：不造最小正数、不传空估算、不任意省略需要计量检查的资源、不直接返回 `AVAILABLE`，也不伪造成计量已返回 `UNKNOWN`。候选默认不放行，具体“不支持”拒绝映射待双方批准。未来如果需支持，先由计量核准可表达锁版零价证据及非费用硬账户的契约，再讨论扩围；只读预检不是新发送通道。 |

**联合验收样例（先验证反例，再批准解除门禁）：**

| 用例 | 必须观察到的事实 |
|---|---|
| 材料：聚合页只取了源页前 2/5 条 | 下一页保留未消费且仍获权的 3 条；不得从源的下一页起读导致漏项。 |
| 材料：同内容不同授权、`Ref` 冲突、页间撤权 | 不按 digest 合并独立材料；不可唯一解析时阻断；撤权后未输出条目不返回，旧游标不继承授权。 |
| 材料：一个必需源不可用且其它源有数据 | 不出成功部分页，恢复后按原游标续读并重新验权；确认范围真实为空时才可回成功空页。 |
| 额度：员工账户足够但项目账户不足；覆盖未知；服务不可用 | 分别为 `200 INSUFFICIENT`、有可信估算且计量明确回报时 `200 UNKNOWN`、依赖错误。均无预占或发送许可。 |
| 额度：同资源重复分项、不同单位、混合免费、全免费 | 已确认规则内才聚合；未知换算、缺少覆盖证明或零价无法表达均不得放行。不能把货币零价与零调用次数混用。 |

两项采用上一节的机器评审标记。R1–R4 的确认必须提供各权威的对应操作与反例证据；不因单侧评审、模拟返回或目录 58/58 解除标记。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /internal/v1/tasks`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks`
- 原文归属：4.0 任务读取：现有入口与分页约定

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `status` | Query | `QUEUED` / `RUNNING` / `WAITING_APPROVAL` / `WAITING_EXTERNAL` / `RECOVERING` / `CANCEL_REQUESTED` / `RECONCILING` / `SUCCEEDED` / `FAILED` / `CANCELLED` | 否 | — |
| `kind` | Query | `OPEN_TASK` / `REQUIREMENT` / `WORKFLOW` / `DEVELOPMENT` | 否 | — |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 查询与返回：`project_ref`、`status`、`kind`、`cursor`、`limit` 均可选；
- 查询与返回（续）：`limit` 默认 50、范围 1–100。
- 查询与返回（续）：返回 `200 data:{items,next_cursor}`
- 当前行为 / 验收要点：按权威任务 ID 稳定续页；
- 当前行为 / 验收要点（续）：游标绑定租户、环境、通道、员工、设备、筛选及页大小。
- 当前行为 / 验收要点（续）：页内先验证当前可见性和筛选，撤权后不继续暴露记录。
- 当前行为 / 验收要点（续）：列表游标失效或上下文不符按无效请求处理。
- 当前行为 / 验收要点（续）：只读部署的列表不证明具备成果访问权。

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "items": [
      {
        "id": "id_001",
        "kind": "OPEN_TASK",
        "project_ref": null,
        "status": "QUEUED",
        "stage": "示例名称",
        "attempt_id": null,
        "execution_mode": "LOCAL",
        "operation_id": "operation_001",
        "material_refs": [
          {
            "id": "id_001",
            "version_id": "version_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          }
        ],
        "artifact_refs": [],
        "snapshot_sequence": 1,
        "updated_at": "2026-12-19T12:00:00Z",
        "allowed_actions": [
          "allowed_actions_001"
        ],
        "runtime_profile": "MODEL",
        "runtime_config_ref": {
          "id": "runtime_config_001",
          "version_id": "runtime_config_v1",
          "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        }
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/tasks/{task_id}/events`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/events`
- 原文归属：4.0 任务读取：现有入口与分页约定

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `after_sequence` | Query | integer | 否 | minimum=0；maximum=9007199254740991 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 查询与返回：`after_sequence` 与 `cursor` 二选一或均省略（从 0 开始）；
- 查询与返回（续）：`limit` 默认 50、范围 1–100。
- 查询与返回（续）：返回 `200 data:{items,next_cursor}`
- 当前行为 / 验收要点：先验 `task.read` 和 `task.event.read`，再在首次读取时固定 `snapshot_sequence` 水位；
- 当前行为 / 验收要点（续）：事件按任务级 `sequence` 递增。
- 当前行为 / 验收要点（续）：续页不混入之后写入的事件。
- 当前行为 / 验收要点（续）：游标失效、绑定不符或起点高于水位按冲突处理；
- 当前行为 / 验收要点（续）：重新读取任务快照再续读，不把冲突解释为空页。

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/ref_001/events HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "items": [
      {
        "event_id": "event_001",
        "sequence": 2,
        "task_id": "task_001",
        "attempt_id": "attempt_001",
        "type": "STARTED",
        "occurred_at": "2026-12-20T04:02:00Z",
        "summary": "示例说明",
        "artifact_ref": null
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/worker-claims`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-claims`
- 原文归属：4.12 后台执行协调（Harness Worker）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerRuntime`。 |
| `X-Worker-Claim-Admission` | string | 否 | C02.3 联签目标档必填；现有试点档不启用。绑定窗口、原登记及叶证书，不替代 Authorization；不得记录正文。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 请求体整体 | Body | `WorkerPullInput` | 是 | 固定为 `{}`。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求：`{}`
- 成功回执 `data` 与语义：P0-BG 的 `200` 回包引用 `P0WorkerPullResult`：有任务时 `claim`、`input`、`effective_runtime_config_ref` 均非空，锁定 `BACKGROUND` 单模型，`input.runtime_resources=[]`；
- 成功回执 `data` 与语义（续）：无任务时三项均为 `null`。
- 成功回执 `data` 与语义（续）：确认空回执后才用新键轮询，不将依赖失败伪装为空。
- 成功回执 `data` 与语义（续）：领取不等于开工。

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-claims HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
      "expires_at": "2026-12-20T04:10:00Z",
      "delegation_ref": "delegation_bg_001"
    },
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
      "version_id": "effective_bg_v1",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

### `GET /internal/v1/worker-tasks/{task_id}/claims/{claim_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}`
- 原文归属：4.12 后台执行协调（Harness Worker）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerRuntime`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `claim_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求：无正文
- 成功回执 `data` 与语义：当前 `Claim`；
- 成功回执 `data` 与语义（续）：取消、过期或失去持有权后不得开工。

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/worker-tasks/task_bg_001/claims/claim_bg_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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

### `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/renewals`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/renewals`
- 原文归属：4.12 后台执行协调（Harness Worker）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerRuntime`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `claim_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `epoch` | Body | integer | 是 | minimum=1；maximum=9007199254740991 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求：`{"epoch":1}`
- 成功回执 `data` 与语义：`Claim` 加必填 `next_action`。
- 成功回执 `data` 与语义（续）：`CONTINUE` 表示续租；
- 成功回执 `data` 与语义（续）：`CANCEL` 表示停止且不延长租约，仅可返回给已授权的当前有效持有者。

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/claim_bg_001/renewals HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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

### `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/events`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/events`
- 原文归属：4.12 后台执行协调（Harness Worker）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerRuntime`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `claim_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `event` | Body | `ClaimEvent` | 是 | 当前租约的启动和进度；不能代替可信终局。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求：`{"event":{"event_id":"event-1","epoch":1,"sequence":1,"type":"STARTED","summary":"execution starting"}}`
- 成功回执 `data` 与语义：任务快照。
- 成功回执 `data` 与语义（续）：接纳事务核验当前租约、持有者、纪元及取消状态，先记录 `STARTED`，后续事件按序写入；
- 成功回执 `data` 与语义（续）：当前可信领取正常路径无需先 GET。

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/ref_001/events HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [],
    "snapshot_sequence": 2,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "effective_bg_v1",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

### `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/results`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/results`
- 原文归属：4.12 后台执行协调（Harness Worker）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerRuntime`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `claim_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `epoch` | Body | integer | 是 | minimum=1；maximum=9007199254740991 |
| `outcome` | Body | `SUCCEEDED` / `FAILED` / `CANCELLED` | 是 | — |
| `artifact_refs` | Body | array<`Ref`> | 是 | maxItems=100 |
| `failure_code` | Body | integer | 按 Schema 条件 | minimum=100000；maximum=999999 |
| `attempt_id` | Body | 见原约定 | 见原约定 | 原文字段说明见下。 |
| `status` | Body | 见原约定 | 见原约定 | 原文字段说明见下。 |
| `stage` | Body | 见原约定 | 见原约定 | 原文字段说明见下。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求：`epoch`、`outcome`、`artifact_refs`（必传 `Ref[]`，目标档成功必须非空，其他结果无成果传 `[]`）、`failure_code`（仅 `FAILED` 必传）
- 成功回执 `data` 与语义：任务快照，可按 `id`、`attempt_id`、`status`、`stage`、`snapshot_sequence` 和 `artifact_refs` 核对。

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/ref_001/results HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "snapshot_sequence": 3,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "effective_bg_v1",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

### `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding`
- 原文归属：5.6 后台执行读回与 Harness 执行清单 V1

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskRecovery`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `attempt_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `claim_id` | Query | string | 是 | 执行读必须与 epoch 成对传；身份来自可信调用上下文。 |
| `epoch` | Query | integer | 是 | 当前领取纪元，与 claim_id 成对传。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 受众：`taskRecovery`
- 参数与回执：查询 `claim_id`、`epoch`；
- 参数与回执（续）：读回当前租约、主体、环境、泳道和生效配置引用。

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/task_001/attempts/attempt_001/execution-binding?claim_id=ref_001&epoch=1 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "claim_id": "claim_001",
    "epoch": 1,
    "execution_mode": "LOCAL",
    "device_ref": "device_001",
    "delegation_ref": "delegation_001",
    "expires_at": "2026-12-20T04:10:00Z",
    "effective_runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    },
    "tenant_ref": "tenant_001",
    "employee_id": "employee_001",
    "project_ref": "project_001",
    "environment_ref": "test",
    "lane_key": "main"
  }
}
```

### 后台执行配置读回（§5.6，非独立路由）

复用下文 `GET /internal/v1/runtime-configs/{config_id}/versions/{version_id}` 的 `readEffectiveRuntimeConfig`。`config_id` 取锁版引用的 `id`，不增加第二个路径参数。后台执行读用 `runtimeRead` 专用身份，按原配置摘要和当前领取坐标查证；`CONFIRM` 不得传执行坐标。目标档另按主分册 §2.1 的同路径替位契约验权，不以本例回退目标档。

```http
GET /internal/v1/runtime-configs/config_001/versions/version_001?digest=sha256%3Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa&phase=EXECUTE&task_id=task_001&attempt_id=attempt_001&claim_id=claim_001&epoch=1 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

### `GET /internal/v1/task-operations/{operation_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/task-operations/{operation_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/task-operations/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "id": "operation_001",
    "task_id": "task_001",
    "status": "QUEUED",
    "failure_code": null,
    "updated_at": "2026-12-20T04:02:00Z"
  }
}
```

### `GET /internal/v1/tasks/{task_id}/claims/{claim_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/claims/{claim_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `claim_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/task_001/claims/claim_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "claim_id": "claim_001",
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "epoch": 1,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_001"
  }
}
```

### `GET /internal/v1/workflow-templates/{template_id}/versions/{version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-templates/{template_id}/versions/{version_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `template_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `version_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-templates/ref_001/versions/version_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "id": "version_id_001",
    "version_id": "version_001",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "name": "示例名称",
    "inputs": [
      {
        "key": "key_001",
        "label": "示例名称",
        "value_type": "STRING",
        "required": true
      }
    ],
    "approval_policy_ref": "approval_policy_ref_001",
    "execution_mode": "LOCAL"
  }
}
```

### `POST /internal/v1/workflow-templates/recommendations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-templates/recommendations`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `intent` | Body | string | 是 | minLength=1；maxLength=4096 |
| `project_ref` | Body | string | 否 | minLength=1；maxLength=128 |
| `material_refs` | Body | array<`Ref`> | 是 | maxItems=100 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-templates/recommendations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "intent": "示例说明",
  "material_refs": [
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
    "items": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "name": "示例名称",
        "description": "示例说明"
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/workflow-instances`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-instances`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `template_id` | Query | string | 否 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-instances HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "items": [
      {
        "id": "id_001",
        "task_id": "task_001",
        "template": {
          "id": "id_001",
          "version_id": "version_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "status": "DRAFT",
        "material_refs": [
          {
            "id": "id_001",
            "version_id": "version_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          }
        ],
        "current_approval": null,
        "dispatch_status": "NOT_STARTED",
        "dispatch_operation_id": null,
        "receipt_ref": null,
        "review_draft": null
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/workflow-instances`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-instances`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `input` | Body | `FlowInput` | 是 | 提交明确已发布模板和确认输入；任务中心锁定审批策略版本。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-instances HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "input": {
    "template_id": "template_001",
    "template_version_id": "template_version_001",
    "template_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "inputs": [
      {
        "key": "key_001",
        "value": "示例名称"
      }
    ]
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/workflow-instances/id_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "task_id": "task_001",
    "template": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "status": "DRAFT",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "current_approval": null,
    "dispatch_status": "NOT_STARTED",
    "dispatch_operation_id": null,
    "receipt_ref": null,
    "review_draft": null
  }
}
```

### `GET /internal/v1/workflow-instances/{workflow_instance_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-instances/{workflow_instance_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_instance_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-instances/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
ETag: "rev-1"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "workflow_instance_001",
    "task_id": "task_001",
    "template": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "status": "WAITING_MATERIAL_CONFIRMATION",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "current_approval": null,
    "dispatch_status": "NOT_STARTED",
    "dispatch_operation_id": null,
    "receipt_ref": null,
    "review_draft": {
      "resource_id": "resource_001",
      "material_refs": [
        {
          "id": "id_001",
          "version_id": "version_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        }
      ],
      "scope": {},
      "submission_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  }
}
```

### `POST /internal/v1/workflow-instances/{workflow_instance_id}/material-confirmations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-instances/{workflow_instance_id}/material-confirmations`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_instance_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `resource_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `material_refs` | Body | array<`Ref`> | 是 | maxItems=100 |
| `submission_digest` | Body | string | 是 | — |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-instances/ref_001/material-confirmations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "resource_id": "resource_001",
  "material_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ],
  "submission_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "reason": "示例说明"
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
    "current_approval": {
      "approval_id": "approval_001",
      "resource_id": "resource_001",
      "material_version_id": "material_version_001",
      "policy_version_ref": "policy_version_ref_001",
      "status": "PENDING"
    }
  }
}
```

### `POST /internal/v1/workflow-instances/{workflow_instance_id}/dispatch-reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-instances/{workflow_instance_id}/dispatch-reconciliations`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_instance_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `operation_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-instances/ref_001/dispatch-reconciliations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "operation_id": "operation_001",
  "reason": "示例说明"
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
    "id": "workflow_instance_001",
    "task_id": "task_001",
    "template": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "status": "DRAFT",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "current_approval": null,
    "dispatch_status": "RECONCILING",
    "dispatch_operation_id": "operation_001",
    "receipt_ref": null,
    "review_draft": null
  }
}
```

### `GET /internal/v1/todos`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/todos`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `kind` | Query | `APPROVAL` / `TASK` / `MATERIAL_CONFIRMATION` | 否 | — |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/todos HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "items": [
      {
        "id": "id_001",
        "kind": "APPROVAL",
        "object_id": "object_001",
        "object_version": "object_version_001",
        "approval_id": null,
        "title": "示例名称",
        "project_ref": null,
        "requester_ref": null,
        "status": "PENDING",
        "due_at": null,
        "allowed_actions": [
          "allowed_actions_001"
        ]
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/todos/{todo_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/todos/{todo_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `todo_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/todos/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "id": "todo_id_001",
    "kind": "APPROVAL",
    "object_id": "object_001",
    "object_version": "object_version_001",
    "approval_id": null,
    "title": "示例名称",
    "project_ref": null,
    "requester_ref": null,
    "status": "PENDING",
    "due_at": null,
    "allowed_actions": [
      "allowed_actions_001"
    ]
  }
}
```

### `GET /internal/v1/todos/count`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/todos/count`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `kind` | Query | `APPROVAL` / `TASK` / `MATERIAL_CONFIRMATION` | 否 | — |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/todos/count HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "count": 1,
    "as_of": "2026-12-19T12:00:00Z"
  }
}
```

### `POST /internal/v1/worker-runtime-authorizations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-runtime-authorizations`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 是 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `environment_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `lane_key` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `worker_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `holder_proof_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `employee_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `project_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `task_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `attempt_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `claim_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `epoch` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `effective_runtime_config_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `audience` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `credential_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `delegation_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `expected_policy_revision` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `target_kind` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `resource_ids` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `phase` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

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
    "version_id": "effective_bg_v1",
    "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
  },
  "holder_proof_ref": "holder_001",
  "audience": "models",
  "credential_id": "credential_001",
  "delegation_ref": "runtime_delegation_001",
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
        "version_id": "effective_bg_v1",
        "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
      },
      "holder_proof_ref": "holder_001",
      "audience": "models",
      "credential_id": "credential_001",
      "delegation_ref": "runtime_delegation_001",
      "expected_policy_revision": "policy_001",
      "target_kind": "MODEL_GATEWAY",
      "resource_ids": []
    },
    "authorization_ref": "decision_001",
    "policy_revision": "policy_001"
  }
}
```

### `GET /internal/v1/artifact-acceptance-decisions/{acceptance_id}`

**A14 WORKFLOW 增量（第二阶段联签稿）。** 仅成果服务专用 mTLS 与决定只读受众；无 Query、无正文。WORKFLOW 专用受众选择候选分支，原其他来源报文不变。`200 data` 保留 `{acceptance_id,status,decision}` 结构，新增 `checked_at`；`status=UNKNOWN|PENDING|ACCEPTED|CLOSED_WITHOUT_ACCEPTANCE`。UNKNOWN 的 `decision=null`，不是已登记或已关闭；其余 `decision={task_id,attempt_id,source_kind:WORKFLOW,execution_id,epoch,purpose:RELEASE,proof_ref,version_ids,accept_before,hold_ref,decided_at}`；字段全必填。`execution_id` 是原 run，`epoch` 是证明纪元；仅 PENDING 的 `decided_at=null`，终态取任务中心权威事务时间。仅 ACCEPTED 强制非空 `hold_ref`；其他分支可为空，不因此丢弃关闭后才查实的旧保护。仅本隔离候选的 `version_ids` 为单元素成果版本 UUID 数组，须与原证明的确切版本值逐项一致；不改变活动 A14 或其他来源的版本 ID 类型。`accept_before` 取原运行绑定锁定值。租户及环境来自认证上下文。除上述分支外不得为空。原坐标可见但无持久决定时返回 UNKNOWN；不可见按既有错误映射，不泄露状态。权威不可用返回依赖故障。重复查询保持原绑定及终态不变；只刷新 `checked_at`。单 ID 的关闭不等于根接纳入口永久封闭；不等待根任务终态才返回已持久单 ID 决定。`PENDING`、`UNKNOWN` 和任何错误不准成果释放原保护。

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/artifact-acceptance-decisions/{acceptance_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-coordination-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`artifactAcceptanceDecisionRead`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `acceptance_id` | Path | `AcceptanceId` | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

下例为通用 A14 投影；调用方必须同时使用成果服务专用 mTLS 客户端证书和与该证书绑定的决定只读 Bearer，不接受用户令牌。mTLS 建立在传输层，不表现为请求头；示例不提供实际受众值或已登记凭据。

**请求示例**

```http
GET /internal/v1/artifact-acceptance-decisions/acceptance_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <artifact-acceptance-decision-read-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
traceparent: demo_001
tracestate: demo_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "acceptance_id": "acceptance_001",
    "status": "UNKNOWN",
    "decision": null
  }
}
```

### `POST /internal/v1/runtime-config-resolutions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/runtime-config-resolutions`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.runtime-config-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`runtimeResolver`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `runtime_config_ref` | Body | `RuntimeConfigRef` | 是 | 仅由任务中心解析的不可变引用。目录返回基础配置；解析后配置锁定基础模型、执行范围、所选资源及依赖、允许工具和绑定代次。引用不是凭据，不含上游地址或厂商Key。 |
| `runtime_resources` | Body | array<`RuntimeResourceSelection`> | 是 | 按资源 ID 唯一；不得以不同版本、摘要或类型重复选择同一资源。；maxItems=100 |
| `engine` | Body | `HARNESS` | 是 | — |
| `execution_mode` | Body | `LOCAL` / `BACKGROUND` | 是 | — |
| `project_ref` | Body | 按 Schema 分支 | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/runtime-config-resolutions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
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
  ],
  "engine": "HARNESS",
  "execution_mode": "LOCAL",
  "project_ref": "project_001"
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
    "effective_runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    },
    "preview_expires_at": "2026-12-20T04:10:00Z"
  }
}
```

### `GET /internal/v1/runtime-configs/{config_id}/versions/{version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/runtime-configs/{config_id}/versions/{version_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.runtime-config-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`runtimeRead`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `config_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `version_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| `digest` | Query | string | 是 | 原合成配置摘要。 |
| `phase` | Query | `CONFIRM` / `EXECUTE` | 是 | 明确读取阶段；不以查询参数自行提高权限。 |
| `task_id` | Query | string | 否 | EXECUTE必填；CONFIRM不得传。 |
| `attempt_id` | Query | string | 否 | EXECUTE必填；CONFIRM不得传。 |
| `claim_id` | Query | string | 否 | 执行读必须与 epoch 成对传；身份来自可信调用上下文。 |
| `epoch` | Query | integer | 否 | 当前领取纪元，与 claim_id 成对传。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/runtime-configs/ref_001/versions/ref_001?digest=sha256%3Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa&phase=CONFIRM HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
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
    ],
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
      },
      {
        "resource_ref": {
          "id": "res_orders",
          "version_id": "ver_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "binding_id": "binding_001",
        "generation": 1
      }
    ],
    "engine": "HARNESS",
    "execution_mode": "LOCAL",
    "project_ref": "project_001",
    "environment_ref": "test",
    "lane_key": "main",
    "binding_generation_ref": "generation_001",
    "preview_expires_at": "2026-12-20T04:10:00Z"
  }
}
```

### `POST /internal/v1/interactive-runtime-config-resolutions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/interactive-runtime-config-resolutions`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.runtime-config-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`interactiveNative`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `context` | Body | `InteractiveExecutionContext` | 是 | — |
| `runtime_config_ref` | Body | `RuntimeConfigRef` | 是 | 仅由任务中心解析的不可变引用。目录返回基础配置；解析后配置锁定基础模型、执行范围、所选资源及依赖、允许工具和绑定代次。引用不是凭据，不含上游地址或厂商Key。 |
| `runtime_resources` | Body | array<`RuntimeResourceSelection`> | 是 | 按资源 ID 唯一；不得以不同版本、摘要或类型重复选择同一资源。；maxItems=100 |
| `project_ref` | Body | 按 Schema 分支 | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/interactive-runtime-config-resolutions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "context": {
    "kind": "INTERACTIVE",
    "session_id": "interactive_session_001"
  },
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
  ],
  "project_ref": "project_001"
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
    "context": {
      "kind": "INTERACTIVE",
      "session_id": "interactive_session_001"
    },
    "platform_session_id": "platform_session_001",
    "device_ref": "device_001",
    "expires_at": "2026-12-20T04:10:00Z",
    "effective_runtime_config_ref": {
      "id": "interactive_config_001",
      "version_id": "interactive_config_v1",
      "digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
    },
    "tenant_ref": "tenant_001",
    "employee_id": "employee_001",
    "project_ref": "project_001",
    "environment_ref": "test",
    "lane_key": "main"
  }
}
```

### `POST /internal/v1/interactive-runtime-sessions/{session_id}/closures`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/interactive-runtime-sessions/{session_id}/closures`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.runtime-config-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`interactiveNative`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `session_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| 请求体整体 | Body | `EmptyExecutionInput` | 是 | 固定为 `{}`。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/interactive-runtime-sessions/interactive_session_001/closures HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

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
    "session_id": "interactive_session_001",
    "state": "CLOSED",
    "closed_at": "2026-12-20T04:02:00Z"
  }
}
```

### `POST /internal/v1/non-task-runtime-config-checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/non-task-runtime-config-checks`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.runtime-config-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`nonTaskRuntimeRead`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `context` | Body | `NonTaskExecutionContext` | 是 | — |
| `effective_runtime_config_ref` | Body | `RuntimeConfigRef` | 是 | 仅由任务中心解析的不可变引用。目录返回基础配置；解析后配置锁定基础模型、执行范围、所选资源及依赖、允许工具和绑定代次。引用不是凭据，不含上游地址或厂商Key。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/non-task-runtime-config-checks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "context": {
    "kind": "INTERACTIVE",
    "session_id": "interactive_session_001"
  },
  "effective_runtime_config_ref": {
    "id": "interactive_config_001",
    "version_id": "interactive_config_v1",
    "digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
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
    "binding": {
      "context": {
        "kind": "INTERACTIVE",
        "session_id": "interactive_session_001"
      },
      "platform_session_id": "platform_session_001",
      "device_ref": "device_001",
      "expires_at": "2026-12-20T04:10:00Z",
      "effective_runtime_config_ref": {
        "id": "interactive_config_001",
        "version_id": "interactive_config_v1",
        "digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
      },
      "tenant_ref": "tenant_001",
      "employee_id": "employee_001",
      "project_ref": "project_001",
      "environment_ref": "test",
      "lane_key": "main"
    },
    "configuration": {
      "effective_runtime_config_ref": {
        "id": "interactive_config_001",
        "version_id": "interactive_config_v1",
        "digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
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
      ],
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
        },
        {
          "resource_ref": {
            "id": "res_orders",
            "version_id": "ver_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "binding_id": "binding_001",
          "generation": 1
        }
      ],
      "engine": "HARNESS",
      "execution_mode": "LOCAL",
      "project_ref": "project_001",
      "environment_ref": "test",
      "lane_key": "main",
      "binding_generation_ref": "generation_001",
      "preview_expires_at": "2026-12-20T04:10:00Z"
    }
  }
}
```

### `POST /internal/v1/scheduled-task-acceptances`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/scheduled-task-acceptances`
- 原文归属：独立服务交接增量（评审候选）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`scheduleCoordinator`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `plan_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `generation` | Body | integer | 是 | minimum=1；maximum=9007199254740991 |
| `occurrence_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `occurrence_key` | Body | string | 是 | minLength=1；maxLength=128 |
| `target_ref` | Body | `Ref` | 是 | 不可变版本引用；由权威源校验，不能只按名称关联。 |
| `input_ref` | Body | `Ref` | 是 | 不可变版本引用；由权威源校验，不能只按名称关联。 |
| `authorization_ref` | Body | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 原接口说明：仅计划调度专用受众；
- 原接口说明（续）：必填 `plan_id:id`、`generation:positive_int`、`occurrence_id:id`、`occurrence_key:id`、`target_ref:Ref`、`input_ref:Ref`、`authorization_ref:id`。
- 原接口说明（续）：`Idempotency-Key` 使用稳定发生受理键；
- 原接口说明（续）：校验调度权威已持久准入的发生、当前员工委托、确切发布版本、额度及执行条件，不使用调度身份代替业务主体。
- 原接口说明（续）：成功 `202 TaskAccepted`，`Location=/internal/v1/task-operations/{operation_id}`；
- 原接口说明（续）：操作 ID 与任务 ID 独立。
- 原接口说明（续）：同发生异参 409002、失效计划或代次 409001、无权 403001、授权未知 503002。
- 原接口说明（续）：超时按原键和原请求查证，不新建任务；
- 原接口说明（续）：调度停止不取消已受理任务。

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/scheduled-task-acceptances HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "plan_id": "plan_001",
  "generation": 1,
  "occurrence_id": "occurrence_001",
  "occurrence_key": "schedule_occurrence_001",
  "target_ref": {
    "id": "target_001",
    "version_id": "target_v1",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "input_ref": {
    "id": "input_001",
    "version_id": "input_v1",
    "digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  },
  "authorization_ref": "authorization_001"
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: demo_001
Cache-Control: no-store
Location: /internal/v1/task-operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "ACCEPTED",
    "task_id": "task_001"
  }
}
```
