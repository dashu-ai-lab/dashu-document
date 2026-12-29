# 大树计量服务 API 接口详细设计-正式版-V1.0

> 目标服务：`dashu-metering`。2026-12-26 经项目技术决策人确认转正式版，作为研发及验收目标协议基线。原节号保留，跨章引用按[公共约定与索引](<大树领域服务 API 公共约定-正式版-V1.0.md>)定位。

**定稿范围与启用状态（本节为全篇状态解释的权威）：**

| 范围 | 定稿状态 | 启用约束 |
|---|---|---|
| 18 项私有操作、8 项公开映射 | 已有结构、路径、状态及业务规则纳入正式 V1.0 基线 | 兼容接口不作为首期回退；实际权限、部署与联验另验 |
| P0-BG 11 项交接及证据读取操作、16 项授权矩阵 | 已明确的目标路径、报文、动作标签、逻辑主体与对象约束正式定稿 | 工作负载、物理受众、原宿主定位、权威证据及跨副本一致性须真实接线验证；不等于已签发权限或注册路由 |
| M-06 审批调额 | 现有操作随基线保留，审批消费差异、恢复授权及公开错误映射未冻结 | 若首期额度依赖调额，先完成独立增量及联验；否则不启用该增量 |
| M-07 增强报表、未出站时间兼容、PARTIAL 与独立诊断 | 未冻结的兼容线规留在后续批次，现有基础投影不变 | 双侧及客户端版本一致后独立启用 |

已明确的设计不再另设多人会签流程。原评审记录中的待会签、候选及待确认标记，对本表已定稿范围仅表示尚待实现接线或真实验证，不表示重新选择目标协议；对未冻结增量仍是待设计事项。现有 OpenAPI 文件名中的 review/target 为历史稳定文件坐标，正式基线由本文及对应机器契约共同确定。未完成 REL-05，不得真实模型调用放行。

**物理部署归属（收敛定案）：** 计量 `dashu-metering`。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

计量服务独立持有预算账户、预占、调用、账本及对账。调用前依据任务中心/权限/发布事实及可信网关证明，不跨库读取；旧 `/quota-changes` 草案以调额申请与办理接口取代。

**适用优先级：** [计量技术方案（正式版 V1.0）](<../../01-现行技术方案/大树计量服务技术方案-正式版-V1.0.md>) §4.3–4.8 及总体 V3.5 是业务规则基线；本分册和 `dashu-metering` 目标 OpenAPI 共同定义线规。旧 Governance OpenAPI 仅作历史兼容参考，不是目标设计依据。方案未确认的跨域规则不得宣称已冻结；本文不依据既有源码限制目标协议。公共 HTTP、错误、受众及迁移门禁见[公共约定](<大树领域服务 API 公共约定-正式版-V1.0.md>)。

## 3. 计量与额度

### 3.1 模块边界与状态

计量域拥有硬额度、预占、回执和账本；网关持有独立的发送意图和物理出站事实。BFF 与桌面不写预占、准入、账本或对账；调额只走获权办理入口。`/reservation` 读取计量权威状态，无后缀路径读取员工授权用量投影，两者不共用 Schema。`RECONCILING` 仅在用量投影映射为 `UNKNOWN`，保留原占额，不当作零。

| 范围 | 协议裁决 |
|---|---|
| P0-BG 目标热路径 | 仅 §3.4.1 的单模型 `WORKER/TASK` 同步调用；同一计量事务提交全部 HOLD 与唯一首次发送权，不代表已发。原直连响应授许可，重放与查证均不授；网关终验并确认提交独立 `SEND_INTENT` 后才可出站一次。未知不补发、不换键、不降级为分步路径。 |
| 兼容路径 | §3.2 加 §3.4 仅保留为既有分步协议，不是首期备用路径，也不据 Schema 枚举开启新执行形态。DIFY 仅保留历史查询。 |
| 账户与周期 | 计量以可信归因及启用策略计算完整硬账户集合；员工总额不拆分，全部子任务和重试共享根任务预算。适用性未知或缺必要账户时拒绝，全账户原子预占。固定原账户、配置修订、周期和费率，迟到处理回原账；周期归属及根任务账户准备流程按方案 §4.8；具体线规待会签。 |
| 历史账务 | 验当前专用服务动作及原租户、环境、调用与证据绑定，不要求旧员工委托继续有效。证据冲突保留原终态与账本，登记异常并冻结受影响新准入；不重复普通结算或释放。 |
| 计价与读取 | 按原锁定费率及可信最终证据定点计价，超上界实耗如实入账；按 `invocation_id` 去重。次数、Token、金额及各币种分别统计，区分预占、实际出站、确认、估算和未知。 |
| 不在本次启用范围 | 流式、多模型或自动回退、多单位收费、计算资源收费与人工冲正入口；不得把候选字段当作首期已开放能力。 |

**统一调用标识：** 所有计量路径及回执中的 `invocation_id` 为 1–128 字符、匹配 `^[A-Za-z0-9_.:-]+$` 的不透明标识，不限定 UUID；排除完整路径段 `.` 与 `..`，不得归一化后另指对象。

### 3.1.1 两条状态轴及可信证据

| 原事实与新证据 | 结果 |
|---|---|
| 首次合并准入成功 | `RESERVED + ADMITTED`；`ADMITTED` 只说明发送权已登记，不等于物理发送。 |
| 是否发送或最终费用不明 | `RESERVED → RECONCILING`，保持发送轴事实及原占额。超时、过期、进程退出、未确认提交或供应商查无记录都不等于零。 |
| 已准入且收到可信最终实耗 | `RESERVED/RECONCILING → SETTLED`，一次处理原预占和实际费用。零实耗必须有最终证据，不能用缺失回执构造。 |
| 尚未准入且原调用已永久围栏；或已准入但已确证不计费 | `RESERVED/RECONCILING → RELEASED + FENCED`；若依赖网关未发证据，须证明围栏与发送状态转换互斥、与原派发绑定且未进入可能发包阶段。已存在 `SEND_INTENT` 或不能排除发送时，仅可信最终不计费证据可支持释放。 |
| 终态重复证据／迟到矛盾证据 | 前者沿用原结果不记第二笔；后者隔离冲突，保留原终态，不以人工改余额代替处理。 |

`Reservation` 机器回执约束：`ADMITTED` 必须带原派发标识；`RESERVED/RECONCILING` 不携带最终实耗，`held_units` 与 `bound_units` 按同单位十进制定点值相等；`SETTLED` 须已准入、持有额归零且实耗已确认，`receipt_ref` 非空、`ledger_refs` 非空且无重复，逐原账户核实账项；`RELEASED` 须为 `FENCED` 且持有额与实际用量均为零。采用该回执的查证、对账、结算、释放共享约束；是否满足证据、权限及原账归属仍由权威语义校验，不由 Schema 推导。

**恢复回执约束：** `NOT_ADMITTED` 的 `dispatch_id` 必须为 null；已准入的派发绑定在释放后仍保留。`RELEASED` 必须有非空、去重的 `ledger_refs`，逐原账户核对释放账项；原已准入时须保留派发和可验真的释放依据引用 `receipt_ref`（可为网关围栏引用，不限供应商回执）。`FENCED` 且无派发仅可对应未准入本域围栏释放，不能借此删除原派发。原状态、证据来源及逐账户关联由业务校验，不凭空值推断未准入。

**首期状态边界：** 按计量技术方案 §4.5，`FENCED` 仅随 `RELEASED` 返回，禁止 `RESERVED/RECONCILING + FENCED`。网关本域可以先永久禁发，但计量在证据未验真、释放账项未提交时保留原未决占额和原派发；未决 `ADMITTED` 仅说明历史准入，不证明已出站，也不恢复发送权。证据、释放账项和终态在计量本域原子提交后才返回 `RELEASED + FENCED`。

**未决占额校验：** Schema 拒绝未决时原上界与当前占额一方为零、另一方非零。两个非零值仍须按同单位十进制定点值比较，`100` 与 `100.00` 等价，`100` 与 `99.99` 不等。计量逐一核对原命中账户的完整 HOLD，不把多账户占额累加为单次调用量；不一致不得作为有效回执，不凭差异释放或重发。合法零上界不免除其他硬账户约束。

终验在撤权提交之后发起或读到撤权时必须拒绝；终验与物理出站不具备跨域原子顺序。若验收要求撤权提交后绝无新出站，须另行确认可串行化门禁并验证竞态。未发围栏的载荷字段、证据验真及具体服务受众仍未冻结。

### 3.2 `POST /internal/v1/usage/invocations/{invocation_id}/reservations` · reserveInvocation

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/usage/invocations/{invocation_id}/reservations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| invocation_id | Path | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| resource_id | Body | string | 必填 | 已授权的实际调用资源 |
| version_id | Body | string | 必填 | 本次实际锁定的资源版本 |
| resource_digest | Body | 摘要 | 必填 | 实际锁版资源与受管绑定；按权威校验。 |
| binding_id | Body | 标识 | 必填 | 实际锁版资源与受管绑定；按权威校验。 |
| binding_generation | Body | 正整数 | 必填 | 实际锁版资源与受管绑定；按权威校验。 |
| tool_key | Body | string / null | 必填 | 兼容工具分支为锁定选集的工具键，模型分支为 null。 |
| effective_runtime_config_ref | Body | object | 必填 | 严格 `{id,version_id,digest}`，按执行形态核对原配置。 |
| non_task_context | Body | object / null | 按分支 | 任务分支不承载非任务上下文；兼容交互分支绑定真实会话。分支条件见 `ReserveInput.oneOf`。 |
| task_id | Body | string / null | 必填 | 与本次 attempt、claim、epoch 匹配的执行任务；脱离任务执行时为 null。根预算归属由任务权威确认，不以此字段自报根任务。 |
| attempt_id | Body | string / null | 必填 | 当前执行尝试；脱离任务执行时为 null |
| claim_id | Body | string / null | 必填 | 当前任务领取标识；脱离任务执行时为 null |
| epoch | Body | integer / null | 必填 | 当前领取纪元；脱离任务执行时为 null |
| project_ref | Body | string / null | 必填 | 授权上下文校验的项目引用 |
| model_ref | Body | string / null | 必填 | 实际模型引用；非模型调用可空 |
| channel | Body | HARNESS、WORKER | 必填 | 仅兼容分支允许；DIFY 仅保留历史查询，其他渠道不借此上线。 |
| bound | Body | object | 必填 | 锁定计价版本的保守预占上界 |
| bound.units | Body | string | 必填 | 定点非负数字符串；预占必须大于零 |
| bound.unit | Body | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| bound.price_version | Body | string | 必填 | 锁定费率及定点精度版本 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

真实员工/执行主体、环境及项目取可信身份与当前任务委托；

请求引用须匹配权威任务/锁版。

非任务调用task/attempt/claim/epoch均null；

任务调用验证实际尝试与当前领取纪元。

计量计算全部账户与价格，单位按费率版本精确定点，bound.units>0且在单位精度/安全上限内。

一次事务创建事实、全账户预占、幂等回执和审计意图；

不同键同物理ID不得重复占额。

201 Location可读回；

预占不是出站授权。

**固定报文关联：** `invocation_id_001` 是兼容 HARNESS 样例，按预占、准入、未决查证与对账、同一未决快照下的用量列表和详情、迟到结算顺序核对。

首次许可与原命令重放互斥，不重复出站。

`inv_demo` 为独立后台样例，`invocation_release_001` 为独立释放样例。

**请求字段**（POST，JSON 请求体）：

