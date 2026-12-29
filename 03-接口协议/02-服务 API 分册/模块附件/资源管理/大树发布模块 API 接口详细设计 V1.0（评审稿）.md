# 大树发布模块 API 接口详细设计 V1.0（评审稿）

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 资源管理 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树资源管理服务 API 接口详细设计-正式版-V1.0.md>)为准。

> 目标服务：`dashu-delivery`。从原 V1.2 综合契约迁出；逻辑领域归属已定，接口冻结、部署及真实联调尚未完成。原节号保留，跨章引用按[公共约定与索引](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)定位。

**物理部署归属（收敛定案）：** 资源管理 `dashu-resource` 的发布模块。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

发布服务独立持有环境绑定、发布代次、批准计划和发布操作/回执；从资源中心读确切封存版本，从审批服务消费批准，按技术目标读回后生效。旧 `/bindings` 草案以 `/delivery-bindings` 目标路径取代。

**适用优先级：** 本文服务归属与文末收敛规则优先；原评审 OpenAPI 的可迁移通用字段、方法和路径用于收敛未完成的旧报文；新服务归属及废止分支以公共约定和本文为准。未收入 OpenAPI 的候选仍待冻结。公共 HTTP、错误、受众及迁移门禁见[公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)。

## 2. 发布与环境绑定

发布模块 `delivery`。[总体方案 V3.5 图 2A](<../../../../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>)：先预览、提交审批、获准后受理发布、后台核验、按原操作查询；不替代审批事实。环境发布与资源激活保留，但目标绑定版本不含流水线配置，不调用 CI；旧报文的流水线引用不可转为运行配置。

**目标路由（评审中）：** 内部 `/internal/v1/delivery-bindings` 映射至外部 `/api/v2/delivery-bindings`，操作查证沿用内部 `/internal/v1/operations/{operation_id}`。绑定、版本、预览、提交、发布操作和阻断的操作、请求与响应以 `openapi.delivery-v1-review.yaml` 和 原 §7 的消费者映射 为目标基线；不把旧 `/internal/v1/bindings` 加为新兼容别名。部署是否需要迁移须核对实际网关与调用方，不据本文推断线上路由。

**§2.1–§2.7 为历史报文，保留用于迁移走查，不用于生成客户端或实现新契约。** 例如 §2.5 的 `/internal/v1/bindings/{bid}/operations` 是旧路径；当前目标候选是 `POST /internal/v1/delivery-bindings/{binding_id}/operations`，请求及响应须对照 原 §7 的消费者映射 和目标 OpenAPI，不能只替换旧示例的路径后沿用旧报文。该段历史样例中的 `data.state`、`data.receipts`、`receipts[].state`、`bid`／`opid` 只作迁移对照：目标受理线规固定 `data={operation_id,status}`，逐目标回执为 `receipts[].status`；陈旧修订用 `412001`，审批消费未知用 `504001`。§2.8 是独立运行读取，不因绑定路径收敛而更名。负责人集合、候选流量隔离、灰度扩围和回滚的补充设计见技术主方案，具体接口增量须另审，本文不改变现行正式公开契约。

**放行门禁补充（候选，未冻结）：** 目标读回不等于发布成功。待验证目标只允许按原操作与代次进行受控探测，普通流量不切换；证据匹配且当前批准、授权、阻断及代次复核通过后才提交正式生效指针。恢复操作在原权威解除本项阻断前须确认独立门禁仍拒绝普通流量，经同作用域探测和复核后方可放行。超时、错代次或迟到回执不能放行；操作状态与证据字段在联合冻结时映射，不在此新增公开路由或正式枚举。

**批准后自动发布（候选，未冻结）：** 预发和生产只允许具名授权人独立触发；工作流 PUBLISH 保留 Definition 人工交接。其他场景仅在发布策略明确允许且联签验收后才可自动触发。批准通知仅用于唤醒；发布域从审批权威读回确切计划摘要、绑定及代次，使用获准的服务主体复核权限，复用同一批准消费、幂等登记、实际目标读回和原操作对账。人工与自动撞车只能得到同一业务操作；重复通知或审批消费未知不得新起发布。审批通过、`202` 受理、真实生效是三个状态。自动触发事件线规、调用身份、去重键及故障恢复用例另行冻结；不新增公开 API，未经验证继续人工触发。

### 发布与恢复的证据交换（私有候选，未冻结）

| 环节 | 写入或确认责任 | 最小持久证据及失败处理 |
|---|---|---|
| 登记待验证 | 发布域 | 原发布／恢复操作、租户、环境、泳道、绑定、确切版本与摘要、目标集合、预期代次、批准引用（策略要求时）、探测范围及有效期；此记录不供普通入口选路。 |
| 提交探测回执 | 经授权的专用探测执行者提交，实际入口提供可核验的运行回执；发布域核验并保存 | 原操作、绑定、目标、版本摘要、实际观测代次、入口及泳道、探测类型／结果、执行者标识、观测时间、失效时间与入口回执引用。默认泳道、候选和越界负向分别记录；客户端自报、管理面配置读回、过期或代次不符均不采信。 |
| 激活或恢复 | 发布域复核并以绑定代次及门禁修订做条件提交；实际入口按当前事实逐次选路 | 原操作、适用权威复核引用、全部有效探测证据和提交前后代次。提交超时按原操作查证；探测未知、门禁修订变化或部分证据缺失不切换、不放量。 |

恢复由具备绑定作用域恢复权限的主体发起；发布域持久登记原恢复操作，并先确认全部受影响普通入口已安装独立拒绝门禁，再由原权威解除其负责的对应阻断。不能覆盖其他权威的拒绝。探测身份仅可访问本次绑定、目标和探测对象，不得处理普通请求或写业务数据。任一入口未确认、宿主重启后证据不可核验或新阻断到达，继续拒绝；迟到回执只作对账。探测截止时间与证据失效时间按环境配置，由发布域在条件提交前核对；重探测记入原操作，失败不延长旧证据。不预设公开路径、HTTP 字段名或正式枚举。

### 独立紧急阻断与指针提交（待冻结）

- 紧急阻断不复用普通发布的 `DISABLE` 队列；按可信作用域、操作人及原幂等键登记，返回可追溯的阻断引用和当前修订。同键同参查原记录，变参冲突，结果未知按原键查证。区分权威登记与逐入口确认，不用单个成功回执覆盖未确认入口。恢复过程必须保留独立门禁。
- 激活／恢复提交绑定原操作、预期绑定代次、预期阻断修订及有效证据集合；在同一发布库事务内核验并提交指针。写回执、技术读回与入口证据分别持久化；历史 `SUCCEEDED` 或迟到回执不触发新激活。生产入口无法取得当前判定时拒绝新调用。
- 写目标前占有规范化物理对象的唯一写权；未知外部写不得直接移交。历史版本先禁新引用，再核对既有引用及保留期；首期不开放自动删除。具体路由、报文、身份受众及错误映射未冻结，不改变下列现存兼容接口。

### 类型与字段约定

`Binding`：`binding_id:id`、`resource_id:id`、`environment_ref:id`、`lane_key:string`、`target_ref:id`、`generation:int64`。`Plan`：`binding_id:id`、`version_id:id`、`generation:int64`、`input_digest:digest`、`targets:id[]`、`evidence_refs:id[]`。`Operation`：`operation_id:id`、`state:AUTHORIZING|QUEUED|APPLYING|VERIFYING|RECONCILING|SUCCEEDED|FAILED`、`approval_id:id`、`receipts:array<{target_ref:id,state:VERIFIED|UNKNOWN|FAILED}>`。只确认目标的预期版本确实生效后，才改变运行绑定。

