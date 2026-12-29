# 大树通知模块 API 接口详细设计 V1.0（评审稿）

> **延期建设、暂缓评审（2026-12-25）：** 本模块不纳入当前实施和验收，以下仅为后续候选范围。 仅按企业微信实际授权启用办公及通知、必要业务连接能力。Gitee 连接、工程证据、回调延期，既有 GIT/GATEWAY 类型及契约保留。微信个人登录归 Identity，其认证链路不得依赖集成服务；其他微信业务及其他第三方暂不建设。不新增或冻结 API。

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 企业集成 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树企业集成服务 API 接口详细设计 V1.0（评审稿）.md>)为准。

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../../01-现行技术方案/模块附件/企业集成/大树通知模块技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 企业集成 `dashu-integration` 的通知模块。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。



## 2. 现有公开接口消费契约

### `POST /internal/v1/tasks/{task_id}/notifications` · notifyTask

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/notifications`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `chat_binding_id` | Body | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `summary` | Body | `string` | 是 | minLength=1；maxLength=4096 |
| `artifact_refs` | Body | `Ref[]` | 是 | maxItems=100 |

```json
{
  "chat_binding_id": "chat_binding_001",
  "summary": "示例说明",
  "artifact_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ]
}
```

**响应约定**

成功 HTTP `201`，`data: Notification`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `Location`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/tasks/{task_id}/notifications`；

私有同形路径为目标候选，未部署。

动作 `task.notify`；

BFF 受信身份及当前员工委托。

持久发送记录，不保证送达；只发已授权摘要和链接，真实回执由办公适配层确认。 办公适配域发送前校验受众、摘要和引用授权。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "task_id": "task_001",
    "status": "PENDING",
    "receipt_ref": null
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `201`；响应体见本接口定义。

```http
POST /internal/v1/tasks/task_id_demo_001/notifications HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "chat_binding_id": "chat_binding_001",
  "summary": "示例说明",
  "artifact_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ]
}
```

