# 大树项目空间模块 API 接口详细设计 V1.0（评审稿）

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 研发协作 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树研发协作服务 API 接口详细设计-正式版-V1.0.md>)为准。

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../../01-现行技术方案/模块附件/研发协作/大树项目空间模块技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 研发协作 `dashu-rd` 的项目空间模块。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。

`listProjectTasks`、`startDevTask`、`requestRequirementReview` 由任务中心协调；项目管理提供项目与需求事实，研发协作提供规格和追溯事实，审批服务持有批准。`recordDecision`/`getDecision` 归项目服务（原公开字段不变），办公适配仅提供源证据。

## 2. 现有公开接口消费契约

### `GET /internal/v1/projects` · listProjects

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `q` | Query | `string` | 否 | minLength=1；maxLength=256 |
| `cursor` | Query | `string` | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | `integer` | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

成功 HTTP `200`，`data: ProjectList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/projects`；私有同形路径为目标候选，未部署。动作 `project.list`；BFF 受信身份及当前员工委托。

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
        "description": "示例说明",
        "allowed_actions": [
          "allowed_actions_001"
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
GET /internal/v1/projects HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/projects/{project_id}` · getProject

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**响应约定**

成功 HTTP `200`，私有 `data: Project` 扩展 `team_ref:id,revision:positive_int,my_role:OWNER|ADMIN|MEMBER|null`（角色按当前名册，非成员的独立获准主体为 null），响应强 ETag；BFF 对现有公开 getProject 仅投影原 Project 字段。新增公开字段待联签。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/projects/{project_id}`；

私有同形路径为目标候选，未部署。

动作 `project.read`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "project_id_001",
    "name": "示例名称",
    "description": "示例说明",
    "allowed_actions": [
      "allowed_actions_001"
    ]
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/projects/project_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/projects/{project_id}/services` · listProjectServices

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}/services`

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

成功 HTTP `200`，`data: ResourceList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/projects/{project_id}/services`；

私有同形路径为目标候选，未部署。

动作 `project.service.list`；

BFF 受信身份及当前员工委托。

只从项目ACL及资源域当前发现/管理/消费权限投影SERVICE资源；与listResources相同的脱敏及可用性规则，不因项目成员身份授予服务访问。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "id_001",
        "kind": "SERVICE",
        "key": null,
        "name": "示例名称",
        "description": "示例说明",
        "owner_ref": null,
        "group_ref": null,
        "project_ref": null,
        "origin_ref": null,
        "risk_level": null,
        "status": "REGISTERED",
        "allowed_actions": [
          "resource.access.request"
        ],
        "active_version_id": null,
        "access_state": "REQUESTABLE",
        "compatibility": "UNKNOWN",
        "runtime_refs": []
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
GET /internal/v1/projects/project_id_demo_001/services HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/projects/{project_id}/decisions` · recordDecision

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/projects/{project_id}/decisions`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | 私有投影统一 1–128 ASCII；公开 `recordDecision` 原值不变，由双向契约测试覆盖 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `evidence_ref` | Body | `Ref` | 是 | — |
| `summary` | Body | `string` | 是 | minLength=1；maxLength=4096 |

```json
{
  "evidence_ref": {
    "id": "id_001",
    "version_id": "version_001",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "summary": "示例说明"
}
```

**响应约定**

成功 HTTP `201`，`data: Decision`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `Location`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/projects/{project_id}/decisions`；

私有同形路径为目标候选，未部署。

动作 `project.decision.record`；

BFF 受信身份及当前员工委托。

由具名人确认候选决议，群文字/AI摘要不自动成为正式审批。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "project_id": "project_001",
    "evidence_ref": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "summary": "示例说明"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `201`；响应体见本接口定义。

```http
POST /internal/v1/projects/project_id_demo_001/decisions HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "evidence_ref": {
    "id": "id_001",
    "version_id": "version_001",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "summary": "示例说明"
}
```

### `GET /internal/v1/projects/{project_id}/decisions/{decision_id}` · getDecision

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}/decisions/{decision_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `decision_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**响应约定**

成功 HTTP `200`，`data: Decision`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/projects/{project_id}/decisions/{decision_id}`；

私有同形路径为目标候选，未部署。

动作 `project.decision.read`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "decision_id_001",
    "project_id": "project_001",
    "evidence_ref": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "summary": "示例说明"
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/projects/project_id_demo_001/decisions/decision_id_demo_001 HTTP/1.1
Host: example.invalid
```

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/projects`

调用方：受信 BFF 及具备创建权的当前员工。`Idempotency-Key` 必填；请求仅含 `name:short`、`team_ref:id`、`description?:text`。省略描述时按明确的产品默认值保存“未填写描述”，作为系统默认展示文本而非用户填写内容，兼容既有公开 Project 非空 Schema。禁止 `owner_ref`、`source_system`、`source_project_ref`；外部绑定延期。事务内核验团队资格并创建项目、唯一 OWNER（认证员工）、修订及回执。

成功 `201`，`data={project_id:id,revision:positive_int,my_role:OWNER}`，强 `ETag`，`Location: /internal/v1/projects/{project_id}`。原键同参恢复历史响应；换键不是重试。错误按 §1。

```http
POST /internal/v1/projects
Idempotency-Key: create-project-001
Content-Type: application/json

{"name":"订单项目","team_ref":"team-1"}
```

```http
HTTP/1.1 201 Created
Location: /internal/v1/projects/p1
ETag: "project-p1-a"
Content-Type: application/json

{"code":0,"message":"success","data":{"project_id":"p1","revision":1,"my_role":"OWNER"}}
```

### 3.2 `POST /internal/v1/projects/{project_id}/service-bindings`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/projects/{project_id}/service-bindings`
- 调用方：项目管理员 BFF。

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
| `project_id` | Path | `id` | 是 | — |
| `service_ref` | Body | `id` | 是 | — |
| `relation` | Body | `PRIMARY&#124;DEPENDENCY` | 是 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `201`，`data: ProjectServiceBinding`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 先查询资源中心有效 SERVICE 和管理权限；

逻辑关系不传递 CODE 权限；

Location=同项目 /service-bindings/{binding_id}。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/projects/project_id_01/service-bindings
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-22
Content-Type: application/json
Idempotency-Key: demo-e5bc80e6829f-22

{"service_ref":"service_ref_01","relation":"PRIMARY","reason":"评审示例说明"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-22
Location: /internal/v1/projects/project_id_01/service-bindings/binding_id_01

{"code":0,"message":"success","data":{"binding_id":"binding_id_01","project_id":"project_id_01","service_ref":"service_ref_01","relation":"PRIMARY","revision":1}}
```


拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `GET /internal/v1/projects/{project_id}/service-bindings/{binding_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}/service-bindings/{binding_id}`
- 调用方：项目管理员 BFF。**行为：** 对象权限及服务可见性均在线核验。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_id` | Path | `id` | 是 | — |
| `binding_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: ProjectServiceBinding`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/projects/project_id_01/service-bindings/binding_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-23

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-23

{"code":0,"message":"success","data":{"binding_id":"binding_id_01","project_id":"project_id_01","service_ref":"service_ref_01","relation":"PRIMARY","revision":1}}
```


拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4–3.6 研发专属接口已迁出

规格及追溯唯一正文见[研发协作域 API](<大树研发协作域模块 API 接口详细设计 V1.0（评审稿）.md>)。本域不注册这些路由。

### 项目接口目录（候选）

| 用途 | 方法与相对路径 | 核心报文与语义 |
|---|---|---|
| 新建项目 | `POST /projects` | `name, team_ref, description?`；`201` 返回 `project_id, revision, my_role`，同事务创建负责人，`Location` 指向项目。 |
| 成员列表及添加 | `GET /projects/{project_id}/members`、`POST /projects/{project_id}/members` | 列表分页；添加接收 `employee_ref, role` 列表及名册条件头，`200` 返回逐项结果和新修订；候选人搜索复用企业目录，不从成员表枚举全租户。 |
| 调整或移除成员 | `PATCH /projects/{project_id}/members/{employee_id}`、`DELETE /projects/{project_id}/members/{employee_id}` | 使用强 `If-Match`；前者传目标角色，后者移除项目关系；不可改变唯一负责人。 |
| 查看或关联资源 | `GET /projects/{project_id}/services`、`POST /projects/{project_id}/service-bindings`；`GET/POST /projects/{project_id}/code-bindings` | 沿用已列 SERVICE 路径；新增 CODE 候选。写入接收资源 ID 和关系类型，返回绑定 ID；主责唯一，与已有绑定冲突时拒绝，不隐式替换。客户端在同一面板汇总两类，不直连私有接口。 |
| 解除资源关联 | `DELETE /projects/{project_id}/service-bindings/{binding_id}`、`DELETE /projects/{project_id}/code-bindings/{binding_id}` | 按绑定强 `If-Match`；只解除项目关系。 |
| 需求建档及回读 | `GET/POST /projects/{project_id}/requirements`、`GET /projects/{project_id}/requirements/{requirement_id}` | 新建接收 `title, goal, priority, acceptance_criteria` 及可选获准资源/文档引用，不接收负责人。建档与分派分别使用独立幂等键。`201` 返回 `project_id, requirement_id, requirement_version_id, revision`、强 `ETag` 和需求详情 `Location`，不返回 `task_id`。详情返回当前修订及强 `ETag`；列表不作为分派依据。 |
| 首次分派 | `POST /projects/{project_id}/requirements/{requirement_id}/assignments` | 按当前强 `If-Match` 和独立幂等键指定有效成员；`200` 返回已提交的分派回执及新修订。仅适用待分派需求，不替代移交；分派请求携带调用方预先生成的 `assignment_id`、`assignee_employee_id` 和 `reason`。 |
| 分派查证 | `GET /projects/{project_id}/requirements/{requirement_id}/assignments/{assignment_id}` | 依原分派 ID 回读历史回执，不按当前负责人推断原结果；查不到不等于未执行。 |

### 3.7 项目协作机制增量（候选，未冻结）

以下为领域用例及报文设计提案，方法、路径及跨域状态映射须联合评审，不改变正式公开协议。

| 用例 | 候选输入与回执 |
|---|---|
| 负责人移交/接管 | 项目 ID、当前修订、目标成员、原因；校验原 OWNER 或明确授权团队管理者，原子变更唯一 OWNER，返回新名册修订及审计引用。 |
| 需求换版 | 需求 ID、预期版本、变更内容、原键；返回新不可变版本及影响范围，旧任务 ID 不变；任务中心按当前版本与执行代次拦截迟到回执。实质变更须重新审批。 |
| 评审范围 | 审批权威按确切需求版本、规格摘要、基准提交、责任范围及当前办理资格裁决；外部评审人仅凭有效分派访问当前材料。各实际修改责任范围均通过才可继续。 |
| 成员移除/资源解绑 | 对象 ID、预期关系修订、原键；返回权威变更回执，不冒称在途外部动作已撤销。执行端复核当前成员、关系、资源授权和批准；未知结果按原操作查证。 |
| 归档/恢复 | 项目 ID、预期修订、原键；归档先持久拦新受理并查证未决任务/审批，条件提交；恢复不重启旧任务。未决、拒绝、已完成分别返回可恢复回执，状态码待联合冻结。 |

任务中心以租户、项目、需求和研发主线用途唯一定位主任务；新版本不新增主任务。项目域不代写任务状态；跨域事件携带对象修订及原操作关联，重复、乱序事件不得覆盖新事实。读取按当前权威过滤，授权未知失败关闭。新写入统一原键、条件修订与原输入恢复；具体公开投影、字段定义与机器可读契约待评审。

### 3.8 需求交付闭环增量（候选，未冻结）

| 用例 | 权威及候选报文语义 |
|---|---|
| 首次分派 | 项目域同步提交，按 §3.8.1 查证。 |
| 移交及状态动作 | 项目域；requirement_id、预期修订、动作、目标成员（适用时）、原因及原键；返回新修订或原未决回执；暂停/取消待任务权威确认，不假造终态。 |
| 主任务及执行投影 | 任务中心；按稳定需求主线及当前版本查询主任务及阶段，只返回实际存在且可见的子任务和执行尝试，流程实例由引擎提供引用。普通需求允许多项办公任务。不跨库写入。 |
| 提交人工验收及回读 | 由当前版本及交付轮次归集已有证据引用，不要求用户重填；显式提交绑定需求版本、标准摘要、轮次、适用的确切 Commit、成果及测试证据、验收责任。审批权威受理时返回原提交的可查询引用，具名决定产生后再回读；受理不等于通过。需求域按当前修订及权威证据推进，旧决定、缺证或未知不得关闭新版。不新增本地审批权威。 |
| 验收请求失效与重提 | 需求域按修订使旧引用失去推进资格；审批权威负责撤销原待办。仅证据失效回处理中补证；需求或获批范围实质变更回待推进重新评审。旧待办未确认不可办理前不开放重提；只读失败保持待核对，不推断已失效。重新提交使用新业务请求，旧决定只留历史。 |
| 新交付轮次 | 任务中心；原 task_id、轮次、需求版本、仓库、基准、范围和批准引用；同轮原键恢复，新轮明确确认且不得逃避旧未决推送。远端回执锁定 ref 与 commit。 |
| 敏感内容读取 | 所有公开及私有投影按当前项目范围、评审分派及内容权威交集过滤；不得用无权项数量、摘要或异常原因泄露内容；不可安全分割时拒绝。 |

建档及首次分派见 §3.8.1，验收提交及回读见 §3.9；其余尚未细化的生命周期动作待联合评审。所有新增候选均待联签。项目动态、讨论、工作流及用量的 P1 读取投影另行冻结。

#### 3.8.1 建档、首次分派与原回执查证（2026-12-26 候选）

同一表单可提交两项意图，但由 BFF 分别调用 `dashu-rd`。客户端须在首次发送前持久保存两次操作各自的键、原输入及分派 ID，并在发送分派前保存所用强标签；不保存凭据。下列路径仅供私有接口评审，桌面不直连；公开投影另评。调用主体须同时具备各自的动作权限。仅建档不要求分派权；仅项目 OWNER 或获准 ADMIN 可分派。两次写入分别持久化业务事实、幂等回执和审计意图，不跨事务回滚，不创建任务。

| 操作 | 私有路径 | 成功响应与条件 |
|---|---|---|
| 建档 | `POST /internal/v1/projects/{project_id}/requirements` | `201`，返回 `project_id`、`requirement_id`、`requirement_version_id`、`revision`；`Location` 指向需求详情，响应头带该修订的强 `ETag`。请求见本文 §3.7 前的项目接口目录，不接受负责人字段。 |
| 需求详情 | `GET /internal/v1/projects/{project_id}/requirements/{requirement_id}` | `200`，返回上述四字段、当前 `assignee_employee_id`（未分派为 `null`）和当前强 `ETag` 响应头。分派后以详情核对当前负责人，不得以历史回执替代。 |
| 首次分派 | `POST /internal/v1/projects/{project_id}/requirements/{requirement_id}/assignments` | 仅待分派需求；必须带 `If-Match`、独立 `Idempotency-Key`。同步提交成功返回 `200`、分派回执及新强 `ETag`；不返回 `202`。 |
| 原回执查询 | `GET /internal/v1/projects/{project_id}/requirements/{requirement_id}/assignments/{assignment_id}` | `200` 返回原分派回执，不带需求当前 `ETag`。仅原发起人且当前仍有项目、需求及回执读取权限可查；按租户、环境、项目、需求、发起人和分派 ID 精确定位。 |

**字段与并发。** `revision` 为需求聚合的 `positive_int`，建档为 1，成功分派递增 1；不同于不可变的 `requirement_version_id`。需求换版、负责人及状态变化均推进修订。强 `ETag` 为权威生成的带引号不透明值，绑定同一需求和修订；分派只接受单个强标签，不接受 `*`、弱标签或列表。客户端原样传递，不拼接修订号。分派请求仅含以下三个必填非空字段：

| 字段 | 类型 | 约束 |
|---|---|---|
| `assignment_id` | UUID v4 小写标准形式 | 调用方首次发送前生成并保存，重试不变，与幂等键分离；不能用作授权凭据。 |
| `assignee_employee_id` | `id` | 同租户、当前项目有效成员；提交时复核成员资格、分派权限和当前需求修订。 |
| `reason` | `text` | 1–4096 字符，去除首尾空白后非空；只用于审计，不在回执回显。 |

回执字段均必填且非空：`assignment_id`、`project_id`、`requirement_id`、`requirement_version_id`、`assignee_employee_id`、`revision`（提交后修订）、`assigned_at`（UTC RFC3339，`Z`）。同一需求内分派 ID 唯一；同一 ID 换键拒绝，不能覆盖原回执。首次执行在同一并发边界内核对修订、待分派状态及成员资格，提交负责人、修订、回执和审计意图。并发分派只能有一次成功。

**示例：建档成功后分派。** 以下省略公共认证及追踪头；建档使用 `Idempotency-Key: create-001`。

```http
HTTP/1.1 201 Created
Location: /internal/v1/projects/p1/requirements/r1
ETag: "req-r1-a"
Content-Type: application/json

{"code":0,"message":"success","data":{"project_id":"p1","requirement_id":"r1","requirement_version_id":"v1","revision":1}}
```

```http
POST /internal/v1/projects/p1/requirements/r1/assignments HTTP/1.1
Content-Type: application/json
If-Match: "req-r1-a"
Idempotency-Key: assign-001

{"assignment_id":"7a381adc-34d3-4ece-8b8e-3784b36db6fc","assignee_employee_id":"emp-12","reason":"负责订单模块"}
```

```http
HTTP/1.1 200 OK
ETag: "req-r1-b"
Content-Type: application/json

{"code":0,"message":"success","data":{"assignment_id":"7a381adc-34d3-4ece-8b8e-3784b36db6fc","project_id":"p1","requirement_id":"r1","requirement_version_id":"v1","assignee_employee_id":"emp-12","revision":2,"assigned_at":"2026-12-26T02:45:48Z"}}
```

**失败与恢复。** 失败统一 `data:null`。建档、分派均先重新鉴权，再按原环境、租户、可信调用方及员工、操作与目标查幂等记录。摘要包含路径、规范化请求体和原 `If-Match`（如适用）。同键同参恢复原状态码、正文和原 `Location`（如有）和 `ETag`，不重新执行或用新修订否定旧成功；追踪号按本次请求生成。

| HTTP / 代码 | 触发条件 | 客户端处理 |
|---|---|---|
| `400 / 400001、400002、400003` | 未知字段或结构错误；缺必填字段或头；值、UUID 或条件头格式非法 | 修正输入，重新确认后提交；不得用修改后的输入重放旧键。 |
| `401 / 401001、401002`；`403 / 403001` | 身份无效或过期；当前权限被拒绝 | 重新认证或停止办理，不使用旧回执绕过撤权。 |
| `404 / 404001` | 对象或回执不存在、不可见 | 不推断未执行；保留原请求，按权限及窗口查证。 |
| `409 / 409002` | 同键异参，包括替换原条件头 | 停止重放，核对原请求，不自动换键。 |
| `409 / 409001` | 已分派、项目已归档、成员已失效或分派 ID 换键 | 读取当前需求和成员事实，不能自动改派。 |
| `412 / 412001` | 首次执行时强标签不匹配 | 回读详情；若版本、负责人或状态已变，不沿用原确认。仅在原请求明确未执行且仍可分派时，重新确认并生成新 ID 和键。 |
| `429 / 429001、429002`；`500 / 500001`；`503 / 503001–503004`；`504 / 504001` | 限流、内部错误、依赖不可用或超时 | 写入结果未知时先查证；读取按退避策略有限重试，不能将失败当空结果。 |

1. 建档响应丢失且无需求 ID：仅在已确认的幂等窗口内按原键原参恢复 `201`，不另建需求。已有 ID 时先读详情；建档回执为历史快照，继续分派前核对当前版本及修订，变化时重新确认。
2. 分派响应丢失：先按原 `assignment_id` 查询。查到回执即确认原提交，再读需求详情展示当前状态。未查到且仍获授权、确认在保留窗口内时，才可重放原分派请求，保留原 ID、键和 `If-Match`；不因 `404` 自动换键。
3. 保留窗口未知、届满或仍无法确认时，标记「待核对」，停止自动重放。候选保留基线至少 7 天且覆盖公布的最长重试窗口，未决记录不淘汰；实际时长及回执可查期限待冻结。明确拒绝时保留已建需求，仅处理分派；未选择负责人则不调用分派。

**拒绝示例：** 同键改派其他成员，返回 HTTP `409` 和 `{"code":409002,"message":"同键异参","data":null}`，原分派不变。

**联调检查：** 分别丢弃建档和分派响应；同键异参、旧标签和双人并发抢派；成员移除或撤权后重放与查证；分派后移交再查原回执；窗口届满停止重试。每个场景核对需求数量、修订、负责人、审计及任务数，确保不重复建档、不覆盖新负责人、不自动发起研发。

### 3.9 资源关系与验收提交补全（私有候选）

**资源绑定。** SERVICE 仍使用 §3.2–3.3 的 `service_ref,relation:PRIMARY|DEPENDENCY,reason` 和 ProjectServiceBinding；CODE 采用 `code_resource_id:id,reason:text`，不需要主责标记。`POST /projects/{project_id}/code-bindings` 返回 201、`data={binding_id,project_id,code_resource_id,revision}`，Location 指向同集合 `/{binding_id}`。两类详情 GET 返回对应对象和强 ETag；新增 `GET /projects/{project_id}/service-bindings` 与 `GET /projects/{project_id}/code-bindings` 分页返回对应绑定及可见资源引用，原 `/services` 仍保持 ResourceList 投影。条件 PATCH SERVICE `/{binding_id}` 接收 `relation,reason`，200 返回新对象和 ETag；唯一主责冲突 409001，不隐式替换。CODE 无额外可改属性，无 PATCH。两类 DELETE `/{binding_id}` 必须带原键、强 If-Match，200 返回 `{binding_id,removed:true,revision}`（历史回执）；仅解除项目关系，不删除资源、旧证据或宣称外部操作已撤销。所有写入当前权限与资源关系在线核验，创建按项目/资源唯一及主责唯一约束事务裁决；旧标签 412001，未知按原键恢复。上述相对路径均以 `/internal/v1` 为基址。

**验收提交。** `POST /internal/v1/projects/{project_id}/requirements/{requirement_id}/acceptance-requests`：受信 BFF 代获准员工，独立 Idempotency-Key 与需求强 If-Match；请求仅含 `submission_id:UUID,reason:text`，不重复录入证据。项目域在当前修订下锁定提交意图、需求版本、验收标准摘要、验收责任、原任务及适用交付轮次，研发需求向研发域及各源核对确切候选及证据，普通需求不调用研发域、不要求 Git。持久不可变验收输入供审批服务 `approval-requests` 读回，按同一 submission_id 和派生幂等键提交；不新增本地审批权威。审批受理401/403或缺证等明确拒绝按公共错误；结果未决不推进待验收。成功返回 `201 data={submission_id,requirement_id,requirement_version_id,approval_id,revision}`、强 ETag、Location 指向下述回执；只有权威受理确认且仍匹配当前修订才推进待人工验收。已受理但项目修订变更时将旧引用条件失效并请求撤销，不关闭新版。提交结果未决返回 504001 或对应依赖错误，客户端按原 submission_id 查证，不换键重提。

`GET /internal/v1/projects/{project_id}/requirements/{requirement_id}/acceptance-requests/{submission_id}`：200 返回原请求定位、版本、`status:PENDING_RECONCILIATION|ACCEPTED|INVALIDATED|REJECTED`、`approval_id:id|null`、`revision:positive_int`；这是提交交接状态，不是审批决定。仅原发起人或获准处理者读取，缺失/不可见 404001 不证明未执行；在原幂等窗口内恢复同请求。审批决定通过既有审批查询/办理入口，项目管理按同一需求当前修订及原决定引用推进关闭；证据失效回处理中，实质变更回待推进。旧待办未确认不可办理前禁止新提交。项目域只保存验收提交意图及审批引用，不另存交付关系。

审批服务以专用身份读取不可变验收输入：`GET /internal/v1/projects/{project_id}/requirements/{requirement_id}/acceptance-requests/{submission_id}/inputs` 返回 `200 data={input_ref,requirement_version_id,criteria_digest,task_ids,delivery_round, candidate_refs, evidence_refs, acceptance_owner_ref}`，其中 task_ids 为 id 数组（研发仅原主线），非研发轮次为 null，candidate_refs、evidence_refs 为 Ref 数组；研发候选引用须可读回仓库、ref 及确切 Commit；input_ref.id 为 submission_id，version_id 为提交锁定的不可变输入版本，digest 为权威摘要。提交后不覆盖，撤销只改变办理资格；审批服务按原租户、项目、需求、动作及调用身份验权，不对普通项目成员直接开放本内部读取。

## 4. 领域专用规则

`listProjectTasks`、`startDevTask`、`requestRequirementReview` 由任务中心协调；项目管理提供项目与需求事实，研发协作提供规格和追溯事实，审批服务持有批准。`recordDecision`/`getDecision` 归项目服务（原公开字段不变），办公适配仅提供源证据。

首期原生项目由大树生成稳定 ID；外源绑定延期。创建/绑定不授予源码或环境权限。需求规格关系须先核验需求当前版本及每个源 Ref；任务中心发起评审时按锁定 spec binding 读回，不以 trace-relations 的摘要替代原证据。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `ProjectServiceBinding` | `binding_id:id,project_id:id,service_ref:id,relation:PRIMARY&#124;DEPENDENCY,revision:positive_int` |

**项目仓库关联（新增候选，未冻结）：** 项目空间持有 `project_id` 与多个已登记 `code_resource_id` 的关系，由项目管理唯一维护。写入须验项目管理权和资源可用性，读取须同时通过项目权限和源仓库权限。不得在项目关联中保存流水线 ID，也不隐含代码访问授权。具体 URI、并发及幂等候选见 §3.9，不占用现有公开路由，待联签。

### 现行公开 Schema 投影（不创造第二套字段）

#### `Decision`

经人工确认的项目决议，引用源证据。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `project_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `evidence_ref` | `Ref` | 是 | — |
| `summary` | `string` | 是 | minLength=1；maxLength=4096 |

#### `Evidence`

权威来源证据引用，执行前独立读回；UI或模型自报不算证据。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `kind` | `COMMIT&#124;REVIEW&#124;TEST&#124;ACCEPTANCE&#124;ARTIFACT&#124;DEPLOYMENT&#124;INDEX` | 是 | — |
| `ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |

#### `Project`

项目源系统的可见项目；动作提示不授予权限。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `name` | `string` | 是 | minLength=1；maxLength=256 |
| `description` | `string` | 是 | minLength=1；maxLength=4096 |
| `allowed_actions` | `string[]` | 是 | maxItems=100 |

#### `ProjectList`

授权列表；无下一页为null，空items为[]。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `items` | `Project[]` | 是 | maxItems=100 |
| `next_cursor` | `anyOf(string, null)` | 是 | — |

#### `Ref`

不可变版本引用；由权威源校验，不能只按名称关联。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `version_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |

#### `Resource`

首期纳管九类，按各类型已接通的适配能力开放；WORKER不作为独立资源登记。发现、管理、消费分别验权。仅发现时 key、owner_ref、group_ref、project_ref、origin_ref、risk_level、active_version_id 均为 null，runtime_refs=[]，compatibility=UNKNOWN；description 为审核过的发现摘要而非原清单；allowed_actions仅返回当前有权动作。生效版本仅在可信环境/泳道已确定且获准时返回。AVAILABLE=有消费权且已生效、未阻断、兼容；BLOCKED=有消费权但尚未满足生命周期或兼容门禁；无消费权则按可否申请分别为REQUESTABLE/NOT_AUTHORIZED。权威事实失败返回错误而非伪造状态。隐藏对象不列出。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `kind` | `MCP&#124;SKILL&#124;PLUGIN&#124;CODE&#124;SERVICE&#124;WORKFLOW&#124;MODEL&#124;AGENT&#124;KNOWLEDGE_BASE` | 是 | — |
| `key` | `anyOf(string, null)` | 是 | — |
| `name` | `string` | 是 | minLength=1；maxLength=256 |
| `description` | `string` | 是 | minLength=1；maxLength=4096 |
| `owner_ref` | `anyOf(string, null)` | 是 | — |
| `group_ref` | `anyOf(string, null)` | 是 | — |
| `project_ref` | `anyOf(string, null)` | 是 | — |
| `origin_ref` | `anyOf(string, null)` | 是 | — |
| `risk_level` | `anyOf(LOW&#124;MEDIUM&#124;HIGH, null)` | 是 | — |
| `status` | `REGISTERED&#124;ARCHIVED` | 是 | — |
| `allowed_actions` | `string[]` | 是 | maxItems=100 |
| `active_version_id` | `anyOf(string, null)` | 是 | — |
| `access_state` | `AVAILABLE&#124;REQUESTABLE&#124;BLOCKED&#124;NOT_AUTHORIZED` | 是 | — |
| `compatibility` | `COMPATIBLE&#124;ADAPTER_REQUIRED&#124;INCOMPATIBLE&#124;UNKNOWN` | 是 | — |
| `runtime_refs` | `string[]` | 是 | maxItems=100 |

#### `ResourceList`

授权列表；无下一页为null，空items为[]。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `items` | `Resource[]` | 是 | maxItems=100 |
| `next_cursor` | `anyOf(string, null)` | 是 | — |

## 6. 冻结与验收

逐操作以固定报文验证正常、缺字段、当前撤权、跨租户/环境、冲突、依赖故障与未知恢复；核验请求头、状态/Location、Schema、权限和拒绝。未完成正式动作/受众登记、源权威接线、数据库事务、独立 OpenAPI 机器校验及真实联调前禁止启用。本服务 `GET /internal/v1/diagnostic-links` 仅查自身获准事实，复用公共约定；不形成新的综合诊断代理。