### 2.1 创建环境绑定：`POST /internal/v1/bindings`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/bindings`
- 调用方：BFF＋资源负责人。**语义：** 命令。 命令需携带 `Idempotency-Key`。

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
| resource_id | Body | id | 是／不可空 | 受管资源标识；默认值或来源：无 |
| environment_ref | Body | id | 是／不可空 | 已纳管部署环境引用；默认值或来源：无 |
| target_ref | Body | id | 是／不可空 | 已纳管目标引用；默认值或来源：无 |
| lane_key | Body | string | 否／不可空 | 同环境下的部署泳道键；默认值或来源：default，1–40 |

**响应约定**

**响应 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 新版 201 必填 | 由创建方生成 | 指向新对象；复用既有已授权读取路径。 |

**响应正文：HTTP 201**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.binding_id | id | 是／不可空 | 服务端返回 | 环境绑定标识 |
| data.resource_id | id | 是／不可空 | 服务端返回 | 受管资源标识 |
| data.environment_ref | id | 是／不可空 | 服务端返回 | 已纳管部署环境引用 |
| data.lane_key | string | 是／不可空 | 服务端返回 | 同环境下的部署泳道键 |
| data.target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.generation | int64 | 是／不可空 | 服务端返回 | 绑定代次，用于判断计划是否仍有效 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 400 | `400003` | 请求参数不合法 | 按字段约束修正参数 |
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
HTTP/1.1 201 Created
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/bindings/bind_01

{"code":0,"message":"success","data":{"binding_id":"bind_01","resource_id":"res_01","environment_ref":"environment_ref_01","lane_key":"default","target_ref":"target_ref_01","generation":1}}
```

**典型错误响应**：

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json
X-Request-ID: req-example

{"code":400003,"message":"请求参数不合法","data":null}
```

**行为与补充说明**

**行为：** 201 参见字段表。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/bindings HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"resource_id":"res_01","environment_ref":"environment_ref_01","target_ref":"target_ref_01"}
```

**补充示例**

**请求**：

```http
POST /internal/v1/bindings HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"resource_id":"res_01","environment_ref":"environment_ref_01","target_ref":"target_ref_01"}
```

### 2.2 查看绑定：`GET /internal/v1/bindings/{bid}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/bindings/{bid}`
- 调用方：BFF／发布人员。**语义：** 读。

**请求 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |
| — | Body | — | — | 不发送 Body。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| bid | Path | id | 是／不可空 | 环境绑定标识；默认值或来源：无 |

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
| data.binding_id | id | 是／不可空 | 服务端返回 | 环境绑定标识 |
| data.resource_id | id | 是／不可空 | 服务端返回 | 受管资源标识 |
| data.environment_ref | id | 是／不可空 | 服务端返回 | 已纳管部署环境引用 |
| data.lane_key | string | 是／不可空 | 服务端返回 | 同环境下的部署泳道键 |
| data.target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.generation | int64 | 是／不可空 | 服务端返回 | 绑定代次，用于判断计划是否仍有效 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"binding_id":"bind_01","resource_id":"res_01","environment_ref":"environment_ref_01","lane_key":"default","target_ref":"target_ref_01","generation":1}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

**行为与补充说明**

**行为：** 200 参见字段表。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/bindings/bind_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**补充示例**

**请求**（无 Body）：

```http
GET /internal/v1/bindings/bind_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

### 2.3 计算只读发布计划：`POST /internal/v1/bindings/{bid}/plans/preview`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/bindings/{bid}/plans/preview`
- 调用方：BFF＋负责人。**语义：** 查询。

**请求 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| bid | Path | id | 是／不可空 | 环境绑定标识；默认值或来源：无 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| version_id | Body | id | 是／不可空 | 候选记录指定版本的标识；默认值或来源：无 |
| revision_ref | Body | string | 是／不可空 | 本次发布目标的不可变修订引用；默认值或来源：无 |
| endpoint | Body | string | 否／不可空 | 该次发布预览的目标端点；默认值或来源：采用已批准绑定端点（不存在且类型必需则拒绝） |
| evidence_refs | Body | id[] | 否／不可空 | 可由服务端核验的证据引用；默认值或来源：[] |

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
| data.binding_id | id | 是／不可空 | 服务端返回 | 环境绑定标识 |
| data.version_id | id | 是／不可空 | 服务端返回 | 候选记录指定版本的标识 |
| data.generation | int64 | 是／不可空 | 服务端返回 | 绑定代次，用于判断计划是否仍有效 |
| data.input_digest | digest | 是／不可空 | 服务端返回 | 已确认输入的规范化摘要 |
| data.targets | id[] | 是／不可空 | 服务端返回 | 计划锁定的目标引用列表 |
| data.evidence_refs | id[] | 是／不可空 | 服务端返回 | 可由服务端核验的证据引用 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400003` | 请求参数不合法 | 按字段约束修正参数 |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充与待决：** 预览的 revision_ref / endpoint 应以服务端快照绑定，已解析值如何进入审批和执行待冻结。

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"binding_id":"bind_01","version_id":"ver_01","generation":1,"input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","targets":[],"evidence_refs":[]}}
```

**典型错误响应**：

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json
X-Request-ID: req-example

{"code":400003,"message":"请求参数不合法","data":null}
```

**行为与补充说明**

**行为：** 200 参见字段表；不创建审批、不调部署。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/bindings/bind_01/plans/preview HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Content-Type: application/json

{"version_id":"ver_01","revision_ref":"example"}
```

**补充示例**

**请求**：

```http
POST /internal/v1/bindings/bind_01/plans/preview HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Content-Type: application/json

{"version_id":"ver_01","revision_ref":"example"}
```

### 2.4 提交精确计划到审批域：`POST /internal/v1/bindings/{bid}/submissions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/bindings/{bid}/submissions`
- 调用方：BFF＋负责人。**语义：** 命令。 命令需携带 `Idempotency-Key`。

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
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| bid | Path | id | 是／不可空 | 环境绑定标识；默认值或来源：无 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| plan | Body | Plan | 是／不可空 | 原稿未给出更细口径，评审时确认；无默认，发布域重新计算摘要；默认值或来源：无 |
| plan.binding_id | Body | id | 是／不可空 | 环境绑定标识；默认值或来源：无 |
| plan.version_id | Body | id | 是／不可空 | 候选记录指定版本的标识；默认值或来源：无 |
| plan.generation | Body | int64 | 是／不可空 | 绑定代次，用于判断计划是否仍有效；默认值或来源：无 |
| plan.input_digest | Body | digest | 是／不可空 | 已确认输入的规范化摘要；默认值或来源：无 |
| plan.targets | Body | id[] | 是／不可空 | 计划锁定的目标引用列表；默认值或来源：无 |
| plan.evidence_refs | Body | id[] | 是／不可空 | 可由服务端核验的证据引用；默认值或来源：无 |
| reason | Body | string | 否／不可空 | 本次人工办理或查证的说明；默认值或来源：不填写 |

**响应约定**

**响应 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 新版 201 必填 | 由创建方生成 | 指向新对象；复用既有已授权读取路径。 |

**响应正文：HTTP 201**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.approval_id | id | 是／不可空 | 服务端返回 | 已锁定本次动作与输入的审批标识 |
| data.state | string | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.input_digest | digest | 是／不可空 | 服务端返回 | 已确认输入的规范化摘要 |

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
HTTP/1.1 201 Created
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/approvals/approval_id_01

