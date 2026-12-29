# 大树统一权限服务 API 接口详细设计 V1.0（评审稿）

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../01-现行技术方案/企业复用与网关扩展/大树统一权限服务技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 优先复用企业权限权威；缺口另评。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。



## 2. 现有公开接口消费契约

### `GET /internal/v1/roles` · listRoles

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/roles`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `cursor` | Query | `string` | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | `integer` | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

成功 HTTP `200`，`data: RoleList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/roles`；私有同形路径为目标候选，未部署。动作 `role.list`；BFF 受信身份及当前员工委托。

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
        "name": "示例名称",
        "actions": [
          "actions_001"
        ]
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
GET /internal/v1/roles HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/roles` · createRole

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/roles`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `name` | Body | `string` | 是 | minLength=1；maxLength=256 |
| `actions` | Body | `string[]` | 是 | maxItems=100 |

```json
{
  "name": "示例名称",
  "actions": [
    "actions_001"
  ]
}
```

**响应约定**

成功 HTTP `201`，`data: Role`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `Location`, `ETag`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/roles`；私有同形路径为目标候选，未部署。动作 `role.create`；BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "name": "示例名称",
    "actions": [
      "actions_001"
    ]
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `201`；响应体见本接口定义。

```http
POST /internal/v1/roles HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "name": "示例名称",
  "actions": [
    "actions_001"
  ]
}
```

### `GET /internal/v1/roles/{role_id}` · getRole

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/roles/{role_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `role_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**响应约定**

成功 HTTP `200`，`data: Role`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `ETag`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/roles/{role_id}`；

私有同形路径为目标候选，未部署。

动作 `role.read`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "role_id_001",
    "name": "示例名称",
    "actions": [
      "actions_001"
    ]
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/roles/role_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `PATCH /internal/v1/roles/{role_id}` · editRole

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/roles/{role_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |
| `If-Match` | `string` | 是 | pattern=^"[^"\r\n]+"$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `role_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `name` | Body | `string` | 否 | minLength=1；maxLength=256 |
| `actions` | Body | `string[]` | 否 | maxItems=100 |

```json
{
  "name": "新角色名称"
}
```

**响应约定**

成功 HTTP `200`，`data: Role`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `ETag`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `412`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `PATCH /api/v2/roles/{role_id}`；

私有同形路径为目标候选，未部署。

动作 `role.edit`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "role_id_001",
    "name": "示例名称",
    "actions": [
      "actions_001"
    ]
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
PATCH /internal/v1/roles/role_id_demo_001 HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "name": "新角色名称"
}
```

### `GET /internal/v1/role-bindings` · listRoleBindings

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/role-bindings`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `role_id` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_ref` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_kind` | Query | `EMPLOYEE&#124;ORGANIZATION` | 否 | — |
| `cursor` | Query | `string` | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | `integer` | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

成功 HTTP `200`，`data: RoleBindingList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/role-bindings`；

私有同形路径为目标候选，未部署。

动作 `role.binding.list`；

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
        "role_id": "role_001",
        "subject_ref": "subject_ref_001",
        "scope": {},
        "expires_at": "2026-12-19T12:00:00Z",
        "status": "ACTIVE"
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
GET /internal/v1/role-bindings HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/role-bindings` · createRoleBinding

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/role-bindings`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `role_id` | Body | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_ref` | Body | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_kind` | Body | `EMPLOYEE&#124;ORGANIZATION` | 否 | — |
| `scope` | Body | `Scope` | 是 | — |
| `expires_at` | Body | `string(date-time)` | 是 | — |
| `reason` | Body | `string` | 是 | minLength=1；maxLength=4096 |

```json
{
  "role_id": "role_001",
  "subject_ref": "subject_ref_001",
  "scope": {},
  "expires_at": "2026-12-19T12:00:00Z",
  "reason": "示例说明"
}
```

**响应约定**

