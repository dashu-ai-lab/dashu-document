# 大树审计服务 API 接口详细设计 V1.0（评审稿）

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../01-现行技术方案/企业复用与网关扩展/大树审计服务技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 优先复用企业审计权威；缺口另评。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。



## 2. 现有公开接口消费契约

### `GET /internal/v1/audit-events` · listAudit

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/audit-events`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `from` | Query | `string(date-time)` | 是 | — |
| `to` | Query | `string(date-time)` | 是 | — |
| `object_id` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `actor_ref` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `action` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `trace_id` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `cursor` | Query | `string` | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | `integer` | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

成功 HTTP `200`，`data: AuditList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/audit-events`；

私有同形路径为目标候选，未部署。

动作 `audit.list`；

BFF 受信身份及当前员工委托。

最大31天，左闭右开；

审计动作和源对象披露均重新核验，按权威源过滤后分页。

隐匿事件不返回数量或ID；

权限源失败503002，审计源失败503003/504001，不伪造空表。

技术Trace不作审计来源。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "audit_event_001",
        "trace_id": "audit_chain_001",
        "action": "usage.reserve",
        "object_id": "invocation_id_001",
        "actor_ref": "gateway_001",
        "occurred_at": "2026-12-19T12:00:00Z",
        "outcome": "INTENT"
      }
    ],
    "next_cursor": null
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

按 `openapi.audit-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/audit-events?from=2026-12-19T12%3A00%3A00Z&to=2026-12-19T12%3A00%3A00Z HTTP/1.1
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
        "id": "audit_event_001",
        "trace_id": "audit_chain_001",
        "action": "usage.reserve",
        "object_id": "invocation_id_001",
        "actor_ref": "gateway_001",
        "occurred_at": "2026-12-19T12:00:00Z",
        "outcome": "INTENT"
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/audit-traces/{trace_id}` · getAuditTrace

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/audit-traces/{trace_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `trace_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `cursor` | Query | `string` | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | `integer` | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

成功 HTTP `200`，`data: AuditList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/audit-traces/{trace_id}`；

私有同形路径为目标候选，未部署。

动作 `audit.trace`；

BFF 受信身份及当前员工委托。

按业务审计链读取独立审计源；

不可见或不存在的链统一404001；

链内逐事件和对象验权、稳定分页，不返回不可见事件数、私密正文或技术日志；

源故障不返回空表。

源端契约待确认。

trace_id 为业务审计链标识，不接受 W3C Trace ID 代替。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "audit_event_001",
        "trace_id": "audit_chain_001",
        "action": "usage.reserve",
        "object_id": "invocation_id_001",
        "actor_ref": "gateway_001",
        "occurred_at": "2026-12-19T12:00:00Z",
        "outcome": "INTENT"
      }
    ],
    "next_cursor": null
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

按 `openapi.audit-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/audit-traces/ref_001 HTTP/1.1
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
        "id": "audit_event_001",
        "trace_id": "audit_chain_001",
        "action": "usage.reserve",
        "object_id": "invocation_id_001",
        "actor_ref": "gateway_001",
        "occurred_at": "2026-12-19T12:00:00Z",
        "outcome": "INTENT"
      }
    ],
    "next_cursor": null
  }
}
```

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/audit-events`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/audit-events`
- 调用方：已登记源领域专用写身份。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`auditWrite`。 |
| `X-Request-ID` | string | 否 | 可信同步上游透传；新入口重新生成 |
| `traceparent` | string | 否 | 仅可信上游接续；否则重建 |
| `tracestate` | string | 否 | 仅随可信父链 |
| `X-Task-Delegation` | string | 否 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| `Idempotency-Key` | string | 是 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `source_event_id` | Body | `id` | 是 | — |
| `trace_id` | Body | `id` | 是 | — |
| `action` | Body | `short` | 是 | — |
| `object_ref` | Body | `id` | 是 | — |
| `actor_ref` | Body | `id` | 是 | — |
| `occurred_at` | Body | `time` | 是 | — |
| `outcome` | Body | `ACCEPTED&#124;REJECTED&#124;OBSERVED&#124;SUCCEEDED&#124;FAILED&#124;UNKNOWN` | 是 | — |
| `refs` | Body | `AuditCorrelation[]` | 是 | — |

**响应约定**

成功 HTTP `201`，`data: AuditReceipt`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

