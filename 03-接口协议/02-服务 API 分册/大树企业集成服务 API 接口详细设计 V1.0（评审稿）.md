# 大树企业集成服务 API 接口详细设计 V1.0（评审稿）

> `dashu-integration` 是物理服务的统一 HTTP 契约主分册。原领域分册归入模块附件，在同一宿主下装配，字段及报文唯一正文保留在对应附件。原评审接口和新候选均不等于实际路由已上线。遵循[技术主方案](<../../01-现行技术方案/大树企业集成服务技术方案-暂停版-V1.0.md>)、[公共约定](<大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面协议](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。

> **延期建设、暂缓评审（2026-12-25）：** 企业集成服务不纳入当前优先级、实施、部署及验收；以下范围仅是后续需求确认后的候选边界。仅考虑企业微信业务集成。Gitee 相关查询、连接及回调整体延期；既有 `GIT` 类型、正式公开操作及私有候选映射保留，不作为本期实施验收项。`GATEWAY` 保留内部检查契约。微信个人登录归 Identity；其启动、身份认证、凭据签发及会话刷新不得依赖本服务。其他微信业务及其他厂商暂不建设。现有方法、路径、字段和枚举不因此改变。

## 1. 统一入口、鉴权与边界

地址按总体方案 §11.1 落在 `dashu-integration`；同宿主只有一个私有业务 HTTP 监听，不为每个模块配置独立地址。员工经 BFF，运行方凭窄工作负载受众；宿主受众与领域动作同时核验，租户、环境、主体来自可信身份。组内应用端口实际执行与外部 API 同一业务验证，不调用自己的 HTTP；不得跨模块访问仓储或跳过原幂等/条件写。

连接、办公适配、通知共宿主；原生回调验真独立受控入口。`getEnvironment` 登录前是 BFF 环境配置投影，不另造未登录私有身份接口。通知调用办公模块的发送端口，状态不替代任务/审批。

- 私有接口默认 `/internal/v1`，`GET /catalog` 等原生特殊入口按各自线规。成功/错误为平台三字段信封，真实 HTTP 状态、`X-Request-ID`、`Cache-Control: no-store`、401/405 和条件头遵循公共约定。201/202 的 `Location` 按具体契约指向持久创建的对象或已受理操作的权威查询入口；通知或连接回执不替代源业务状态。不能伪造 ID 或将 202 当执行成功。
- 写命令 `Idempotency-Key`、适用强 ETag、源字段、枚举及拒绝报文以详细附件为准；未知结果沿原键查证。同一宿主的 `GET /internal/v1/diagnostic-links?domain=...` 为单一诊断入口，按逻辑模块精确验权，不聚合扫库。

## 2. 宿主 API 清单

下表涵盖旧评审迁移操作、既有公开消费者私有投影和新增评审候选（按方法和路径去重）；候选通用诊断入口另按公共约定。原评审操作仍需确认实际身份、路由和持久权威；未收入机器可读 OpenAPI 的新操作和增量待冻结，不能当作生产注册。

| 所属模块 | 方法与目标路径 | 契约状态 | 现有操作标识（如有） |
|---|---|---|---|
| 连接集成 | `GET /internal/v1/connections` | 原评审迁移 | `listConnections` |
| 连接集成 | `POST /internal/v1/connections` | 原评审迁移 | `createConnection` |
| 连接集成 | `GET /internal/v1/connections/{connection_id}` | 原评审迁移 | `getConnection` |
| 连接集成 | `PATCH /internal/v1/connections/{connection_id}` | 原评审迁移 | `editConnection` |
| 连接集成 | `POST /internal/v1/connections/{connection_id}/checks` | 原评审迁移 | `checkConnection` |
| 连接集成 | `GET /internal/v1/resources/{resource_id}/review-context` | 原评审迁移；本期延期 | `getReviewContext` |
| 办公平台适配 | `POST /internal/v1/office/conversation-checks` | 新私有候选 | `—` |
| 办公平台适配 | `POST /internal/v1/office/event-receipts` | 新私有候选 | `—` |
| 办公平台适配 | `POST /internal/v1/office/deliveries` | 新私有候选 | `—` |
| 办公平台适配 | `GET /internal/v1/office/deliveries/{delivery_id}` | 新私有候选 | `—` |
| 通知 | `POST /internal/v1/notification-intents` | 新私有候选 | `—` |
| 通知 | `GET /internal/v1/notification-intents/{notification_id}` | 新私有候选 | `—` |
| 通知 | `POST /internal/v1/notification-intents/{notification_id}/reconciliations` | 新私有候选 | `—` |
| 通知 | `GET /internal/v1/notification-preferences` | 新私有候选 | `—` |
| 通知 | `PATCH /internal/v1/notification-preferences` | 新私有候选 | `—` |
| 办公平台适配 | `GET /internal/v1/projects/{project_id}/chat-bindings` | 公开投影候选 | `listChats` |
| 办公平台适配 | `POST /internal/v1/projects/{project_id}/chat-bindings` | 公开投影候选 | `bindChat` |
| 办公平台适配 | `GET /internal/v1/projects/{project_id}/chat-bindings/{chat_binding_id}` | 公开投影候选 | `getChatBinding` |
| 通知 | `POST /internal/v1/tasks/{task_id}/notifications` | 公开投影候选 | `notifyTask` |
| 通知 | `GET /internal/v1/tasks/{task_id}/notifications/{notification_id}` | 公开投影候选 | `getNotification` |

## 3. 模块字段与报文（唯一详细正文）

- [办公平台适配详细字段、固定报文、错误与恢复](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)
- [连接集成详细字段、固定报文、错误与恢复](<模块附件/企业集成/大树连接集成模块 API 接口详细设计 V1.0（评审稿）.md>)
- [通知详细字段、固定报文、错误与恢复](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)

同宿主模块附件不是独立服务协议，也不各自生成连接地址或注册独立网关。在正式 API 冻结时按本清单装配统一宿主路由及 OpenAPI；已有 OpenAPI 的 Schema 与相应附件同步，未冻结的候选逐项核对调用身份、权限动作、错误码、Location 及恢复。旧 Governance 三项 Dify 专属操作不得迁入。

## 4. 联合验收

- 核验上述路由无重复、实际宿主路径/受众和公开消费者双向字段投影；每个模块保留正常、拒绝、重复、未知回执及过期/撤权测试。
- 同进程调用和外部调用均走应用用例，验证模块事务、数据隔离、宿主重启及原键恢复，不能因共享进程而跳过权威检查。
- 发布前补齐候选机器可读 OpenAPI、实际路由和数据角色；静态目录完整不代表实际装配或生产验收。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /internal/v1/connections`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/connections`
- 原文归属：2. 宿主 API 清单
- 所属模块：连接集成
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listConnections`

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
- 原文归属：2. 宿主 API 清单
- 所属模块：连接集成
- 契约状态：原评审迁移
- 现有操作标识（如有）：`createConnection`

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
- 原文归属：2. 宿主 API 清单
- 所属模块：连接集成
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getConnection`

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
- 原文归属：2. 宿主 API 清单
- 所属模块：连接集成
- 契约状态：原评审迁移
- 现有操作标识（如有）：`editConnection`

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
- 原文归属：2. 宿主 API 清单
- 所属模块：连接集成
- 契约状态：原评审迁移
- 现有操作标识（如有）：`checkConnection`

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

### `GET /internal/v1/resources/{resource_id}/review-context`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/review-context`
- 原文归属：2. 宿主 API 清单
- 所属模块：连接集成
- 契约状态：原评审迁移；
- 现有操作标识（如有）：`getReviewContext`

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

- 契约状态（续）：本期延期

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

### `POST /internal/v1/office/conversation-checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/office/conversation-checks`
- 原文归属：2. 宿主 API 清单
- 所属模块：办公平台适配
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `POST /internal/v1/office/event-receipts`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/office/event-receipts`
- 原文归属：2. 宿主 API 清单
- 所属模块：办公平台适配
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `POST /internal/v1/office/deliveries`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/office/deliveries`
- 原文归属：2. 宿主 API 清单
- 所属模块：办公平台适配
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/office/deliveries/{delivery_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/office/deliveries/{delivery_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：办公平台适配
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `POST /internal/v1/notification-intents`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/notification-intents`
- 原文归属：2. 宿主 API 清单
- 所属模块：通知
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树通知模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/notification-intents/{notification_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/notification-intents/{notification_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：通知
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树通知模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `POST /internal/v1/notification-intents/{notification_id}/reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/notification-intents/{notification_id}/reconciliations`
- 原文归属：2. 宿主 API 清单
- 所属模块：通知
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树通知模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/notification-preferences`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/notification-preferences`
- 原文归属：2. 宿主 API 清单
- 所属模块：通知
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树通知模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `PATCH /internal/v1/notification-preferences`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/notification-preferences`
- 原文归属：2. 宿主 API 清单
- 所属模块：通知
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树通知模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/projects/{project_id}/chat-bindings`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}/chat-bindings`
- 原文归属：2. 宿主 API 清单
- 所属模块：办公平台适配
- 契约状态：公开投影候选
- 现有操作标识（如有）：`listChats`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/projects/project_id_demo_001/chat-bindings HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/projects/{project_id}/chat-bindings`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/projects/{project_id}/chat-bindings`
- 原文归属：2. 宿主 API 清单
- 所属模块：办公平台适配
- 契约状态：公开投影候选
- 现有操作标识（如有）：`bindChat`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/projects/project_id_demo_001/chat-bindings HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/projects/{project_id}/chat-bindings/{chat_binding_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}/chat-bindings/{chat_binding_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：办公平台适配
- 契约状态：公开投影候选
- 现有操作标识（如有）：`getChatBinding`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树办公平台适配模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/projects/project_id_demo_001/chat-bindings/chat_binding_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/tasks/{task_id}/notifications`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/notifications`
- 原文归属：2. 宿主 API 清单
- 所属模块：通知
- 契约状态：公开投影候选
- 现有操作标识（如有）：`notifyTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/tasks/task_id_demo_001/notifications HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/tasks/{task_id}/notifications/{notification_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/notifications/{notification_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：通知
- 契约状态：公开投影候选
- 现有操作标识（如有）：`getNotification`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树通知模块 API 接口详细设计 V1.0（评审稿）](<模块附件/企业集成/大树通知模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/tasks/task_id_demo_001/notifications/notification_id_demo_001 HTTP/1.1
Host: example.invalid
```