成功 HTTP `201`，`data: RoleBinding`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `Location`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/role-bindings`；

私有同形路径为目标候选，未部署。

动作 `role.binding.create`；

BFF 受信身份及当前员工委托。

省略 subject_kind 按兼容的 EMPLOYEE 请求处理；ORGANIZATION 须校验权威组织引用及操作者对该范围的管理权限。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "role_id": "role_001",
    "subject_ref": "subject_ref_001",
    "scope": {},
    "expires_at": "2026-12-19T12:00:00Z",
    "status": "ACTIVE"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `201`；响应体见本接口定义。

```http
POST /internal/v1/role-bindings HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "role_id": "role_001",
  "subject_ref": "subject_ref_001",
  "scope": {},
  "expires_at": "2026-12-19T12:00:00Z",
  "reason": "示例说明"
}
```

### `GET /internal/v1/role-bindings/{role_binding_id}` · getRoleBinding

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/role-bindings/{role_binding_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `role_binding_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**响应约定**

成功 HTTP `200`，`data: RoleBinding`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `ETag`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/role-bindings/{role_binding_id}`；

私有同形路径为目标候选，未部署。

动作 `role.binding.read`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "role_binding_id_001",
    "role_id": "role_001",
    "subject_ref": "subject_ref_001",
    "scope": {},
    "expires_at": "2026-12-19T12:00:00Z",
    "status": "ACTIVE"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/role-bindings/role_binding_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/role-bindings/{role_binding_id}/revocations` · revokeRoleBinding

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/role-bindings/{role_binding_id}/revocations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |
| `If-Match` | `string` | 是 | pattern=^"[^"\r\n]+"$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `role_binding_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `reason` | Body | `string` | 是 | minLength=1；maxLength=4096 |

```json
{
  "reason": "示例说明"
}
```

**响应约定**

成功 HTTP `200`，`data: RoleBinding`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `412`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/role-bindings/{role_binding_id}/revocations`；

私有同形路径为目标候选，未部署。

动作 `role.binding.revoke`；

BFF 受信身份及当前员工委托。

同事务持久撤销原角色绑定、推进权限版本并登记审计意图后，200 只回原路径对象的 `REVOKED`，使旧目录/委托不得继续支持受影响的新准入。未知只按原命令查证，已受理原键不得再次推进版本，撤权不代表在途停止。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "role_binding_id_001",
    "role_id": "role_001",
    "subject_ref": "subject_ref_001",
    "scope": {},
    "expires_at": "2026-12-19T12:00:00Z",
    "status": "REVOKED"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/role-bindings/role_binding_id_001/revocations HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "reason": "示例说明"
}
```

### `GET /internal/v1/grants` · listGrants

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/grants`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resource_id` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_ref` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_kind` | Query | `EMPLOYEE&#124;ORGANIZATION` | 否 | — |
| `status` | Query | `ACTIVE&#124;REVOKED&#124;EXPIRED` | 否 | — |
| `cursor` | Query | `string` | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | `integer` | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

成功 HTTP `200`，`data: GrantList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/grants`；私有同形路径为目标候选，未部署。动作 `grant.list`；BFF 受信身份及当前员工委托。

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
        "subject_ref": "subject_ref_001",
        "resource_id": "resource_001",
        "resource_version_id": null,
        "action": "action_001",
        "tool_key": null,
        "scope": {},
        "approval_id": "approval_001",
        "expires_at": "2026-12-19T12:00:00Z",
        "status": "ACTIVE"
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
GET /internal/v1/grants HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/access-requests` · requestAccess

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/access-requests`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `subject_ref` | Body | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_kind` | Body | `EMPLOYEE&#124;ORGANIZATION` | 否 | — |
| `resource_id` | Body | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `resource_version_id` | Body | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `scope` | Body | `Scope` | 是 | — |
| `action` | Body | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `tool_key` | Body | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `expires_at` | Body | `string(date-time)` | 是 | — |
| `reason` | Body | `string` | 是 | minLength=1；maxLength=4096 |

```json
{
  "subject_ref": "subject_ref_001",
  "resource_id": "resource_001",
  "scope": {},
  "action": "action_001",
  "expires_at": "2026-12-19T12:00:00Z",
  "reason": "示例说明"
}
```

**响应约定**

