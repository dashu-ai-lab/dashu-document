# 大树AI 评测模块 API 接口详细设计 V1.0（评审稿）

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 资源管理 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树资源管理服务 API 接口详细设计-正式版-V1.0.md>)为准。

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../../01-现行技术方案/模块附件/资源管理/大树AI 评测模块技术方案 V1.0（评审稿）.md>)、[领域服务公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 资源管理 `dashu-resource` 的 AI 评测模块。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。

评测证据不等于审批或发布；数据集/策略新版本通过候选创建及单独版本治理，当前未冻结版本更新入口。

## 2. 现有公开接口消费契约

本服务没有独立既有公开操作；下列私有候选不得计入已上线或 121 项公开基线。

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/evaluation-datasets`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/evaluation-datasets`
- 调用方：BFF 代评测集维护者。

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
| `name` | Body | `short` | 是 | — |
| `samples` | Body | `EvaluationSample[]` | 是 | — |
| `data_policy_ref` | Body | `id` | 是 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `201`，`data: Dataset`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 审查真实样本来源；

固定版本及摘要；

Location=/internal/v1/evaluation-datasets/{dataset_id}?version_id={version_id}。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/evaluation-datasets
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-48
Content-Type: application/json
Idempotency-Key: demo-48

{"name":"示例名称","samples":[{"input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"expected_ref":{"id":"expected_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}],"data_policy_ref":"data_policy_ref_01","reason":"评审示例说明"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-48
Location: /internal/v1/evaluation-datasets/dataset_id_01?version_id=version_id_01

{"code":0,"message":"success","data":{"dataset_id":"dataset_id_01","version_id":"version_id_01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","sample_count":1,"data_policy_ref":"data_policy_ref_01"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/evaluation-datasets
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-48
Content-Type: application/json
Idempotency-Key: demo-48

{"name":"示例名称","samples":[{"input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"expected_ref":{"id":"expected_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}],"data_policy_ref":"data_policy_ref_01","reason":"评审示例说明"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-48
Location: /internal/v1/evaluation-datasets/dataset_id_01?version_id=version_id_01

{"code":0,"message":"success","data":{"dataset_id":"dataset_id_01","version_id":"version_id_01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","sample_count":1,"data_policy_ref":"data_policy_ref_01"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `GET /internal/v1/evaluation-datasets/{dataset_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/evaluation-datasets/{dataset_id}`
- 调用方：BFF/评测执行者。**行为：** 确切不可变版本，不返回敏感样本正文。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `dataset_id` | Path | `id` | 是 | — |
| `version_id` | Query | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: Dataset`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/evaluation-datasets/dataset_id_01?version_id=version_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-49

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-49

{"code":0,"message":"success","data":{"dataset_id":"dataset_id_01","version_id":"version_id_01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","sample_count":1,"data_policy_ref":"data_policy_ref_01"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/evaluation-datasets/dataset_id_01?version_id=version_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-49

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-49

{"code":0,"message":"success","data":{"dataset_id":"dataset_id_01","version_id":"version_id_01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","sample_count":1,"data_policy_ref":"data_policy_ref_01"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.3 `POST /internal/v1/evaluation-policies`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/evaluation-policies`
- 调用方：BFF 代质量负责人。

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
| `name` | Body | `short` | 是 | — |
| `metrics` | Body | `MetricThreshold[]` | 是 | — |
| `judge_ref` | Body | `Ref` | 否 | — |
| `reason` | Body | `text` | 是 | — |

**响应约定**

成功 HTTP `201`，`data: EvaluationPolicy`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 固定阈值与评判器；

受控发布；

Location=/internal/v1/evaluation-policies/{policy_id}?version_id={version_id}。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/evaluation-policies
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-50
Content-Type: application/json
Idempotency-Key: demo-50

{"name":"示例名称","metrics":[{"metric":"accuracy","operator":"GE","value":"0.9","unit":"ratio"}],"reason":"评审示例说明"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-50
Location: /internal/v1/evaluation-policies/policy_id_01?version_id=version_id_01

{"code":0,"message":"success","data":{"policy_id":"policy_id_01","version_id":"version_id_01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","metrics":[{"metric":"accuracy","operator":"GE","value":"0.9","unit":"ratio"}],"judge_ref":null}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/evaluation-policies
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-50
Content-Type: application/json
Idempotency-Key: demo-50

{"name":"示例名称","metrics":[{"metric":"accuracy","operator":"GE","value":"0.9","unit":"ratio"}],"reason":"评审示例说明"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-50
Location: /internal/v1/evaluation-policies/policy_id_01?version_id=version_id_01

{"code":0,"message":"success","data":{"policy_id":"policy_id_01","version_id":"version_id_01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","metrics":[{"metric":"accuracy","operator":"GE","value":"0.9","unit":"ratio"}],"judge_ref":null}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `GET /internal/v1/evaluation-policies/{policy_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/evaluation-policies/{policy_id}`
- 调用方：发布/BFF。**行为：** 精确批准版策略，不读浮动最新。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `policy_id` | Path | `id` | 是 | — |
| `version_id` | Query | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: EvaluationPolicy`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/evaluation-policies/policy_id_01?version_id=version_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-51

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-51

{"code":0,"message":"success","data":{"policy_id":"policy_id_01","version_id":"version_id_01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","metrics":[{"metric":"accuracy","operator":"GE","value":"0.9","unit":"ratio"}],"judge_ref":null}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/evaluation-policies/policy_id_01?version_id=version_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-51

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-51

{"code":0,"message":"success","data":{"policy_id":"policy_id_01","version_id":"version_id_01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","name":"示例名称","metrics":[{"metric":"accuracy","operator":"GE","value":"0.9","unit":"ratio"}],"judge_ref":null}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.5 `POST /internal/v1/evaluation-runs`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/evaluation-runs`
- 调用方：发布模块或获授权的评测调度者。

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
| `candidate_ref` | Body | `Ref` | 是 | — |
| `dependencies` | Body | `Ref[]` | 是 | — |
| `dataset_ref` | Body | `Ref` | 是 | — |
| `policy_ref` | Body | `Ref` | 是 | — |
| `budget_ref` | Body | `id` | 是 | — |
| `deadline_at` | Body | `time` | 是 | — |

**响应约定**

成功 HTTP `202`，`data: EvaluationReceipt`（见类型，字段完整返回；集合字段无项时为 `[]`）。按接口规范 V1.3 §2.1，受理 `data` 必含 `operation_id` 与 `status`：`operation_id` 取同一 `run_id` 原 ID，不新增字段或枚举，`Location` 仍指 `GET /internal/v1/evaluation-runs/{run_id}`。

**行为与补充说明**

**行为：** 持久受理，先核版本与预算；

Location=/internal/v1/evaluation-runs/{run_id}；

实际模型经任务/网关，不能绕过。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/evaluation-runs
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-52
Content-Type: application/json
Idempotency-Key: demo-52

{"candidate_ref":{"id":"candidate_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"dependencies":[],"dataset_ref":{"id":"dataset_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"budget_ref":"budget_ref_01","deadline_at":"2027-01-01T10:00:00Z"}

HTTP 202
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-52
Location: /internal/v1/evaluation-runs/run_id_01

{"code":0,"message":"success","data":{"operation_id":"run_id_01","status":"ACCEPTED"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/evaluation-runs
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-52
Content-Type: application/json
Idempotency-Key: demo-52

{"candidate_ref":{"id":"candidate_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"dependencies":[],"dataset_ref":{"id":"dataset_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"budget_ref":"budget_ref_01","deadline_at":"2027-01-01T10:00:00Z"}

HTTP 202
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-52
Location: /internal/v1/evaluation-runs/run_id_01

{"code":0,"message":"success","data":{"operation_id":"run_id_01","status":"ACCEPTED"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.6 `GET /internal/v1/evaluation-runs/{run_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/evaluation-runs/{run_id}`
- 调用方：发布/获准 BFF。**行为：** 仅完整样本且可信证据可 PASS；UNKNOWN/FAIL 不等于批准。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `run_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: EvaluationRun`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/evaluation-runs/run_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-53

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-53

{"code":0,"message":"success","data":{"run_id":"run_id_01","candidate_ref":{"id":"candidate_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"dataset_ref":{"id":"dataset_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"status":"ACCEPTED","evidence_id":null,"metrics":[]}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/evaluation-runs/run_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-53

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-53

{"code":0,"message":"success","data":{"run_id":"run_id_01","candidate_ref":{"id":"candidate_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"dataset_ref":{"id":"dataset_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"status":"ACCEPTED","evidence_id":null,"metrics":[]}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.7 `POST /internal/v1/evaluation-runs/{run_id}/results`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/evaluation-runs/{run_id}/results`
- 调用方：已受权评测执行。**行为：** 实际样本覆盖与回执核验；服务端计算阈值，不信自报 PASS；原键去重。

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
| `execution_ref` | Body | `id` | 是 | — |
| `attempt_ref` | Body | `id` | 是 | — |
| `sample_results` | Body | `SampleResult[]` | 是 | — |
| `evidence_ref` | Body | `Ref` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: EvaluationRun`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/evaluation-runs/run_id_01/results
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-54
Content-Type: application/json
Idempotency-Key: demo-54

{"execution_ref":"execution_ref_01","attempt_ref":"attempt_ref_01","sample_results":[{"sample_ref":{"id":"sample_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"outcome":"PASS","evidence_ref":{"id":"evidence_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}],"evidence_ref":{"id":"evidence_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-54

{"code":0,"message":"success","data":{"run_id":"run_id_01","candidate_ref":{"id":"candidate_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"dataset_ref":{"id":"dataset_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"status":"UNKNOWN","evidence_id":null,"metrics":[]}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/evaluation-runs/run_id_01/results
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-54
Content-Type: application/json
Idempotency-Key: demo-54

{"execution_ref":"execution_ref_01","attempt_ref":"attempt_ref_01","sample_results":[{"sample_ref":{"id":"sample_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"outcome":"PASS","evidence_ref":{"id":"evidence_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}],"evidence_ref":{"id":"evidence_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-54

{"code":0,"message":"success","data":{"run_id":"run_id_01","candidate_ref":{"id":"candidate_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"dataset_ref":{"id":"dataset_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"status":"UNKNOWN","evidence_id":null,"metrics":[]}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.8 `GET /internal/v1/evaluation-evidence/{evidence_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/evaluation-evidence/{evidence_id}`
- 调用方：发布服务/获准审阅者。**行为：** 复核当前确切候选/数据/策略、撤权与期限；不签批准。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `evidence_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: EvaluationEvidence`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/evaluation-evidence/evidence_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-55

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-55

{"code":0,"message":"success","data":{"evidence_id":"evidence_id_01","candidate_ref":{"id":"candidate_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"dependencies":[],"dataset_ref":{"id":"dataset_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"result_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","result":"UNKNOWN","expires_at":"2027-01-01T09:02:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/evaluation-evidence/evidence_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-55

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-55

{"code":0,"message":"success","data":{"evidence_id":"evidence_id_01","candidate_ref":{"id":"candidate_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"dependencies":[],"dataset_ref":{"id":"dataset_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"result_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","result":"UNKNOWN","expires_at":"2027-01-01T09:02:00Z"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

## 4. 领域专用规则

评测证据不等于审批或发布；数据集/策略新版本通过候选创建及单独版本治理，当前未冻结版本更新入口。

数据集和策略 GET 必传 version_id；创建 Location 必含同一 version_id 查询参数，禁止指向 latest。结果上报绑定原 run、实际执行 attempt 和不可变样本集合；未覆盖完整或结果冲突不可 PASS，重复同参保持原回执。发布服务按 evidence_id 读回并逐项比较 candidate/dependencies/dataset/policy 和有效期，不可用则阻断放行。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `EvaluationSample` | `input_ref:Ref,expected_ref:Ref` |
| `Dataset` | `dataset_id:id,version_id:id,digest:digest,name:short,sample_count:positive_int,data_policy_ref:id` |
| `MetricThreshold` | `metric:short,operator:GE&#124;LE,value:decimal,unit:short` |
| `EvaluationPolicy` | `policy_id:id,version_id:id,digest:digest,name:short,metrics:MetricThreshold[],judge_ref:Ref&#124;null` |
| `EvaluationReceipt` | `operation_id:id（同一 run_id 原 ID）,status:ACCEPTED` |
| `EvaluationRun` | `run_id:id,candidate_ref:Ref,dataset_ref:Ref,policy_ref:Ref,status:ACCEPTED&#124;RUNNING&#124;PASS&#124;FAIL&#124;UNKNOWN,evidence_id:id&#124;null,metrics:MetricResult[]` |
| `SampleResult` | `sample_ref:Ref,outcome:PASS&#124;FAIL&#124;UNKNOWN,evidence_ref:Ref` |
| `MetricResult` | `metric:short,value:decimal&#124;null,unit:short` |
| `EvaluationEvidence` | `evidence_id:id,candidate_ref:Ref,dependencies:Ref[],dataset_ref:Ref,policy_ref:Ref,result_digest:digest,result:PASS&#124;FAIL&#124;UNKNOWN,expires_at:time` |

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