{"code":0,"message":"success","data":{"approval_id":"approval_id_01","state":"QUEUED","input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

**行为与补充说明**

**行为：** 201 参见字段表。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/bindings/bind_01/submissions HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"plan":{"binding_id":"bind_01","version_id":"ver_01","generation":1,"input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","targets":[],"evidence_refs":[]}}
```

**补充示例**

**请求**：

```http
POST /internal/v1/bindings/bind_01/submissions HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"plan":{"binding_id":"bind_01","version_id":"ver_01","generation":1,"input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","targets":[],"evidence_refs":[]}}
```

### 2.5 创建发布操作（工作流目标路径：`POST /internal/v1/delivery-bindings/{binding_id}/operations`）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/operations`
- 调用方：既有发布使用 BFF＋获准发布人；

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
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| bid | Path | id | 是／不可空 | 环境绑定标识；默认值或来源：无 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| approval_id | Body | id | 是／不可空 | 已锁定本次动作与输入的审批标识；默认值或来源：无 |
| input_digest | Body | digest | 是／不可空 | 已确认输入的规范化摘要；默认值或来源：无 |
| expected_generation | Body | int64 | 是／不可空 | 绑定代次，用于判断计划是否仍有效；默认值或来源：无 |

**响应约定**

**响应 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 由受理方生成 | 状态查询地址；续改指向新任务，对账沿用原操作。 |

**响应正文：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.operation_id | id | 是／不可空 | 服务端返回 | 受理的业务操作标识，用于后续核对 |
| data.state | AUTHORIZING\|QUEUED\|APPLYING\|VERIFYING\|RECONCILING\|SUCCEEDED\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.approval_id | id | 是／不可空 | 服务端返回 | 已锁定本次动作与输入的审批标识 |
| data.receipts | array<{target_ref:id,state:VERIFIED\|UNKNOWN\|FAILED}> | 是／不可空 | 服务端返回 | 按目标记录的事实回执，UNKNOWN 不表示明确失败 |
| data.receipts[].target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.receipts[].state | VERIFIED\|UNKNOWN\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | 规范的受理状态；和领域 state 一致，不表示完成。 |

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

**补充与待决：** 批准消费未知时不得派发或返回 202。

已分配且当前主体有权看到的原操作 ID 由 `X-Operation-ID` 响应头返回；

`data:null`，未知时不返回 202。

按第 7 章收敛的操作查询路径核对。

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/operations/op_01

{"code":0,"message":"success","data":{"operation_id":"op_01","state":"QUEUED","approval_id":"approval_id_01","receipts":[],"status":"QUEUED"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

**行为与补充说明**

本节既有字段表保留历史口径；

工作流目标分支以 `openapi.delivery-v1-review.yaml` 的 `startPublication` 为准。

仅此写入口新增目标 Definition 专用受众＋mTLS 分支，且必须传 `X-Governance-Delegation`，验证原员工当前对确切工作流绑定的 `PUBLISH` 权限，不接受 `X-Task-Delegation` 替代或只凭服务身份。

原 BFF 分支保持不变。

工作流分支绑定原发起员工、原批准和原下游键；

换键也不能重复消费同一批准。

发布受理不等于环境生效。

工作流发布交接只接受已登记的 Workflow Definition 服务身份＋绑定原发起员工的可信发布委托（目标分支，未接通前拒绝）。

BFF 通过 Definition 提交工作流发布，不直接代调该分支；

Definition 不借用 BFF 身份。

发布服务 从受控绑定和批准计划识别是否为工作流发布，不按请求自报类型或调用方选择放行分支。

治理端按当前权限重验发布人及确切目标，先验权再读回回执。

**语义：** 命令，携带 `Idempotency-Key`。

**行为：** 202 参见字段表＋Location；仅消费批准已确认且可安全排队。 审批消费和受理持久化完成才确认。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/ref_001/operations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "publication": {
    "approval_id": "approval_release_001",
    "action": "PUBLISH",
    "resource_version_id": "resource_version_001",
    "binding_version_id": "binding_version_id_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "expected_generation": 1
  }
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "QUEUED"
  }
}
```

**补充示例**

**请求**：

```http
POST /internal/v1/bindings/bind_01/operations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"approval_id":"approval_id_01","input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","expected_generation":1}
```

### 2.6 查询实际回执：`GET /internal/v1/operations/{opid}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/operations/{opid}`
- 调用方：BFF／发布域。**语义：** 读。

**请求 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |
| — | Body | — | — | 不发送 Body。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| opid | Path | id | 是／不可空 | 受理的业务操作标识，用于后续核对；默认值或来源：无 |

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
| data.operation_id | id | 是／不可空 | 服务端返回 | 受理的业务操作标识，用于后续核对 |
| data.state | AUTHORIZING\|QUEUED\|APPLYING\|VERIFYING\|RECONCILING\|SUCCEEDED\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.approval_id | id | 是／不可空 | 服务端返回 | 已锁定本次动作与输入的审批标识 |
| data.receipts | array<{target_ref:id,state:VERIFIED\|UNKNOWN\|FAILED}> | 是／不可空 | 服务端返回 | 按目标记录的事实回执，UNKNOWN 不表示明确失败 |
| data.receipts[].target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.receipts[].state | VERIFIED\|UNKNOWN\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"operation_id":"op_01","state":"AUTHORIZING","approval_id":"approval_id_01","receipts":[]}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

**行为与补充说明**

**行为：** 200 参见字段表。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/operations/op_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**补充示例**

**请求**（无 Body）：

```http
GET /internal/v1/operations/op_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

### 2.7 核对同一操作：`POST /internal/v1/operations/{opid}/reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/operations/{opid}/reconciliations`
- 调用方：BFF＋发布人／可信发布调度器。**语义：** 命令。 命令需携带 `Idempotency-Key`。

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
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| opid | Path | id | 是／不可空 | 受理的业务操作标识，用于后续核对；默认值或来源：无 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| reason | Body | string | 是／不可空 | 本次人工办理或查证的说明；1–200；默认值或来源：无 |

**响应约定**

**响应 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 由受理方生成 | 状态查询地址；续改指向新任务，对账沿用原操作。 |

**响应正文：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.operation_id | id | 是／不可空 | 服务端返回 | 受理的业务操作标识，用于后续核对 |
| data.state | AUTHORIZING\|QUEUED\|APPLYING\|VERIFYING\|RECONCILING\|SUCCEEDED\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.approval_id | id | 是／不可空 | 服务端返回 | 已锁定本次动作与输入的审批标识 |
| data.receipts | array<{target_ref:id,state:VERIFIED\|UNKNOWN\|FAILED}> | 是／不可空 | 服务端返回 | 按目标记录的事实回执，UNKNOWN 不表示明确失败 |
| data.receipts[].target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.receipts[].state | VERIFIED\|UNKNOWN\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | 规范的受理状态；和领域 state 一致，不表示完成。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/operations/op_01

{"code":0,"message":"success","data":{"operation_id":"op_01","state":"RECONCILING","approval_id":"approval_id_01","receipts":[],"status":"RECONCILING"}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

**行为与补充说明**

**行为：** 202 原 参见字段表＋同一 Location。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/operations/op_01/reconciliations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"reason":"核验当前版本"}
```

**补充示例**

**请求**：

```http
POST /internal/v1/operations/op_01/reconciliations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"reason":"核验当前版本"}
```

### 2.8 查询实际可用版本：`GET /internal/v1/active-bindings`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/active-bindings`
- 调用方：资源目录／受管网关。**语义：** 读。

**请求 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Path | — | — | 无。 |
| — | Body | — | — | 不发送 Body。 |

**Query 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Query | id | 是／不可空 | 受管资源标识；默认值或来源：无 |
| environment_ref | Query | id | 是／不可空 | 已纳管部署环境引用；默认值或来源：无 |
| lane_key | Query | string | 否／不可空 | 同环境下的部署泳道键；默认值或来源：default |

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
| data.binding_id | id | 是／不可空 | 服务端返回 | 环境绑定标识 |
| data.version_id | id | 是／不可空 | 服务端返回 | 候选记录指定版本的标识 |
| data.generation | int64 | 是／不可空 | 服务端返回 | 绑定代次，用于判断计划是否仍有效 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"binding_id":"bind_01","version_id":"ver_01","generation":1}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

**行为与补充说明**

