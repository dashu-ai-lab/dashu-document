# 大树代码索引模块 API 接口详细设计 V1.0（评审稿）

> **延期候选，非首期接口（2026-12-25）。** 集中索引模块取消首期建设，以下私有索引运行、代次、检索与分析路由不装配、不冻结；既有公开路由仅保留兼容契约记录，退出或兼容策略另行评审，禁止假成功。现行执行侧按需代码理解不新增集中索引 API。

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 研发协作 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树研发协作服务 API 接口详细设计-正式版-V1.0.md>)为准。

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../../01-现行技术方案/模块附件/研发协作/大树代码索引模块技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 研发协作 `dashu-rd` 的代码索引模块。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。

已有公开 `POST /api/v2/repositories/{repository_id}/index-runs` (`startIndexRun`) 返回 TaskAccepted，由任务中心持久受理、然后调用本服务 `/index-runs`；不把其 202 当索引运行已经开始。完整公开字段/报文以现有 OpenAPI 为准。

## 2. 现有公开接口消费契约

本服务没有独立既有公开操作；下列私有候选不得计入已上线或 121 项公开基线。

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/index-runs`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/index-runs`
- 调用方：任务中心受信派发。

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
| `task_id` | Body | `id` | 是 | — |
| `attempt_id` | Body | `id` | 是 | — |
| `repository_ref` | Body | `id` | 是 | — |
| `commit_sha` | Body | `short` | 是 | — |
| `path_prefixes` | Body | `short[]` | 是 | — |
| `parser_profile_ref` | Body | `Ref` | 是 | — |
| `deadline_at` | Body | `time` | 是 | — |
| `dispatch_grant_ref` | Body | `id` | 是 | — |

**响应约定**

成功 HTTP `202`，`data: IndexReceipt`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 只读 Git 权限和确切提交、固定 profile；

原 task/attempt 唯一；

Location=/internal/v1/index-runs/{run_id}。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/index-runs
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-56
Content-Type: application/json
Idempotency-Key: demo-56