**HTTP 201 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| header.Location | string | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED | 必填 | 本操作成功回执固定值；重放不代表当前状态，最新事实查 §3.3 |
| data.dispatch_state | NOT_ADMITTED | 必填 | 本操作成功回执固定值；重放不代表当前状态，最新事实查 §3.3 |
| data.dispatch_id | null | 必填 | 尚未准入 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决保留全部原占额，终态归零 |
| data.actual_units | null | 必填 | 未决，尚无最终实耗 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 429 | 429003 | 项目额度耗尽 |
| 429 | 429004 | 其他额度主体耗尽 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/usage/invocations/invocation_id_001/reservations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "resource_id": "res_model",
  "version_id": "model_v3",
  "resource_digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
  "binding_id": "binding_model",
  "binding_generation": 2,
  "tool_key": null,
  "effective_runtime_config_ref": {
    "id": "effective_config_001",
    "version_id": "effective_config_v1",
    "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
  },
  "task_id": "task_001",
  "attempt_id": "attempt_001",
  "claim_id": "claim_001",
  "epoch": 1,
  "project_ref": "project_001",
  "model_ref": "logical_model_001",
  "channel": "HARNESS",
  "non_task_context": null,
  "bound": {
    "units": "100",
    "unit": "TOKEN",
    "price_version": "price_001"
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: demo_001
Cache-Control: no-store
Location: /internal/v1/usage/invocations/invocation_id_001/reservation
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "invocation_id": "invocation_id_001",
    "reservation_id": "reservation_001",
    "state": "RESERVED",
    "dispatch_state": "NOT_ADMITTED",
    "dispatch_id": null,
    "account_refs": [
      "account_project",
      "account_id_001"
    ],
    "unit": "TOKEN",
    "price_version": "price_001",
    "bound_units": "100",
    "held_units": "100",
    "actual_units": null,
    "expires_at": "2026-12-20T04:03:00Z",
    "receipt_ref": null,
    "ledger_refs": [],
    "evidence_conflict": false
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/reservations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_reserve_001
X-Task-Delegation: <trusted-delegation>
Idempotency-Key: reserve-command-001
Content-Type: application/json

{"resource_id":"res_model","version_id":"model_v3","resource_digest":"sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","binding_id":"binding_model","binding_generation":2,"tool_key":null,"effective_runtime_config_ref":{"id":"effective_config_001","version_id":"effective_config_v1","digest":"sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"},"task_id":"task_001","attempt_id":"attempt_001","claim_id":"claim_001","epoch":1,"project_ref":"project_001","model_ref":"logical_model_001","channel":"HARNESS","non_task_context":null,"bound":{"units":"100","unit":"TOKEN","price_version":"price_001"}}
```

**固定报文 · 成功**

```http
HTTP/1.1 201 Created
X-Request-ID: req_reserve_001
Cache-Control: no-store
Content-Type: application/json
Location: /internal/v1/usage/invocations/invocation_id_001/reservation

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RESERVED","dispatch_state":"NOT_ADMITTED","dispatch_id":null,"account_refs":["account_project","account_id_001"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:03:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

### 3.3 `GET /internal/v1/usage/invocations/{invocation_id}/reservation` · readReservation

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/usage/invocations/{invocation_id}/reservation`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| invocation_id | Path | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

仅可信网关与计量对账主体按原调用/账户范围读取；每次重验权限，当前事实可为RECONCILING。过期不代表零；与对外Usage独立。

**请求字段**（GET 不发送请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED、RECONCILING、SETTLED、RELEASED | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.dispatch_state | NOT_ADMITTED、ADMITTED、FENCED | 必填 | NOT_ADMITTED 未准入；ADMITTED 已占用发送权；FENCED 永久禁止发送 |
| data.dispatch_id | string / null | 必填 | 原网关派发绑定，不证明已提交 SEND_INTENT；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决保留全部原占额，终态归零 |
| data.actual_units | string / null | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 500 | 500001 | 内部异常 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/usage/invocations/invocation_id_001/reservation HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "invocation_id": "invocation_id_001",
    "reservation_id": "reservation_001",
    "state": "RECONCILING",
    "dispatch_state": "ADMITTED",
    "dispatch_id": "dispatch_001",
    "account_refs": [
      "account_project",
      "account_id_001"
    ],
    "unit": "TOKEN",
    "price_version": "price_001",
    "bound_units": "100",
    "held_units": "100",
    "actual_units": null,
    "expires_at": "2026-12-20T04:03:00Z",
    "receipt_ref": null,
    "ledger_refs": [],
    "evidence_conflict": false
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
GET /internal/v1/usage/invocations/invocation_id_001/reservation HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RECONCILING","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_id_001"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:03:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503001,"message":"所需数据库不可用","data":null}
```

### 3.4 `POST /internal/v1/usage/invocations/{invocation_id}/admissions` · admitInvocation

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/usage/invocations/{invocation_id}/admissions`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| invocation_id | Path | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| reservation_id | Body | string | 必填 | 该调用唯一权威预占记录 |
| dispatch_id | Body | string | 必填 | 原网关派发绑定，不证明已提交 SEND_INTENT；不得换 ID 重发 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

**同步模型热路径的目标增量（待冻结）。** 网关完成当前验权、最终报文与 `PREPARED` 后，一次调用计量权威，使用原 `invocation_id`、最终报文摘要、派发标识、调用身份及执行绑定、上界与费率依据提交预占和首次发送权申请。计量在同一事务内核对全部硬额度并原子写入预占、首次发送权和幂等结果；明确拒绝则不新增占额或发送权。同键同参仅重放业务回执并且不得返回 `X-Send-Grant: granted`；同键异参拒绝；提交或回执未知只查原调用。首次许可只随原请求的首次确认提交返回，仍绑定原进程、派发和摘要，且不可重放。取得许可后仍沿用下文的运行世代复核、有效期检查及网关独立 `SEND_INTENT` 提交门禁。

现有 §3.2 预占和本节独立准入保留既有兼容线规，不作为同步模型目标热路径，也不作为合并请求超时后的回退方式。

目标私有入口和精确报文见 §3.4.1 与 `dashu-metering/openapi.background-invocation-admission-target.yaml`，不修改公开 API，不视为已有实现。

P0-BG 统一按身份契约 §5.1 联验：合并准入前完成首次身份在线核验，取得原请求首次许可后、持久提交 `SEND_INTENT` 前再次核验同一绑定及当前权威。

两次请求号由 Higress 关联至同一 `invocation_id`，不改变 WORKER 的核验报文。

第二次核验拒绝、超时或结果未知不出站；

该次首次许可不得恢复或重放，适用占额仅按计量权威证据查证和释放。

以下网关发送约束继续适用。

**网关发送适配（单模型候选实现）：** `../../../dashu-ai-services/execution/model-gateway-adapter` 独立于控制面、计量服务 和 Harness Worker，不提供监听端口或公开 API。

受管模型网关在核验调用者后，应仅通过该类唯一出站路径完成非流式模型调用；

Higress 数据面实际装配、路由独占及网络出口限制尚待实现与验收。

| 阶段 | 持久事实及禁止行为 |
| --- | --- |
| 本地准备 | 网关必须持有自身实际发布且未过期的能力确认，先核验精确配置和显式输出上限、分词测量最终输入并查询当前权威世代，越界或不可查时不写意图、不预占。固定受管模型路由、员工/工作负载、锁定任务配置及领取纪元，生成最终 HTTPS 报文字节和 `dashu-model-dispatch-v2` 域隔离摘要（新增与估价一致的精确能力 `ProfileDigest`）；旧 v1 调用只沿原 ID 查证，不重新计算并恢复发送。网关主库以 `(tenant, invocation)` 唯一键插入 `PREPARED`，固定随机 `dispatch` 和原进程随机数；同键同摘要只能查证，同键异摘要或异环境冲突，禁止重新分配 ID。 |
| 权威准入 | 真实 `Authority` 必须基于相同最终报文测量输入 token、核对显式输出上限，完成当前身份/撤权、锁版、执行上限、原子预占及权威准入的顺序校验。仅可靠收到本次首次 `X-Send-Grant: granted`，且范围、派发标识、最终报文摘要及预占引用精确匹配，才能消费；计量 `PgAdmission.First` 不直接对应许可。网关内部 `BoundsUse` 提供已测输入、发布世代、最大次数及截止；真实权威必须复核同一配置和世代，许可截止不能超过该能力截止。取得许可后、发送意图提交前重新查询运行权威世代，撤销或变化则原调用待核对。 |
| 持久发送意图 | `schema/001_dispatch_intents.sql` 的 `mark_send_intent` 用原随机数及同一派发、摘要在行锁内比较 `PREPARED`，按数据库时钟验证许可截止后迁移为 `SEND_INTENT`；Go 显式事务强制同步 WAL 提交，只有可靠 Commit 成功及本地再次确认未过期才出站。重复、错配、未知提交均不允许发送。 |
| 单次物理发送 | 仅服务端固定 HTTPS 目标，TLS 1.3、HTTP/1.1、新连接，无环境代理、可重放请求体、自动重试或重定向；仅使用受管供应商凭据。试点仅文本消息、明确 `max_tokens` 和 `stream:false`，不启用 MCP、工具、流式或自动模型回退。 |
| 未知与恢复 | `PREPARED` 不代表未发生权威准入，`SEND_INTENT` 不代表供应端成功接收。读回只返回状态、原派发和预占引用、摘要，不返回原进程随机数或发送许可；错误、超时、断开及恢复均沿原调用对账，不释放额度、不自动补发。返回的 HTTP 响应不是可信用量结算证据。 |

网关主库运行角色只能执行 `prepare_intent`、`mark_send_intent`、`intent_state`，由 `gateway_dispatch.scopes` 限定专用登录身份的租户和环境；

不授予底层表直接读写或删除权限。

不能从旧备份或可能丢失已确认意图的异步备库直接恢复出站。

候选适配已具备真实 PostgreSQL 与 HTTPS 发送能力，但当前测试权威和凭据采用注入替身，尚未接通真实授权计量、分词、凭据设施或供应商；

不新增本节 HTTP 字段及公开权限，也不能视为真实业务联验完成。

实际出站前，网关本地持久记录唯一dispatch_id；

计量原子比较未过期、NOT_ADMITTED、当前执行身份/领取纪元及锁版/阻断门禁，变更为ADMITTED；

原ID只能绑定一次。

首次可靠响应且仍在有效期内的原执行进程才可在本地持久比较并标记发送意图后发出一次，不得对供应端自动重试。

重放回执、超时、崩溃恢复、已有发送意图均只查证，不能出站；

无法证明未发送时保留未知。

不同dispatch_id冲突409001。

200 必须带 X-Send-Grant：只有本次请求实际提交首次准入事务时为 granted；

幂等重放、已有同 ID 准入记录、恢复读回均不得授予。

网关只接受与其原始直连请求对应的 granted；

代理和客户端必须关闭该接口的自动重试。

缺失、未知值或不在有效期均禁止出站。

业务 data 可按原回执重放，发送许可不可重放。

**请求字段**（POST，JSON 请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| header.X-Send-Grant | granted、not-granted | 必填 | 首次成功提交才为 granted；重放为 not-granted。 |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED | 必填 | 本操作成功回执固定值；重放不代表当前状态，最新事实查 §3.3 |
| data.dispatch_state | ADMITTED | 必填 | 本操作成功回执固定值；重放不代表当前状态，最新事实查 §3.3 |
| data.dispatch_id | string | 必填 | 原网关派发绑定，不证明已提交 SEND_INTENT；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决保留全部原占额，终态归零 |
| data.actual_units | null | 必填 | 未决，尚无最终实耗 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/usage/invocations/invocation_id_001/admissions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "reservation_id": "reservation_001",
  "dispatch_id": "dispatch_001"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
X-Send-Grant: granted
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "invocation_id": "invocation_id_001",
    "reservation_id": "reservation_001",
    "state": "RESERVED",
    "dispatch_state": "ADMITTED",
    "dispatch_id": "dispatch_001",
    "account_refs": [
      "account_project",
      "account_id_001"
    ],
    "unit": "TOKEN",
    "price_version": "price_001",
    "bound_units": "100",
    "held_units": "100",
    "actual_units": null,
    "expires_at": "2026-12-20T04:03:00Z",
    "receipt_ref": null,
    "ledger_refs": [],
    "evidence_conflict": false
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/admissions HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_admit_001
X-Task-Delegation: <trusted-delegation>
Idempotency-Key: admit-command-001
Content-Type: application/json

{"reservation_id":"reservation_001","dispatch_id":"dispatch_001"}
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_admit_001
Cache-Control: no-store
Content-Type: application/json
X-Send-Grant: granted

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RESERVED","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_id_001"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:03:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

**固定报文 · 原命令重放（不发起出站）**

```http
HTTP/1.1 200 OK
X-Request-ID: req_admit_replay_001
Cache-Control: no-store
Content-Type: application/json
X-Send-Grant: not-granted

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RESERVED","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_id_001"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:03:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

### 3.4.1 合并预占与首次发送权 · `POST /internal/v1/usage/invocations/{invocation_id}/reservation-admissions`（P0-BG 目标）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/usage/invocations/{invocation_id}/reservation-admissions`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`meteringBearer`。 |
| `Idempotency-Key` | string | 是 | — |
| `X-Task-Delegation` | string | 是 | 确切 WORKER/TASK 的计量动作委托；不替代网关 mTLS 与服务凭据。 |
| `X-Request-ID` | `Id` | 否 | 仅可信同步上游可接续，否则新建，不作为权威操作坐标。 |
| `traceparent` | string | 否 | 仅接续可信有效上下文，无效则重建，不用于授权或幂等。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `invocation_id` | Path | 原物理调用 ID。 | 是 | — |
| `dispatch_id` | Body | 原 `PREPARED` 的不透明派发 ID。 | 是 | — |
| `request_digest` | Body | 最终出站请求摘要，`sha256:` 加 64 位小写十六进制；规范为 §3.4 的 `dashu-model-dispatch-v2`。 | 是 | — |
| `binding` | Body | 严格执行绑定对象；与现行领取在线核对。 | 是 | — |
| `binding.task_id` | Body | 原任务不透明 ID。 | 是 | — |
| `binding.attempt_id` | Body | 原尝试不透明 ID。 | 是 | — |
| `binding.claim_id` | Body | 原领取不透明 ID。 | 是 | — |
| `binding.epoch` | Body | 正 JSON 安全整数。 | 是 | — |
| `runtime_config_ref` | Body | 严格 `{id,version_id,digest}`；确切锁版配置。 | 是 | — |
| `model_ref` | Body | 严格 `{id,version_id,digest}`；锁定逻辑模型，不接受请求选择新模型。 | 是 | — |
| `profile_digest` | Body | 精确能力依据摘要；在线核对发布世代。 | 是 | — |
| `price_version` | Body | 锁定费率版本；在线复核。 | 是 | — |
| `input_tokens` | Body | 非负 JSON 安全整数；可信网关对最终报文的输入测量。 | 是 | — |
| `max_output_tokens` | Body | 正 JSON 安全整数；显式输出上限。 | 是 | — |
| `accept_before` | Body | UTC RFC 3339；网关可接受首次许可的上限。计量按该值、当前任务/领取截止、能力截止及本域许可策略取最早值，已过期拒绝。 | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.background-invocation-admission-target.yaml`；原分册的阶段和分支约束仍适用。

**调用方与入口。** 仅登记的实际受管 Higress 出站对端直接以 mTLS 加计量专用 Bearer 访问，同时携带 `X-Task-Delegation`（本分支始终代表确切任务）；租户、环境、员工归因和受信出站身份从在线核验的服务/任务上下文取得，不由 JSON 含混指定。仅 `WORKER/TASK`、单模型、原始调用物理出站；无 Query。强制 JSON 且正文 ≤8192 字节。`Idempotency-Key` 必填，16–128 位 `[A-Za-z0-9_-]`；作用域为租户、环境、稳定网关服务身份和本操作。摘要覆盖 Path 调用 ID 与全部规范化 Body，排除凭据和诊断头，按原调用还须唯一绑定 `dispatch_id` 和报文摘要。

- 正文所有字段均不可空；无 Query。
- 计量按权威已核验的执行上限、费率和账户集合计算占额，不收客户端金额。

**原子提交与回执。** 先重验当前调用方及对象权限；同原键同参且获准重放仅回原受理快照，不重复预占或再授权；同键异参 `409002`，同调用换键、错派发/摘要、状态或期限冲突 `409001`。首次执行先核验当前外域授权、执行绑定及锁版事实，失败或不可核验即拒绝；然后在计量本域同一事务核对本域裁决围栏与全部适用硬额度，并绑定已核验的执行及锁版事实、保存不可变锁价快照、提交预占、派发绑定和原回执。外域撤权或执行换代不与计量事务原子排序；网关取得原首次许可后仍按原契约执行出站终验与持久 `SEND_INTENT`，不增加校验轮次。成功 `200`，`data:{invocation_id,reservation_id,dispatch_id,request_digest,dispatch_state,expires_at}`，`dispatch_state=ADMITTED`，`expires_at` 是原许可截止，不表示占额释放；仅第一次确认提交的原直连响应可带 `X-Send-Grant: granted`，重放为 `not-granted`。业务回执不授予发送权。网关必须匹配该次原始 HTTP 请求、原进程持有的 `PREPARED`、全部回显和期限；客户端或代理禁止自动重试、重定向该 POST。未收到 `granted`、已过期、最终在线复核失败/未知或 `SEND_INTENT` 提交未确认均不发送。恢复进程不能续领原发送权；回执、跟踪 ID、进程重启、缺值或未知头均不能补授权。

**错误与恢复。** 格式、缺字段、越界分别 `400001/400002/400003`；Bearer `401001/401002` 带挑战；已确认拒绝 `403001`，不可见 `404001`；额度用 `429003/429004`；存储/依赖不可用 `503001/503002/503003/503004`，适配器上游超时 `504001`，内部失败 `500001`。未知按原 `invocation_id` 调 §3.3 的 `GET /internal/v1/usage/invocations/{invocation_id}/reservation`，由受权对账身份重验对象。读回不携带 `X-Send-Grant`，确认 `ADMITTED`、查无记录、超时或重启均不授权出站，不换键、不回退旧分步路径；占额按原调用的计量确证对账。

**调用示例**

按 `openapi.background-invocation-admission-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/usage/invocations/inv_demo/reservation-admissions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Task-Delegation: <task-delegation>
Content-Type: application/json

{
  "dispatch_id": "dispatch_demo",
  "request_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "binding": {
    "task_id": "task_demo",
    "attempt_id": "attempt_demo",
    "claim_id": "claim_demo",
    "epoch": 5
  },
  "runtime_config_ref": {
    "id": "config_demo",
    "version_id": "v1",
    "digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  },
  "model_ref": {
    "id": "model_demo",
    "version_id": "v2",
    "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
  },
  "profile_digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
  "price_version": "price_demo",
  "input_tokens": 120,
  "max_output_tokens": 80,
  "accept_before": "2026-12-25T12:45:30Z"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
X-Send-Grant: granted
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "invocation_id": "inv_demo",
    "reservation_id": "reservation_demo",
    "dispatch_id": "dispatch_demo",
    "request_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "dispatch_state": "ADMITTED",
    "expires_at": "2026-12-25T12:45:20Z"
  }
}
```

**补充示例**

**示例。** `POST /internal/v1/usage/invocations/inv_demo/reservation-admissions`，登记网关 mTLS，`Authorization: Bearer <metering-service>`、`X-Task-Delegation: <binding-proof>`、`Idempotency-Key: admission-demo-0001`、`Content-Type: application/json`。以下为固定请求正文（示例来自目标 OpenAPI）。首次持久提交 → `200` 与 `X-Send-Grant: granted`；当前有权同键同参 → `200`、同一 `data` 与 `X-Send-Grant: not-granted`；同键异参 → `409`、`{"code":409002,"message":"同一幂等键对应的请求内容不一致","data":null}`，不返回发送许可。

```json
{
  "dispatch_id": "dispatch_demo",
  "request_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "binding": {
    "task_id": "task_demo",
    "attempt_id": "attempt_demo",
    "claim_id": "claim_demo",
    "epoch": 5
  },
  "runtime_config_ref": {
    "id": "config_demo",
    "version_id": "v1",
    "digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  },
  "model_ref": {
    "id": "model_demo",
    "version_id": "v2",
    "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
  },
  "profile_digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
  "price_version": "price_demo",
  "input_tokens": 120,
  "max_output_tokens": 80,
  "accept_before": "2026-12-25T12:45:30Z"
}
```

### 3.5 `POST /internal/v1/usage/invocations/{invocation_id}/reconciliations` · reconcileInvocation

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/usage/invocations/{invocation_id}/reconciliations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| invocation_id | Path | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| reason | Body | string | 必填 | 安全的查证理由 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

**P0-BG 调用约定（不改线规）。** 本 POST 为获权计量对账主体的按需入口，不是网关报告超时或任务收尾的前置。已提交的合并准入在本域即具备持久恢复入口；到期查证未结清的 `RESERVED/RECONCILING` 直接复用同一账务裁决，无需自调 HTTP。外部请求、授权、响应及同键快照语义不变；未确认准入且无可信原占额仍按 §3.4.1 与 H-03 查证，不通过扫描推断 `NO_ADMISSION`。

当前获权的计量对账主体按原调用、预占和派发绑定查询可信网关、供应商或账本证据，不要求原员工委托有效，不创建新物理调用。

对账成功仅允许 `RECONCILING / SETTLED / RELEASED`，不返回 `RESERVED`；

证据未决返回 `200 RECONCILING` 并保留占额；

必需源不可用返回 `503003/504001`，不得释放。

按 §3.1.1 裁决实耗、永久围栏及最终不计费。

网络重放沿用原对账命令键；

仅新的独立对账命令使用新命令键，不替换调用 ID 或准入键。

同键重放在当前验权后仅返回原命令快照，不重新裁决；

首次未决、随后已结算时，旧键仍返回原 `RECONCILING`，仅 §3.3 GET 读回当前 `SETTLED`。

不得据旧回执重发、释放或重复记账。

终态相反证据持久登记异常并冻结相关新准入，不覆盖已记账事实。

**请求字段**（POST，JSON 请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED、RECONCILING、SETTLED、RELEASED | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.dispatch_state | NOT_ADMITTED、ADMITTED、FENCED | 必填 | NOT_ADMITTED 未准入；ADMITTED 已占用发送权；FENCED 永久禁止发送 |
| data.dispatch_id | string / null | 必填 | 原网关派发绑定，不证明已提交 SEND_INTENT；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决保留全部原占额，终态归零 |
| data.actual_units | string / null | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/usage/invocations/invocation_id_001/reconciliations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "reason": "供应端迟到回执核对"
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
    "invocation_id": "invocation_id_001",
    "reservation_id": "reservation_001",
    "state": "RECONCILING",
    "dispatch_state": "ADMITTED",
    "dispatch_id": "dispatch_001",
    "account_refs": [
      "account_project",
      "account_id_001"
    ],
    "unit": "TOKEN",
    "price_version": "price_001",
    "bound_units": "100",
    "held_units": "100",
    "actual_units": null,
    "expires_at": "2026-12-20T04:03:00Z",
    "receipt_ref": null,
    "ledger_refs": [],
    "evidence_conflict": false
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/reconciliations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_reconcile_001
Idempotency-Key: reconcile-command-001
Content-Type: application/json

{"reason":"供应端迟到回执核对"}
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_reconcile_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RECONCILING","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_id_001"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:03:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

### 3.6 `POST /internal/v1/usage/invocations/{invocation_id}/settlements` · settleInvocation

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/usage/invocations/{invocation_id}/settlements`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| invocation_id | Path | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| receipt_ref | Body | string | 必填 | 可信最终回执或零用量证据引用 |
| actual_units | Body | string | 必填 | 可信回执可验证的实际用量；未知不提交结算，已核验零为 `0`。 |
| unit | Body | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| price_version | Body | string | 必填 | 锁定费率及定点精度版本 |
| occurred_at | Body | date-time | 必填 | 来源事实发生时间（UTC） |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

