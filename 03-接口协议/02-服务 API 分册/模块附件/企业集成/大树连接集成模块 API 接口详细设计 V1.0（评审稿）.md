# 大树连接集成模块 API 接口详细设计 V1.0（评审稿）

> **延期建设、暂缓评审（2026-12-25）：** 本模块不纳入当前实施和验收，以下仅为后续候选范围。 仅按企业微信实际授权启用办公及通知、必要业务连接能力。Gitee 连接、工程证据、回调延期，既有 GIT/GATEWAY 类型及契约保留。微信个人登录归 Identity，其认证链路不得依赖集成服务；其他微信业务及其他第三方暂不建设。不新增或冻结 API。

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 企业集成 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树企业集成服务 API 接口详细设计 V1.0（评审稿）.md>)为准。

> 目标服务：`dashu-integration`。从原 V1.2 综合契约迁出；逻辑领域归属已定，接口冻结、部署及真实联调尚未完成。原节号保留，跨章引用按[公共约定与索引](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)定位。

**物理部署归属（收敛定案）：** 企业集成 `dashu-integration`。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

集成服务拥有连接元数据、受管连接检查及 Git 评审事实适配；读取资源引用时经对应服务接口，不持有版本、任务、执行授权或成果。`getReviewContext` 只读取 Git 可授权访问的仓库、MR、提交、评审及检查；无权访问、无法读取或提交变化时不得认定检查通过。大树不接 CI，也不承担流水线配置、绑定、触发、回调或运行查询。

**适用优先级：** 本文服务归属与文末收敛规则优先；原评审 OpenAPI 的可迁移通用字段、方法和路径用于收敛未完成的旧报文；新服务归属及废止分支以公共约定和本文为准。未收入 OpenAPI 的候选仍待冻结。公共 HTTP、错误、受众及迁移门禁见[公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)。

## 5. 通用连接与集成

### 类型与字段约定

`Connection`：`connection_id:id`、`kind:GIT|GATEWAY`（历史 `CI` 仅用于识别旧记录，不迁入目标配置、不执行检查）、`environment_ref:id`、`allowed_purposes:string[]`、`status:CONFIGURED|UNCONFIGURED`。回调路由位置、签名头和字段取决于获批的厂商接入契约；本期不定义面向任意厂商的公共回调或透传接口，未签约回调不开启，可通过受信源主动读回。

### 5.1 读允许公开的连接元数据：`GET /internal/v1/connections/{cid}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/connections/{cid}`
- 调用方：BFF／受控领域。**语义：** 读。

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
| cid | Path | id | 是／不可空 | 连接或知识引用标识，以路径资源为准；默认值或来源：无 |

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
| data.connection_id | id | 是／不可空 | 服务端返回 | 已配置连接的稳定标识 |
| data.kind | GIT\|GATEWAY | 是／不可空 | 服务端返回 | 对象类别 |
| data.environment_ref | id | 是／不可空 | 服务端返回 | 已纳管部署环境引用 |
| data.allowed_purposes | string[] | 是／不可空 | 服务端返回 | 被允许或本次检查的接入用途 |
| data.status | CONFIGURED\|UNCONFIGURED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |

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