成功 HTTP `201`，`data: Approval`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `Location`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/access-requests`；

私有同形路径为目标候选，未部署。

动作 `grant.request`；

BFF 受信身份及当前员工委托。

subject_ref 为授权对象而非可信操作者；

不传 subject_kind 按兼容的 EMPLOYEE 请求处理。

ORGANIZATION 须使用同租户权威组织 ID，代表组织申请须独立授权，类型与引用都绑定审批摘要。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "object_id": "object_001",
    "object_version": "object_version_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "action": "action_001",
    "status": "PENDING",
    "expires_at": "2026-12-19T12:00:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ]
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `201`；响应体见本接口定义。

```http
POST /internal/v1/access-requests HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "subject_ref": "subject_ref_001",
  "resource_id": "resource_001",
  "scope": {},
  "action": "action_001",
  "expires_at": "2026-12-19T12:00:00Z",
  "reason": "示例说明"
}
```

### `POST /internal/v1/access-requests/{approval_id}/fulfillments` · fulfillAccess

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/access-requests/{approval_id}/fulfillments`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `input_digest` | Body | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |

```json
{
  "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

**响应约定**

成功 HTTP `200`，`data: Grant`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/access-requests/{approval_id}/fulfillments`；

私有同形路径为目标候选，未部署。

动作 `grant.fulfill`；

BFF 受信身份及当前员工委托。

权限域按稳定消费 ID 占用一次批准，只有原批准关联的唯一 Grant 已持久提交才返回 200，`data.approval_id` 等于原路径审批 ID，`data.id` 为独立授权 ID。获准原键同参返回原办理回执，不另授新授权；即使原授权已经撤销或到期也不重新生效，原状态不证明当前有效。当前授权独立从权限域读取，运行入口逐次验权。办理未知按原键恢复，不能再次消费批准。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "grant_id_001",
    "subject_ref": "subject_ref_001",
    "resource_id": "resource_001",
    "resource_version_id": null,
    "action": "action_001",
    "tool_key": null,
    "scope": {},
    "approval_id": "approval_001",
    "expires_at": "2026-12-19T12:00:00Z",
    "status": "ACTIVE"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/access-requests/approval_001/fulfillments HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

### `POST /internal/v1/grants/{grant_id}/revocations` · revokeGrant

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/grants/{grant_id}/revocations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `grant_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `reason` | Body | `string` | 是 | minLength=1；maxLength=4096 |

```json
{
  "reason": "示例说明"
}
```

**响应约定**

成功 HTTP `200`，`data: Grant`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/grants/{grant_id}/revocations`；

私有同形路径为目标候选，未部署。

动作 `grant.revoke`；

BFF 受信身份及当前员工委托。

