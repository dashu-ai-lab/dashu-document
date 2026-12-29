# 大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）

> **延期建设、暂缓评审（2026-12-25）：** 本模块不纳入当前实施和验收，以下仅为后续候选范围。 仅按企业微信实际授权启用办公及通知、必要业务连接能力。Gitee 连接、工程证据、回调延期，既有 GIT/GATEWAY 类型及契约保留。微信个人登录归 Identity，其认证链路不得依赖集成服务；其他微信业务及其他第三方暂不建设。不新增或冻结 API。

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 企业集成 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树企业集成服务 API 接口详细设计 V1.0（评审稿）.md>)为准。

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../../01-现行技术方案/模块附件/企业集成/大树办公平台适配模块技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 企业集成 `dashu-integration` 的办公适配模块。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。



## 2. 现有公开接口消费契约

### `GET /internal/v1/projects/{project_id}/chat-bindings` · listChats

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}/chat-bindings`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `cursor` | Query | `string` | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | `integer` | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

成功 HTTP `200`，`data: ChatBindingList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/projects/{project_id}/chat-bindings`；

私有同形路径为目标候选，未部署。

动作 `project.chat.list`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "id_001",
        "project_id": "project_001",
        "conversation_ref": "conversation_ref_001",
        "provider": "示例名称"
      }
    ],
    "next_cursor": null
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/projects/project_id_demo_001/chat-bindings HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/projects/{project_id}/chat-bindings` · bindChat

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/projects/{project_id}/chat-bindings`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `provider` | Body | `string` | 是 | minLength=1；maxLength=256 |
| `conversation_ref` | Body | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `reason` | Body | `string` | 是 | minLength=1；maxLength=4096 |

```json
{
  "provider": "示例名称",
  "conversation_ref": "conversation_ref_001",
  "reason": "示例说明"
}
```

**响应约定**

成功 HTTP `201`，`data: ChatBinding`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `Location`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/projects/{project_id}/chat-bindings`；

私有同形路径为目标候选，未部署。

动作 `project.chat.bind`；

BFF 受信身份及当前员工委托。

仅已声明能力和已存在获准群；若需新建群由适配层独立能力确认，不接受任意外部地址。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "project_id": "project_001",
    "conversation_ref": "conversation_ref_001",
    "provider": "示例名称"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `201`；响应体见本接口定义。

```http
POST /internal/v1/projects/project_id_demo_001/chat-bindings HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "provider": "示例名称",
  "conversation_ref": "conversation_ref_001",
  "reason": "示例说明"
}
```