**行为：** 200 参见字段表。本候选只投影 `binding_id`／`version_id`／`generation` 三项的实际可用版本，不携带 `block_id`、`enforcement_status` 或阻断修订，不替代权威绑定视图的阻断门禁判定；`63 GET /api/v2/delivery-bindings/{binding_id}` 与 `75 POST /api/v2/delivery-bindings/{binding_id}/blocks` 的作用域确认、登记与逐入口拒绝分别办理，不把本读接口当作已阻断或可放量的证据。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/active-bindings?resource_id=res_01&environment_ref=environment_ref_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**补充示例**

**请求**（无 Body）：

```http
GET /internal/v1/active-bindings?resource_id=res_01&environment_ref=environment_ref_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

### W1 工作流 MCP 原事实交接（J03 联合设计确认）

依据 [Engine API §4.5.2、§4.9.1](<../../大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>)，资源发布权威在确切资源版本、动作的发布依据中锁定不可变查证配置 `resource_version_ref,action,profile_revision,key_binding,request_digest_rule,lookup_binding,receipt_mapping,retention_policy_ref,fact_read_permission_ref`；配置必须可被原版本及修订精确定位，升级或阻断新调用不覆盖历史配置。该配置是 W1 可执行准入条件，不等于所有 MCP 资源的通用登记条件，不新增发布 API 路径。具体配置的承载字段与现有版本报文同步时另行核对，不以未登记字段作为正式线规。

实际 MCP 服务持有业务调用与原键裁决权；资源发布模块仅登记、核验和锁定其合同，不代替服务出具业务回执。Engine 与任务中心按该配置各自使用独立事实读权查原业务键，回显原调用 ID、确切版本、动作、请求摘要、状态与查证时间；`COMMITTED|REJECTED|NOT_EXECUTED` 必须具备权威回执或永久关闭证据，`PENDING|UNKNOWN` 不允许推进或重发。没有原键永久封闭并阻止迟到执行的证明，不得映射 `NOT_EXECUTED`。普通 MCP 不强制接入平台委托链。

首个 W1 真实动作须提供实际传输绑定、规范化摘要向量、回执映射、权限与保留策略、Engine §4.5.2 八类故障验收证据；当前文档仅确认责任和准入规则，不声称已取得真实动作合同或已通过故障验收。缺任一条件，该动作不得进入 W1 正式执行档。

**C4 送审落地（2026-12-27，设计侧收敛）。** 按 [Workflow Engine 设计封版交接](<../../../../openspec/changes/archive/2026-12-27-workflow-engine-api/design.md#待决契约落地结论2026-12-27送审口径不是签认>)把上述九项配置固定为 W1 单个动作的准入合同：`resource_version_ref,action,profile_revision,key_binding,request_digest_rule,lookup_binding,receipt_mapping,retention_policy_ref,fact_read_permission_ref`。发布权威须按确切资源版本及修订登记并可精确定位，升级或阻断新调用不覆盖历史配置；`key_binding` 与 `lookup_binding` 分指业务键位置和受信只读查证/原键封闭映射，`fact_read_permission_ref` 分别解析 Engine 与任务中心的独立读权，`retention_policy_ref` 覆盖全部未决事实。承载字段与现有版本报文同步时另行核对，**本轮不新增字段、路径或通用 MCP 查证接口，不以未登记字段作为正式线规**。资源业务方仍须交首个确切动作、规范化摘要向量、原回执和八类故障证据；夹具与五档测试值不是运行端点或准入证据。

#### J03 原事实查询映射候选（仅测试夹具，不是 MCP 标准接口）

发布权威须为原 `resource_version_ref,action,profile_revision` 登记唯一映射。`key_binding` 指明实际业务键位置及作用域，`lookup_binding` 指明受信目标、协议、只读查询操作或原键封闭操作、参数和响应映射，`request_digest_rule` 指明原请求取字节范围、编码和向量，`receipt_mapping` 指明权威状态、回执验真、输出及安全错误映射。`fact_read_permission_ref` 须分别解析到 Engine 和任务中心的独立查证许可，`retention_policy_ref` 覆盖全部未决事实。纯查询不得隐式封闭；需要封闭时只接受另有明确授权的权威原键裁决。

以下为双方适配器的规范化输入示例，不要求源端接受这些 JSON 字段。原调用坐标取持久意图，禁止用当前推进纪元替换原纪元。源端不直接回显的坐标必须由已登记的可验证一一映射恢复，不能复制请求冒充回执。

```json
{"run_id":"00000000-0000-4000-8000-000000000001","node_execution_id":"00000000-0000-4000-8000-000000000002","execution_epoch":"1","invocation_id":"inv-1","resource_version_ref":"res-v1","action":"demo","call_key":"key-1","request_digest":"sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a","profile_revision":"rev-1"}
```

测试动作原参数为 `{}`，按 JCS UTF-8 计算。若真实动作仅能返回不可变内联结果，须按登记规则先验真并固定确切引用，不能凭本地生成的引用证明源端已提交。规范化响应为上述九字段原值加 `checked_at,state,receipt_ref` 及下表分支字段，不回传凭据。`checked_at` 取权威查证时间，非适配器接收时间。无可验证的权威结果时不构造成功响应。

| state | `receipt_ref` | 额外字段与判定 |
|---|---|---|
| `COMMITTED` | 原权威回执 | `output_ref,output_digest`，指向原不可变结果；正文不可读仍只登记事实，不凭摘要推进。 |
| `REJECTED` | 原权威回执 | `failure_class`，仅使用原登记安全分类，且无未决副作用。 |
| `NOT_EXECUTED` | 原永久封闭证明 | 无额外字段；证明必须覆盖所有迟到请求。 |
| `PENDING` / `UNKNOWN` | 可为 null | 无额外字段；分别表示已知在途或事实不明。 |

例如已验证原键永久封闭时，在九字段上追加 `{"checked_at":"2026-12-27T02:00:00.000000Z","state":"NOT_EXECUTED","receipt_ref":"closure-1"}`。只查无记录、信息冲突、过期或权限拒绝均不可映射到该分支。对端故障按真实绑定保留错误，不伪造权威时间；Engine 仅在本地记录未知。实际资源仍须提交本节上方八类验收所需材料，测试夹具不等于准入。

### 模块验收与待决事项

审批消费结果未知：返回合法 `5xx` 错误信封及原 `operation_id`，状态保持 `AUTHORIZING` 或待核对，未核实之前不得进入发布执行器。

同键重放、不同输入冲突、审批消费未知、分目标部分成功、回读失败、绑定漂移全部单独验收；不得仅因返回 202 显示已发布。

#### 5.0.4 发布、目录、用量与成果（复用既有接口）

- §1 的资源列表和确切版本详情继续承载获批资源、动作/工具 Schema、接口/制品摘要以及可发现性；区分 企业资源版本、技术资源版本引用及生效绑定和 Definition 版本。§2.5 的目标写入口 `POST /internal/v1/delivery-bindings/{binding_id}/operations` 与其权威操作读回承接 Definition 的发布交接，按稳定下游键去重；先解析 `release_target_ref` 对应的受控绑定和权威批准计划，缺失不发布。旧 `/internal/v1/bindings/{bid}/operations` 是迁移前路径，不作为目标兼容别名。读回生效绑定至少含 `release_ref,template_id,template_version_id,environment_ref,workflow_id,version_id,definition_digest,manifest_digest`，不可从「市场已上架」推导可执行。每次发布仍经原有审批，Definition 不开平行写入口。
- 工作流交接调用方与原键沿用 §2.5 的工作流分支。目标解析和原键查证使用本宿主的两个私有只读入口，见下节及 `openapi.workflow-publication-target.v1.yaml`；历史 OpenSpec 只记录迁移背景。Definition 有无原操作 ID 都按原意图走私有 lookup，不调用通用 `GET /internal/v1/operations/{operation_id}`；控制面仍按原授权读取发布状态。

**发布目标引用的签发与读回（目标）。** 仅工作流 `PUBLISH`：发布域在首次提交精确计划时，随既有送审记录持久生成不透明的 `release_target_ref`，把引用作为原不可变审批输入的一部分交审批域。同键同参恢复同一引用及审批，不因预览过期、重复读回或重启重新生成；仅在发布域已核对并持久绑定该次审批 ID 后才允许披露。复用送审记录和审批原输入，不建独立发布目标表或公开签发接口。引用唯一定址租户、环境、绑定及绑定版本、治理资源版本、`workflow_id`、`version_id`、`definition_digest`、`manifest_digest`、`action:PUBLISH`、原输入摘要、预期代次及审批 ID。换计划不得将旧引用改绑；引用是交接元数据，不纳入既有 `input_digest` 的计划计算口径，也不是授权凭据。发布域签发时须符合专用 `WorkflowReleaseTargetRef`：1–128 个 ASCII 字符，仅允许字母、数字及 `_.:-`。审批读回、控制面提交、Definition 和发布域私有读回使用同一约束，按原字节透传；不截断、不重编码、不用通用 `Ref` 替代。

授权发布员通过既有审批原输入读回取得引用，见[控制面 API §77A](<../../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。审批域按当前授权作字段过滤；只向当前有该计划发布权的员工披露已通过、未失效、未消费且权威关联明确的引用；审批原输入本身不改写。发布域提供审批关联和计划现态事实，BFF 不拼装、不镜像。依赖未知不得冒充可发布或返回引用。预览、审批列表、普通详情、非工作流 `PUBLISH` 和 `ROLLBACK` 不携带此字段。消费后只按原回执跟踪，不为重复提交重新签发。已提交的同键恢复使用原请求，不重新读回引用。

##### 5.0.4.1 解析发布目标 · `POST /internal/v1/workflow-publication-targets/resolve`（目标）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-publication-targets/resolve`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |
| `traceparent` | string | 否 | minLength=1；maxLength=256 |
| `tracestate` | string | 否 | minLength=1；maxLength=512 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `release_target_ref` | Body | `WorkflowReleaseTargetRef` | 是 | minLength=1；maxLength=128 |
| `workflow_id` | Body | `UUID` | 是 | format=uuid |
| `version_id` | Body | `UUID` | 是 | format=uuid |
| `definition_digest` | Body | `Digest` | 是 | — |
| `manifest_digest` | Body | `Digest` | 是 | — |