### `GET /internal/v1/tasks/{task_id}/notifications/{notification_id}` · getNotification

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/notifications/{notification_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `notification_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**响应约定**

成功 HTTP `200`，`data: Notification`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/tasks/{task_id}/notifications/{notification_id}`；

私有同形路径为目标候选，未部署。

动作 `task.notification.read`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "notification_id_001",
    "task_id": "task_001",
    "status": "PENDING",
    "receipt_ref": null
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/tasks/task_id_demo_001/notifications/notification_id_demo_001 HTTP/1.1
Host: example.invalid
```

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/notification-intents`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/notification-intents`
- 调用方：任务/审批/发布受信事件源。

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
| `source_event_id` | Body | `id` | 是 | — |
| `event_kind` | Body | `short` | 是 | — |
| `object_ref` | Body | `id` | 是 | — |
| `recipient_refs` | Body | `id[]` | 是 | — |
| `template_ref` | Body | `Ref` | 是 | — |
| `artifact_refs` | Body | `Ref[]` | 是 | — |
| `summary` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `202`，`data: NotificationReceipt`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 源事件去重；

受控模板与真实收件范围；

Location=/internal/v1/notification-intents/{notification_id}；

不保证送达。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/notification-intents
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-43
Content-Type: application/json
Idempotency-Key: demo-43

{"source_event_id":"source_event_id_01","event_kind":"TASK_COMPLETED","object_ref":"object_ref_01","recipient_refs":["recipient_ref_01"],"template_ref":{"id":"template_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"artifact_refs":[],"summary":"评审示例说明"}

HTTP 202
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-43
Location: /internal/v1/notification-intents/notification_id_01

{"code":0,"message":"success","data":{"notification_id":"notification_id_01","status":"ACCEPTED"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/notification-intents
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-43
Content-Type: application/json
Idempotency-Key: demo-43

{"source_event_id":"source_event_id_01","event_kind":"TASK_COMPLETED","object_ref":"object_ref_01","recipient_refs":["recipient_ref_01"],"template_ref":{"id":"template_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"artifact_refs":[],"summary":"评审示例说明"}

HTTP 202
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-43
Location: /internal/v1/notification-intents/notification_id_01

{"code":0,"message":"success","data":{"notification_id":"notification_id_01","status":"ACCEPTED"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `GET /internal/v1/notification-intents/{notification_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/notification-intents/{notification_id}`
- 调用方：源服务/获准员工 BFF。**行为：** 只读权威回执，不返回厂商密钥/原正文。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `notification_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: DeliveryState`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/notification-intents/notification_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-44

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-44

{"code":0,"message":"success","data":{"notification_id":"notification_id_01","status":"ACCEPTED","receipt_ref":null,"updated_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/notification-intents/notification_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-44

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-44

{"code":0,"message":"success","data":{"notification_id":"notification_id_01","status":"ACCEPTED","receipt_ref":null,"updated_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `POST /internal/v1/notification-intents/{notification_id}/reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/notification-intents/{notification_id}/reconciliations`
- 调用方：获准运维/内部通知模块。**行为：** 仅原发送标识查证，UNKNOWN 禁盲重发。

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
| `notification_id` | Path | `id` | 是 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: DeliveryState`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/notification-intents/notification_id_01/reconciliations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-45
Content-Type: application/json
Idempotency-Key: demo-45

{"reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-45

{"code":0,"message":"success","data":{"notification_id":"notification_id_01","status":"ACCEPTED","receipt_ref":null,"updated_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/notification-intents/notification_id_01/reconciliations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-45
Content-Type: application/json
Idempotency-Key: demo-45

{"reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-45

{"code":0,"message":"success","data":{"notification_id":"notification_id_01","status":"ACCEPTED","receipt_ref":null,"updated_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `GET /internal/v1/notification-preferences`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/notification-preferences`
- 调用方：BFF 代本人。**行为：** ETag；仅本人；安全强制告警不允许关闭。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**响应约定**

成功 HTTP `200`，`data: NotificationPreference`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

| 位置 | 字段 | 类型/取值 | 必填 |
| --- | --- | --- | --- |
| — | 无 Path / Query / Body 参数 | — | — |

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/notification-preferences
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-46

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-46
ETag: "rev-2"

{"code":0,"message":"success","data":{"channels":["DESKTOP"],"muted_event_kinds":[],"quiet_hours":null,"revision":"revision_01"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/notification-preferences
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-46

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-46
ETag: "rev-2"

{"code":0,"message":"success","data":{"channels":["DESKTOP"],"muted_event_kinds":[],"quiet_hours":null,"revision":"revision_01"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.5 `PATCH /internal/v1/notification-preferences`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/notification-preferences`
- 调用方：BFF 代本人。**行为：** If-Match 必填；全量偏好替换，不改变授权或强制告警。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Idempotency-Key` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `If-Match` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：`Idempotency-Key` 必填；JSON 请求体；`If-Match` 必填（按行为约束）。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `channels` | Body | `short[]` | 是 | — |
| `muted_event_kinds` | Body | `short[]` | 是 | — |
| `quiet_hours` | Body | `QuietHours` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: NotificationPreference`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
PATCH /internal/v1/notification-preferences
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-47
Content-Type: application/json
Idempotency-Key: demo-47
If-Match: "rev-1"

{"channels":["DESKTOP"],"muted_event_kinds":[]}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-47
ETag: "rev-2"

{"code":0,"message":"success","data":{"channels":["DESKTOP"],"muted_event_kinds":[],"quiet_hours":null,"revision":"revision_01"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
PATCH /internal/v1/notification-preferences
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-47
Content-Type: application/json
Idempotency-Key: demo-47
If-Match: "rev-1"

{"channels":["DESKTOP"],"muted_event_kinds":[]}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-47
ETag: "rev-2"

{"code":0,"message":"success","data":{"channels":["DESKTOP"],"muted_event_kinds":[],"quiet_hours":null,"revision":"revision_01"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

## 4. 领域专用规则

每次业务读写均重新校验当前权限与原对象/版本；可见性和修改资格分开，不跨域直接修改。

quiet_hours 省略表示清空；用户偏好不覆盖强制安全通知。通知 ID 对应业务通知意图，多个收件人分别保存发送与回执；总体 DELIVERED 仅在全部应发送目标确认送达时成立；部分失败或未知记录原目标，不向已成功目标重发。办公适配须按原通知+收件目标稳定发送标识查证。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `NotificationReceipt` | `notification_id:id,status:ACCEPTED` |
| `DeliveryState` | `notification_id:id,status:ACCEPTED&#124;SENDING&#124;DELIVERED&#124;FAILED&#124;UNKNOWN&#124;BLOCKED,receipt_ref:id&#124;null,updated_at:time` |
| `NotificationPreference` | `channels:short[],muted_event_kinds:short[],quiet_hours:QuietHours&#124;null,revision:id` |
| `QuietHours` | `start_local:short,end_local:short,timezone:short` |

### 现行公开 Schema 投影（不创造第二套字段）

#### `Notification`

消息派发回执不决定任务状态。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `task_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `status` | `PENDING&#124;DELIVERED&#124;RECONCILING&#124;FAILED` | 是 | — |
| `receipt_ref` | `anyOf(string, null)` | 是 | — |

#### `Ref`

不可变版本引用；由权威源校验，不能只按名称关联。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `version_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |


## 6. 冻结与验收

逐操作以固定报文验证正常、缺字段、当前撤权、跨租户/环境、冲突、依赖故障与未知恢复；核验请求头、状态/Location、Schema、权限和拒绝。未完成正式动作/受众登记、源权威接线、数据库事务、独立 OpenAPI 机器校验及真实联调前禁止启用。本服务 `GET /internal/v1/diagnostic-links` 仅查自身获准事实，复用公共约定；不形成新的综合诊断代理。