仅当前获权的回执适配器或计量对账主体可结算；

原员工委托失效不阻止历史结算。

按原调用、租户环境、锁版模型与供应商、发生时间、费率、计费分项及最终性核验可信证据。

首期可通过 `receipt_ref` 取得上述事实；

`actual_units` 是可核验的测量声明，不是金额权威，证据不足走待核对而非提交零。

已准入且有可信实耗才结算；

超出预占亦须如实记账，告警并阻断受影响的新准入。

原账户、账本与回执同事务完成，重复证据不双计；

冲突返回 `409001` 并登记异常，冲正入口另行评审。

结构化 `usage_evidence` 不是当前线规，未确认前不得发送额外字段。

**请求字段**（POST，JSON 请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | SETTLED | 必填 | 本操作成功回执固定值；重放不代表当前状态，最新事实查 §3.3 |
| data.dispatch_state | ADMITTED | 必填 | 本操作成功回执固定值；重放不代表当前状态，最新事实查 §3.3 |
| data.dispatch_id | string | 必填 | 原网关派发绑定，不证明已提交 SEND_INTENT；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决保留全部原占额，终态归零 |
| data.actual_units | string | 必填 | 可信最终实耗，允许可信零 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string | 必填 | 可信最终回执引用，必须与原调用和原派发匹配 |
| data.ledger_refs | string[] | 必填 | 非空、去重；逐原账户核实不可变账项，按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/usage/invocations/invocation_id_001/settlements HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "receipt_ref": "receipt_001",
  "actual_units": "120",
  "unit": "TOKEN",
  "price_version": "price_001",
  "occurred_at": "2026-12-20T04:02:00Z"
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
    "invocation_id": "invocation_id_001",
    "reservation_id": "reservation_001",
    "state": "SETTLED",
    "dispatch_state": "ADMITTED",
    "dispatch_id": "dispatch_001",
    "account_refs": [
      "account_project",
      "account_id_001"
    ],
    "unit": "TOKEN",
    "price_version": "price_001",
    "bound_units": "100",
    "held_units": "0",
    "actual_units": "120",
    "expires_at": "2026-12-20T04:03:00Z",
    "receipt_ref": "receipt_001",
    "ledger_refs": [
      "ledger_project",
      "ledger_employee"
    ],
    "evidence_conflict": false
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/settlements HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_settle_001
Idempotency-Key: settle-command-001
Content-Type: application/json

{"receipt_ref":"receipt_001","actual_units":"120","unit":"TOKEN","price_version":"price_001","occurred_at":"2026-12-20T04:02:00Z"}
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_settle_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"SETTLED","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_id_001"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"0","actual_units":"120","expires_at":"2026-12-20T04:03:00Z","receipt_ref":"receipt_001","ledger_refs":["ledger_project","ledger_employee"],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

### 3.7 `POST /internal/v1/usage/invocations/{invocation_id}/releases` · releaseInvocation

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/usage/invocations/{invocation_id}/releases`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| invocation_id | Path | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| evidence_ref | Body | string | 条件必填 | 已准入必填网关权威释放证据引用；有原占额且未准入可省略（请求 `{}`），由计量原子建立本域围栏并释放；不接受空值或占位值。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

仅当前获权的网关或对账适配器可申请释放，按 §3.1.1 独立核验证据并在计量事务内阻止原调用重新准入。

`ADMITTED` 后也允许使用可验真的网关永久未发围栏，不要求不存在的供应商回执；

若已进入 `SEND_INTENT` 或不能排除发包，则须有可信最终不计费证据。

释放回原账户，证据冲突返回 `409001` 并登记异常。

围栏线规未联合冻结前，不得接受客户端自报、超时或 `PREPARED` 作为替代证据。

**请求字段**（POST，JSON 请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RELEASED | 必填 | 本操作成功回执固定值；重放不代表当前状态，最新事实查 §3.3 |
| data.dispatch_state | FENCED | 必填 | 本操作成功回执固定值；重放不代表当前状态，最新事实查 §3.3 |
| data.dispatch_id | string / null | 必填 | 原网关派发绑定，不证明已提交 SEND_INTENT；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决保留全部原占额，终态归零 |
| data.actual_units | string | 必填 | 确证为零 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 按原调用核验释放依据；未准入由计量本域围栏裁决，不强制供应商回执 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**M-03 首期最小证据流程（线规与授权待会签）。** 沿用本操作和 `evidence_ref`，由计量按原调用事实选择受信来源，不接受调用方指定来源或 URL。证据与原租户环境、调用、预占相符；已准入还须匹配原派发、请求摘要与执行绑定。证据不可验真时不写释放账项。

| 原调用事实 | 最小处理方式 |
| --- | --- |
| 有原占额但未准入 | 请求可省略 `evidence_ref`；计量按原占额在同一事务内与准入互斥建立永久围栏、生成真实证据引用并释放原账，无需预先取得引用或访问网关。若准入先提交，拒绝无证据请求（409001），不得自动改走已准入释放。H-03 `NO_ADMISSION` 不替代原占额释放。 |
| 已准入且能确证未进入可能发包阶段 | 计量通过网关独立只读证据入口验 `NOT_SENT_FENCE`，须为与发送状态转换互斥的持久永久禁发事实。关门、超时、`FAILED` 或查无记录不能替代。 |
| 已进入 `SEND_INTENT` 或不能排除发包 | 仅接受可信并可独立复核的 `FINAL_NO_CHARGE`。没有最终性、来源不可用或 `UNKNOWN` 时保留全部原占额；可信最终零实耗走结算。 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/usage/invocations/invocation_release_001/releases HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "evidence_ref": "evidence_zero_001"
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
    "invocation_id": "invocation_release_001",
    "reservation_id": "reservation_release_001",
    "state": "RELEASED",
    "dispatch_state": "FENCED",
    "dispatch_id": "dispatch_release_001",
    "account_refs": [
      "account_project",
      "account_id_001"
    ],
    "unit": "TOKEN",
    "price_version": "price_001",
    "bound_units": "100",
    "held_units": "0",
    "actual_units": "0",
    "expires_at": "2026-12-20T04:03:00Z",
    "receipt_ref": "evidence_zero_001",
    "ledger_refs": [
      "release_project",
      "release_employee"
    ],
    "evidence_conflict": false
  }
}
```

**补充示例**

**固定报文 · 请求（独立释放分支：原已准入，确证最终不计费；不与结算样例共用调用）**

```http
POST /internal/v1/usage/invocations/invocation_release_001/releases HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_release_001
Idempotency-Key: release-command-001
Content-Type: application/json

{"evidence_ref":"evidence_zero_001"}
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_release_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_release_001","reservation_id":"reservation_release_001","state":"RELEASED","dispatch_state":"FENCED","dispatch_id":"dispatch_release_001","account_refs":["account_project","account_id_001"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"0","actual_units":"0","expires_at":"2026-12-20T04:03:00Z","receipt_ref":"evidence_zero_001","ledger_refs":["release_project","release_employee"],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

### 3.8 `GET /internal/v1/quota-accounts/{account_id}/balance` · getQuotaBalance

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/quota-accounts/{account_id}/balance`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| traceparent | string | 可选／见约束 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| account_id | Path | string | 必填 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

data.config_revision 表示账户配置版本，不随预占、结算变更；

不是余额响应 ETag。

私有计量读取：服务短期受众及可信员工委托，按当前主体/项目/账户动作授权；

默认本人；

授权源失败503002。

单账户余额不分页，按当前对象权限读取，`as_of` 为读取水位。

**请求字段**（GET 不发送请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | 响应请求追踪号 |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Balance | 必填 | 按上文对应权威事实返回或核验 |
| data.account_id | string | 必填 | 按上文对应权威事实返回或核验 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.limit | string | 必填 | 账户周期上限，不是分页条数 |
| data.settled | string | 必填 | 已确认结算量之和；未决调用不计入，不代表最终总耗量 |
| data.reserved | string | 必填 | 权威当前占额，含未知占额 |
| data.remaining | string | 必填 | 同单位定点计算 `max(0, limit - settled - reserved)`；超限仍保留实际已结算量 |
| data.as_of | date-time | 必填 | 权威读取水位对应时点 |
| data.config_revision | string | 必填 | 账户配置修订；非 HTTP ETag |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/quota-accounts/account_id_001/balance HTTP/1.1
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
    "account_id": "account_id_001",
    "unit": "TOKEN",
    "limit": "1000",
    "settled": "0",
    "reserved": "100",
    "remaining": "900",
    "as_of": "2026-12-20T04:02:00Z",
    "config_revision": "quota_config_001"
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
GET /internal/v1/quota-accounts/account_id_001/balance HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"account_id":"account_id_001","unit":"TOKEN","limit":"1000","settled":"0","reserved":"100","remaining":"900","as_of":"2026-12-20T04:02:00Z","config_revision":"quota_config_001"}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503002,"message":"身份或权限依赖不可用","data":null}
```

### 3.9 `GET /internal/v1/usage/summary` · getUsageSummary

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/usage/summary`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| traceparent | string | 可选／见约束 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| from | Query | date-time | 必填 | — |
| to | Query | date-time | 必填 | — |
| unit | Query | string | 必填 | — |
| project_ref | Query | string | 可选／见约束 | — |
| subject_ref | Query | string | 可选／见约束 | — |
| model_ref | Query | string | 可选／见约束 | — |
| task_id | Query | string | 可选／见约束 | — |
| channel | Query | HARNESS、DIFY、WORKER、GATEWAY、WORKFLOW | 可选／见约束 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

未指定主体默认本人；

管理跨度需独立授权；

时间区间左闭右开，最多31天；

unknown_count显式表示待核对数，settled不代表最终总耗量。

源不可用不得返0。

按同一授权范围、筛选条件及单位，以唯一 `invocation_id` 去重，包含未出站预占；

不将多账户分录累加为调用用量。

物理出站次数另凭可信出站事实统计。

私有计量读取：服务短期受众及可信员工委托，按当前主体/项目/账户动作授权；

默认本人；

授权源失败503002。

汇总不分页，按当前授权范围一次聚合，`as_of` 为读取水位。

**请求字段**（GET 不发送请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | 响应请求追踪号 |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | UsageSummary | 必填 | 按上文对应权威事实返回或核验 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.settled | string | 必填 | 已确认结算量之和；未决调用不计入，不代表最终总耗量 |
| data.reserved | string | 必填 | 权威当前占额，含未知占额 |
| data.unknown_count | integer | 必填 | 同单位、同授权范围及筛选条件下最终用量未确定的去重调用数 |
| data.as_of | date-time | 必填 | 权威读取水位对应时点 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/usage/summary?from=2026-12-19T12%3A00%3A00Z&to=2026-12-19T12%3A00%3A00Z&unit=%E7%A4%BA%E4%BE%8B%E5%90%8D%E7%A7%B0 HTTP/1.1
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
    "unit": "TOKEN",
    "settled": "0",
    "reserved": "100",
    "unknown_count": 1,
    "as_of": "2026-12-20T04:02:00Z"
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
GET /internal/v1/usage/summary?from=2026-12-20T00%3A00%3A00Z&to=2026-12-21T00%3A00%3A00Z&unit=TOKEN HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"unit":"TOKEN","settled":"0","reserved":"100","unknown_count":1,"as_of":"2026-12-20T04:02:00Z"}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503002,"message":"身份或权限依赖不可用","data":null}
```

### 3.10 `GET /internal/v1/usage/invocations` · listUsage

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/usage/invocations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| traceparent | string | 可选／见约束 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| from | Query | date-time | 必填 | — |
| to | Query | date-time | 必填 | — |
| project_ref | Query | string | 可选／见约束 | — |
| subject_ref | Query | string | 可选／见约束 | — |
| model_ref | Query | string | 可选／见约束 | — |
| task_id | Query | string | 可选／见约束 | — |
| channel | Query | HARNESS、DIFY、WORKER、GATEWAY、WORKFLOW | 可选／见约束 | — |
| state | Query | RESERVED、SETTLED、RELEASED、UNKNOWN | 可选／见约束 | — |
| cursor | Query | string | 可选／见约束 | — |
| limit | Query | integer | 可选／见约束 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

最大31天，默认本人；

未知用量不为零。

列表和详情按唯一 `invocation_id` 展示获权记录；

包含未出站预占是目标要求，缺少真实发生时间时基础报文无法表达，按 M-02 联审门禁处理。

`RESERVED/UNKNOWN` 的 `settled` 必须为 null；

`SETTLED` 的 `settled` 为已确认用量（允许可信零），`reserved` 为零；

`RELEASED` 的两者均为零。

私有计量读取：服务短期受众及可信员工委托，按当前主体/项目/账户动作授权；

默认本人；

授权源失败503002。

按权威源过滤后分页；

每页验权，游标绑定范围、条件、水位。

**请求字段**（GET 不发送请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | 响应请求追踪号 |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | UsageList | 必填 | 按上文对应权威事实返回或核验 |
| data.items | Usage[] | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.items[].employee_id | string / null | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].execution_subject_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].task_id | string / null | 必填 | 根任务；脱离任务执行时为 null |
| data.items[].project_ref | string / null | 必填 | 授权上下文校验的项目引用 |
| data.items[].resource_id | string | 必填 | 已授权的实际调用资源 |
| data.items[].model_ref | string / null | 必填 | 实际模型引用；非模型调用可空 |
| data.items[].channel | HARNESS、DIFY、WORKER、GATEWAY、WORKFLOW | 必填 | 实际执行入口；DIFY 仅为历史记录值 |
| data.items[].environment_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.items[].reserved | string | 必填 | 权威当前占额，含未知占额 |
| data.items[].settled | string / null | 必填 | 实际已确认用量；单条未知为 null |
| data.items[].state | RESERVED、SETTLED、RELEASED、UNKNOWN | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.items[].occurred_at | date-time | 必填 | 来源事实发生时间（UTC） |
| data.next_cursor | string / null | 必填 | 范围及水位绑定的翻页游标；末页 null |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/usage/invocations?from=2026-12-19T12%3A00%3A00Z&to=2026-12-19T12%3A00%3A00Z HTTP/1.1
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
        "invocation_id": "invocation_id_001",
        "employee_id": "employee_001",
        "execution_subject_ref": "device_001",
        "task_id": "task_001",
        "project_ref": "project_001",
        "resource_id": "res_model",
        "model_ref": "logical_model_001",
        "channel": "HARNESS",
        "environment_ref": "test",
        "unit": "TOKEN",
        "reserved": "100",
        "settled": null,
        "state": "UNKNOWN",
        "occurred_at": "2026-12-20T04:02:00Z"
      }
    ],
    "next_cursor": null
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
GET /internal/v1/usage/invocations?from=2026-12-20T00%3A00%3A00Z&to=2026-12-21T00%3A00%3A00Z HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"items":[{"invocation_id":"invocation_id_001","employee_id":"employee_001","execution_subject_ref":"device_001","task_id":"task_001","project_ref":"project_001","resource_id":"res_model","model_ref":"logical_model_001","channel":"HARNESS","environment_ref":"test","unit":"TOKEN","reserved":"100","settled":null,"state":"UNKNOWN","occurred_at":"2026-12-20T04:02:00Z"}],"next_cursor":null}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503002,"message":"身份或权限依赖不可用","data":null}
```