**响应约定**

- 成功响应：`200 data` 回显完整目标元组及 `environment_ref,binding_id,publication`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-publication-target.v1.yaml`；原分册的阶段和分支约束仍适用。

仅 Definition 专用受众与 mTLS 工作负载，需 `X-Governance-Delegation` 提供经核验的原员工委托，权限按当前状态在线判断。

请求 Body `{release_target_ref,workflow_id,version_id,definition_digest,manifest_digest}`。

`publication` 复用发布写入口字段 `approval_id,action:PUBLISH,resource_version_id,binding_version_id,input_digest,expected_generation`。

Definition 校验回显后，将其和稳定下游键一起持久化，再给唯一写入口提交 `{publication}`。

当前解析与已经固化的原材料不符时不覆盖原意图。

接口只读，不传 `Idempotency-Key`、不消费批准、不建发布操作；

失败和超时仍用平台失败信封。

首次解析必须复验当前委托人的发布权限、引用与原审批输入的关联、确切元组、批准仍可用于该计划及原绑定代次；

不以现行配置重新拼计划。

无过境权限按域内 `403/404` 处理；

已知审批、版本、环境、摘要或代次失配按 `409` 拒绝；

权威事实不可判定按 `503`，不返回可提交材料。

材料一旦固化，交接恢复只用原材料和原键；

已发起写入的结果不确定时走 §5.0.4.2，不重新解析。

**生命周期可见性。** 发布域将已受理操作纳入 `LIFECYCLE` 权威读回，作为持久受理的同一事务事实；不得依赖异步索引可见性。写入口返回 `202` 或私有查证返回 `ACCEPTED` 前必须满足此条件。从持久受理起至该操作权威终结，完整读回应覆盖该操作并反映 `publication_pending=true`，包括尚未取得生效 `OPEN` 的时段。终结时，按同一权威事务更新在途事实及适用的生效／历史事实；其余在途仍保留。读回不完整或不可判定时失败关闭，不返回假 `false`。`ADMISSION_OUTCOME` 的未终结不能作为关闭证据，与 `LIFECYCLE` 明确返回在途并不矛盾。

**调用示例**

按 `openapi.workflow-publication-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-publication-targets/resolve HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "release_target_ref": "release_target_ref_demo_001",
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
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
    "release_target_ref": "release_target_ref_demo_001",
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "environment_ref": "environment_ref_demo_001",
    "binding_id": "ref_001",
    "publication": {
      "approval_id": "ref_001",
      "action": "PUBLISH",
      "resource_version_id": "ref_001",
      "binding_version_id": "ref_001",
      "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "expected_generation": 1
    }
  }
}
```

##### 5.0.4.2 按原键查证 · `POST /internal/v1/workflow-publication-operations/lookup`（目标）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-publication-operations/lookup`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |
| `traceparent` | string | 否 | minLength=1；maxLength=256 |
| `tracestate` | string | 否 | minLength=1；maxLength=512 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `release_target_ref` | Body | `WorkflowReleaseTargetRef` | 是 | minLength=1；maxLength=128 |
| `workflow_id` | Body | `UUID` | 是 | format=uuid |
| `version_id` | Body | `UUID` | 是 | format=uuid |
| `definition_digest` | Body | `Digest` | 是 | — |
| `manifest_digest` | Body | `Digest` | 是 | — |
| `downstream_key` | Body | `WorkflowPublicationDownstreamKey` | 是 | minLength=16；maxLength=128 |
| `environment_ref` | Body | `Ref` | 是 | minLength=1；maxLength=256 |
| `binding_id` | Body | `WorkflowPublicationBindingID` | 是 | minLength=1；maxLength=128 |
| `publication` | Body | `WorkflowPublicationWriteInput` | 是 | 发布宿主已核对的确切写入材料；由 Definition 固化后原样交给唯一发布写入口。 |

**响应约定**