{"code":0,"message":"success","data":{"connection_id":"connection_id_01","kind":"GIT","environment_ref":"environment_ref_01","allowed_purposes":[],"status":"CONFIGURED"}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

**行为与补充说明**

**行为：** 200 参见字段表，不含密钥。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/connections/cid_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**补充示例**

**请求**（无 Body）：

```http
GET /internal/v1/connections/cid_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

### 5.2 检查环境配置及实际连通性：`POST /internal/v1/connections/{cid}/checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/connections/{cid}/checks`
- 调用方：BFF＋集成维护人／领域。**语义：** 查询。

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
| cid | Path | id | 是／不可空 | 连接或知识引用标识，以路径资源为准；默认值或来源：无 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| environment_ref | Body | id | 是／不可空 | 已纳管部署环境引用；默认值或来源：无 |
| purpose | Body | string | 是／不可空 | 被允许或本次检查的接入用途；默认值或来源：无 |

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
| data.configuration_valid | boolean | 是／不可空 | 服务端返回 | 已登记配置是否满足检查条件 |
| data.reachable | boolean | 是／不可空 | 服务端返回 | 本次检查是否证实可达上游 |
| data.checked_at | time | 是／不可空 | 服务端返回 | 实际事件、创建、更新、检查、消费或记录时点，以字段名为准 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 502 | `502001` | 上游响应不符合约定 | 由适配器核对上游事实 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |
| 504 | `504001` | 上游响应超时 | 先查操作结果，不能断言未执行 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"configuration_valid":true,"reachable":true,"checked_at":"2026-12-19T12:00:00Z"}}
```

**典型错误响应**：

```http
HTTP/1.1 403 Forbidden
Content-Type: application/json
X-Request-ID: req-example

{"code":403001,"message":"当前主体无操作权限","data":null}
```

**行为与补充说明**

**行为：** 200 参见字段表。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/connections/cid_01/checks HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Content-Type: application/json

{"environment_ref":"environment_ref_01","purpose":"example"}
```

**补充示例**

**请求**：

```http
POST /internal/v1/connections/cid_01/checks HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Content-Type: application/json

{"environment_ref":"environment_ref_01","purpose":"example"}
```


## 消费者映射与收敛要求（原 §7）

**运行集成（P0）**：补连接列表/登记/PATCH、Git/CI 候选与评审证据、受控 WorkspaceLink，使用控制面 Connection/Check/ReviewContext/Pipeline/WorkspaceLink 目标字段。环境、provider 和端点身份不可原地变化；credential_ref 仅写不回，由受管密钥服务按用途和环境取用。连接检查不接任意 URL；代码/CI 不做数据镜像。运行启动、读回归独立大树工作流执行域，可信节点委托走 Identity/授权域（§5.0）；§5.3–5.5 的 Dify 草案不实施，用稳定任务尝试/锁版/物理调用 ID 关联，验证真实节点、工作负载、员工授权与回执。源端不可确认时拒绝签发、保持待核对；模型/MCP 流量不经控制面。


| 原模块 | 控制面 operationId | 外部方法/路径（省略 /api/v2） | 私有目标（省略 /internal/v1） | 对照原设计 |
|---|---|---|---|---|
| 运行集成 | `listConnections` | `GET /connections` | `GET /connections` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `createConnection` | `POST /connections` | `POST /connections` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `getConnection` | `GET /connections/{connection_id}` | `GET /connections/{connection_id}` | 原有语义，须收敛字段/门禁 |
| 运行集成 | `editConnection` | `PATCH /connections/{connection_id}` | `PATCH /connections/{connection_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `checkConnection` | `POST /connections/{connection_id}/checks` | `POST /connections/{connection_id}/checks` | 原有语义，须收敛字段/门禁 |
| 历史兼容 | `listPipelineCandidates` | `GET /delivery-bindings/{binding_id}/pipeline-candidates` | 不迁移 | 仅在历史协议保留，不装配目标下游；新增消费者不得接入 |
| 运行集成 | `getReviewContext` | `GET /resources/{resource_id}/review-context` | `GET /resources/{resource_id}/review-context` | 缺失或仅有实现辅助路由，补目标契约 |

## 机器可读详细契约与路由清单

现阶段复用迁移前工程中的相应完整 OpenAPI（请求/响应 Schema、头、错误与固定示例）；按下表拆迁服务入口，未改变线上协议。路径均以 `/internal/v1` 为前缀，原厂商废止路由不迁入目标。

| 评审 OpenAPI 文件（旧工程路径） | 方法与路径 |
|---|---|
| [openapi.integration-v1-review.yaml](<../../../../../dashu-ai-services/governance/dashu-governance/openapi.integration-v1-review.yaml>) | `GET /connections`<br/>`POST /connections`<br/>`GET /connections/{connection_id}`<br/>`PATCH /connections/{connection_id}`<br/>`POST /connections/{connection_id}/checks`<br/>`GET /delivery-bindings/{binding_id}/pipeline-candidates`<br/>`GET /resources/{resource_id}/review-context` |

`getWorkspaceLink` 为旧映射表残留，不在当前 68 项消费者基线中；不迁为目标接口，历史参考原 §7.2。

运维查证复用公共约定中的 `GET /internal/v1/diagnostic-links`，仅返回本域获准事实。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /internal/v1/connections`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/connections`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.integration-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`integrationBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `environment_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `provider` | Query | string | 否 | minLength=1；maxLength=256 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.integration-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.integration-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/connections HTTP/1.1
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
        "id": "connection_id_001",
        "environment_ref": "test",
        "provider": "CI",
        "endpoint": "https://ci.example.invalid/api",
        "purpose": "测试环境只读流水线与证据",
        "enabled": true
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/connections`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/connections`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.integration-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`integrationBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `environment_ref` | Body | string | 是 | minLength=1；maxLength=128 |
| `provider` | Body | string | 是 | minLength=1；maxLength=256 |
| `endpoint` | Body | string / uri | 是 | format=uri |
| `purpose` | Body | string | 是 | minLength=1；maxLength=256 |
| `credential_ref` | Body | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.integration-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.integration-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/connections HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "environment_ref": "test",
  "provider": "CI",
  "endpoint": "https://ci.example.invalid/api",
  "purpose": "测试环境只读流水线与证据",
  "credential_ref": "managed_credential_001"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/connections/connection_id_001
ETag: "rev-1"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "connection_id_001",
    "environment_ref": "test",
    "provider": "CI",
    "endpoint": "https://ci.example.invalid/api",
    "purpose": "测试环境只读流水线与证据",
    "enabled": true
  }
}
```

### `GET /internal/v1/connections/{connection_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/connections/{connection_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.integration-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`integrationBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.integration-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.integration-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/connections/ref_001 HTTP/1.1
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
    "id": "connection_id_001",
    "environment_ref": "test",
    "provider": "CI",
    "endpoint": "https://ci.example.invalid/api",
    "purpose": "测试环境只读流水线与证据",
    "enabled": true
  }
}
```

### `PATCH /internal/v1/connections/{connection_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/connections/{connection_id}`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.integration-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`integrationBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `purpose` | Body | string | 否 | minLength=1；maxLength=256 |
| `enabled` | Body | boolean | 否 | — |
| `credential_ref` | Body | string | 否 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.integration-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.integration-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PATCH /internal/v1/connections/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "enabled": false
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
    "id": "connection_id_001",
    "environment_ref": "test",
    "provider": "CI",
    "endpoint": "https://ci.example.invalid/api",
    "purpose": "测试环境只读流水线与证据",
    "enabled": false
  }
}
```

### `POST /internal/v1/connections/{connection_id}/checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/connections/{connection_id}/checks`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.integration-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`integrationBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Path | string | 是 | minLength=1；maxLength=128 |
| 请求体整体 | Body | object | 是 | 固定为 `{}`。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.integration-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.integration-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/connections/ref_001/checks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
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
    "status": "AVAILABLE",
    "checked_at": "2026-12-20T04:02:00Z",
    "code": 0
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}/pipeline-candidates`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/pipeline-candidates`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.integration-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`integrationBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `q` | Query | string | 否 | minLength=1；maxLength=256 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.integration-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.integration-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/ref_001/pipeline-candidates HTTP/1.1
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
        "id": "pipeline_ref_001",
        "name": "测试部署流水线",
        "available": true,
        "ambiguous": false
      },
      {
        "id": "pipeline_ref_002",
        "name": "同名候选",
        "available": false,
        "ambiguous": true
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/resources/{resource_id}/review-context`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/review-context`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.integration-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`integrationBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resource_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `commit_sha` | Query | string | 否 | 完整十六进制提交SHA（SHA-1或SHA-256，以获准源实际支持为准）；省略时按权威评审基准解析。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.integration-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.integration-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/resources/resource_id_001/review-context HTTP/1.1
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
    "resource_id": "resource_id_001",
    "evidence": [
      {
        "kind": "COMMIT",
        "ref": "commit_ffffffffffffffffffffffffffffffffffffffff",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "required_checks": [
      "review_required",
      "test_required"
    ],
    "as_of": "2026-12-20T04:02:00Z"
  }
}
```