### 3.11 `GET /internal/v1/usage/invocations/{invocation_id}` · getUsage

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/usage/invocations/{invocation_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| traceparent | string | 可选／见约束 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| tracestate | string | 可选／见约束 | 仅随可信父链 |
| X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| invocation_id | Path | string | 必填 | 原调用标识，原样传递，不转换或重生成 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

私有报表监听器使用此路径，`invocation_id` 为可信执行入口分配的不透明调用标识（1–128 字符，匹配 `^[A-Za-z0-9_.:-]+$`，不限定 UUID），要求控制面短期服务凭据、可信员工委托及独立 `usage.read` 决策。

默认计量监听器上的同名预占恢复接口不变，控制面必须配置独立报表上游，禁止混用。

单条明细不分页；

读取前后复核当前权限修订，对象不可见与不存在统一返回 404001，授权源故障返回 503002。

目标详情投影：缺少可信证据时，`model_ref`、`channel`、`unit`、`reserved` 等字段以显式 `null` 表示未知，不把内部上下文类型当成渠道。

额度从调用各账户净额一致后取值一次，未确认 `settled` 保留 `null`；

`measurement.cost_state=UNKNOWN`、`costs=[]` 不代表零成本。

现有四值投影中，`CONFIRMED` 和 `ESTIMATED` 均须有金额行且分别只含确认、估算金额；

`NOT_APPLICABLE` 必须为空数组。

每币种最多一行；

旧版部分确认表示待会签，不得冒充最终确认。

此处描述目标契约，不代表已发布接口切换。

**请求字段**（GET 不发送请求体）：

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
| --- | --- | --- | --- |
| header.X-Request-ID | string | 必填 | 响应请求追踪号 |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Usage | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.employee_id | string / null | 必填 | 按上文对应权威事实返回或核验 |
| data.execution_subject_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.task_id | string / null | 必填 | 根任务；脱离任务执行时为 null |
| data.project_ref | string / null | 必填 | 授权上下文校验的项目引用 |
| data.resource_id | string | 必填 | 已授权的实际调用资源 |
| data.model_ref | string / null | 必填 | 实际模型引用；非模型调用或缺少可信模型证据时可空 |
| data.channel | HARNESS、DIFY、WORKER、GATEWAY、WORKFLOW / null | 必填 | 实际执行入口；DIFY 仅为历史记录值，未知为 null |
| data.environment_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.unit | string / null | 必填 | 同一锁定费率单位，不跨单位汇总；缺少可信依据为 null |
| data.reserved | string / null | 必填 | 权威当前占额；未决且缺少可信依据为 null，终态为零 |
| data.settled | string / null | 必填 | 实际已确认用量；单条未知为 null |
| data.state | RESERVED、SETTLED、RELEASED、UNKNOWN | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.occurred_at | date-time | 必填 | 来源事实发生时间（UTC） |

`data.measurement` 必填，历史事实或不获准的明细按 `InvocationMeasurement` 表达未知，不能以空成本列表推断零。

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**调用示例**

按 `openapi.metering-recovery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/usage/invocations/invocation_id_001 HTTP/1.1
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
    "invocation_id": "invocation_id_001",
    "employee_id": "employee_001",
    "execution_subject_ref": "device_001",
    "task_id": "task_001",
    "project_ref": "project_001",
    "resource_id": "res_model",
    "model_ref": "logical_model_001",
    "channel": "HARNESS",
    "environment_ref": "test",
    "unit": "TOKEN",
    "reserved": "100",
    "settled": null,
    "state": "UNKNOWN",
    "occurred_at": "2026-12-20T04:02:00Z",
    "measurement": {
      "resource_version_id": "model_v3",
      "provider_ref": null,
      "price_version": "price_001",
      "org_ref": null,
      "session_id": null,
      "workflow_run_id": null,
      "node_id": null,
      "receipt_ref": null,
      "ledger_ref": null,
      "latency_ms": null,
      "result_status": "UNKNOWN",
      "token_state": "UNKNOWN",
      "tokens": null,
      "cost_state": "UNKNOWN",
      "costs": []
    }
  }
}
```

**补充示例**

**固定报文 · 请求**

```http
GET /internal/v1/usage/invocations/invocation_id_001 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","employee_id":"employee_001","execution_subject_ref":"device_001","task_id":"task_001","project_ref":"project_001","resource_id":"res_model","model_ref":"logical_model_001","channel":"HARNESS","environment_ref":"test","unit":"TOKEN","reserved":"100","settled":null,"state":"UNKNOWN","occurred_at":"2026-12-20T04:02:00Z","measurement":{"resource_version_id":"model_v3","provider_ref":null,"price_version":"price_001","org_ref":null,"session_id":null,"workflow_run_id":null,"node_id":null,"receipt_ref":null,"ledger_ref":null,"latency_ms":null,"result_status":"UNKNOWN","token_state":"UNKNOWN","tokens":null,"cost_state":"UNKNOWN","costs":[]}}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503002,"message":"身份或权限依赖不可用","data":null}
```


### 3.11A 按员工用量分页汇总与计量字段扩充（2026-12-22 补充，目标契约）

`GET /internal/v1/usage/employees` · `listEmployeeUsage`。计量域是唯一事实及聚合权威，由 Control Plane BFF 的专用服务受众携带可信员工委托访问；`usage.employees.list` 为独立管理读动作。请求头继承 §3.10（`Authorization`、可信 `X-Request-ID`/trace、适用 `X-Task-Delegation`）；不得把查询员工 ID 当作调用身份，不接受桌面直接访问内部接口。每页和下钻详情重新验证当前授权；权限源故障 503002、计量源不可用 503003，不返回虚假零值。GET 无 Body、幂等键不适用，响应头 `X-Request-ID`/`Cache-Control: no-store`，三字段 JSON；错误沿用 §3.10。

**请求字段**：`from`、`to`（必填 date-time；UTC 左闭右开、最长31天）；`subject_ref`（可选员工内部 ID）、`org_ref`（调用时组织）、`model_ref`、`provider_ref`、`project_ref`、`task_id`（可选 ID，1–128 字符，`^[A-Za-z0-9_.:-]+$`）；`channel`（可选 HARNESS/DIFY/WORKER/GATEWAY/WORKFLOW）；`cursor`（可选不透明 1–2048 字符）、`limit`（1–100，默认50）。另支持 `employee_query`（可选 string，1–256 字符，按公开契约原样传递；不得截断，超限返回 HTTP 400／400003），通过获准员工目录按姓名/账号搜索并取得当前查询范围内的稳定 ID，计量域与其他条件取交集；不允许跨库扫描或客户端拉取全量过滤，目录不可用明确报错。省略不传空字符串，AND 过滤。该新增列表未指定员工时只列调用记录中、当前授权交集内的员工；不存在或不可见对象不披露细节，系统归因 null 不列为虚假员工。既有 §3.9/3.10 仍默认本人；扩展 `org_ref`、`provider_ref` 与 WORKFLOW 渠道。DIFY 仅用于历史计量记录查询，不允许作为新执行渠道。

**HTTP 200 响应字段**：`data.items[]`（0–100 项，`employee_id:string`、`display_name:string|null`、`metrics:UsageMetrics`）、`data.next_cursor:string|null`、`data.as_of:date-time`；字段均必填，空列表为 []。与《大树控制面 API 协议 V1.0.10》§98A 的 `EmployeeUsageList`、`UsageMetrics`、`TokenUsage`、`CostAmount`、`InvocationMeasurement` 使用完全相同线上字段、类型、空值、计量和币种语义。增强批次启用时，§3.9 的 `UsageSummary` 新增 `metrics`，其旧 `unit` 仅约束既有单单位字段；§3.10 的列表新增 `as_of`，列表项新增 `measurement`，§3.11 详情复用已有 `measurement` 并按增强版本扩展费用状态。旧报文仅保留为基础投影示例，不作为新能力的完整报文。不得由 BFF 或客户端拼页汇总。

计量域的在线授权按显式部署装配：授权权威在专用 mTLS 监听器提供 `POST /internal/v1/usage-access/decisions`（只判权、不修改授权）；仅对证书链有效且与预配计量服务证书匹配的调用方开放。计量侧提交已验证的服务/员工委托主体、动作、筛选或对象引用及预期修订；权威返回请求回显、当前授权修订和允许/拒绝。请求级及逐对象结果必须使用同一修订；连接、证书、报文或权威异常映射为 503002。默认启动不挂载报表，必须显式提供计量库、权限权威、服务身份与游标签名配置；隔离联调策略不能作为生产权限规则。

计量域先按可读对象范围及条件过滤，再按 `employee_id`、唯一 `invocation_id` 聚合，稳定 employee_id 升序；明细沿实际发生时间/调用 ID 稳定倒序。游标绑定授权修订、租户环境、筛选和读取水位，状态变化需重新查询，不用聚合缓存裁决预算。显示名由授权目录查得或为 null，不跨库 JOIN。对账、迟到回执、价格修订按原调用 ID 去重/冲正；汇总确认金额和估算金额分列，未知不填0、币种分组。记录数包含未出站预占，物理出站次数仅凭可信证据；非模型 Token 不适用，缓存/推理子项不重复计入总量。

**个人用量清单与费用预估补充（目标需求，报文待评审）。** §3.9–3.11 默认本人，按当前授权提供日／月及指定时间区间、资源、模型、项目、任务和渠道筛选。计量域在统一读取水位及相同授权条件下提供按实际模型及原币种分组的 `UsageMetrics` 与调用明细，按唯一调用事实计数；额度账户单位分别读取已用、预留及剩余。按执行时锁定的价格版本和可信计量分项计算费用，未结算的 `estimated_amount` 单列，同一调用、币种及锁定分项确认后只替换该分项估算；缺失价格、用量或成本证据以未知表示。执行前费用预估应经原任务预算预览调用计量域，使用选定的模型、可确认的输入及输出等上限和适用费率，返回币种、估算依据、价格版本及可确定性，不创建预占或结算记录。资源筛选、模型分组响应及预览的具体扩展字段须与控制面 API §06、§96–98A 共同评审冻结；不新增平行统计库、不修改已实现的隔离报表范围或降低授权要求。

**隔离报表启动配置（当前实现，非生产启用）**：

仅限 `local-managed` 和字面回环 HTTPS 地址。各进程默认不启用报表；身份验证、业务判权、计量读取任一失败，不允许降级到模拟数据或隐含授权。

| 组件 | 显式开关 | 新增配置及信任边界 |
|---|---|---|
| 大树 Identity | `-enable-usage-report-credentials`，同时启用本地密码登录和平台 mTLS | `IDENTITY_USAGE_REPORT_KEY_FILE`（32 原始字节）、`IDENTITY_USAGE_REPORT_CLIENT_CA_FILE`、`IDENTITY_USAGE_REPORT_CLIENT_CERT_SHA256`；后两项为 计量服务 报表验证专用证书，使用已有控制面证书签发。 |
| 计量服务 | `-usage-report-pilot`，独立监听器，与任务、写计量及模拟模式互斥 | `GOVERNANCE_USAGE_REPORT_DSN_FILE`、`GOVERNANCE_USAGE_REPORT_CURSOR_KEY_FILE`（32 原始字节）、`GOVERNANCE_USAGE_REPORT_BFF_ID`；复用租户和环境配置。入站使用 `GOVERNANCE_USAGE_REPORT_SERVER_{CERT,KEY}_FILE`、`GOVERNANCE_USAGE_REPORT_BFF_{CA,CERT}_FILE`；两个出站权威分别配置 `GOVERNANCE_USAGE_REPORT_IDENTITY`、`GOVERNANCE_USAGE_REPORT_AUTHORITY` 前缀的 `_ORIGIN`、`_CA_FILE`、`_CLIENT_CERT_FILE`、`_CLIENT_KEY_FILE`。 |
| 控制面 | `CONTROL_USAGE_REPORT_PILOT=1`，仅 HTTPS managed profile | `CONTROL_USAGE_GOVERNANCE_ORIGIN`、`CONTROL_USAGE_GOVERNANCE_CA_FILE`、`CONTROL_USAGE_GOVERNANCE_CLIENT_CERT_FILE`、`CONTROL_USAGE_GOVERNANCE_CLIENT_KEY_FILE`；报表服务地址和证书均不得复用任务/目录入口。 |

报表员工短期委托受众固定为 `governance-metering-report`。大树 Identity 通过 `POST /internal/v1/identity/usage-report-credentials` 签发，通过 `POST /internal/v1/identity/usage-report-credential-verifications` 在线校验有效会话；身份响应不代表业务对象放行。计量服务 使用独立读取角色（仅需 `meter.invocations`、`meter.invocation_scope`、`meter.reservation_commands`、`meter.ledger` 的 SELECT 和 schema USAGE），启动时检查强制 RLS、所有权、列级写权限等；不连接控制面数据库。不自动生成真实授权策略，授权权威仍须提供当前修订和对象决策。上述开关的模块级验证不等价于三进程及桌面端到端验收。

**扩展写入证据候选（非本次线规，不改变 §3.2 / §3.6）**：下列 `WORKFLOW` 写分支、`context` 和 `usage_evidence` 仅用于后续联合评审，不得发送到本轮兼容预占或结算接口。P0-BG 使用 §3.4.1；结算通过原 `receipt_ref` 验证必要证据。

| 接口 | 增量字段/行为 | 约束 |
|---|---|---|
| §3.2 reservations | `body.channel` 支持 WORKFLOW；`body.context` 为 object，新启用调用链必填；字段 `provider_ref`、`session_id`、`workflow_run_id`、`node_id`（string/null，均必填） | 仅可信网关/执行端与授权快照核验一致后固化；实际员工、执行主体、组织、租户环境由已验证委托和授权事实提取，不接受请求自报；`version_id`、`model_ref`、`bound.price_version` 原字段保留 |
| §3.6 settlements | `body.usage_evidence` 为 object，新启用调用链必填；字段 `provider_ref`（string/null）、`resource_version_id`（string）、`model_ref`（string/null）、`token_state`（CONFIRMED/PARTIAL/UNKNOWN/NOT_APPLICABLE）、`tokens`（TokenUsage/null）、`latency_ms`（integer/null）、`result_status`（SUCCESS/FAILED/CANCELED/UNKNOWN）均必填 | 以原 `receipt_ref` 证明并核验，与原调用锁版/实际受控路由一致；厂商不提供的分项为 null，未确定最终结算量仍走 §3.5 对账、不因增加分项提前结算。成本由计量域按原锁定价格版本、币种及核验事实计算/对账，不接受客户端或网关自报权威成本。账本引用由计量域产生 |

调用实际发送事实来自受控出口的可信记录/回执，不把预占或发送准入直接当作已出站。未知结果、部分确认、经证实零使用分别保留；证据冲突按原调用核对，禁止二次发送或二次计费。迁移历史事实时可空字段为 null，未补齐不得伪造数据；新功能启用范围须验证上述上下文和证据能够保存并回读。幂等指纹覆盖新增请求证据字段，旧键异参仍按既有 409002 规则处理。仅依据供应商可信明确口径填充 Token 总量；缓存及推理 Token 可能重叠，不从分项推算未知字段。费率计算及供应商账单差异走原计量/对账边界，不建立第二账本。

**固定报文（合成数据）**：

```http
GET /internal/v1/usage/employees?from=2026-12-20T00%3A00%3A00Z&to=2026-12-21T00%3A00%3A00Z&limit=50 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Task-Delegation: <trusted-delegation>

HTTP/1.1 200 OK
X-Request-ID: req_usage_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"items":[{"employee_id":"employee_001","display_name":"测试员工","metrics":{"invocation_count":2,"physical_call_count":1,"unknown_count":1,"tokens":{"input_tokens":"8000","output_tokens":"2000","total_tokens":"10000","cached_input_tokens":null,"reasoning_tokens":null},"token_unknown_count":1,"costs":[{"currency":"CNY","confirmed_amount":"0.26","estimated_amount":null}],"cost_unknown_count":1}}],"next_cursor":null,"as_of":"2026-12-21T00:05:00Z"}}
```

### 3.12 以批准后的绝对值变更额度：`POST /internal/v1/quota-changes`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/quota-changes`
- 调用方：BFF＋额度管理员及有效审批。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**请求 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Path | — | — | 无。 |
| — | Query | — | — | 无。 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| account_id | Body | id | 是／不可空 | 计量域核算的额度账户标识；默认值或来源：无 |
| approval_id | Body | id | 是／不可空 | 已锁定本次动作与输入的审批标识；默认值或来源：无 |
| input_digest | Body | digest | 是／不可空 | 已确认输入的规范化摘要；默认值或来源：无 |
| expected_policy_revision | Body | string | 是／不可空 | 授权或计量策略版本；expected 前缀为调用方前置条件；默认值或来源：无 |
| new_limit | Body | int64 | 是／不可空 | 已预占量、已结算量或调整后的额度绝对值，以字段名为准；≥0，非差值；默认值或来源：无 |

**响应约定**

**响应 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**响应正文：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.account_id | id | 是／不可空 | 服务端返回 | 计量域核算的额度账户标识 |
| data.new_limit | int64 | 是／不可空 | 服务端返回 | 已预占量、已结算量或调整后的额度绝对值，以字段名为准 |
| data.policy_revision | string | 是／不可空 | 服务端返回 | 授权或计量策略版本；expected 前缀为调用方前置条件 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"account_id":"account_id_01","new_limit":1,"policy_revision":"example"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

**行为与补充说明**

**旧稿保留供对照：** 此调额写接口和以下报文不作为目标入口。

目标为 `GET /quota-accounts`、`POST /quota-change-requests`、`POST /quota-change-requests/{approval_id}/fulfillments` 和私有 `GET /quota-change-requests/{approval_id}`，均位于 `/internal/v1`。

- 申请成功返回审批创建结果，不代表应用。已有账户同时传 `account_id` 与 `baseline_config_revision`，新建两者都不传；配置修订不是余额 ETag。审批锁定绝对额度和作用范围、主体、单位、周期，办理不接受改写。
- 先持久登记办理意图，按稳定业务标识消费或查询原审批。消费未知不写额度；消费确认后，同一计量事务重验配置/新建唯一键、即时实耗及占额，再记录应用和回执。确证基线失效或降额低于实耗加占额，持久记录未应用及原因；未知仅按原办理查证，不再消费。`fulfillQuotaChange` 成功保持 `Balance` 快照，实时余额另读。
- 私有查证必须分别表达审批状态及计量应用状态。审批已消费不能推导额度已应用；查不到有权事实或依赖不可用不能填为未应用。回执字段、办理标识绑定和原因码仍属待联合冻结候选，不投射到现行公开 `/api/v2`。

**行为：** 200 参见字段表。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/quota-changes HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"account_id":"account_id_01","approval_id":"approval_id_01","input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","expected_policy_revision":"example","new_limit":1}
```

**补充示例**

**请求**：

```http
POST /internal/v1/quota-changes HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"account_id":"account_id_01","approval_id":"approval_id_01","input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","expected_policy_revision":"example","new_limit":1}
```

#### 3.12.1 审批调额：稳定办理、恢复及回执（M-06 业务已定，线规待会签）

**两个权威、两条状态轴。** 审批 §3.2／§3.3 只提供批准及一次性消费事实；计量私有 `readQuotaChangeReceipt` 才回答本域额度是否应用。公开 `fulfillQuotaChange` 成功仍返回原办理时 `Balance` 快照；读实时余额另走余额接口。不新增审批路由，不把私有办理回执挂到公开接口。

**稳定绑定规则：** 计量先验当前办理动作权限和原审批对象、动作及摘要，再按可信租户、环境、领域动作和 `approval_id` 查找唯一办理；首次持久绑定 `fulfillment_id`、`consumption_id`、获批对象/配置修订或新建唯一键，以及原输入摘要。HTTP `Idempotency-Key` 仅重放该 HTTP 命令，不决定业务办理身份。代理人变化仍须重新验权，不能为同批准生成第二个办理；同键异参按 `409002`，同审批下不同业务内容或绑定冲突按业务冲突处理，不进入第二次消费。跨实例恢复只能使用持久绑定，不凭当前余额反推此前是否办理。

| 已确认的事实 | 私有办理回执及待会签表示 | 恢复动作 |
|---|---|---|
| 原审批获准可读，能确证从未登记办理、亦无本领域消费 | `NOT_CONSUMED + NOT_STARTED`，`fulfillment_id=null`，不带余额或原因 | 只有有权且符合当前规则的首次办理才可启动；读接口不消费。仅查无关联或依赖超时不足以返回此组合。 |
| 已登记办理，但审批消费请求结果未知 | `UNKNOWN + UNKNOWN`，回原 `fulfillment_id`，不带余额或原因 | 按原 `approval_id` 和 `consumption_id` 查证；不换键、不写额度。不因审批查证返回不可见、超时或无权而推断未消费。 |
| 已确认原审批消费，但计量写入尚无可信终态 | `CONSUMED + UNKNOWN`，回原 `fulfillment_id`，不带余额或原因 | 先查原办理的计量权威回执；证实未提交且仍可恢复时，以同一办理继续裁决，不再消费；恢复时重验配置修订/新建唯一键、已结算及持有额。 |
| 已确认消费，且计量事务持久裁决不能应用 | `CONSUMED + NOT_APPLIED`，回原 `fulfillment_id` 及确定原因，不带余额 | 不重试旧办理以覆盖新配置。变更申请条件或额度须发起新审批；保留原消费和拒绝记录。 |
| 已确认原消费和计量应用事务提交 | `CONSUMED + APPLIED`，回原 `fulfillment_id`、原办理余额快照，原因为空 | 同一获权办理重放返回原快照，不再消费或变更。当前余额变化不能改写快照。 |

**恢复裁决（本域，不扩展公开状态）：** `CONSUMED + UNKNOWN` 仅表明应用终态未确认，不是继续写入的许可。计量先查原办理，在持久确认未提交且原意图仍可恢复后，才由获权办理主体按原标识重验并继续；不能证明未提交时仅查证。BFF 不根据该组合自行判断可重试，不重新消费。恢复触发方式及主体待会签。

**机器候选状态约束：** `QuotaChangeReceipt.NOT_APPLIED` 仅用于原审批已确认消费、且计量已持久裁决不能应用，排除 `UNKNOWN + NOT_APPLIED`。消费前明确不准办理仍返回既有拒绝，不新增终态。若评审确需记录「确定未消费且已终止」，另定证据和状态分支。原因先按「配置基线变化」「新建业务唯一键冲突」「降额低于已结算加持有额」三类评审，具体枚举值及错误映射待确认。`200 UNKNOWN` 仅用于成功读取到的持久未决事实；读不到权威结果按既定错误返回，不能临时构造 `NOT_STARTED` 或 `NOT_APPLIED`。

| 待联验场景 | 判定标准 |
|---|---|
| 两个获权办理者对同一批准使用不同 HTTP 键并发提交 | 绑定同一业务办理；任意时点最多一笔原消费、一笔有效配置变更，回执一致。不同输入不得穿透原审批锁定内容。 |
| 审批提交后回包丢失；另一次在计量提交后回包丢失 | 前者查原消费，确认前不写额度；后者查原计量办理，不再消费。恢复后按真实状态返回原回执。 |
| 消费后配置基线过期，或预占使已结算加持有额高于拟降后额度 | 持久记录 `NOT_APPLIED` 及确定原因，旧上限和历史账不被覆盖。 |
| 另一租户、无权办理者或原办理者权限被撤销后读取 | 每次按当前动作及原对象范围验权，不泄露历史回执，也不凭曾获权重放写入。 |

**仍待审批、计量和控制面确认：** 原标识的回读方式、原因码、恢复主体及受众。唯一办理作用域按本节及方案 §4.8 执行。`NOT_APPLIED` 已限制为确认消费后的确定裁决；其余扩展组合和成功／冲突／未知固定报文随联合确认收口。本候选不改变 M-06 是否纳入本次 P0-BG 的额度证据门槛。

### 模块验收与待决事项

回执迟到保留原预占并对账。释放按 §3.1.1 验证永久未发围栏或最终不计费证据，本地超时不能代替证据。

并发预占不能突破上限；相同物理调用重复回执只结算一次；确认无用量与实际结算冲突时不重复过账。


#### 3.12.2 自动调额办理及独立审批材料（联合评审候选）

仅策略明确允许且无需独立人工复核时由计量域受信服务主体触发 §3.12.1 的同一办理能力；保留现有 `fulfillQuotaChange` 请求与成功 `Balance` 快照响应，不新增自动办理写接口。自动与人工按租户、调额用途、审批 ID 唯一绑定原 `fulfillment_id` 和 `consumption_id`、摘要；按原批准绝对额度办理，不执行增量加减。获批通知仅唤醒，消费前重验资格，消费确认后在应用事务中重新核对配置修订或账户新建唯一键，以及实际已结算加持有额。禁止二次消费、覆盖新配置、从当前余额反推历史成功；审核要求变化或批准失效则暂停，按 §3.12.1 裁决，不让人工绕过。

| 方法及路径 | 候选响应和边界 |
|---|---|
| `GET /internal/v1/quota-change-requests/{approval_id}/inputs` | 专用调额审批输入，只返回原不可变申请，不读取当前额度替换原内容；按原审批/对象/版本及摘要核验。对应公开候选 `GET /api/v2/quota-change-requests/{approval_id}/inputs`；允许获权审批人、申请人及办理者按职责读取，不因可见审批状态而允许读取材料。 |
| 既有私有 `GET /internal/v1/quota-change-requests/{approval_id}` | 复用 §3.12.1 的两轴回执；对应公开候选 `GET /api/v2/quota-change-requests/{approval_id}/fulfillments`。按当前授权读取原办理，不产生消费或额度写入，实时余额另查。公开投影采用同一五种状态组合，不因超时或查不到就返回 NOT_STARTED。 |

调额输入候选字段：`approval_id:id`、`object_id:id`、`object_version:id`、`input_digest:digest`、`input`（严格采用正式 `requestQuotaChange` 请求字段和账户/配置基线成对条件）。`absolute_limit` 使用十进制字符串，单位沿用原 `unit`，周期为原 UTC 起止（起点早于终点）。现有 `getApprovalInputs` 的两类 Schema 不变；不为旧严格消费者混发第三类报文。

新增公开读接口及私有输入路径均待统一权限、审批、计量、控制面联合冻结；现有私有回执还需确定字段 Schema 与服务身份受众。无权、不可见、状态冲突、依赖故障按公共约定及动作登记映射；候选 `NOT_APPLIED` 必须携带已登记确定原因，不新增未批准错误码。自动办理未启用前仍按现行人工路径验收。

## 消费者映射与收敛要求（原 §7）

§3.4.1 是首期目标写入，§3.2/3.4 不作降级路径。恢复读取 §3.3，员工用量读取 §3.9–3.11A；控制面只透传获权读及调额请求，不记账。余额按单位和配置修订读取，超额如实保留、可用额最低为零；当前配置修订从余额接口取得，不以 ETag 表示。公开既有路径、状态和类型保持兼容；增强汇总、列表筛选及统计字段须同时确认投影口径、消费者兼容性和启用范围后发布。

| 原模块 | 控制面 operationId | 外部方法/路径（省略 /api/v2） | 私有目标（省略 /internal/v1） | 对照原设计 |
|---|---|---|---|---|
| 计量 | `listQuotaAccounts` | `GET /quota-accounts` | `GET /quota-accounts` | 缺失或仅有实现辅助路由，补目标契约 |
| 计量 | `getQuotaBalance` | `GET /quota-accounts/{account_id}/balance` | `GET /quota-accounts/{account_id}/balance` | 第 3 章余额投影已收敛；配置修订非 ETag，实现待验 |
| 计量 | `requestQuotaChange` | `POST /quota-change-requests` | `POST /quota-change-requests` | 缺失或仅有实现辅助路由，补目标契约 |
| 计量 | `fulfillQuotaChange` | `POST /quota-change-requests/{approval_id}/fulfillments` | `POST /quota-change-requests/{approval_id}/fulfillments` | 原有语义，须收敛字段/门禁 |
| 计量 | `getUsageSummary` | `GET /usage/summary` | `GET /usage/summary` | 第 3 章固定报文已收敛；实现待验 |
| 计量 | `listUsage` | `GET /usage/invocations` | `GET /usage/invocations` | 第 3 章固定报文已收敛；实现待验 |
| 计量 | `getUsage` | `GET /usage/invocations/{invocation_id}` | `GET /usage/invocations/{invocation_id}` | 独立用量详情，不是恢复查证 |
| 计量 | `listEmployeeUsage` | `GET /usage/employees` | `GET /usage/employees` | 独立管理读动作，候选 |

## 机器可读详细契约与路由清单

下表列 `dashu-metering` 目标宿主评审契约；路径统一省略 `/internal/v1`。兼容候选不等于生产开放，发布契约未改变。

| 评审 OpenAPI 文件（目标宿主） | 方法与路径 |
|---|---|
| [openapi.metering-recovery-v1-review.yaml](<../../../dashu-ai-services/metering/dashu-metering/openapi.metering-recovery-v1-review.yaml>) | `POST /usage/invocations/{invocation_id}/reservations`<br/>`GET /usage/invocations/{invocation_id}/reservation`<br/>`POST /usage/invocations/{invocation_id}/admissions`<br/>`POST /usage/invocations/{invocation_id}/reconciliations`<br/>`POST /usage/invocations/{invocation_id}/settlements`<br/>`POST /usage/invocations/{invocation_id}/releases`<br/>`GET /quota-accounts/{account_id}/balance`<br/>`GET /usage/summary`<br/>`GET /usage/invocations`<br/>`GET /usage/invocations/{invocation_id}` |
| [openapi.quota-management-v1-review.yaml](<../../../dashu-ai-services/metering/dashu-metering/openapi.quota-management-v1-review.yaml>) | `GET /quota-accounts`<br/>`POST /quota-change-requests`<br/>`POST /quota-change-requests/{approval_id}/fulfillments`<br/>`GET /quota-change-requests/{approval_id}` |
| [openapi.background-invocation-admission-target.yaml](<../../../dashu-ai-services/metering/dashu-metering/openapi.background-invocation-admission-target.yaml>) | `POST /usage/invocations/{invocation_id}/reservation-admissions` |
| [openapi.domain-projection-review.yaml](<../../../dashu-ai-services/metering/dashu-metering/openapi.domain-projection-review.yaml>) | `GET /usage/employees` |
| [openapi.task-budget-v1-review.yaml](<../../../dashu-ai-services/metering/dashu-metering/openapi.task-budget-v1-review.yaml>) | `POST /task-budget-checks` · 只读预检，同一 `resource` 仅出现一次，估算值不同也不得重复；不占额、不授许可；缺少必要权威事实不能返回 `AVAILABLE`。 |
| [openapi.task-tariff-v1-review.yaml](<../../../dashu-ai-services/metering/dashu-metering/openapi.task-tariff-v1-review.yaml>) | `GET /task-tariffs/current` · 目标按获权租户及环境读取有效锁版费率；禁止缓存和回退，历史结算不使用此入口的当前费率。 |

**待冻结：** `GET /internal/v1/usage/employees`（§3.11A）已补独立 `dashu-metering/openapi.domain-projection-review.yaml` 候选（2026-12-25）；私有候选已按公开 `employee_query` 上限 256 对齐，须实测 128、129、256、257 字符及多字节输入，确认员工目录支持完整查询，完成管理范围、聚合分页、目录故障与逐页重新授权验证后再合入主契约。

运维查证复用公共约定中的 `GET /internal/v1/diagnostic-links`，仅返回本域获准事实；宿主级诊断路由的机器约束仍待确认，不计入上列 18 项业务操作。

### 操作级验收矩阵（2026-12-26）

依据计量方案 §4.3–4.8、§7。每行只描述已获权的有效请求及重点反例；通用鉴权、幂等和错误规则仍适用。写操作返回原办理快照，查证返回当前权威事实。表中“待会签”表示业务结果已定但报文或交接方式未冻结，不代表允许临时放行。全部写入副作用须在隔离联验中核对，不能以 Schema 成功代替。

**逐接口静态检查（2026-12-26）：** 18 项私有操作及其中 8 项控制面公开映射均通过本轮已覆盖的检查。两列数字为各自通过的操作级请求及响应 JSON 示例数（含错误示例），不是业务用例数。无示例的两项以构造报文检查；`—` 表示无对应公开映射。公开侧另核对方法、路径、查询参数、请求体、成功响应及 HTTP 状态集合。

**通过范围：** 仅指 `check_metering_contracts.py` 对七份 OpenAPI、固定报文及列明断言的离线验证。示例或反例通过不等于整行预期结果及副作用已实测。以下各项均未据此认定已会签、冻结或通过真实联验；以最后一列及联合确认清单为准。

| 操作 | 私有静态 | 公开静态 | 已验证范围 | 前置状态 | 证据与反例 | 预期结果 | 账务副作用 | 尚待确认或联验 |
|---|---|---|---|---|---|---|---|---|
| `reserveAndAdmitBackgroundInvocation` | 通过（3例） | — | 请求字段、许可规则及 HTTP 错误码交叉校验 | 新调用，根预算可用或明确不适用 | 当前委托、绑定、锁价、全部硬账户；最后额度并发争抢 | 首次确认 `200 ADMITTED` 且 `granted`；同键重放 `not-granted`；任一账户不足拒绝 | 全部 HOLD 与唯一许可同事务；失败无部分占额 | 根预算、授权及锁价待会签；并发与丢包待联验 |
| `reserveInvocation` | 通过（23例） | — | 正上界、预占状态及账户绑定 | 兼容分步，新调用 | 可信绑定，正上界；零或负数拒绝 | `201 RESERVED + NOT_ADMITTED`，不授许可 | 全账户一次预占，重放不增账 | 只限兼容分步；不作首期回退，原子占额待联验 |
| `admitInvocation` | 通过（18例） | — | 准入回执与首次许可、重放样例 | 兼容预占有效且未准入 | 原绑定、期限和派发一致；错绑或换键拒绝 | `200 RESERVED + ADMITTED`；仅首次授许可 | 占额不变，派发只绑定一次 | 只限兼容分步；派发唯一性及实际出站待联验 |
| `readReservation` | 通过（14例） | — | 查证状态、原绑定及无许可头 | 已有原调用 | 当前查证权限和原对象；旧员工委托失效不阻断 | `200` 当前权威状态，不授许可；查无记录不推断未发 | 无 | 查证受众待会签；任务验真另走候选 `readAttemptMeteringFacts`；未决 FENCED 已排除，实际状态竞争待联验 |
| `reconcileInvocation` | 通过（18例） | — | 对账排除 RESERVED，旧快照与当前状态分离 | 未决或已终态 | 原绑定及可信证据；必需源不可用与已知未决分开 | `200 RECONCILING` 或可信终态；源不可用按 `503003/504001`；矛盾隔离 | 未决保留全额；终态只记一次 | 证据、权限、锁价待会签；未决 FENCED 已排除，实际状态竞争待联验 |
| `settleInvocation` | 通过（18例） | — | 结算状态、可信零、账项引用及原调用绑定 | 已准入，未结算或同证据重放 | 原回执、完整分项、历史费率；可信零、超上界、迟到 | `200 SETTLED + ADMITTED`，有回执和账项；证据不全不得成功 | 原账实耗一次，冲减全部 HOLD；超限阻断新准入 | 最终分项、历史锁价、未决映射候选已补；来源验真待会签、超限入账待联验 |
| `releaseInvocation` | 通过（18例） | — | 释放状态、派发与证据引用、账项去重 | 未准入，或已准入但有确证 | 本域永久围栏、网关未发围栏或最终不计费；可能发包后仅最后一类有效 | `200 RELEASED + FENCED`；超时、查无记录、仅 FAILED 不得成功 | 原账释放一次，永久禁止重发 | 本域原子围栏、网关统一证据和未决映射候选已补；实际验真待会签、竞态待联验 |
| `checkTaskBudget` | 通过（构造报文） | — | 构造预检请求和三种结果；资源去重断言 | 任务预览 | 同一资源不得重复；必要事实缺失 | `AVAILABLE`、`INSUFFICIENT` 或 `UNKNOWN`；重复估算不得当作有效预检 | 无建账、占额或许可 | 受众待会签；只读副作用待联验 |
| `getCurrentTaskTariff` | 通过（构造报文） | — | 构造费率报文；有效期及围栏唯一性断言 | 当前预览 | 获权资源及有效费率，禁止旧缓存回退 | 仅当前费率；不充当历史锁价证明 | 无 | 当前费率来源待联验；历史锁价另行会签 |
| `listQuotaAccounts` | 通过（15例） | 通过（15例） | 分页参数、账户 ID 去重及跨页反例 | 授权范围可读 | 当前授权交集、分页绑定 | 仅返回获权账户，缩权后拒绝旧游标 | 无 | 逐页验权、缩权及游标水位待联验 |
| `getQuotaBalance` | 通过（15例） | 通过（15例） | 非分页、账户关联及定点余额公式 | 原账户可读 | 同单位、同周期、同水位；超限实耗 | 单账户余额，剩余按零截底，不截断实耗 | 无 | 权威余额、同水位及对象权限待联验 |
| `requestQuotaChange` | 通过（20例） | 通过（19例） | 账户与基线配对、周期及申请摘要示例 | 已有账户或合法新建意图 | 已有账户与配置基线成对；缺一拒绝 | `201` 原审批对象及摘要 | 不改余额 | 审批消费契约待会签；按实际额度依赖纳入首期 |
| `fulfillQuotaChange` | 通过（19例） | 通过（19例） | 办理对象、审批摘要、绝对额度及余额示例 | 已批准且办理获权 | 唯一消费与办理绑定；降额低于已结算加持有额 | 成功返回原快照；消费确认且持久拒绝才记未应用 | 最多一次配置变更；拒绝不覆盖旧配置 | 消费恢复、错误映射待会签；并发降额及原快照重放待联验 |
| `readQuotaChangeReceipt` | 通过（15例） | — | 消费与应用 12 种组合仅允许 5 种 | 当前获权查原审批 | 原办理及消费事实；不可见或超时不推断未办理 | 五种组合见 §3.12.1；读不到权威结果返回错误 | 无消费、无调额 | 受众及恢复主体待会签；提交未知查证待联验 |
| `getUsageSummary` | 通过（15例） | 通过（15例） | 非分页、汇总封装及固定报文 | 同一获权范围和单位 | 双账户同一未出站预占 | 单次聚合，不重复累计，未决不填零 | 无 | 未出站时间筛选待会签；多账户单次聚合待联验 |
| `listUsage` | 通过（15例） | 通过（15例） | 状态空值、调用 ID 去重及跨页反例 | 获权列表 | 原过滤及水位，当前权限复核 | 按调用去重，未决实耗为空，终态无占额 | 无 | 未出站时间表示待会签；分页及权限待联验 |
| `getUsage` | 通过（15例） | 通过（15例） | 非分页、Token 一致性、旧版费用状态及样例关联 | 原调用可见 | 单条历史证据；缺失不填零 | 不分页；现有四值费用投影，旧版不接收 PARTIAL | 无 | 未出站时间、部分确认的旧版表示待会签 |
| `listEmployeeUsage` | 通过（15例） | 通过（15例） | 搜索长度、员工去重、子计数及币种断言 | 获权员工范围 | 历史归因、逐页验权，按调用及分项去重 | 子计数不超过调用数，币种唯一，未出站不计物理次数 | 无 | 目录、历史归因、逐页验权及增强版本待联验 |

**跨操作验收：** 同一调用的结算和释放是互斥分支，不是连续步骤。并发提交只允许一个终态；迟到相反可信证据按方案 §4.5 持久登记冲突，保留原终态和账项并冻结受影响的新准入。原准入响应丢失时只查原标识，查证、重放及故障恢复不得重新授予发送权。根预算准备及权威关系读取、网关证据入口和诊断均不计入上表 18 项；未签定前不得用其他接口替代。

### 冻结前联合确认清单（2026-12-25）

**已确认的首期范围与验收口径：**

1. **撤权沿用现行终验保证（M-04）。** 撤权权威提交后发起的终验、已知撤权、终验失败或未知均不得出站。终验通过至物理出站之间不承诺跨域原子顺序；已知撤权、围栏变化或许可失效仍须立即阻止出站。如将来要求撤权提交后绝无新出站，另行联合评审可串行化门禁，不用额外普通校验替代。
2. **P0-BG 优先完成后台单模型、同步、非流式闭环。** 共享预算、原子预占及首次许可、单次出站、可信结算和未知对账均在首期；增强报表另批。审批调额不默认并入首期：若首期额度配置实际依赖该流程，M-06 必须随首期验收；不得靠直写额度或手工改余额绕过审批。尚未核实实际额度配置依赖，不把调额视为已经排除。

**业务设计已定：** [计量技术方案 §4.8](<../../01-现行技术方案/大树计量服务技术方案-正式版-V1.0.md>) 为 M-01 至 M-07 的开发基线。下表列出已定裁决和仍需会签的线规；不代表各权威域已确认接口细节、契约已冻结或联调已通过。

| 编号／确认方 | 现有契约能证明什么、还缺什么 | 业务裁决／待会签线规 | 建议门槛 |
|---|---|---|---|
| M-01 任务中心 × 计量 | 技术方案 §4.3 已定共享根任务预算；`ExecutionBinding` 仅有领取任务、尝试、领取标识及纪元，不能从报文直接取得可信根任务关系。 | 任务中心提供当前权威根任务关系和预算；计量按租户、环境和根任务保持同一有效预算账户。根任务持久受理后、首次可执行派发前，由任务中心申请准备适用根预算；未知不派发，按原标识查证恢复。具体取证、准备和恢复报文待会签。不复用子任务 ID 当账户键、不让网关传入可支用账户、不在预检中建账。 | P0-BG；适用根任务预算时必须覆盖。 |
| M-02 计量 × 任务中心 × 控制面 | 技术方案 §4.3 定义 UTC 左闭右开及回原账；增强报表不能把入账周期和查询时间混作一个时点。 | 区分三个时点：准入权威时点选周期，可信实际发生时间用于历史查询，`as_of` 说明读取水位而非用量发生时间。持久绑定原账户、周期、配置修订、费率；不得用客户端时间选账，也不得在跨期回执上改扣新账。 | 账务归属为 P0-BG；增强报表水位单独冻结。 |
| M-03 网关 × 计量 | `ReleaseInput.evidence_ref` 有承载引用的位置；网关 §3.4 的 `INTENT/SENT/CONFIRMED/UNKNOWN/FAILED` 不表示「确证未发」。 | 保持 `evidence_ref` 引用形态，计量以当前获权服务身份通过网关专用只读证据入口独立验真持久事实：关联租户环境、调用、派发及原请求绑定，且围栏与开始可能发包的状态转换互斥。证据不可核实就持有原占额，不用 `FAILED`、查无记录或回执超时替代。证据载荷、动作、受众待会签。 | P0-BG；未发释放分支不得用未经确认的证据放行。 |
| M-04 Identity × 网关 × 计量 | Identity 正式协议 §5.1 已有双在线核验；技术方案 §4.4 明确终验与物理发送之间没有跨域原子顺序。历史查证与写账不要求原员工委托继续有效。 | 首期沿用现行终验保证：撤权提交后发起的终验、已知撤权、终验失败或未知均拒绝出站；不承诺终验通过到物理出站之间无竞态。若必须保证「撤权提交后绝无新出站」，重新联合设计可串行化门禁，不以加一次普通校验冒充。发送许可与历史查证、结算、释放的服务动作和受众分开确认。 | P0-BG；安全保证级别是范围决策。 |
| M-05 网关 × 计量 | `SettlementInput` 已有 `receipt_ref`、测量单位、锁定费率版本与发生时间；它不是最终费用证明。 | 首期通过原引用核对可信来源、原调用及派发、锁版模型/供应商、最终计费分项和实际发生时间；计量独立按原版本及其定点精度、舍入规则算账。`actual_units` 仅是可核对声明。分词上界、缓存计费含义和原费率可回读任一未证实，不开放对应硬预算路由；不增设客户端金额或回退当前费率。 | P0-BG；以真实试点模型与受限报文为准。 |
| M-06 审批 × 计量 | 审批 §3.2–3.3 已能消费和按原 `consumption_id` 查证；私有 `QuotaChangeReceipt` 候选能区分消费与应用，办理失败原因码尚未冻结。 | 复用审批原查证，不改审批路由。审批正文 §3.2–3.3 与 `openapi.approval-authority-v1-review.yaml` 的消费路径及标识须先对齐，指定唯一目标契约。由计量持久绑定唯一审批、原摘要、办理标识和消费标识；消费确认后本域事务裁决应用。应用提交未知时查计量原办理；只有已确认的拒绝才记录未应用及原因。不二次消费，不把审批状态投影成 `Balance`。 | 调额启用前；若随 P0-BG 所用额度配置一同启用，则为该范围的首期门禁。 |
| M-07 控制面 × 计量 | 控制面 §98A 与私有员工投影一致定义员工搜索 1–256 字符；增强汇总、列表及宿主运维诊断没有全部冻结。 | 维持既有公开投影，只在独立批次启用增强统计和员工目录搜索；逐页以当前授权交集分页，保留历史归因、水位及未知值。宿主 `diagnostic-links` 仅按公共约定查询本域可见引用，不是恢复真值的替代入口。 | 各自启用前；不能以拆批免除 P0-BG 对业务原调用的查证能力。 |

#### M-01／M-02 任务与计量交接（P0-BG 联审候选）

`dashu-ai-services/task/dashu-task/openapi.task-metering-handoff-v1-review.yaml` 独立记录 5 项任务／计量交接、4 项网关门禁、关闭及单成员查证、1 项原准入终局裁决及 1 项网关计量证据读取候选。不计入上表 18 项或 8 项公开映射，未授权、未注册。`/internal/v1` 按目标宿主路由；每次含重放均验证当前 mTLS 工作负载及与该工作负载绑定的短期 Bearer、独立动作、宿主受众及可信租户环境和原对象。下表能力标签、受众宿主均非正式签发值；Identity 会签前不下发权限。不传员工令牌或 `X-Task-Delegation`，不扩大现有执行绑定、账务查证或通用发送回执权限。

| 候选操作 | 最小调用主体 → 受众宿主 | 独立能力标签／对象校验 |
|---|---|---|
| `readRootBudgetBasis` | 计量根预算准备主体 → 任务中心 | `basisRead`／当前已受理的真实根任务及有效依据，不授权子任务冒充根任务。 |
| `prepareRootBudget` | 任务中心派发前准备主体 → 计量 | `prepare`／本域获准根任务、原准备标识、原键及依据版本。 |
| `readRootBudgetPreparation` | 任务中心准备查证主体 → 计量 | `preparationRead`／原准备标识映射原根任务及可信租户环境；不写账。 |
| `readExecutionRootBudgetBinding` | 计量后台准入主体 → 任务中心 | `bindingRead`／当前有效原四元组，旧纪元拒绝，不继承配置引导权限。 |
| `readAttemptMeteringFacts` | 任务中心终态查证主体 → 计量 | `factsRead`／历史原四元组和当前查证权限，不要求旧租约或员工委托有效。 |
| `initializeAttemptInvocationGate` | 任务中心首次实际执行授权主体 → 模型网关适配 | `gateInitialize`／当前持久领取、原四元组和执行准备意图；只初始化，不授执行或发送权。 |
| `closeAttemptInvocations` | 任务中心终态接纳或获权恢复主体 → 模型网关适配 | `closureWrite`／原四元组及权威接纳或恢复意图；不能关闭同租户其他执行。 |
| `readAttemptInvocationClosure` | 任务中心终态查证主体 → 模型网关适配 | `closureRead`／原四元组及当前查证权限；不继承关闭或发送权限。 |
| `readClosedAdmissionMember` | 计量终局裁决工作负载 → 原模型网关适配宿主 | `closureMemberRead`／原租户环境、关闭绑定及单成员；不继承集合读取或任何写权限。 |
| `finalizeUnknownBackgroundAdmission` | 持久关闭原绑定的登记受管网关 → 计量 | `admissionFinalize`／仅原日志中的可能已发起准入成员；验证可信关闭事实，不继承准入、查证、释放权限。 |
| `readInvocationMeteringEvidence` | 计量获权结算、释放或对账工作负载 → 原模型网关适配宿主 | `meteringEvidenceRead`／原单调用和原绑定的权威证据，只读，不授任何写账或发送权。 |

**上表 11 项状态以此为准。** “已纳入定稿”指业务规则；本节其他“候选／待会签”用语按下表解释，不重新发起已完成的业务评审。原 18 项私有和 8 项公开映射的标注不变。

| 层级 | 当前状态 |
|---|---|
| 业务规则 | H-01～H-04 已纳入正式设计基线，按既定职责和结果语义开发。 |
| 私有报文 | 本节所引评审 OpenAPI 已记录目标路径、报文、错误和动作候选，可供开发与静态契约检查；未经交接确认不视为已注册或可启用的正式私有线规。 |
| 实际接线与授权 | 原宿主、工作负载、受众、动作及证据来源须逐项确认；静态标签不是签发值，不得临时放宽权限。 |
| 真实验收 | 跨副本串行、日志完整性、权威关闭事实验真及长期未决恢复均待验证；静态检查不代替 `REL-05`。 |

##### P0-BG 根预算与终态交接实施验收清单

**已获项目技术决策人确认（2026-12-26，纳入正式版）：**

1. **只认现有受管网关的闭合证明。** P0-BG 出站必须经过同一个逻辑登记与关闭权威，各副本共享一致的持久门禁；不能排除旁路、不能证明登记完整或不能保证跨副本串行时，不放行该路由。Worker 自报、普通发送回执和计量空列表不能兜底。
2. **未知不判终态、不自动重派。** 原准入结果未知时仅按原绑定、原调用及原键查证，网关保持 `CLOSING`、任务保持 `RECONCILING`；不得据超时推断成功、失败、零费用或释放额度。告警、升级和人工介入时限可另定，不提供业务证据、不授重发或重派权限。

| 验收项 | 责任域 | 须提交的接线与验证依据 | 状态 |
|---|---|---|---|
| H-01 根预算准备 | 任务中心 × 计量 | 任务持久受理后、首次可执行派发前的唯一准备门禁；回包丢失按原 `preparation_id` 查证；依据变化、未知、错绑不得派发；准备不授发送权。 | 设计已定稿，待实施验收 |
| H-02 唯一登记与集合关闭 | 模型网关适配 × 任务中心 | 技术方向已确认：首次实际执行授权前持久初始化，原 `gate_ref` 贯穿授权与收口；关闭先于初始化只回 `NEVER_OPENED`。确认唯一受管宿主、跨副本一致性及初始化事实的传递验真；以旁路拒绝、迟到初始化、零调用和切换副本不漏记为验收场景，容量及留存待会签。 | 设计已定稿，待实施验收 |
| H-03 原准入恢复与终态核对 | 计量 × 模型网关适配 × 任务中心 | 技术方向已确认：计量直读原网关单成员关闭事实，`CLOSING` 可查证，不等待集合闭合；该事实仅是终局裁决前提，`NO_ADMISSION` 仍由计量持久裁决。确认原宿主定位、权威一致读取与查证失败验收；证据缺失只保持未决。以 `CLOSED` 后读取的完整计量快照核对原四元组及调用、派发、预占三标识；补充未知提交、迟到提交、错纪元、漏项与冲突反例。 | 设计已定稿，待实施验收 |
| H-04 逐操作授权 | Identity × 三个接口责任域 | 以 M-04 的首期 16 项授权矩阵会签，统一确认 11 项交接及证据候选及 5 项既有准入恢复操作的实际工作负载、目标宿主受众、既有凭据验真和对象范围；明确旧租约失效不阻止获权查证，校验越权、错受众、错对象及读权限冒用写操作。 | 设计已定稿，待实施验收 |

**实施验收交付：** H-01～H-04 已按项目技术决策人确认纳入正式设计基线，无需额外多人会签。各责任域提供实际接线、权限、证据来源及故障验证结果；缺失条件注明责任域及解决要求。静态通过不代替真实联验；`REL-05` 仍是实际模型调用放行门槛。此处不声称已取得各责任域独立签批或实际运行证据。

**H-03 原准入终局裁决（技术方向已确认，接口待会签）。** `POST /internal/v1/usage/invocations/{invocation_id}/admission-finalizations`；请求携原四元组、`gate_ref`、`closure_ref`、`dispatch_id`、`request_digest` 及独立 `Idempotency-Key`。先验当前获权受管网关；不接受 Worker 代报，不要求旧委托继续有效。计量在提交新裁决前，以独立动作调用原网关的 `readClosedAdmissionMember`，匹配可信租户环境、原四元组和全部引用、标识与摘要。`CLOSING` 即可证明已持久关门，不必等待 `CLOSED`；它不证明已出账、未准入或可以释放。查无、错绑、超时或权威不可读时不提交新裁决；未决仍按原键恢复。已持久提交的同键同参裁决在当前验权通过后可回读，不重新裁决。查证路径及凭据仍待网关、计量和 Identity 会签。

- **同一裁决点。** 以可信租户、环境、原 `invocation_id` 为唯一范围，原准入与裁决在计量本域抢同一个持久裁决点；检查和 HOLD／预占／首次许可登记不能分开提交。必须覆盖原待提交事务及迟到重试，不能按幂等键分槽，也不能用先读空再异步写围栏代替。禁入事实不得因普通幂等缓存到期、换键或副本切换失效；保留边界以原调用不再有任何准入路径为前提。
- **两个终局结果。** 原准入先提交，`200 ADMITTED` 带原 `reservation_id`，不授发送许可；永久禁入先提交，`200 NO_ADMISSION` 带 `decision_ref`，无预占或账项，不写 `RELEASED + FENCED`。如存在不匹配的预占、调用绑定或关闭事实，按冲突处理，不覆盖原事实。裁决不改变通用发送回执，也不证明物理未发或最终不计费。
- **未知只恢复原裁决。** 响应丢失、依赖未知或提交未知，网关仅按原裁决键同参重放；同键异参 `409002`，同对象换裁决键或错绑 `409001`。每次先验权；只回持久裁决，不重发准入，不由 `404`、超时或无许可推断未准入。拿到可信 `NO_ADMISSION` 回执前，相关成员不得因原结果未知而标记为未准入。

**M-01／M-02 联审依据：** [任务协调 API §4.7.1](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>) 根任务持久受理后、首次可执行派发前准备适用的唯一根预算；准备超时按原标识查证，不重建任务或额度。准备成功只表示所需账户已可用，不预占、不承诺剩余额度，也不代替准入事务中的全账户核验。

**终态接纳的并发边界。** 计量快照只证明本次读取时的事实，不是任务接纳租约；计量提交冲突与任务提交成功不跨域串行。任务中心按总体方案 V3.5 图 2B 保存接纳依据、阻断已知冲突；接纳时尚未知的冲突按计量方案 §4.5 处理，不回写任务终态或自动撤销成果票据，不新增接口。

**正常路径与恢复分离。** 原准备返回可信、匹配的 `READY` 时直接进入任务侧派发复验；父子任务和重试沿用原根账户，结果未知才按原标识查证。网关正常出站只调用一次合并准入，不串行跑预算预检、当前费率预览或兼容分步写，事务内账户与费率核验、出站前终验和持久发送意图不变。任务中心收到可信、匹配且完整的 `200 CLOSED` 后直接核对计量快照，不再补网关 GET。仅账务未决时，复用任务尝试恢复记录中仍可验真的原闭合证据，重读计量快照，不重做关闭；`202 CLOSING`、响应未知或原闭合证据缺失、错绑、不可验真时才查网关关闭状态。闭合证据只固定集合，不授权账务操作、不替代当前计量读，也不改变任何线规。H-03 只处理可能已发起且原准入结果未知的成员。

**准备与准入。** 计量按根任务查当前权威依据，不接受调用者传入限额。租户、环境、根任务、费用预算种类唯一；准备标识、原幂等键、依据引用和版本与账户回执同事务绑定。原键同参只回原快照；同键异参 `409002`，换键、换标识、错版或绑定冲突 `409001`，不得重置或增发预算。查无或不可见 `404001` 不证明未提交。依赖不可用 `503`、超时 `504` 或提交未知均阻断派发，先按原标识查证。`NOT_APPLICABLE` 仅由任务权威明确给出，不以账户不存在推导。合并准入按当前执行绑定重新取根关系，核验当前依据、原账户及适用配置；缺失或不符不写部分 HOLD、不授许可。不得把准备成功、预检或旧快照当作新的准入凭证。

**终态查证。** 计量按原四元组提供单次一致读取，列出该绑定下全部已登记调用的账务状态与冲突标志。未决不填零，无法取得完整快照不返回部分成功。任务中心在确认执行已停止且在途准入已核清后，独立核对受管入口的完整调用集合与计量事实，按调用和派发标识一一匹配，检查预占关联。不能证明集合完整、空集合无独立确证、重复、缺项、错绑、冲突或未决时不得接纳成功。需结算的调用须已结算；确认释放只证明解除占额。由计量对账主体处理未决，任务中心只复查原尝试。该投影不替代 §3.3，不返回账本或许可，不把旧租约作为当前鉴权条件。闭合候选见[网关适配 API §3.4.3](<企业复用与网关扩展/大树模型网关适配服务 API 接口详细设计 V1.0（评审稿）.md>)：网关 `CLOSED` 之后再读取计量，`ADMITTED` 三标识严格匹配，`NO_ADMISSION` 不得出现账务行。网关关闭围栏不替代计量终态或释放证据；涉及计量提交未知，只能按原调用查证或走独立获权的 H-03 终局裁决，不重提准入，不能通过暂时无记录判定无准入。候选尚待网关、任务、计量及 Identity 会签。

| 容易产生歧义的情形 | 账务验收期望（联审候选） |
|---|---|
| 准入按权威时点发生在 UTC 23:59:59，真实出站及实耗发生在次日，第三日才收到终态 | 周期型额度仍结算到原日账户；历史查询按可信事件发生时间归属次日，第三日的读取水位只说明已读到迟到事实。回执不覆盖时点，也不重扣次日账户。 |
| 新请求的计量准入权威时点恰好是 UTC 00:00:00 | 对日周期型账户命中新一天；同一根任务的预算不会因这次日切新开一份。若原调用只是在重放，不重新命中周期。 |
| 准备成功后，准入前配置修订变化或适用策略新增必需账户 | 不把准备时的快照当准入凭证。计量在原子准入时重验适用账户及修订；不得向旧快照指定的部分账户写 HOLD，或凭旧准备回执授予首次发送权。 |
| 根任务取消但某子调用已准入且出站结果未知 | 取消只阻止新的执行资格，不推断原调用零费用或自动释放；待可信证据到达仍处理原账。 |

未出站预占没有可信发生时间时，基础列表和详情的必填 `occurred_at` 无法表达该事实。含未出站预占是目标覆盖要求，不是现有基础报文已具备的能力；未会签前不得宣称该场景已通过，不得以读取水位伪造发生时间或静默漏计。候选方案：按准入权威时点筛选和排序未出站记录，独立表示该时点，实际发生时间缺失时为空；取得可信实际发生时间后按实际时点统计，账务仍归原周期。同一水位按调用去重。字段、兼容版本及跨期迁移须联合确认。以上是固定验收场景，不等于已确认的新字段、日周期配置或报表启用范围。任务/计量仍需确认准备和权威读取线规，以及跨期统计水位的具体表示和兼容方式。

**M-03／M-04／M-05 联审依据：** [模型网关适配 API §3.4.1](<企业复用与网关扩展/大树模型网关适配服务 API 接口详细设计 V1.0（评审稿）.md>) 已列出永久未发、最终实耗和最终不计费的证据责任、区分条件及反例；其 §3.4.2 记录已确认的设计选型：已准入调用的释放证据与通用 `GatewaySendReceipt.state` 分离，证据读取单独授权。现有 `evidence_ref`／`receipt_ref` 仍为引用，计量释放路径不变。正式证据载荷、验真入口、动作受众及具体费率证据须网关、计量、Identity 联合确认；本轮已形成统一证据读取候选及本域原子释放线规；尚待会签，不冻结。

#### M-04 逐操作权威与受众会签表（联审候选）

**P0-BG 首期授权基线（方案已确认，正式值待会签）。** `openapi.task-metering-handoff-v1-review.yaml` 的 `x-p0-bg-authorization.operations` 是本批唯一逐操作矩阵：11 项交接及证据候选及 5 项既有原子准入／恢复操作，按路由 `operationId` 定位。它不注册路由、不签发凭据，不改变现有请求响应 Schema。下表与 H-04 清单说明能力边界，P0-BG 的调用主体范围以该矩阵为准；兼容、控制面用量、审批调额和诊断不继承本矩阵权限。

1. **认服务。** 复用现有 mTLS 和绑定实际工作负载的短期宿主 Bearer，检查有效期、持有者和目标受众；不按接口另建令牌签发流程。逻辑调用主体由 Identity 与宿主映射到已登记工作负载；角色名称不是新增账号，也不能代替已核验的主体。无法区分不同权限主体时不得把权限合并放行。
2. **认动作。** 接收方用路由的 `operationId` 查明确登记的当前主体；不采信调用方自报动作，缺项默认拒绝。认证声明可以复用，`meteringRuntime` 本身不代表取得任何账务动作授权。重放、查证同样先验权。
3. **认对象。** 校验可信租户环境和矩阵的对象边界。`LIVE_TASK` 验当前任务委托及有效执行绑定，保留网关出站前终验；`CURRENT_FACT` 读当前领域权威事实，不额外签发员工委托；`HISTORICAL` 验当前服务权限与原对象，不要求旧租约、旧委托仍有效，不授执行或发送权。缺少可信证据仍不得写账或终局裁决。

拒绝语义沿用各接口已定义响应：凭据无效按 `401`；动作拒绝按 `403`，对象不可见按该接口既有拒绝约定，不能泄露存在性；必要的验权依赖不可用按已声明的依赖故障响应，阻断操作并保留已有未决状态，不返回空结果或假成功。H-04 会签只需确认实际主体、宿主受众、凭据装配和对象验权；没有正式映射不能运行放行。

每次调用、重放和查证均先验当前调用者、目标动作、租户环境及对象。在 `Authorization` 内部使用短期宿主受众，另按业务分支核验任务/员工委托或原历史绑定；网络对端识别、宿主受众、动作和对象范围互不替代。下表列出最小能力，不登记正式动作名和受众字面值，也不扩大任何现有凭据权限。

| 操作 | 建议的最小调用主体与可信绑定 | 只允许的效果／不得推导 |
|---|---|---|
| `reserveAndAdmitBackgroundInvocation` | 登记的实际受管出站网关，直连 mTLS + 计量专用 Bearer + 必填的当前 `X-Task-Delegation`，按原任务领取、租户环境、模型与最终报文绑定核验。 | 原子占额和登记首次发送权；只向首次确认请求发 `granted`，仍须网关终验并可靠提交发送意图。 |
| `reserveInvocation`、`admitInvocation` | 仅保留对已登记的兼容受管执行链；任务分支在线验当前任务委托，交互分支验受管调用者及对应会话事实。 | 仅适用各自兼容动作；不授予 P0-BG 回退资格，不因本表开放 DIFY 或新增执行形态。 |
| `readReservation` | 当前获权网关或计量对账主体，核对原调用与租户环境；不要求旧员工委托有效。 | 只读原占额、派发及处置事实。不存在或未知不授权发送，也不证明可以释放。 |
| `reconcileInvocation` | 计量对账主体及最终授权表明确允许的协作主体，按原调用、证据来源及对象授权。 | 查证原事实并按权威结果处置，不新增物理调用；不能因能查预占而获得此动作。 |
| `settleInvocation`、`releaseInvocation` | 结算为获权回执适配器或计量对账主体；释放为获权网关或对账主体。两者分别授权，都必须独立核验原证据。 | 仅处理历史账务；可信结算不等于有权释放，反之亦然。不能借旧员工令牌恢复原发送权。 |
| `checkTaskBudget`、`getCurrentTaskTariff` | 获权任务中心工作负载，校验部署范围及目标租户环境。当前候选只有 `taskPeer` mTLS；正式宿主凭据及动作如何装配待会签。 | 只读预检或当前费率；任务中心的工作负载权限不能调用占额或历史账务写入。 |
| `getQuotaBalance`、`getUsageSummary`、`listUsage`、`getUsage`、`listEmployeeUsage` | 获权控制面 BFF 与当前员工委托；针对本人、对象详情及跨员工管理分别判权，管理聚合不由本人读权限继承。 | 只返回当前权限交集；每页/下钻重新验权；不能把查询员工 ID 当身份，也不由 BFF 代记账。 |
| `listQuotaAccounts`、`requestQuotaChange`、`fulfillQuotaChange`、`readQuotaChangeReceipt` | 账户列表、申请、批准后办理及回执读取分别授权，核对当前代理主体与原对象。计量对账恢复服务主体若需独立读取/恢复，另确认权限及认证方式，不借用 BFF 员工身份。 | BFF 仅转发获权命令或读取；计量是配置及应用结果权威，审批是消费事实权威。能申请不等于能办理，能查审批不等于能查计量回执。 |
| `diagnostic-links`（另行冻结） | 工单覆盖的受限值班身份，逐对象及引用验权。 | 查询本域关联引用，不接入公开报表，也不授予账务、证据明细或跨域权限。 |

**机器线规待收口点：** 恢复、对账、结算、释放当前在机器契约上共享 `meteringRuntime` 认证声明；它不能表达上表的逐动作权限。普通用量及余额候选将 `X-Task-Delegation` 标为条件用，员工聚合要求该头，调额分册使用必填 `X-Governance-Delegation`。这些是分册的现状，不是允许任选委托头；应由 Identity、计量及消费者确认正式名称、何时必填、签发与校验对象、受众和拒绝语义。历史账务不为旧员工委托补签，不以桌面令牌或供应商凭据替代服务间认证。

**联合验收反例（待执行）：** ① 只有 mTLS、只有 Bearer、缺当前任务委托或旧纪元，均不能完成新准入；② 拿只读预占凭据尝试对账/结算/释放，或拿结算凭据尝试释放，均拒绝；③ 已撤权员工不能发起新调用，当前仍获权的历史服务可以处理持久可信的原回执；④ 本人读权限不能查员工聚合，申请权限不能办理；⑤ 绑定另一租户或环境、上一页后权利收窄、诊断获得引用后无权下钻，均不泄露业务事实。拒绝要区分凭据无效、动作拒绝和必要授权依赖失败；不以空结果掩盖依赖故障。确认后再同步正式声明、响应报文和正反例。

#### M-05 锁定费率与最终用量的验收口径（业务已定，证据待会签）

[计量技术方案 §4.6](<../../01-现行技术方案/大树计量服务技术方案-正式版-V1.0.md>) 已定按锁定版本、可信最终用量和定点规则计价。`getCurrentTaskTariff` 是任务预览的当前有效费率读取，不是结算时的历史费率查证入口；首期不因补齐计价证据而在网关合并准入前加一次私有费率请求，也不把当前费率返回体直接扩成账本凭据。

当前费率须满足 `effective_at ≤ 权威读取时点 < ends_at`，按实际时点比较。同一租户环境、单位与价格版本下，资源围栏（资源版本及摘要、绑定及世代）必须唯一；重复、冲突或未命中有效期时不得据此估算可用预算或准入。

| 阶段 | 计量须取得或留存的权威事实 | 不成立时的结果 |
|---|---|---|
| 任务预览 | 获权租户环境下的当前有效费率及可信执行上界。结果仅用于估算，非账务写入。 | 无当前有效费率或可靠上界时，不返回可用预算或零价的假结果。 |
| 合并准入 | 对原调用核验报价版本与租户环境、供应商、实际锁版资源及能力适配；核验最终报文输入上界及显式输出上限。由计量权威确认该版本覆盖可适用的最高收费情形、币种、计费计量单位、最小计费单位、精度、舍入方式及舍入时点。与占额同事务绑定可回读的锁定版本及原应计账户。 | 匹配关系、收费上界或锁版规则无法确认时，不写部分 HOLD、不授许可。不能因为预览成功而放行，不能靠假设缓存命中降低上界。 |
| 历史结算 | 用原 `invocation_id` 与 `receipt_ref` 核验来源、派发及实际路由、供应商、原资源版本、实际发生时间、适用最终分项及最终性。数值按分项语义归一化；例如缓存输入是输入子集时不能重复并入总输入。计量按原版本可重复计算，不能采用调用方传入的金额。 | 原版本不可读、关键分项不全、或无法证明厂商结论是最终事实，保留原账并待核对；不是零用量，也不允许按当前费率重记。已核验实耗超上界仍如实记账并触发阻断。 |
| 历史核对 | 原费率失效后仍可在业务查证窗口内按原版本读回；辨别「当前不可用作新准入」与「历史版本不存在或不可核实」。`occurred_at` 是业务发生时间，不以回执接收时间重选费率或账户周期。 | 旧费率缺失或相同版本内容冲突，单独登记异常；不补造版本、不替换计价单位、不跨币种求和。 |

**定点固定算例（合成数据，不是供应商报价）。** 同一费率版本：每百万未缓存输入 2.20、缓存输入 0.44、输出 8.80，币种 CNY。仅此算例约定先合计再取到 0.01，预占向上、结算半入；线上规则须以各自锁定费率版本为准。输入上界 100,000、输出上限 30,000，按全部未缓存计算上界 `0.484`，占额 `0.49`。可信最终回执为总输入 60,000（其中缓存 10,000）、输出 10,000，按未缓存 50,000 加缓存 10,000 计算原值 `0.2024`，结算 `0.20`，释放原预占差额 `0.29`。若只收到总输入、而计费必需的缓存拆分仍未知，结果是待核对，不沿用预占时的无缓存假设来确定实耗。

**首期精简证据协议（联审候选）：** 原子准入与 HOLD 同事务保存本域不可变锁价快照（原账户及周期、实际路由与资源围栏、价格版本、币种、单位、各费率及分项语义、最低收费、精度和舍入规则）；保留至原调用及账务不再需要恢复和审计，不依赖外部当前价。网关持久记录最终事实后沿用原结算或释放命令与引用；计量从原准入保存的宿主调用一次 `readInvocationMeteringEvidence`（`GET /internal/v1/gateway/invocations/{invocation_id}/metering-evidence`，独立动作 `meteringEvidenceRead`），统一读取最终用量或释放证据，不串行读取通用发送回执和费率。请求中的 `actual_units`、`unit`、`price_version`、`occurred_at` 仅为核对声明，原单位实耗及账务金额由计量独立计算；引用、绑定及声明都须匹配。可信零仍结算；不要求供应商支持未验证的分项，不能证明封顶或最终计价的路由不放行。对账复用同一事实入口，不新增恢复协调器。

**统一异常映射（结算、释放、对账）：** 当前权威已读到但证据未完备（包括必要分项未知）时，结算/释放返回 HTTP 409 / 409001（前置业务状态不满足，并非必然证据冲突）；对账返回 200 RECONCILING。必要依赖不可用返回 503003（本域数据库或授权依赖分别 503001、503002），等待上游超时返回 504001，响应违反契约返回 502001；原对象不可见返回 404001，不能当作未发。可信证据冲突或错版返回 409001 并隔离登记，原终态不得覆盖。以上未决情况保留原占额，不授发送权；已提交的同键命令按原成功快照恢复，不因后来依赖不可用重复写账。缺证不以空值或零值伪装成功。真实超上界仍如实记账并阻断受影响的新准入。

**会签要交付的证据：** 计量提供锁定版本回读方式和字段解释（范围、资源版本、分项、精度/舍入及时点、留存）；网关提供实际受限路由的保守输入上界、输出封顶及脱敏最终回执样例；双方明确缺证分支与错版拒绝。确认后再把证据字段及固定报文同步到 OpenAPI。本节不声明 DeepSeek 当前报价、支持的厂商分项或实际硬预算能力已经验证，也不替代网关 §3.4.1 的未发证据联审。

#### M-07 报表与诊断的独立启用门禁（业务已定，启用待会签）

| 操作 | 当前两侧机器契约已覆盖 | 仍待发布评审 |
|---|---|---|
| `getUsageSummary` | 基础单位汇总、已有 `as_of`、`channel` 已含 `WORKFLOW` | `org_ref`、`provider_ref` 与 `metrics`；基础单位投影的 `unit` 过滤不能重复或排除适用调用的 Token／成本指标。 |
| `listUsage` | 基础调用列表、既有分页、`channel` 已含 `WORKFLOW` | `org_ref`、`provider_ref`、列表 `as_of` 和条目 `measurement`。不要把详情已覆盖的字段误当成列表已经覆盖。 |
| `getUsage` | 当前目标机器契约已有 `UsageDetail.measurement` | 不再重复设计该字段；验证历史空值、敏感引用过滤与桌面兼容。目标已有不代表线上已启用。 |
| `listEmployeeUsage` | 独立管理入口、`metrics` 和 `as_of`；两侧 `employee_query` 都是 1–256 字符，已有 `org_ref`、`provider_ref` | 目录搜人与数据对象授权交集、逐页重验、字符边界和一致分页；不是既有本人汇总入口的放宽。 |
| `diagnostic-links` | 公共约定 §7.5 有文本，计量六份业务 OpenAPI 中没有该操作 | 单独确认运维动作与受众、可披露引用类型、稳定分页及错误语义；非用量报表，不算第 19 条已冻结业务操作。 |

**明细一致性。** 同一调用、同一读取水位下，`unit=TOKEN` 且 `state=SETTLED`、`measurement.token_state=CONFIRMED` 时，若计量单位为原始总 Token，`settled` 必须与 `measurement.tokens.total_tokens` 定点相等。若为折算单位，须先明确区分单位及锁定换算规则，不得沿用原始总量口径。缓存和推理子项不重复相加，未知不填零；`120` 对 `0` 在原始口径下必须拒绝。此为业务断言，不以 Schema 代替数值比较。

**发布与水位规则。** 旧客户端仍按基础投影收发；不要给既有严格 Schema 静默追加必填字段，也不要让 BFF 发送计量端未登记的查询参数。等公开契约、私有契约与客户端协商方式共同确认后，再成批启用增强投影；具体版本或协商方式尚待选择。计量首先按授权交集和过滤条件选取事实，再按唯一 `invocation_id` 聚合；BFF 不重算、不拼分页。游标固定原过滤条件、请求人、授权范围/修订及读水位；权限收窄后拒绝旧游标，不能继续返回已不获权的后续页。读水位用于分页一致性，`as_of` 是其可展示时间，不是业务发生时间，也不保证跨接口同一快照；不同水位不直接合并，迟到回执由新查询显示。

**分页唯一性：** 同一授权范围、条件和读水位下，页内及跨页分别按 `listUsage.invocation_id`、`listEmployeeUsage.employee_id`、`listQuotaAccounts.id` 去重。相同标识即使显示名或数值不同也不得重复；BFF 不自行合并或修补。

**增强费用状态（与控制面 §98A 同步）。** 仅增强版本新增 `InvocationMeasurement.cost_state=PARTIAL`。计量按原调用、币种和锁定计费分项去重，确认金额替换同分项估算。全部适用分项确认才为 `CONFIRMED`；已有确认但仍有估算或未知分项为 `PARTIAL`；无确认且全部可估算为 `ESTIMATED`；无确认且存在无法估算的分项或适用性不明为 `UNKNOWN`；仅明确不适用为 `NOT_APPLICABLE`。部分确认、估算和未知的适用调用各计一次 `cost_unknown_count`。费用状态不改变占额或结算。现有四值契约不新增枚举，旧客户端不得接收 `PARTIAL` 或把它误报为 `CONFIRMED`。增强版本的协商、报文和联验另批冻结。

| 增强费用验收样例（合成数据） | 预期 |
|---|---|
| 同一调用 CNY 分项 A 已确认 0.20、B 估算 0.10、C 未知；同一调用命中两个账户 | `PARTIAL`；CNY 确认 0.20、估算 0.10，未知不填零，`cost_unknown_count=1`；不按账户重复计费，不据此提前结算。 |
| B 最终确认 0.08、C 最终确认 0.02，原 A 不变 | `CONFIRMED`；CNY 确认 0.30，原 B 估算不再累计，`cost_unknown_count=0`；仅在其余结算证据齐备时入账。 |

**查询和诊断验收（待执行）。**

| 场景 | 必须观察到的结果 |
|---|---|
| 对同一获权查询，4 条记录含：一条已确认 CNY 0.26（同调用命中两个账户）、一条有出站证据但费用仅估算 CNY 0.10、一条确证未发且无费用、一条已确认 USD 0.03 | 去重调用数 4、可信物理出站数 3、未确认最终成本数 1；CNY 确认 0.26、估算 0.10，USD 确认 0.03，币种分列。原 CNY 估算调用确认 0.08 后，新读取水位中的 CNY 确认金额为 0.34，原估算不再累计。此为合成验收数据，不是运行记录。 |
| 同一授权范围及水位内，仅一条已准入、尚未出站的 TOKEN 预占 100，命中两个账户，最终用量未确定 | 基础汇总 `settled="0"`、`reserved="100"`、`unknown_count=1`；明细 `settled=null`，不把未决解释为零实耗。增强统计启用后记录数为 1、可信物理出站数为 0；同一调用的两笔 HOLD 不重复累计。 |
| 旧客户端、增强客户端与错配的 BFF／计量版本 | 旧端继续通过基础报文校验；增强端仅在公开及私有契约均支持时启用；错配不得把过滤条件吃掉或将未知填零。 |
| 按员工搜索 128、129、256、257 字符，含中文和补充平面字符；中途目录故障或权限收窄 | 按 JSON Schema 字符长度口径测试，不按 UTF-8 字节数截断。前 3 个长度应通过边界校验，257 拒绝；允许值仍须按目录及授权规则查询。依赖故障明确报错；权限变化后旧游标不授予后续读取。 |
| 值班按精确请求号或原业务引用查询；普通员工、无授权 BFF、跨租户权限及依赖故障分别注入 | 只返回本域获准且最小必要的关联引用；不返回账本/供应商回执正文，不授予下钻权限，不推断结算或释放。隐匿与未知 ID 遵循公共约定，依赖故障不能伪装空结果。 |

诊断入口与增强报表均不替代 P0-BG 对原 `invocation_id` 的权威查证。两者另行确认和启用，不改变 REL-05 财务证据门禁或当前状态。

#### 联验场景（待执行）

| 对应编号 | 注入条件 | 必须同时看到的结果 |
|---|---|---|
| M-01 / M-02 | 父子任务并发争抢最后额度、必要账户缺失、配置并发变化、跨 UTC 周期迟到结算 | 账户集合完整，最多一次占到最后余额；不足或未知无部分 HOLD、无发送许可；迟到回原账户，不改新周期。 |
| M-03 / M-04 | 首次许可应答丢失、重启恢复；在终验前和终验后分别注入撤权；并发争抢未发围栏和 `SEND_INTENT` | 不重授许可，无确证不释放；围栏和发送转换不能同时成功；终验前已提交撤权必须拒绝，终验后用结果说明现行保证边界；历史入账不要求原员工委托。 |
| M-05 | 可信部分回执、旧费率停止生效、已证实实耗超上界、重复和冲突回执 | 部分证据不填零；按原费率入账且超限如实记录；重复不双记，冲突隔离原事实。 |
| M-06 | 消费成功后响应丢失、计量提交未知、配置修订过期、降额与预占竞争 | 同批准只消费一次；区分应用成功、明确未应用和未知，不覆写更新后的配置，不把旧回执当实时余额。 |
| M-07 | 128/129/256/257 字符及多字节搜索、下一页前收权、目录失败、同调用命中多账户及跨币种 | 合法输入原样传递、257 拒绝；续页不扩权；目录失败不返虚假零；按物理出站证据计次数、按调用去重并分币种。 |

**M-06 依赖核查（2026-12-25，文档证据）：** 全产品测试验收清单的环境及 REL-05 条款要求隔离环境和获批测试额度；《代码组织与分层规范》的测试数据约定允许通过权威服务正式管理接口、业务用例或已声明的环境初始化入口准备测试数据，不允许跨域直写业务表。这些材料能确定准入条件，但未提供本次 REL-05 的正式额度登记回执、计量账户回读或实际额度配置路径。因此结论仍是**依赖未证实**，既不能认定必须走 M-06，也不能把 M-06 排除。由计量责任方回填隔离租户与环境、批准/初始化依据、适用账户引用、周期和配置修订、可用额回执及是否需新增/变更额度；若需审批，追加原审批、原消费和计量应用回执。历史测试夹具及空库结构不作为此项证据。

**正式版后的执行顺序：** 按 M-01 至 M-05 的已定目标协议开发及接线，验证实际主体、受众、权威证据、跨副本串行与故障恢复；同时核实首期额度配置是否依赖 M-06，若依赖先完成其独立增量冻结和联验。M-07 增强投影及诊断另行冻结和启用。正式目标协议发生变更须评审并升级版本；不得以临时接线改变接口语义。V1.0 已定稿，真实联验及生产放行仍未完成。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /internal/v1/usage/employees`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/usage/employees`
- 原文归属：3.11A 按员工用量分页汇总与计量字段扩充（2026-12-22 补充，目标契约）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`serviceBearer`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步上游透传；新入口重新生成 |
| `tracestate` | string | 否 | 仅随可信父链 |
| `X-Task-Delegation` | string | 是 | BFF 代表员工调用本接口时必填；验签、受众、当前授权及委托范围。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `from` | Query | string / date-time | 是 | format=date-time |
| `to` | Query | string / date-time | 是 | format=date-time |
| `subject_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `provider_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `task_id` | Query | string | 否 | minLength=1；maxLength=128 |
| `model_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `org_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `employee_query` | Query | string | 否 | 按公开契约传递 1–256 个字符，不截断；超过上限按参数错误拒绝。 |
| `channel` | Query | `HARNESS` / `DIFY` / `WORKER` / `GATEWAY` / `WORKFLOW` | 否 | — |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 原接口说明：· `listEmployeeUsage`。
- 原接口说明（续）：计量域是唯一事实及聚合权威，由 Control Plane BFF 的专用服务受众携带可信员工委托访问；
- 原接口说明（续）：`usage.employees.list` 为独立管理读动作。
- 原接口说明（续）：请求头继承 §3.10（`Authorization`、可信 `X-Request-ID`/trace、适用 `X-Task-Delegation`）；
- 原接口说明（续）：不得把查询员工 ID 当作调用身份，不接受桌面直接访问内部接口。
- 原接口说明（续）：每页和下钻详情重新验证当前授权；
- 原接口说明（续）：权限源故障 503002、计量源不可用 503003，不返回虚假零值。
- 原接口说明（续）：GET 无 Body、幂等键不适用，响应头 `X-Request-ID`/`Cache-Control: no-store`，三字段 JSON；
- 原接口说明（续）：错误沿用 §3.10。

- 补充表来源：`openapi.domain-projection-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.domain-projection-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/usage/employees?from=2026-12-19T12%3A00%3A00Z&to=2026-12-19T12%3A00%3A00Z HTTP/1.1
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
        "employee_id": "employee_001",
        "display_name": null,
        "metrics": {
          "invocation_count": 1,
          "physical_call_count": 1,
          "unknown_count": 1,
          "tokens": null,
          "token_unknown_count": 1,
          "costs": [
            {
              "currency": "CNY",
              "confirmed_amount": null,
              "estimated_amount": null
            }
          ],
          "cost_unknown_count": 1
        }
      }
    ],
    "next_cursor": null,
    "as_of": "2026-12-19T12:00:00Z"
  }
}
```

### `GET /internal/v1/quota-accounts`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/quota-accounts`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.quota-management-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`quotaBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `subject_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.quota-management-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.quota-management-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/quota-accounts HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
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
        "id": "account_id_001",
        "scope": {
          "project_ref": "project_001",
          "environment_ref": "test"
        },
        "subject_ref": "employee_001",
        "unit": "TOKEN",
        "period_start": "2026-12-20T00:00:00Z",
        "period_end": "2026-12-21T00:00:00Z",
        "limit": "1000"
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/quota-change-requests`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/quota-change-requests`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.quota-management-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`quotaBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `account_id` | Body | string | 按 Schema 条件 | minLength=1；maxLength=128 |
| `scope` | Body | `Scope` | 是 | 范围约束；缺省不得推导为通配，由权限策略拒绝或按明示范围核验。 |
| `subject_ref` | Body | string | 是 | minLength=1；maxLength=128 |
| `unit` | Body | string | 是 | minLength=1；maxLength=256 |
| `period_start` | Body | string / date-time | 是 | format=date-time |
| `period_end` | Body | string / date-time | 是 | format=date-time |
| `absolute_limit` | Body | string | 是 | — |
| `baseline_config_revision` | Body | string | 按 Schema 条件 | minLength=1；maxLength=128 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.quota-management-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.quota-management-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/quota-change-requests HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "scope": {
    "project_ref": "project_001",
    "environment_ref": "test"
  },
  "subject_ref": "employee_001",
  "unit": "TOKEN",
  "period_start": "2026-12-20T00:00:00Z",
  "period_end": "2026-12-21T00:00:00Z",
  "account_id": "account_id_001",
  "baseline_config_revision": "quota_config_001",
  "absolute_limit": "1200",
  "reason": "核准新的绝对额度"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/quota-change-requests/approval_quota_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "approval_quota_001",
    "object_id": "account_id_001",
    "object_version": "quota_config_001",
    "input_digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999",
    "action": "quota.change",
    "status": "PENDING",
    "expires_at": "2026-12-21T00:00:00Z",
    "allowed_actions": [
      "approval.read"
    ]
  }
}
```