### `GET /internal/v1/projects/{project_id}/chat-bindings/{chat_binding_id}` · getChatBinding

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}/chat-bindings/{chat_binding_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `chat_binding_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**响应约定**

成功 HTTP `200`，`data: ChatBinding`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/projects/{project_id}/chat-bindings/{chat_binding_id}`；

私有同形路径为目标候选，未部署。

动作 `project.chat.read`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "chat_binding_id_001",
    "project_id": "project_001",
    "conversation_ref": "conversation_ref_001",
    "provider": "示例名称"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/projects/project_id_demo_001/chat-bindings/chat_binding_id_demo_001 HTTP/1.1
Host: example.invalid
```

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/office/conversation-checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/office/conversation-checks`
- 调用方：项目/通知/BFF 专用受众。**行为：** 只读 POST；实际连接环境、源成员资格、目标能力在线核验；未知拒绝。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：JSON、独立受众；只读 POST 不传幂等键。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_ref` | Body | `id` | 是 | — |
| `conversation_ref` | Body | `id` | 是 | — |
| `action` | Body | `READ&#124;BIND&#124;SEND` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: ConversationCheck`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/office/conversation-checks
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-62
Content-Type: application/json

{"connection_ref":"connection_ref_01","conversation_ref":"conversation_ref_01","action":"READ"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-62

{"code":0,"message":"success","data":{"connection_ref":"connection_ref_01","conversation_ref":"conversation_ref_01","action":"READ","allowed":true,"checked_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/office/conversation-checks
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-62
Content-Type: application/json

{"connection_ref":"connection_ref_01","conversation_ref":"conversation_ref_01","action":"READ"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-62

{"code":0,"message":"success","data":{"connection_ref":"connection_ref_01","conversation_ref":"conversation_ref_01","action":"READ","allowed":true,"checked_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `POST /internal/v1/office/event-receipts`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/office/event-receipts`
- 调用方：已验真的渠道接入适配（非原生公共回调）。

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
| `connection_ref` | Body | `id` | 是 | — |
| `event_id` | Body | `id` | 是 | — |
| `event_kind` | Body | `short` | 是 | — |
| `event_digest` | Body | `digest` | 是 | — |
| `occurred_at` | Body | `time` | 是 | — |
| `object_ref` | Body | `id` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: OfficeEventReceipt`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 在受控原生入口完成厂商签名；

不能仅凭 JSON 自报；

原事件持久去重；

交调度/任务中心不直接执行。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/office/event-receipts
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-63
Content-Type: application/json
Idempotency-Key: demo-63

{"connection_ref":"connection_ref_01","event_id":"event_id_01","event_kind":"TASK_COMPLETED","event_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","occurred_at":"2027-01-01T09:00:00Z"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-63

{"code":0,"message":"success","data":{"event_id":"event_id_01","status":"ACCEPTED","receipt_ref":"receipt_ref_01"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/office/event-receipts
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-63
Content-Type: application/json
Idempotency-Key: demo-63

{"connection_ref":"connection_ref_01","event_id":"event_id_01","event_kind":"TASK_COMPLETED","event_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","occurred_at":"2027-01-01T09:00:00Z"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-63

{"code":0,"message":"success","data":{"event_id":"event_id_01","status":"ACCEPTED","receipt_ref":"receipt_ref_01"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `POST /internal/v1/office/deliveries`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/office/deliveries`
- 调用方：通知模块专用受众。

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
| `notification_id` | Body | `id` | 是 | — |
| `connection_ref` | Body | `id` | 是 | — |
| `conversation_ref` | Body | `id` | 是 | — |
| `summary` | Body | `text` | 是 | — |
| `artifact_refs` | Body | `Ref[]` | 是 | — |

**响应约定**

成功 HTTP `202`，`data: OfficeDelivery`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 原发送意图、目标核验及摘要披露；

Location=/internal/v1/office/deliveries/{delivery_id}；

不保证送达。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/office/deliveries
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-64
Content-Type: application/json
Idempotency-Key: demo-64

{"notification_id":"notification_id_01","connection_ref":"connection_ref_01","conversation_ref":"conversation_ref_01","summary":"评审示例说明","artifact_refs":[]}

HTTP 202
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-64
Location: /internal/v1/office/deliveries/delivery_id_01

{"code":0,"message":"success","data":{"delivery_id":"delivery_id_01","notification_id":"notification_id_01","status":"ACCEPTED","provider_ref":null}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/office/deliveries
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-64
Content-Type: application/json
Idempotency-Key: demo-64

{"notification_id":"notification_id_01","connection_ref":"connection_ref_01","conversation_ref":"conversation_ref_01","summary":"评审示例说明","artifact_refs":[]}

HTTP 202
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-64
Location: /internal/v1/office/deliveries/delivery_id_01

{"code":0,"message":"success","data":{"delivery_id":"delivery_id_01","notification_id":"notification_id_01","status":"ACCEPTED","provider_ref":null}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `GET /internal/v1/office/deliveries/{delivery_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/office/deliveries/{delivery_id}`
- 调用方：原通知模块/获准运维。**行为：** 按原提供方回执，unknown 保持；禁止读聊天原文。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `delivery_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: OfficeDelivery`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/office/deliveries/delivery_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-65

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-65

{"code":0,"message":"success","data":{"delivery_id":"delivery_id_01","notification_id":"notification_id_01","status":"ACCEPTED","provider_ref":null}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/office/deliveries/delivery_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-65

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-65

{"code":0,"message":"success","data":{"delivery_id":"delivery_id_01","notification_id":"notification_id_01","status":"ACCEPTED","provider_ref":null}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

## 4. 领域专用规则

每次业务读写均重新校验当前权限与原对象/版本；可见性和修改资格分开，不跨域直接修改。

原生回调先由集成可信入口验签、校验时间/重放及连接归属；event-receipts 仅接纳验证结果。发送按通知、连接和会话绑定稳定意图，逐目标再验权；未知按原 delivery_id 查证，不另创建发送。群绑定本身不授予该群源内容或发送权限。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `ConversationCheck` | `connection_ref:id,conversation_ref:id,action:READ&#124;BIND&#124;SEND,allowed:bool,checked_at:time` |
| `OfficeEventReceipt` | `event_id:id,status:ACCEPTED,receipt_ref:id` |
| `OfficeDelivery` | `delivery_id:id,notification_id:id,status:ACCEPTED&#124;SENDING&#124;DELIVERED&#124;FAILED&#124;UNKNOWN,provider_ref:id&#124;null` |

### 现行公开 Schema 投影（不创造第二套字段）

#### `ChatBinding`

统一办公适配层确认的稳定群引用。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `project_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `conversation_ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `provider` | `string` | 是 | minLength=1；maxLength=256 |

#### `ChatBindingList`

授权列表；无下一页为null，空items为[]。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `items` | `ChatBinding[]` | 是 | maxItems=100 |
| `next_cursor` | `anyOf(string, null)` | 是 | — |

#### `Ref`

不可变版本引用；由权威源校验，不能只按名称关联。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `version_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |


## 6. 冻结与验收

逐操作以固定报文验证正常、缺字段、当前撤权、跨租户/环境、冲突、依赖故障与未知恢复；核验请求头、状态/Location、Schema、权限和拒绝。未完成正式动作/受众登记、源权威接线、数据库事务、独立 OpenAPI 机器校验及真实联调前禁止启用。本服务 `GET /internal/v1/diagnostic-links` 仅查自身获准事实，复用公共约定；不形成新的综合诊断代理。