- 补充表来源：`openapi.audit-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**行为：** 源域、可信身份/环境由证书及原记录确定；

禁止原文/凭据；

同事件同参恢复原回执；

Location=/internal/v1/audit-events/{event_id}。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.audit-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/audit-events HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "source_event_id": "outbox_001",
  "trace_id": "audit_chain_001",
  "action": "usage.reserve",
  "object_id": "invocation_id_001",
  "actor_ref": "gateway_001",
  "occurred_at": "2026-12-20T04:02:00Z",
  "outcome": "INTENT",
  "request_id": "req_reserve_001",
  "source_record_ref": "reservation_001",
  "event_digest": "sha256:b3ee71e939377372ef5dc40cb6f2a8d353503e375092402e6489f5d81dd6d396"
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
    "id": "audit_event_001",
    "source_event_id": "outbox_001",
    "trace_id": "audit_chain_001",
    "accepted_at": "2026-12-20T04:02:00Z"
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/audit-events
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-12
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-12

{"source_event_id":"source_event_id_01","trace_id":"trace_id_01","action":"resource.read","object_ref":"object_ref_01","actor_ref":"actor_ref_01","occurred_at":"2027-01-01T09:00:00Z","outcome":"ACCEPTED","refs":[]}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-12
Location: /internal/v1/audit-events/event_id_01

{"code":0,"message":"success","data":{"event_id":"event_id_01","source_event_id":"source_event_id_01","trace_id":"trace_id_01","accepted_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `GET /internal/v1/audit-events/{event_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/audit-events/{event_id}`
- 调用方：获准审计查询/原源查证。**行为：** 当前对象披露权限；写回执与真实业务终局分开。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `event_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: AuditEvent`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/audit-events/event_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-13

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-13

{"code":0,"message":"success","data":{"event_id":"event_id_01","source_event_id":"source_event_id_01","trace_id":"trace_id_01","action":"resource.read","object_ref":"object_ref_01","actor_ref":"actor_ref_01","occurred_at":"2027-01-01T09:00:00Z","outcome":"ACCEPTED","refs":[]}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/audit-events/event_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-13

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-13

{"code":0,"message":"success","data":{"event_id":"event_id_01","source_event_id":"source_event_id_01","trace_id":"trace_id_01","action":"resource.read","object_ref":"object_ref_01","actor_ref":"actor_ref_01","occurred_at":"2027-01-01T09:00:00Z","outcome":"ACCEPTED","refs":[]}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `POST /internal/v1/audit-retention-holds`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/audit-retention-holds`
- 调用方：受信合规管理员。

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
| `trace_id` | Body | `id` | 是 | — |
| `reason` | Body | `text` | 是 | — |
| `approval_id` | Body | `id` | 是 | — |
| `expires_at` | Body | `time` | 是 | — |

**响应约定**

成功 HTTP `201`，`data: RetentionHold`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 精确批准及范围；

仅延长保全不扩大读取，Location=/internal/v1/audit-retention-holds/{hold_id}。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/audit-retention-holds
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-14
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-14

{"trace_id":"trace_id_01","reason":"评审示例说明","approval_id":"approval_id_01","expires_at":"2027-01-01T09:02:00Z"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-14
Location: /internal/v1/audit-retention-holds/hold_id_01

{"code":0,"message":"success","data":{"hold_id":"hold_id_01","trace_id":"trace_id_01","expires_at":"2027-01-01T09:02:00Z","status":"ACTIVE"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/audit-retention-holds
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-14
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-14

{"trace_id":"trace_id_01","reason":"评审示例说明","approval_id":"approval_id_01","expires_at":"2027-01-01T09:02:00Z"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-14
Location: /internal/v1/audit-retention-holds/hold_id_01

{"code":0,"message":"success","data":{"hold_id":"hold_id_01","trace_id":"trace_id_01","expires_at":"2027-01-01T09:02:00Z","status":"ACTIVE"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `GET /internal/v1/audit-retention-holds/{hold_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/audit-retention-holds/{hold_id}`
- 调用方：获准合规角色。**行为：** 仅授权范围，不暴露保全对象内容。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `hold_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: RetentionHold`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/audit-retention-holds/hold_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-15

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-15

{"code":0,"message":"success","data":{"hold_id":"hold_id_01","trace_id":"trace_id_01","expires_at":"2027-01-01T09:02:00Z","status":"ACTIVE"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/audit-retention-holds/hold_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-15

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-15

{"code":0,"message":"success","data":{"hold_id":"hold_id_01","trace_id":"trace_id_01","expires_at":"2027-01-01T09:02:00Z","status":"ACTIVE"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

## 4. 领域专用规则

每次业务读写均重新校验当前权限与原对象/版本；可见性和修改资格分开，不跨域直接修改。

私有 AuditEvent 保留源 outcome 和类型化 refs；公开 Audit 仍使用既有 INTENT/OBSERVED/SUCCEEDED/FAILED/UNKNOWN，ACCEPTED 投影 INTENT；REJECTED 投影 FAILED（源动作明确拒绝，不表示副作用已发送）。不得改变公开枚举。事件写入后不可修改；结果作为独立源事件追加，关联原意图。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `AuditCorrelation` | `kind:short,id:id,owner:short` |
| `AuditEvent` | `event_id:id,source_event_id:id,trace_id:id,action:short,object_ref:id,actor_ref:id,occurred_at:time,outcome:ACCEPTED&#124;REJECTED&#124;OBSERVED&#124;SUCCEEDED&#124;FAILED&#124;UNKNOWN,refs:AuditCorrelation[]` |
| `AuditReceipt` | `event_id:id,source_event_id:id,trace_id:id,accepted_at:time` |
| `RetentionHold` | `hold_id:id,trace_id:id,expires_at:time,status:ACTIVE&#124;EXPIRED` |

### 现行公开 Schema 投影（不创造第二套字段）

#### `Audit`

独立审计权威的最小事件事实，id为审计事件标识，trace_id为业务审计链标识而非技术Trace ID。INTENT仅为意图，OBSERVED为已观察事实，UNKNOWN为待核对，不证明成功；详情须在源域独立验权。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `trace_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `action` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `actor_ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `occurred_at` | `string(date-time)` | 是 | — |
| `outcome` | `INTENT&#124;OBSERVED&#124;SUCCEEDED&#124;FAILED&#124;UNKNOWN` | 是 | — |

#### `AuditList`

授权列表；无下一页为null，空items为[]。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `items` | `Audit[]` | 是 | maxItems=100 |
| `next_cursor` | `anyOf(string, null)` | 是 | — |


## 6. 冻结与验收

逐操作以固定报文验证正常、缺字段、当前撤权、跨租户/环境、冲突、依赖故障与未知恢复；核验请求头、状态/Location、Schema、权限和拒绝。未完成正式动作/受众登记、源权威接线、数据库事务、独立 OpenAPI 机器校验及真实联调前禁止启用。本服务 `GET /internal/v1/diagnostic-links` 仅查自身获准事实，复用公共约定；不形成新的综合诊断代理。
