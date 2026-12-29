# 大树计划调度模块 API 接口详细设计 V1.0（评审稿）

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 任务中心 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树任务中心 API 接口详细设计-正式版-V1.0.md>)为准。

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../../01-现行技术方案/模块附件/任务中心/大树计划调度模块技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 任务中心 `dashu-task` 的计划调度模块。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（16–128 字符，限 ASCII 字母、数字、下划线和连字符），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。

计划保存不建任务；触发通过任务中心现有受理语义，扩展受信来源时另冻结内部调度受理入参，禁止把调度器伪装成 BFF 员工。

样例约定：标为 `http` 的固定样例将请求及 `HTTP <状态码>` 响应写在同一代码块，供 OpenAPI 生成检查读取；分开的 `text` 报文仅供阅读。延期 EVENT 的固定样例只用于保留候选线规，不计入首期验收。

## 2. 现有公开接口消费契约

本服务没有独立既有公开操作；下列私有候选不得计入已上线或 121 项公开基线。

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/schedule-plans`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/schedule-plans`
- 调用方：BFF 代获准员工。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`planBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `name` | Body | `short` | 是 | — |
| `kind` | Body | 固定 `CRON` | 是 | — |
| `cron` | Body | `short` | 是 | — |
| `timezone` | Body | `short` | 是 | — |
| `target_ref` | Body | `Ref` | 是 | — |
| `input_ref` | Body | `Ref` | 是 | — |
| `missed_policy` | Body | `SKIP&#124;FIRE_ONCE` | 是 | — |
| `authorization_ref` | Body | `id` | 是 | — |

**响应约定**

成功 HTTP `201`，`data: CreatedSchedulePlan`：字段与 `SchedulePlan` 相同，创建回执固定 `kind=CRON`、`state=DISABLED`、`generation=1`、`next_fire_at=null`。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

**行为：** 首期创建只接受 `CRON`，必填 `cron` 和 `timezone`，拒绝 `event_rule_ref`。

EVENT 延期，不能用其候选定义通过首期请求。

目标为已生效 AGENT/WORKFLOW，验权及授权范围；

Location=/internal/v1/schedule-plans/{plan_id}；

不建任务。

`Location` 指向本域可读原记录，后续修订以读回为准；

不改变通用 `SchedulePlan` 的兼容读取范围。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```text
POST /internal/v1/schedule-plans HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "name": "示例名称",
  "kind": "CRON",
  "target_ref": {
    "id": "target_ref_01",
    "version_id": "v1",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "input_ref": {
    "id": "input_ref_01",
    "version_id": "v1",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "missed_policy": "SKIP",
  "authorization_ref": "authorization_ref_01",
  "cron": "0 9 * * *",
  "timezone": "Asia/Shanghai"
}
```

**响应示例**