同事务持久撤销指定 Grant、推进权限版本并登记审计意图后，200 只回原路径对象的 `REVOKED`。网关无法确认当前版本时拒绝受影响的新准入。未知只按原命令查证，重复恢复不改变权限版本；该回执不表示在途执行已停止。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "grant_id_001",
    "subject_ref": "subject_ref_001",
    "resource_id": "resource_001",
    "resource_version_id": null,
    "action": "action_001",
    "tool_key": null,
    "scope": {},
    "approval_id": "approval_001",
    "expires_at": "2026-12-19T12:00:00Z",
    "status": "REVOKED"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/grants/grant_id_001/revocations HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "reason": "示例说明"
}
```

## 2A. 直接送审与自动授权办理（新增联合评审候选）

依据总体方案 V3.5 图 2 前的精简目标；不改变现行公开 API 请求或成功响应。直接路径仅用于本人单资源单动作，明确作用域、资源版本（适用时）、工具动作（适用时）及有效期，且服务端策略明确允许、无需补材料。主体来自可信身份；缺省范围不视为通配。策略规则不由客户端指定。

| 方法及路径 | 候选约定 |
|---|---|
| `POST /internal/v1/access-request-previews` | 只读、无副作用；复用 `requestAccess` 输入 Schema。返回 `route=DIRECT/WORKFLOW`、`policy_version_ref`、`input_digest`、`preview_digest`、`expires_at`（UTC）；预览摘要绑定租户、可信申请人、规范化输入、路径、策略版本及绝对截止，由权限域持有短期可查证记录；仅在申请资格有效时给出路径；拒绝或依赖不可用返回错误，不推荐绕行。公开对应候选 `POST /api/v2/access-request-previews`，待独立冻结。 |
| 既有 `POST /internal/v1/access-requests` | 沿用 `201 + Approval`；首次提交实时重验直接路径资格，若必须改走工作流，候选返回 `409/409001`（现有状态冲突语义），不建审批；客户端重新预览，明确确认后才走原工作流。若原键已受理，重新鉴权后返回原审批，不因政策变化创建第二笔；未知不得切换路径。候选直送入口必须携带 `X-Access-Preview-Digest`（`sha256:[a-f0-9]{64}`），BFF 透传给权限域；首次提交校验原预览、当前策略及原输入完全一致且未过期，变化返回状态冲突。已受理重放以原键及原摘要查证，不因预览过期重建。旧流程的既有调用方式不变；新增确认头及适用入口的区分待冻结，未冻结前不启用直送入口。 |
| 既有 `POST /internal/v1/access-requests/{approval_id}/fulfillments` | 人工入口保持 `input_digest` 和 `200 + Grant`；自动主体调用同一领域办理能力，不以员工身份伪造 HTTP 请求。按租户、资源授权用途、审批 ID 唯一绑定 `fulfillment_id`、`consumption_id` 和摘要；人工与自动共用围栏，已提交回原授权，不重新消费。不允许客户端声明自动模式。 |
| `GET /internal/v1/access-requests/{approval_id}/fulfillments` | 候选原办理回执，按审批 ID 唯一读取；BFF 对应公开候选 `GET /api/v2/access-requests/{approval_id}/fulfillments`。只读、重新验权、无副作用；不可见及依赖故障不推导未办理。 |

回执候选必填字段：`approval_id:id`、`input_digest:digest`、`fulfillment_id:id|null`、`consumption_status:NOT_CONSUMED/CONSUMED/UNKNOWN`、`application_status:NOT_STARTED/UNKNOWN/NOT_APPLIED/APPLIED`、`grant_ref:id|null`、`reason_code:integer|null`。采用与计量 §3.12.1 相同的五种状态组合及证据门槛；只有 APPLIED 具有原授权引用，只有确定 NOT_APPLIED 具有已登记原因码。NOT_STARTED 须确证从未登记及消费，ID 为空；其余组合须关联原办理 ID（无法有权确认则返回读取错误）。原授权已撤销不改写历史办理，但读取仍按当前权限裁决；授权当前状态另查，不从回执推断准入。

**错误与恢复候选：** 参数非法 `400/400003`；明确无权 `403`（按原登记错误码）；同键异参 `409/409002`；首次路径/批准/当前状态冲突 `409/409001`；审批或权限依赖不可用沿用原适用 `503` 映射。未知不得以换键、切换工作流或人工代办消除。候选原因码、预览绑定和服务主体权限待联合登记，不提前定义新的错误码。

**候选报文示例（合成标识，不是实时数据）：** 原流程先人工送审并办理；精简后仍提交原申请，但新增只读预览回执及确认头，审批成功报文不变。预览回执示意：

```json
{"code":0,"message":"success","data":{"route":"DIRECT","policy_version_ref":"policy_v1","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","preview_digest":"sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","expires_at":"2026-12-26T03:10:00Z"}}
```

原 `POST /api/v2/access-requests` 请求体保持不变；新的直送候选额外携带 `X-Access-Preview-Digest: sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb` 和原独立幂等键。只读查询原办理取代用户重复发起办理，消费确认但应用未确认的回执示意（既有 APPROVED 不表示此处 APPLIED）：

```json
{"code":0,"message":"success","data":{"approval_id":"approval_01","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","fulfillment_id":"fulfillment_01","consumption_status":"CONSUMED","application_status":"UNKNOWN","grant_ref":null,"reason_code":null}}
```

**联调前置检查（与计量、审批共同执行）：**

- [ ] 本人单资源单动作、明确范围及有效期的申请只创建一个审批对象，不产生 Engine 运行；复杂申请维持原工作流。
- [ ] 代理申请、范围不明、策略拒绝或依赖故障不得走直送；预览只读，过期和输入/策略变化拒绝首次提交。
- [ ] 直接申请受理丢回执，原键恢复仅一笔审批；已受理重放不因预览过期而另建审批；同键异参拒绝。
- [ ] 重复、乱序、迟到批准通知与定时扫描只唤醒同一办理，撤回或批准失效不启动新副作用。
- [ ] 人工与自动使用不同 HTTP 键并发仍只消费一次、应用一次；自动候选不开放未经授权的服务身份。
- [ ] 消费响应丢失、应用前进程重启、应用后响应丢失分别查原证据，不换键、不重复消费。
- [ ] 授权有效期或资源资格变化、计量配置冲突及降额低于实耗加持有额时不覆盖历史；应用回执与当前状态独立。
- [ ] 预览、审批材料、回执按当前权限分别鉴权；越权/不可见/依赖故障不返回伪造的 NOT_STARTED。
- [ ] 旧严格消费者仍仅接收正式 Schema；新增路径和确认头未冻结关闭；首期 B2 的真实 Engine 材料生成照常验收。

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/authorization/check`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/authorization/check`
- 调用方：Definition/资源/任务/审批/发布/网关等登记服务。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：JSON、独立受众；只读 POST 不传幂等键。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `subject_ref` | Body | `id` | 是 | — |
| `object_kind` | Body | `short` | 是 | — |
| `object_ref` | Body | `id` | 是 | — |
| `object_version` | Body | `id` | 否 | — |
| `action` | Body | `short` | 是 | — |
| `scope` | Body | `Scope` | 是 | — |
| `tool_key` | Body | `short` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: AuthorizationDecision`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

