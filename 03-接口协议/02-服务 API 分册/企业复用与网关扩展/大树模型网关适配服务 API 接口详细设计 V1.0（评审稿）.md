# 大树模型网关适配服务 API 接口详细设计 V1.0（评审稿）

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../01-现行技术方案/企业复用与网关扩展/大树模型网关适配服务技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** Higress 受信扩展。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

**设计侧状态注记（higress，非协议变更）：** 此处收敛的是逻辑领域归属——不建第二员工网关、不登记独立域名或独立部署单元，12 核心部署单元与 `gateway.prod.ai.example.com` 不变；不代表物理进程形态已定案。[模型网关技术方案 §3.5](<../../../01-现行技术方案/企业复用与网关扩展/大树模型网关适配服务技术方案 V1.0（评审稿）.md>) 的「同 Pod Go 伴随容器」仍是待联评候选，默认关闭、不注册 `18443/18444`，须按[归档索引](<../../../归档索引.md>) §43 先签认；联评否决则另评审原生扩展，不假定现有 Go 包可直接编译为 Wasm。本注记不改变任何方法、路径、字段、状态、错误码或 Schema，静态核对结论不构成部署批准或契约冻结。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。

Higress 现有受管 `/v1/models`（GET）、`/v1/chat/completions`（POST）及 `/mcp` 保持其锁定版本原生协议；不将其强行套三字段。详见下节。

## 2. 现有公开接口消费契约