### `POST /internal/v1/quota-change-requests/{approval_id}/fulfillments`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/quota-change-requests/{approval_id}/fulfillments`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.quota-management-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`quotaBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `input_digest` | Body | string | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.quota-management-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.quota-management-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/quota-change-requests/ref_001/fulfillments HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "input_digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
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
    "account_id": "account_id_001",
    "unit": "TOKEN",
    "limit": "1200",
    "settled": "30",
    "reserved": "100",
    "remaining": "1070",
    "as_of": "2026-12-20T04:02:00Z",
    "config_revision": "quota_config_002"
  }
}
```

### `GET /internal/v1/quota-change-requests/{approval_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/quota-change-requests/{approval_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.quota-management-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`quotaBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | string | 是 | 权威关联标识。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.quota-management-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.quota-management-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/quota-change-requests/approval_quota_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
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
    "approval_id": "approval_quota_001",
    "fulfillment_id": "quota_fulfillment_001",
    "consumption_state": "CONSUMED",
    "application_state": "UNKNOWN",
    "reason_code": null,
    "balance": null
  }
}
```

### `POST /internal/v1/task-budget-checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/task-budget-checks`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-budget-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_id` | Body | `Identifier` | 是 | — |
| `environment_ref` | Body | `Identifier` | 是 | — |
| `employee_id` | Body | `Identifier` | 是 | — |
| `project_id` | Body | `Identifier` | 否 | — |
| `unit` | Body | string | 是 | — |
| `groups` | Body | array<`Identifier`> | 是 | 由任务中心读取的当前组成员；空数组表示确认没有组。；maxItems=100 |
| `estimates` | Body | array<object> | 是 | 任务预检计算出的正数估算，同一 resource 只出现一次。；minItems=1；maxItems=201 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-budget-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-budget-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/task-budget-checks HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "tenant_id": "tenant_id_demo_001",
  "environment_ref": "environment_ref_demo_001",
  "employee_id": "employee_id_demo_001",
  "unit": "unit_demo_001",
  "groups": [],
  "estimates": [
    {
      "resource": "resource_demo_001",
      "units": "1"
    }
  ]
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
    "status": "AVAILABLE"
  }
}
```

### `GET /internal/v1/task-tariffs/current`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/task-tariffs/current`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.task-tariff-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_id` | Query | `Identifier` | 是 | — |
| `environment_ref` | Query | `Identifier` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-tariff-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-tariff-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/task-tariffs/current?tenant_id=tenant_id_demo_001&environment_ref=environment_ref_demo_001 HTTP/1.1
Host: example.invalid
```