- 成功响应：`200 data={downstream_key,decision,operation_id}`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-publication-target.v1.yaml`；原分册的阶段和分支约束仍适用。

调用资格、原员工委托和追踪头同解析入口；

只读，不传 `Idempotency-Key`。

Body 为原始目标元组加 `downstream_key,environment_ref,binding_id,publication`。

下游键与唯一写入口的 `Idempotency-Key` 同字节；

后三项使用首次固化的环境、绑定和完整写入材料。

`publication.approval_id` 只用于核对原材料，不授予权限；

租户和员工以可信上下文为准，不接收自报租户、员工或下游操作 ID。

按原绑定版本与批准记录的持久关联核验目标，读取与写入口相同键域的受理及批准消费账本，不重新解析当前映射；

**恢复委托联签增量。** 续取后仍校验原员工、可信作用域、专用受众及同一持久意图；查证委托限本只读入口，不能替代解析或写入授权。失去查证资格或无法续取时，返回现有权限／依赖错误，不推断 `ABSENT` 或 `NOT_ACCEPTED`。签发及动作绑定以 Definition API §2.10 的联合冻结为准；未联签不得开放该异步交接路径。

| `decision` | `operation_id` | 后续处理 |
| --- | --- | --- |
| `ACCEPTED` | 非空、原操作 ID | 批准消费与持久受理均已确认；受理后执行失败不改变此事实。Definition 写入原交接引用，不再次提交。 |
| `PENDING` | 非空、原操作 ID | 已有原操作（如 `AUTHORIZING`），尚未确认持久受理且无永久拒绝；Definition 保存原 ID、保持 `RECONCILING`，只查证、不重交。 |
| `NOT_ACCEPTED` | `null` | 确有永久拒绝证据且排除持久受理，按确定拒绝处理，不按同键重交。 |
| `ABSENT` | `null` | 原键仍在可重放期且权威窗口完整，原键未登记、没有批准消费事实或在途消费；仅在此前未取得原操作 ID，且复验原批准、原绑定代次和当前授权后，才可同键同材料重交。 |
| `UNKNOWN` | `null` | 权威可答复原键仍待核对，或不能证明查证窗口内未登记；不得重新解析目标或重交。 |

权限失败、上下文不匹配、依赖故障分别按平台 `403/404/409/503` 返回，不转换成 `ABSENT`。

同键不同材料 `409002`；

晚到首次提交与同键重交由发布宿主对原键原子防重并共用批准消费记录，最多一次批准消费和一条受理记录。

`ADMISSION_OUTCOME` / `LIFECYCLE` 是另一组门禁事实，不替代该原键查证。

**调用示例**

按 `openapi.workflow-publication-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-publication-operations/lookup HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "release_target_ref": "release_target_ref_demo_001",
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "downstream_key": "demo-command-000001",
  "environment_ref": "environment_ref_demo_001",
  "binding_id": "ref_001",
  "publication": {
    "approval_id": "ref_001",
    "action": "PUBLISH",
    "resource_version_id": "ref_001",
    "binding_version_id": "ref_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "expected_generation": 1
  }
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
    "downstream_key": "demo-command-000001",
    "decision": "ACCEPTED",
    "operation_id": "ref_001"
  }
}
```

#### 5.0.5 工作流生效门禁与权威读回（目标）

按 [Definition API §2B.4](<../../大树 Workflow Definition API 接口详细设计-正式版-V1.0.md>) 执行：审批通过后的生效、异步重试和回滚等所有可建立/恢复工作流生效绑定的入口，在事务提交前都必须持有对应的 OPEN。发布域先写稳定 `admission_id` 和不可变操作坐标，再以发布宿主到 Definition 的准入专用受众＋mTLS 调用 `publication-admissions`；不借用 Definition 到发布宿主的写入身份。同键异参返回 `409002`；换键且已有意图坐标冲突返回 `409001`。两者均不授予许可，未得到同坐标的当前 OPEN 就不提交。纯停用不走 OPEN。发布域以操作终态和绑定行的条件写保证只有一个合法提交；实际绑定变更、操作终态和待关门禁记录同事务落库，回执丢失按原操作查证。永久拒绝也须写入不能再生效的终态。未接通门禁时，目标链路不开放迁入／归档，不能以生产旧写入口作为旁路。

Definition 通过仅向其专用受众及双向 TLS 工作负载开放的只读 `POST /internal/v1/workflow-publication-checks` 读回。独立目标机器契约见 `dashu-ai-services/resource/dashu-resource/openapi.workflow-publication-target.v1.yaml`，不改变既有发布路由。请求头为 Authorization、追踪头、`Content-Type: application/json`，无幂等键，响应 `Cache-Control: no-store`。Body 两个分支；`200 data` 回显对应 `kind`，Definition 必须核对分支、对象以及准入意图坐标，不接受其它分支的响应代替。

| `kind` | 入参（除 `kind`） | `200 data` 与判定 |
|---|---|---|
| `ADMISSION_OUTCOME` | `workflow_id,admission_id,evidence_ref` | 回显三项，另含 `environment_ref,operation_ref,binding_ref,action,version_id,definition_digest,manifest_digest,outcome`；`outcome=APPLIED|PERMANENTLY_REJECTED`。必须从权威终态回显完整绑定，不能从查无记录推导。跨域隐藏 `404001`，尚未终结、证据不全或依赖不明返回 `503002/503003`。 |
| `LIFECYCLE` | `workflow_id` | `workflow_id,active_release,publication_pending,ever_published`（后三项布尔）。覆盖该对象被允许发布的全部环境；读当前绑定、在途操作和完整历史（包括已停用记录）。缺历史或任一环境不可判定返回 `503002/503003`，不得填 `false`。只返回事实，不授予访问权、不返回环境/绑定列表。 |

`LIFECYCLE` 不是门禁许可：Definition 须先持有自己的生命周期门禁，再核对这个响应。若查证已存在阻塞，Definition 须在本地持久拒绝并释放本次门禁后才返回 `409001`；原在途发布不被撤销，仍可按其原意图继续申请 OPEN。结果未知不按该分支释放。

Definition 提交发布的 `202 {operation_id,status:"ACCEPTED"}` 只表示上游意图持久化，其 `Location` 查询 Definition 操作。本域 §2.5 的 `202` 仍以批准消费确认并持久受理为前提，其 `Location` 查询发布域操作；等待查证的批准消费不得由上游 `202` 推断，更不得据此宣布生效。空间归档以门禁固定候选应用集合，逐批复核各工作流，不允许用不完整页当作“空”。发布权威接口及 Definition 保留记录需一起做失联、超时与重启对账验收。

## 消费者映射与收敛要求（原 §7）

**发布（P0）**：现有内部 `/bindings` 草案统一改为 `/delivery-bindings`，旧路径不留别名；按上表补绑定及操作列表、绑定版本读写、精确发布与回滚计划、紧急阻断。`Binding`、`BindingVersion`、`Plan`、`Operation` 以外部目标同名 Schema 为消费字段；绑定代次与生效版本指针、持久阻断原子比较更新。`POST .../operations` 仅在 AUTHORIZING 记录持久化、精确审批消费、门禁复核及稳定 QUEUED 受理确认后返回 `202 data:{operation_id,status}`，Location 指向 `/internal/v1/operations/{operation_id}`；状态详情另取，失败 `data:null`，可见原 ID 通过 `X-Operation-ID`；不再接受旧示例把 state、receipts 混入 202。获批后实际执行仍须在线复核权限、版本、CI、制品与人工门禁；必要目标全部独立读回才生效。`GET /active-bindings` 保留独立受管运行入口，阻断优先于普通发布，只有匹配当前 block_id 的获批 ENABLE 可解除。部分成功、消费未知或回执丢失按同一操作核对，不盲重派。

**送审与执行的最短路径。** 只读预览不改版本、不建审批。首次送审按原预览和当前权威事实复算完整输入、证据及代次；仅在一致时于发布域本地事务封存适用绑定草稿并登记锁定计划、稳定送审意图，已封存且一致则复用。外部审批在事务外办理；回执未知查原意图，不回滚已封存版本、不另建申请。若独立登记审批适用，先核实同一资源版本已获登记批准。

获批后按原申请继续，预览截止仅用于首次送审，不是批准有效期。发布人读原锁定输入并确认，发布域核对审批权威原输入、资格、当前目标及代次，不接受重新拼装或升级的计划。已知原操作按 ID 查证，未知先按原键恢复；受理、执行、激活和普通入口确认分别取证。只读引用直接查证，不制造写入回执；需要写入的目标仍独立记录写回执和实际读回。

**切换后查证与收尾（待联审）。** 普通入口部分确认时沿用 `RECONCILING`，按逐入口当前准入执行，不把部分确认映射为 `SUCCEEDED`。已被权威确认取代的未成功操作停止推进；确认旧副作用已查清或已被执行围栏隔离后才按既有 `FAILED` 终结，否则留待核对。迟到回执只关联原操作取证。完整条件见资源管理服务技术方案 §4.4；不增加 API 报文字段和状态。


| 原模块 | 控制面 operationId | 外部方法/路径（省略 /api/v2） | 私有目标（省略 /internal/v1） | 对照原设计 |
|---|---|---|---|---|
| 发布与绑定 | `listBindings` | `GET /delivery-bindings` | `GET /delivery-bindings` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `createBinding` | `POST /delivery-bindings` | `POST /delivery-bindings` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `getBinding` | `GET /delivery-bindings/{binding_id}` | `GET /delivery-bindings/{binding_id}` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `listBindingVersions` | `GET /delivery-bindings/{binding_id}/versions` | `GET /delivery-bindings/{binding_id}/versions` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `createBindingVersion` | `POST /delivery-bindings/{binding_id}/versions` | `POST /delivery-bindings/{binding_id}/versions` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `getBindingVersion` | `GET /delivery-bindings/{binding_id}/versions/{binding_version_id}` | `GET /delivery-bindings/{binding_id}/versions/{binding_version_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `editBindingVersion` | `PATCH /delivery-bindings/{binding_id}/versions/{binding_version_id}` | `PATCH /delivery-bindings/{binding_id}/versions/{binding_version_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `previewPlan` | `POST /delivery-bindings/{binding_id}/plans/preview` | `POST /delivery-bindings/{binding_id}/plans/preview` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `submitPlan` | `POST /delivery-bindings/{binding_id}/submissions` | `POST /delivery-bindings/{binding_id}/submissions` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `startPublication` | `POST /delivery-bindings/{binding_id}/operations` | `POST /delivery-bindings/{binding_id}/operations` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `listOperations` | `GET /operations` | `GET /operations` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `getOperation` | `GET /operations/{operation_id}` | `GET /operations/{operation_id}` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `reconcileOperation` | `POST /operations/{operation_id}/reconciliations` | `POST /operations/{operation_id}/reconciliations` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `blockBinding` | `POST /delivery-bindings/{binding_id}/blocks` | `POST /delivery-bindings/{binding_id}/blocks` | 缺失或仅有实现辅助路由，补目标契约 |

## 机器可读详细契约与路由清单

现阶段复用迁移前工程中的相应完整 OpenAPI（请求/响应 Schema、头、错误与固定示例）；按下表拆迁服务入口，未改变线上协议。路径均以 `/internal/v1` 为前缀，原厂商废止路由不迁入目标。

| 评审 OpenAPI 文件（旧工程路径） | 方法与路径 |
|---|---|
| [openapi.delivery-v1-review.yaml](<../../../../../dashu-ai-services/governance/dashu-governance/openapi.delivery-v1-review.yaml>) | `GET /delivery-bindings`<br/>`POST /delivery-bindings`<br/>`GET /delivery-bindings/{binding_id}`<br/>`GET /delivery-bindings/{binding_id}/versions`<br/>`POST /delivery-bindings/{binding_id}/versions`<br/>`GET /delivery-bindings/{binding_id}/versions/{binding_version_id}`<br/>`PATCH /delivery-bindings/{binding_id}/versions/{binding_version_id}`<br/>`POST /delivery-bindings/{binding_id}/plans/preview`<br/>`POST /delivery-bindings/{binding_id}/submissions`<br/>`POST /delivery-bindings/{binding_id}/operations`<br/>`GET /operations`<br/>`GET /operations/{operation_id}`<br/>`POST /operations/{operation_id}/reconciliations`<br/>`POST /delivery-bindings/{binding_id}/blocks`<br/>`GET /delivery-bindings/{binding_id}/submissions/{approval_id}` |

**待冻结：** `POST /internal/v1/workflow-publication-targets/resolve`、`POST /internal/v1/workflow-publication-operations/lookup`，以及 `GET /internal/v1/active-bindings` 的独立运行受众和字段。Definition 稳定键的只读查证须覆盖未决审批消费，不能当作新发命令。

运维查证复用公共约定中的 `GET /internal/v1/diagnostic-links`，仅返回本域获准事实。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /internal/v1/delivery-bindings`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resource_id` | Query | string | 否 | minLength=1；maxLength=128 |
| `environment_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `lane_key` | Query | string | 否 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings HTTP/1.1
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
        "id": "binding_id_001",
        "resource_id": "resource_001",
        "environment_ref": "test",
        "lane_key": "default",
        "generation": 1,
        "active_version_id": null,
        "blocked": false,
        "block_id": null,
        "enforcement_status": "NOT_BLOCKED"
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/delivery-bindings`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resource_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `environment_ref` | Body | string | 是 | minLength=1；maxLength=128 |
| `lane_key` | Body | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "resource_id": "resource_001",
  "environment_ref": "test",
  "lane_key": "default"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/delivery-bindings/binding_id_001
ETag: "rev-1"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "binding_id_001",
    "resource_id": "resource_001",
    "environment_ref": "test",
    "lane_key": "default",
    "generation": 1,
    "active_version_id": null,
    "blocked": false,
    "block_id": null,
    "enforcement_status": "NOT_BLOCKED"
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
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
    "id": "binding_id_001",
    "resource_id": "resource_001",
    "environment_ref": "test",
    "lane_key": "default",
    "generation": 1,
    "active_version_id": null,
    "blocked": false,
    "block_id": null,
    "enforcement_status": "NOT_BLOCKED"
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}/versions`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/versions`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/ref_001/versions HTTP/1.1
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
        "id": "binding_version_id_001",
        "binding_id": "binding_id_001",
        "state": "DRAFT",
        "digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
        "config": {
          "targets": [
            {
              "target_ref": "target_test_001",
              "connection_id": "connection_001",
              "required": true
            }
          ]
        }
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/versions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/versions`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `base_version_id` | Body | string | 否 | minLength=1；maxLength=128 |
| `config` | Body | `BindingConfig` | 是 | 仅负责人确认的稳定外部标识；不复制CI定义或凭据。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/binding_id_001/versions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "config": {
    "targets": [
      {
        "target_ref": "target_test_001",
        "connection_id": "connection_001",
        "required": true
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
Location: /internal/v1/delivery-bindings/binding_id_001/versions/binding_version_id_001
ETag: "rev-1"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "binding_version_id_001",
    "binding_id": "binding_id_001",
    "state": "DRAFT",
    "digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "config": {
      "targets": [
        {
          "target_ref": "target_test_001",
          "connection_id": "connection_001",
          "required": true
        }
      ]
    }
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `binding_version_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/binding_id_001/versions/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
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
    "id": "binding_version_id_001",
    "binding_id": "binding_id_001",
    "state": "DRAFT",
    "digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "config": {
      "targets": [
        {
          "target_ref": "target_test_001",
          "connection_id": "connection_001",
          "required": true
        }
      ]
    }
  }
}
```

### `PATCH /internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `binding_version_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `config` | Body | `BindingConfig` | 是 | 仅负责人确认的稳定外部标识；不复制CI定义或凭据。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PATCH /internal/v1/delivery-bindings/binding_id_001/versions/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "config": {
    "targets": [
      {
        "target_ref": "target_test_001",
        "connection_id": "connection_001",
        "required": true
      }
    ],
    "entry_ref": "entry_001"
  }
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
ETag: "rev-2"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "binding_version_id_001",
    "binding_id": "binding_id_001",
    "state": "DRAFT",
    "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111",
    "config": {
      "targets": [
        {
          "target_ref": "target_test_001",
          "connection_id": "connection_001",
          "required": true
        }
      ],
      "entry_ref": "entry_001"
    }
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/plans/preview`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/plans/preview`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `input` | Body | `PlanInput` | 是 | 发布输入；软件部署必须含不可变制品及当前评审、测试、验收证据；ENABLE必带当前block_id。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/binding_id_001/plans/preview HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "input": {
    "action": "PUBLISH",
    "resource_version_id": "resource_version_001",
    "binding_version_id": "binding_version_id_001",
    "evidence_refs": [],
    "reason": "发布已封存 MCP 版本"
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
      "action": "PUBLISH",
      "resource_version_id": "resource_version_001",
      "binding_version_id": "binding_version_id_001",
      "evidence_refs": [],
      "reason": "发布已封存 MCP 版本"
    },
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "expected_generation": 1,
    "resource_digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "binding_digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "binding_id": "binding_id_001",
    "environment_ref": "test",
    "lane_key": "default",
    "targets": [
      {
        "target_ref": "target_test_001",
        "connection_id": "connection_001",
        "required": true
      }
    ],
    "expires_at": "2026-12-20T04:12:00Z"
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/submissions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/submissions`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `submission` | Body | `PlanSubmission` | 是 | 首次提交按preview_digest找回发布域原预览及原截止，核对摘要、代次和当前门禁后封存候选。已受理同键同参当前验权后优先恢复原回执。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/ref_001/submissions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "submission": {
    "input": {
      "action": "PUBLISH",
      "resource_version_id": "resource_version_001",
      "binding_version_id": "binding_version_id_001",
      "evidence_refs": [],
      "reason": "发布已封存 MCP 版本"
    },
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "expected_generation": 1,
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/delivery-bindings/binding_id_001/submissions/approval_release_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "approval_release_001",
    "object_id": "binding_id_001",
    "object_version": "binding_version_id_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "action": "PUBLISH",
    "status": "PENDING",
    "expires_at": "2026-12-21T00:00:00Z",
    "allowed_actions": [
      "approval.read"
    ]
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/operations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/operations`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`
- 现有操作标识（如有）：`startPublication`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据。 |
| `Idempotency-Key` | string 16–128 ASCII | 是 | 范围含租户、环境、可信调用方与该操作；同键同参重验权后回原回执，异参 `409002`，未知按原键查证。 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信 `traceparent` 使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份，不接受 `X-Task-Delegation` 替代。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128；权威关联标识。 |
| `publication.approval_id` | Body | id | 是 | 原审批 ID；获批后核对 77/77A 原材料，不重做预览。 |
| `publication.action` | Body | 枚举 | 是 | 本次发布动作，按目标 OpenAPI 与批准计划核对。 |
| `publication.resource_version_id` | Body | id | 是 | 确切已封存资源版本，不从当前最新版本推导。 |
| `publication.binding_version_id` | Body | id | 是 | 确切绑定版本，与批准计划及原预览摘要一致。 |
| `publication.input_digest` | Body | digest | 是 | 原输入摘要，与送审锁定输入一致。 |
| `publication.expected_generation` | Body | int64 | 是 | 预期绑定代次；条件不符不新建操作。 |

**响应约定**

本节未单列响应约定；以 `openapi.delivery-v1-review.yaml` 和[主分册 §5.1](<../../大树资源管理服务 API 接口详细设计-正式版-V1.0.md>)为准。批准消费已确证且持久 `QUEUED` 才返回 `202`，`data={operation_id,status}`、`Location` 指 `GET /internal/v1/operations/{operation_id}`；消费结果未知 `504/504001`、`data:null`，仅在已知且获准披露时带 `X-Operation-ID`，不下发。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。写入先验当前委托、动作及对象范围，首次检查绑定代次、停用与阻断并登记 `AUTHORIZING`；同键异参 `409002` 不推断原请求未执行。
- 目标 Definition 分支只允许专用服务身份加 mTLS 及当前具名员工委托，仅对确切工作流绑定执行 `PUBLISH`；Definition 只按原键和固化写入材料走私有 `lookup`，不获通用操作读取权限。
- `202` 不等于已生效；后续按原操作查证，`SUCCEEDED` 另需候选探测、指针提交与全部必需普通入口确认，且当前代次与阻断一致。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/ref_001/operations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "publication": {
    "approval_id": "approval_release_001",
    "action": "PUBLISH",
    "resource_version_id": "resource_version_001",
    "binding_version_id": "binding_version_id_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "expected_generation": 1
  }
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "QUEUED"
  }
}
```

**典型失败响应**：审批消费未知为 `504`／`504001`、`data:null`，按原操作查证；陈旧修订 `412001` 与同键异参 `409002` 不互代。

### `GET /internal/v1/operations`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/operations`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Query | string | 否 | minLength=1；maxLength=128 |
| `status` | Query | `AUTHORIZING` / `QUEUED` / `APPLYING` / `VERIFYING` / `RECONCILING` / `SUCCEEDED` / `FAILED` | 否 | — |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/operations HTTP/1.1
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
        "id": "operation_001",
        "binding_id": "binding_id_001",
        "action": "PUBLISH",
        "resource_id": "resource_001",
        "resource_version_id": "resource_version_001",
        "resource_digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
        "binding_version_id": "binding_version_id_001",
        "binding_digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
        "status": "AUTHORIZING",
        "expected_generation": 1,
        "verified_generation": null,
        "approval_id": "approval_release_001",
        "consumption_ref": null,
        "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "receipts": [
          {
            "target_ref": "target_test_001",
            "required": true,
            "status": "PENDING",
            "apply_evidence_ref": null,
            "readback_evidence_ref": null,
            "observed_at": null
          }
        ],
        "failure_code": null
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/operations/{operation_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/operations/{operation_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/operations/ref_001 HTTP/1.1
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
    "id": "operation_001",
    "binding_id": "binding_id_001",
    "action": "PUBLISH",
    "resource_id": "resource_001",
    "resource_version_id": "resource_version_001",
    "resource_digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "binding_version_id": "binding_version_id_001",
    "binding_digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "status": "AUTHORIZING",
    "expected_generation": 1,
    "verified_generation": null,
    "approval_id": "approval_release_001",
    "consumption_ref": null,
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "receipts": [
      {
        "target_ref": "target_test_001",
        "required": true,
        "status": "PENDING",
        "apply_evidence_ref": null,
        "readback_evidence_ref": null,
        "observed_at": null
      }
    ],
    "failure_code": null
  }
}
```

### `POST /internal/v1/operations/{operation_id}/reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/operations/{operation_id}/reconciliations`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |
| `evidence_refs` | Body | array<`Evidence`> | 是 | maxItems=100 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/operations/ref_001/reconciliations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "reason": "示例说明",
  "evidence_refs": [
    {
      "kind": "COMMIT",
      "ref": "ref_001",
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
    "id": "operation_001",
    "binding_id": "binding_id_001",
    "action": "PUBLISH",
    "resource_id": "resource_001",
    "resource_version_id": "resource_version_001",
    "resource_digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "binding_version_id": "binding_version_id_001",
    "binding_digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "status": "RECONCILING",
    "expected_generation": 1,
    "verified_generation": null,
    "approval_id": "approval_release_001",
    "consumption_ref": "consumption_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "receipts": [
      {
        "target_ref": "target_test_001",
        "required": true,
        "status": "UNKNOWN",
        "apply_evidence_ref": null,
        "readback_evidence_ref": null,
        "observed_at": null
      }
    ],
    "failure_code": null
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/blocks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/blocks`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/ref_001/blocks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
X-Governance-Delegation: X_Governance_Delegation_demo_001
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
ETag: "rev-2"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "binding_id_001",
    "resource_id": "resource_001",
    "environment_ref": "test",
    "lane_key": "default",
    "generation": 2,
    "active_version_id": null,
    "blocked": true,
    "block_id": "block_001",
    "enforcement_status": "PENDING_CONFIRMATION"
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}/submissions/{approval_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/submissions/{approval_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.delivery-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | 权威关联标识。 |
| `approval_id` | Path | string | 是 | 权威关联标识。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/ref_001/submissions/ref_001 HTTP/1.1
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
    "id": "approval_release_001",
    "object_id": "binding_id_001",
    "object_version": "binding_version_id_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "action": "PUBLISH",
    "status": "PENDING",
    "expires_at": "2026-12-21T00:00:00Z",
    "allowed_actions": [
      "approval.read"
    ]
  }
}
```