{"task_id":"task_id_01","attempt_id":"attempt_id_01","repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","path_prefixes":["src"],"parser_profile_ref":{"id":"parser_profile_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"deadline_at":"2027-01-01T10:00:00Z","dispatch_grant_ref":"dispatch_grant_ref_01"}

HTTP 202
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-56
Location: /internal/v1/index-runs/run_id_01

{"code":0,"message":"success","data":{"run_id":"run_id_01","status":"ACCEPTED","task_id":"task_id_01"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/index-runs
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-56
Content-Type: application/json
Idempotency-Key: demo-56

{"task_id":"task_id_01","attempt_id":"attempt_id_01","repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","path_prefixes":["src"],"parser_profile_ref":{"id":"parser_profile_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"deadline_at":"2027-01-01T10:00:00Z","dispatch_grant_ref":"dispatch_grant_ref_01"}

HTTP 202
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-56
Location: /internal/v1/index-runs/run_id_01

{"code":0,"message":"success","data":{"run_id":"run_id_01","status":"ACCEPTED","task_id":"task_id_01"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `GET /internal/v1/index-runs/{run_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/index-runs/{run_id}`
- 调用方：任务中心/获准 BFF。**行为：** 状态与原索引代次真实读回；SUCCEEDED 仅完整索引。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `run_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: IndexRun`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/index-runs/run_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-57

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-57

{"code":0,"message":"success","data":{"run_id":"run_id_01","task_id":"task_id_01","attempt_id":"attempt_id_01","repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","status":"ACCEPTED","index_version":null,"evidence_ref":null}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/index-runs/run_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-57

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-57

{"code":0,"message":"success","data":{"run_id":"run_id_01","task_id":"task_id_01","attempt_id":"attempt_id_01","repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","status":"ACCEPTED","index_version":null,"evidence_ref":null}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `POST /internal/v1/index-runs/{run_id}/cancellations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/index-runs/{run_id}/cancellations`
- 调用方：任务中心受信取消。**行为：** 阻断后续处理；在途未知不伪造取消完成。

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
| `run_id` | Path | `id` | 是 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: IndexRun`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/index-runs/run_id_01/cancellations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-58
Content-Type: application/json
Idempotency-Key: demo-58

{"reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-58

{"code":0,"message":"success","data":{"run_id":"run_id_01","task_id":"task_id_01","attempt_id":"attempt_id_01","repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","status":"RECOVERY_REQUIRED","index_version":null,"evidence_ref":null}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/index-runs/run_id_01/cancellations
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-58
Content-Type: application/json
Idempotency-Key: demo-58

{"reason":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-58

{"code":0,"message":"success","data":{"run_id":"run_id_01","task_id":"task_id_01","attempt_id":"attempt_id_01","repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","status":"RECOVERY_REQUIRED","index_version":null,"evidence_ref":null}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `GET /internal/v1/repositories/{repository_id}/index-generations`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/repositories/{repository_id}/index-generations`
- 调用方：任务中心/项目服务/获准 BFF。**行为：** 不返回其他 Commit 索引；源 ACL 在线校验。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `repository_id` | Path | `id` | 是 | — |
| `commit_sha` | Query | `short` | 是 | — |
| `cursor` | Query | `cursor` | 否 | — |
| `limit` | Query | `limit` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: Page<IndexGeneration>`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/repositories/repository_id_01/index-generations?commit_sha=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-59

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-59

{"code":0,"message":"success","data":{"items":[],"next_cursor":null}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/repositories/repository_id_01/index-generations?commit_sha=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-59

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-59

{"code":0,"message":"success","data":{"items":[],"next_cursor":null}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.5 `POST /internal/v1/code-searches`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/code-searches`
- 调用方：任务/上下文服务及获准 BFF。**行为：** 只读 POST 无幂等键；逐条源 ACL、绑定提交/索引水位；过期不回退 latest。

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
| `repository_ref` | Body | `id` | 是 | — |
| `commit_sha` | Body | `short` | 是 | — |
| `index_version` | Body | `id` | 是 | — |
| `query` | Body | `text` | 是 | — |
| `path_prefixes` | Body | `short[]` | 是 | — |
| `cursor` | Body | `cursor` | 否 | — |
| `limit` | Body | `limit` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: Page<CodeEvidence>`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/code-searches
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-60
Content-Type: application/json

{"repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","index_version":"index_version_01","query":"评审示例说明","path_prefixes":["src"]}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-60

{"code":0,"message":"success","data":{"items":[],"next_cursor":null}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/code-searches
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-60
Content-Type: application/json

{"repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","index_version":"index_version_01","query":"评审示例说明","path_prefixes":["src"]}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-60

{"code":0,"message":"success","data":{"items":[],"next_cursor":null}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.6 `POST /internal/v1/impact-analyses`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/impact-analyses`
- 调用方：获准研发任务/项目服务。**行为：** 只读 POST；证据分建议修改/联调/待确认；禁止无权跨仓泄密；UNKNOWN 明确表示分析未验证。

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
| `root_service_ref` | Body | `id` | 是 | — |
| `spec_ref` | Body | `Ref` | 是 | — |
| `repository_versions` | Body | `RepositoryVersion[]` | 是 | — |
| `query` | Body | `text` | 是 | — |
| `limit` | Body | `limit` | 否 | — |

**响应约定**

成功 HTTP `200`，`data: ImpactResult`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/impact-analyses
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-61
Content-Type: application/json

{"root_service_ref":"root_service_ref_01","spec_ref":{"id":"spec_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"repository_versions":[{"repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","index_version":"index_version_01"}],"query":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-61

{"code":0,"message":"success","data":{"items":[],"complete":true}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/impact-analyses
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-61
Content-Type: application/json

{"root_service_ref":"root_service_ref_01","spec_ref":{"id":"spec_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"repository_versions":[{"repository_ref":"repository_ref_01","commit_sha":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","index_version":"index_version_01"}],"query":"评审示例说明"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-61

{"code":0,"message":"success","data":{"items":[],"complete":true}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

## 4. 领域专用规则

已有公开 `POST /api/v2/repositories/{repository_id}/index-runs` (`startIndexRun`) 返回 TaskAccepted，由任务中心持久受理、然后调用本服务 `/index-runs`；不把其 202 当索引运行已经开始。完整公开字段/报文以现有 OpenAPI 为准。

索引代次仅在全部已批准路径分析完成、摘要核验成功后 READY。私有 202 的 run_id 与公开 task_id/operation_id 相互独立；任务中心持久保存 run_id 并轮询原 run，按原派发键重试，不能另起索引。取消后只有真实停止才为 CANCELLED，未确认则 RECOVERY_REQUIRED；旧 Commit 不替代确切 Commit。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `IndexReceipt` | `run_id:id,status:ACCEPTED,task_id:id` |
| `IndexRun` | `run_id:id,task_id:id,attempt_id:id,repository_ref:id,commit_sha:short,status:ACCEPTED&#124;RUNNING&#124;SUCCEEDED&#124;FAILED&#124;CANCELLED&#124;RECOVERY_REQUIRED,index_version:id&#124;null,evidence_ref:Ref&#124;null` |
| `IndexGeneration` | `repository_ref:id,commit_sha:short,index_version:id,parser_profile_ref:Ref,status:READY&#124;INVALIDATED,created_at:time` |
| `RepositoryVersion` | `repository_ref:id,commit_sha:short,index_version:id` |
| `CodeEvidence` | `repository_ref:id,commit_sha:short,index_version:id,path:short,start_line:positive_int,end_line:positive_int,symbol:short,kind:DEFINITION&#124;REFERENCE&#124;DEPENDENCY&#124;CONTRACT,confidence:STATIC&#124;VERIFIED&#124;UNKNOWN` |
| `ImpactResult` | `items:ImpactItem[],complete:bool` |
| `ImpactItem` | `service_ref:id,category:MODIFY&#124;REGRESSION&#124;UNCONFIRMED,evidence:CodeEvidence[],reason:text` |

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