```text
HTTP/1.1 201 Created
X-Request-ID: demo_001
Cache-Control: no-store
Location: /internal/v1/schedule-plans/plan_id_01
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "plan_id": "plan_id_01",
    "name": "示例名称",
    "kind": "CRON",
    "cron": "0 9 * * *",
    "timezone": "Asia/Shanghai",
    "event_rule_ref": null,
    "target_ref": {
      "id": "target_ref_01",
      "version_id": "v1",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "input_ref": {
      "id": "input_ref_01",
      "version_id": "v1",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "missed_policy": "SKIP",
    "authorization_ref": "authorization_ref_01",
    "state": "DISABLED",
    "generation": 1,
    "next_fire_at": null
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/schedule-plans
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-35
Content-Type: application/json
Idempotency-Key: demo-schedule-command-35

{"name":"示例名称","kind":"CRON","target_ref":{"id":"target_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"missed_policy":"SKIP","authorization_ref":"authorization_ref_01","cron":"0 9 * * *","timezone":"Asia/Shanghai"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-35
Location: /internal/v1/schedule-plans/plan_id_01

{"code":0,"message":"success","data":{"plan_id":"plan_id_01","name":"示例名称","kind":"CRON","cron":"0 9 * * *","timezone":"Asia/Shanghai","event_rule_ref":null,"target_ref":{"id":"target_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"missed_policy":"SKIP","authorization_ref":"authorization_ref_01","state":"DISABLED","generation":1,"next_fire_at":null}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `GET /internal/v1/schedule-plans`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/schedule-plans`
- 调用方：BFF 代员工。**行为：** 仅当前授权范围；每页验权。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`planBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `state` | Query | `ENABLED&#124;DISABLED` | 否 | — |
| `cursor` | Query | `cursor` | 否 | — |
| `limit` | Query | `limit` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: Page<SchedulePlan>`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```text
GET /internal/v1/schedule-plans HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```text
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "items": [],
    "next_cursor": null
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/schedule-plans
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-36

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-36

{"code":0,"message":"success","data":{"items":[],"next_cursor":null}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `GET /internal/v1/schedule-plans/{plan_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/schedule-plans/{plan_id}`
- 调用方：BFF 代员工。**行为：** 强 ETag；当前计划修订、有效版本及下次触发。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`planBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `plan_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: SchedulePlan`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```text
GET /internal/v1/schedule-plans/plan_id_01 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```text
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
ETag: "etag-demo-2"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "plan_id": "plan_id_01",
    "name": "示例名称",
    "kind": "CRON",
    "cron": "0 9 * * *",
    "timezone": "Asia/Shanghai",
    "event_rule_ref": null,
    "target_ref": {
      "id": "target_ref_01",
      "version_id": "v1",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "input_ref": {
      "id": "input_ref_01",
      "version_id": "v1",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "missed_policy": "SKIP",
    "authorization_ref": "authorization_ref_01",
    "state": "DISABLED",
    "generation": 1,
    "next_fire_at": null
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/schedule-plans/plan_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-37

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-37
ETag: "rev-2"

{"code":0,"message":"success","data":{"plan_id":"plan_id_01","name":"示例名称","kind":"CRON","cron":"0 9 * * *","timezone":"Asia/Shanghai","event_rule_ref":null,"target_ref":{"id":"target_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"missed_policy":"SKIP","authorization_ref":"authorization_ref_01","state":"DISABLED","generation":1,"next_fire_at":null}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `PATCH /internal/v1/schedule-plans/{plan_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/schedule-plans/{plan_id}`
- 调用方：BFF 代员工。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`planBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：`Idempotency-Key` 必填；JSON 请求体；`If-Match` 必填（按行为约束）。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `plan_id` | Path | `id` | 是 | — |
| `name` | Body | `short` | 否 | — |
| `cron` | Body | `short` | 否 | — |
| `timezone` | Body | `short` | 否 | — |
| `target_ref` | Body | `Ref` | 否 | — |
| `input_ref` | Body | `Ref` | 否 | — |
| `missed_policy` | Body | `SKIP&#124;FIRE_ONCE` | 否 | — |
| `authorization_ref` | Body | `id` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: SchedulePlan`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

**行为：** If-Match 必填；

首期只修改 CRON，不更换计划 kind、不接收 `event_rule_ref`。

更新至少一项后产生新 generation；

校验新输入及委托，旧发生不复用。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```text
PATCH /internal/v1/schedule-plans/plan_id_01 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "name": "调整后的计划"
}
```

**响应示例**

```text
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
ETag: "etag-demo-2"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "plan_id": "plan_id_01",
    "name": "调整后的计划",
    "kind": "CRON",
    "cron": "0 9 * * *",
    "timezone": "Asia/Shanghai",
    "event_rule_ref": null,
    "target_ref": {
      "id": "target_ref_01",
      "version_id": "v1",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "input_ref": {
      "id": "input_ref_01",
      "version_id": "v1",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "missed_policy": "SKIP",
    "authorization_ref": "authorization_ref_01",
    "state": "DISABLED",
    "generation": 2,
    "next_fire_at": null
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
PATCH /internal/v1/schedule-plans/plan_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-38
Content-Type: application/json
Idempotency-Key: demo-schedule-command-38
If-Match: "rev-1"

{"name":"调整后的计划"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-38
ETag: "rev-2"

{"code":0,"message":"success","data":{"plan_id":"plan_id_01","name":"调整后的计划","kind":"CRON","cron":"0 9 * * *","timezone":"Asia/Shanghai","event_rule_ref":null,"target_ref":{"id":"target_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"missed_policy":"SKIP","authorization_ref":"authorization_ref_01","state":"DISABLED","generation":2,"next_fire_at":null}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.5 `POST /internal/v1/schedule-plans/{plan_id}/state-changes`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/schedule-plans/{plan_id}/state-changes`
- 调用方：BFF 代员工。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`planBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：`Idempotency-Key` 必填；JSON 请求体；`If-Match` 必填（按行为约束）。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `plan_id` | Path | `id` | 是 | — |
| `state` | Body | `ENABLED&#124;DISABLED` | 是 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: SchedulePlan`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

**行为：** If-Match 必填；

停用先提交则旧发生不得取得资格，资格先提交仅保留原在途交接，停用后不重发旧代次，已受理不取消；

启用仅限 CRON，重验原计划类型、当前授权和未来时刻。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```text
POST /internal/v1/schedule-plans/plan_id_01/state-changes HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "state": "DISABLED",
  "reason": "评审示例说明"
}
```

**响应示例**

```text
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
ETag: "etag-demo-2"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "plan_id": "plan_id_01",
    "name": "示例名称",
    "kind": "CRON",
    "cron": "0 9 * * *",
    "timezone": "Asia/Shanghai",
    "event_rule_ref": null,
    "target_ref": {
      "id": "target_ref_01",
      "version_id": "v1",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "input_ref": {
      "id": "input_ref_01",
      "version_id": "v1",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "missed_policy": "SKIP",
    "authorization_ref": "authorization_ref_01",
    "state": "DISABLED",
    "generation": 1,
    "next_fire_at": null
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/schedule-plans/plan_id_01/state-changes
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-39
Content-Type: application/json
Idempotency-Key: demo-schedule-command-39
If-Match: "rev-1"

{"state":"DISABLED","reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-39
ETag: "rev-2"

{"code":0,"message":"success","data":{"plan_id":"plan_id_01","name":"示例名称","kind":"CRON","cron":"0 9 * * *","timezone":"Asia/Shanghai","event_rule_ref":null,"target_ref":{"id":"target_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"missed_policy":"SKIP","authorization_ref":"authorization_ref_01","state":"DISABLED","generation":1,"next_fire_at":null}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.6 `GET /internal/v1/schedule-plans/{plan_id}/occurrences`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/schedule-plans/{plan_id}/occurrences`
- 调用方：BFF/运维受信身份。**行为：** 按发生时间稳定分页，未知 task_id=null 而非未发生。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`planBff`、`planOps`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `plan_id` | Path | `id` | 是 | — |
| `from` | Query | `time` | 是 | — |
| `to` | Query | `time` | 是 | — |
| `cursor` | Query | `cursor` | 否 | — |
| `limit` | Query | `limit` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: Page<Occurrence>`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```text
GET /internal/v1/schedule-plans/plan_id_demo_001/occurrences?from=2026-12-26T12%3A00%3A00Z&to=2026-12-26T12%3A00%3A00Z HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```text
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "items": [],
    "next_cursor": null
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/schedule-plans/plan_id_01/occurrences?from=2027-01-01T00%3A00%3A00Z&to=2027-01-02T00%3A00%3A00Z
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-40

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-40

{"code":0,"message":"success","data":{"items":[],"next_cursor":null}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.7 `POST /internal/v1/schedule-event-occurrences`（延期，不纳入首期）

本节报文及成功样例仅作为延期评审资料保留，不注册首期路由，也不计入 A01–A08 的首期样本与验收。

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/schedule-event-occurrences`
- 调用方：集成服务事件核验身份。**行为：** 仅已验证源；固定事件去重；当前匹配规则及权限；回执不等于任务已执行。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`verifiedEventSource`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_ref` | Body | `id` | 是 | — |
| `event_id` | Body | `id` | 是 | — |
| `event_rule_ref` | Body | `id` | 是 | — |
| `event_digest` | Body | `digest` | 是 | — |
| `occurred_at` | Body | `time` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: OccurrenceAcceptance`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```text
POST /internal/v1/schedule-event-occurrences HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "connection_ref": "connection_ref_01",
  "event_id": "event_id_01",
  "event_rule_ref": "event_rule_ref_01",
  "event_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "occurred_at": "2027-01-01T09:00:00Z"
}
```

**响应示例**

```text
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "event_id": "event_id_01",
    "occurrences": []
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/schedule-event-occurrences
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-41
Content-Type: application/json
Idempotency-Key: demo-schedule-command-41

{"connection_ref":"connection_ref_01","event_id":"event_id_01","event_rule_ref":"event_rule_ref_01","event_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","occurred_at":"2027-01-01T09:00:00Z"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-41

{"code":0,"message":"success","data":{"event_id":"event_id_01","occurrences":[]}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.8 `POST /internal/v1/schedule-occurrences/{occurrence_id}/reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/schedule-occurrences/{occurrence_id}/reconciliations`
- 调用方：获准值班或内部协调器。**行为：** A07 对账命令使用本操作的幂等键；服务根据已持久绑定的原发生查证 A08 原受理键，不接受调用方另给受理键，不创建新发生、根任务或受理键。A07 是否需要持久记录对账结果及其权限动作待联签。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`planOps`、`scheduleCoordinator`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `occurrence_id` | Path | `id` | 是 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: Occurrence`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```text
POST /internal/v1/schedule-occurrences/occurrence_id_01/reconciliations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "reason": "评审示例说明"
}
```

**响应示例**

```text
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "occurrence_id": "occurrence_id_01",
    "plan_id": "plan_id_01",
    "generation": 1,
    "scheduled_at": "2027-01-01T09:00:00Z",
    "event_id": null,
    "state": "UNKNOWN",
    "task_id": null,
    "operation_id": null
  }
}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/schedule-occurrences/occurrence_id_01/reconciliations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-42
Content-Type: application/json
Idempotency-Key: demo-schedule-command-42

{"reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-42

{"code":0,"message":"success","data":{"occurrence_id":"occurrence_id_01","plan_id":"plan_id_01","generation":1,"scheduled_at":"2027-01-01T09:00:00Z","event_id":null,"state":"UNKNOWN","task_id":null,"operation_id":null}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.9 计划发生受理（A08，跨宿主适配未冻结）

同宿主调用应用端口。下面仅固定已有 HTTP 候选报文；`Location` 不授读权，计划身份按原发生查证的授权链见[主分册 A08-R](<../../大树任务中心 API 接口详细设计-正式版-V1.0.md#a08-receipt-readback>)。资格先提交只允许原在途交接；停用后不能换键或重发旧代次。

```http
POST /internal/v1/scheduled-task-acceptances HTTP/1.1
Authorization: Bearer <schedule-coordinator-token>
Idempotency-Key: schedule-acceptance-001
Content-Type: application/json

{"plan_id":"plan_001","generation":1,"occurrence_id":"occurrence_001","occurrence_key":"schedule_occurrence_001","target_ref":{"id":"target_001","version_id":"target_v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"input_ref":{"id":"input_001","version_id":"input_v1","digest":"sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},"authorization_ref":"authorization_001"}

HTTP 202
X-Request-ID: request_001
Cache-Control: no-store
Location: /internal/v1/task-operations/operation_001
Content-Type: application/json

{"code":0,"message":"success","data":{"operation_id":"operation_001","status":"ACCEPTED","task_id":"task_001"}}
```

## 4. 领域专用规则

计划保存不建任务；触发通过任务中心现有受理语义，扩展受信来源时另冻结内部调度受理入参，禁止把调度器伪装成 BFF 员工。

创建默认 DISABLED、generation=1、next_fire_at=null；启用才确定未来发生。CRON 更新必须保持 cron/timezone 同时有效；EVENT 更新不得传 cron/timezone。计划事件唯一键为（租户、环境、plan_id、generation、connection_ref、event_id），时间发生键用 UTC scheduled_at。禁用与派发需由调度权威串行确定先后；已取得派发资格的在途发生须按原任务键查证，不能声称已取消。发生状态 ACCEPTED 必有 task_id 和 operation_id；其他状态可空。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `SchedulePlan` | `plan_id:id,name:short,kind:CRON&#124;EVENT,cron:short&#124;null,timezone:short&#124;null,event_rule_ref:id&#124;null,target_ref:Ref,input_ref:Ref,missed_policy:SKIP&#124;FIRE_ONCE,authorization_ref:id,state:ENABLED&#124;DISABLED,generation:positive_int,next_fire_at:time&#124;null` |
| `Occurrence` | `occurrence_id:id,plan_id:id,generation:positive_int,scheduled_at:time,event_id:id&#124;null,state:PENDING&#124;DISPATCHING&#124;ACCEPTED&#124;SKIPPED&#124;BLOCKED&#124;UNKNOWN,task_id:id&#124;null,operation_id:id&#124;null` |
| `OccurrenceAcceptance` | `event_id:id,occurrences:Occurrence[]` |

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