Web 管理台候选接入见[Web API 补充协议](<../../03-客户端消费说明/大树企业 Web 管理台 API 补充协议 V1.0（评审稿）.md>) §2.2、§2.4、§3.1；

登记控制面为对应管理动作的受限调用方，使用管理委托。

`ADMIN_CONSOLE`/`admin.access` 单独准入，不授对象权限；

M0 无业务路由开放时，`ALLOW` 足以供控制面返回员工 ID 和空页面列表；

`policy_revision` 只供服务端使用，不对浏览器返回。

`admin.access` 是被检查的动作，不是委托签发用途；

该受限查询使用 `authorization.check` 委托。

§3.2 的能力投影不替代在线决策；

有业务路由开放时必须与准入判定的策略版本一致。

权限域在验真后、作出授权决策前，按补充协议 §2.4 将回执 `caller_service_id` 与本次业务入站的可信 BFF 身份精确比较，不接受自报身份。

组织与成员关系以目录权威为准，权限域不维护第二套组织数据。

此接入未启用。

**行为：** 只读 POST；

员工和权限委托来自可信身份；

subject_ref 只交叉核对或经管理者专用受限判权，不能自报；

明确 ALLOW/DENY；

不确定 503002。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/authorization/check
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-27
Content-Type: application/json

{"subject_ref":"subject_ref_01","object_kind":"RESOURCE","object_ref":"object_ref_01","action":"resource.read","scope":{"project_ref":"project_01"}}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-27