本服务没有独立既有公开操作；下列私有候选不得计入已上线或 121 项公开基线。

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/gateway/execution-capabilities`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/gateway/execution-capabilities`
- 调用方：实际模型执行权威专用发布身份。**行为：** 服务端核对真实观察与精确配置；expires_at 不晚于观察+2分钟；撤销世代不可由普通续期覆盖。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Idempotency-Key` | 见原约定 | 是 | 按 §1 幂等约定。 |
| `Authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `config_ref` | Body | `Ref` | 是 | — |
| `logical_model_ref` | Body | `id` | 是 | — |
| `provider_ref` | Body | `id` | 是 | — |
| `lane_ref` | Body | `id` | 是 | — |
| `max_input_tokens` | Body | `positive_int` | 是 | — |
| `max_output_tokens` | Body | `positive_int` | 是 | — |
| `observed_at` | Body | `time` | 是 | — |
| `expires_at` | Body | `time` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: ExecutionCapability`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/gateway/execution-capabilities
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-16
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-16

{"config_ref":{"id":"config_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"logical_model_ref":"logical_model_ref_01","provider_ref":"provider_ref_01","lane_ref":"lane_ref_01","max_input_tokens":4096,"max_output_tokens":1024,"observed_at":"2027-01-01T09:00:00Z","expires_at":"2027-01-01T09:02:00Z"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-16

{"code":0,"message":"success","data":{"capability_id":"capability_id_01","config_ref":{"id":"config_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"logical_model_ref":"logical_model_ref_01","provider_ref":"provider_ref_01","lane_ref":"lane_ref_01","generation":1,"max_input_tokens":4096,"max_output_tokens":1024,"observed_at":"2027-01-01T09:00:00Z","expires_at":"2027-01-01T09:02:00Z","state":"ACTIVE"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/gateway/execution-capabilities
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-16
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-16

{"config_ref":{"id":"config_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"logical_model_ref":"logical_model_ref_01","provider_ref":"provider_ref_01","lane_ref":"lane_ref_01","max_input_tokens":4096,"max_output_tokens":1024,"observed_at":"2027-01-01T09:00:00Z","expires_at":"2027-01-01T09:02:00Z"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-16

{"code":0,"message":"success","data":{"capability_id":"capability_id_01","config_ref":{"id":"config_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"logical_model_ref":"logical_model_ref_01","provider_ref":"provider_ref_01","lane_ref":"lane_ref_01","generation":1,"max_input_tokens":4096,"max_output_tokens":1024,"observed_at":"2027-01-01T09:00:00Z","expires_at":"2027-01-01T09:02:00Z","state":"ACTIVE"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `GET /internal/v1/gateway/execution-capabilities/{capability_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/gateway/execution-capabilities/{capability_id}`
- 调用方：任务中心/计量/真实网关。**行为：** 当前代次及有效时点；失效/未知不作为发送许可。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `capability_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: ExecutionCapability`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/gateway/execution-capabilities/capability_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-17

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-17

{"code":0,"message":"success","data":{"capability_id":"capability_id_01","config_ref":{"id":"config_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"logical_model_ref":"logical_model_ref_01","provider_ref":"provider_ref_01","lane_ref":"lane_ref_01","generation":1,"max_input_tokens":4096,"max_output_tokens":1024,"observed_at":"2027-01-01T09:00:00Z","expires_at":"2027-01-01T09:02:00Z","state":"ACTIVE"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/gateway/execution-capabilities/capability_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-17

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-17

{"code":0,"message":"success","data":{"capability_id":"capability_id_01","config_ref":{"id":"config_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"logical_model_ref":"logical_model_ref_01","provider_ref":"provider_ref_01","lane_ref":"lane_ref_01","generation":1,"max_input_tokens":4096,"max_output_tokens":1024,"observed_at":"2027-01-01T09:00:00Z","expires_at":"2027-01-01T09:02:00Z","state":"ACTIVE"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `POST /internal/v1/gateway/execution-capabilities/{capability_id}/revocations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/gateway/execution-capabilities/{capability_id}/revocations`
- 调用方：实际模型执行权威。**行为：** 同一代次串行撤销；拒绝旧代；恢复需新发布和真实观察。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Idempotency-Key` | 见原约定 | 是 | 按 §1 幂等约定。 |
| `Authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `capability_id` | Path | `id` | 是 | — |
| `generation` | Body | `positive_int` | 是 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: ExecutionCapability`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/gateway/execution-capabilities/capability_id_01/revocations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-18
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-18

{"generation":1,"reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-18

{"code":0,"message":"success","data":{"capability_id":"capability_id_01","config_ref":{"id":"config_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"logical_model_ref":"logical_model_ref_01","provider_ref":"provider_ref_01","lane_ref":"lane_ref_01","generation":1,"max_input_tokens":4096,"max_output_tokens":1024,"observed_at":"2027-01-01T09:00:00Z","expires_at":"2027-01-01T09:02:00Z","state":"REVOKED"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/gateway/execution-capabilities/capability_id_01/revocations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-18
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-18

{"generation":1,"reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-18

{"code":0,"message":"success","data":{"capability_id":"capability_id_01","config_ref":{"id":"config_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"logical_model_ref":"logical_model_ref_01","provider_ref":"provider_ref_01","lane_ref":"lane_ref_01","generation":1,"max_input_tokens":4096,"max_output_tokens":1024,"observed_at":"2027-01-01T09:00:00Z","expires_at":"2027-01-01T09:02:00Z","state":"REVOKED"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `GET /internal/v1/gateway/invocations/{invocation_id}/send-receipt`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/gateway/invocations/{invocation_id}/send-receipt`
- 调用方：计量服务/任务中心/受限值班身份。**行为：** 查原物理发送事实、实际目标/回执；UNKNOWN 保留，查不到不推定未发；无正文/密钥。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `invocation_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: GatewaySendReceipt`（见类型，字段完整返回；集合字段无项时为 `[]`）。既有操作标识 `readGatewaySendReceipt`；仅获权任务中心读取 `P0_BG_TARGET_V1` 原调用时使用下述受限投影，通用回执和其他消费者不变。

**后台目标投影（联签候选）。** 网关从同一可信持久原调用记录在 `data` 内追加 `background_binding`，其固定字段仅为 `tenant_id,environment_ref,task_id,attempt_id,claim_id,epoch,model_ref`，`model_ref` 为确切 `Ref`，`epoch` 沿用原后台门禁纪元。由网关按真实服务身份、目标档与原绑定验权，不增加 Query、请求标志或路由；普通任务中心回执读权限不授该投影，计量、值班、Worker、成果服务不读该投影。错绑定或无权不披露；通用 `GatewaySendReceipt` 不加字段、不改枚举，计量独立证据投影不变。

任务中心核对原 `invocation_id`、完整 `background_binding`、锁定 `model_ref` 及 `state=CONFIRMED` 后，才可在既有 `getWorkerArtifactEligibility` 的当前阶段资格中给出 `gateway_fact={dispatch_ref,request_digest,state:CONFIRMED,model_ref}`。响应头只关联原调用，不证明已发送；其他发送状态、缺字段、错调用/模型或源不可读不产生肯定资格。送出证据不代表用量最终、不授权结算/释放，也不表示任务成功。

仅目标投影新增的 `data.background_binding` 示例（`data` 其余字段仍为原 `GatewaySendReceipt`）：

```json
{
  "tenant_id": "tenant_01",
  "environment_ref": "env_01",
  "task_id": "task_01",
  "attempt_id": "attempt_01",
  "claim_id": "claim_01",
  "epoch": 1,
  "model_ref": {
    "id": "model_01",
    "version_id": "model_ver_01",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/gateway/invocations/invocation_id_01/send-receipt
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-19

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-19

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_01","dispatch_ref":"dispatch_ref_01","request_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"UNKNOWN","provider_ref":null,"usage_ref":null,"updated_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/gateway/invocations/invocation_id_01/send-receipt
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-19

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-19

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_01","dispatch_ref":"dispatch_ref_01","request_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"UNKNOWN","provider_ref":null,"usage_ref":null,"updated_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

**与计量释放的边界（待联合冻结）：** §3.4 的现有 `GatewaySendReceipt` 状态不表达确证未发。

`FAILED`、无回执、`PREPARED`、许可过期、终验拒绝或提交未知，不可作为零费用或释放证据。

计量接受的网关未发事实必须来自与发送转换互斥的持久围栏，能绑定原租户、环境、调用和派发且证明此前未进入可能发包阶段；

进入 `SEND_INTENT` 或不能排除已发送后，只能依赖可验真的最终不计费事实解除占额。

具体回执字段、验真动作与受众另行冻结，不向现有枚举塞入临时状态。

#### 3.4.1 网关与计量的证据交接（M-03／M-04／M-05 业务已定，线规待会签）

**建议：** 保留 §3.4 的发送回执和 §3.5 的对账语义；不把通用回执的 `FAILED` 或 `usage_ref` 存在本身当成可记账证据。计量通过已接受的 `evidence_ref` 或 `receipt_ref` 查阅并验真独立的证据投影。以下是权威事实清单，不是新 JSON 字段；按 §3.4.2 采用独立私有只读子资源及独立授权；仅 URI、载荷、受众及验真方式待会签。不得按调用方提供的任意地址拉取证据，也不得信任请求自报的证据类型或计费结果。

| 证据事实 | 生产责任与最小绑定 | 计量裁决 |
|---|---|---|
| 永久未发 | 网关以本域持久状态转换写入：与 `PREPARED → SEND_INTENT` 使用同一原调用状态作互斥裁决；只有能证明该调用未进入可能发包阶段的一方可建立围栏。证据绑定原租户、环境、`invocation_id`、`dispatch_ref`、`request_digest` 和可复验的持久引用。 | 查证可信且匹配原准入，才能走释放；若原许可回包丢失，允许通过原调用去关联计量侧预占，不能要求网关补造它从未收到的预占 ID。读回围栏只查证，不授发送权。 |
| 最终实耗 | 受管网关/回执适配器保留原上游事实及来源，关联相同调用绑定、供应商、锁版模型、实际发生时间与适用最终计费分项；计量独立校验锁定费率、定点精度和舍入。 | 可确认最终实耗时按原账结算。`actual_units` 是对证据的测量声明，不是权威费用；缺必要分项不能补零，超上界的可信实耗如实记账。 |
| 最终不计费 | 可能发出后，仅接受能独立验真的供应商最终不计费证据，绑定同一实际调用与提供方；`SEND_INTENT` 不是已发证明，也不能在其后把本地未发送声明变成未发围栏证据。 | 只有确定无后续计费时才释放；供应商暂未查到、非最终零值或无响应均保留占额。 |
| 未知或矛盾 | 权威不可读、引用错绑、证据仅部分确认或双方事实互相否定；分别记录原因，不用空值掩盖冲突。 | 权威不可读或证据未决不产生结算/释放副作用；可信终态矛盾登记异常、保留原账并阻断受影响的新准入，不做二次普通过账。 |

**授权评审口径：** 新准入/发送继续核验当前任务委托。历史账务应由当前获权的专用服务读取原证据并向计量提交，按动作、原调用、租户环境检查，无权或错绑不披露。任务中心/值班身份的通用读权限不自动获得证据明细或账务写权限；原员工委托失效不阻止获权主体处理原历史账。具体服务受众和动作名待登记；不复用网关发送许可作为账务凭据。

| 场景 | 候选验收断言（待执行） |
|---|---|
| 未收到首次许可，网关确认已立围栏；向另一实例读回 | 原调用仍只可查证，持久围栏可验真；原占额最多释放一次。围栏提交未确认时继续持有。 |
| 两实例同时尝试永久围栏及 `SEND_INTENT` | 两种转换不能同时成功；已提交发送意图的一方不能事后用本地声明释放。过期、重启或诊断查询不重授发送权。 |
| 同 `invocation_id` 换租户、环境、派发或摘要查证 | 拒绝错绑，不泄露或变更另一调用的回执与账本。 |
| 终验前撤权；另一次在终验成功后注入撤权 | 前者必须拒绝出站；后者记录竞态边界，已知撤权立即阻止，不宣称跨域原子。撤权后当前获权服务仍可处理可信历史证据。 |
| 供应商查无、部分用量、迟到最终实耗及回执重复 | 前两者不当零；迟到可信证据按原费率和原账户入账，重复不产生第二笔；冲突隔离。 |

#### 3.4.2 已准入调用的释放证据：最小候选投影

**已确认的设计选型（2026-12-25）：** 给计量专用证据读取定义独立投影和授权动作，不原位扩展 `GatewaySendReceipt.state`；通用回执读权限不继承证据读取权限。复用网关现有宿主和权威事实，不新增跨域代理。此投影仅讨论**已准入调用**的释放；未准入调用由计量本域永久围栏的规则不变。

**承载方式已定，线规待网关和计量会签：** 使用网关宿主内的独立私有只读子资源，显式登记证据读取动作。相比在现有入口增加投影参数，此做法更容易单独验权、审计并保持通用回执兼容；代价是新增一条私有路由。不复用通用回执路径按角色隐式切换响应类型。尚无正式 URI 或受众值，不将本选型视为接口冻结。

**设计侧状态注记（higress，非线规冻结）：** 本节前段 `NOT_SENT_FENCE`/`FINAL_NO_CHARGE`/`UNKNOWN` 最小候选投影是已被本节末「首期统一计量证据读取（`readInvocationMeteringEvidence`）」替代的历史候选，正文与业务判据保留供联评，不作为首期第二条证据读取线启用，不新增字段或路由。网关方案 §3.1 方向表与本节末候选 URI 一致；门禁闭合、`readClosedAdmissionMember`、证据读取、结算与释放仍为独立动作与受众，通用发送回执的 `FAILED` 或 `usage_ref` 本身不构成可记账或可释放证据。

网关仅提供可验真的原始事实和引用，不出具权威结算金额。计量按原绑定独立核验供应商、资源及模型版本、实际发生时间、最终分项和最终性，并用锁定费率、币种、精度及舍入规则计算；证据不全时持有原占额。当前费率预览不能替代历史版本。

共同绑定候选：`tenant_ref`、`environment_ref`、`invocation_id`、`dispatch_ref`、`request_digest`。由可信事实生成，与计量保存的原准入逐项核对；不是调用者自行填写的声明。`evidence_ref` 是由权威服务解析的引用，不是任意 URL。下列名称都是候选，不写入现有线规。

| 候选 `kind` | 额外事实最小集 | 可否作为释放依据 |
|---|---|---|
| `NOT_SENT_FENCE` | `evidence_ref`、`fence_ref`，网关原记录之上的持久围栏证明 | 仅在原状态从未进可能发包阶段，且与 `SEND_INTENT` 转换互斥的围栏已可靠提交后才可。只看到形状正确的 `fence_ref` 不够。 |
| `FINAL_NO_CHARGE` | `evidence_ref`、`provider_ref`、`provider_receipt_ref`，可核实原供应商回执及不计费最终性 | 可以处理已出现 `SEND_INTENT` 的情况，但须验真并证明原调用最终不计费。查无供应商记录不是这一类。 |
| `UNKNOWN` | 仅原绑定，不返回可用于释放的 `evidence_ref` | 仅表示成功读取到可授权的持久未决状态。权威不可用、对象不可见或权限不足仍走错误，不能伪造 `UNKNOWN` 或证明未发。 |

**候选原型静态验证：** 三种形态的正例均通过；缺围栏、缺供应方或回执、缺派发、混入其他分支字段、UNKNOWN 自带释放引用、错误摘要及用 `FAILED` 代替均被拒绝。另模拟了错租户/派发/摘要、已进入发送意图、围栏未确认、供应商非最终、无权、仍未决等反例。原型不验证真实存储、mTLS 或供应商，只说明投影和业务校验职责能分开。会签时需给出网关持久事实、供应商最终性证据和正式动作受众，再确定承载及 OpenAPI。

**首期统一计量证据读取（2026-12-26 联审候选，替代上方仅释放投影的线规草案）：** `readInvocationMeteringEvidence`，`GET /internal/v1/gateway/invocations/{invocation_id}/metering-evidence`，无请求体；计量结算、释放或对账主体按独立 `meteringEvidenceRead` 动作直读原受管宿主。复用既有持久事实及引用，一次返回单调用 `FINAL_USAGE`、`NOT_SENT_FENCE`、`FINAL_NO_CHARGE` 或 `UNKNOWN`，不改通用回执。机器契约见 `openapi.task-metering-handoff-v1-review.yaml` 的 `InvocationMeteringEvidence`；按原四元组、可信租户环境、派发 `dispatch_id`（必须与原 `dispatch_ref` 权威映射一致）、请求摘要和原锁版资源匹配。最终用量含原供应商回执、资源版本、发生时间及原始 Token 分项；输入输出必填，锁价要求的缓存/推理分项也必须完整，不能假定缺项为零。不可变终局引用由网关持久生成，调用方沿用已有结算或释放请求携带，不必预查；计量只读一次独立证据，金额本域计算。未知不返回可用终局引用；需要源不可用或超时按失败响应，可信冲突隔离；关闭事实不能替代释放证据。本域未准入的释放不走此接口。本读权限不授任何写账、关门或发送权。

### 3.4.3 P0-BG 尝试调用集合关闭（联审候选）

**决策候选：** 唯一受管 `model-gateway-adapter` 在既有 Higress 宿主内掌握调用登记与关闭权威；计量掌握账务事实，任务中心掌握执行绑定与终态。Worker 清单不能证明无迟到请求；计量列表只能证明已入账务域的成员；不引入跨域事务协调器。代价是受管入口各副本必须共享持久、强一致的同一绑定位点，不能以进程锁、缓存、日志采样或副本本地记账替代。若无法提供该能力或存在旁路，不放开该 P0-BG 路由。

| 操作 | 受信主体 | 候选语义 |
|---|---|---|
| `initializeAttemptInvocationGate` | 任务中心首次实际执行授权主体 | `POST /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-gate?claim_id={claim_id}&epoch={epoch}`；无正文，独立原 `Idempotency-Key`。当前 `OPEN` 才返回 `200` 与稳定 `gate_ref`；关闭后重放拒绝，不重开。 |
| `closeAttemptInvocations` | 任务中心终态接纳或受权恢复主体 | `POST /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-closure?claim_id={claim_id}&epoch={epoch}`；无正文，独立原 `Idempotency-Key`；`202 CLOSING` 或 `200 CLOSED / NEVER_OPENED`。 |
| `readAttemptInvocationClosure` | 任务中心独立查证主体 | 同 URI `GET`；`200` 返回 `CLOSING`、`CLOSED` 或 `NEVER_OPENED`，`404` 不证明未调用或关闭未提交。超时按原四元组查证，必要时只重放原关闭键。 |

1. **先装门禁再登记。** 原领取持久化后、首次实际执行授权前，由任务中心持久登记准备意图及原初始化键，调用网关初始化。网关验当前可信任务绑定及准备意图，持久建立唯一 `OPEN` 门禁及 `gate_ref`。同键只返回当前状态成立时的原 `OPEN` 回执，不返回历史 `OPEN` 快照；关闭后原键也拒绝。同键异参 `409002`，同对象换键或已关闭 `409001`。无确证不得授权执行；`OPEN` 不授执行、准入或发送权。覆盖无法证实或日志有缺口，均不能出具空集合。按可信租户、环境与任务/尝试/领取/纪元分区；调用与派发唯一，不允许同一原调用在另一纪元重新登记。先登记原调用及派发、绑定、请求摘要，再启动计量准入；持久记录可能已发起准入的状态必须早于网络调用。未装配或无法写入时禁止准入和出站。
2. **同一门禁裁决初始化与关闭。** 关闭与初始化、新成员登记、将成员推进为「可能已发起准入」、新 `SEND_INTENT` 提交按原绑定在网关本域串行。在可信且完整的权威存储内，关闭先于初始化时持久登记 `NEVER_OPENED`，拒绝之后的初始化及调用登记；不带 `gate_ref` 或 `items`，不能当成已纳管的零调用。历史未知、缺失或副本不一致时不能返回 `NEVER_OPENED`，保持依赖失败。关闭先赢则拒绝相应推进；调用先赢则原成员必须保留并核清，不能删行回滚。关闭只阻止后续推进，不撤消已经提交的 `SEND_INTENT`，不代表物理出站已停止、供应商不计费或额度已释放。关闭后仅允许按原调用只读恢复、获权的原准入终局裁决及账务处置，禁止补发、重放原准入或换键准入。
3. **已闭合才出具全集。** `CLOSING` 不返回部分成员；所有原成员确定准入归属后才可单调进入 `CLOSED`，以不变 `closure_ref` 绑定不可变全集。`ADMITTED` 携原 `dispatch_id` 及计量权威 `reservation_id`，不证明实际出站；`NO_ADMISSION` 仅在持久记录证明从未启动准入，或计量有可信最终裁决且原命令不会再提交时产生，不带预占。仅超时、`404`、过期、查无或无发送许可均不足以裁定；尤其在途请求可能晚提交时保持 `CLOSING`，不得靠超时清空。若当前计量契约不能给出终局拒绝证明，则只允许按原调用查证，直到取得权威事实，不为收口补发。
4. **只返回同绑定全集。** `CLOSED + items: []` 必须有首次开工前安装的原 `gate_ref` 及完整登记日志的独立证明；跨副本恢复后原 `gate_ref` 不变。不可无告警截断、跨纪元并集或回退到 Worker 自述；首期使用有界全集，容量及恢复窗口待联审，达到登记上限须在启动准入前拒绝，无法返回完整快照按依赖失败处理。

**已初始化但从未授执行权（后台目标候选）。** 若 `OPEN` 已提交而 `EXCHANGE` 尚未授权，此时取消，任务中心须先原子关闭原坐标授权资格并确证从未提交 `EXECUTE`。同一精确原初始化绑定上，原网关返回的可信 `CLOSED + gate_ref + items: []` 及独立查证的原计量空集，可与未授权证据合并走未开始的取消/恢复；该关闭仍是 `CLOSED`，不冒充 `NEVER_OPENED`，不改变关闭返回字段。若 `OPEN` 回执丢失，只有原网关权威在同一绑定给出唯一且无冲突的原门禁／关闭引用时才补记发现值，不重开、不从 404、超时或部分列表推断空集。网关闭合本身不证明从未授权或原实例已停；任一条件未知继续核对，不接纳成功，停止、容量释放和恢复条件独立验证。

**H-03 计量终局裁决（联审候选）。** 网关已持久化原 `closure_ref` 且处于 `CLOSING`，才能为本域日志内「可能已发起准入」的成员持久登记裁决意图和独立原键，调用计量 `finalizeUnknownBackgroundAdmission`。受管网关是关闭事实权威；计量只认当前获权网关出具且与原租户、环境、四元组、调用、派发及摘要绑定的关闭事实，不信单独的 `closure_ref` 或 Worker 自报。见计量 API 的 H-03 候选；正式传递及验真随 Identity 会签。`ADMITTED` 保留原预占及待处置账务，`NO_ADMISSION` 才将该未知成员归为确证未准入。候选调用结果丢失只重放原裁决键，不重放准入；未知保持 `CLOSING`。已关闭门禁拒绝迟到的原准入许可，不因补回预占回执而产生新发送意图。

验收要求：门禁故障时零旁路；跨副本并发时关闭前登记者不漏、关闭后零新登记及零新 `SEND_INTENT`；在途回包丢失不误报空集；旧纪元、重复及不一致绑定不通过；同键重放不产生新关闭。以上不等于真实联验通过，不改变 §3.4.2 的独立释放证据契约。

**P0-BG 正常链路。** 网关出站路径只提交一次合并准入，不串行预算预检、当前费率预览或兼容分步写；已有出站终验与持久 `SEND_INTENT` 不变。可信且匹配的 `200 CLOSED` 已提供不可变完整集合；任务中心可直接核对计量快照。仅账务未决时复用可验真的原闭合证据，不重复调用网关；`202 CLOSING`、响应未知或闭合证据缺失、错绑、不可验真才查关闭状态。以下单成员查证仅用于原准入可能已启动且结果未知的成员，不对归属已确认的成员重复查证。

**H-03 单成员关闭事实查证（联审候选）。** 计量裁决主体经独立授权 `closureMemberRead`，在原网关宿主调用 `readClosedAdmissionMember`：`GET /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-closures/{closure_ref}/members/{invocation_id}?claim_id={claim_id}&epoch={epoch}`。仅当权威存储证明原门禁已持久关闭、且成员在关闭前已登记并进入可能已发起准入阶段，才返回原四元组、门禁及关闭引用、调用与派发标识、请求摘要。`CLOSING` 即可查证，`CLOSED` 后仍可回读；`NEVER_OPENED`、记录缺失或权威不可读不返回成功，不以旧副本兜底。该接口不返回成员列表，不修改关闭状态，也不是发送、未准入或释放证明。任务中心原闭合读取权限保持不变。

**计量状态投影不随网关禁发提前变化。** 网关先持久禁发时，不推动计量写释放账项，也不改变通用发送回执枚举。计量仅在验真证据并原子提交释放后返回 `RELEASED + FENCED`；证据不足保留原占额。未进入可能发包阶段且已持久禁发，才可能形成 `NOT_SENT_FENCE`；已进入 `SEND_INTENT` 或不能排除发包，只接受可独立核实的 `FINAL_NO_CHARGE`。关闭事实及 H-03 裁决均不替代释放证据。

### 3.5 `POST /internal/v1/gateway/invocations/{invocation_id}/reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/gateway/invocations/{invocation_id}/reconciliations`
- 调用方：计量服务/获准运维。**行为：** 仅查证原发送意图、权威上游回执，不重发、不替计量扣款。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Idempotency-Key` | 见原约定 | 是 | 按 §1 幂等约定。 |
| `Authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `invocation_id` | Path | `id` | 是 | — |
| `reason` | Body | `text` | 是 | — |
| `dispatch_ref` | Body | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: GatewaySendReceipt`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/gateway/invocations/invocation_id_01/reconciliations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-20
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-20

{"reason":"评审示例说明","dispatch_ref":"dispatch_ref_01"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-20

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_01","dispatch_ref":"dispatch_ref_01","request_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"UNKNOWN","provider_ref":null,"usage_ref":null,"updated_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/gateway/invocations/invocation_id_01/reconciliations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-20
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-20

{"reason":"评审示例说明","dispatch_ref":"dispatch_ref_01"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-20

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_01","dispatch_ref":"dispatch_ref_01","request_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"UNKNOWN","provider_ref":null,"usage_ref":null,"updated_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

## 4. 领域专用规则

Higress 现有受管 `/v1/models`（GET）、`/v1/chat/completions`（POST）及 `/mcp` 保持其锁定版本原生协议；不将其强行套三字段。详见下节。

能力记录按实际模型/路由/配置/代次唯一，expires_at 必须大于 observed_at 且相差不超过 120 秒；同代撤权后禁止续期。发送 INTENT 是物理发送前持久事实，SENT 仅表示已出站，CONFIRMED 需可信上游回执；FAILED 只表示确知失败，未知不得用 FAILED 或 404 推断未发。

**P0-BG 目标合并准入。** Higress 固定原 `invocation_id`、`dispatch_id`、最终请求摘要和执行围栏；首次身份核验后直连计量 §3.4.1 `/internal/v1/usage/invocations/{invocation_id}/reservation-admissions`，只认当前原直连响应的 `X-Send-Grant: granted`，并核对原进程 `PREPARED`、回显和截止。再在线核验当前权威及同一绑定，独立持久 `SEND_INTENT` 后物理发送一次。身份核验回执、业务 `ADMITTED` 状态和读回都不等于许可。回执丢失、重放、终检失败或未知、意图提交不明、重启均不重领许可、不降级旧分步、不发送；原调用由计量预占查证与网关发送回执分别取证，无可信终局则保留未决。私有合并报文见 `dashu-metering/openapi.background-invocation-admission-target.yaml`，未装配及联验。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `ExecutionCapability` | `capability_id:id,config_ref:Ref,logical_model_ref:id,provider_ref:id,lane_ref:id,generation:positive_int,max_input_tokens:positive_int,max_output_tokens:positive_int,observed_at:time,expires_at:time,state:ACTIVE&#124;REVOKED&#124;EXPIRED` |
| `GatewaySendReceipt` | `invocation_id:id,dispatch_ref:id,request_digest:digest,state:INTENT&#124;SENT&#124;CONFIRMED&#124;UNKNOWN&#124;FAILED,provider_ref:id&#124;null,usage_ref:id&#124;null,updated_at:time` |

### 数据面现有路径与受管限制

| 入口 | 方法、核心请求 | 响应与限制 |
|---|---|---|
| 模型列表 | `GET /v1/models`，当前受管受众 | 仅实际获准的逻辑模型；不泄漏供应商秘密；兼容厂商模型列表格式 |
| 模型调用 | `POST /v1/chat/completions`，`model` 为授权逻辑模型、`messages` 按锁定协议、`stream`、适用 `max_tokens` 或已验证等价上限 | 非流式 JSON 或兼容 SSE；具体可用字段、流式用量及错误映射以锁定 Higress/模型能力联调为准。模型返回工具请求后由 Harness 循环处理，网关不执行本地工具。 |
| MCP | 已批准 `/mcp` 路由，按锁定 MCP Streamable HTTP 版本及实际 Server 工具 Schema | 网关在线验权及计量，实际协议原生报文；不声明未验证的任意 MCP 方法能力。 |

适配器不新增客户端 API。实际调用前按现行 Identity 验权、计量预占/准入、独立发送意图及回执协议；`POST /internal/v1/usage/invocations/{invocation_id}/...` 属于计量服务。原 `/v1/chat/completions` 非流式候选 `model-gateway-adapter/dispatch` 仍需接真实 Higress 排他路由；新私有观察与查证方法仅评审，不能通过其触发物理发送。

**目标后台成功模型关联（联签候选）。** 仅目标档的 `POST /v1/chat/completions` 成功 HTTPS 响应，由可信受管 Higress 写入 `X-Dashu-Invocation-ID`，值为本次已登记的原调用 ID。非流式 JSON 和 SSE 均仅用 HTTP 响应头（非正文、非 SSE 帧）；入口不得采用请求方、上游正文或供应商返回的同名头为权威值。可信 Worker 宿主代理只从受信原 HTTPS 响应取得该 ID，不向沙箱透传头或关联值。缺失或不可验真的关联不用于成果成功写入，不从请求 ID、日志或 SSE 内容猜测，也不因此重发模型。其他执行档、模型错误响应、模型列表及通用客户端报文不扩展。该头不是网关送出回执、计量证明或任何权限凭据；任务中心另按 §3.4 查证发送事实。

### 现行公开 Schema 投影（不创造第二套字段）

#### `Ref`

不可变版本引用；由权威源校验，不能只按名称关联。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `version_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |


## 6. 冻结与验收

逐操作以固定报文验证正常、缺字段、当前撤权、跨租户/环境、冲突、依赖故障与未知恢复；核验请求头、状态/Location、Schema、权限和拒绝。未完成正式动作/受众登记、源权威接线、数据库事务、独立 OpenAPI 机器校验及真实联调前禁止启用。本服务 `GET /internal/v1/diagnostic-links` 仅查自身获准事实，复用公共约定；不形成新的综合诊断代理。

**设计侧送审登记（higress，非冻结）：** 按[接口与事件设计规范 V1.3](<../../../02-约束与规范/03 - 接口与事件设计规范 V1.3.md>) §3.1，逐接口字段表、逐状态错误表与典型失败响应，以及 `meteringEvidenceRead`/`closureMemberRead` 等动作受众和正式 URI 仍属冻结前必补项，由网关、计量、任务中心、Identity 与接口规范责任域分项回签；「逐接口定义索引」中「未在本接口单列」的条目不得推断可省略公共鉴权、公共 Header 或传输认证。本登记不改 121 个公开操作、公开 V1.0.10 或任何既有字段、路径与错误码，静态走查不等于接口冻结或路由启用。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `POST /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-gate`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-gate`
- 原文归属：3.4.3 P0-BG 尝试调用集合关闭（联审候选）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `attempt_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：`initializeAttemptInvocationGate`
- 受信主体：任务中心首次实际执行授权主体

**调用示例**

按 `openapi.task-metering-handoff-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/gateway/tasks/task_id_demo_001/attempts/attempt_id_demo_001/invocation-gate?claim_id=claim_id_demo_001&epoch=1 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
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
    "binding": {
      "task_id": "child_01",
      "attempt_id": "att_01",
      "claim_id": "claim_01",
      "epoch": 1
    },
    "gate_ref": "gate_01",
    "state": "OPEN"
  }
}
```

### `POST /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-closure`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-closure`
- 原文归属：3.4.3 P0-BG 尝试调用集合关闭（联审候选）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `attempt_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 操作：`closeAttemptInvocations`
- 受信主体：任务中心终态接纳或受权恢复主体

**调用示例**

按 `openapi.task-metering-handoff-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/gateway/tasks/task_id_demo_001/attempts/attempt_id_demo_001/invocation-closure?claim_id=claim_id_demo_001&epoch=1 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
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
    "binding": {
      "task_id": "child_01",
      "attempt_id": "att_01",
      "claim_id": "claim_01",
      "epoch": 1
    },
    "gate_ref": "gate_01",
    "closure_ref": "close_01",
    "state": "CLOSED",
    "items": [
      {
        "invocation_id": "inv_01",
        "dispatch_id": "dispatch_01",
        "disposition": "ADMITTED",
        "reservation_id": "res_01"
      }
    ]
  }
}
```

### `GET /v1/models`

**接口概要**

- 方法：`GET`
- 路径：`/v1/models`
- 原文归属：数据面现有路径与受管限制
- 入口：模型列表

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**响应约定**

- 响应与限制：仅实际获准的逻辑模型；
- 响应与限制（续）：不泄漏供应商秘密；
- 响应与限制（续）：兼容厂商模型列表格式

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /v1/models HTTP/1.1
Host: example.invalid
```

### `POST /v1/chat/completions`

**接口概要**

- 方法：`POST`
- 路径：`/v1/chat/completions`
- 原文归属：数据面现有路径与受管限制
- 入口：模型调用

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**响应约定**

- 响应与限制：非流式 JSON 或兼容 SSE；
- 响应与限制（续）：具体可用字段、流式用量及错误映射以锁定 Higress/模型能力联调为准。
- 响应与限制（续）：模型返回工具请求后由 Harness 循环处理，网关不执行本地工具。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
POST /v1/chat/completions HTTP/1.1
Host: example.invalid
Authorization: Bearer <model-gateway-token>
Content-Type: application/json

{
  "model": "model_demo_001",
  "messages": [
    {
      "role": "user",
      "content": "请用一句话介绍团队知识库。"
    }
  ],
  "stream": false
}
```