{"code":0,"message":"success","data":{"decision":"ALLOW","policy_revision":"policy_revision_01","checked_at":"2027-01-01T09:00:00Z","subject_ref":"subject_ref_01","object_ref":"object_ref_01","action":"resource.read"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/authorization/check
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-27
Content-Type: application/json

{"subject_ref":"subject_ref_01","object_kind":"RESOURCE","object_ref":"object_ref_01","action":"resource.read","scope":{"project_ref":"project_01"}}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-27

{"code":0,"message":"success","data":{"decision":"ALLOW","policy_revision":"policy_revision_01","checked_at":"2027-01-01T09:00:00Z","subject_ref":"subject_ref_01","object_ref":"object_ref_01","action":"resource.read"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `POST /internal/v1/authorization/capability-projections`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/authorization/capability-projections`
- 调用方：BFF 代当前员工。**行为：** 只读 POST；仅界面动作投影，空数组只在权威确认无能力时返回。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：JSON、独立受众；只读 POST 不传幂等键。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `scope` | Body | `Scope` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: CapabilityProjection`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/authorization/capability-projections
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-28
Content-Type: application/json

{"scope":{"project_ref":"project_01"}}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-28

{"code":0,"message":"success","data":{"capabilities":[],"policy_revision":"policy_revision_01"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/authorization/capability-projections
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-28
Content-Type: application/json

{"scope":{"project_ref":"project_01"}}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-28

{"code":0,"message":"success","data":{"capabilities":[],"policy_revision":"policy_revision_01"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `GET /internal/v1/authorization/policy-revisions/{revision_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/authorization/policy-revisions/{revision_id}`
- 调用方：Identity/受管运行权威。**行为：** 只读当前或明确失效状态；旧策略不可作为许可。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `revision_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: PolicyRevision`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/authorization/policy-revisions/revision_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-29

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-29

{"code":0,"message":"success","data":{"revision_id":"revision_id_01","current":true,"checked_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/authorization/policy-revisions/revision_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-29

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-29

{"code":0,"message":"success","data":{"revision_id":"revision_id_01","current":true,"checked_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `POST /internal/v1/authorization/subjects/{subject_ref}/revocations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/authorization/subjects/{subject_ref}/revocations`
- 调用方：Identity 受信撤权事件。**行为：** 核对权威成员停用/调岗事件；仅阻断受影响授权；不误撤独立个人权利。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Idempotency-Key` | 见原约定 | 是 | 按 §1 幂等约定。 |
| `authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `subject_ref` | Path | `id` | 是 | — |
| `source_event_id` | Body | `id` | 是 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: PolicyRevision`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/authorization/subjects/subject_ref_01/revocations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-30
Content-Type: application/json
Idempotency-Key: demo-30

{"source_event_id":"source_event_id_01","reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-30

{"code":0,"message":"success","data":{"revision_id":"revision_id_01","current":true,"checked_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/authorization/subjects/subject_ref_01/revocations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-30
Content-Type: application/json
Idempotency-Key: demo-30

{"source_event_id":"source_event_id_01","reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-30

{"code":0,"message":"success","data":{"revision_id":"revision_id_01","current":true,"checked_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

## 4. 工作流设计态权限增量（保留原已评审候选）

#### 5.0.2A 核验 DEBUG 对象读权限 · `POST /internal/v1/workflow-debug-authorizations`（内部候选，未发布）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-debug-authorizations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**响应约定**

成功 `200 data` 回显上述字段、`tenant_id,environment_ref,employee_id,policy_revision,checked_at,expires_at`。

**行为与补充说明**

仅供 Definition 在验证 任务中心原员工 DEBUG 委托后，向权限所有者查询确切版本的当前对象调试权限。

使用 Definition 专用 mTLS 证书及面向本操作的独立短期 Authorization 凭据；

凭据在线验证并绑定原员工、租户、环境、动作和确切工作流／版本，最长 30 秒且不得延长原委托。

无 Path、Query、幂等键或 `X-Task-Delegation`。

Body 固定 `action=DEBUG_VERSION_READ,workflow_id,version_id,definition_digest,manifest_digest`；

不得传自报员工、作用域、原 Identity DEBUG bearer 或派发引用。

策略所有者须在线检查真实对象权限；

返回前复核原凭据未撤销，检查时间必须对应本次请求，截止不得晚于凭据有效期限。

`403001` 统一拒绝，`503003` 为权威不可用或证据不完整；

响应均 `Cache-Control: no-store`。

本操作不授权任务创建、节点调用、发布或资源使用，不要求根任务，不能绕过 §5.0.2。

统一权限服务入口的首次验真、策略判定和返回前复验共享不超过 3 秒的请求预算，并服从更短的上游期限；

预算耗尽按权威不可用处理，不返回正向证据。

开放生产入口前须验证实际环境的凭据签发／撤销，确认对象权限所有者、精确对象和动作映射及策略修订来源，通过拒绝、撤权与故障验收；

不以隔离夹具或资源目录事实代替该权限。

ALLOW/DENY 均为已完成判定的 HTTP 200，权威不可用为 503002；

执行方只有 ALLOW 才能继续。

Scope 缺省属性不代表通配；

调岗事件只重算受影响组织关系，停用员工才阻断其全部受管访问。

策略修订不是可脱离当前主体使用的许可。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/workflow-debug-authorizations HTTP/1.1
Host: example.invalid
```

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `AuthorizationDecision` | `decision:ALLOW&#124;DENY,policy_revision:id,checked_at:time,subject_ref:id,object_ref:id,action:short` |
| `CapabilityProjection` | `capabilities:short[],policy_revision:id` |
| `PolicyRevision` | `revision_id:id,current:bool,checked_at:time` |

### 现行公开 Schema 投影（不创造第二套字段）

#### `Approval`

审批域统一投影；按可信动作及对象类型分流，不按ID前缀。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_version` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `input_digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |
| `action` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `status` | `PENDING&#124;APPROVED&#124;RETURNED&#124;WITHDRAWN&#124;EXPIRED` | 是 | — |
| `expires_at` | `string(date-time)` | 是 | — |
| `allowed_actions` | `string[]` | 是 | maxItems=100 |

#### `Grant`

实际授权由权限域拥有。新记录返回明确主体类型；不带类型的历史记录不得推定为组织授权。版本及工具限制不能扩大。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_kind` | `EMPLOYEE&#124;ORGANIZATION` | 否 | — |
| `resource_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `resource_version_id` | `anyOf(string, null)` | 是 | — |
| `action` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `tool_key` | `anyOf(string, null)` | 是 | — |
| `scope` | `Scope` | 是 | — |
| `approval_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `expires_at` | `string(date-time)` | 是 | — |
| `status` | `ACTIVE&#124;REVOKED&#124;EXPIRED` | 是 | — |

#### `GrantList`

授权列表；无下一页为null，空items为[]。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `items` | `Grant[]` | 是 | maxItems=100 |
| `next_cursor` | `anyOf(string, null)` | 是 | — |

#### `Role`

权限域角色动作清单，不能靠固定前端角色判权。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `name` | `string` | 是 | minLength=1；maxLength=256 |
| `actions` | `string[]` | 是 | maxItems=100 |

#### `RoleBinding`

角色绑定及有效期，权限域在线复核。组织绑定存组织引用，执行时验证当前成员关系，不展开成个人绑定。新记录返回明确主体类型。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `role_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_kind` | `EMPLOYEE&#124;ORGANIZATION` | 否 | — |
| `scope` | `Scope` | 是 | — |
| `expires_at` | `string(date-time)` | 是 | — |
| `status` | `ACTIVE&#124;REVOKED&#124;EXPIRED` | 是 | — |

#### `RoleBindingList`

授权列表；无下一页为null，空items为[]。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `items` | `RoleBinding[]` | 是 | maxItems=100 |
| `next_cursor` | `anyOf(string, null)` | 是 | — |

#### `RoleList`

授权列表；无下一页为null，空items为[]。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `items` | `Role[]` | 是 | maxItems=100 |
| `next_cursor` | `anyOf(string, null)` | 是 | — |

#### `Scope`

范围约束；缺省不得推导为通配，由权限策略拒绝或按明示范围核验。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `resource_id` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `project_ref` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `environment_ref` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `data_scope_ref` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |


## 6. 冻结与验收

逐操作以固定报文验证正常、缺字段、当前撤权、跨租户/环境、冲突、依赖故障与未知恢复；核验请求头、状态/Location、Schema、权限和拒绝。未完成正式动作/受众登记、源权威接线、数据库事务、独立 OpenAPI 机器校验及真实联调前禁止启用。本服务 `GET /internal/v1/diagnostic-links` 仅查自身获准事实，复用公共约定；不形成新的综合诊断代理。
