# Governance API 接口详细设计 V1.2

> **2026-12-25 归档｜仅供历史对照，不再维护为现行契约。** 综合 Governance 已退出目标架构。下文保留拆分前报文、历史接口与迁移证据；其中「目标」「优先适用」等为当时口径，不得作为新服务路由、请求受众、客户端或 OpenAPI 生成依据。现行目标请查阅[领域服务 API 公共约定与索引](<../03-接口与协议/02-服务 API 分册/大树领域服务 API 公共约定-正式版-V1.0.md>)及各独立服务契约。文档归档不表示旧运行链路已停用。


**状态：V1.2 控制面消费者走查修订稿；未发布、未冻结、未通过真实联调。** 内部仍使用 `/internal/v1`。以第 7 章收敛清单和公共约定作为后续设计输入；第 1 章资源目录（14 项）及第 6 章知识访问（2 项）已收敛为独立详细契约（仍待冻结）；第 3 章的调用计量／对账与只读投影已有独立评审契约，第 2、4、5 章和批准后调额旧稿保留供对照，凡被第 7 章替换的字段、路径、示例不再是目标契约，不得直接据此生成客户端或 OpenAPI。

以[总体方案 V3.5](https://www.workbuddy.cn/space/d/atxSH7EnqsiupjQfYGlUQi)的分层和逐跳时序为准。本文是 Governance API（治理领域后端，项目及目录名 `dashu-governance`，位于 `../../dashu-ai-services/governance/dashu-governance`）的接口入口：六个章节对应同一个项目内的六个模块，不是六套独立部署的服务。身份与权限、企业审批及审计是协作依赖，其接入协议保持独立；Harness Worker 和桌面对外 BFF 不在本文范围。

按 V1.2 审查结论分批收敛各模块；第 1、3、6 章的已收敛子集有独立详细契约，其余模块仍待逐个收敛；移交的审批消费、权限切换等外部权威协议仍须独立确认。各章先说明模块边界和结构类型，再逐接口列出请求头、路径、查询、请求体、响应头、响应体和错误；每个接口末尾保留请求、成功与典型错误示例。

### 2026-12-21 工作流引擎演进修订（优先适用）

根据本地[大树总体技术方案 V3.5](<../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>)与[大树工作流引擎技术方案 V1.0](<../01-现行技术方案/大树工作流引擎技术方案-正式版-V1.0.md>)，**移除 Governance 对完整 Dify 的专属运行集成职责，不删除运行与集成通用模块，也不将工作流定义、节点执行或插件运行迁入 Governance。** 第 5.3–5.5 节为被替换的历史草案，不得实施或作为目标 OpenAPI 生成依据；目标契约见 §5.0。本文其他位置的 `DIFY` 引擎/渠道/连接类型、Dify 节点及厂商运行引用仅为旧契约对照，目标工作流执行身份、运行引用与渠道统一采用大树工作流语义，精确枚举与字段经下一轮消费者映射定版。禁止直接重解释历史 DIFY 记录或静默切换执行端。

已有 P0 HARNESS/BACKGROUND/LOCAL、资源目录、审批、额度、计量、知识以及 Git/CI 集成契约继续执行，不因本次方向变更删除。当前 OpenAPI 与实现中的旧枚举须在专项详细契约完成后，与路由、客户端及测试一起收敛；目标工作流按独立引擎契约实施，未通过验证不开放生产入口。

**组织授权与待办判定（2026-12-23 评审补充）：** 权限域按同租户的权威员工、组织引用判权；组织授权只保存组织引用，不为成员生成个人副本。执行时在线匹配个人和当前组织成员关系，调岗只移除来自原组织的授权，独立且仍有效的个人授权不受影响。组织层级是否包含下级须在权威策略中显式约定，不默认递归授权；身份源不可用不使用过期成员关系放行。模板列表、推荐、正式发起按当前主体权限处理；运行继续绑定原员工、已发布定义和当前尝试，不把组织当执行身份。

待办与审批决定复用同一办理资格：按锁定环节规则确定候选范围，按当前权限核对实际办理人；不以是否同部门作为条件。列表、详情及计数同源，权威审批决定和任务协调派发分别幂等。候选权限失效不恢复旧权限，无可办人员不自动放行。

## 公共 HTTP 约定

- 平台协议均未发布，允许在现有主版本直接收敛，不保留旧草案别名。平台接口的资源路径、方法、静态段、路径参数、查询参数及网关解析按全局接口规范 §1.1；第三方原生协议保持其自身约定。协议正文、OpenAPI、服务路由、调用方和测试必须同步后才可冻结。未确认的超时、最大载荷、重放窗口和留存期列为待验，不视作发布基线。
- JSON 响应按[接口与事件设计规范 V1.3](https://www.workbuddy.cn/space/d/rQzSXZ9B5nuzBL2Ug9DNzK)使用 `code:int`、`message:string`、`data:object|null`。成功 `code=0`、`message=success`；失败使用[平台统一错误码 V1.2](https://www.workbuddy.cn/space/d/B5rmyW0wqELQmimlgLn9i9)已登记的六位数字，`data=null`，HTTP 状态不改写为 200。真实身份不以正文或自报头为准。`204` 和 `304` 无响应体。
- `id` 为 1–128 字符的不透明字符串，`time` 为 UTC RFC 3339 字符串，`digest` 为 `sha256:` 加 64 位小写十六进制；`int/int64` 为 JSON 整数。Path/Query 在 HTTP 线上按字符串编码。未明确允许 `null` 的字段不可空；可省略不等于可空。Body 中的业务对象不得附带明文凭据。
- 写命令须重新鉴权后判定幂等：范围含租户、环境、可信调用方和具体操作，原键同输入重放，异参返回 `409002`。写结果未知先查原操作；没拿到业务 ID 才按原环境、原输入和原键查证或重放。重新鉴权、撤权或到期限制优先于旧回执重放。
- 服务所有权不变：桌面走 BFF `/api/v2`，私有领域接口走 `/internal/v1`；`/catalog` 单独定义运行受众。以下示例使用虚构值和占位凭据，不能当作现网地址或联调通过证明。

### 请求、业务关联与审计的公共约定

- `X-Request-ID` 是一次同步请求的关联号。外部请求由可信入口确定并回传；受信任内部跳点在同一次同步调用链透传，入口提前拒绝及 `204/304` 也保留响应头。轮询、重试、跨异步边界的领取和流式重连使用新的请求号；同一写入重放仍使用原 `Idempotency-Key`。请求号不是身份、权限或幂等凭证。
- `traceparent` 用于技术追踪：可信边界校验上下文，缺失、无效或不受信任时重建；每个受控跳点建立独立 Span 并向下一跳注入。异步执行可以开启新 Trace 并链接上游上下文；桌面原生桥和受管 MCP 适配器是明确的传播边界，第三方不支持时在本方适配器记录最后可见的调用和回执，不假定第三方透传。W3C 技术 Trace ID 不等同于审计链标识；既有审计 `trace_id` 的权威含义由审计协议确认，不在本文重定义。
- 受理、执行、适配层调用、计量和关键审计记录的关联不依赖 Span 采样。每个权威模块在产生状态或接受回执时同时持久保存自身记录与必要的上游关联；不能用临时日志替代权威业务状态。记录以可信租户和环境隔离，受限排障访问需授权并留痕；不记录令牌、委托凭证、工具原文或敏感参数。关联保留不得短于适用的业务查证窗口；具体天数和独立审计下游契约未冻结，不作为已满足长期查证的证明。
- 正式对外目标为 `/api/v2`，私有治理目标为 `/internal/v1`，本机演示另标。HTTP 路径匹配但方法不支持时返回无正文 405，带 Allow、X-Request-ID 和 Cache-Control: no-store；未知路由仍是 404001。401 必带 WWW-Authenticate: Bearer。所有适用操作的 OpenAPI 必显式声明可选 traceparent；tracestate 按需要携带且随不可信父链丢弃。结构化日志同时记录 request_id、trace_id、span_id、服务、环境、结果及耗时；执行和回执关联不依赖采样。禁止把追踪元数据当授权或幂等依据。

## 1. 资源目录

治理资源 ID、版本、归属、授权、发布及环境绑定保持原权威和原接口。资源/发布域内统一技术管理适配模块按类型准备 Nacos AI Registry 的 Skill 包/技术版本及适用 MCP、Agent 资源、私有制品库插件、Higress 路由和 Workflow Definition 引用；业务版本与技术版本通过稳定 ID、确切版本、摘要及读回证据关联，不复制技术内容、不新建商品、订阅或消费者模型。技术候选准备不得激活，批准后通过原发布计划及回执生效。运行目录与确切版本解析按当前授权返回受管访问引用，实际包下载、模型、MCP 调用由对应受管入口承担。锁定 Nacos 版本的直连、受控文件读取与下载契约须真实核验后补充下游接口，不改变现有公开路由或将未实现能力视作已接通。

治理层 `resource-catalog`。资源域持有逻辑资源、候选与封存版本；运行目录只聚合已生效且获准的版本。发布活动绑定以发布域为准，不把订阅或登记视为授权。

### 类型与字段约定

资源 REGISTERED/ARCHIVED 与版本 DRAFT/SEALED 分别由资源域拥有。登记只原子创建逻辑资源和初始 DRAFT；封存只锁内容与摘要；审批归审批域，活动绑定和阻断归发布域，授权归权限域。无直接从登记到生效的捷径。资源详情采用 `Resource` 投影；版本采用完整 `Version`（见 §1.4 等）。登记中来源在 `initial_manifest.origin_ref` 内，不使用旧 `spec`、`visibility`、顶层 `origin_ref`；`kind` 与详情分支一致。首期纳入九类资源，MODEL/AGENT/KNOWLEDGE_BASE 与其他类型均须在实际适配通过后开放，WORKER 不开放。清单的来源、内容、关联和类型分支以 §1.2 与版本清单结构为准；CODE 与 SERVICE 独立登记，测试/正式部署分别由发布域环境绑定维护。

资源身份 `(tenant,kind,key)` 唯一；重复登记同键同参重放，同键异参 409002，不同键撞稳定身份 409001，无自动合并。管理修订 `X-Governance-Revision` 只针对资源元数据；版本强 ETag、运行快照强 ETag 与管理修订是不同前置条件，不能互换。

发现、管理、消费分别鉴权。仅发现且可申请为 REQUESTABLE；仅发现不可申请为 NOT_AUTHORIZED；已具消费权但生命周期、阻断或兼容门禁未满足为 BLOCKED；当前授权且已生效、未阻断、兼容才 AVAILABLE，`available=true` 等价于 AVAILABLE。仅发现时敏感字段明确为 null、runtime_refs=[]、compatibility=UNKNOWN，只展示审核过的申请摘要。管理权限不自动生效或消费；不可发现且无独立读取/管理权不返回存在性。依赖源不可用不是业务拒绝：503002（身份/权限）或 503003/504001（其他必需源），不将故障变空列表或可用。

`GET /catalog` 是独立运行受众，不是 `/internal/v1/resources` 的别名；其完整快照与每次调用的授权/租约/额度门禁分离。相关契约独立保存在 `openapi.resource-catalog-v1-review.yaml`（9 个操作）和 `openapi.resource-versions-v1-review.yaml`（5 个操作）。控制面 `1.0.7-review` 仅为消费者投影核对，不是治理 OpenAPI 的跨文件依赖。

### 1.1 可见资源列表：`GET /internal/v1/resources`

**行为：** BFF传可信服务身份及员工委托。发现、管理、消费动作独立。筛选kind和q只依据获准展示字段；按owner/group/origin/status/runtime筛选必须先有相应管理权限，否则403001，不得利用筛选推断隐藏字段。project_ref须获准，environment_ref仅能匹配可信环境，lane_key必须处于授权范围；未给出时取唯一可信上下文，不能推导为通配。available=true等价于AVAILABLE；false为其余可见项。排序按稳定资源ID升序，limit默认50、最大100；游标绑定租户、主体、环境、项目、筛选及稳定候选水位，每页重新验权；撤权条目不返回，游标错范围/过期400003。授权源失败503002，发布/兼容事实无法取得503003或504001，不用空列表冒充正常。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |

**Path 参数**

无。

**Query 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| kind | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 否/不可空 | 资源类别 |
| status | REGISTERED / ARCHIVED | 否/不可空 | 权威状态 |
| q | string 1–256字符 | 否/不可空 | 获准展示字段的检索词 |
| project_ref | string 1–128字符 | 否/不可空 | 项目引用；不得扩大授权 |
| environment_ref | string 1–128字符 | 否/不可空 | 可信环境 |
| lane_key | string 1–128字符 | 否/不可空 | 可信泳道 |
| available | boolean | 否/不可空 | 是否当前获准且生效可用 |
| access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 否/不可空 | 发现/消费投影状态 |
| compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 否/不可空 | 目标引擎兼容性 |
| runtime_ref | string 1–128字符 | 否/不可空 | 按行为约束 |
| owner_ref | string 1–128字符 | 否/不可空 | 获准负责人引用 |
| group_ref | string 1–128字符 | 否/不可空 | 组织引用 |
| origin_ref | string 1–128字符 | 否/不可空 | 权威来源引用 |
| cursor | string 1–2048字符 | 否/不可空 | 不透明范围绑定游标 |
| limit | integer 1–100 | 否/不可空 | 每页条数，默认50最大100 |

**Request Body**

不发送 Body。

**Response Headers：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | ResourceList | 是/不可空 | 成功负载；失败null |
| data.items | Resource[] ≤100 | 是/不可空 | 授权结果集合 |
| data.items[].id | string 1–128字符 | 是/不可空 | 权威对象ID |
| data.items[].kind | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| data.items[].key | string 1–128字符 / null | 是/可空 | 租户及类型内稳定登记键 |
| data.items[].name | string 1–256字符 | 是/不可空 | 显示名称 |
| data.items[].description | string 1–4096字符 | 是/不可空 | 授权展示摘要或清单说明 |
| data.items[].owner_ref | string 1–128字符 / null | 是/可空 | 获准负责人引用 |
| data.items[].group_ref | string 1–128字符 / null | 是/可空 | 组织引用 |
| data.items[].project_ref | string 1–128字符 / null | 是/可空 | 项目引用；不得扩大授权 |
| data.items[].origin_ref | string 1–128字符 / null | 是/可空 | 权威来源引用 |
| data.items[].risk_level | LOW / MEDIUM / HIGH / null | 是/可空 | 治理风险等级 |
| data.items[].status | REGISTERED / ARCHIVED | 是/不可空 | 权威状态 |
| data.items[].allowed_actions | string 1–128字符[] ≤100 | 是/不可空 | 当前有权动作提示，不是授权票据 |
| data.items[].active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的活动版本 |
| data.items[].access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.items[].compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.items[].runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |
| data.next_cursor | string 1–2048字符 / null | 是/可空 | 下一页游标，无下一页为null |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
GET /internal/v1/resources HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001

HTTP/1.1 200
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: no-store

{"code":0,"message":"success","data":{"items":[{"id":"id_001","kind":"MCP","key":null,"name":"示例名称","description":"示例说明","owner_ref":null,"group_ref":null,"project_ref":null,"origin_ref":null,"risk_level":null,"status":"REGISTERED","allowed_actions":["resource.access.request"],"active_version_id":null,"access_state":"REQUESTABLE","compatibility":"UNKNOWN","runtime_refs":[]}],"next_cursor":null}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

### 1.2 登记资源与初始草稿：`POST /internal/v1/resources`

**行为：** 仅受权登记者可代表获准owner/group/project登记。kind与initial_manifest.details.kind一致；首期九类登记目标，尚未接通的类型关闭时409001，WORKER或未知kind非法。验证权威来源、内容摘要、关联双方版本、同租户ACL；SERVICE仅关联独立CODE版本，独立测试/生产部署由发布绑定持有；引用不授予权限。按租户+kind+稳定key（大小写敏感，按ID约束. 不做静默大小写转换）唯一，资源REGISTERED、初始DRAFT及幂等回执/关联审计意图同一持久事务；不得初建活动绑定。201 Location指私有详情，不表示封存、审批、发布或消费授权。不同键同身份冲突409001；同键异参409002；原键同输入重新验权后返回原201及原Location，若旧回执字段已失去读取权限则拒绝而不是泄露。未知结果在已确认保留窗口内沿原键恢复，超期或未知期限人工查证。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| Idempotency-Key | string 16–128字符 | 是/不可空 | 按公共协议 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| Content-Type | application/json | 是/不可空 | JSON正文 |

**Path 参数**

无。

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| kind | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| key | string 1–128字符 | 是/不可空 | 租户及类型内稳定登记键 |
| name | string 1–256字符 | 是/不可空 | 显示名称 |
| owner_ref | string 1–128字符 | 是/不可空 | 获准负责人引用 |
| group_ref | string 1–128字符 | 否/不可空 | 组织引用 |
| project_ref | string 1–128字符 | 否/不可空 | 项目引用；不得扩大授权 |
| risk_level | LOW / MEDIUM / HIGH | 是/不可空 | 治理风险等级 |
| initial_manifest | ResourceManifest | 是/不可空 | 完整初始草稿清单 |
| initial_manifest.origin_ref | string 1–128字符 | 是/不可空 | 权威来源引用 |
| initial_manifest.content_ref | Ref | 是/不可空 | 锁定制品/内容引用 |
| initial_manifest.content_ref.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.content_ref.version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.content_ref.digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.description | string 1–4096字符 | 是/不可空 | 授权展示摘要或清单说明 |
| initial_manifest.relations | Relation[] ≤100 | 是/不可空 | 锁定关联版本 |
| initial_manifest.relations[].resource_id | string 1–128字符 | 是/不可空 | 资源ID |
| initial_manifest.relations[].version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.relations[].purpose | string 1–256字符 | 是/不可空 | 关联用途 |
| initial_manifest.details | ResourceDetails | 是/不可空 | kind匹配的严格分支 |
| initial_manifest.details.(MCPDetails).kind | MCP | 是/不可空 | 资源类别 |
| initial_manifest.details.(MCPDetails).protocol_version | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(MCPDetails).endpoint_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(MCPDetails).tool_keys | string 1–128字符[] ≤100 | 是/不可空 | 精确授权工具键集合 |
| initial_manifest.details.(SkillDetails).kind | SKILL | 是/不可空 | 资源类别 |
| initial_manifest.details.(SkillDetails).package_ref | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(SkillDetails).package_ref.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(SkillDetails).package_ref.version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(SkillDetails).package_ref.digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(SkillDetails).runtime_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(SkillDetails).dependency_refs | Ref[] ≤100 | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| initial_manifest.details.(SkillDetails).dependency_refs[].id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(SkillDetails).dependency_refs[].version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(SkillDetails).dependency_refs[].digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(PluginDetails).kind | PLUGIN | 是/不可空 | 资源类别 |
| initial_manifest.details.(PluginDetails).package_ref | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(PluginDetails).package_ref.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(PluginDetails).package_ref.version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(PluginDetails).package_ref.digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(PluginDetails).host_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(PluginDetails).interface_version | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(PluginDetails).dependency_refs | Ref[] ≤100 | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| initial_manifest.details.(PluginDetails).dependency_refs[].id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(PluginDetails).dependency_refs[].version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(PluginDetails).dependency_refs[].digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(CodeDetails).kind | CODE | 是/不可空 | 资源类别 |
| initial_manifest.details.(CodeDetails).repository_id | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(CodeDetails).path | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(CodeDetails).commit_sha | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(CodeDetails).function_description | string 1–4096字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(CodeDetails).review_binding_ref | string 1–128字符 | 否/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ServiceDetails).kind | SERVICE | 是/不可空 | 资源类别 |
| initial_manifest.details.(ServiceDetails).service_key | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ServiceDetails).function_description | string 1–4096字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ServiceDetails).code_relations | Relation[] ≤100 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ServiceDetails).code_relations[].resource_id | string 1–128字符 | 是/不可空 | 资源ID |
| initial_manifest.details.(ServiceDetails).code_relations[].version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(ServiceDetails).code_relations[].purpose | string 1–256字符 | 是/不可空 | 关联用途 |
| initial_manifest.details.(WorkflowDetails).kind | WORKFLOW | 是/不可空 | 资源类别 |
| initial_manifest.details.(WorkflowDetails).definition_ref | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(WorkflowDetails).definition_ref.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(WorkflowDetails).definition_ref.version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(WorkflowDetails).definition_ref.digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(WorkflowDetails).input_schema_ref | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(WorkflowDetails).input_schema_ref.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(WorkflowDetails).input_schema_ref.version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(WorkflowDetails).input_schema_ref.digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(WorkflowDetails).approval_policy_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(WorkflowDetails).dependency_refs | Ref[] ≤100 | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| initial_manifest.details.(WorkflowDetails).dependency_refs[].id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(WorkflowDetails).dependency_refs[].version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(WorkflowDetails).dependency_refs[].digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(ModelDetails).kind | MODEL | 是/不可空 | 资源类别 |
| initial_manifest.details.(ModelDetails).logical_model_id | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ModelDetails).capabilities | string 1–128字符[] ≤100 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ModelDetails).route_refs | string 1–128字符[] ≤100 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ModelDetails).data_class | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ModelDetails).quota_policy_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).kind | AGENT | 是/不可空 | 资源类别 |
| initial_manifest.details.(AgentDetails).entry_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).protocol | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).io_schema_ref | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).io_schema_ref.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(AgentDetails).io_schema_ref.version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(AgentDetails).io_schema_ref.digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(AgentDetails).dependency_refs | Ref[] ≤100 | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| initial_manifest.details.(AgentDetails).dependency_refs[].id | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(AgentDetails).dependency_refs[].version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(AgentDetails).dependency_refs[].digest | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(AgentDetails).permission_bound_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).budget_policy_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).kind | KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| initial_manifest.details.(KnowledgeDetails).source_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).dataset_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).environment_ref | string 1–128字符 | 是/不可空 | 可信环境 |
| initial_manifest.details.(KnowledgeDetails).data_scope_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).data_class | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).policy_ref | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |

**Response Headers：HTTP 201**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Location | string | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | Resource | 是/不可空 | 成功负载；失败null |
| data.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| data.kind | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| data.key | string 1–128字符 / null | 是/可空 | 租户及类型内稳定登记键 |
| data.name | string 1–256字符 | 是/不可空 | 显示名称 |
| data.description | string 1–4096字符 | 是/不可空 | 授权展示摘要或清单说明 |
| data.owner_ref | string 1–128字符 / null | 是/可空 | 获准负责人引用 |
| data.group_ref | string 1–128字符 / null | 是/可空 | 组织引用 |
| data.project_ref | string 1–128字符 / null | 是/可空 | 项目引用；不得扩大授权 |
| data.origin_ref | string 1–128字符 / null | 是/可空 | 权威来源引用 |
| data.risk_level | LOW / MEDIUM / HIGH / null | 是/可空 | 治理风险等级 |
| data.status | REGISTERED / ARCHIVED | 是/不可空 | 权威状态 |
| data.allowed_actions | string 1–128字符[] ≤100 | 是/不可空 | 当前有权动作提示，不是授权票据 |
| data.active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的活动版本 |
| data.access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 当前业务状态或确认输入不允许操作 |
| 409 | 409002 | 同一幂等键对应的请求内容不一致 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库确认不可用 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
POST /internal/v1/resources HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001
Content-Type: application/json
Idempotency-Key: demo-command-000001

{"kind":"MCP","key":"key_001","name":"示例名称","owner_ref":"owner_ref_001","risk_level":"LOW","initial_manifest":{"origin_ref":"origin_ref_001","content_ref":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"description":"示例说明","relations":[{"resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"details":{"kind":"MCP","protocol_version":"示例名称","endpoint_ref":"endpoint_ref_001","tool_keys":["tool_keys_001"]}}}

HTTP/1.1 201
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: no-store
Location: /internal/v1/resources/id_001

{"code":0,"message":"success","data":{"id":"id_001","kind":"MCP","key":"key_001","name":"示例名称","description":"示例说明","owner_ref":"owner_ref_001","group_ref":null,"project_ref":null,"origin_ref":"origin_ref_001","risk_level":"LOW","status":"REGISTERED","allowed_actions":["resource.read","resource.edit"],"active_version_id":null,"access_state":"NOT_AUTHORIZED","compatibility":"UNKNOWN","runtime_refs":[]}}

HTTP/1.1 409
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":409002,"message":"同一幂等键对应的请求内容不一致","data":null}
```

### 1.3 资源详情：`GET /internal/v1/resources/{resource_id}`

**行为：** 不可发现且无独立管理/读取授权的资源统一404001；可发现但无消费/管理权仅返回审核过的申请摘要；key、owner_ref、group_ref、project_ref、origin_ref、risk_level、active_version_id为null，runtime_refs为空，compatibility=UNKNOWN，不返回治理修订。管理者按字段权限读；只有可编辑或移交时返回X-Governance-Revision。该修订是局部治理前置条件，不表示整个聚合详情或版本的ETag。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| resource_id | string 1–128字符 | 是/不可空 | 资源ID |

**Query 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| environment_ref | string 1–128字符 | 否/不可空 | 可信环境 |
| lane_key | string 1–128字符 | 否/不可空 | 可信泳道 |

**Request Body**

不发送 Body。

**Response Headers：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| X-Governance-Revision | string 1–128字符 | 条件/不可空 | 资源域治理修订；不是 HTTP ETag；详情仅在可编辑或移交时返回。 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | Resource | 是/不可空 | 成功负载；失败null |
| data.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| data.kind | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| data.key | string 1–128字符 / null | 是/可空 | 租户及类型内稳定登记键 |
| data.name | string 1–256字符 | 是/不可空 | 显示名称 |
| data.description | string 1–4096字符 | 是/不可空 | 授权展示摘要或清单说明 |
| data.owner_ref | string 1–128字符 / null | 是/可空 | 获准负责人引用 |
| data.group_ref | string 1–128字符 / null | 是/可空 | 组织引用 |
| data.project_ref | string 1–128字符 / null | 是/可空 | 项目引用；不得扩大授权 |
| data.origin_ref | string 1–128字符 / null | 是/可空 | 权威来源引用 |
| data.risk_level | LOW / MEDIUM / HIGH / null | 是/可空 | 治理风险等级 |
| data.status | REGISTERED / ARCHIVED | 是/不可空 | 权威状态 |
| data.allowed_actions | string 1–128字符[] ≤100 | 是/不可空 | 当前有权动作提示，不是授权票据 |
| data.active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的活动版本 |
| data.access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
GET /internal/v1/resources/resource_id_001 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001

HTTP/1.1 200
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: no-store
X-Governance-Revision: gov_rev_001

{"code":0,"message":"success","data":{"id":"resource_id_001","kind":"MCP","key":"key_001","name":"示例名称","description":"示例说明","owner_ref":"owner_ref_001","group_ref":null,"project_ref":null,"origin_ref":"origin_ref_001","risk_level":"LOW","status":"REGISTERED","allowed_actions":["resource.read","resource.edit"],"active_version_id":null,"access_state":"NOT_AUTHORIZED","compatibility":"UNKNOWN","runtime_refs":[]}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

### 1.4 创建候选版本：`POST /internal/v1/resources/{resource_id}/versions`

**直接调用方：** 控制面 BFF，携带可信委托执行管理命令，不直连数据库。

**行为：** 创建新的 DRAFT 版本。manifest 是完整治理清单；可选 base_version_id 只记录已核验的同资源基线，不隐式合并清单，也不接受跨资源基线。201 只表示版本已持久创建，Location 指向 §1.9 同资源新版本。 幂等、审计及写入查证适用本章「资源版本写入公共约定」。

**Request Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| Authorization | 治理 Bearer 短期服务凭据 | 是 | 否 | — | 治理专用受众，不接收桌面令牌 |
| Content-Type | application/json | 是 | 否 | — | 请求编码 |
| traceparent | string | 否 | 否 | — | 仅可信父链接续 |
| Idempotency-Key | string（16–128 字符） | 是 | 否 | — | 写操作原键；结果未知保留原键 |
| X-Request-ID | string（1–128 字符） | 否 | 否 | — | 本次请求关联号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工办理时须有签名委托或等效可信绑定 |

**Path 参数**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| resource_id | string（1–128 字符） | 是 | 否 | — | 资源 ID |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| base_version_id | string（1–128 字符） | 否 | 否 | — | 同资源基线；省略不隐式继承 |
| manifest | ResourceManifest | 是 | 否 | — | 完整清单，字段详见「版本读回清单结构」 |

**Response Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| X-Request-ID | string（1–128 字符） | 是 | 否 | — | 本次请求关联号 |
| Cache-Control | no-store | 是 | 否 | — | no-store |
| Location | string | 是 | 否 | — | 仅创建，指向 §1.9 私有同版本读取 |
| ETag | string | 是 | 否 | — | 原回执或当前版本的强 ETag |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| X-Operation-ID | ID | 写失败且已分配、授权可见时 | 否 | — | 原命令，仅查证，不进入失败体 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**Response Body：HTTP 201**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| code | 0 | 是 | 否 | — | 成功码 |
| message | success | 是 | 否 | — | 成功说明 |
| data | object | 是 | 否 | — | 权威版本快照 |
| data.id | string（1–128 字符） | 是 | 否 | — | 版本 ID |
| data.resource_id | string（1–128 字符） | 是 | 否 | — | 所属资源 ID |
| data.state | DRAFT | 是 | 否 | — | 创建和编辑固定 DRAFT，封存固定 SEALED |
| data.digest | string | 是 | 否 | — | 资源域计算并核实的 SHA-256 摘要 |
| data.manifest | ResourceManifest | 是 | 否 | — | 完整清单，字段详见「版本读回清单结构」 |
| data.registration_approval_id | string（1–128 字符） / null | 是 | 是 | — | 独立登记审批引用，无则为 null |

**错误响应**

| HTTP 状态 | 数字码 | 条件 |
|---|---|---|
| 400 | `400001` | 请求结构不合法 |
| 400 | `400002` | 缺必填参数或请求头 |
| 400 | `400003` | 参数值不合法 |
| 401 | `401001` | 凭据缺失或无效 |
| 401 | `401002` | 凭据已确认过期 |
| 403 | `403001` | 对象或动作权限不足 |
| 404 | `404001` | 对象不存在或不可见 |
| 409 | `409001` | 当前业务状态或确认输入不允许操作 |
| 409 | `409002` | 同一幂等键对应的请求内容不一致 |
| 429 | `429002` | 请求频率超限 |
| 500 | `500001` | 服务内部异常 |
| 502 | `502001` | 上游响应不符合契约 |
| 503 | `503001` | 所需数据库确认不可用 |
| 503 | `503002` | 身份或权限依赖不可用 |
| 503 | `503003` | 必需依赖不可用 |
| 503 | `503004` | 服务容量耗尽 |
| 504 | `504001` | 等待上游超时 |

失败体 `data=null`。

**示例**

**请求**

```http
POST /internal/v1/resources/resource_id_001/versions HTTP/1.1
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-vw1
Idempotency-Key: example-write-version-key-01
Content-Type: application/json

{"manifest":{"origin_ref":"origin_ref_001","content_ref":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"description":"示例说明","relations":[{"resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"details":{"kind":"MCP","protocol_version":"示例名称","endpoint_ref":"endpoint_ref_001","tool_keys":["tool_keys_001"]}}}
```

**成功响应**

```http
HTTP/1.1 201 Created
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-vw1
ETag: "version-r1"
Location: /internal/v1/resources/resource_id_001/versions/version_id_001

{"code":0,"message":"success","data":{"id":"version_id_001","resource_id":"resource_id_001","state":"DRAFT","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","manifest":{"origin_ref":"origin_ref_001","content_ref":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"description":"示例说明","relations":[{"resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"details":{"kind":"MCP","protocol_version":"示例名称","endpoint_ref":"endpoint_ref_001","tool_keys":["tool_keys_001"]}},"registration_approval_id":null}}
```

**典型错误响应**

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-vw1

{"code":409002,"message":"同一幂等键对应的请求内容不一致","data":null}
```

### 1.5 封存候选版本：`POST /internal/v1/resources/{resource_id}/versions/{version_id}/seal`

**直接调用方：** 控制面 BFF，携带可信委托执行管理命令，不直连数据库。

**行为：** 仅 DRAFT 可封存；reason 是操作说明。资源域对当前草稿和权威事实计算摘要，不接收客户端 digest；返回同一版本 ID 和 SEALED。需要登记审批时引用可确认的独立审批事实，不得编造已通过；所需前置事实无法确认时不得返回封存成功。封存不修改发布绑定、不激活环境，也不等于审批通过。 幂等、审计及写入查证适用本章「资源版本写入公共约定」。

**Request Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| Authorization | 治理 Bearer 短期服务凭据 | 是 | 否 | — | 治理专用受众，不接收桌面令牌 |
| Content-Type | application/json | 是 | 否 | — | 请求编码 |
| traceparent | string | 否 | 否 | — | 仅可信父链接续 |
| Idempotency-Key | string（16–128 字符） | 是 | 否 | — | 写操作原键；结果未知保留原键 |
| If-Match | string | 是 | 否 | — | 读取 §1.9 返回的单个强 ETag；缺失 400002，弱标签、通配符或多个值 400003 |
| X-Request-ID | string（1–128 字符） | 否 | 否 | — | 本次请求关联号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工办理时须有签名委托或等效可信绑定 |

**Path 参数**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| resource_id | string（1–128 字符） | 是 | 否 | — | 资源 ID |
| version_id | string（1–128 字符） | 是 | 否 | — | 所属资源内的版本 ID |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| reason | string（1–4096 字符） | 是 | 否 | — | 封存事项说明，由审计按最小必要记录 |

**Response Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| X-Request-ID | string（1–128 字符） | 是 | 否 | — | 本次请求关联号 |
| Cache-Control | no-store | 是 | 否 | — | no-store |
| ETag | string | 是 | 否 | — | 原回执或当前版本的强 ETag |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| X-Operation-ID | ID | 写失败且已分配、授权可见时 | 否 | — | 原命令，仅查证，不进入失败体 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**Response Body：HTTP 200**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| code | 0 | 是 | 否 | — | 成功码 |
| message | success | 是 | 否 | — | 成功说明 |
| data | object | 是 | 否 | — | 权威版本快照 |
| data.id | string（1–128 字符） | 是 | 否 | — | 版本 ID |
| data.resource_id | string（1–128 字符） | 是 | 否 | — | 所属资源 ID |
| data.state | SEALED | 是 | 否 | — | 创建和编辑固定 DRAFT，封存固定 SEALED |
| data.digest | string | 是 | 否 | — | 资源域计算并核实的 SHA-256 摘要 |
| data.manifest | ResourceManifest | 是 | 否 | — | 完整清单，字段详见「版本读回清单结构」 |
| data.registration_approval_id | string（1–128 字符） / null | 是 | 是 | — | 独立登记审批引用，无则为 null |

**错误响应**

| HTTP 状态 | 数字码 | 条件 |
|---|---|---|
| 400 | `400001` | 请求结构不合法 |
| 400 | `400002` | 缺必填参数或请求头 |
| 400 | `400003` | 参数值不合法 |
| 401 | `401001` | 凭据缺失或无效 |
| 401 | `401002` | 凭据已确认过期 |
| 403 | `403001` | 对象或动作权限不足 |
| 404 | `404001` | 对象不存在或不可见 |
| 404 | `404002` | 允许披露的资源版本不存在 |
| 409 | `409001` | 当前业务状态或确认输入不允许操作 |
| 409 | `409002` | 同一幂等键对应的请求内容不一致 |
| 412 | `412001` | If-Match与当前版本不一致 |
| 429 | `429002` | 请求频率超限 |
| 500 | `500001` | 服务内部异常 |
| 502 | `502001` | 上游响应不符合契约 |
| 503 | `503001` | 所需数据库确认不可用 |
| 503 | `503002` | 身份或权限依赖不可用 |
| 503 | `503003` | 必需依赖不可用 |
| 503 | `503004` | 服务容量耗尽 |
| 504 | `504001` | 等待上游超时 |

失败体 `data=null`。

**示例**

**请求**

```http
POST /internal/v1/resources/resource_id_001/versions/version_id_001/seal HTTP/1.1
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-vw3
Idempotency-Key: example-write-version-key-03
If-Match: "version-r2"
Content-Type: application/json

{"reason":"示例说明"}
```

**成功响应**

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-vw3
ETag: "version-r3"

{"code":0,"message":"success","data":{"id":"version_id_001","resource_id":"resource_id_001","state":"SEALED","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","manifest":{"origin_ref":"origin_ref_001","content_ref":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"description":"示例说明","relations":[{"resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"details":{"kind":"MCP","protocol_version":"示例名称","endpoint_ref":"endpoint_ref_001","tool_keys":["tool_keys_001"]}},"registration_approval_id":null}}
```

**典型错误响应**

```http
HTTP/1.1 412 Precondition Failed
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-vw3

{"code":412001,"message":"If-Match与当前版本不一致","data":null}
```

### 1.6 解析封存依赖：`GET /internal/v1/versions/{version_id}/dependencies`

**行为：** version_id为租户内唯一版本标识，发布域或受管装配调用者须能读取根版本与全部锁定依赖。只接受SEALED；DRAFT返回409001。返回去重、确定排序的传递依赖闭包，全为锁定的resource_id/version_id；根digest来自封存版本，不以当前活动版本替换。根或任一依赖不可见404001，已知无操作权限403001，权限源失败503002；源不可验证或依赖不一致不得返回部分成功。此接口不声明运行可用或授权。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 按公共协议 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| version_id | string 1–128字符 | 是/不可空 | 租户内唯一根版本标识 |

**Query 参数**

无。

**Request Body**

不发送 Body。

**Response Headers：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | DependencySnapshot | 是/不可空 | 成功负载；失败null |
| data.version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| data.dependency_refs | object[] | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| data.dependency_refs[].resource_id | string 1–128字符 | 是/不可空 | 资源ID |
| data.dependency_refs[].version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| data.digest | string | 是/不可空 | 权威SHA-256摘要 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 404 | 404002 | 允许披露的资源版本不存在 |
| 409 | 409001 | 当前业务状态或确认输入不允许操作 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
GET /internal/v1/versions/version_id_001/dependencies HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001

HTTP/1.1 200
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: no-store

{"code":0,"message":"success","data":{"version_id":"version_id_001","dependency_refs":[],"digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

### 1.7 独立运行目录完整快照：`GET /catalog`

**行为：** 独立运行受众，拒绝管理/BFF令牌；HARNESS 须受管设备及可信本人/任务绑定，WORKFLOW 须核验实际节点、运行和当前尝试，不接受自报个人身份。环境取身份，project_ref只能收窄可信范围，泳道取唯一可信上下文；无法确定则拒绝。逐项核对REGISTERED、确切SEALED摘要、适用登记批准、发布域活动绑定/代次及全部必需目标实际核验、未阻断、引擎兼容、依赖和授权。MCP只列获准tool_keys，空工具不列；其他类型tool_keys=[]；CODE不进入运行目录。SERVICE/AGENT等仅有已生效的受管能力适配才列。无直连地址、令牌、原生配置。capability_ref是不可转让的定位引用而非能力凭据。目录只是完整选择快照，不证明调用成功/预算充分；装配锁确切版本/摘要，入口逐物理调用再验权、租约、活动版本/代次、阻断、参数与预占。旧选择不得绕行或自动升级。If-None-Match仅接受单个强ETag；每次先重验可信身份、当前授权、绑定与阻断、引擎兼容、依赖和权限修订，取得一致快照后才比较；匹配同一范围返回304无正文，否则200完整替换。ETag绑定可信租户/主体/执行上下文/设备或应用/环境/项目/泳道/引擎、授权修订及每项绑定代次和规范化表示；按resource_id/version_id/capability_ref及工具键排序；变化期间有界复读，不能证明一致则503003；源失败不得304、不得伪造200空表或使用旧目录新装配。只允许同一受管会话私有缓存及每次重新验证；切换身份/环境或撤权清除旧选择。缓存的已运行会话不豁免入口重验。快照过大按503004拒绝，不截断、不提供增量日志。 MODEL条目同时提供display_name、稳定logical_model_id、能力代码、可选执行模式及基础runtime_config_ref；resource_id/version_id/digest仍指封存资源。目录仅展示当前可消费项；管理发现或申请权限不等于消费。模型投影不可用不得把未确认模型列为可调用；同范围重验且完整表示相同才304，字段及基础配置变更都影响ETag。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 独立运行受众 |
| traceparent | string | 否/不可空 | 按公共协议 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| If-None-Match | string | 否/不可空 | 同一可信范围的一个强ETag；不接受通配或列表 |

**Path 参数**

无。

**Query 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| engine | HARNESS / WORKFLOW | 是/不可空 | 与运行受众相符 |
| project_ref | string 1–128字符 | 否/不可空 | 只能收窄可信项目范围 |

**Request Body**

不发送 Body。

**Response Headers：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | private, no-cache, must-revalidate | 是/不可空 | 按行为约束 |
| ETag | string | 是/不可空 | 按行为约束 |
| Vary | Authorization, X-Task-Delegation | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | CatalogSnapshot | 是/不可空 | 成功负载；失败null |
| data.engine | HARNESS / WORKFLOW | 是/不可空 | 目标执行引擎 |
| data.environment_ref | string 1–128字符 | 是/不可空 | 可信环境 |
| data.lane_key | string 1–128字符 | 是/不可空 | 可信泳道 |
| data.project_ref | string 1–128字符 / null | 是/可空 | 项目引用；不得扩大授权 |
| data.policy_revision | string 1–128字符 | 是/不可空 | 本快照授权策略修订 |
| data.items | CatalogItem[] | 是/不可空 | 授权结果集合 |
| data.items[].(ModelCatalogItem).resource_id | string 1–128字符 | 是/不可空 | 资源ID |
| data.items[].(ModelCatalogItem).version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| data.items[].(ModelCatalogItem).digest | string | 是/不可空 | 权威SHA-256摘要 |
| data.items[].(ModelCatalogItem).display_name | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| data.items[].(ModelCatalogItem).binding_id | string 1–128字符 | 是/不可空 | 发布权威绑定 |
| data.items[].(ModelCatalogItem).binding_generation | integer 0–9007199254740991 | 是/不可空 | 活动绑定代次 |
| data.items[].(ModelCatalogItem).capability_ref | string 1–128字符 | 是/不可空 | 受管能力定位引用，非凭据 |
| data.items[].(ModelCatalogItem).kind | MODEL | 是/不可空 | 资源类别 |
| data.items[].(ModelCatalogItem).tool_keys | string 1–128字符[] ≤0 | 是/不可空 | 精确授权工具键集合 |
| data.items[].(ModelCatalogItem).logical_model_id | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| data.items[].(ModelCatalogItem).capabilities | string 1–128字符[] ≤100 | 是/不可空 | 受该字段类型及权威来源限制 |
| data.items[].(ModelCatalogItem).execution_modes | LOCAL / BACKGROUND[] ≤2 | 是/不可空 | 受该字段类型及权威来源限制 |
| data.items[].(ModelCatalogItem).runtime_config_ref | RuntimeConfigRef | 是/不可空 | 受该字段类型及权威来源限制 |
| data.items[].(ModelCatalogItem).runtime_config_ref.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| data.items[].(ModelCatalogItem).runtime_config_ref.version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| data.items[].(ModelCatalogItem).runtime_config_ref.digest | string | 是/不可空 | 权威SHA-256摘要 |
| data.items[].(McpCatalogItem).resource_id | string 1–128字符 | 是/不可空 | 资源ID |
| data.items[].(McpCatalogItem).version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| data.items[].(McpCatalogItem).digest | string | 是/不可空 | 权威SHA-256摘要 |
| data.items[].(McpCatalogItem).display_name | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| data.items[].(McpCatalogItem).binding_id | string 1–128字符 | 是/不可空 | 发布权威绑定 |
| data.items[].(McpCatalogItem).binding_generation | integer 0–9007199254740991 | 是/不可空 | 活动绑定代次 |
| data.items[].(McpCatalogItem).capability_ref | string 1–128字符 | 是/不可空 | 受管能力定位引用，非凭据 |
| data.items[].(McpCatalogItem).kind | MCP | 是/不可空 | 资源类别 |
| data.items[].(McpCatalogItem).tool_keys | string 1–128字符[] ≤100 | 是/不可空 | 精确授权工具键集合 |
| data.items[].(OtherCatalogItem).resource_id | string 1–128字符 | 是/不可空 | 资源ID |
| data.items[].(OtherCatalogItem).version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| data.items[].(OtherCatalogItem).digest | string | 是/不可空 | 权威SHA-256摘要 |
| data.items[].(OtherCatalogItem).display_name | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| data.items[].(OtherCatalogItem).binding_id | string 1–128字符 | 是/不可空 | 发布权威绑定 |
| data.items[].(OtherCatalogItem).binding_generation | integer 0–9007199254740991 | 是/不可空 | 活动绑定代次 |
| data.items[].(OtherCatalogItem).capability_ref | string 1–128字符 | 是/不可空 | 受管能力定位引用，非凭据 |
| data.items[].(OtherCatalogItem).kind | SKILL / PLUGIN / SERVICE / WORKFLOW / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| data.items[].(OtherCatalogItem).tool_keys | string 1–128字符[] ≤0 | 是/不可空 | 精确授权工具键集合 |

HTTP 304：X-Request-ID、ETag、Cache-Control、Vary 均必填；无正文、无JSON信封。

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 404 | 404002 | 允许披露的资源版本不存在 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
GET /catalog?engine=HARNESS HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001

HTTP/1.1 200
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: private, no-cache, must-revalidate
ETag: "catalog-001"
Vary: Authorization, X-Task-Delegation

{"code":0,"message":"success","data":{"engine":"HARNESS","environment_ref":"test","lane_key":"main","project_ref":null,"policy_revision":"policy_001","items":[{"resource_id":"res_model","version_id":"model_v3","digest":"sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","kind":"MODEL","display_name":"企业通用模型","binding_id":"binding_model","binding_generation":2,"capability_ref":"cap_model","tool_keys":[],"logical_model_id":"logical_model_001","capabilities":["CHAT","TOOL_CALLING"],"execution_modes":["LOCAL","BACKGROUND"],"runtime_config_ref":{"id":"runtime_config_001","version_id":"runtime_config_v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"}},{"resource_id":"res_orders","version_id":"ver_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","kind":"MCP","display_name":"订单查询","binding_id":"binding_001","binding_generation":1,"capability_ref":"cap_orders","tool_keys":["orders.read"]}]}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

```http
GET /catalog?engine=HARNESS HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_003
If-None-Match: "catalog-001"

HTTP/1.1 304 Not Modified
X-Request-ID: req_003
ETag: "catalog-001"
Cache-Control: private, no-cache, must-revalidate
Vary: Authorization, X-Task-Delegation
```

**与控制面 V1.0.10-review 对接：** Governance 私有能力 `ResolveRuntimeConfig` 接收基础模型引用、确切 Skill/MCP/插件和工具选集、执行模式、引擎和项目；从调用方凭据校验主体及环境/泳道，复核发布、权限和依赖，将生效版本、摘要、代次和工具范围固化，返回 `effective_runtime_config_ref`。同资源不重复选择，禁止自动加工具、换版或扩大权限。接口接入须由治理、任务、身份团队联调确认；本文不增加桌面或身份域路由。

### 版本读回清单结构

适用 §1.8–§1.9，ID 限 ASCII 字母、数字和 `_.:-`。

**ResourceManifest**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| origin_ref | string 1–128 | 是 | 否 | — | 权威来源引用 |
| content_ref | Ref | 是 | 否 | — | 精确内容引用 |
| description | string 1–4096 | 是 | 否 | — | 版本说明 |
| relations | Relation[] ≤100 | 是 | 否 | — | 治理关系引用 |
| details | ResourceDetails | 是 | 否 | — | 按 kind 匹配唯一分支 |

**Ref**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| id | string 1–128 | 是 | 否 | — | 记录 ID |
| version_id | string 1–128 | 是 | 否 | — | 精确版本 ID |
| digest | string | 是 | 否 | — | sha256: 加 64 位小写十六进制 |

**Relation**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| resource_id | string 1–128 | 是 | 否 | — | 资源 ID |
| version_id | string 1–128 | 是 | 否 | — | 精确版本 ID |
| purpose | string 1–256 | 是 | 否 | — | 该记录的治理字段 |

**MCPDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | MCP | 是 | 否 | — | 该记录的治理字段 |
| protocol_version | string 1–256 | 是 | 否 | — | 该记录的治理字段 |
| endpoint_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| tool_keys | string 1–128[] ≤100 | 是 | 否 | — | 该记录的治理字段 |

**SkillDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | SKILL | 是 | 否 | — | 该记录的治理字段 |
| package_ref | Ref | 是 | 否 | — | 该记录的治理字段 |
| runtime_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| dependency_refs | Ref[] ≤100 | 是 | 否 | — | 该记录的治理字段 |

**PluginDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | PLUGIN | 是 | 否 | — | 该记录的治理字段 |
| package_ref | Ref | 是 | 否 | — | 该记录的治理字段 |
| host_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| interface_version | string 1–256 | 是 | 否 | — | 该记录的治理字段 |
| dependency_refs | Ref[] ≤100 | 是 | 否 | — | 该记录的治理字段 |

**CodeDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | CODE | 是 | 否 | — | 该记录的治理字段 |
| repository_id | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| path | string 1–256 | 是 | 否 | — | 该记录的治理字段 |
| commit_sha | string 1–256 | 是 | 否 | — | 该记录的治理字段 |
| function_description | string 1–4096 | 是 | 否 | — | 该记录的治理字段 |
| review_binding_ref | string 1–128 | 否 | 否 | — | 该记录的治理字段 |

**ServiceDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | SERVICE | 是 | 否 | — | 该记录的治理字段 |
| service_key | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| function_description | string 1–4096 | 是 | 否 | — | 该记录的治理字段 |
| code_relations | Relation[] ≤100 | 是 | 否 | — | 该记录的治理字段 |

**WorkflowDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | WORKFLOW | 是 | 否 | — | 该记录的治理字段 |
| definition_ref | Ref | 是 | 否 | — | 该记录的治理字段 |
| input_schema_ref | Ref | 是 | 否 | — | 该记录的治理字段 |
| approval_policy_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| dependency_refs | Ref[] ≤100 | 是 | 否 | — | 该记录的治理字段 |

**ModelDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | MODEL | 是 | 否 | — | 该记录的治理字段 |
| logical_model_id | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| capabilities | string 1–128[] ≤100 | 是 | 否 | — | 该记录的治理字段 |
| route_refs | string 1–128[] ≤100 | 是 | 否 | — | 该记录的治理字段 |
| data_class | string 1–256 | 是 | 否 | — | 该记录的治理字段 |
| quota_policy_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |

**AgentDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | AGENT | 是 | 否 | — | 该记录的治理字段 |
| entry_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| protocol | string 1–256 | 是 | 否 | — | 该记录的治理字段 |
| io_schema_ref | Ref | 是 | 否 | — | 该记录的治理字段 |
| dependency_refs | Ref[] ≤100 | 是 | 否 | — | 该记录的治理字段 |
| permission_bound_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| budget_policy_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |

**KnowledgeDetails**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| kind | KNOWLEDGE_BASE | 是 | 否 | — | 该记录的治理字段 |
| source_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| dataset_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| environment_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| data_scope_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |
| data_class | string 1–256 | 是 | 否 | — | 该记录的治理字段 |
| policy_ref | string 1–128 | 是 | 否 | — | 该记录的治理字段 |

### 1.8 资源版本列表：`GET /internal/v1/resources/{resource_id}/versions`

**直接调用方：** 控制面 BFF，通过可信员工身份访问治理管理接口。

**行为与查证：** 按当前管理读取权限重新验权。按创建顺序倒序，以版本 ID 为稳定决胜键。游标绑定主体、租户、环境、资源、state、有效 limit 和首屏水位；已获准时篡改、跨条件使用返回 400003。只有获准而无命中才返回空列表。 不使用幂等键；失败用新请求号重查。未采样也应能按请求号查对象、授权结论和结果；不记录清单正文、游标原值或凭据。

**Request Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| Authorization | 治理 Bearer | 是 | 否 | — | 治理短期服务凭据，不接收桌面令牌 |
| traceparent | string | 否 | 否 | — | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string | 否 | 否 | — | 可信同步请求号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工访问须有可验证委托或等效身份绑定 |

**Path 参数**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| resource_id | string 1–128 | 是 | 否 | — | 资源 ID |

**Query 参数**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| state | DRAFT / SEALED | 否 | 否 | — | 版本状态，不表示发布已生效 |
| cursor | string 1–2048 | 否 | 否 | — | 由前页返回 |
| limit | integer 1–100 | 否 | 否 | 50 | 单页上限 |

**Request Body**

不发送。

**Response Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| X-Request-ID | string 1–128 | 是 | 否 | — | 本次同步请求号 |
| Cache-Control | no-store | 是 | 否 | — | 禁止缓存 |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**Response Body：HTTP 200**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| code | 0 | 是 | 否 | — | 成功码 |
| message | success | 是 | 否 | — | 成功说明 |
| data | object | 是 | 否 | — | 权威结果 |
| data.items | Version[] ≤100 | 是 | 否 | — | 获准版本，不超过有效 limit |
| data.next_cursor | string 1–2048 / null | 是 | 是 | — | 不透明下页游标，无则 null |
| data.items[].id | string 1–128 | 是 | 否 | — | 记录 ID |
| data.items[].resource_id | string 1–128 | 是 | 否 | — | 资源 ID |
| data.items[].state | DRAFT / SEALED | 是 | 否 | — | 版本状态，不表示发布已生效 |
| data.items[].digest | string | 是 | 否 | — | sha256: 加 64 位小写十六进制 |
| data.items[].manifest | ResourceManifest | 是 | 否 | — | 完整治理清单，不含凭据 |
| data.items[].registration_approval_id | string 1–128 / null | 是 | 是 | — | 独立审批引用，无则 null |

清单子字段见「版本读回清单结构」。

**错误响应**

| HTTP 状态 | 数字码 | 条件 |
|---|---|---|
| 400 | `400001` | 请求结构不合法 |
| 400 | `400002` | 缺必填参数或请求头 |
| 400 | `400003` | 参数值不合法 |
| 401 | `401001` | 凭据缺失或无效 |
| 401 | `401002` | 凭据已确认过期 |
| 403 | `403001` | 对象或动作权限不足 |
| 404 | `404001` | 对象不存在或不可见 |
| 429 | `429002` | 请求频率超限 |
| 500 | `500001` | 服务内部异常 |
| 502 | `502001` | 上游响应不符合契约 |
| 503 | `503002` | 身份或权限依赖不可用 |
| 503 | `503003` | 必需依赖不可用 |
| 503 | `503004` | 服务容量耗尽 |
| 504 | `504001` | 等待上游超时 |

错误体 `data=null`。

**示例**

**请求**

```http
GET /internal/v1/resources/resource_001/versions?state=DRAFT&limit=50 HTTP/1.1
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-rv1
```

**成功响应**

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-rv1

{"code":0,"message":"success","data":{"items":[{"id":"id_001","resource_id":"resource_001","state":"DRAFT","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","manifest":{"origin_ref":"origin_ref_001","content_ref":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"description":"示例说明","relations":[{"resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"details":{"kind":"MCP","protocol_version":"示例名称","endpoint_ref":"endpoint_ref_001","tool_keys":["tool_keys_001"]}},"registration_approval_id":null}],"next_cursor":null}}
```

**典型错误响应**

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-rv1

{"code":400003,"message":"参数值不合法","data":null}
```

### 1.9 资源版本详情：`GET /internal/v1/resources/{resource_id}/versions/{version_id}`

**直接调用方：** 控制面 BFF，通过可信员工身份访问治理管理接口。

**行为与查证：** 按资源与版本组合查找并重新验权，不可披露使用 404001；仅允许探知版本存在性时使用 404002。详情返回强 ETag，不支持 304。 不使用幂等键；失败用新请求号重查。未采样也应能按请求号查对象、授权结论和结果；不记录清单正文、游标原值或凭据。

**Request Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| Authorization | 治理 Bearer | 是 | 否 | — | 治理短期服务凭据，不接收桌面令牌 |
| traceparent | string | 否 | 否 | — | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string | 否 | 否 | — | 可信同步请求号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工访问须有可验证委托或等效身份绑定 |

**Path 参数**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| resource_id | string 1–128 | 是 | 否 | — | 资源 ID |
| version_id | string 1–128 | 是 | 否 | — | 精确版本 ID |

**Query 参数**

无。

**Request Body**

不发送。

**Response Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| X-Request-ID | string 1–128 | 是 | 否 | — | 本次同步请求号 |
| Cache-Control | no-store | 是 | 否 | — | 禁止缓存 |
| ETag | string | 是 | 否 | — | 强校验值，供后续写入使用 |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**Response Body：HTTP 200**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| code | 0 | 是 | 否 | — | 成功码 |
| message | success | 是 | 否 | — | 成功说明 |
| data | object | 是 | 否 | — | 权威结果 |
| data.id | string 1–128 | 是 | 否 | — | 记录 ID |
| data.resource_id | string 1–128 | 是 | 否 | — | 资源 ID |
| data.state | DRAFT / SEALED | 是 | 否 | — | 版本状态，不表示发布已生效 |
| data.digest | string | 是 | 否 | — | sha256: 加 64 位小写十六进制 |
| data.manifest | ResourceManifest | 是 | 否 | — | 完整治理清单，不含凭据 |
| data.registration_approval_id | string 1–128 / null | 是 | 是 | — | 独立审批引用，无则 null |

清单子字段见「版本读回清单结构」。

**错误响应**

| HTTP 状态 | 数字码 | 条件 |
|---|---|---|
| 400 | `400001` | 请求结构不合法 |
| 400 | `400002` | 缺必填参数或请求头 |
| 400 | `400003` | 参数值不合法 |
| 401 | `401001` | 凭据缺失或无效 |
| 401 | `401002` | 凭据已确认过期 |
| 403 | `403001` | 对象或动作权限不足 |
| 404 | `404001` | 对象不存在或不可见 |
| 404 | `404002` | 允许披露的资源版本不存在 |
| 429 | `429002` | 请求频率超限 |
| 500 | `500001` | 服务内部异常 |
| 502 | `502001` | 上游响应不符合契约 |
| 503 | `503002` | 身份或权限依赖不可用 |
| 503 | `503003` | 必需依赖不可用 |
| 503 | `503004` | 服务容量耗尽 |
| 504 | `504001` | 等待上游超时 |

错误体 `data=null`。

**示例**

**请求**

```http
GET /internal/v1/resources/resource_001/versions/version_id_001 HTTP/1.1
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-rv2
```

**成功响应**

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-rv2
ETag: "rev-1"

{"code":0,"message":"success","data":{"id":"version_id_001","resource_id":"resource_001","state":"DRAFT","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","manifest":{"origin_ref":"origin_ref_001","content_ref":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"description":"示例说明","relations":[{"resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"details":{"kind":"MCP","protocol_version":"示例名称","endpoint_ref":"endpoint_ref_001","tool_keys":["tool_keys_001"]}},"registration_approval_id":null}}
```

**典型错误响应**

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-rv2

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 1.10 编辑候选版本：`PATCH /internal/v1/resources/{resource_id}/versions/{version_id}`

**直接调用方：** 控制面 BFF，携带可信委托执行管理命令，不直连数据库。

**行为：** 仅 DRAFT 可用完整 manifest 替换，不是字段合并；原子校验来源、内容引用和关联。返回同一版本 ID、DRAFT 状态和当前强 ETag。首次命令头有效但修订不匹配返回 412001；修订匹配而版本已封存返回 409001。 幂等、审计及写入查证适用本章「资源版本写入公共约定」。

**Request Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| Authorization | 治理 Bearer 短期服务凭据 | 是 | 否 | — | 治理专用受众，不接收桌面令牌 |
| Content-Type | application/json | 是 | 否 | — | 请求编码 |
| traceparent | string | 否 | 否 | — | 仅可信父链接续 |
| Idempotency-Key | string（16–128 字符） | 是 | 否 | — | 写操作原键；结果未知保留原键 |
| If-Match | string | 是 | 否 | — | 读取 §1.9 返回的单个强 ETag；缺失 400002，弱标签、通配符或多个值 400003 |
| X-Request-ID | string（1–128 字符） | 否 | 否 | — | 本次请求关联号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工办理时须有签名委托或等效可信绑定 |

**Path 参数**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| resource_id | string（1–128 字符） | 是 | 否 | — | 资源 ID |
| version_id | string（1–128 字符） | 是 | 否 | — | 所属资源内的版本 ID |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| manifest | ResourceManifest | 是 | 否 | — | 完整清单，字段详见「版本读回清单结构」 |

**Response Headers**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| X-Request-ID | string（1–128 字符） | 是 | 否 | — | 本次请求关联号 |
| Cache-Control | no-store | 是 | 否 | — | no-store |
| ETag | string | 是 | 否 | — | 原回执或当前版本的强 ETag |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| X-Operation-ID | ID | 写失败且已分配、授权可见时 | 否 | — | 原命令，仅查证，不进入失败体 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**Response Body：HTTP 200**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
|---|---|---|---|---|---|
| code | 0 | 是 | 否 | — | 成功码 |
| message | success | 是 | 否 | — | 成功说明 |
| data | object | 是 | 否 | — | 权威版本快照 |
| data.id | string（1–128 字符） | 是 | 否 | — | 版本 ID |
| data.resource_id | string（1–128 字符） | 是 | 否 | — | 所属资源 ID |
| data.state | DRAFT | 是 | 否 | — | 创建和编辑固定 DRAFT，封存固定 SEALED |
| data.digest | string | 是 | 否 | — | 资源域计算并核实的 SHA-256 摘要 |
| data.manifest | ResourceManifest | 是 | 否 | — | 完整清单，字段详见「版本读回清单结构」 |
| data.registration_approval_id | string（1–128 字符） / null | 是 | 是 | — | 独立登记审批引用，无则为 null |

**错误响应**

| HTTP 状态 | 数字码 | 条件 |
|---|---|---|
| 400 | `400001` | 请求结构不合法 |
| 400 | `400002` | 缺必填参数或请求头 |
| 400 | `400003` | 参数值不合法 |
| 401 | `401001` | 凭据缺失或无效 |
| 401 | `401002` | 凭据已确认过期 |
| 403 | `403001` | 对象或动作权限不足 |
| 404 | `404001` | 对象不存在或不可见 |
| 404 | `404002` | 允许披露的资源版本不存在 |
| 409 | `409001` | 当前业务状态或确认输入不允许操作 |
| 409 | `409002` | 同一幂等键对应的请求内容不一致 |
| 412 | `412001` | If-Match与当前版本不一致 |
| 429 | `429002` | 请求频率超限 |
| 500 | `500001` | 服务内部异常 |
| 502 | `502001` | 上游响应不符合契约 |
| 503 | `503001` | 所需数据库确认不可用 |
| 503 | `503002` | 身份或权限依赖不可用 |
| 503 | `503003` | 必需依赖不可用 |
| 503 | `503004` | 服务容量耗尽 |
| 504 | `504001` | 等待上游超时 |

失败体 `data=null`。

**示例**

**请求**

```http
PATCH /internal/v1/resources/resource_id_001/versions/version_id_001 HTTP/1.1
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-vw2
Idempotency-Key: example-write-version-key-02
If-Match: "version-r1"
Content-Type: application/json

{"manifest":{"origin_ref":"origin_ref_001","content_ref":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"description":"示例说明","relations":[{"resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"details":{"kind":"MCP","protocol_version":"示例名称","endpoint_ref":"endpoint_ref_001","tool_keys":["tool_keys_001"]}}}
```

**成功响应**

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-vw2
ETag: "version-r2"

{"code":0,"message":"success","data":{"id":"version_id_001","resource_id":"resource_id_001","state":"DRAFT","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","manifest":{"origin_ref":"origin_ref_001","content_ref":{"id":"id_001","version_id":"version_001","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"description":"示例说明","relations":[{"resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"details":{"kind":"MCP","protocol_version":"示例名称","endpoint_ref":"endpoint_ref_001","tool_keys":["tool_keys_001"]}},"registration_approval_id":null}}
```

**典型错误响应**

```http
HTTP/1.1 412 Precondition Failed
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-vw2

{"code":412001,"message":"If-Match与当前版本不一致","data":null}
```

### 资源版本写入公共约定

认证并重验当前对象与动作权限，校验请求结构和必填头，再在权威资源域定位原幂等记录。作用域为租户、环境、可信调用方及受托主体、命令和目标；摘要绑定规范化目标、Body 及原 If-Match（若适用），不含追踪头。已获准的同键同参返回原结果及原 Location／ETag，本次 X-Request-ID 仍为新请求号，不再用当前 ETag 或状态拦截原回执；同键异参 409002。首次写入在同一并发边界比较修订、校验状态并保存变更及稳定回执。敏感写审计意图无法确认时不变更。

未确认写入结果时，记录原请求号、目标及已分配且授权可见的 X-Operation-ID，供资源域查证；读取 §1.9 仅确认当前事实，不能单凭对象状态确认某条命令。未取得可确认回执且仍在已公布保留窗口内，以原环境、原正文、原 If-Match 和原键恢复；窗口未知或已过期则转资源域人工核对，不自动换键或新建操作。本批不新增公开操作查询接口。

日志与持久关联至少能区分首次请求与重放，并把 `X-Request-ID` 关联到授权可见的原操作、资源与版本、新旧修订及审计引用；不记录原幂等键、令牌或清单正文。技术采样关闭仍须能查证。实际幂等保留窗口及来源、审批依赖的能力仍待冻结。

| 固定报文走查 | 预期协议结果 |
|---|---|
| 创建并 GET 返回的 Location | 201 指向 §1.9；无并发变更时同一版本 ID、DRAFT 和强 ETag；外部 BFF 只映射到其 `/api/v2` 受权读取。 |
| 编辑时旧 ETag 加新键；重放原请求加原键 | 新写 412001；授权有效的同键同参重放原回执，不二次写入；改正文或原条件后复用同键 409002。 |
| 编辑与封存并发使用同一个强 ETag | 同一修订只允许一条首次变更获胜；另一条不得覆盖，旧修订 412001。以当前 ETag 编辑已封存版本则 409001。 |
| 封存成功，随后查运行目录 | 版本 SEALED，但既有发布绑定不变，不因封存加入运行目录。 |
| 成功回执丢失，重试前撤权 | 不返回原回执、不执行第二次；授权有效且在保留窗口内才按原键恢复。 |

### 版本读回固定报文走查

| 场景 | 预期 |
|---|---|
| 列表再按同一资源和版本查详情 | 无变更时事实一致；详情返回强 ETag。 |
| 当前获准但无匹配 | 200、空 items、next_cursor=null。 |
| 篡改或改变游标条件；limit=101 | 已授权时返回 400003，不静默换页。 |
| 首屏后撤权；拿其他资源的版本 ID 查详情 | 重新验权，不泄露隐藏对象。 |
| 权限依赖故障；无技术采样 | 前者 503002 失败关闭；后者仍可凭请求号查。 |

候选版本创建的 `Location` 指向 §1.9；写入看本章已收敛契约，`/catalog` 另行评审。

### 1.11 编辑治理元数据：`PATCH /internal/v1/resources/{resource_id}`

**行为：** 只接受非空PATCH name/risk_level，拒绝owner、key、kind、origin、状态和环境绑定写入。首次在权威资源事务中原子比较If-Governance-Revision；旧修订412001，匹配但状态冲突409001。改风险触发旧批准/权限重新核查；权限与发布入口在复核完成前不新增有效授权。命令重放先重新鉴权，再查原键回执，不以新修订拒绝已完成的同参重放；变更修订或请求内容算异参409002。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| Idempotency-Key | string 16–128字符 | 是/不可空 | 按公共协议 |
| If-Governance-Revision | string 1–128字符 | 是/不可空 | 与资源域当前修订原子比较；缺失400002，不匹配412001 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| Content-Type | application/json | 是/不可空 | JSON正文 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| resource_id | string 1–128字符 | 是/不可空 | 资源ID |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| name | string 1–256字符 | 否/不可空 | 显示名称 |
| risk_level | LOW / MEDIUM / HIGH | 否/不可空 | 治理风险等级 |

**Response Headers：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| X-Governance-Revision | string 1–128字符 | 是/不可空 | 资源域治理修订；不是 HTTP ETag；详情仅在可编辑或移交时返回。 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | Resource | 是/不可空 | 成功负载；失败null |
| data.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| data.kind | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| data.key | string 1–128字符 / null | 是/可空 | 租户及类型内稳定登记键 |
| data.name | string 1–256字符 | 是/不可空 | 显示名称 |
| data.description | string 1–4096字符 | 是/不可空 | 授权展示摘要或清单说明 |
| data.owner_ref | string 1–128字符 / null | 是/可空 | 获准负责人引用 |
| data.group_ref | string 1–128字符 / null | 是/可空 | 组织引用 |
| data.project_ref | string 1–128字符 / null | 是/可空 | 项目引用；不得扩大授权 |
| data.origin_ref | string 1–128字符 / null | 是/可空 | 权威来源引用 |
| data.risk_level | LOW / MEDIUM / HIGH / null | 是/可空 | 治理风险等级 |
| data.status | REGISTERED / ARCHIVED | 是/不可空 | 权威状态 |
| data.allowed_actions | string 1–128字符[] ≤100 | 是/不可空 | 当前有权动作提示，不是授权票据 |
| data.active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的活动版本 |
| data.access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 当前业务状态或确认输入不允许操作 |
| 409 | 409002 | 同一幂等键对应的请求内容不一致 |
| 412 | 412001 | If-Match与当前版本不一致 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库确认不可用 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
PATCH /internal/v1/resources/resource_id_001 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001
Content-Type: application/json
Idempotency-Key: demo-command-000001
If-Governance-Revision: gov_rev_001

{"name":"新示例名称"}

HTTP/1.1 200
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: no-store
X-Governance-Revision: gov_rev_002

{"code":0,"message":"success","data":{"id":"resource_id_001","kind":"MCP","key":"key_001","name":"新示例名称","description":"示例说明","owner_ref":"owner_ref_001","group_ref":null,"project_ref":null,"origin_ref":"origin_ref_001","risk_level":"LOW","status":"REGISTERED","allowed_actions":["resource.read","resource.edit"],"active_version_id":null,"access_state":"NOT_AUTHORIZED","compatibility":"UNKNOWN","runtime_refs":[]}}

HTTP/1.1 409
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":409002,"message":"同一幂等键对应的请求内容不一致","data":null}
```

### 1.12 双向资源关系：`GET /internal/v1/resources/{resource_id}/relations`

**行为：** 本端及相关端资源/版本均须可读；隐匿其他端点，不泄露条数、名称或ID。version_id限定本端版本，缺省按所有授权版本查；无权或不存在的指定版本统一404001。方向相对本端，OUTBOUND为本端引用对端，INBOUND为对端引用本端；不得用依赖关系自动授予权限。按(direction,local_version_id,resource_id,version_id,purpose)稳定排序并按共同游标规则分页。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| resource_id | string 1–128字符 | 是/不可空 | 资源ID |

**Query 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| version_id | string 1–128字符 | 否/不可空 | 确切版本ID |
| cursor | string 1–2048字符 | 否/不可空 | 不透明范围绑定游标 |
| limit | integer 1–100 | 否/不可空 | 每页条数，默认50最大100 |

**Request Body**

不发送 Body。

**Response Headers：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | RelationViewList | 是/不可空 | 成功负载；失败null |
| data.items | RelationView[] ≤100 | 是/不可空 | 授权结果集合 |
| data.items[].direction | OUTBOUND / INBOUND | 是/不可空 | 相对本端的引用方向 |
| data.items[].local_version_id | string 1–128字符 | 是/不可空 | 本端确切版本 |
| data.items[].resource_id | string 1–128字符 | 是/不可空 | 资源ID |
| data.items[].version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| data.items[].purpose | string 1–256字符 | 是/不可空 | 关联用途 |
| data.next_cursor | string 1–2048字符 / null | 是/可空 | 下一页游标，无下一页为null |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
GET /internal/v1/resources/resource_id_001/relations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001

HTTP/1.1 200
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: no-store

{"code":0,"message":"success","data":{"items":[{"direction":"OUTBOUND","local_version_id":"local_version_001","resource_id":"resource_001","version_id":"version_001","purpose":"示例名称"}],"next_cursor":null}}

HTTP/1.1 403
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":403001,"message":"对象或动作权限不足","data":null}
```

### 1.13 申请负责人移交：`POST /internal/v1/resources/{resource_id}/transfers`

**行为：** 资源移交申请不改变归属；校验当前转出权限、新负责人可接收、当前治理修订与归属。审批输入由资源域规范化并锁定租户、资源、旧/新负责人、基线修订和理由。只有确认审批域持久建立原审批后返回200 Approval；BFF在其自身/approvals读取路径使用201 Location。审批域失败或结果未知沿原命令和确定性申请键核对，不再创建第二份申请。审批域具体创建/消费契约仍须独立收敛。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| Idempotency-Key | string 16–128字符 | 是/不可空 | 按公共协议 |
| If-Governance-Revision | string 1–128字符 | 是/不可空 | 与资源域当前修订原子比较；缺失400002，不匹配412001 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| Content-Type | application/json | 是/不可空 | JSON正文 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| resource_id | string 1–128字符 | 是/不可空 | 资源ID |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| new_owner_ref | string 1–128字符 | 是/不可空 | 拟接收负责人 |
| reason | string 1–4096字符 | 是/不可空 | 操作原因 |

**Response Headers：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | Approval | 是/不可空 | 成功负载；失败null |
| data.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| data.object_id | string 1–128字符 | 是/不可空 | 审批对象ID |
| data.object_version | string 1–128字符 | 是/不可空 | 审批对象基线版本 |
| data.input_digest | string | 是/不可空 | 审批锁定输入摘要 |
| data.action | string 1–128字符 | 是/不可空 | 审批动作 |
| data.status | PENDING / APPROVED / RETURNED / WITHDRAWN / EXPIRED | 是/不可空 | 权威状态 |
| data.expires_at | string | 是/不可空 | 权威期限 |
| data.allowed_actions | string 1–128字符[] ≤100 | 是/不可空 | 当前有权动作提示，不是授权票据 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 当前业务状态或确认输入不允许操作 |
| 409 | 409002 | 同一幂等键对应的请求内容不一致 |
| 412 | 412001 | If-Match与当前版本不一致 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库确认不可用 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
POST /internal/v1/resources/resource_id_001/transfers HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001
Content-Type: application/json
Idempotency-Key: demo-command-000001
If-Governance-Revision: gov_rev_001

{"new_owner_ref":"new_owner_ref_001","reason":"示例说明"}

HTTP/1.1 200
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: no-store

{"code":0,"message":"success","data":{"id":"approval_001","object_id":"resource_id_001","object_version":"gov_rev_001","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","action":"resource.transfer","status":"PENDING","expires_at":"2026-12-19T12:00:00Z","allowed_actions":["approval.read"]}}

HTTP/1.1 409
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":409002,"message":"同一幂等键对应的请求内容不一致","data":null}
```

### 1.14 办理负责人移交：`POST /internal/v1/resources/{resource_id}/transfer-fulfillments`

**行为：** 仅经批准的资源移交才办理；资源域读取审批权威内容，比对审批ID、摘要、原基线及当前具名授权，原子校验修订，先持久登记消费意图，用同一业务消费ID核对批准消费；不因HTTP键变化再次消费。确认消费并完成原子归属更新与审计后才返回200及新修订。旧权限/批准按新归属修订复核，权威入口在切换未确认期间拒绝受影响的新操作。未知保持原操作待核对；审批消费与权限域切换真实契约另待冻结。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| Idempotency-Key | string 16–128字符 | 是/不可空 | 按公共协议 |
| If-Governance-Revision | string 1–128字符 | 是/不可空 | 与资源域当前修订原子比较；缺失400002，不匹配412001 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| Content-Type | application/json | 是/不可空 | JSON正文 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| resource_id | string 1–128字符 | 是/不可空 | 资源ID |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| approval_id | string 1–128字符 | 是/不可空 | 原审批ID |
| input_digest | string | 是/不可空 | 审批锁定输入摘要 |

**Response Headers：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| X-Governance-Revision | string 1–128字符 | 是/不可空 | 资源域治理修订；不是 HTTP ETag；详情仅在可编辑或移交时返回。 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**Response Body**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
|---|---|---|---|
| code | 0 | 是/不可空 | 同步返回码，成功0 |
| message | success | 是/不可空 | 安全展示文本，成功success |
| data | Resource | 是/不可空 | 成功负载；失败null |
| data.id | string 1–128字符 | 是/不可空 | 权威对象ID |
| data.kind | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| data.key | string 1–128字符 / null | 是/可空 | 租户及类型内稳定登记键 |
| data.name | string 1–256字符 | 是/不可空 | 显示名称 |
| data.description | string 1–4096字符 | 是/不可空 | 授权展示摘要或清单说明 |
| data.owner_ref | string 1–128字符 / null | 是/可空 | 获准负责人引用 |
| data.group_ref | string 1–128字符 / null | 是/可空 | 组织引用 |
| data.project_ref | string 1–128字符 / null | 是/可空 | 项目引用；不得扩大授权 |
| data.origin_ref | string 1–128字符 / null | 是/可空 | 权威来源引用 |
| data.risk_level | LOW / MEDIUM / HIGH / null | 是/可空 | 治理风险等级 |
| data.status | REGISTERED / ARCHIVED | 是/不可空 | 权威状态 |
| data.allowed_actions | string 1–128字符[] ≤100 | 是/不可空 | 当前有权动作提示，不是授权票据 |
| data.active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的活动版本 |
| data.access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 当前业务状态或确认输入不允许操作 |
| 409 | 409002 | 同一幂等键对应的请求内容不一致 |
| 412 | 412001 | If-Match与当前版本不一致 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库确认不可用 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**完整报文示例（虚构值，非真实联调）**

```http
POST /internal/v1/resources/resource_id_001/transfer-fulfillments HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_001
Content-Type: application/json
Idempotency-Key: demo-command-000001
If-Governance-Revision: gov_rev_001

{"approval_id":"approval_001","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}

HTTP/1.1 200
Content-Type: application/json
X-Request-ID: req_001
Cache-Control: no-store
X-Governance-Revision: gov_rev_002

{"code":0,"message":"success","data":{"id":"resource_id_001","kind":"MCP","key":"key_001","name":"示例名称","description":"示例说明","owner_ref":"new_owner_ref_001","group_ref":null,"project_ref":null,"origin_ref":"origin_ref_001","risk_level":"LOW","status":"REGISTERED","allowed_actions":["resource.read","resource.edit"],"active_version_id":null,"access_state":"NOT_AUTHORIZED","compatibility":"UNKNOWN","runtime_refs":[]}}

HTTP/1.1 409
Content-Type: application/json
X-Request-ID: req_002
Cache-Control: no-store

{"code":409002,"message":"同一幂等键对应的请求内容不一致","data":null}
```

### 模块验收与待决事项

| 走查场景 | 权威断点与返回约束 |
|---|---|
| 同租户首次登记 / 并发重复 | 资源域登记事务同时落资源、初始 DRAFT 和回执；同键重放原 201，异参 409002；不同键同稳定身份 409001。任何失败不得留下孤儿版本或被误认为已激活。 |
| 登记提交成功但回执丢失 | 新 X-Request-ID、同环境、同原键及原输入；重新验权后恢复原 ID/Location；未知保留窗口时先查权威记录，不换键。 |
| 仅发现、仅管理、正式消费 | REQUESTABLE 脱敏，管理者可查看/维护但不自动获得消费权；跨租户/隐藏对象详情 404；管理筛选及关联边双端 ACL，不泄漏隐藏统计。 |
| 登记到生效 | 201 REGISTERED/DRAFT → 精确版本 GET/ETag → SEALED → 适用登记审批及发布审批 → 目标全量核验后活动绑定；其中任一阶段不可跳过。 |
| 刷新运行目录 | 同范围重新验权、绑定代次与权限修订一致才 304；授权变化、阻断或活动版本变化时 200 新全量或拒绝；权限故障 503002；其他事实源失败 503/504，不返回旧快照。 |
| 工具入口 | 目录仅允许选择；锁确切版本、摘要、工具键，入口逐次核查授权、执行身份、租约/纪元、活动代次、阻断及预占；任何旧目录或旧引用均不绕过。 |
| 负责人移交与风险变化 | 比较治理修订；旧批准/授权重新核查；消费回执未知按原ID查证。审批与权限权威接口另待独立冻结，不能宣称已真实闭环。 |

以上仅固定报文和设计走查；实际并发、缓存、安全撤权、外部源及审批消费未联调，实际部署、持久化、保留窗口和SLA仍属后续验收。

## 2. 发布与环境绑定

治理层 `delivery`。图 2A：先预览、提交审批、获准后受理发布、后台核验、按原操作查询；不替代审批事实或 CI。

**目标路由（评审中）：** 内部 `/internal/v1/delivery-bindings` 映射至外部 `/api/v2/delivery-bindings`，操作查证沿用内部 `/internal/v1/operations/{operation_id}`。绑定、版本、预览、提交、发布操作和阻断的操作、请求与响应以 `openapi.delivery-v1-review.yaml` 和 §7.2–§7.3 为目标基线；不把旧 `/internal/v1/bindings` 加为新兼容别名。部署是否需要迁移须核对实际网关与调用方，不据本文推断线上路由。

**§2.1–§2.7 为历史报文，保留用于迁移走查，不用于生成客户端或实现新契约。** §2.8 是独立运行读取，不因绑定路径收敛而更名。

**批准后自动发布（候选，未冻结）：** 发布策略明确哪些场景人工确认、哪些场景允许自动触发。批准通知仅用于唤醒；发布域从审批权威读回确切计划摘要、绑定及代次，使用获准的服务主体复核权限，复用同一批准消费、幂等登记、实际目标读回和原操作对账。人工与自动撞车只能得到同一业务操作；重复通知或审批消费未知不得新起发布。审批通过、`202` 受理、真实生效是三个状态。自动触发事件线规、调用身份、去重键及故障恢复用例另行冻结；不新增公开 API，未经验证继续人工触发。

### 类型与字段约定

`Binding`：`binding_id:id`、`resource_id:id`、`environment_ref:id`、`lane_key:string`、`target_ref:id`、`generation:int64`。`Plan`：`binding_id:id`、`version_id:id`、`generation:int64`、`input_digest:digest`、`targets:id[]`、`evidence_refs:id[]`。`Operation`：`operation_id:id`、`state:AUTHORIZING|QUEUED|APPLYING|VERIFYING|RECONCILING|SUCCEEDED|FAILED`、`approval_id:id`、`receipts:array<{target_ref:id,state:VERIFIED|UNKNOWN|FAILED}>`。只确认目标的预期版本确实生效后，才改变运行绑定。

### 2.1 创建环境绑定：`POST /internal/v1/bindings`

**调用方：** BFF＋资源负责人。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 201 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

无。

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| resource_id | id | 是／不可空 | 无 | 受管资源标识 |
| environment_ref | id | 是／不可空 | 无 | 已纳管部署环境引用 |
| target_ref | id | 是／不可空 | 无 | 已纳管目标引用 |
| lane_key | string | 否／不可空 | default，1–40 | 同环境下的部署泳道键 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 新版 201 必填 | 由创建方生成 | 指向新对象；复用既有已授权读取路径。 |

**Response Body：HTTP 201**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.binding_id | id | 是／不可空 | 服务端返回 | 环境绑定标识 |
| data.resource_id | id | 是／不可空 | 服务端返回 | 受管资源标识 |
| data.environment_ref | id | 是／不可空 | 服务端返回 | 已纳管部署环境引用 |
| data.lane_key | string | 是／不可空 | 服务端返回 | 同环境下的部署泳道键 |
| data.target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.generation | int64 | 是／不可空 | 服务端返回 | 绑定代次，用于判断计划是否仍有效 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 400 | `400003` | 请求参数不合法 | 按字段约束修正参数 |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**：

```http
POST /internal/v1/bindings HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"resource_id":"res_01","environment_ref":"environment_ref_01","target_ref":"target_ref_01"}
```

**成功响应**：

```http
HTTP/1.1 201 Created
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/bindings/bind_01

{"code":0,"message":"success","data":{"binding_id":"bind_01","resource_id":"res_01","environment_ref":"environment_ref_01","lane_key":"default","target_ref":"target_ref_01","generation":1}}
```

**典型错误响应**：

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json
X-Request-ID: req-example

{"code":400003,"message":"请求参数不合法","data":null}
```

### 2.2 查看绑定：`GET /internal/v1/bindings/{bid}`

**调用方：** BFF／发布人员。**语义：** 读。

**行为：** 200 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| bid | id | 是／不可空 | 无 | 环境绑定标识 |

**Query 参数**

无。

**Request Body**

不发送 Body。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.binding_id | id | 是／不可空 | 服务端返回 | 环境绑定标识 |
| data.resource_id | id | 是／不可空 | 服务端返回 | 受管资源标识 |
| data.environment_ref | id | 是／不可空 | 服务端返回 | 已纳管部署环境引用 |
| data.lane_key | string | 是／不可空 | 服务端返回 | 同环境下的部署泳道键 |
| data.target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.generation | int64 | 是／不可空 | 服务端返回 | 绑定代次，用于判断计划是否仍有效 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**（无 Body）：

```http
GET /internal/v1/bindings/bind_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"binding_id":"bind_01","resource_id":"res_01","environment_ref":"environment_ref_01","lane_key":"default","target_ref":"target_ref_01","generation":1}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 2.3 计算只读发布计划：`POST /internal/v1/bindings/{bid}/plans/preview`

**调用方：** BFF＋负责人。**语义：** 查询。

**行为：** 200 参见字段表；不创建审批、不调部署。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| bid | id | 是／不可空 | 无 | 环境绑定标识 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| version_id | id | 是／不可空 | 无 | 候选记录指定版本的标识 |
| revision_ref | string | 是／不可空 | 无 | 本次发布目标的不可变修订引用 |
| endpoint | string | 否／不可空 | 采用已批准绑定端点（不存在且类型必需则拒绝） | 该次发布预览的目标端点 |
| evidence_refs | id[] | 否／不可空 | [] | 可由服务端核验的证据引用 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.binding_id | id | 是／不可空 | 服务端返回 | 环境绑定标识 |
| data.version_id | id | 是／不可空 | 服务端返回 | 候选记录指定版本的标识 |
| data.generation | int64 | 是／不可空 | 服务端返回 | 绑定代次，用于判断计划是否仍有效 |
| data.input_digest | digest | 是／不可空 | 服务端返回 | 已确认输入的规范化摘要 |
| data.targets | id[] | 是／不可空 | 服务端返回 | 计划锁定的目标引用列表 |
| data.evidence_refs | id[] | 是／不可空 | 服务端返回 | 可由服务端核验的证据引用 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400003` | 请求参数不合法 | 按字段约束修正参数 |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充与待决：** 预览的 revision_ref / endpoint 应以服务端快照绑定，已解析值如何进入审批和执行待冻结。

**示例**

**请求**：

```http
POST /internal/v1/bindings/bind_01/plans/preview HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Content-Type: application/json

{"version_id":"ver_01","revision_ref":"example"}
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"binding_id":"bind_01","version_id":"ver_01","generation":1,"input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","targets":[],"evidence_refs":[]}}
```

**典型错误响应**：

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json
X-Request-ID: req-example

{"code":400003,"message":"请求参数不合法","data":null}
```

### 2.4 提交精确计划到审批域：`POST /internal/v1/bindings/{bid}/submissions`

**调用方：** BFF＋负责人。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 201 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| bid | id | 是／不可空 | 无 | 环境绑定标识 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| plan | Plan | 是／不可空 | 无 | 原稿未给出更细口径，评审时确认；无默认，发布域重新计算摘要 |
| plan.binding_id | id | 是／不可空 | 无 | 环境绑定标识 |
| plan.version_id | id | 是／不可空 | 无 | 候选记录指定版本的标识 |
| plan.generation | int64 | 是／不可空 | 无 | 绑定代次，用于判断计划是否仍有效 |
| plan.input_digest | digest | 是／不可空 | 无 | 已确认输入的规范化摘要 |
| plan.targets | id[] | 是／不可空 | 无 | 计划锁定的目标引用列表 |
| plan.evidence_refs | id[] | 是／不可空 | 无 | 可由服务端核验的证据引用 |
| reason | string | 否／不可空 | 不填写 | 本次人工办理或查证的说明 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 新版 201 必填 | 由创建方生成 | 指向新对象；复用既有已授权读取路径。 |

**Response Body：HTTP 201**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.approval_id | id | 是／不可空 | 服务端返回 | 已锁定本次动作与输入的审批标识 |
| data.state | string | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.input_digest | digest | 是／不可空 | 服务端返回 | 已确认输入的规范化摘要 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**：

```http
POST /internal/v1/bindings/bind_01/submissions HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"plan":{"binding_id":"bind_01","version_id":"ver_01","generation":1,"input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","targets":[],"evidence_refs":[]}}
```

**成功响应**：

```http
HTTP/1.1 201 Created
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/approvals/approval_id_01

{"code":0,"message":"success","data":{"approval_id":"approval_id_01","state":"QUEUED","input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 2.5 创建发布操作：`POST /internal/v1/bindings/{bid}/operations`

工作流分支的委托传递使用现有委托头或双方登记的等效可信上下文，不允许仅凭服务身份执行。工作流分支使用 Definition 持久化的原下游键；同键绑定相同原发起员工与批准材料，换键也不能重复消费同一批准。发布受理不等于环境生效。

**调用方：** 既有发布使用 BFF＋获准发布人；工作流发布交接只接受已登记的 Workflow Definition 服务身份＋绑定原发起员工的可信发布委托（目标分支，未接通前拒绝）。BFF 通过 Definition 提交工作流发布，不直接代调该分支；Definition 不借用 BFF 身份。Governance 从受控绑定和批准计划识别是否为工作流发布，不按请求自报类型或调用方选择放行分支。治理端按当前权限重验发布人及确切目标，先验权再读回回执。**语义：** 命令，携带 `Idempotency-Key`。

**行为：** 202 参见字段表＋Location；仅消费批准已确认且可安全排队。 审批消费和受理持久化完成才确认。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| bid | id | 是／不可空 | 无 | 环境绑定标识 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| approval_id | id | 是／不可空 | 无 | 已锁定本次动作与输入的审批标识 |
| input_digest | digest | 是／不可空 | 无 | 已确认输入的规范化摘要 |
| expected_generation | int64 | 是／不可空 | 无 | 绑定代次，用于判断计划是否仍有效 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 由受理方生成 | 状态查询地址；续改指向新任务，对账沿用原操作。 |

**Response Body：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.operation_id | id | 是／不可空 | 服务端返回 | 受理的业务操作标识，用于后续核对 |
| data.state | AUTHORIZING\|QUEUED\|APPLYING\|VERIFYING\|RECONCILING\|SUCCEEDED\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.approval_id | id | 是／不可空 | 服务端返回 | 已锁定本次动作与输入的审批标识 |
| data.receipts | array<{target_ref:id,state:VERIFIED\|UNKNOWN\|FAILED}> | 是／不可空 | 服务端返回 | 按目标记录的事实回执，UNKNOWN 不表示明确失败 |
| data.receipts[].target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.receipts[].state | VERIFIED\|UNKNOWN\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | 规范的受理状态；和领域 state 一致，不表示完成。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充与待决：** 批准消费未知时不得派发或返回 202。已分配且当前主体有权看到的原操作 ID 由 `X-Operation-ID` 响应头返回；`data:null`，未知时不返回 202。按第 7 章收敛的操作查询路径核对。

**示例**

**请求**：

```http
POST /internal/v1/bindings/bind_01/operations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"approval_id":"approval_id_01","input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","expected_generation":1}
```

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/operations/op_01

{"code":0,"message":"success","data":{"operation_id":"op_01","state":"QUEUED","approval_id":"approval_id_01","receipts":[],"status":"QUEUED"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 2.6 查询实际回执：`GET /internal/v1/operations/{opid}`

**调用方：** BFF／发布域。**语义：** 读。

**行为：** 200 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| opid | id | 是／不可空 | 无 | 受理的业务操作标识，用于后续核对 |

**Query 参数**

无。

**Request Body**

不发送 Body。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.operation_id | id | 是／不可空 | 服务端返回 | 受理的业务操作标识，用于后续核对 |
| data.state | AUTHORIZING\|QUEUED\|APPLYING\|VERIFYING\|RECONCILING\|SUCCEEDED\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.approval_id | id | 是／不可空 | 服务端返回 | 已锁定本次动作与输入的审批标识 |
| data.receipts | array<{target_ref:id,state:VERIFIED\|UNKNOWN\|FAILED}> | 是／不可空 | 服务端返回 | 按目标记录的事实回执，UNKNOWN 不表示明确失败 |
| data.receipts[].target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.receipts[].state | VERIFIED\|UNKNOWN\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**（无 Body）：

```http
GET /internal/v1/operations/op_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"operation_id":"op_01","state":"AUTHORIZING","approval_id":"approval_id_01","receipts":[]}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 2.7 核对同一操作：`POST /internal/v1/operations/{opid}/reconciliations`

**调用方：** BFF＋发布人／可信发布调度器。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 202 原 参见字段表＋同一 Location。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| opid | id | 是／不可空 | 无 | 受理的业务操作标识，用于后续核对 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| reason | string | 是／不可空 | 无 | 本次人工办理或查证的说明；1–200 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 由受理方生成 | 状态查询地址；续改指向新任务，对账沿用原操作。 |

**Response Body：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.operation_id | id | 是／不可空 | 服务端返回 | 受理的业务操作标识，用于后续核对 |
| data.state | AUTHORIZING\|QUEUED\|APPLYING\|VERIFYING\|RECONCILING\|SUCCEEDED\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.approval_id | id | 是／不可空 | 服务端返回 | 已锁定本次动作与输入的审批标识 |
| data.receipts | array<{target_ref:id,state:VERIFIED\|UNKNOWN\|FAILED}> | 是／不可空 | 服务端返回 | 按目标记录的事实回执，UNKNOWN 不表示明确失败 |
| data.receipts[].target_ref | id | 是／不可空 | 服务端返回 | 已纳管目标引用 |
| data.receipts[].state | VERIFIED\|UNKNOWN\|FAILED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | 规范的受理状态；和领域 state 一致，不表示完成。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**：

```http
POST /internal/v1/operations/op_01/reconciliations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"reason":"核验当前版本"}
```

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/operations/op_01

{"code":0,"message":"success","data":{"operation_id":"op_01","state":"RECONCILING","approval_id":"approval_id_01","receipts":[],"status":"RECONCILING"}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 2.8 查询实际可用版本：`GET /internal/v1/active-bindings`

**调用方：** 资源目录／受管网关。**语义：** 读。

**行为：** 200 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**Path 参数**

无。

**Query 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| resource_id | id | 是／不可空 | 无 | 受管资源标识 |
| environment_ref | id | 是／不可空 | 无 | 已纳管部署环境引用 |
| lane_key | string | 否／不可空 | default | 同环境下的部署泳道键 |

**Request Body**

不发送 Body。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.binding_id | id | 是／不可空 | 服务端返回 | 环境绑定标识 |
| data.version_id | id | 是／不可空 | 服务端返回 | 候选记录指定版本的标识 |
| data.generation | int64 | 是／不可空 | 服务端返回 | 绑定代次，用于判断计划是否仍有效 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**（无 Body）：

```http
GET /internal/v1/active-bindings?resource_id=res_01&environment_ref=environment_ref_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"binding_id":"bind_01","version_id":"ver_01","generation":1}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 模块验收与待决事项

审批消费结果未知：返回合法 `5xx` 错误信封及原 `operation_id`，状态保持 `AUTHORIZING` 或待核对，未核实之前不得进入发布执行器。

同键重放、不同输入冲突、审批消费未知、分目标部分成功、回读失败、绑定漂移全部单独验收；不得仅因返回 202 显示已发布。

## 3. 计量与额度

### 3.1 模块边界与状态

计量域拥有硬额度、预占、回执和账本；可信网关持久记录发送意图，BFF 和桌面无计量写入权限。出站准入与占额分离；只有首次可信 `X-Send-Grant: granted` 且未超时的原进程可以发送，重放回执为 `not-granted`。`RECONCILING` 对外为 `UNKNOWN`，不得计为零；确认实际用量按原调用记账，证明最终零使用才释放。此前用同一路径读预占状态的旧草稿由 `/reservation` 权威读取替代；无后缀路径只承载员工授权用量投影，不共享 Schema。

### 3.2 `POST /internal/v1/usage/invocations/{invocation_id}/reservations` · reserveInvocation

真实员工/执行主体、环境及项目取可信身份与当前任务委托；请求引用须匹配权威任务/锁版。非任务调用task/attempt/claim/epoch均null；任务调用验证实际尝试与当前领取纪元。计量计算全部账户与价格，单位按费率版本精确定点，bound.units>0且在单位精度/安全上限内。一次事务创建事实、全账户预占、幂等回执和审计意图；不同键同物理ID不得重复占额。201 Location可读回；预占不是出站授权。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| path.invocation_id | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| header.Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |
| body.resource_id | string | 必填 | 已授权的实际调用资源 |
| body.version_id | string | 必填 | 本次实际锁定的资源版本 |
| body.task_id | string / null | 必填 | 根任务；脱离任务执行时为 null |
| body.attempt_id | string / null | 必填 | 当前执行尝试；脱离任务执行时为 null |
| body.claim_id | string / null | 必填 | 当前任务领取标识；脱离任务执行时为 null |
| body.epoch | integer / null | 必填 | 当前领取纪元；脱离任务执行时为 null |
| body.project_ref | string / null | 必填 | 授权上下文校验的项目引用 |
| body.model_ref | string / null | 必填 | 实际模型引用；非模型调用可空 |
| body.channel | HARNESS、WORKER、GATEWAY、WORKFLOW | 必填 | 新执行入口；DIFY 不接受新计量写入 |
| body.bound | object | 必填 | 锁定计价版本的保守预占上界 |
| body.bound.units | string | 必填 | 定点非负数字符串；预占必须大于零 |
| body.bound.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| body.bound.price_version | string | 必填 | 锁定费率及定点精度版本 |

**HTTP 201 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| header.Location | string | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED、RECONCILING、SETTLED、RELEASED | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.dispatch_state | NOT_ADMITTED、ADMITTED、FENCED | 必填 | NOT_ADMITTED 未准入；ADMITTED 已占用发送权；FENCED 永久禁止发送 |
| data.dispatch_id | string / null | 必填 | 原网关唯一发送意图；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决继续占用 |
| data.actual_units | string / null | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 429 | 429003 | 项目额度耗尽 |
| 429 | 429004 | 其他额度主体耗尽 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/reservations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
Idempotency-Key: review-command-001
Content-Type: application/json

{"resource_id":"res_001","version_id":"ver_001","task_id":"task_001","attempt_id":"attempt_001","claim_id":"claim_001","epoch":1,"project_ref":"project_001","model_ref":"model_001","channel":"HARNESS","bound":{"units":"100","unit":"TOKEN","price_version":"price_001"}}
```

**固定报文 · 成功**

```http
HTTP/1.1 201 Created
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json
Location: /internal/v1/usage/invocations/invocation_id_001/reservation

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RESERVED","dispatch_state":"NOT_ADMITTED","dispatch_id":null,"account_refs":["account_project","account_employee"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:01:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

### 3.3 `GET /internal/v1/usage/invocations/{invocation_id}/reservation` · readReservation

仅可信网关与计量对账主体按原调用/账户范围读取；每次重验权限，当前事实可为RECONCILING。过期不代表零；与对外Usage独立。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| path.invocation_id | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED、RECONCILING、SETTLED、RELEASED | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.dispatch_state | NOT_ADMITTED、ADMITTED、FENCED | 必填 | NOT_ADMITTED 未准入；ADMITTED 已占用发送权；FENCED 永久禁止发送 |
| data.dispatch_id | string / null | 必填 | 原网关唯一发送意图；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决继续占用 |
| data.actual_units | string / null | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 500 | 500001 | 内部异常 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
GET /internal/v1/usage/invocations/invocation_id_001/reservation HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RECONCILING","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_employee"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:01:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503001,"message":"所需数据库不可用","data":null}
```

### 3.4 `POST /internal/v1/usage/invocations/{invocation_id}/admissions` · admitInvocation

**网关发送适配（单模型候选实现）：** `../../dashu-ai-services/execution/model-gateway-adapter` 独立于控制面、Governance 和 Harness Worker，不提供监听端口或公开 API。受管模型网关在核验调用者后，应仅通过该类唯一出站路径完成非流式模型调用；Higress 数据面实际装配、路由独占及网络出口限制尚待实现与验收。

| 阶段 | 持久事实及禁止行为 |
|---|---|
| 本地准备 | 网关必须持有自身实际发布且未过期的能力确认，先核验精确配置和显式输出上限、分词测量最终输入并查询当前权威世代，越界或不可查时不写意图、不预占。固定受管模型路由、员工/工作负载、锁定任务配置及领取纪元，生成最终 HTTPS 报文字节和 `dashu-model-dispatch-v2` 域隔离摘要（新增与估价一致的精确能力 `ProfileDigest`）；旧 v1 调用只沿原 ID 查证，不重新计算并恢复发送。网关主库以 `(tenant, invocation)` 唯一键插入 `PREPARED`，固定随机 `dispatch` 和原进程随机数；同键同摘要只能查证，同键异摘要或异环境冲突，禁止重新分配 ID。 |
| 权威准入 | 真实 `Authority` 必须基于相同最终报文测量输入 token、核对显式输出上限，完成当前身份/撤权、锁版、执行上限、原子预占及权威准入的顺序校验。仅可靠收到本次首次 `X-Send-Grant: granted`，且范围、派发标识、最终报文摘要及预占引用精确匹配，才能消费；计量 `PgAdmission.First` 不直接对应许可。网关内部 `BoundsUse` 提供已测输入、发布世代、最大次数及截止；真实权威必须复核同一配置和世代，许可截止不能超过该能力截止。取得许可后、发送意图提交前重新查询运行权威世代，撤销或变化则原调用待核对。 |
| 持久发送意图 | `schema/001_dispatch_intents.sql` 的 `mark_send_intent` 用原随机数及同一派发、摘要在行锁内比较 `PREPARED`，按数据库时钟验证许可截止后迁移为 `SEND_INTENT`；Go 显式事务强制同步 WAL 提交，只有可靠 Commit 成功及本地再次确认未过期才出站。重复、错配、未知提交均不允许发送。 |
| 单次物理发送 | 仅服务端固定 HTTPS 目标，TLS 1.3、HTTP/1.1、新连接，无环境代理、可重放请求体、自动重试或重定向；仅使用受管供应商凭据。试点仅文本消息、明确 `max_tokens` 和 `stream:false`，不启用 MCP、工具、流式或自动模型回退。 |
| 未知与恢复 | `PREPARED` 不代表未发生权威准入，`SEND_INTENT` 不代表供应端成功接收。读回只返回状态、原派发和预占引用、摘要，不返回原进程随机数或发送许可；错误、超时、断开及恢复均沿原调用对账，不释放额度、不自动补发。返回的 HTTP 响应不是可信用量结算证据。 |

网关主库运行角色只能执行 `prepare_intent`、`mark_send_intent`、`intent_state`，由 `gateway_dispatch.scopes` 限定专用登录身份的租户和环境；不授予底层表直接读写或删除权限。不能从旧备份或可能丢失已确认意图的异步备库直接恢复出站。候选适配已具备真实 PostgreSQL 与 HTTPS 发送能力，但当前测试权威和凭据采用注入替身，尚未接通真实授权计量、分词、凭据设施或供应商；不新增本节 HTTP 字段及公开权限，也不能视为真实业务联验完成。

实际出站前，网关本地持久记录唯一dispatch_id；计量原子比较未过期、NOT_ADMITTED、当前执行身份/领取纪元及锁版/阻断门禁，变更为ADMITTED；原ID只能绑定一次。首次可靠响应且仍在有效期内的原执行进程才可在本地持久比较并标记发送意图后发出一次，不得对供应端自动重试。重放回执、超时、崩溃恢复、已有发送意图均只查证，不能出站；无法证明未发送时保留未知。不同dispatch_id冲突409001。 200 必须带 X-Send-Grant：只有本次请求实际提交首次准入事务时为 granted；幂等重放、已有同 ID 准入记录、恢复读回均不得授予。网关只接受与其原始直连请求对应的 granted；代理和客户端必须关闭该接口的自动重试。缺失、未知值或不在有效期均禁止出站。业务 data 可按原回执重放，发送许可不可重放。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| path.invocation_id | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| header.Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |
| body.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| body.dispatch_id | string | 必填 | 原网关唯一发送意图；不得换 ID 重发 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| header.X-Send-Grant | granted、not-granted | 必填 | 首次成功提交才为 granted；重放为 not-granted。 |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED、RECONCILING、SETTLED、RELEASED | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.dispatch_state | NOT_ADMITTED、ADMITTED、FENCED | 必填 | NOT_ADMITTED 未准入；ADMITTED 已占用发送权；FENCED 永久禁止发送 |
| data.dispatch_id | string / null | 必填 | 原网关唯一发送意图；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决继续占用 |
| data.actual_units | string / null | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/admissions HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
Idempotency-Key: review-command-001
Content-Type: application/json

{"reservation_id":"reservation_001","dispatch_id":"dispatch_001"}
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json
X-Send-Grant: granted

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RESERVED","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_employee"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:01:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

**固定报文 · 原命令重放（不发起出站）**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json
X-Send-Grant: not-granted

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RESERVED","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_employee"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:01:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

### 3.5 `POST /internal/v1/usage/invocations/{invocation_id}/reconciliations` · reconcileInvocation

受权对账者按原invocation/reservation/dispatch主动查可信网关、供应端或账本证据，不创建新物理调用。未决返回200 RECONCILING并保留占额；必需源不可用返回503003/504001且不得释放。确认最终用量原子结算；确认零或持久未准入围栏后才释放。每次独立读回用新命令键（不等于新调用）；该命令网络重放用原键；通过GET读最新状态。终态冲突持久登记异常并冻结相关新准入，不覆盖已记账事实。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| path.invocation_id | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| header.Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |
| body.reason | string | 必填 | 安全的查证理由 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED、RECONCILING、SETTLED、RELEASED | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.dispatch_state | NOT_ADMITTED、ADMITTED、FENCED | 必填 | NOT_ADMITTED 未准入；ADMITTED 已占用发送权；FENCED 永久禁止发送 |
| data.dispatch_id | string / null | 必填 | 原网关唯一发送意图；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决继续占用 |
| data.actual_units | string / null | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/reconciliations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
Idempotency-Key: review-command-001
Content-Type: application/json

{"reason":"供应端迟到回执核对"}
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RECONCILING","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_employee"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"100","actual_units":null,"expires_at":"2026-12-20T04:01:00Z","receipt_ref":null,"ledger_refs":[],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

### 3.6 `POST /internal/v1/usage/invocations/{invocation_id}/settlements` · settleInvocation

仅可信回执适配器或对账服务；按原调用、供应端身份、环境、原费率和单位独立读回并校验最终回执，不能信任自报数值。已准入物理调用才结算；实际超过预占仍按真实用量入账并告警/阻止后续；同一可信回执身份全局去重，多账户账本同一事务结算并释放占额，重复返回原事实，不双计。冲突证据409001并登记异常，另走经批准的不可变冲正流程（待独立契约），不静默删账。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| path.invocation_id | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| header.Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |
| body.receipt_ref | string | 必填 | 可信最终回执或零用量证据引用 |
| body.actual_units | string | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| body.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| body.price_version | string | 必填 | 锁定费率及定点精度版本 |
| body.occurred_at | date-time | 必填 | 来源事实发生时间（UTC） |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED、RECONCILING、SETTLED、RELEASED | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.dispatch_state | NOT_ADMITTED、ADMITTED、FENCED | 必填 | NOT_ADMITTED 未准入；ADMITTED 已占用发送权；FENCED 永久禁止发送 |
| data.dispatch_id | string / null | 必填 | 原网关唯一发送意图；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决继续占用 |
| data.actual_units | string / null | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/settlements HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
Idempotency-Key: review-command-001
Content-Type: application/json

{"receipt_ref":"receipt_001","actual_units":"120","unit":"TOKEN","price_version":"price_001","occurred_at":"2026-12-20T04:00:00Z"}
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"SETTLED","dispatch_state":"ADMITTED","dispatch_id":"dispatch_001","account_refs":["account_project","account_employee"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"0","actual_units":"120","expires_at":"2026-12-20T04:01:00Z","receipt_ref":"receipt_001","ledger_refs":["ledger_project","ledger_employee"],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

### 3.7 `POST /internal/v1/usage/invocations/{invocation_id}/releases` · releaseInvocation

仅可信网关或对账适配器。计量原子围栏NOT_ADMITTED且证据证明从未发送，或在ADMITTED后核验供应端最终零用量且不会发生迟到计费；此时FENCED、实际0且逐账户释放。超时、取消、租约过期、查无回执均不足；证据冲突409001并留痕。禁止客户端调用或人工自报零释放。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| path.invocation_id | string | 必填 | 物理调用ID由可信执行入口分配；与预占、出站、回执和账本一一关联 |
| header.Idempotency-Key | string | 必填 | 同一意图沿用原键，重验动作权限后返回原回执；同键异参409002；未知/超窗禁止换键盲重放 |
| body.evidence_ref | string | 必填 | 计量域可独立验真的证据引用 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Reservation | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.reservation_id | string | 必填 | 该调用唯一权威预占记录 |
| data.state | RESERVED、RECONCILING、SETTLED、RELEASED | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.dispatch_state | NOT_ADMITTED、ADMITTED、FENCED | 必填 | NOT_ADMITTED 未准入；ADMITTED 已占用发送权；FENCED 永久禁止发送 |
| data.dispatch_id | string / null | 必填 | 原网关唯一发送意图；不得换 ID 重发 |
| data.account_refs | string[] | 必填 | 可信上下文核算的所有命中账户 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.price_version | string | 必填 | 锁定费率及定点精度版本 |
| data.bound_units | string | 必填 | 初始保守预占上界 |
| data.held_units | string | 必填 | 当前实际占额；未决继续占用 |
| data.actual_units | string / null | 必填 | 最终实耗；未知为 null，已核验零为 0 |
| data.expires_at | date-time | 必填 | 准入截止；不代表释放 |
| data.receipt_ref | string / null | 必填 | 可信最终回执或零用量证据引用 |
| data.ledger_refs | string[] | 必填 | 各账户不可变账本分录引用；按调用去重统计 |
| data.evidence_conflict | boolean | 必填 | 矛盾证据已登记，冻结相关新准入 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 业务状态或可信证据冲突 |
| 409 | 409002 | 同一幂等键异参 |
| 500 | 500001 | 内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
POST /internal/v1/usage/invocations/invocation_id_001/releases HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
Idempotency-Key: review-command-001
Content-Type: application/json

{"evidence_ref":"evidence_zero_001"}
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","reservation_id":"reservation_001","state":"RELEASED","dispatch_state":"FENCED","dispatch_id":"dispatch_001","account_refs":["account_project","account_employee"],"unit":"TOKEN","price_version":"price_001","bound_units":"100","held_units":"0","actual_units":"0","expires_at":"2026-12-20T04:01:00Z","receipt_ref":"evidence_zero_001","ledger_refs":["release_project","release_employee"],"evidence_conflict":false}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 409 Conflict
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":409001,"message":"业务状态或可信证据冲突","data":null}
```

### 3.8 `GET /internal/v1/quota-accounts/{account_id}/balance` · getQuotaBalance

data.config_revision 表示账户配置版本，不随预占、结算变更；不是余额响应 ETag。 私有计量读取：服务短期受众及可信员工委托，按当前主体/项目/账户动作授权；默认本人；授权源失败503002。按权威源过滤后分页；每页验权，游标绑定范围、条件、水位。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| path.account_id | string | 必填 | — |
| header.traceparent | string | 可选／见约束 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | 响应请求追踪号 |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Balance | 必填 | 按上文对应权威事实返回或核验 |
| data.account_id | string | 必填 | 按上文对应权威事实返回或核验 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.limit | string | 必填 | 按上文对应权威事实返回或核验 |
| data.settled | string | 必填 | 实际已确认用量；单条未知为 null |
| data.reserved | string | 必填 | 权威当前占额，含未知占额 |
| data.remaining | string | 必填 | 剩余可用量，不以负数对外展示 |
| data.as_of | date-time | 必填 | 权威读取水位对应时点 |
| data.config_revision | string | 必填 | 账户配置修订；非 HTTP ETag |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
GET /internal/v1/quota-accounts/account_001/balance HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"account_id":"account_id_001","unit":"TOKEN","limit":"1000","settled":"0","reserved":"100","remaining":"900","as_of":"2026-12-20T04:02:00Z","config_revision":"quota_config_001"}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503002,"message":"身份或权限依赖不可用","data":null}
```

### 3.9 `GET /internal/v1/usage/summary` · getUsageSummary

未指定主体默认本人；管理跨度需独立授权；时间区间左闭右开，最多31天；unknown_count显式表示待核对数，settled不代表最终总耗量。源不可用不得返0。 私有计量读取：服务短期受众及可信员工委托，按当前主体/项目/账户动作授权；默认本人；授权源失败503002。按权威源过滤后分页；每页验权，游标绑定范围、条件、水位。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.traceparent | string | 可选／见约束 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| query.from | date-time | 必填 | — |
| query.to | date-time | 必填 | — |
| query.unit | string | 必填 | — |
| query.project_ref | string | 可选／见约束 | — |
| query.subject_ref | string | 可选／见约束 | — |
| query.model_ref | string | 可选／见约束 | — |
| query.task_id | string | 可选／见约束 | — |
| query.channel | HARNESS、DIFY、WORKER、GATEWAY、WORKFLOW | 可选／见约束 | — |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | 响应请求追踪号 |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | UsageSummary | 必填 | 按上文对应权威事实返回或核验 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.settled | string | 必填 | 实际已确认用量；单条未知为 null |
| data.reserved | string | 必填 | 权威当前占额，含未知占额 |
| data.unknown_count | integer | 必填 | 同单位同范围未决调用数 |
| data.as_of | date-time | 必填 | 权威读取水位对应时点 |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
GET /internal/v1/usage/summary?from=2026-12-20T00%3A00%3A00Z&to=2026-12-21T00%3A00%3A00Z&unit=TOKEN HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"unit":"TOKEN","settled":"0","reserved":"100","unknown_count":1,"as_of":"2026-12-20T04:02:00Z"}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503002,"message":"身份或权限依赖不可用","data":null}
```

### 3.10 `GET /internal/v1/usage/invocations` · listUsage

最大31天，默认本人；未知用量不为零。 私有计量读取：服务短期受众及可信员工委托，按当前主体/项目/账户动作授权；默认本人；授权源失败503002。按权威源过滤后分页；每页验权，游标绑定范围、条件、水位。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.traceparent | string | 可选／见约束 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| query.from | date-time | 必填 | — |
| query.to | date-time | 必填 | — |
| query.project_ref | string | 可选／见约束 | — |
| query.subject_ref | string | 可选／见约束 | — |
| query.model_ref | string | 可选／见约束 | — |
| query.task_id | string | 可选／见约束 | — |
| query.channel | HARNESS、DIFY、WORKER、GATEWAY、WORKFLOW | 可选／见约束 | — |
| query.state | RESERVED、SETTLED、RELEASED、UNKNOWN | 可选／见约束 | — |
| query.cursor | string | 可选／见约束 | — |
| query.limit | integer | 可选／见约束 | — |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | 响应请求追踪号 |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | UsageList | 必填 | 按上文对应权威事实返回或核验 |
| data.items | Usage[] | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.items[].employee_id | string / null | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].execution_subject_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].task_id | string / null | 必填 | 根任务；脱离任务执行时为 null |
| data.items[].project_ref | string / null | 必填 | 授权上下文校验的项目引用 |
| data.items[].resource_id | string | 必填 | 已授权的实际调用资源 |
| data.items[].model_ref | string / null | 必填 | 实际模型引用；非模型调用可空 |
| data.items[].channel | HARNESS、DIFY、WORKER、GATEWAY、WORKFLOW | 必填 | 实际执行入口；DIFY 仅为历史记录值 |
| data.items[].environment_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.items[].reserved | string | 必填 | 权威当前占额，含未知占额 |
| data.items[].settled | string / null | 必填 | 实际已确认用量；单条未知为 null |
| data.items[].state | RESERVED、SETTLED、RELEASED、UNKNOWN | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.items[].occurred_at | date-time | 必填 | 来源事实发生时间（UTC） |
| data.next_cursor | string / null | 必填 | 范围及水位绑定的翻页游标；末页 null |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
GET /internal/v1/usage/invocations?from=2026-12-20T00%3A00%3A00Z&to=2026-12-21T00%3A00%3A00Z HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"items":[{"invocation_id":"invocation_id_001","employee_id":"employee_001","execution_subject_ref":"gateway_001","task_id":"task_001","project_ref":"project_001","resource_id":"res_001","model_ref":"model_001","channel":"HARNESS","environment_ref":"test","unit":"TOKEN","reserved":"100","settled":null,"state":"UNKNOWN","occurred_at":"2026-12-20T04:00:00Z"}],"next_cursor":null}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503002,"message":"身份或权限依赖不可用","data":null}
```

### 3.11 `GET /internal/v1/usage/invocations/{invocation_id}` · getUsage

私有报表监听器使用此路径，`invocation_id` 为调用 UUID，要求控制面短期服务凭据、可信员工委托及独立 `usage.read` 决策。默认计量监听器上的同名预占恢复接口不变，控制面必须配置独立报表上游，禁止混用。单条明细不分页；读取前后复核当前权限修订，对象不可见与不存在统一返回 404001，授权源故障返回 503002。

报表联调阶段：缺少可信证据时，`model_ref`、`channel`、`unit`、`reserved` 等字段以显式 `null` 表示未知，不把内部上下文类型当成渠道。额度从调用各账户净额一致后取值一次，未确认 `settled` 保留 `null`；`measurement.cost_state=UNKNOWN`、`costs=[]` 不代表零成本。该联调投影不变更外部控制面已发布契约。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| path.invocation_id | string | 必填 | — |
| header.traceparent | string | 可选／见约束 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | 响应请求追踪号 |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | Usage | 必填 | 按上文对应权威事实返回或核验 |
| data.invocation_id | string | 必填 | 一次物理调用标识，不授予权限 |
| data.employee_id | string / null | 必填 | 按上文对应权威事实返回或核验 |
| data.execution_subject_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.task_id | string / null | 必填 | 根任务；脱离任务执行时为 null |
| data.project_ref | string / null | 必填 | 授权上下文校验的项目引用 |
| data.resource_id | string | 必填 | 已授权的实际调用资源 |
| data.model_ref | string / null | 必填 | 实际模型引用；非模型调用可空 |
| data.channel | HARNESS、DIFY、WORKER、GATEWAY、WORKFLOW | 必填 | 实际执行入口；DIFY 仅为历史记录值 |
| data.environment_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.unit | string | 必填 | 同一锁定费率单位，不跨单位汇总 |
| data.reserved | string | 必填 | 权威当前占额，含未知占额 |
| data.settled | string / null | 必填 | 实际已确认用量；单条未知为 null |
| data.state | RESERVED、SETTLED、RELEASED、UNKNOWN | 必填 | 内部 RECONCILING 对外映射 UNKNOWN；终态不靠超时推断 |
| data.occurred_at | date-time | 必填 | 来源事实发生时间（UTC） |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
GET /internal/v1/usage/invocations/invocation_id_001 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
X-Task-Delegation: <trusted-delegation>
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"invocation_id":"invocation_id_001","employee_id":"employee_001","execution_subject_ref":"gateway_001","task_id":"task_001","project_ref":"project_001","resource_id":"res_001","model_ref":"model_001","channel":"HARNESS","environment_ref":"test","unit":"TOKEN","reserved":"100","settled":null,"state":"UNKNOWN","occurred_at":"2026-12-20T04:00:00Z"}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503002,"message":"身份或权限依赖不可用","data":null}
```


### 3.11A 按员工用量分页汇总与计量字段扩充（2026-12-22 补充，目标契约）

`GET /internal/v1/usage/employees` · `listEmployeeUsage`。计量域是唯一事实及聚合权威，由 Control Plane BFF 的专用服务受众携带可信员工委托访问；`usage.employees.list` 为独立管理读动作。请求头继承 §3.10（`Authorization`、可信 `X-Request-ID`/trace、适用 `X-Task-Delegation`）；不得把查询员工 ID 当作调用身份，不接受桌面直接访问内部接口。每页和下钻详情重新验证当前授权；权限源故障 503002、计量源不可用 503003，不返回虚假零值。GET 无 Body、幂等键不适用，响应头 `X-Request-ID`/`Cache-Control: no-store`，三字段 JSON；错误沿用 §3.10。

**请求字段**：`from`、`to`（必填 date-time；UTC 左闭右开、最长31天）；`subject_ref`（可选员工内部 ID）、`org_ref`（调用时组织）、`model_ref`、`provider_ref`、`project_ref`、`task_id`（可选 ID，1–128 字符，`^[A-Za-z0-9_.:-]+$`）；`channel`（可选 HARNESS/DIFY/WORKER/GATEWAY/WORKFLOW）；`cursor`（可选不透明 1–2048 字符）、`limit`（1–100，默认50）。另支持 `employee_query`（可选 string，1–128 字符），通过获准员工目录按姓名/账号搜索并取得当前查询范围内的稳定 ID，计量域与其他条件取交集；不允许跨库扫描或客户端拉取全量过滤，目录不可用明确报错。省略不传空字符串，AND 过滤。该新增列表未指定员工时只列调用记录中、当前授权交集内的员工；不存在或不可见对象不披露细节，系统归因 null 不列为虚假员工。既有 §3.9/3.10 仍默认本人；扩展 `org_ref`、`provider_ref` 与 WORKFLOW 渠道。DIFY 仅用于历史计量记录查询，不允许作为新执行渠道。

**HTTP 200 响应字段**：`data.items[]`（0–100 项，`employee_id:string`、`display_name:string|null`、`metrics:UsageMetrics`）、`data.next_cursor:string|null`、`data.as_of:date-time`；字段均必填，空列表为 []。与《大树控制面 API 协议 V1.0.10》§98A 的 `EmployeeUsageList`、`UsageMetrics`、`TokenUsage`、`CostAmount`、`InvocationMeasurement` 使用完全相同线上字段、类型、空值、计量和币种语义。§3.9 的 `UsageSummary` 新增 `metrics`，其旧 `unit` 仅约束既有单单位字段；§3.10 的列表新增 `as_of`，列表项及 §3.11 详情新增 `measurement`。旧报文仅保留为基础投影示例，不作为新能力的完整报文。不得由 BFF 或客户端拼页汇总。

计量域的在线授权按显式部署装配：授权权威在专用 mTLS 监听器提供 `POST /internal/v1/usage-access/decisions`（只判权、不修改授权）；仅对证书链有效且与预配计量服务证书匹配的调用方开放。计量侧提交已验证的服务/员工委托主体、动作、筛选或对象引用及预期修订；权威返回请求回显、当前授权修订和允许/拒绝。请求级及逐对象结果必须使用同一修订；连接、证书、报文或权威异常映射为 503002。默认启动不挂载报表，必须显式提供计量库、权限权威、服务身份与游标签名配置；隔离联调策略不能作为生产权限规则。

计量域先按可读对象范围及条件过滤，再按 `employee_id`、唯一 `invocation_id` 聚合，稳定 employee_id 升序；明细沿实际发生时间/调用 ID 稳定倒序。游标绑定授权修订、租户环境、筛选和读取水位，状态变化需重新查询，不用聚合缓存裁决预算。显示名由授权目录查得或为 null，不跨库 JOIN。对账、迟到回执、价格修订按原调用 ID 去重/冲正；汇总确认金额和估算金额分列，未知不填0、币种分组。记录数包含未出站预占，物理出站次数仅凭可信证据；非模型 Token 不适用，缓存/推理子项不重复计入总量。

**个人用量清单与费用预估补充（目标需求，报文待评审）。** §3.9–3.11 默认本人，按当前授权提供日／月及指定时间区间、资源、模型、项目、任务和渠道筛选。计量域在统一读取水位及相同授权条件下提供按实际模型及原币种分组的 `UsageMetrics` 与调用明细，按唯一调用事实计数；额度账户单位分别读取已用、预留及剩余。按执行时锁定的价格版本和可信计量分项计算费用，未结算的 `estimated_amount` 单列，确认后不重复累计；缺失价格、用量或成本证据以未知表示。执行前费用预估应经原任务预算预览调用计量域，使用选定的模型、可确认的输入及输出等上限和适用费率，返回币种、估算依据、价格版本及可确定性，不创建预占或结算记录。资源筛选、模型分组响应及预览的具体扩展字段须与控制面 API §06、§96–98A 共同评审冻结；不新增平行统计库、不修改已实现的隔离报表范围或降低授权要求。

**隔离报表启动配置（当前实现，非生产启用）**：

仅限 `local-managed` 和字面回环 HTTPS 地址。各进程默认不启用报表；身份验证、业务判权、计量读取任一失败，不允许降级到模拟数据或隐含授权。

| 组件 | 显式开关 | 新增配置及信任边界 |
|---|---|---|
| 大树 Identity | `-enable-usage-report-credentials`，同时启用本地密码登录和平台 mTLS | `IDENTITY_USAGE_REPORT_KEY_FILE`（32 原始字节）、`IDENTITY_USAGE_REPORT_CLIENT_CA_FILE`、`IDENTITY_USAGE_REPORT_CLIENT_CERT_SHA256`；后两项为 Governance 报表验证专用证书，使用已有控制面证书签发。 |
| Governance | `-usage-report-pilot`，独立监听器，与任务、写计量及模拟模式互斥 | `GOVERNANCE_USAGE_REPORT_DSN_FILE`、`GOVERNANCE_USAGE_REPORT_CURSOR_KEY_FILE`（32 原始字节）、`GOVERNANCE_USAGE_REPORT_BFF_ID`；复用租户和环境配置。入站使用 `GOVERNANCE_USAGE_REPORT_SERVER_{CERT,KEY}_FILE`、`GOVERNANCE_USAGE_REPORT_BFF_{CA,CERT}_FILE`；两个出站权威分别配置 `GOVERNANCE_USAGE_REPORT_IDENTITY`、`GOVERNANCE_USAGE_REPORT_AUTHORITY` 前缀的 `_ORIGIN`、`_CA_FILE`、`_CLIENT_CERT_FILE`、`_CLIENT_KEY_FILE`。 |
| 控制面 | `CONTROL_USAGE_REPORT_PILOT=1`，仅 HTTPS managed profile | `CONTROL_USAGE_GOVERNANCE_ORIGIN`、`CONTROL_USAGE_GOVERNANCE_CA_FILE`、`CONTROL_USAGE_GOVERNANCE_CLIENT_CERT_FILE`、`CONTROL_USAGE_GOVERNANCE_CLIENT_KEY_FILE`；报表服务地址和证书均不得复用任务/目录入口。 |

报表员工短期委托受众固定为 `governance-metering-report`。大树 Identity 通过 `POST /internal/v1/identity/usage-report-credentials` 签发，通过 `POST /internal/v1/identity/usage-report-credential-verifications` 在线校验有效会话；身份响应不代表业务对象放行。Governance 使用独立读取角色（仅需 `meter.invocations`、`meter.invocation_scope`、`meter.reservation_commands`、`meter.ledger` 的 SELECT 和 schema USAGE），启动时检查强制 RLS、所有权、列级写权限等；不连接控制面数据库。不自动生成真实授权策略，授权权威仍须提供当前修订和对象决策。上述开关的模块级验证不等价于三进程及桌面端到端验收。

**计量写入兼容性及新增证据要求（修改 §3.2 / §3.6，非新增写路由）**：

| 接口 | 增量字段/行为 | 约束 |
|---|---|---|
| §3.2 reservations | `body.channel` 支持 WORKFLOW；`body.context` 为 object，新启用调用链必填；字段 `provider_ref`、`session_id`、`workflow_run_id`、`node_id`（string/null，均必填） | 仅可信网关/执行端与授权快照核验一致后固化；实际员工、执行主体、组织、租户环境由已验证委托和授权事实提取，不接受请求自报；`version_id`、`model_ref`、`bound.price_version` 原字段保留 |
| §3.6 settlements | `body.usage_evidence` 为 object，新启用调用链必填；字段 `provider_ref`（string/null）、`resource_version_id`（string）、`model_ref`（string/null）、`token_state`（CONFIRMED/PARTIAL/UNKNOWN/NOT_APPLICABLE）、`tokens`（TokenUsage/null）、`latency_ms`（integer/null）、`result_status`（SUCCESS/FAILED/CANCELED/UNKNOWN）均必填 | 以原 `receipt_ref` 证明并核验，与原调用锁版/实际受控路由一致；厂商不提供的分项为 null，未确定最终结算量仍走 §3.5 对账、不因增加分项提前结算。成本由计量域按原锁定价格版本、币种及核验事实计算/对账，不接受客户端或网关自报权威成本。账本引用由计量域产生 |

调用实际发送事实来自受控出口的可信记录/回执，不把预占或发送准入直接当作已出站。未知结果、部分确认、经证实零使用分别保留；证据冲突按原调用核对，禁止二次发送或二次计费。迁移历史事实时可空字段为 null，未补齐不得伪造数据；新功能启用范围须验证上述上下文和证据能够保存并回读。幂等指纹覆盖新增请求证据字段，旧键异参仍按既有 409002 规则处理。仅依据供应商可信明确口径填充 Token 总量；缓存及推理 Token 可能重叠，不从分项推算未知字段。费率计算及供应商账单差异走原计量/对账边界，不建立第二账本。

**固定报文（合成数据）**：

```http
GET /internal/v1/usage/employees?from=2026-12-20T00%3A00%3A00Z&to=2026-12-21T00%3A00%3A00Z&limit=50 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Task-Delegation: <trusted-delegation>

HTTP/1.1 200 OK
X-Request-ID: req_usage_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"items":[{"employee_id":"employee_001","display_name":"测试员工","metrics":{"invocation_count":2,"physical_call_count":1,"unknown_count":1,"tokens":{"input_tokens":"8000","output_tokens":"2000","total_tokens":"10000","cached_input_tokens":null,"reasoning_tokens":null},"token_unknown_count":1,"costs":[{"currency":"CNY","confirmed_amount":"0.26","estimated_amount":null}],"cost_unknown_count":1}}],"next_cursor":null,"as_of":"2026-12-21T00:05:00Z"}}
```

### 3.12 以批准后的绝对值变更额度：`POST /internal/v1/quota-changes`

**旧稿保留供对照：** 此调额写接口未纳入本轮恢复契约，不作为目标报文；不得将额度配置修订当余额 ETag。批准消费、基线变更和额度冲正另行确认。

**调用方：** BFF＋额度管理员及有效审批。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 200 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

无。

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| account_id | id | 是／不可空 | 无 | 计量域核算的额度账户标识 |
| approval_id | id | 是／不可空 | 无 | 已锁定本次动作与输入的审批标识 |
| input_digest | digest | 是／不可空 | 无 | 已确认输入的规范化摘要 |
| expected_policy_revision | string | 是／不可空 | 无 | 授权或计量策略版本；expected 前缀为调用方前置条件 |
| new_limit | int64 | 是／不可空 | 无 | 已预占量、已结算量或调整后的额度绝对值，以字段名为准；≥0，非差值 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.account_id | id | 是／不可空 | 服务端返回 | 计量域核算的额度账户标识 |
| data.new_limit | int64 | 是／不可空 | 服务端返回 | 已预占量、已结算量或调整后的额度绝对值，以字段名为准 |
| data.policy_revision | string | 是／不可空 | 服务端返回 | 授权或计量策略版本；expected 前缀为调用方前置条件 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**：

```http
POST /internal/v1/quota-changes HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"account_id":"account_id_01","approval_id":"approval_id_01","input_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","expected_policy_revision":"example","new_limit":1}
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"account_id":"account_id_01","new_limit":1,"policy_revision":"example"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 模块验收与待决事项

如果供应商回执晚到，保留预占并进入对账；仅在可信证据确认零使用后释放，不按本地超时直接退款。

并发预占不能突破上限；相同物理调用重复回执只结算一次；确认无用量与实际结算冲突时不重复过账。

## 4. 任务协调

**版本与验收说明：** §4.1–4.11 的旧 OPEN 字段表和历史报文仅用于追溯 SEQ-01 业务行为；现行任务消费线规统一以 §7.2–7.3、控制面 V1.0.10 和 `openapi.task-coordination-v1-review.yaml` 为准（`OPEN_TASK`、`TaskInput`、`TaskSubmit`、`TaskOperation`、精确版本及摘要）。不可按旧 `OPEN`、`input.mcp_refs`、`state` 等字段开发新适配器。§4.8–4.11 是独立 P0-LOCAL 验收；首条 P0-BG 使用 §4.12 Worker 主动领取协议，显式 `BACKGROUND`、单模型、无 MCP；两个批次不共享租约，不自动切换。

治理层 `task-coordinator`。优先适配既有任务中心，不重做持久调度；自身只管理根任务、版本化实例、恢复和成果引用。图 2B：身份准入、受理、调度、查询是独立交互。

### SEQ-01 范围与逐跳接口清单

**本章当前修订范围：** SEQ-01 自然语言交办 → 本机执行 → 成果访问，供评审，不代表已实现、已联调或已完成 OpenAPI。SEQ-02 按单环节审批评审：任一有权审批人同意即通过；流程实例创建/查询、材料确认、派发核对的接口契约留待下一批；4.3–4.6 沿用原评审条目。桌面对外仍用[开放式任务三接口](https://www.workbuddy.cn/space/d/1123eTsse8SQ0nUe1hiE1t)的逻辑路径，不在本章原地改写对外协议、旧 Mock 或旧版响应；新字段及执行路由的对外映射另作兼容评审。

| 步骤 | 直接调用方 → 被调用方 | 请求或责任 | 回执与失败边界 |
|---|---|---|---|
| 预览 | 桌面面板 → 控制面 API | 保留 `POST /api/v2/task-drafts/preview` | 面板展示预览，用户确认前不建单。 |
| 领域预览 | 控制面 API → 任务协调 | 新增 4.7 `POST /internal/v1/task-drafts/preview` | 任务协调返候选方式、材料和授权工具给 BFF，再由 BFF 映射给面板。 |
| 确认与准入 | 桌面面板 → 控制面 API → 任务协调（两次独立 HTTP 调用） | 外部 `POST /api/v2/tasks` 不改路径；修订领域 4.1 `POST /internal/v1/tasks` | BFF 只映射员工上下文和输入。领域受理成功沿原路返回 `202`，不是执行成功。 |
| 权限与预算 | 任务协调 → 权限服务；任务协调 → 计量域 | 分别检查入口、材料、所选 MCP 和任务预算准入 | 仅当权威依赖同意才受理；预算准入不等于按物理调用预占。本章不新增计量 API，正式准入契约是联调前置。 |
| 本机领取 | 面板 → 控制面 API；控制面 API → 任务协调 | 专项方案的面板领取入口映射至领域 4.8 | 任务协调 → 身份服务签发执行委托；签发未确认不向 BFF 返回可执行租约。 |
| 执行与工具 | 面板 → 本机 Harness；Harness → 受管 MCP 入口；入口 → 企业系统 | 面板按当前租约启动 Harness；只装配本任务选中的已授权版本 | BFF 不转发模型正文，不做 MCP 代理；受管入口逐次核验当前执行租约（任务、设备、`claim_id`、`epoch` 与有效期）、所选工具版本的当前权限及计量要求；租约失效或无法验证时不发起新的工具调用。 |
| 续租与上报 | 面板 → 控制面 API；控制面 API → 任务协调 | 领域 4.9 续租、4.10 启动与进度、4.11 结果；桌面对外映射单独评审 | 当前纪元结果先由任务协调确认，再由 BFF 返回给面板；旧执行端不得更新状态。 |
| 状态与成果 | 面板 → 控制面 API；控制面 API → 任务协调/成果服务（按动作选择） | 状态继续 `GET /api/v2/tasks/{tid}` 对应领域 4.2；按既有成果接口申请短期访问票据 | 审核引用及可见性；成果内容由面板凭票据向成果服务读取，不复制到治理后端。 |

### SEQ-01 状态、身份与查证规则

- **状态归属：** 提交命令 `202 data.status=QUEUED` 是原受理回执；读取 `200 data.state` 是实时任务状态。OPEN 分支不在同一个响应重复 `status/state`。`QUEUED` 发出有效租约仍未开始；接纳 `STARTED` 后为 `RUNNING`。过期时进入 `RECONCILING` 并立即禁用该纪元；没有可靠停止或未执行证明，不重新领取。`RECONCILING` 可承载专项时序里的恢复核对，首批不新增对外状态枚举。
- **可信范围与纪元：** 写前依本次凭据重验租户、环境、服务调用方、员工、项目及设备；任务根、领取 ID 和纪元三者强绑定，使用服务端时间检查。租约类动作和新纪元授予用原子比较更新；到期或撤权使旧纪元不能续租、上报或被受管入口接受。只有确认旧尝试可安全重试且重新获准才发新纪元。`LOCAL` 不会因断线或不可用自动改成 `BACKGROUND`。
- **工具选择：** 预览只列可选项；确认时由调用方选定 `execution_mode` 及 MCP 版本引用，服务仅验证并保存精确选择，不代选、不把新版本静默换入。没有显式选择时工具列表为 `[]`。租约只允许装配已选且仍生效的工具；所选工具失权或失效则拒绝激活/续租，受管入口还须按调用再次验权。预览后的准入失败不派发，也不创建物理调用预占。
- **幂等与查证：** 写命令以租户、环境、可信客户端、委托员工、具体动作及目标路径为域，租约类另绑定可信设备。哈希经规范化的原输入，包括执行模式、工具版本、纪元及事件序号；同键异参 `409002`。提交超时：有 202 的 `Location` 就读该地址，没有任务 ID 就在原范围按原输入和原键重放 4.1；不得换键建新任务。领取/续租超时：可在同设备按原请求查证；只有仍有效且重新验权才允许重发可执行授权，不以旧回执延长时间；过期、撤权或被替代后拒绝，先查 4.2 再走恢复。事件和结果用原键恢复原接纳回执；若当前纪元已失效，不能把未接纳的旧写补进新尝试，历史成功回执也不授予执行权。事件超时未查明时不跳到下一序号。
- **联调待冻结：** 租约时长、续租间隔、幂等保留窗口和接口超时暂不定生产数值；均由服务端策略统一，示例时间不是默认值。幂等窗口需覆盖客户端重试及下游追账窗口，已过窗口不能把未知写视为未执行。预算准入适配、成果读回、身份签发与受管 MCP 撤权须用真实依赖联调，不在 BFF 新建领域表；按总体 §14.2 先验 P0-BG，再独立验 P0-LOCAL；共享只读 MCP 属于后续 P1-MCP。

### 类型与字段约定

`Task`：`task_id:id`、`kind:OPEN|WORKFLOW`、`state:QUEUED|RUNNING|WAITING_REVIEW|CANCELLING|CANCELLED|SUCCEEDED|FAILED|RECONCILING`、`attempt_id:id|null`、`artifact_refs:id[]`、`updated_at:time`。`Input`：`instruction:string(1–10000)` 与 `template_id/template_version:id` 二选一（WORKFLOW 时要两个字段）；`material_refs:id[]` 默认 `[]`；`project_ref:id` 可省略；`input_values:object` 默认为 `{}`（仅工作流，按已发布模板 Schema 校验）。

对下列 OPEN 任务：`execution_mode` 是调用方明确选定的 `LOCAL|BACKGROUND`（P0-BG 优先，P0-LOCAL 独立验收）；`McpRef` 包含 `mcp_ref:id`、`version_id:id`。若上下文需委托，BFF 传可信员工签名委托；不传明文工具凭据。本文 OPEN 分支均为新目标，不能据此覆盖在用协议。

### 4.0 任务读取：现有入口与分页约定

以下入口已在任务域实现，并已列入 `openapi.task-coordination-v1-review.yaml`。调用方为控制面服务及可信员工上下文，沿用既有成功封装；不透传桌面令牌。路由注册不等于生产装配完成，尤其不能以只读部署代替成果授权或真实任务执行验证。

| 入口 | 查询与返回 | 当前行为 / 验收要点 |
|---|---|---|
| `GET /internal/v1/tasks` | `project_ref`、`status`、`kind`、`cursor`、`limit` 均可选；`limit` 默认 50、范围 1–100。返回 `200 data:{items,next_cursor}` | 按权威任务 ID 稳定续页；游标绑定租户、环境、通道、员工、设备、筛选及页大小。页内先验证当前可见性和筛选，撤权后不继续暴露记录。列表游标失效或上下文不符按无效请求处理。只读部署的列表不证明具备成果访问权。 |
| `GET /internal/v1/tasks/{task_id}/events` | `after_sequence` 与 `cursor` 二选一或均省略（从 0 开始）；`limit` 默认 50、范围 1–100。返回 `200 data:{items,next_cursor}` | 先验 `task.read` 和 `task.event.read`，再在首次读取时固定 `snapshot_sequence` 水位；事件按任务级 `sequence` 递增。续页不混入之后写入的事件。游标失效、绑定不符或起点高于水位按冲突处理；重新读取任务快照再续读，不把冲突解释为空页。 |

两条读接口均拒绝未知、重复或空查询参数；权限或必要下游不可判定不返回成功空页。`next_cursor:null` 表示本次查询无后续页。任务来源、执行引擎和关联资源/计划筛选是后续字段增量，不接受客户端自报的触发来源，不在 BFF 分页后补筛，不另建任务 ID。操作查证 `GET /internal/v1/task-operations/{operation_id}` 和领取查证 `GET /internal/v1/tasks/{task_id}/claims/{claim_id}` 亦已有评审 OpenAPI；沿用各自对象 ID、范围及授权，不能用根任务 ID 代替操作 ID。

### 4.1 根任务创建并受理：`POST /internal/v1/tasks`

**调用方：** BFF＋已验证操作人。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** OPEN 重新校验员工、项目、材料、入口、执行方式、任务预算及所选 MCP 的生效版本；原子保存根任务、稳定独立的 `operation_id` 与幂等回执后才返回 `202`。不签发租约、不调度本机，也不进行物理调用预占。首条 P0-BG 优先联调 BACKGROUND 单模型且无附加资源；P0-LOCAL 另行验收。请求任一模式未授权或未开放时拒绝，不转换为另一模式。下列表格保留 WORKFLOW 既有请求和回执基线；大树 WORKFLOW 的入口、权威绑定、派发和回执读回增量以 §5.0.1 为准，不影响 OPEN 和 Worker/Harness 启动路径。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

无。

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| kind | OPEN\|WORKFLOW | 是／不可空 | 无 | 对象类别 |
| input | Input | 是／不可空 | 无 | 当前任务的指令或模板输入对象 |
| execution_mode | LOCAL / BACKGROUND | 条件必填／不可空 | 无 | OPEN 必填；WORKFLOW 本轮沿用原契约、不传此字段。 |
| input.mcp_refs | McpRef[]（最多 16） | 否／不可空 | [] | 仅 OPEN 可传。本次显式选中的生效工具版本引用；省略不装配；拒绝重复能力引用。 |
| input.mcp_refs[].mcp_ref | id | 条件必填／不可空 | 无 | 已登记的 MCP 能力引用；每个元素必填。 |
| input.mcp_refs[].version_id | id | 条件必填／不可空 | 无 | 与能力绑定的生效版本；每个元素必填。 |
| input.instruction | string | 条件必填／不可空 | 无 | OPEN 必填，1–10000 字符，不得为空白；WORKFLOW 沿用原互斥规则。 |
| input.template_id | id | 否／不可空 | 省略或按条件校验 | 已发布模板及版本标识；工作流两项同时必填 |
| input.template_version | id | 否／不可空 | 省略或按条件校验 | 已发布模板及版本标识；工作流两项同时必填 |
| input.material_refs | id[] | 否／不可空 | [] | OPEN 最多 32 项，确认后按当前授权重验；WORKFLOW 限制不在本轮调整。 |
| input.project_ref | id | 否／不可空 | 省略或按条件校验 | 作用域内的项目引用 |
| input.input_values | object | 否／不可空 | {}（仅工作流） | 已发布模板输入对象，仅工作流使用，以该模板 Schema 校验 |
| client_context_ref | id | 否／不可空 | 不使用客户端上下文 | 当前任务上下文引用，仅用于缩小可信范围 |
| deadline_at | time | 否／不可空 | 采用模板/执行策略上限并在结果中回显 | 权威执行策略下的截止时间 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 权威受理回执 | OPEN 指向独立操作查询 `/internal/v1/task-operations/{operation_id}`（§7.3）；WORKFLOW 依其独立契约。 |

**Response Body：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.task_id | id | 是／不可空 | 服务端返回 | 根任务标识 |
| data.kind | OPEN\|WORKFLOW | 条件必填／不可空 | 服务端返回 | 仅 WORKFLOW 沿用原字段；OPEN 回执不返回。 |
| data.state | QUEUED\|RUNNING\|WAITING_REVIEW\|CANCELLING\|CANCELLED\|SUCCEEDED\|FAILED\|RECONCILING | 条件必填／不可空 | 服务端返回 | 仅 WORKFLOW 沿用原字段；OPEN 回执不返回。 |
| data.attempt_id | id\|null | 条件必填／可空 | 服务端返回 | 仅 WORKFLOW 沿用原字段；OPEN 回执不返回。 |
| data.artifact_refs | id[] | 条件必填／不可空 | 服务端返回 | 仅 WORKFLOW 沿用原字段；OPEN 回执不返回。 |
| data.updated_at | time | 条件必填／不可空 | 服务端返回 | 仅 WORKFLOW 沿用原字段；OPEN 回执不返回。 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | OPEN 固定 QUEUED；WORKFLOW 沿用原状态语义。均不表示完成。 |
| data.operation_id | id | 是／不可空 | 权威受理记录 | OPEN 由权威域生成，独立于 task_id，均与原受理回执绑定。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 400 | `400003` | 模式、材料列表或工具引用非法 | 修正枚举、值域或字段组合 |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 材料或能力不存在/不可见 | 核对引用，不能据此推断隐藏对象是否存在 |
| 409 | `409001` | 已选工具版本不再生效或任务状态不允许操作 | 查任务和原操作；不能变更设备、纪元或换键绕过 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 429 | `429003` | 项目用量额度耗尽 | 查询项目额度或办理调额 |
| 429 | `429004` | 其他主体用量额度耗尽 | 查询实际用量主体额度，不当成限频处理 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503001` | 确认保存所需数据库不可用 | 恢复后按原操作核对 |
| 503 | `503002` | 权限或身份授权依赖不可用 | 阻断；授权依赖恢复后重验 |
| 503 | `503003` | 预算或其他必需依赖不可用 | 阻断依赖动作；未知写结果先核对 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充：** 旧业务类别的互斥语义保留；现行 OPEN_TASK 请求按 §7.3 的 TaskSubmit。`operation_id` 由任务权威域生成并持久绑定本次操作与 `task_id`，两者独立，不从实例或引擎运行 ID 推导。重放复用原操作与任务，不创建第二条。

**示例**

**请求**：

```http
POST /internal/v1/tasks HTTP/1.1
Host: service.example.com
Authorization: Bearer <bff-service-token>
X-Task-Delegation: <trusted-delegation>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"kind":"OPEN","execution_mode":"LOCAL","input":{"instruction":"根据部署手册整理上线前检查清单","material_refs":["mat_01"],"mcp_refs":[{"mcp_ref":"mcp_manual","version_id":"ver_03"}]}}
```

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/task-operations/op_01

{"code":0,"message":"success","data":{"task_id":"task_01","status":"QUEUED","operation_id":"op_01"}}
```

**典型错误响应**：

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json
X-Request-ID: req-example

{"code":400002,"message":"缺少必填参数","data":null}
```

**业务试点的后台入队门禁：** `-pilot` 的任务监听器为每个新 `BACKGROUND` 提交强制调用 Identity 的 `POST /internal/v1/identity/task-login-origins`。在同一 Governance 受理事务内，登记回执中的 `task_id` 必须与待提交任务匹配；失败、超时或回执不匹配时回滚任务、尝试和受理回执，Worker 无法领取。Identity 与 Governance 不共用数据库事务；Identity 已登记但 Governance 未确认提交时，不把来源记录当作已受理证明。已受理的同键重放在完成本次鉴权后返回原回执，不再次登记；`LOCAL` 不调用登记接口。`-local` 冒烟不启用此业务监听器。

### 4.2 查询根任务与可见成果引用：`GET /internal/v1/tasks/{tid}`

**调用方：** BFF／被授权的执行域。**语义：** 读。

**行为：** 200 表示查询成功，允许任务为 FAILED 或 RECONCILING。本接口仅查根任务快照，不携带 operation_id 查询参数；原受理操作独立查询 `/internal/v1/task-operations/{operation_id}`，再用回执 task_id 查任务。读结果只包含状态与授权成果引用，不返回执行委托、连接凭据或租约控制能力。现行响应采用 §7.3 的 Task Schema。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| tid | id | 是／不可空 | 无 | 根任务标识 |

**Query 参数**

无。操作恢复使用独立 `GET /internal/v1/task-operations/{operation_id}`。

**Request Body**

不发送 Body。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.task_id | id | 是／不可空 | 服务端返回 | 根任务标识 |
| data.kind | OPEN\|WORKFLOW | 是／不可空 | 服务端返回 | 对象类别 |
| data.operation_id | id | 条件必填／不可空 | 受理记录 | 仅 OPEN 返回，源自已持久受理回执。 |
| data.execution_mode | LOCAL / BACKGROUND | 条件必填／不可空 | 任务记录 | 仅 OPEN 返回，提交时已锁定，断线不改变。 |
| data.state | QUEUED\|RUNNING\|WAITING_REVIEW\|CANCELLING\|CANCELLED\|SUCCEEDED\|FAILED\|RECONCILING | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.attempt_id | id\|null | 是／可空 | 服务端返回 | 执行尝试的稳定标识 |
| data.artifact_refs | id[] | 是／不可空 | 服务端返回 | 当前可见或本次上报的成果引用列表 |
| data.updated_at | time | 是／不可空 | 服务端返回 | 实际事件、创建、更新、检查、消费或记录时点，以字段名为准 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400003` | 查询参数格式/组合不合法 | 修正枚举、值域或字段组合 |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503001` | 确认查询所需数据库不可用 | 恢复后按原操作核对 |
| 503 | `503002` | 授权服务不可用 | 阻断；授权依赖恢复后重验 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**（无 Body）：

```http
GET /internal/v1/tasks/task_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <bff-service-token>
X-Task-Delegation: <trusted-delegation>
X-Request-ID: req-example
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"task_id":"task_01","kind":"OPEN","operation_id":"op_01","execution_mode":"LOCAL","state":"QUEUED","attempt_id":null,"artifact_refs":[],"updated_at":"2026-12-19T12:00:00Z"}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 4.3 请求业务取消：`POST /internal/v1/tasks/{tid}/cancellations`

**调用方：** BFF＋具有取消权的员工。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 202 参见字段表（CANCELLING 或已有终态按契约处理）＋Location。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| tid | id | 是／不可空 | 无 | 根任务标识 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| reason | string | 否／不可空 | 不填写 | 本次人工办理或查证的说明 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 由受理方生成 | 状态查询地址；续改指向新任务，对账沿用原操作。 |

**Response Body：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.task_id | id | 是／不可空 | 服务端返回 | 根任务标识 |
| data.kind | OPEN\|WORKFLOW | 是／不可空 | 服务端返回 | 对象类别 |
| data.state | QUEUED\|RUNNING\|WAITING_REVIEW\|CANCELLING\|CANCELLED\|SUCCEEDED\|FAILED\|RECONCILING | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.attempt_id | id\|null | 是／可空 | 服务端返回 | 执行尝试的稳定标识 |
| data.artifact_refs | id[] | 是／不可空 | 服务端返回 | 当前可见或本次上报的成果引用列表 |
| data.updated_at | time | 是／不可空 | 服务端返回 | 实际事件、创建、更新、检查、消费或记录时点，以字段名为准 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | 规范的受理状态；和领域 state 一致，不表示完成。 |
| data.operation_id | id | 是／不可空 | 权威受理记录 | 稳定的受理操作标识，映射待定。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充：** 若按现行接口受理异步操作，操作 ID 由责任域独立生成并与原业务对象持久关联，不等同于任务、实例或引擎运行 ID；查询及恢复使用 §7 和各自权威域的既有接口。同步读写不额外引入操作 ID。

**示例**

**请求**：

```http
POST /internal/v1/tasks/task_01/cancellations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{}
```

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/tasks/task_01

{"code":0,"message":"success","data":{"task_id":"task_01","kind":"OPEN","state":"CANCELLING","attempt_id":null,"artifact_refs":[],"updated_at":"2026-12-19T12:00:00Z","status":"CANCELLING","operation_id":"op_01"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 4.4 基于原成果发起续改：`POST /internal/v1/tasks/{tid}/continuations`

**调用方：** BFF＋具对应成果权限的员工。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 202 新根任务 参见字段表＋Location，服务端记录父任务关联。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| tid | id | 是／不可空 | 无 | 根任务标识 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| input | Input | 是／不可空 | 无 | 当前任务的指令或模板输入对象 |
| input.instruction | string | 否／不可空 | 省略或按条件校验 | 开放任务的自然语言指令，1–10000 字符 |
| input.template_id | id | 否／不可空 | 省略或按条件校验 | 已发布模板及版本标识；工作流两项同时必填 |
| input.template_version | id | 否／不可空 | 省略或按条件校验 | 已发布模板及版本标识；工作流两项同时必填 |
| input.material_refs | id[] | 否／不可空 | [] | 本次任务输入所引用的材料列表 |
| input.project_ref | id | 否／不可空 | 省略或按条件校验 | 作用域内的项目引用 |
| input.input_values | object | 否／不可空 | {}（仅工作流） | 已发布模板输入对象，仅工作流使用，以该模板 Schema 校验 |
| source_artifact_ref | id | 是／不可空 | 无 | 用于续改的原成果引用，须重验访问权限 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 由受理方生成 | 状态查询地址；续改指向新任务，对账沿用原操作。 |

**Response Body：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.task_id | id | 是／不可空 | 服务端返回 | 根任务标识 |
| data.kind | OPEN\|WORKFLOW | 是／不可空 | 服务端返回 | 对象类别 |
| data.state | QUEUED\|RUNNING\|WAITING_REVIEW\|CANCELLING\|CANCELLED\|SUCCEEDED\|FAILED\|RECONCILING | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.attempt_id | id\|null | 是／可空 | 服务端返回 | 执行尝试的稳定标识 |
| data.artifact_refs | id[] | 是／不可空 | 服务端返回 | 当前可见或本次上报的成果引用列表 |
| data.updated_at | time | 是／不可空 | 服务端返回 | 实际事件、创建、更新、检查、消费或记录时点，以字段名为准 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | 规范的受理状态；和领域 state 一致，不表示完成。 |
| data.operation_id | id | 是／不可空 | 权威受理记录 | 稳定的受理操作标识，映射待定。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充：** 旧业务类别的互斥语义保留；现行 OPEN_TASK 请求按 §7.3 的 TaskSubmit。`operation_id` 由任务权威域生成并持久绑定本次操作与 `task_id`，两者独立，不从实例或引擎运行 ID 推导。重放复用原操作与任务，不创建第二条。

**示例**

**请求**：

```http
POST /internal/v1/tasks/task_01/continuations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"input":{"instruction":"整理会议记录"},"source_artifact_ref":"source_artifact_ref_01"}
```

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/tasks/task_01

{"code":0,"message":"success","data":{"task_id":"task_01","kind":"OPEN","state":"QUEUED","attempt_id":null,"artifact_refs":[],"updated_at":"2026-12-19T12:00:00Z","status":"QUEUED","operation_id":"op_01"}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 4.5 退回后提交新材料版本：`POST /internal/v1/workflow-instances/{iid}/resubmissions`

**调用方：** BFF＋模板实例发起人。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 202 参见字段表＋指向原实例根任务状态的 Location。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| iid | id | 是／不可空 | 无 | 物理调用、实例或审计意图标识，以路径资源为准 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| material_ref | id | 是／不可空 | 无 | 新提交材料的稳定版本引用 |
| expected_version | int64 | 是／不可空 | 无 | 当前要求匹配或更新后的材料代次；≥1 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 由受理方生成 | 状态查询地址；续改指向新任务，对账沿用原操作。 |

**Response Body：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.instance_id | id | 是／不可空 | 服务端返回 | 工作流实例标识 |
| data.material_version | int64 | 是／不可空 | 服务端返回 | 当前要求匹配或更新后的材料代次 |
| data.state | string | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | 规范的受理状态；和领域 state 一致，不表示完成。 |
| data.operation_id | id | 是／不可空 | 权威受理记录 | 稳定的受理操作标识，映射待定。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充：** 若按现行接口受理异步操作，操作 ID 由责任域独立生成并与原业务对象持久关联，不等同于任务、实例或引擎运行 ID；查询及恢复使用 §7 和各自权威域的既有接口。同步读写不额外引入操作 ID。

**示例**

**请求**：

```http
POST /internal/v1/workflow-instances/record_01/resubmissions HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"material_ref":"material_ref_01","expected_version":1}
```

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/tasks/task_01

{"code":0,"message":"success","data":{"instance_id":"instance_id_01","material_version":1,"state":"QUEUED","status":"QUEUED","operation_id":"op_01"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 4.6 获取可发起模板：`GET /internal/v1/workflow-templates`

**调用方：** BFF＋实际员工。**语义：** 读。

**行为：** 200 分页 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**Path 参数**

无。

**Query 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| project_ref | id | 否／不可空 | 当前授权范围 | 作用域内的项目引用 |
| limit | int | 否／不可空 | 50 | 每页条目上限；在余额对象中为账户额度上限 |
| cursor | string | 否／不可空 | 首屏 | 控制下一页的范围绑定游标 |

**Request Body**

不发送 Body。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.items | array<{template_id:id,version_id:id,name:string,input_schema:object}> | 是／不可空 | 服务端返回 | 本页条目；无条目为空数组 |
| data.items[].template_id | id | 是／不可空 | 服务端返回 | 已发布模板及版本标识；工作流两项同时必填 |
| data.items[].version_id | id | 是／不可空 | 服务端返回 | 候选记录指定版本的标识 |
| data.items[].name | string | 是／不可空 | 服务端返回 | 对象的显示名称 |
| data.items[].input_schema | object | 是／不可空 | 服务端返回 | 发布模板的输入 Schema，方言待确认 |
| data.next_cursor | string\|null | 是／可空 | 服务端返回 | 下一页游标；无下一页为 null |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400003` | 请求参数不合法 | 按字段约束修正参数 |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**（无 Body）：

```http
GET /internal/v1/workflow-templates HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"items":[],"next_cursor":null}}
```

**典型错误响应**：

```http
HTTP/1.1 400 Bad Request
Content-Type: application/json
X-Request-ID: req-example

{"code":400003,"message":"请求参数不合法","data":null}
```

### 4.7 任务草稿预览（SEQ-01）：`POST /internal/v1/task-drafts/preview`

**费率数据源（业务试点）：** `-pilot` 从费率所有者的 PostgreSQL 通过专用只读账号连接 `task_tariff.versions`；不允许注入静态报价。由数据库管理员预装 `btree_gist`，在费率库应用 Governance 的 `schema/007_task_tariffs.sql`，仅向运行账号授予 schema `USAGE` 和版本表 `SELECT`。费率发布角色与运行角色分离，发布前应在隔离环境验证完整费率清单，不提供公开写入接口。每个版本按租户与环境原子追加，禁止重叠生效和原位修改；`resources` 中每项用 `fence`（精确资源引用、绑定、代次）匹配 `model`、`tools`、`call` 或明确的 `free`，有价费率由十进制字符串 `units` 与正整数 `quantity` 表示。预览仅取当前生效版本，与权威执行上限计算；历史结算适配器按预占时锁定的版本读回，过期版本可读，缺失或不可用拒绝，不退回当前版本。缺费率库、专用只读权限、有效当前版本或执行上限来源时，业务试点不启动；隔离 `-local` 不依赖该库。

**直接调用方：** 控制面 API（BFF）；桌面不直接调用 `/internal/v1`。

**语义：** 只读解析和预算预检，不要求 `Idempotency-Key`。按 `TaskInput` 显式基础配置和资源/工具选集，核验当前材料、项目、员工权限、生效版本、执行位置与预算，返回规范化输入、合成运行配置引用、两个摘要及原截止。任务域可持久保存短期确认依据，但不建任务、操作或租约，不预占额度、不派发、不调用模型或 MCP。响应不返回 `task_id` 或凭据。有效预览绑定可信员工、租户、环境、设备、泳道、项目、原输入和合成配置，预览结果不是授权票据；首次提交仍须重新验权、校验原预览及当前配置和预算。目标契约允许续改上下文；当前 Go HTTP 实现尚不支持续改预览，提供非 null `continuation` 返回 `503002`，不降级为新建任务。以下字段以 `openapi.task-coordination-v1-review.yaml` 的 `previewTask`、`TaskInput`、`TaskPreview` 及 `internal/task-coordinator/model.go`、`http.go`、`service.go` 为准，不将目标能力写成已接通事实。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | `Bearer <短期服务凭据>` | 是／不可空 | 无 | 面向任务协调的 BFF 服务凭据；不得转发桌面会话令牌。 |
| X-Task-Delegation | 签名短期委托 | 代理员工／设备时必填 | BFF 受信代办 | 本接口为员工代办场景，由可信员工及设备会话派生；验证独立受众和委托链，正文不接受自报设备或身份。 |
| X-Request-ID | string（1–128） | 否／不可空 | 由入口生成 | 按公共约定回传；不是任务、租约或幂等凭据。 |
| traceparent / tracestate | string | 否／不可空 | 可信上游 | 仅合法可信上下文接续；tracestate 与可信 traceparent 同用，均非授权依据。 |
| Content-Type | application/json | 是／不可空 | 无 | 严格解析 JSON；拒绝未知字段和未允许的 null。 |

**Path 参数**

无。

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| input | TaskInput | 是／不可空 | 无 | 完整显式选择，不接受旧顶层 `instruction` 等简化字段。 |
| input.kind | OPEN_TASK / REQUIREMENT | 是／不可空 | 无 | 内部线值也是 OPEN_TASK（不是 OPEN）。 |
| input.project_ref | id | 否／不可空 | 不显式指定 | REQUIREMENT 必填；仅允许缩小可信范围。 |
| input.instruction | string（1–4096 字符） | 是／不可空 | 无 | 员工指令，不得为空白。 |
| input.material_refs | Ref[]（最多 100） | 是／不可空 | 无 | 精确材料版本引用，允许显式 `[]`，逐项验权。 |
| input.execution_mode | LOCAL / BACKGROUND | 是／不可空 | 无 | 显式选择，不自动切换。 |
| input.runtime_config_ref | RuntimeConfigRef | 是／不可空 | 无 | 授权目录的基础模型配置，服务端解析；不是合成配置或凭据。 |
| input.runtime_resources | RuntimeResourceSelection[]（最多 100） | 是／不可空 | 无 | 显式选集，空数组表示不选，禁止静默装配；同资源 ID 不重复。 |
| input.runtime_resources[].kind | SKILL / MCP / PLUGIN | 是／不可空 | 无 | 精确类型。 |
| input.runtime_resources[].resource_ref | Ref | 是／不可空 | 无 | 精确资源版本及摘要。 |
| input.runtime_resources[].tool_keys | id[]（最多 100，唯一项） | 是／不可空 | 无 | MCP 至少一项；Skill、插件必须为 `[]`；依赖不能扩大工具权限。 |
| continuation | ContinuationContext | 否／不可空 | 不提供 | 目标续改上下文，当前 Go 接入缺口如上。 |
| continuation.parent_task_id | id | 是／不可空（适用时） | 无 | 父任务。 |
| continuation.artifact_refs | Ref[]（最多 100） | 是／不可空（适用时） | 无 | 锁定续改的确切成果版本，首次提交须完全匹配。 |

`Ref` 与 `RuntimeConfigRef` 均为严格对象 `{id,version_id,digest}`，三字段均必填且非 null。ID 长度 1–128、匹配 `^[A-Za-z0-9_.:-]+$`；摘要匹配 `^sha256:[a-f0-9]{64}$`。选集及工具键由任务域规范化排序，不能以 `latest`、名称或未批准替换版本。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128） | 是／不可空 | 入口确定 | 追踪标识。 |
| Content-Type | application/json | 是／不可空 | 无 | 成功和失败的统一 JSON 信封。 |
| Cache-Control | no-store | 是／不可空 | 固定 | 不得缓存身份相关结果、租约或执行委托。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | int | 是／不可空 | 0 | 成功固定为 0。 |
| message | string | 是／不可空 | success | 固定成功文案，不用于逻辑判断。 |
| data | object | 是／不可空 | 服务端 | 本次结果。 |
| data.input | TaskInput | 是／不可空 | 服务端 | 规范化确认输入，客户端应原样用于确认；不返回材料正文。 |
| data.input_digest | sha256 摘要 | 是／不可空 | 服务端 | 规范化输入摘要。 |
| data.budget | Budget | 是／不可空 | 服务端 | 当前预算预检，不是已预占事实。 |
| data.budget.status | AVAILABLE / INSUFFICIENT / UNKNOWN | 是／不可空 | 服务端 | INSUFFICIENT 或 UNKNOWN 不能受理。 |
| data.budget.estimated_units | 十进制非负数字字符串 | 是／不可空 | 服务端 | 按当前费率与执行上限估算；不使用浮点数。 |
| data.budget.unit | string（1–256 字符） | 是／不可空 | 服务端 | 计量单位。 |
| data.allowed_execution_modes | LOCAL / BACKGROUND 数组（最多 100） | 是／不可空 | 服务端 | 当前获准执行方式；所选方式不获准或存在阻塞时当前实现清空。P0-BG 优先，LOCAL 另验，不表示真实执行已验收。 |
| data.missing_permissions | id[]（最多 100） | 是／不可空 | [] | 缺失权限，须解决后重新预览。 |
| data.blocking_issues | TaskPreviewIssue[]（最多 100） | 是／不可空 | [] | 结构化阻塞项。 |
| data.blocking_issues[].kind | MISSING_MATERIAL / AMBIGUOUS_INTENT / UNSUPPORTED_OUTPUT | 是／不可空 | 服务端 | 按枚举处理。 |
| data.blocking_issues[].message | string（1–4096 字符） | 是／不可空 | 服务端 | 仅展示，不作为程序判定。 |
| data.blocking_issues[].choices | string[]（最多 100，单项 1–256 字符） | 是／不可空 | [] | 可修正候选，用户选择后重预览。 |
| data.expected_outputs | string[]（最多 100，单项 1–256 字符） | 是／不可空 | 服务端 | 预期输出，不是成果承诺。 |
| data.expires_at | RFC 3339 日期时间 | 是／不可空 | 服务端 | 原确认截止，提交前不得由客户端刷新。 |
| data.preview_digest | sha256 摘要 | 是／不可空 | 服务端 | 确认摘要，绑定可信范围、输入、原期限与合成配置等完整预览。 |
| data.continuation | ContinuationContext / null | 是／可空 | 服务端 | 续改上下文；普通新建为 null。 |
| data.effective_runtime_config_ref | RuntimeConfigRef / null | 是／可空 | 服务端 | 已核验且允许提交时为精确合成引用；阻塞时为 null，不得提交。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正 JSON 或字段类型 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或头 |
| 400 | `400003` | 请求参数不合法 | 修正枚举、值域或字段组合 |
| 401 | `401001` | 未提供有效凭据 | 获取有效凭据，不用正文补报身份 |
| 401 | `401002` | 凭据已过期 | 刷新凭据后重新鉴权 |
| 403 | `403001` | 当前主体无操作权限 | 核对设备、任务、项目或工具权限；不盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用，不能据此推断隐藏对象是否存在 |
| 409 | `409001` | 当前业务状态或确认输入不允许操作 | 核对当前配置与条件后重新预览 |
| 429 | `429002` | 请求频率超限 | 退避；若有 Retry-After 则遵循 |
| 500 | `500001` / `500002` | 服务内部异常／托管配置错误 | 按请求 ID 追查 |
| 502 | `502001` | 上游响应不符合契约 | 阻断，核对上游契约 |
| 503 | `503002` | 身份、权限或当前不支持的续改依赖不可用 | 阻断；依赖恢复后重验 |
| 503 | `503003` / `503004` | 必需依赖不可用／容量耗尽 | 阻断或退避，不降级 |
| 504 | `504001` | 等待上游超时 | 依赖恢复后重新预览 |

错误使用同一信封，`data:null`；按上表保留实际 HTTP 状态。表列 OpenAPI 目标错误集合，实际实现按已接入依赖和现有错误映射返回，不宣称所有能力可用；可说明的业务阻塞也可返回 HTTP 200 的预览，但禁止据此提交。

**示例**

**请求**：

```http
POST /internal/v1/task-drafts/preview HTTP/1.1
Host: governance.example.com
Authorization: Bearer <bff-service-token>
X-Task-Delegation: <trusted-delegation>
X-Request-ID: req_seq01
Content-Type: application/json

{"input":{"kind":"OPEN_TASK","instruction":"整理上线前检查清单","material_refs":[],"execution_mode":"BACKGROUND","runtime_config_ref":{"id":"runtime_config_001","version_id":"runtime_config_v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},"runtime_resources":[]}}
```

**成功响应（P0-BG 单模型无工具，结构示例，摘要及预算非实际测量）**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req_seq01
Cache-Control: no-store

{"code":0,"message":"success","data":{"input":{"kind":"OPEN_TASK","instruction":"整理上线前检查清单","material_refs":[],"execution_mode":"BACKGROUND","runtime_config_ref":{"id":"runtime_config_001","version_id":"runtime_config_v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"},"runtime_resources":[]},"input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","budget":{"status":"AVAILABLE","estimated_units":"10","unit":"TOKEN"},"allowed_execution_modes":["BACKGROUND"],"missing_permissions":[],"blocking_issues":[],"expected_outputs":["摘要"],"expires_at":"2026-12-20T04:10:00Z","preview_digest":"sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","continuation":null,"effective_runtime_config_ref":{"id":"effective_config_001","version_id":"effective_config_v1","digest":"sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"}}}
```

**典型错误响应**：

```http
HTTP/1.1 503 Service Unavailable
Content-Type: application/json
X-Request-ID: req_seq01
Cache-Control: no-store

{"code":503002,"message":"授权服务不可用","data":null}
```

**执行上限来源（业务试点）：** 在运行权威主库依次应用 `schema/008_execution_bounds.sql`、`schema/009_execution_bounds_publication.sql`；启动装配通过独立只读句柄读取 `execution_caps.attestations`，运行账号只授予 schema `USAGE` 与表 `SELECT`，禁止授予发布函数执行权或发布世代写权限。确认由能实际限制物理调用的运行组件发布并续期，每次最多 2 分钟，不能由任务提交方、费率发布方或 Governance 读角色自报；尚无续期组件时不得用长期记录或测试数据代替。按租户、环境、通道和规范化的精确配置查找确认，配置包含资源版本、绑定代次、所选工具及 Harness 计划等，但不替代员工授权。确认须覆盖全部绑定，模型须明确调用次数与单次输入/输出 token 上限；MCP 仅含已选工具，各自给出次数上限。未找到、已撤销、过期、范围错配或主库不可用时拒绝估价和新调用前的预算计算；不回退到基础配置或默认值。调用前预算计算用可信运行组件对最终请求测得的输入和设置的输出上限，预占及放行仍须经过计量；这项适配不等于已经接通模型网关或实测物理调用。

**运行权威发布协议（数据库内部，不新增公开 API）：** 迁移 009 先撤销已有未受发布世代约束的确认。运行权威管理员在 `publication_heads` 中为每个租户、环境、通道、精确配置摘要预置唯一专用发布登录角色，初始世代为 0。发布者没有确认表及世代表的直接写权；仅授予 schema `USAGE` 及下列函数 `EXECUTE`，函数所有者使用独立不可登录角色，固定搜索路径，基于数据库真实登录身份校验范围。

| 权威操作 | 输入及并发约束 | 结果 |
|---|---|---|
| `publication_state` | 精确配置范围 | 读取当前发布世代、阻断状态；读回不是放行许可 |
| `publish_bounds` | 精确范围、原世代、实际能力重新核验时刻、完整资源上限 | 锁定世代行后比较版本及阻断状态；观察须在数据库时间前 10 秒内、晚于既有确认且不早于配置授权时刻；有效期为观察后 2 分钟，成功世代加 1 |
| `revoke_bounds` | 精确范围，不依赖旧世代 | 同一行锁内持久阻断并撤销确认，首次发布前也可阻断；重复撤销读回同一世代 |

发布和撤销在同一权威数据库事务中排序。撤销后普通续期不能复活确认；恢复由管理员核验真实能力及发布者，在同一事务解除阻断、递增世代并更新 `observations_after` 为数据库当前时间，不得删除重建世代。只有新的实际观察才可重新发布；提交结果未知时只查证世代并重新观察，不能拿重放回执推断出站许可。运行权威必须另行完成配置解析及实际限额执行，数据库不会证明网关具有相应能力。网关候选组件已接入 PostgreSQL 权威发布、周期续期、停止撤销及逐次本地输入/输出上限门禁。`CapabilityProfile` 必须由真实配置解析方提供 `ExecutionBoundsProfileKey` 对应精确配置，锁定 tokenizer 与供应商协议摘要。`RuntimeInspector` 每轮须返回实际单模型完整绑定、可信分词、供应商输出封顶、真实任务级计量次数及排他网关路径的观察证据；不能以配置存在或测试数据替代。生产构造 `NewGateway` 强制要求 `Capability`，无确认时拒绝。运行组件从发布主库取观察起点，再执行实际观察，8 秒内可靠提交原世代比较；每 30 秒续期，截止为观察后 2 分钟。首次或续期失败、分词异常及发现其他发布世代时立即停止本地新调用，使用独立 5 秒截止尽力撤销；撤销不可用则原确认至多存续 2 分钟。正常停机同样撤销，停止实例不可重新启动。运行调用在准备与持久发送标记前用 2 秒截止重新读回权威世代，授权回执必须绑定此次世代且不超其截止；旧世代不随续期获准重新发送。上述是组件级连接及门禁，不是撤权与计量、物理发送的分布式原子顺序。真实 `RuntimeInspector` 依赖、实际模型 tokenizer、身份计量 `Authority`、排他网络出口及进程装配尚未接通，因此不向正式环境发布可执行确认。

### 4.8 本机执行领取（SEQ-01）：`POST /internal/v1/tasks/{tid}/claims`

**直接调用方：** 控制面 API（BFF）；桌面不直接调用 `/internal/v1`。

**语义：** 同步领取命令，改变任务的执行权属状态，成功 `200`；不是新增对外资源，不返回 `Location`。只允许 `OPEN + LOCAL`。任务中心校验员工、设备、任务、环境与当前资格，原子保留一个领取槽并锁定新纪元，再请求身份服务签发受限委托；只有两者均已确认才返回可执行租约。租约保留或签发结果未知时，不返回凭据，不启动 Harness；由任务中心按原领取记录核对并清理，不能抢占或另发可执行租约。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | `Bearer <短期服务凭据>` | 是／不可空 | 无 | 面向任务协调的 BFF 服务凭据；不得转发桌面会话令牌。 |
| X-Task-Delegation | 签名短期委托 | 是／不可空 | BFF 受信代办 | 由可信员工上下文派生；租约类同时绑定可信设备会话，正文不接受自报设备或身份。 |
| X-Request-ID | string（1–128） | 否／不可空 | 由入口生成 | 按公共约定回传；不是任务、租约或幂等凭据。 |
| Content-Type | application/json | 是／不可空 | 无 | 严格解析 JSON；拒绝未知字段和未允许的 null。 |
| Idempotency-Key | string（1–128） | 是／不可空 | 无 | 原命令重试使用原键；授权和租约有效性优先。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| tid | id | 是／不可空 | 无 | 根任务标识。 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| 请求体 | object | 是／不可空 | {} | 当前版本只接受空对象；设备、员工、环境和执行方式由已验证上下文与任务记录决定。 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128） | 是／不可空 | 入口确定 | 追踪标识。 |
| Content-Type | application/json | 是／不可空 | 无 | 成功和失败的统一 JSON 信封。 |
| Cache-Control | no-store | 是／不可空 | 固定 | 不得缓存身份相关结果、租约或执行委托。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | int | 是／不可空 | 0 | 成功固定为 0。 |
| message | string | 是／不可空 | success | 固定成功文案，不用于逻辑判断。 |
| data | object | 是／不可空 | 服务端 | 本次结果。 |
| data.task_id | id | 是／不可空 | 服务端 | 根任务标识。 |
| data.claim_id | id | 是／不可空 | 服务端 | 当前租约标识。 |
| data.attempt_id | id | 是／不可空 | 服务端 | 本次执行尝试，不等同于 claim_id。 |
| data.epoch | int64（1…2^53−1） | 是／不可空 | 服务端 | 任务内严格单调增加，不回绕。续租不加一。 |
| data.server_time | time | 是／不可空 | 服务端 | 当前服务端时间；客户端不得自行判定租约权威有效性。 |
| data.expires_at | time | 是／不可空 | 服务端 | 租约截止；当前时间等于截止也视为已过期。 |
| data.renew_after_at | time | 是／不可空 | 服务端 | 建议续租时点，必须早于截止。 |
| data.execution_delegation | 短期签名凭据 | 是／不可空 | 身份服务签发 | 绑定任务、租约、纪元、尝试、员工、设备、环境和工具版本；只供受管运行入口使用，不写日志或缓存。 |
| data.delegation_expires_at | time | 是／不可空 | 身份服务签发 | 本次凭据截止，不得晚于租约截止。 |
| data.mcp_refs | McpRef[] | 是／不可空 | 服务端 | 此租约权威允许装配的版本引用；不提供源地址或企业连接凭据。 |
| data.mcp_refs[].mcp_ref | id | 是／不可空 | 服务端 | 能力引用。 |
| data.mcp_refs[].version_id | id | 是／不可空 | 服务端 | 锁定版本标识。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正 JSON 或字段类型 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或头 |
| 400 | `400003` | 请求参数不合法 | 修正枚举、值域或字段组合 |
| 401 | `401001` | 未提供有效凭据 | 获取有效凭据，不用正文补报身份 |
| 401 | `401002` | 凭据已过期 | 刷新凭据后重新鉴权 |
| 403 | `403001` | 当前主体无操作权限 | 核对设备、任务、项目或工具权限；不盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用，不能据此推断隐藏对象是否存在 |
| 409 | `409001` | 非本机任务、已有有效租约、旧尝试未证明可安全恢复或当前状态不可领取 | 查任务和原操作；不能变更设备、纪元或换键绕过 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原键和原输入核对原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 追查；未知写结果先核对 |
| 503 | `503001` | 数据库不可用 | 恢复后按原操作核对 |
| 503 | `503002` | 授权服务不可用 | 阻断；授权依赖恢复后重验 |
| 503 | `503003` | 必需依赖不可用 | 阻断依赖动作；未知写结果先核对 |

错误使用同一信封，`data:null`；按上表保留实际 HTTP 状态。

**示例**

**请求**：

```http
POST /internal/v1/tasks/task_01/claims HTTP/1.1
Host: governance.example.com
Authorization: Bearer <bff-service-token>
X-Task-Delegation: <trusted-delegation>
X-Request-ID: req_seq01
Content-Type: application/json
Idempotency-Key: claim-task-01

{}
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req_seq01
Cache-Control: no-store

{"code":0,"message":"success","data":{"task_id":"task_01","claim_id":"claim_01","attempt_id":"attempt_01","epoch":1,"server_time":"2026-12-19T14:00:00Z","expires_at":"2026-12-19T14:02:00Z","renew_after_at":"2026-12-19T14:00:30Z","execution_delegation":"<short-lived-execution-delegation>","delegation_expires_at":"2026-12-19T14:02:00Z","mcp_refs":[{"mcp_ref":"mcp_manual","version_id":"ver_03"}]}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req_seq01

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 4.9 本机执行续租（SEQ-01）：`POST /internal/v1/tasks/{tid}/claims/{claim_id}/renewals`

**直接调用方：** 控制面 API（BFF）；桌面不直接调用 `/internal/v1`。

**语义：** 同步续租命令。按服务端时间原子校验设备、当前纪元、租约、任务状态和权限；更新租约截止并返回对应的新短期委托，旧凭据有效范围不得被扩大。续租不会新建尝试或递增纪元。过期、撤权或签发结果未知时，不能把未知当续租成功；客户端以最后一次确认的截止为上限，并在发现租约失效后停止新调用、尽力取消本机执行。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | `Bearer <短期服务凭据>` | 是／不可空 | 无 | 面向任务协调的 BFF 服务凭据；不得转发桌面会话令牌。 |
| X-Task-Delegation | 签名短期委托 | 是／不可空 | BFF 受信代办 | 由可信员工上下文派生；租约类同时绑定可信设备会话，正文不接受自报设备或身份。 |
| X-Request-ID | string（1–128） | 否／不可空 | 由入口生成 | 按公共约定回传；不是任务、租约或幂等凭据。 |
| Content-Type | application/json | 是／不可空 | 无 | 严格解析 JSON；拒绝未知字段和未允许的 null。 |
| Idempotency-Key | string（1–128） | 是／不可空 | 无 | 原命令重试使用原键；授权和租约有效性优先。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| tid | id | 是／不可空 | 无 | 根任务标识。 |
| claim_id | id | 是／不可空 | 无 | 当前租约标识，必须属于 tid。 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| epoch | int64（1…2^53−1） | 是／不可空 | 无 | 服务端分配的递增执行纪元；与路径租约及可信设备共同匹配。 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128） | 是／不可空 | 入口确定 | 追踪标识。 |
| Content-Type | application/json | 是／不可空 | 无 | 成功和失败的统一 JSON 信封。 |
| Cache-Control | no-store | 是／不可空 | 固定 | 不得缓存身份相关结果、租约或执行委托。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | int | 是／不可空 | 0 | 成功固定为 0。 |
| message | string | 是／不可空 | success | 固定成功文案，不用于逻辑判断。 |
| data | object | 是／不可空 | 服务端 | 本次结果。 |
| data.task_id | id | 是／不可空 | 服务端 | 根任务标识。 |
| data.claim_id | id | 是／不可空 | 服务端 | 当前租约标识。 |
| data.attempt_id | id | 是／不可空 | 服务端 | 本次执行尝试，不等同于 claim_id。 |
| data.epoch | int64（1…2^53−1） | 是／不可空 | 服务端 | 任务内严格单调增加，不回绕。续租不加一。 |
| data.server_time | time | 是／不可空 | 服务端 | 当前服务端时间；客户端不得自行判定租约权威有效性。 |
| data.expires_at | time | 是／不可空 | 服务端 | 租约截止；当前时间等于截止也视为已过期。 |
| data.renew_after_at | time | 是／不可空 | 服务端 | 建议续租时点，必须早于截止。 |
| data.execution_delegation | 短期签名凭据 | 是／不可空 | 身份服务签发 | 绑定任务、租约、纪元、尝试、员工、设备、环境和工具版本；只供受管运行入口使用，不写日志或缓存。 |
| data.delegation_expires_at | time | 是／不可空 | 身份服务签发 | 本次凭据截止，不得晚于租约截止。 |
| data.mcp_refs | McpRef[] | 是／不可空 | 服务端 | 此租约权威允许装配的版本引用；不提供源地址或企业连接凭据。 |
| data.mcp_refs[].mcp_ref | id | 是／不可空 | 服务端 | 能力引用。 |
| data.mcp_refs[].version_id | id | 是／不可空 | 服务端 | 锁定版本标识。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正 JSON 或字段类型 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或头 |
| 400 | `400003` | 请求参数不合法 | 修正枚举、值域或字段组合 |
| 401 | `401001` | 未提供有效凭据 | 获取有效凭据，不用正文补报身份 |
| 401 | `401002` | 凭据已过期 | 刷新凭据后重新鉴权 |
| 403 | `403001` | 当前主体无操作权限 | 核对设备、任务、项目或工具权限；不盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用，不能据此推断隐藏对象是否存在 |
| 409 | `409001` | 纪元过旧、租约已到期、尝试已终止或租约不可续期 | 查任务和原操作；不能变更设备、纪元或换键绕过 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原键和原输入核对原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 追查；未知写结果先核对 |
| 503 | `503001` | 数据库不可用 | 恢复后按原操作核对 |
| 503 | `503002` | 授权服务不可用 | 阻断；授权依赖恢复后重验 |
| 503 | `503003` | 必需依赖不可用 | 阻断依赖动作；未知写结果先核对 |

错误使用同一信封，`data:null`；按上表保留实际 HTTP 状态。

**示例**

**请求**：

```http
POST /internal/v1/tasks/task_01/claims/claim_01/renewals HTTP/1.1
Host: governance.example.com
Authorization: Bearer <bff-service-token>
X-Task-Delegation: <trusted-delegation>
X-Request-ID: req_seq01
Content-Type: application/json
Idempotency-Key: renew-claim01-1

{"epoch":1}
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req_seq01
Cache-Control: no-store

{"code":0,"message":"success","data":{"task_id":"task_01","claim_id":"claim_01","attempt_id":"attempt_01","epoch":1,"server_time":"2026-12-19T14:00:30Z","expires_at":"2026-12-19T14:02:30Z","renew_after_at":"2026-12-19T14:01:00Z","execution_delegation":"<short-lived-execution-delegation>","delegation_expires_at":"2026-12-19T14:02:30Z","mcp_refs":[{"mcp_ref":"mcp_manual","version_id":"ver_03"}]}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req_seq01

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 4.10 接纳本机启动与进度事件（SEQ-01）：`POST /internal/v1/tasks/{tid}/claims/{claim_id}/events`

**直接调用方：** 控制面 API（BFF）；桌面不直接调用 `/internal/v1`。

**语义：** 同步接纳一个结构化事件，不在控制面传模型正文。`STARTED` 是本次尝试首个事件（序号为 1）；原子记下成功启动及执行引用后才进入 `RUNNING`。`PROGRESS` 随后按序上报；同租约纪元和序号的相同规范化事件重放原回执，异参按冲突处理；序号断档、旧纪元、已终止或首事件未建立时拒绝更新。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | `Bearer <短期服务凭据>` | 是／不可空 | 无 | 面向任务协调的 BFF 服务凭据；不得转发桌面会话令牌。 |
| X-Task-Delegation | 签名短期委托 | 是／不可空 | BFF 受信代办 | 由可信员工上下文派生；租约类同时绑定可信设备会话，正文不接受自报设备或身份。 |
| X-Request-ID | string（1–128） | 否／不可空 | 由入口生成 | 按公共约定回传；不是任务、租约或幂等凭据。 |
| Content-Type | application/json | 是／不可空 | 无 | 严格解析 JSON；拒绝未知字段和未允许的 null。 |
| Idempotency-Key | string（1–128） | 是／不可空 | 无 | 原命令重试使用原键；授权和租约有效性优先。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| tid | id | 是／不可空 | 无 | 根任务标识。 |
| claim_id | id | 是／不可空 | 无 | 当前租约标识，必须属于 tid。 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| epoch | int64（1…2^53−1） | 是／不可空 | 无 | 服务端分配的递增执行纪元；与路径租约及可信设备共同匹配。 |
| sequence | int64（1…2^53−1） | 是／不可空 | 无 | 每个纪元从 1 开始连续递增；与幂等键配合保证顺序。 |
| event_type | STARTED / PROGRESS | 是／不可空 | 无 | 启动确认或结构化进度。 |
| execution_ref | id | 条件必填／不可空 | 无 | STARTED 必填，是本机 Harness 启动后的非敏感执行引用；PROGRESS 省略。 |
| progress_pct | int（0–100） | 条件必填／不可空 | 无 | PROGRESS 必填；STARTED 省略。不可回退；100 也不表示成果已提交。 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128） | 是／不可空 | 入口确定 | 追踪标识。 |
| Content-Type | application/json | 是／不可空 | 无 | 成功和失败的统一 JSON 信封。 |
| Cache-Control | no-store | 是／不可空 | 固定 | 不得缓存身份相关结果、租约或执行委托。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | int | 是／不可空 | 0 | 成功固定为 0。 |
| message | string | 是／不可空 | success | 固定成功文案，不用于逻辑判断。 |
| data | object | 是／不可空 | 服务端 | 本次结果。 |
| data.task_id | id | 是／不可空 | 服务端 | 根任务标识。 |
| data.claim_id | id | 是／不可空 | 服务端 | 接纳事件的租约。 |
| data.epoch | int64 | 是／不可空 | 服务端 | 接纳事件的纪元。 |
| data.attempt_id | id | 是／不可空 | 服务端 | 接纳事件的尝试。 |
| data.sequence | int64 | 是／不可空 | 服务端 | 该回执确认的事件序号。 |
| data.state | RUNNING / CANCELLING | 是／不可空 | 服务端 | 本次接纳后状态快照；当前权威状态查 4.2。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正 JSON 或字段类型 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或头 |
| 400 | `400003` | 请求参数不合法 | 修正枚举、值域或字段组合 |
| 401 | `401001` | 未提供有效凭据 | 获取有效凭据，不用正文补报身份 |
| 401 | `401002` | 凭据已过期 | 刷新凭据后重新鉴权 |
| 403 | `403001` | 当前主体无操作权限 | 核对设备、任务、项目或工具权限；不盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用，不能据此推断隐藏对象是否存在 |
| 409 | `409001` | 纪元或租约失效、序号断档、不同键却复用序号并改内容，或任务状态不允许该事件 | 查任务和原操作；不能变更设备、纪元或换键绕过 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原键和原输入核对原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 追查；未知写结果先核对 |
| 503 | `503001` | 数据库不可用 | 恢复后按原操作核对 |
| 503 | `503002` | 授权服务不可用 | 阻断；授权依赖恢复后重验 |
| 503 | `503003` | 必需依赖不可用 | 阻断依赖动作；未知写结果先核对 |

错误使用同一信封，`data:null`；按上表保留实际 HTTP 状态。

**示例**

**请求**：

```http
POST /internal/v1/tasks/task_01/claims/claim_01/events HTTP/1.1
Host: governance.example.com
Authorization: Bearer <bff-service-token>
X-Task-Delegation: <trusted-delegation>
X-Request-ID: req_seq01
Content-Type: application/json
Idempotency-Key: event-claim01-1

{"epoch":1,"sequence":1,"event_type":"STARTED","execution_ref":"harness_exec_01"}
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req_seq01
Cache-Control: no-store

{"code":0,"message":"success","data":{"task_id":"task_01","claim_id":"claim_01","epoch":1,"attempt_id":"attempt_01","sequence":1,"state":"RUNNING"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req_seq01

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 4.11 回传本机终态和成果（SEQ-01）：`POST /internal/v1/tasks/{tid}/claims/{claim_id}/results`

**直接调用方：** 控制面 API（BFF）；桌面不直接调用 `/internal/v1`。

**语义：** 同步确认终态。仍须匹配当前设备、未过期租约、当前纪元及尝试；结果身份和成果授权重新校验。成功成果引用由成果服务核对版本、来源及权限后再原子写入任务；只传引用，不传正文或文件。首个被接纳的终态不可覆写；同输入重放仅返回原回执，结果不明不能改终态或换键。可在未报 STARTED 时提交经确认的 START_FAILED；未确认停止或执行结果未知不能伪报 FAILED/CANCELLED，由协调器进入 RECONCILING。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | `Bearer <短期服务凭据>` | 是／不可空 | 无 | 面向任务协调的 BFF 服务凭据；不得转发桌面会话令牌。 |
| X-Task-Delegation | 签名短期委托 | 是／不可空 | BFF 受信代办 | 由可信员工上下文派生；租约类同时绑定可信设备会话，正文不接受自报设备或身份。 |
| X-Request-ID | string（1–128） | 否／不可空 | 由入口生成 | 按公共约定回传；不是任务、租约或幂等凭据。 |
| Content-Type | application/json | 是／不可空 | 无 | 严格解析 JSON；拒绝未知字段和未允许的 null。 |
| Idempotency-Key | string（1–128） | 是／不可空 | 无 | 原命令重试使用原键；授权和租约有效性优先。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| tid | id | 是／不可空 | 无 | 根任务标识。 |
| claim_id | id | 是／不可空 | 无 | 当前租约标识，必须属于 tid。 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| epoch | int64（1…2^53−1） | 是／不可空 | 无 | 服务端分配的递增执行纪元；与路径租约及可信设备共同匹配。 |
| outcome | SUCCEEDED / FAILED / CANCELLED | 是／不可空 | 无 | 真实终态；CANCELLED 必须确认执行停止且任务已进入取消流程。 |
| execution_ref | id | 条件必填／不可空 | 无 | 已确认 STARTED 时必填且与该次启动引用一致；START_FAILED 时省略。 |
| artifact_refs | ArtifactRef[]（最多 32） | 否／不可空 | [] | 本次结果的锁版成果引用；FAILED / CANCELLED 本批仅接受空数组。 |
| artifact_refs[].artifact_ref | id | 是／不可空 | 无 | 成果域标识，逐项核验。 |
| artifact_refs[].artifact_version | id | 是／不可空 | 无 | 成果的不可变版本标识。 |
| failure_reason | START_FAILED / EXECUTION_FAILED | 条件必填／不可空 | 无 | 仅 FAILED 必填。不是 HTTP 错误码，不传原始 stderr、凭据或不确定的结果。 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128） | 是／不可空 | 入口确定 | 追踪标识。 |
| Content-Type | application/json | 是／不可空 | 无 | 成功和失败的统一 JSON 信封。 |
| Cache-Control | no-store | 是／不可空 | 固定 | 不得缓存身份相关结果、租约或执行委托。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| code | int | 是／不可空 | 0 | 成功固定为 0。 |
| message | string | 是／不可空 | success | 固定成功文案，不用于逻辑判断。 |
| data | object | 是／不可空 | 服务端 | 本次结果。 |
| data.task_id | id | 是／不可空 | 服务端 | 根任务标识。 |
| data.claim_id | id | 是／不可空 | 服务端 | 最终提交所用租约。 |
| data.epoch | int64 | 是／不可空 | 服务端 | 接纳结果的纪元。 |
| data.attempt_id | id | 是／不可空 | 服务端 | 被接纳的尝试。 |
| data.state | SUCCEEDED / FAILED / CANCELLED | 是／不可空 | 服务端 | 本次已落盘的终态。 |
| data.artifact_refs | id[] | 是／不可空 | [] | 可见的版本化成果引用；详情和票据重新授权。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
| --- | --- | --- | --- |
| 400 | `400001` | 请求格式不合法 | 修正 JSON 或字段类型 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或头 |
| 400 | `400003` | 请求参数不合法 | 修正枚举、值域或字段组合 |
| 401 | `401001` | 未提供有效凭据 | 获取有效凭据，不用正文补报身份 |
| 401 | `401002` | 凭据已过期 | 刷新凭据后重新鉴权 |
| 403 | `403001` | 当前主体无操作权限 | 核对设备、任务、项目或工具权限；不盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用，不能据此推断隐藏对象是否存在 |
| 409 | `409001` | 租约或纪元失效、成果版本证据不匹配、终态冲突或任务状态不允许该操作 | 查任务和原操作；不能变更设备、纪元或换键绕过 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原键和原输入核对原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 追查；未知写结果先核对 |
| 503 | `503001` | 数据库不可用 | 恢复后按原操作核对 |
| 503 | `503002` | 授权服务不可用 | 阻断；授权依赖恢复后重验 |
| 503 | `503003` | 必需依赖不可用 | 阻断依赖动作；未知写结果先核对 |

错误使用同一信封，`data:null`；按上表保留实际 HTTP 状态。

**示例**

**请求**：

```http
POST /internal/v1/tasks/task_01/claims/claim_01/results HTTP/1.1
Host: governance.example.com
Authorization: Bearer <bff-service-token>
X-Task-Delegation: <trusted-delegation>
X-Request-ID: req_seq01
Content-Type: application/json
Idempotency-Key: result-claim01-1

{"epoch":1,"outcome":"SUCCEEDED","execution_ref":"harness_exec_01","artifact_refs":[{"artifact_ref":"artifact_01","artifact_version":"artifact_v1"}]}
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req_seq01
Cache-Control: no-store

{"code":0,"message":"success","data":{"task_id":"task_01","claim_id":"claim_01","epoch":1,"attempt_id":"attempt_01","state":"SUCCEEDED","artifact_refs":["artifact_01_v1"]}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req_seq01

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### SEQ-01 可追踪性协议走查

**关联契约（受限排障，不扩员工任务公开响应）：** 由网关/BFF 记录桌面可复制的请求号及对应路由、可确认的受理结果；任务域受理时保存初次受理请求号到 `operation_id`、`task_id` 的映射，之后保存任务到各次 `attempt_id`、`claim_id`、`epoch` 的关联。受管 MCP 入口以已核验的当前租约取得任务及执行身份，在首次向下游发出物理调用前保存 `attempt_id → invocation_id`；同一物理调用的核对、计量重放用同一 `invocation_id`，真实再次调用才新建调用号且重新验权和准入。计量域按 `invocation_id` 持有 `reservation_id` 及实际结算/释放事实；适配器按同一调用号保存实际回执或未观察到回执的事实。排障按上述所有者逐段查证；任务状态走 §4.2，计量状态走 §3.2。受限排障汇总入口不在本批新增；不要求 BFF 直连领域数据库或建立全局追踪库。

**两个序号不混用：** §4.10 的 `sequence` 只在同一执行纪元内去重排序。任务域接纳事件时，若对外提供跨纪元事件查询，应分配稳定事件标识和任务级单调位置；查询游标只使用任务级位置，快照返回对应水位。跨纪元事件公开读取接口仍待评审，不把上报序号解释成该接口的游标。

| 固定报文场景 | 逐段输入与应观察到的输出 |
|---|---|
| 正常交付 | 提交请求 `req-01` → §4.1 返回 `202` 及 `task-01`、`op-01`；本机用新请求号调用 §4.8，得到 `att-01`、`clm-01`、纪元 `1`。受管入口核准后，适配器记录 `att-01 → inv-01`；按 §3.1 预占 `res-01`，收到可信用量后按 §3.3 结算。终态经 §4.11 上报，§4.2 查任务、§3.2 查计量，两种状态独立。 |
| 受理成功、响应丢失 | 原 `req-01` 没收到响应且无业务 ID；同一作用域、同一请求内容和原幂等键，用新请求号重放。确认仍是 `task-01/op-01`，不新建任务；已知任务 ID 时优先按 §4.2 查询。无法证实受理时不得宣称 `202` 已返回。 |
| MCP 超时且回执未知 | 受限排障由 `req-01 → task-01 → att-01 → inv-01 → res-01` 找到超时位置；未收到回执并不证明下游未执行或零用量。用原 `inv-01` 查 §3.2，既不自动释放预占，也不捏造结算；§4.2 返回任务自身的权威状态。 |
| 关闭技术采样 | 使用同一组业务样例，不读 Span；仍可凭各所有者的结构化关联记录及 §4.2、§3.2 完成上面的查证。若任一映射只能从 Trace 后端得出，则协议走查不通过。 |

这些是设计样例，不是服务运行结果。当前修订解决字段语义及主要所有权断点；计量未知态进入对账的触发责任、关联留存期和排障访问的具体契约须在接口冻结前确认，独立审计的写入/查询协议尚未完成闭合验证。

### 模块验收与待决事项

**本批验收（SEQ-01）：**

| 场景 | 应观察到的结果 |
|---|---|
| 重复预览，不确认提交 | 无任务 ID、无任务/租约记录、无额度预占、无执行引擎调用；选项不授予权限。 |
| 相同提交重复或提交回执丢失 | 同作用域原键原输入返回同一 `task_id` 与 `operation_id`；`Location` 可读；异参 `409002`，只建一单。 |
| A 设备断线过期，确认可安全恢复后由 B 领取 | 新纪元严格大于旧纪元；A 的迟到续租、事件或结果不能改动 B 的状态或成果；没有自动后台派发。 |
| 旧执行在租约过期或被新纪元取代后再调用 MCP | 即使该工具仍在授权范围内，旧执行也不能发起新的调用；受管入口不能确认租约状态时同样阻断。本项与拒绝旧结果回传分别验收。 |
| 身份签发超时或授权不可用 | 不发可执行租约、不启动 Harness；恢复后按原领取操作核对，不能生成第二份有效授权。 |
| 选定只读 MCP、未选择、提交后撤权 | 正常用授权版本产出真实成果；未选不装配；撤权后新受管调用被阻断，不泄露源凭据。 |
| 晚到进度、重复结果、成果撤权 | 旧事件不回退状态；终态只写一次；成果访问须重新验权，撤权后不能签发新票据。 |

**下一批（SEQ-02：单环节审批，未在本轮新增路径或冻结接口）：** 审批只有一个环节，可以有多名有权办理的候选人。任意一名有权审批人同意，即通过该环节；不用等待其他候选人，也不进入下一审批环节。审批服务仍是权威决议来源，任务协调不另设投票、审批办理或人数门槛。否决、撤回等未确认的规则不由本条推定。下一批评审流程实例创建与查询、材料版本确认及派发原操作核对；续办、退回重提和流程定义锁版按大树工作流专项执行。

| 验收场景 | 应观察到的结果 |
|---|---|
| 两名有权候选人中仅一人同意 | 单环节立即通过，不等待第二人；无权人同意不能触发通过。 |
| 两名有权候选人同时同意或审批通知重复 | 审批只发生一次通过状态变更；任务协调只生成一条派发指令，不为第二次同意创建新派发。 |
| 材料更新后收到旧材料的通过决议 | 只认可绑定当前待执行材料版本及摘要的权威决议；旧审批不能放行新材料。 |
| 下游接单后回执丢失 | 保持待核对，按原 `operation_id` 查证；核对本身不派发，不换标识重派。 |

**保留的冻结提醒：** 任务提交中提到回显有效 `deadline_at`，原 `Task` 未定义该字段及可空性；本轮不扩展这部分响应契约。先评审本章，才做 OpenAPI 和代码。

<a id="worker-coordination"></a>

### 4.12 后台执行协调（Harness Worker）

**接口提供方是 Governance API，调用方是 Harness Worker。** Worker 主动轮询，不监听业务 HTTP，Governance 不回调 Worker。本节是后台协调的唯一现行契约；不替代 §4.8–4.11 的员工本机执行接口，不开放旧评审稿的 `/internal/v1/worker/leases`。与 SDK 的进程通信不属于本 HTTP 契约。

**通用约定：** 试点使用 TLS 1.3 双向认证及 `Authorization: Bearer <短期凭据>`。`workerRuntime` 凭据与证书、工作负载、租户、环境和泳道绑定，在线校验；不接受员工令牌或 `X-Task-Delegation`。写请求用 `application/json` 和 `Idempotency-Key`（`[A-Za-z0-9_-]{16,128}`）；`X-Request-ID` 仅追踪。五条协调路由均不接受查询参数。成功为 HTTP 200 和 `{"code":0,"message":"success","data":{...}}`；失败按公共约定返回平台数字错误码及 `data:null`。缺必需参数 `400002`、无效凭据 `401001`、无权限 `403001`、不可见 `404001`、旧代次/无效状态 `409001`、同键异参 `409002`；依赖不可用返回 503。

**类型：** `Claim` 含 `claim_id`、`task_id`、`attempt_id`、`epoch`（1 至 `9007199254740991`）、`expires_at`（RFC 3339）和 `delegation_ref`（引用，不是凭据）。`Ref` 含 `id`、`version_id`、`digest`（`sha256:` 加 64 位小写十六进制）。下表 `{base}` 为 `/internal/v1/worker-tasks/{task_id}/claims/{claim_id}`。

| 方法和路径 | 请求 | 成功回执 `data` 与语义 |
|---|---|---|
| `POST /internal/v1/worker-claims` | `{}` | `claim`、`input`、`effective_runtime_config_ref`：有任务时均非空，分别为租约、锁定输入和配置 `Ref`；无任务均为 `null`。确认空回执后才用新键轮询。领取不等于开工。 |
| `GET {base}` | 无正文 | 当前 `Claim`；取消、过期或失去持有权后不得开工。 |
| `POST {base}/renewals` | `{"epoch":1}` | `Claim` 加必填 `next_action`。`CONTINUE` 表示续租；`CANCEL` 表示停止且不延长租约，仅可返回给已授权的当前有效持有者。 |
| `POST {base}/events` | `{"event":{"event_id":"event-1","epoch":1,"sequence":1,"type":"STARTED","summary":"execution starting"}}` | 任务快照。先记录 `STARTED`，后续事件按序写入。 |
| `POST {base}/results` | `epoch`、`outcome`、`artifact_refs`（必传 `Ref[]`，无成果传 `[]`）、`failure_code`（仅 `FAILED` 必传） | 任务快照，可按 `id`、`attempt_id`、`status`、`stage`、`snapshot_sequence` 和 `artifact_refs` 核对。 |

- 服务端先复验授权再判重放，按租户、环境、Worker 和动作隔离并核验泳道。同一意图使用原键和输入，响应未知不得换键重发。历史领取或 `STARTED` 回执不允许再次开工；执行前还需核对当前租约、执行绑定和配置，见[§5.6](#harness-execution-plan)。
- 续租重放时复验当前持有权、有效期和取消状态；当前 `CANCEL` 覆盖旧 `CONTINUE`。取消指令不是终态。Worker 收到指令后停止执行，只有可信证据才可上报 `CANCELLED`；运行时停止或外部调用尚未确认时，保留现场并查证原操作。
- `outcome` 为 `SUCCEEDED`、`FAILED` 或 `CANCELLED`。证据不确定时可返回 `RECONCILING`，并非终态确认。过期租约不得提交新终态；已提交可按原键查证。不承诺旧稿的 `workspace_ref`、`manifest_ref`、`progress` 或 `checkpoint_ref`。
- 最小协调试点仅开放领取、查询、续租；显式执行试点须装配在线 Identity 和结果权威，才开放事件与结果。恢复、运行配置及运行授权另行装配。协调端与 Worker 需同批升级，旧续租缺失 `next_action` 不被接受。验收覆盖空轮询、重放、身份与代次、取消覆盖历史续租、终态回执和未知结果；不等同于生产部署或真实运行时验收。

**单模型后台目标验权的权威实现（候选组件）：** 沿用 `POST /internal/v1/worker-runtime-authorizations`，仅接受既有 Identity 专属 mTLS 入口的认证事实；增加可选 `phase` 用于签发、首次兑换及续签，不增加业务路径。`runtime.target.authorize` 是独立动作，不继承 `worker.claim`、`worker.claim.read` 或 `worker.claim.renew`。Governance 在现有任务行锁内验证当前 claim、epoch、attempt、员工、项目、配置以及发布 Fence，重验员工和材料资格；之后 `RuntimeAuthorizationSource` 查询实际模型使用权。

四种线规共用同一权威读取及完整请求回显；三个标识字段始终存在且为字符串，不接受 null。空字符串只允许下列明确阶段，不能用领取引导代替真实委托。

| `phase` | `credential_id` | `delegation_ref` | `expected_policy_revision` |
| --- | --- | --- | --- |
| 省略（原网关核验） | 当前凭据 | 实际委托 | 原版本 |
| `ISSUE` | `""` | `""` | `""`（读取真实当前版本） |
| `EXCHANGE` | `""` | 实际委托 | 原版本 |
| `RENEW` | 原凭据 | 实际委托 | 原版本 |

显式空、null、未知阶段及字段错配拒绝；新阶段仅支持 `MODEL_GATEWAY` 且 `resource_ids=[]`。除 ISSUE 外，权威版本与原版本不符返回 `403001`。Identity 负责原凭据及委托真实性和撤权重验；Governance 负责当前任务与精确目标授权，不产生凭据或发送许可。

| 持久事实 | 精确授权范围 |
| --- | --- |
| `task_runtime.background_worker_actions` | 租户、环境、通道、Worker、目标验权动作 |
| `task_runtime.background_task_grants` | 同一动作、员工、项目、任务、attempt、锁定配置 ID／版本／摘要 |
| `task_runtime.background_model_authorizations` | 上述范围、claim、epoch、holder 证明、audience、模型 ID／版本／摘要、绑定及发布代次；当前授权引用、策略版本、有效期及撤销标记 |

- 先应用 `006_background_dispatch.sql` 的原有事实表，再应用候选 `010_background_model_authorization.sql`；旧动作授权保持原语义，不自动生成新动作或模型授权。`grant_background_model_authorization.sql` 单独授予治理事实专用只读角色 SELECT，禁止任务写角色和网关发布模型使用权。新表启用强制租户 RLS，与精确任务动作授权外键关联。
- `PostgresBackgroundDispatch.AuthorizeRuntime` 在独立主库只读事务内以同一次 SQL 联查三项事实，以数据库时刻检查有效期和撤销；不回调任务锁，不从历史版本或客户端自报策略版本合成决定。缺失、错范围、过期、撤销或版本不符返回禁止；缺表、异常数据、库故障返回权威不可用。仅支持单模型 `MODEL_GATEWAY`，无 MCP 与附加工具。
- 治理授权发布及撤销写入流程仍须接通实际资源使用权和审批权威，并保证策略版本不回退、不恢复已撤销旧凭据；不得将测试种子、静态配置或领取权转为正式目标授权。此处仅返回存储的授权引用与当前策略版本，不签发未来有效期的许可，不创建 HOLD、不消耗调用槽、不授权物理发送。后续首次计量准入仍需建立撤权和调用消耗的权威顺序；现有读回并非分布式锁。
- 显式单模型执行装配 `ManagedBackgroundModelPilotAPI` 在 `010` 后应用候选 `013_background_worker_reporting.sql`，增加 `task.execution-binding.read`、`runtime.configuration.read`、`worker.claim.event`、`worker.claim.complete` 四个独立动作。授予每个动作时，分别登记工作负载动作授权与精确任务／attempt／配置版本授权；领取授权不覆盖这些动作。绑定和配置读取分别使用 `taskRecovery` 和 `runtimeRead`，两者都查验当前领取和纪元；配置读取不借用绑定权限，且必须与锁定版本及摘要一致。终态仍须验证当前领取、纪元、可信结果和成果权限。迁移不生成授权、不扩大运行角色写权限；仅协调模式仍不开放这些动作。

## 5. 运行与集成

治理层 `runtime-integration` 保留通用连接元数据、环境核验、Git/CI 集成、可信事实读回和任务协调所需的适配。大树工作流引擎是独立执行域；Governance 不直接调用 Dify 应用 API、不持有 Dify 应用密钥、不运行工作流节点。Harness 和大树工作流节点的实际资源调用走受管访问入口，不经 BFF。连接元数据可复用企业配置中心，不提供任意 URL 代理。

### 5.0 大树工作流引擎接入（目标契约，待详细评审）

| 旧 Dify 专属草案 | 目标职责与替代路径 |
|---|---|
| `POST /internal/v1/dify/runs` | **移除目标路由。** Governance 任务治理域持久受理根任务并生成执行尝试，按已发布流程版本向大树工作流执行域独立派发；执行域受理后持久返回运行引用。节点引擎内部启动接口由执行域定义，不在 Governance 仿建 Dify 运行服务。 |
| `GET /internal/v1/dify/runs/{run_ref}` | **移除目标路由。** 运行事实由工作流执行域拥有，Governance 通过其受权读回接口或可信事件取得必要状态/回执，不复制节点日志和内部变量。用户仍通过任务查询及成果接口读回。 |
| `POST /internal/v1/dify/runs/{run_ref}/delegations` | **移除目标路由。** 大树工作流执行域证明当前运行、节点、任务尝试、纪元、发布定义及资源绑定，沿 Identity/授权域既有短期委托机制申请目标限定凭据。Governance 提供权威任务范围及策略核验，不签发厂商密钥或代理整个工具调用。 |
| `DIFY` 引擎/计量渠道及连接类别 | 新工作流引擎身份与渠道拟使用 `WORKFLOW`，连接不再以厂商 Dify 为必需类型；运行端、网关、资源目录、用量查询和历史兼容需统一语义后冻结。已有历史渠道不可混同为新执行端，实际旧记录原值保留；无跨引擎自动降级。 |

**逐跳目标：** 控制面受理界面请求 → Governance 持久根任务/尝试并绑定模板、版本及定义摘要 → 独立派发大树工作流引擎 → 引擎从流程定义域读取不可变 DSL → 节点经 Identity/授权与受管访问接口逐次验权 → 执行域返回真实运行、结果引用和可信回执 → Governance 更新根任务及必要协调状态。流程定义域负责草稿、版本与发布衔接；引擎负责自身运行/节点和检查点；计量域保持全局员工硬额度权威。

目标工作流执行入口、启动/读回/取消/恢复、状态映射、可信节点证明及委托兑换字段须在工作流专项 API 中统一评审。保持根任务 ID 与操作 ID 独立、幂等原键、可信租约/尝试及撤权语义；不新造平行审批、权限或资源目录。禁止新建 Dify 专属适配实现，且不得将以下旧接口作为当前工作流目标。§5.1–5.2 的通用连接读取/检查仍保留，具体旧厂商类别待精确契约统一。

#### 5.0.1 WORKFLOW 受理、派发与读回（现有根任务接口的增量）

- **正式运行：** 仅控制面 `POST /api/v2/workflow-instances` 对外新建标准流程；复用本服务 §4.1 `POST /internal/v1/tasks` 的 WORKFLOW 分支，OPEN 分支及 Harness 的 `claim_id`、领取/续约接口不改。服务端从模板、绑定、发布权威读回确切 `workflow_id,version_id,definition_digest,manifest_digest,release_ref`；调用方不能自填这些字段。原子建立流程实例、根任务、独立受理操作以及相互关联，或以可恢复的持久受理意图实现同等单次语义；未建立可读实例不得让 BFF 返回实例 `201`。
- **派发：** 锁定 `input_snapshot_ref`、期限及预算策略，持久建立 `attempt_id` 和仅用于启动的 `dispatch_grant_ref` 后调用[Engine `Start`](<../03-接口与协议/02-服务 API 分册/大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>)。派发键绑定 `task_id + attempt_id`；异常按原键查证，取得持久引擎回执后才绑定 `run_id`。若先收到节点验权请求但该绑定尚未落库，返回 `409001`，不得暂时放行；引擎可在期限内有限重查，根任务协调继续按原派发键补齐回执绑定。`dispatch_grant_ref` 由 Governance 权威维护，限定 Engine 受众、任务尝试、工作流版本、输入、用途及期限，**不能兑换网关凭据**。后续节点委托另按 §5.0.3 核验。
- **读回与取消：** 沿用 §4.2–4.3 根任务查询/取消，主动读 Engine 状态及 `run_id + event_seq` 增量事件。引擎 `QUEUED` 不等于根任务已运行；`WAITING` 仅在实际有权威审批时映射为待审；`CANCELLING` 等引擎证据，`RECOVERY_REQUIRED` 映射既有待核对状态。读回批准结果、结果引用或取消回执后才推进权威任务状态；控制面只收到过滤后的事件和引用。恢复由治理决策触发 Engine Resume，不把现有任务续改误作断点恢复。W1 不新增回调，也不借用 Worker 的 `claims/*/results` 回传。

#### 5.0.2 受理调试任务 · `POST /internal/v1/workflow-debug-runs`（新增）

调用方仅 BFF 受信身份与真实员工上下文。Header：现有 Authorization、追踪头、`Content-Type: application/json`、`Idempotency-Key`；无 Path/Query 参数。Body：`workflow_id,version_id`（UUID）、`input_values`（对象）、`material_refs?`（锁定 Ref 数组，缺省 `[]`）。以 Governance 专用服务身份及面向 Definition 的原员工受限上下文，调用 Definition §2.9 的调试受理校验只读分支；此时不要求根任务或派发授权已存在。重验作者权限、材料、环境和资源范围后，服务端生成受限快照、任务及派发授权；不进入正式实例、发布或审批入口。返回 `202 data={operation_id,task_id}`，`Location: /internal/v1/task-operations/{operation_id}`。同键异参 `409002`，无权限 `403001`，非调试版或不允许调试 `409001`，依赖不可用失败关闭。试运行不开放未批准外部副作用；取消及读回走现有任务能力。

#### 5.0.2A 核验 DEBUG 对象读权限 · `POST /internal/v1/workflow-debug-authorizations`（内部候选，未发布）

仅供 Definition 在验证 Governance 原员工 DEBUG 委托后，向权限所有者查询确切版本的当前对象调试权限。使用 Definition 专用 mTLS 证书及面向本操作的独立短期 Authorization 凭据；凭据在线验证并绑定原员工、租户、环境、动作和确切工作流／版本，最长 30 秒且不得延长原委托。无 Path、Query、幂等键或 `X-Task-Delegation`。Body 固定 `action=DEBUG_VERSION_READ,workflow_id,version_id,definition_digest,manifest_digest`；不得传自报员工、作用域、原 Identity DEBUG bearer 或派发引用。

成功 `200 data` 回显上述字段、`tenant_id,environment_ref,employee_id,policy_revision,checked_at,expires_at`。策略所有者须在线检查真实对象权限；返回前复核原凭据未撤销，检查时间必须对应本次请求，截止不得晚于凭据有效期限。`403001` 统一拒绝，`503003` 为权威不可用或证据不完整；响应均 `Cache-Control: no-store`。本操作不授权任务创建、节点调用、发布或资源使用，不要求根任务，不能绕过 §5.0.2。治理入口的首次验真、策略判定和返回前复验共享不超过 3 秒的请求预算，并服从更短的上游期限；预算耗尽按权威不可用处理，不返回正向证据。开放生产入口前须验证实际环境的凭据签发／撤销，确认对象权限所有者、精确对象和动作映射及策略修订来源，通过拒绝、撤权与故障验收；不以隔离夹具或资源目录事实代替该权限。

#### 5.0.3 核验工作流执行授权 · `POST /internal/v1/workflow-runtime-authorizations`（新增）

此接口是 **Governance 在线授权判定**，不签令牌、不写网关预算、不改任务状态。Header：认证的专用工作负载（含部署批准的 mTLS）、`Authorization`、`Content-Type: application/json` 和追踪头；无 Path/Query；只读 POST 不需幂等键。由受信上下文确定租户及环境；Body 不接受自报员工或受众。入参按 `phase` 互斥：

| 阶段 | 调用方 | Body 业务字段与在线证据 |
|---|---|---|
| `DISPATCH` | Engine | `dispatch_grant_ref,task_id,attempt_id,workflow_id,version_id,definition_digest,manifest_digest,input_snapshot_ref,purpose,deadline_at,release_ref?,budget_ref?`；核对授权范围、原实例/调试任务和有效尝试。此阶段不要求 `run_id` |
| `VERSION_READ`（目标增量） | Definition | `dispatch_grant_ref,workflow_id,version_id,engine_subject_ref`；最后一项只能由 Definition 从已验真的 Engine 服务上下文提取。Governance 从原派发记录恢复并在线核对 Engine 持有者、任务及当前尝试、用途、确切版本、两个摘要与有效期，正式运行另验当前派发许可及发布绑定。不要求 `run_id`，不授予网关或节点执行权限 |
| `ISSUE / EXCHANGE / VERIFY` | Identity | `authorization_ref,task_id,attempt_id,run_id,node_execution_id,execution_epoch,version_id,invocation_id,resource_version_ref,action,tool_ref?`；兑换及验证增加 `delegation_ref`，验证增加 `credential_id`。`tool_ref` 在 MCP 工具调用时必填。`authorization_ref` 必须定位信任 Engine 已持久的节点调用意图（由 Engine 提供引用），不是启动授权。在线检查 Governance 当前派发范围和[Engine 节点调用证明](<../03-接口与协议/02-服务 API 分册/大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>)、策略与撤权；不信任节点自报事实 |

`200 data` 返回已核验 `task_id,attempt_id,policy_revision,checked_at`。`DISPATCH` 增加已校验的 `dispatch_grant_ref`、绑定期限；`VERSION_READ` 增加已核对的 `dispatch_grant_ref,engine_subject_ref,workflow_id,version_id,definition_digest,manifest_digest,purpose,expires_at`；Definition 核对范围、对象及本域版本摘要后才返回定义。节点阶段增加 `run_id,node_execution_id,execution_epoch,invocation_id,resource_version_ref,action,employee_id,environment_ref` 与受众绑定，并返回 Engine 证明的 `execution_subject_ref`，供 Identity 与实际持有者交叉核对；MCP 时回显 `tool_ref`。发布及调试均不得用历史策略恢复旧权限。`403001` 已撤权、旧纪元或绑定不符，`404001` 隐藏授权对象，`503002/503003` 所需权威不可用；无缓存正向许可。Worker 原 `/internal/v1/worker-runtime-authorizations` 不变；不得用 `claim_id` 伪装工作流节点。

**DISPATCH 实施约束：** `deadline_at` 与运行截止精确绑定，按 UTC 微秒精度比较；`expires_at` 为原派发授权有效期，两者均未到期才允许启动。成功证据回显这两个期限。原派发迁移 015 增加 `input_snapshot_ref,deadline_at,budget_ref`，审批或调试受理须原子登记，不从 Engine 请求补写；历史缺失材料的派发不得新启动。Engine 与 Definition 使用各自的受信 mTLS 及专用服务凭据，启动判定不接受员工委托、节点授权或 Worker claim。该私有入口和客户端组件已实现。Governance 016 新增仅插入的 `workflow_run_bindings`，由内部派发用例以稳定 `task_id + attempt_id` 摘要键调用 Engine Start，并分别读回操作和运行坐标；重新验权及父任务锁内复核后才提交。每个尝试最多对应一条绑定，运行及 Engine 操作均不可跨尝试复用。`DispatchPending` 提供有限候选扫描，缺少绑定不代表 Engine 未受理。不得以绑定替代节点权限；生产权威装配、调度退避及撤权后历史回执协调仍待联调。

**节点阶段实施约束：** Governance 处理器要求 Identity 独立 TLS 1.3 mTLS 对端和阶段专用工作负载凭据。在当前租户环境按原尝试查不到绑定时返回 `409 / 409001`，仅允许原尝试有限重查；不得换键重发。返回前复查当前派发及 Engine 的精确节点意图；两次证明须处于可接受时窗且持有者一致，不以新读回延长旧策略判定。节点去 Engine 使用独立只读证明请求，不转发 Identity 的委托或凭据引用。组件已实现，未接入生产私有监听或真实节点策略；本接口不签发凭据、不可替代 Identity 的 WORKFLOW 验收。

##### 5.0.3.1 读取纯值调试输入 · `POST /internal/v1/workflow-debug-inputs/read`（候选）

调用方为 Engine。使用 TLS 1.3 双向认证、已验证的专用客户端叶证书及在线核验的短期 `INPUT_READ` 服务凭据。仅接收 `Content-Type: application/json`，不接收查询参数、`Idempotency-Key` 或员工委托。请求正文最多 16 KiB，只含 `phase=INPUT_READ`、`task_id`、`attempt_id`、`workflow_id`、`version_id`、`input_snapshot_ref`。租户、环境及持有者取自身份权威，不接收启动授权或正文自报身份。

身份查证使用 Identity 候选 `POST /internal/v1/identity/workflow-input-verifications`，由 Governance 独立 mTLS 客户端发送实际已验证 Engine 叶证书摘要及短期凭据。固定受众 `governance:INPUT_READ`，严格核对证书回显和剩余时效，不缓存。认证成功不代替原派发的输入策略；该客户端已实现，生产监听、可信凭据登记及在线业务策略仍待联调。

Governance 仅在自有主库按原尝试关联纯值 `DEBUG` 快照，在线检查输入读权限后复核撤销、尝试、状态和截止，不支持正式输入及含材料的快照。`200 data` 回显上述六个字段及不超过 1 MiB 的 `input_values` JSON 对象，不返回员工、配置和材料。拒绝范围、过期、撤权、歧义或缺失时统一 `403 / 403001`；格式错误为 `400 / 400001`，权威不可用为 `503 / 503003`。均禁止缓存，失败不返回输入。Engine 校验回显和有界正文，不跟随重定向或重发；凭据获取与调用共享 6 秒预算。组件协议已实现、未冻结，生产监听、实际身份与策略装配及跨进程验收仍开放。

部署入口为 `governance-api -workflow-input -addr <私网或回环地址:端口>`，不与公用、任务、报表或本地模拟模式混挂；附加 `-check-workflow-input` 仅检查同一套装配，不启动监听。专用挂载配置前缀为 `GOVERNANCE_WORKFLOW_INPUT_`：`DSN_FILE`、`ENGINE_SHA256`、`ENGINE_CA_FILE`、`SERVER_CERT_FILE`、`SERVER_KEY_FILE`、`IDENTITY_ORIGIN`、`IDENTITY_CA_FILE`、`IDENTITY_CLIENT_CERT_FILE`、`IDENTITY_CLIENT_KEY_FILE`。入站服务、Engine 调用及 Identity 出站身份须使用不同叶证书；快照库角色按 `grant_workflow_debug_input_reader.sql` 限定到强制 RLS 的表及必要列。默认构建缺生产 `INPUT_READ` 对象策略工厂，不读取挂载、不连接数据库、不监听；装配检查成功也不代表跨进程读取或撤权已通过。

#### 5.0.4 发布、目录、用量与成果（复用既有接口）

- §1 的资源列表和确切版本详情继续承载获批资源、动作/工具 Schema、接口/制品摘要以及可发现性；区分 Governance 资源版本、技术资源版本引用及生效绑定和 Definition 版本。§2.5 `/internal/v1/bindings/{bid}/operations` 与其权威操作读回承接 Definition 的发布交接，按稳定下游键去重；先解析 `release_target_ref` 对应的受控绑定和权威批准计划，缺失不发布。读回生效绑定至少含 `release_ref,template_id,template_version_id,environment_ref,workflow_id,version_id,definition_digest,manifest_digest`，不可从「市场已上架」推导可执行。每次发布仍经原有审批，Definition 不开平行写入口。
- 工作流交接调用方与原键沿用 §2.5 的工作流分支。无治理操作 ID 的恢复需要按稳定下游键读受理与批准消费的一致性权威记录；解析目标及原键查证的私有接口见 Definition OpenSpec 交接设计，未实现前不按普通 404、超时或历史缺失判断未受理。只有历史覆盖完整、未登记且无待核对消费时才可返回 `ABSENT`；同键重交仍须重新验权并经写入口防重。
- §3 的预占、上游准入、结算和对账继续按真实 `invocation_id`，工作流候选渠道 `WORKFLOW` 按版本化扩展归因，记录可授权关联的运行和节点而不另增账本；历史 `DIFY` 保留原义。节点结果由 Engine 受管引用提供，Governance 校验来源、运行绑定并挂接到现有可读任务成果；不经 `claim` 假造 Worker 结果。现有成果写入若只有 Worker 形状，扩展独立工作流来源分支后再开放，不在 W1 前承诺已支持。

### 类型与字段约定

`Connection`：`connection_id:id`、`kind:GIT|CI|GATEWAY`、`environment_ref:id`、`allowed_purposes:string[]`、`status:CONFIGURED|UNCONFIGURED`。`Run`：`run_ref:id`、`task_id:id`、`attempt_id:id`、`state:STARTING|RUNNING|FAILED|SUCCEEDED|RECONCILING`、`provider_run_ref:id|null`。回调路由位置、签名头和字段取决于获批的厂商接入契约；本期不定义面向任意厂商的公共回调或透传接口，未签约回调不开启，可通过受信源主动读回。

### 5.1 读允许公开的连接元数据：`GET /internal/v1/connections/{cid}`

**调用方：** BFF／受控领域。**语义：** 读。

**行为：** 200 参见字段表，不含密钥。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| cid | id | 是／不可空 | 无 | 连接或知识引用标识，以路径资源为准 |

**Query 参数**

无。

**Request Body**

不发送 Body。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.connection_id | id | 是／不可空 | 服务端返回 | 已配置连接的稳定标识 |
| data.kind | GIT\|CI\|GATEWAY | 是／不可空 | 服务端返回 | 对象类别 |
| data.environment_ref | id | 是／不可空 | 服务端返回 | 已纳管部署环境引用 |
| data.allowed_purposes | string[] | 是／不可空 | 服务端返回 | 被允许或本次检查的接入用途 |
| data.status | CONFIGURED\|UNCONFIGURED | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**（无 Body）：

```http
GET /internal/v1/connections/cid_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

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

### 5.2 检查环境配置及实际连通性：`POST /internal/v1/connections/{cid}/checks`

**调用方：** BFF＋集成维护人／领域。**语义：** 查询。

**行为：** 200 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| cid | id | 是／不可空 | 无 | 连接或知识引用标识，以路径资源为准 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| environment_ref | id | 是／不可空 | 无 | 已纳管部署环境引用 |
| purpose | string | 是／不可空 | 无 | 被允许或本次检查的接入用途 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.configuration_valid | boolean | 是／不可空 | 服务端返回 | 已登记配置是否满足检查条件 |
| data.reachable | boolean | 是／不可空 | 服务端返回 | 本次检查是否证实可达上游 |
| data.checked_at | time | 是／不可空 | 服务端返回 | 实际事件、创建、更新、检查、消费或记录时点，以字段名为准 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 502 | `502001` | 上游响应不符合约定 | 由适配器核对上游事实 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |
| 504 | `504001` | 上游响应超时 | 先查操作结果，不能断言未执行 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**：

```http
POST /internal/v1/connections/cid_01/checks HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Content-Type: application/json

{"environment_ref":"environment_ref_01","purpose":"example"}
```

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

### 5.3 历史草案（不实施）：`POST /internal/v1/dify/runs`

本节字段及示例仅用于旧设计对照，已由 §5.0 取代。

**调用方：** 任务协调器。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 202 参见字段表＋Location；只在适配记录已持久接收时返回，可读回启动结果。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |

**Path 参数**

无。

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| task_id | id | 是／不可空 | 无 | 根任务标识 |
| attempt_id | id | 是／不可空 | 无 | 执行尝试的稳定标识 |
| workflow_ref | id | 是／不可空 | 无 | 工作流稳定引用 |
| version_id | id | 是／不可空 | 无 | 候选记录指定版本的标识 |
| inputs | object | 否／不可空 | {} | 确切发布版本的工作流输入对象，按版本 Schema 校验 |
| environment_ref | id | 是／不可空 | 无 | 已纳管部署环境引用 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 202 必填 | 由受理方生成 | 状态查询地址；续改指向新任务，对账沿用原操作。 |

**Response Body：HTTP 202**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.run_ref | id | 是／不可空 | 服务端返回 | 受管运行或供应商实际运行标识 |
| data.task_id | id | 是／不可空 | 服务端返回 | 根任务标识 |
| data.attempt_id | id | 是／不可空 | 服务端返回 | 执行尝试的稳定标识 |
| data.state | STARTING\|RUNNING\|FAILED\|SUCCEEDED\|RECONCILING | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.provider_run_ref | id\|null | 是／可空 | 服务端返回 | 受管运行或供应商实际运行标识 |
| data.status | 字符串枚举 | 是／不可空 | 权威受理记录 | 规范的受理状态；和领域 state 一致，不表示完成。 |
| data.operation_id | id | 是／不可空 | 权威受理记录 | 稳定的受理操作标识，映射待定。 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充：** 禁止用户提供任意上游 URL 或密钥；若按现行契约受理异步操作，操作 ID 独立生成且由权威域持久关联原业务对象，不能以任务、实例或引擎运行 ID 替代；同步操作不额外引入操作 ID。

**示例**

**请求**：

```http
POST /internal/v1/dify/runs HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
Content-Type: application/json

{"task_id":"task_01","attempt_id":"attempt_id_01","workflow_ref":"workflow_ref_01","version_id":"ver_01","environment_ref":"environment_ref_01"}
```

**成功响应**：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
X-Request-ID: req-example
Location: /internal/v1/dify/runs/run_01

{"code":0,"message":"success","data":{"run_ref":"run_01","task_id":"task_01","attempt_id":"attempt_id_01","state":"STARTING","provider_run_ref":null,"status":"STARTING","operation_id":"op_01"}}
```

**典型错误响应**：

```http
HTTP/1.1 409 Conflict
Content-Type: application/json
X-Request-ID: req-example

{"code":409001,"message":"当前业务状态不允许该操作","data":null}
```

### 5.4 历史草案（不实施）：`GET /internal/v1/dify/runs/{run_ref}`

本节字段及示例仅用于旧设计对照，已由 §5.0 取代。

**调用方：** 任务协调器／受权处理域。**语义：** 读。

**行为：** 200 参见字段表。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| run_ref | id | 是／不可空 | 无 | 受管运行或供应商实际运行标识 |

**Query 参数**

无。

**Request Body**

不发送 Body。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.run_ref | id | 是／不可空 | 服务端返回 | 受管运行或供应商实际运行标识 |
| data.task_id | id | 是／不可空 | 服务端返回 | 根任务标识 |
| data.attempt_id | id | 是／不可空 | 服务端返回 | 执行尝试的稳定标识 |
| data.state | STARTING\|RUNNING\|FAILED\|SUCCEEDED\|RECONCILING | 是／不可空 | 服务端返回 | 当前领域状态或受理状态，按字段枚举判读 |
| data.provider_run_ref | id\|null | 是／可空 | 服务端返回 | 受管运行或供应商实际运行标识 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 404 | `404001` | 对象不存在或不可见 | 核对引用；不得推断隐藏对象是否存在 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |
| 504 | `504001` | 上游响应超时 | 先查操作结果，不能断言未执行 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**（无 Body）：

```http
GET /internal/v1/dify/runs/run_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"run_ref":"run_01","task_id":"task_01","attempt_id":"attempt_id_01","state":"STARTING","provider_run_ref":null}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
X-Request-ID: req-example

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 5.5 历史草案（不实施）：`POST /internal/v1/dify/runs/{run_ref}/delegations`

本节字段及示例仅用于旧设计对照，已由 §5.0 取代。

**调用方：** 已认证的 Dify 节点工作负载。**语义：** 命令。 命令需携带 `Idempotency-Key`。

**行为：** 201 参见字段表；不得返回上游应用密钥。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | 字符串 `Bearer <短期凭据>` | 是／不可空 | 无 | 验证调用主体、受众、环境和动作。 |
| X-Request-ID | 字符串（1–128 字符） | 否／不可空 | 入口生成 | 追踪用，不是业务键。 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 服务直调不传 | 代员工或任务执行时提供，或使用已登记的等效可信上下文。 |
| Content-Type | 字符串 application/json | 发送 JSON 时必填 | 无 | 声明请求体编码。 |
| Idempotency-Key | 字符串（1–128 字符） | 是／不可空 | 无 | 同一业务意图重放沿用原键；新操作使用新键。 |
| X-Workload-Proof | string | 是／不可空 | 无 | 可信运行边界签发、可核验且绑定本次运行和节点 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| run_ref | id | 是／不可空 | 无 | 受管运行或供应商实际运行标识 |

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| node_ref | id | 是／不可空 | 无 | 受信 Dify 节点引用 |
| attempt_id | id | 是／不可空 | 无 | 执行尝试的稳定标识 |
| audience | string | 是／不可空 | 无 | 短期执行委托的目标验证受众 |
| actions | string[] | 是／不可空 | 无 | 已申请或授予的动作列表 |
| scope_refs | id[] | 是／不可空 | 无 | 委托允许的范围引用 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | 字符串 | 是／不可空 | 入口确定 | 请求追踪。 |
| Content-Type | 字符串 application/json | 有 JSON 体时必填 | 无 | 无 Body 的状态不套 JSON。 |
| Location | URI 引用字符串 | 新版 201 必填 | 由创建方生成 | 指向新对象；复用既有已授权读取路径。 |

**Response Body：HTTP 201**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | 整数 | 是／不可空 | 成功固定 0 | 返回码；失败时为数字错误码。 |
| message | 字符串 | 是／不可空 | 成功固定 success | 可向调用方展示；不用于逻辑判断。 |
| data | 对象 | 是／不可空 | 成功由领域返回 | 业务负载，结构见下。 |
| data.delegation_id | id | 是／不可空 | 服务端返回 | 委托记录的稳定标识 |
| data.token | string | 是／不可空 | 服务端返回 | 仅发给获授权调用者的一次响应凭据，不可记录或缓存 |
| data.expires_at | time | 是／不可空 | 服务端返回 | 记录、租约或授权有效截止时刻 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式不合法 | 修正请求格式 |
| 400 | `400002` | 缺少必填参数 | 补齐必填字段或 Header |
| 401 | `401001` | 未提供有效凭据 | 重新取得有效凭据；确证过期用 401002 |
| 401 | `401002` | 登录或服务凭据确证过期 | 刷新凭据或重新登录 |
| 403 | `403001` | 当前主体无操作权限 | 核对授权范围，不能盲重试 |
| 409 | `409001` | 当前业务状态不允许该操作 | 刷新状态并重新核对 |
| 409 | `409002` | 同一幂等键对应不同请求内容 | 保留原请求，查证原操作 |
| 500 | `500001` | 服务内部错误 | 按请求 ID 排查 |
| 503 | `503003` | 必需依赖不可用 | 已证实数据库或授权依赖时细分 503001/503002 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**补充与待决：** 已有回执不能重发已撤权或已过期凭据；错误分支与重新签发流程须单独冻结。；201 的正式 Location 目标地址待确认；下方仅为响应体示例，不可作为报文冻结依据。

**示例**

**请求**：

```http
POST /internal/v1/dify/runs/run_01/delegations HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
Idempotency-Key: command-example-01
X-Workload-Proof: <signed-workload-proof>
Content-Type: application/json

{"node_ref":"node_ref_01","attempt_id":"attempt_id_01","audience":"managed-gateway","actions":["example"],"scope_refs":["scope_refs_01"]}
```

**成功响应**（Location 待确认）：

```http
HTTP/1.1 201 Created
Content-Type: application/json
X-Request-ID: req-example

{"code":0,"message":"success","data":{"delegation_id":"delegation_id_01","token":"<short-lived-delegation>","expires_at":"2026-12-19T12:00:00Z"}}
```

**典型错误响应**：

```http
HTTP/1.1 403 Forbidden
Content-Type: application/json
X-Request-ID: req-example

{"code":403001,"message":"当前主体无操作权限","data":null}
```

### 模块验收与待决事项

Dify 节点仅拿到限目标的委托，不接收员工原 token、Dify 应用主密钥或上游模型凭据。

错版本、错应用、错任务尝试、无工作负载证据均不签发委托；请求结果未知先读回真实运行，不创建重复运行。

<a id="harness-execution-plan"></a>

### 5.6 后台执行读回与 Harness 执行清单 V1

执行读回认证组件可接入 `IdentityWorkerRuntime.AuthenticateWorkerExecutionRead`：从已验真的读回连接提取叶证书指纹，从路由提取用途与领取坐标，在线调用 Identity 的现有验证入口。只读凭据与 `workerRuntime` 的报文及存储分离；验真后仍由当前任务权威核对领取和精确配置。详见 Identity 契约 §3.4.1。此组件不改变现有生产启动默认值。

**实现边界：** 双端计划结构、快照摘要、制品发布绑定校验和能力门禁已落地；正式计划来源、受管 Harness 运行时和工具调用端到端验收仍未装配，不开放生产流量。未获确认的 Worker 能力默认拒绝。以下读回均由 Governance 提供，独立于[§4.12 后台协调](#worker-coordination)。Worker 读回配置以后如何通过本机桥接调用 SDK，见[Harness Worker 技术方案 §3.1–3.4](<../01-现行技术方案/Harness Worker 技术方案-正式版-V1.0.md#harness-adapter-contract>)；那是部署单元内部契约，不增加 Governance 或 Worker 的 HTTP 路由。

| 方法和路径 | 受众 | 参数与回执 |
|---|---|---|
| `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding` | `taskRecovery` | 查询 `claim_id`、`epoch`；读回当前租约、主体、环境、泳道和生效配置引用。 |
| `GET /internal/v1/runtime-configs/{id}/versions/{version_id}` | `runtimeRead` | 后台读取使用 `phase=EXECUTE`，并携带 `digest`、`task_id`、`attempt_id`、`claim_id`、`epoch`；读回生效配置，带计划的版本包含 `harness_plan`。 |

两个受众不可混用。预览解析版本、权限、运行能力和预算依据，启动时复验同一快照。领取只返回锁定输入和配置引用，不返回模板正文、制品地址、工具端点或供应商凭据。配置变化需重新预览或按治理恢复，不使用 `latest`、不清空选集、不降级为纯文本；控制面不转发模型流量。

`harness_plan` 字段如下，`Ref` 沿用 [§4.12](#worker-coordination)；不包含裸路径、命令、任意 URL 或明文凭据。

| 字段 | 类型 | 语义 |
|---|---|---|
| `schema_version` | `1` | 未知版本拒绝。 |
| `runtime_profile_ref` | `Ref` | 锁定 Harness 版本、接口能力和沙箱配置，须匹配 Worker 已部署的运行配置。 |
| `platform_prompt_ref` | `Ref` | 平台发布的系统指令，员工不能覆盖。 |
| `enterprise_template_ref` | `Ref` 或 `null` | 由已获批运行配置和任务类型决定；首批不接受员工提交任意模板引用。 |
| `template_vars` | 键到 `string`、`integer`、`boolean` 的映射 | 服务端按模板制品中的类型、长度、允许值和来源规则解析；无变量为 `{}`。拒绝缺项、多余键、类型错误，不填凭据、个人敏感信息或自由文本。 |
| `builtin_tool_keys` | 去重字符串数组 | 当前仅接受 `[]`，不开放默认 Shell、文件写入、任意网络或外部写操作。 |
| `artifact_fences` | `BindingFence[]` | 按运行时配置、平台提示词、企业模板（若有）的顺序给出精确资源引用、发布绑定 ID 和代次，与可计量模型/工具围栏分开。 |

用户指令沿用 `input.instruction`，材料沿用 `input.material_refs`，Skill、Plugin 和 MCP 的版本与选集沿用 `runtime_resources`、`resource_ref`、`tool_keys`；依赖不能扩大工具选集。无计划配置沿用原 `v1` 摘要；带计划使用配置版本 `v2`（不同于清单版本 `1`）。`v2` 为 Go JSON 协议投影的 SHA-256：域 `harness-plan-config-v2`，范围按租户、环境、员工、泳道排列；投影覆盖配置、清单与预览有效期，引用的摘要字段置空。设备由 Governance 在数据库中核验，不作为 Worker 摘要输入。摘要不替代实时权限核验，两端使用同一固定测试向量。

**装配与执行要求：**

1. 查询当前租约，按 §4.12 报 `STARTED`（表示接受执行准备，不表示已调用模型或工具）；确认租约后读回执行绑定和配置，校验主体、项目、环境、泳道、任务、尝试、领取和 `epoch`，不得超出租约执行。
2. 材料、模板和 Skill 仅从受管入口按确切版本读取、核对摘要和可见性；Skill 以只读方式加载，不从互联网安装，不执行制品脚本。首批拒绝需要动态安装或执行插件代码的任务，不静默跳过。隔离任务目录，关闭宿主默认插件、工具自动发现及不受管出口。SDK 无法关掉默认工具、分离消息角色或强制拦截调用时不得进入试点。
3. 平台系统指令优先；获批的企业模板按规则单次渲染变量，不执行表达式、不二次渲染、不把自由文本拼入系统模板。员工指令作为用户消息；材料、Skill 内容和工具结果不升格为系统指令。提示词不授予权限。
4. 只注册所选版本的 MCP 工具；模型、工具和内置能力从受控入口调用，逐次校验租约、主体、配置、精确目标、调用标识、实时策略、审批和预算。供应商凭据不下发 Worker/Harness；短期凭据仅限目标受众，不进入提示词、日志或工作目录。
5. 审计只记录任务、尝试、领取、配置/制品引用、工具键、调用标识、决策和结果引用等；默认不记录提示词正文、材料或工具结果。恢复日志已保留锁定输入 `instruction`，应限制访问和保留期限，不追加渲染结果或制品正文。

**失败与验收：** 非法变量、运行时能力不足或工具未获准在预览给出可修正问题；执行期发现则禁止调用。版本、摘要、绑定或 `epoch` 不符时拒绝装配并记录脱敏原因。撤权、取消、租约无效或权威未知时阻止新调用；可尝试停止运行时。没有副作用时仅可在原有效租约内重试原意图；结果未知按原调用标识查证，不重放、不伪造终态。先在专项泳道验证「用户指令 + 企业模板 + 无脚本 Skill + 只读 MCP 工具」和材料读取，再评估显式选择模板、可执行插件和受审批写工具。真实运行验收须覆盖提示词角色、精确加载、选集和依赖扩权、默认工具泄漏、摘要篡改、旧/未知版本、跨租户、开跑前/调用前撤权、取消后的未知回执及同键不重复执行；未验证前不开放试点流量。

## 6. 知识访问

治理层 `knowledge-access`，按需启用。RAGFlow 提供检索候选，权威源负责权限及精确文档版本。本章是独立治理契约（设计审查稿），不是控制面 Schema 的运行依赖；控制面只同构转发消费字段。旧 `knowledge_base_refs/top_k/language/filter/Hit/include_snippet` 不再是协议字段，不留旧草案别名。源端内部仍可用自己的检索结构。此批仅收敛本章两条操作。

### 类型与字段约定

`Citation` 是受管、可再次验权的精确版本引用；`CitationList` 是有限 Top-K 结果，`next_cursor` 固定 null。`id` 格式见字段表。权限与版本必须可证实，不返回索引伪造的标题或片段。受限知识不得以固定应用凭据替代要求的真实员工授权。

### 6.1 按可信上下文检索获准内容：`POST /internal/v1/knowledge/retrievals`

**调用方：** 控制面 BFF（受托查询）、Harness 受管访问层、大树工作流可信节点。**语义：** 只读，无业务建单或幂等键。

**行为：** 先认证并校验资源发现与使用权限，将候选范围限制到源 ACL 允许的确切文档版本；索引只产候选，返回前再核对每条权限、版本和摘要。任一请求资源不存在或不可见则整次拒绝 404；无命中文档且权威访问检查成功才返回空数组。源 ACL 无法检查则整次失败，不降级使用索引或缓存。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | Bearer 短期服务凭据 | 是／不可空 | 无 | 治理受众、服务身份、环境与动作 |
| X-Request-ID | id（1–128，ASCII 字母、数字、_ . : -） | 否／不可空 | 可信入口生成 | 同一同步链路透传；重试为新请求号 |
| traceparent | W3C Trace Context 字符串 | 否／不可空 | 可信入口生成或接续 | 无效或不可信则重建，不作为授权 |
| tracestate | W3C Trace Context 字符串 | 否／不可空 | 无 | 仅可信父链保留 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 等效可信身份绑定时可省略 | 代员工或任务访问时必须有可验证的员工／任务委托；BFF 不传桌面令牌 |
| Content-Type | application/json | 是／不可空 | 无 | 请求编码 |

**Path 参数**

无。

**Query 参数**

无。

**Request Body**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| resource_ids | id[]，1–16，唯一 | 是／不可空 | 无 | 显式知识资源 ID，按获准生效版本解析 dataset |
| query | string 1–2000 | 是／不可空 | 无 | 检索文本 |
| project_ref | id（1–128，ASCII 字母、数字、_ . : -） | 否／不可空 | 可信上下文 | 项目引用；若传入须与可信范围匹配 |
| limit | integer 1–50 | 否／不可空 | 10 | 最多返回条数 |

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 可信入口 | 本次请求关联号 |
| Cache-Control | string | 是／不可空 | no-store | 不得缓存受限内容 |
| Content-Type | application/json | 有 JSON 时必填 | 无 | 响应格式 |
| WWW-Authenticate | Bearer challenge | 401 必填 | 无 | 认证挑战 |
| Retry-After | 非负整数秒 | 429/503 可选 | 无 | 重试等待 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | integer | 是／不可空 | 0 | 成功码 |
| message | string | 是／不可空 | success | 成功说明 |
| data | object | 是／不可空 | 服务端返回 | 业务响应 |
| data.items | Citation[]，0–50 | 是／不可空 | 服务端返回 | 获准结果，数量不超过有效 limit |
| data.next_cursor | null | 是／可空 | 固定 null | 非分页检索 |
| data.items[].id | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 不可作为权限凭证的引用 ID |
| data.items[].document | object | 是／不可空 | 服务端返回 | 精确文档版本引用 |
| data.items[].document.id | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 权威文档 ID |
| data.items[].document.version_id | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 权威版本 ID |
| data.items[].document.digest | sha256 摘要 | 是／不可空 | 服务端返回 | 精确版本摘要 |
| data.items[].title | string 1–256 | 是／不可空 | 服务端返回 | 已授权标题 |
| data.items[].excerpt | string 1–4096 | 是／不可空 | 服务端返回 | 已授权裁剪片段 |
| data.items[].source_ref | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 来源标识 |
| data.items[].fragment_ref | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 片段标识 |
| data.items[].position | string 1–256 | 是／不可空 | 服务端返回 | 源端定位信息 |
| data.items[].updated_at | UTC RFC 3339 | 是／不可空 | 服务端返回 | 权威版本更新时间 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式或结构错误 | 修正格式 |
| 400 | `400002` | 缺必填参数或请求头 | 补齐必填项 |
| 400 | `400003` | 参数值越界、非法或重复资源 ID | 修正参数；不可静默裁剪 |
| 401 | `401001` | 凭据缺失或无效 | 获取有效凭据 |
| 401 | `401002` | 凭据确证过期 | 刷新凭据 |
| 403 | `403001` | 无操作权限或缺所需员工委托 | 核对授权 |
| 404 | `404001` | 对象不存在、不可见或精确版本已失效 | 不推断隐藏对象存在 |
| 429 | `429002` | 请求频率超限 | 按 Retry-After 或退避 |
| 500 | `500001` | 服务内部异常 | 按请求号排查 |
| 502 | `502001` | 上游响应不符合契约 | 阻断并排查 |
| 503 | `503002` | 身份或权限依赖不可用 | 失败关闭 |
| 503 | `503003` | 必需依赖不可用 | 恢复后重查 |
| 503 | `503004` | 服务容量耗尽 | 退避后重查 |
| 504 | `504001` | 等待上游超时 | 新请求号重查，不返回旧结果 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**：

```http
POST /internal/v1/knowledge/retrievals HTTP/1.1
Host: service.example.com
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-k1
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
Content-Type: application/json

{"resource_ids":["kb-01"],"query":"整理部署手册"}
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-k1

{"code":0,"message":"success","data":{"items":[{"id":"cit-01","document":{"id":"doc-01","version_id":"ver-01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"title":"部署手册","excerpt":"检查目标环境","source_ref":"source-01","fragment_ref":"frag-01","position":"第1节","updated_at":"2026-12-19T12:00:00Z"}],"next_cursor":null}}
```

**典型错误响应**：

```http
HTTP/1.1 503 Service Unavailable
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-k1

{"code":503002,"message":"权限依赖不可用","data":null}
```

### 6.2 重新验权读取引用：`GET /internal/v1/knowledge/citations/{citation_id}`

**调用方：** 控制面 BFF（受托查询）、Harness 受管访问层、大树工作流可信节点。**语义：** 只读，无业务建单或幂等键。

**行为：** 按引用 ID 解析锁定文档版本、摘要和来源，每次重新检查资源使用权限、当前文档 ACL 及版本是否仍允许读取；无权、不可见或版本失效返回 404。返回与检索相同的 Citation，不支持 include_snippet；原文权限仍由源系统负责。

**Request Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| Authorization | Bearer 短期服务凭据 | 是／不可空 | 无 | 治理受众、服务身份、环境与动作 |
| X-Request-ID | id（1–128，ASCII 字母、数字、_ . : -） | 否／不可空 | 可信入口生成 | 同一同步链路透传；重试为新请求号 |
| traceparent | W3C Trace Context 字符串 | 否／不可空 | 可信入口生成或接续 | 无效或不可信则重建，不作为授权 |
| tracestate | W3C Trace Context 字符串 | 否／不可空 | 无 | 仅可信父链保留 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 等效可信身份绑定时可省略 | 代员工或任务访问时必须有可验证的员工／任务委托；BFF 不传桌面令牌 |

**Path 参数**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| citation_id | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 无 | 引用标识 |

**Query 参数**

无。

**Request Body**

不发送 Body。

**Response Headers**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| X-Request-ID | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 可信入口 | 本次请求关联号 |
| Cache-Control | string | 是／不可空 | no-store | 不得缓存受限内容 |
| Content-Type | application/json | 有 JSON 时必填 | 无 | 响应格式 |
| WWW-Authenticate | Bearer challenge | 401 必填 | 无 | 认证挑战 |
| Retry-After | 非负整数秒 | 429/503 可选 | 无 | 重试等待 |

**Response Body：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
|---|---|---|---|---|
| code | integer | 是／不可空 | 0 | 成功码 |
| message | string | 是／不可空 | success | 成功说明 |
| data | object | 是／不可空 | 服务端返回 | 业务响应 |
| data.id | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 不可作为权限凭证的引用 ID |
| data.document | object | 是／不可空 | 服务端返回 | 精确文档版本引用 |
| data.document.id | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 权威文档 ID |
| data.document.version_id | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 权威版本 ID |
| data.document.digest | sha256 摘要 | 是／不可空 | 服务端返回 | 精确版本摘要 |
| data.title | string 1–256 | 是／不可空 | 服务端返回 | 已授权标题 |
| data.excerpt | string 1–4096 | 是／不可空 | 服务端返回 | 已授权裁剪片段 |
| data.source_ref | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 来源标识 |
| data.fragment_ref | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 服务端返回 | 片段标识 |
| data.position | string 1–256 | 是／不可空 | 服务端返回 | 源端定位信息 |
| data.updated_at | UTC RFC 3339 | 是／不可空 | 服务端返回 | 权威版本更新时间 |

**错误响应**

| HTTP 状态 | 数字码 | 条件 | 调用方动作 |
|---|---|---|---|
| 400 | `400001` | 请求格式或结构错误 | 修正格式 |
| 400 | `400002` | 缺必填参数或请求头 | 补齐必填项 |
| 400 | `400003` | 参数值越界、非法或重复资源 ID | 修正参数；不可静默裁剪 |
| 401 | `401001` | 凭据缺失或无效 | 获取有效凭据 |
| 401 | `401002` | 凭据确证过期 | 刷新凭据 |
| 403 | `403001` | 无操作权限或缺所需员工委托 | 核对授权 |
| 404 | `404001` | 对象不存在、不可见或精确版本已失效 | 不推断隐藏对象存在 |
| 429 | `429002` | 请求频率超限 | 按 Retry-After 或退避 |
| 500 | `500001` | 服务内部异常 | 按请求号排查 |
| 502 | `502001` | 上游响应不符合契约 | 阻断并排查 |
| 503 | `503002` | 身份或权限依赖不可用 | 失败关闭 |
| 503 | `503003` | 必需依赖不可用 | 恢复后重查 |
| 503 | `503004` | 服务容量耗尽 | 退避后重查 |
| 504 | `504001` | 等待上游超时 | 新请求号重查，不返回旧结果 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

**示例**

**请求**：

```http
GET /internal/v1/knowledge/citations/cit-01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-k2
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

**成功响应**：

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-k2

{"code":0,"message":"success","data":{"id":"cit-01","document":{"id":"doc-01","version_id":"ver-01","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"title":"部署手册","excerpt":"检查目标环境","source_ref":"source-01","fragment_ref":"frag-01","position":"第1节","updated_at":"2026-12-19T12:00:00Z"}}
```

**典型错误响应**：

```http
HTTP/1.1 404 Not Found
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-k2

{"code":404001,"message":"对象不存在或不可见","data":null}
```

### 模块验收与待决事项

| 固定报文走查 | 预期协议结果 |
|---|---|
| 请求省略 limit；有权且命中 cit-01 | 200，按 10 条上限，返回完整 Citation 与 next_cursor=null；同一响应可直接交给控制面，不补造摘要。 |
| 空资源数组、17 个资源、重复 ID、query 超 2000、limit=51 | 400003，data=null；两侧一致拒绝，不静默缩减。 |
| 当前有权但无命中 | 200，items=[]、next_cursor=null。 |
| 检索成功后员工撤权，再读 cit-01 | 404001，不返回旧摘录。 |
| 源 ACL 不可用 | 503002，不以空列表或旧索引掩盖依赖故障。 |
| 技术 Trace 未采样 | 仍按请求号定位调用方、可信主体、授权判定、文档版本及结果；日志只记录允许的关联标识，不记查询原文、摘录或凭据。 |

以上为设计走查目标，不是实测服务结果。排障查询权限及留存期依公共约定仍待全平台统一。

## 7. 控制面消费者契约收敛（V1.2 强制评审清单）

### 7.0.1 任务授权判定的进程内模块边界（2026-12-22 设计修订）

本节细化[总体方案 V3.5 §6](<../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>)；服务内部领域、数据所有权、事务、工程装配及实施方案见 [Governance 技术方案 V1.0（评审稿）](<Governance 技术方案 V1.0（评审稿）.md>) §3–10。本节为目标设计，不是已上线契约或通过验收的证据。不改变已有 HTTP 路由、请求格式、调用身份或错误码约定。

| 边界 | 职责与限制 |
|---|---|
| 任务授权模块 | 拥有独立决策模型、规则及按需定义的事实查询端口。提供准入、执行、成果读权三个用例，区分允许、明确拒绝与无法判定；后两种均失败关闭。不写任务状态、不签发凭据、不预占或结算。 |
| 任务协调器 | 负责受理、状态机、执行尝试、领取和结果回执；在业务时点消费判定结果，不复制规则。预览不等于提交许可；领取持久化前不能签发该次执行凭据，过期不等于已具备安全恢复证明。 |
| 外部事实适配器 | 将身份、发布、材料、计量及成果各自权威的事实映射为模块自有类型；按最小权限调用所属模块契约，不直查跨域表、不复制外域数据。包依赖由适配器指向端口，授权模块不导入其他模块的实现和内部 DTO；启动层负责注入。 |

实施优先复用 `TaskEligibilitySource`、`TaskMaterialSource`、`RuntimeSource` 和现有领取、结果契约，在边界适配调用类型，不复制一套业务规则。任务协调器沿用自身持久化；不新增授权总库或独立 Task Authority 微服务。进程内装配为目标路径，必需事实依赖须显式配置并核验就绪。未设置模式或显式 `remote` 时，必须配置 `GOVERNANCE_TASK_AUTHORITY_ORIGIN` 并满足既有私有 mTLS 桥接门禁；显式 `in-process` 不接受远程桥接配置，由部署组合根注入绑定租户、环境和通道的正式资格、材料、发布、领取及成果事实端口并通过就绪探测。默认受管启动入口未注入该组合根，进程内模式会在监听前报 `in-process task authority has no deployed fact owners`。两种模式均不取消联机核验，不静默切换或降级放行。跨进程继续遵守既有 mTLS 与调用范围约束。

首期限定 P0-BG：平台账号、单模型 `BACKGROUND`、`runtime_resources=[]`。先验证真实准入和精确发布版本；已持久化的领取再按 Identity 契约 §3.4.1 接 WORKER/TASK 委托、兑换和在线判定，平台密码来源正式可签发单独核验。最终用同一 `task_id` 串联来源、受理、领取、真实模型调用、预占结算和授权成果回读；补验撤权、旧租约、跨账号读回和重试不重复扣费。隔离通过不得标记为真实链路通过。

### 7.1 审查结论与权威边界

以控制面 V1.0.10 和目标 OpenAPI `1.0.10-review`、现行桌面任务主链路逐操作核对。2026-12-21 使用 Governance 仓库 `check_consumer_contracts.py` 对真实现行 OpenAPI 重跑：109 个公开操作中映射 69 个（资源 12、发布 14、计量 7、任务 26、集成 8、知识 2），94 个私有评审方法/路径；内部响应到公开结构 1161、公开成功到内部 69、内部请求到公开 35、公开请求到内部 34 项示例均通过，示例差异 0。此为静态消费者契约证据，不是接口覆盖率、生产就绪或真实调用证据。原六模块 39 个明列操作的历史评审仅作追溯；现有任务、资源、计量等已增加实际 PostgreSQL 组件，但不应以历史内存实现描述或通过测试推断整链已接通。身份/权限、审批、审计、成果、项目、Git/CI 和办公室适配保持各自权威；Governance 不另造这些领域的持久业务数据，也不把治理 SQL 移入 BFF。

2026-12-24 当前工作区重跑：121 个公开操作内核对 68 个映射（资源 12、发布 14、计量 7、任务 26、集成 7、知识 2），评审 OpenAPI 含 93 个私有方法/路径；内部响应→公开 1145、公开成功→内部 68、内部请求→公开 35、公开请求→内部 34，示例差异为 0。上段为历史基线，不与本次数字混用。未映射的公开操作不能一律算 Governance 遗漏，须先核对所属领域。

### 7.1.1 接口遗漏与冻结清单

| 场景 | 核对结果及后续 |
|---|---|
| 任务列表、事件、操作、领取查证 | 已有实现和私有 OpenAPI；§4.0 补正文。P0-BG 仍须在正式装配后核对实际可达、撤权和错误返回。 |
| `GET /internal/v1/usage/employees` | §3.11A 已有报文，计量域有条件注册实现；现有治理评审 OpenAPI 集未纳入。冻结时补查询、主体授权、游标、聚合口径及错误结构，并核对 BFF 的同一范围投影；不另造路径。 |
| 工作流发布交接 | `POST /internal/v1/workflow-publication-targets/resolve` 与 `POST /internal/v1/workflow-publication-operations/lookup` 已有候选处理器和 Definition 交接设计，未纳入治理评审 OpenAPI 集。补入独立私有契约时分别明确只读目标解析和按原键查证；`ABSENT` 只在覆盖完整、确认无登记且无未决消费时返回，不能把超时当未受理。见 [Definition 交接设计](<../openspec/changes/archive/2026-12-28-workflow-definition-api-joint-contracts/design.md>)。 |
| 工作流运行判权与调试投影 | §5.0 已描述 `/internal/v1/workflow-runtime-authorizations`、`/internal/v1/workflow-debug-authorizations`、`/internal/v1/workflow-debug-inputs/read`，未纳入治理评审 OpenAPI 集。按各自调用方与受众补私有契约及拒绝用例，不合并为万能判权，也不映射为客户端 API。 |
| `GET /internal/v1/diagnostic-links` | §7.5 已有文本设计，未纳入治理评审 OpenAPI 集。冻结前明确可见字段、各域查证引用和权限过滤；不以治理读接口复制日志或替代各域对账。 |
| 自动发布、计划触发及统一任务筛选 | 自动发布先冻结内部触发契约，复用 §2 发布操作；定时计划先确定计划和触发权威；任务来源、引擎及关联筛选走 §4.0 增量。均不视为已注册接口，也不是首条 P0-BG 的新前置。 |

控制面 `listTaskMaterials`（`GET /api/v2/task-materials`）另有跨域下游缺口：控制面协议将权威列为知识、制品和任务来源，治理任务域的精确材料解析不能替代获准材料目录。须先落实各来源的授权列表、分页与故障语义，不虚构统一 Governance 路由。Identity 的签发/兑换、审批事实和制品域成果字节及票据不属于 Governance 漏项，仍按各自权威协议接线。

### 7.2 公共收敛规则

下表是目标内部消费者接口映射，不是实现清单。除明确列出的差异外，内部接口与对应控制面 operationId 的消费字段保持同构，治理独立定义请求/响应 JSON Schema（含所有必填、枚举、可空、查询筛选、HTTP 状态、Idempotency-Key、If-Match/ETag）；下游 URI 的 Location 使用自身前缀，BFF 仅在明确的对应操作上重写为外部同一业务对象/操作地址，不接受任意 URL，不生成业务 ID 或补造缺字段。内部认证为服务短期受众凭据及必要员工/任务委托，不直接透传桌面令牌；每次读取/写入/重放重新核验租户、环境、主体、对象及动作。公开字段外的治理元数据仅由有权限的内部接口提供。读取过滤必须在权威域做，不能用 BFF 拉全量后过滤。只读列表 `items,next_cursor` 按源 ACL、过滤、主体和环境绑定游标。示例及旧字段表与此章冲突时，以此章的明确收敛项为准；必须在发布冻结前生成逐接口完整内部 OpenAPI 并通过双向契约测试，未补齐的部分不能当可开发冻结的接口。

| 模块 | 控制面 operationId | 外部方法/路径（省略 /api/v2） | 私有目标（省略 /internal/v1） | 对照原设计 |
|---|---|---|---|---|
| 资源目录 | `listResources` | `GET /resources` | `GET /resources` | 原有语义，须收敛字段/门禁 |
| 资源目录 | `createResource` | `POST /resources` | `POST /resources` | 原有语义，须收敛字段/门禁 |
| 资源目录 | `getResource` | `GET /resources/{resource_id}` | `GET /resources/{resource_id}` | 原有语义，须收敛字段/门禁 |
| 资源目录 | `editResource` | `PATCH /resources/{resource_id}` | `PATCH /resources/{resource_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 资源目录 | `transferResource` | `POST /resources/{resource_id}/transfers` | `POST /resources/{resource_id}/transfers` | 缺失或仅有实现辅助路由，补目标契约 |
| 资源目录 | `fulfillTransfer` | `POST /resources/{resource_id}/transfer-fulfillments` | `POST /resources/{resource_id}/transfer-fulfillments` | 缺失或仅有实现辅助路由，补目标契约 |
| 资源目录 | `listResourceVersions` | `GET /resources/{resource_id}/versions` | `GET /resources/{resource_id}/versions` | 已收敛，详细定义见 §1.8 |
| 资源目录 | `createResourceVersion` | `POST /resources/{resource_id}/versions` | `POST /resources/{resource_id}/versions` | 已收敛，详细定义见 §1.4 |
| 资源目录 | `getResourceVersion` | `GET /resources/{resource_id}/versions/{version_id}` | `GET /resources/{resource_id}/versions/{version_id}` | 已收敛，详细定义见 §1.9 |
| 资源目录 | `editResourceVersion` | `PATCH /resources/{resource_id}/versions/{version_id}` | `PATCH /resources/{resource_id}/versions/{version_id}` | 已收敛，详细定义见 §1.10 |
| 资源目录 | `submitResourceVersion` | `POST /resources/{resource_id}/versions/{version_id}/submissions` | `POST /resources/{resource_id}/versions/{version_id}/seal` | 已收敛，详细定义见 §1.5 |
| 资源目录 | `listRelations` | `GET /resources/{resource_id}/relations` | `GET /resources/{resource_id}/relations` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `listBindings` | `GET /delivery-bindings` | `GET /delivery-bindings` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `createBinding` | `POST /delivery-bindings` | `POST /delivery-bindings` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `getBinding` | `GET /delivery-bindings/{binding_id}` | `GET /delivery-bindings/{binding_id}` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `listBindingVersions` | `GET /delivery-bindings/{binding_id}/versions` | `GET /delivery-bindings/{binding_id}/versions` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `createBindingVersion` | `POST /delivery-bindings/{binding_id}/versions` | `POST /delivery-bindings/{binding_id}/versions` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `getBindingVersion` | `GET /delivery-bindings/{binding_id}/versions/{binding_version_id}` | `GET /delivery-bindings/{binding_id}/versions/{binding_version_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `editBindingVersion` | `PATCH /delivery-bindings/{binding_id}/versions/{binding_version_id}` | `PATCH /delivery-bindings/{binding_id}/versions/{binding_version_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `previewPlan` | `POST /delivery-bindings/{binding_id}/plans/preview` | `POST /delivery-bindings/{binding_id}/plans/preview` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `submitPlan` | `POST /delivery-bindings/{binding_id}/submissions` | `POST /delivery-bindings/{binding_id}/submissions` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `startPublication` | `POST /delivery-bindings/{binding_id}/operations` | `POST /delivery-bindings/{binding_id}/operations` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `listOperations` | `GET /operations` | `GET /operations` | 缺失或仅有实现辅助路由，补目标契约 |
| 发布与绑定 | `getOperation` | `GET /operations/{operation_id}` | `GET /operations/{operation_id}` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `reconcileOperation` | `POST /operations/{operation_id}/reconciliations` | `POST /operations/{operation_id}/reconciliations` | 原有语义，须收敛字段/门禁 |
| 发布与绑定 | `blockBinding` | `POST /delivery-bindings/{binding_id}/blocks` | `POST /delivery-bindings/{binding_id}/blocks` | 缺失或仅有实现辅助路由，补目标契约 |
| 计量 | `listQuotaAccounts` | `GET /quota-accounts` | `GET /quota-accounts` | 缺失或仅有实现辅助路由，补目标契约 |
| 计量 | `getQuotaBalance` | `GET /quota-accounts/{account_id}/balance` | `GET /quota-accounts/{account_id}/balance` | 第 3 章余额投影已收敛；配置修订非 ETag，实现待验 |
| 计量 | `requestQuotaChange` | `POST /quota-change-requests` | `POST /quota-change-requests` | 缺失或仅有实现辅助路由，补目标契约 |
| 计量 | `fulfillQuotaChange` | `POST /quota-change-requests/{approval_id}/fulfillments` | `POST /quota-change-requests/{approval_id}/fulfillments` | 原有语义，须收敛字段/门禁 |
| 计量 | `getUsageSummary` | `GET /usage/summary` | `GET /usage/summary` | 第 3 章固定报文已收敛；实现待验 |
| 计量 | `listUsage` | `GET /usage/invocations` | `GET /usage/invocations` | 第 3 章固定报文已收敛；实现待验 |
| 计量 | `getUsage` | `GET /usage/invocations/{invocation_id}` | `GET /usage/invocations/{invocation_id}` | 第 3 章用量投影已收敛，与预占详情分离；实现待验 |
| 任务协调 | `listTasks` | `GET /tasks` | `GET /tasks` | 已有实现和评审 OpenAPI，详见 §4.0；正式装配另验 |
| 任务协调 | `previewTask` | `POST /task-drafts/preview` | `POST /task-drafts/preview` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `startTask` | `POST /tasks` | `POST /tasks` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `getTask` | `GET /tasks/{task_id}` | `GET /tasks/{task_id}` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `getTaskOperation` | `GET /task-operations/{operation_id}` | `GET /task-operations/{operation_id}` | 已有实现和评审 OpenAPI；按同一操作 ID 查证，正式装配另验 |
| 任务协调 | `listTaskEvents` | `GET /tasks/{task_id}/events` | `GET /tasks/{task_id}/events` | 已有实现和评审 OpenAPI，详见 §4.0；逐页验权、固定水位须实测 |
| 任务协调 | `cancelTask` | `POST /tasks/{task_id}/cancellations` | `POST /tasks/{task_id}/cancellations` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `continueTask` | `POST /tasks/{task_id}/continuations` | `POST /tasks/{task_id}/continuations` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `claimTask` | `POST /tasks/{task_id}/claims` | `POST /tasks/{task_id}/claims` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `getClaim` | `GET /tasks/{task_id}/claims/{claim_id}` | `GET /tasks/{task_id}/claims/{claim_id}` | 已有 LOCAL 实现和评审 OpenAPI；独立验证设备及领取绑定 |
| 任务协调 | `renewClaim` | `POST /tasks/{task_id}/claims/{claim_id}/renewals` | `POST /tasks/{task_id}/claims/{claim_id}/renewals` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `recordClaimEvent` | `POST /tasks/{task_id}/claims/{claim_id}/events` | `POST /tasks/{task_id}/claims/{claim_id}/events` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `completeClaim` | `POST /tasks/{task_id}/claims/{claim_id}/results` | `POST /tasks/{task_id}/claims/{claim_id}/results` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `listTaskArtifacts` | `GET /tasks/{task_id}/artifacts` | `GET /tasks/{task_id}/artifacts` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `listTemplates` | `GET /workflow-templates` | `GET /workflow-templates` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `getTemplateVersion` | `GET /workflow-templates/{template_id}/versions/{version_id}` | `GET /workflow-templates/{template_id}/versions/{version_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `recommendTemplates` | `POST /workflow-templates/recommendations` | `POST /workflow-templates/recommendations` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `listFlows` | `GET /workflow-instances` | `GET /workflow-instances` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `startFlow` | `POST /workflow-instances` | `POST /workflow-instances` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `getFlow` | `GET /workflow-instances/{workflow_instance_id}` | `GET /workflow-instances/{workflow_instance_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `confirmMaterials` | `POST /workflow-instances/{workflow_instance_id}/material-confirmations` | `POST /workflow-instances/{workflow_instance_id}/material-confirmations` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `resubmitFlow` | `POST /workflow-instances/{workflow_instance_id}/resubmissions` | `POST /workflow-instances/{workflow_instance_id}/resubmissions` | 原有语义，须收敛字段/门禁 |
| 任务协调 | `reconcileDispatch` | `POST /workflow-instances/{workflow_instance_id}/dispatch-reconciliations` | `POST /workflow-instances/{workflow_instance_id}/dispatch-reconciliations` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `listTodos` | `GET /todos` | `GET /todos` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `getTodo` | `GET /todos/{todo_id}` | `GET /todos/{todo_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 任务协调 | `getTodoCount` | `GET /todos/count` | `GET /todos/count` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `listConnections` | `GET /connections` | `GET /connections` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `createConnection` | `POST /connections` | `POST /connections` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `getConnection` | `GET /connections/{connection_id}` | `GET /connections/{connection_id}` | 原有语义，须收敛字段/门禁 |
| 运行集成 | `editConnection` | `PATCH /connections/{connection_id}` | `PATCH /connections/{connection_id}` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `checkConnection` | `POST /connections/{connection_id}/checks` | `POST /connections/{connection_id}/checks` | 原有语义，须收敛字段/门禁 |
| 运行集成 | `listPipelineCandidates` | `GET /delivery-bindings/{binding_id}/pipeline-candidates` | `GET /delivery-bindings/{binding_id}/pipeline-candidates` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `getReviewContext` | `GET /resources/{resource_id}/review-context` | `GET /resources/{resource_id}/review-context` | 缺失或仅有实现辅助路由，补目标契约 |
| 运行集成 | `getWorkspaceLink` | `GET /workspace-links` | `GET /workspace-links` | 缺失或仅有实现辅助路由，补目标契约 |
| 知识 | `retrieveKnowledge` | `POST /knowledge/retrievals` | `POST /knowledge/retrievals` | 原有语义，须收敛字段/门禁 |
| 知识 | `readCitation` | `GET /knowledge/citations/{citation_id}` | `GET /knowledge/citations/{citation_id}` | 原有语义，须收敛字段/门禁 |

### 7.3 六模块关键差异及修改后的目标语义

**资源目录（P0）**：本轮以第 1 章 14 个逐接口和两份独立 OpenAPI 为唯一本文定义；原消费者映射保留作为追溯，含移交、关系和治理修订。登记输入与控制面 `createResource` 同构，由资源域验证稳定身份、归属、引用及完整初始清单后原子创建 REGISTERED 与 DRAFT。发现脱敏、管理修订及使用授权相互独立，运行目录使用独立受众、当前活动绑定代次/权限修订及全量快照 ETag，304 无正文且重验权。移交内部申请受理返回 200 Approval；BFF 仅在确认审批域已持久创建且对外审批路径可读时返回 201 Location。审批、权限域真实接口约定及消费/切换读回仍待独立收敛。

**发布（P0）**：现有内部 `/bindings` 草案统一改为 `/delivery-bindings`，旧路径不留别名；按上表补绑定及操作列表、绑定版本读写、精确发布与回滚计划、紧急阻断。`Binding`、`BindingVersion`、`Plan`、`Operation` 以外部目标同名 Schema 为消费字段；绑定代次与活动指针、持久阻断原子比较更新。`POST .../operations` 仅在 AUTHORIZING 记录持久化、精确审批消费、门禁复核及稳定 QUEUED 受理确认后返回 `202 data:{operation_id,status}`，Location 指向 `/internal/v1/operations/{operation_id}`；状态详情另取，失败 `data:null`，可见原 ID 通过 `X-Operation-ID`；不再接受旧示例把 state、receipts 混入 202。获批后实际执行仍须在线复核权限、版本、CI、制品与人工门禁；必要目标全部独立读回才生效。`GET /active-bindings` 保留独立受管运行入口，阻断优先于普通发布，只有匹配当前 block_id 的获批 ENABLE 可解除。部分成功、消费未知或回执丢失按同一操作核对，不盲重派。

**计量（P0）**：保留 §3.1/3.3/3.4 作为网关／可信执行域专用写入，不暴露给桌面或 BFF；补账本权威查询的账户分页、用量明细、汇总及单次调用详情。`GET /usage/invocations/{invocation_id}` 返回完整 `Usage`（实际员工、执行主体、任务、资源、项目、模型、渠道、环境、单位、预占/最终用量、时刻）；运行恢复需要的 reservation_id、account_refs、expires_at 通过独立 `GET /usage/invocations/{invocation_id}/reservation`（200 Reservation）只授权可信网关，旧 §3.2 预占快照不冒充 Usage。内部 RECONCILING 映射公开 UNKNOWN，保留占额，不映射为已结算 0。每笔物理调用声明真实执行主体、可信员工与任务尝试、计价版本和实际回执绑定；归因在调用前固化，不能从查询者或服务共享凭据回填。所有命中预算账户由计量域计算，单事务预占，多实例同账本；汇总按一次物理调用事实而非按多账户分录重复累计。`Balance/Quota/UsageSummary` 按外部同名类型及十进制字符串传输；底层整数必须声明单位/比例并精确转换，不能浮点或默认缩放；余额包含单位、settled、reserved、remaining、as_of，以权威时点计算，超限显示剩余可用 0 并保留真实超限事实，不能隐瞒实际结算。调额申请与办理按 `requestQuotaChange`/`fulfillQuotaChange` 目标，申请返回审批对象；既有账户基线 ETag，新账户完整范围、周期、单位和绝对限额一次锁定。办理仅接受批准 ID 与摘要，计量域从审批权威输入读回、计算稳定业务消费 ID（不随 HTTP 键、调用者重试改变）、持久登记并按原 ID 恢复；旧 `/quota-changes` 草案不作为旁路。返回 Balance 而非只有 limit receipt。预占到期不是零用量，也不是有效执行票据；每次真实出站必须持有当前未过期且未消费的有效预占，重放只用于查证，不能再执行一次。实际超过上界仍记录可信使用并阻断后续调用，需告警和对账，不丢真实账。

**任务协调（P0）**：使用同名控制面 TaskInput/TaskSubmit、Task/TaskOperation、Claim、TaskEvent 等版本化结构，旧 OPEN/WAITING_REVIEW/CANCELLING 映射以任务权威状态为准，非机械重命名或 BFF 猜测。预览只读，提交校验 `preview_digest`、确切材料版本、授权与预算、执行位置，任务与操作独立 ID。`POST /tasks` 和 continuations 返回 `202 {operation_id,status,task_id}` plus `Location: /internal/v1/task-operations/{operation_id}`；不得继续使用 `GET /tasks/{task_id}?operation_id=...` 旧查证地址。任务列表、操作读取、事件读取和领取查询见 §4.0，按实际装配验收；成果索引、模板准确版本与推荐、流程发起/查询/确认材料/退回重提、派发核对及待办按各自契约核对，不由任务列表替代。任务级事件序号独立于单执行纪元；按快照水位与游标恢复。模板版本、材料摘要及审批策略锁定；任一有权负责人批准当前材料即通过，其余办理失效；任务协调复核并单次派发，迟到批准/旧材料/重复回执不放行。核对派发不得另起派发。预算预检不是预占，补受托只读 `POST /quota-prechecks`：请求 `{project_ref?:id,resource_ids:id[],estimated_units:decimal,unit:short}`，响应 200 Budget；估算来源/价格与策略由权威准入评估，不以请求值证明可执行，UNKNOWN 不受理；实际调用仍需预占。控制面 1.0.10 的 TaskInput 已使用基础 `runtime_config_ref` 及显式 `runtime_resources`（每项 `kind,resource_ref:{id,version_id,digest},tool_keys`）；两端以锁定配置和明确选集核对，空数组不装配，预览和确认摘要均包含选择，禁止静默添加、代选或降级。成果字节、票据由制品域负责，BFF 不转存。任务中心若有既有实现，治理模块只作适配，不建重复任务表。

**P0-BG 逐跳验收契约（单模型，非接口数量验收）**：本表为首条真实后台任务的实测计划，所有入口均复用现行契约，不新增路由。使用独立验收租户/env/lane、受管隔离身份、一个确切模型和 `runtime_resources=[]`。

| 顺序及责任方 | 既有入口／权威回执 | 必须保留的验收证据（脱敏） |
|---|---|---|
| 1. 桌面 → BFF → Governance | `POST /api/v2/task-drafts/preview` → `/internal/v1/task-drafts/preview`；锁定 `effective_runtime_config_ref`、`preview_digest` 和精确费率/执行上限 | 预览可执行、无新任务或预占；错误配置或未知预算拒绝 |
| 2. 持久受理 | `POST /api/v2/tasks` → `/internal/v1/tasks`；`TaskSubmit` 锁原预览，Identity 先登记后台任务来源并回执匹配；事务保存尝试、原键、操作、审计意图 | 202 仅受理，`task_id=task_01`、`operation_id=op_01` 独立；内层 Location `/internal/v1/task-operations/op_01`，外层 `/api/v2/task-operations/op_01`；重启/丢回执同键同参只恢复原记录，异参 409002 |
| 3. Worker 领取 | `POST /internal/v1/worker-claims`（仅工作负载）及 claim 查证；以 `taskRecovery` 读 `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding`，`runtimeRead` 读 `GET /internal/v1/runtime-configs/{id}/versions/{version}?phase=EXECUTE` | 匹配 task/attempt/claim/epoch、worker、锁定配置及实际租约；错主体、旧纪元拒绝；STARTED 先于 PROGRESS |
| 4. Identity 委托及兑换 | `POST /internal/v1/identity/runtime-delegations`、`POST /internal/v1/identity/gateway-token-exchanges`，WORKER/TASK 线规见身份契约 §3.4.1 | 持有证明、委托/凭据 ID、实际受众、策略版本、截止；不含 token；旧领取或撤权后不能换取凭据 |
| 5. 受管网关验权及计量 | `POST /internal/v1/identity/gateway-token-verifications` → Identity 调 `/internal/v1/worker-runtime-authorizations`；计量 `/internal/v1/usage/invocations/{invocation_id}/reservations`、`/admissions`；独立的不可重放首次许可及网关持久 SEND_INTENT | 实际模型、发布 Fence、能力世代、调用槽、预占、dispatch、请求摘要；权限/额度/准入未知均零新发送。上游真实调用日志只能留脱敏关联号，不保留正文、令牌 |
| 6. 执行及终态 | Worker 锁定真实 Harness/SDK 运行，经受管网关出站；计量依原 invocation 可信回执结算；Worker `/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/events`、`/results` | 实际模型用量、原费率版本、单一账本结算、可信成果版本/摘要及当前纪元终态；断流未知保留 HOLD、进入 RECONCILING，不伪造 FAILED 或零用量 |
| 7. 桌面查证与成果读取 | `GET /api/v2/task-operations/{operation_id}`、`GET /api/v2/tasks/{task_id}`、`/events`、`/artifacts`，由原领域返回权威快照及页；`POST /api/v2/artifacts/{artifact_id}/access-tickets` 取指定版本和动作票据后直读制品权威 HTTPS 入口 | 操作/任务状态分别校验，按 snapshot_sequence 续读，实际读到与成果摘要一致的字节；同键有效票据不延长，过期、跨主体与撤权拒绝，读依赖失败不返回空成果列表 |

P0-BG 和 P0-LOCAL 的成果读取统一使用控制面 V1.0.10 §3.4：签发绑定 `artifact_id/version_id/digest/action`、真实主体、环境，试点 TTL 不超过 5 分钟，以制品域返回的 `expires_at` 为准。实际 HTTPS 入口、认证绑定与流中撤权检测必须由制品域在验收环境配置并记录；在其真实实现缺失时不放行该步，不造 URL、不用对象存储裸预签名链。生产 TTL 及流中检测 SLA 留待制品域冻结。

未知结果交接：Governance 任务协调负责人负责原 operation/task/attempt/claim 状态和恢复，计量域负责原 invocation/reservation/dispatch 与账本，网关负责实际发送意图及上游回执，Identity 负责撤权事实，制品域负责成果可见性；当班运维按 X-Request-ID 或原业务 ID 协调。无法从原标识获得可信终局、确认窗口超期或证据矛盾时升级具名人工对账；仍保留未决记录和占额，不换键重跑或重新扣费。具体人工时限与生产留存由各域责任人确认，BFF 无对账主责。P0-LOCAL 只替换第 3–4 步为受管设备领取及桌面原生凭据，另验原生 SDK 与断线处置，不复用 P0-BG 租约或通过结论。

**运行集成（P0）**：补连接列表/登记/PATCH、Git/CI 候选与评审证据、受控 WorkspaceLink，使用控制面 Connection/Check/ReviewContext/Pipeline/WorkspaceLink 目标字段。环境、provider 和端点身份不可原地变化；credential_ref 仅写不回，由受管密钥服务按用途和环境取用。连接检查不接任意 URL；代码/CI 不做数据镜像。运行启动、读回归独立大树工作流执行域，可信节点委托走 Identity/授权域（§5.0）；§5.3–5.5 的 Dify 草案不实施，用稳定任务尝试/锁版/物理调用 ID 关联，验证真实节点、工作负载、员工授权与回执。源端不可确认时拒绝签发、保持待核对；模型/MCP 流量不经控制面。

**知识访问（P0）**：已收敛至 §6 的逐接口字段表及示例，两条消费者映射保留作核对，具体字段和行为以 §6 为唯一本文定义。控制面消费结构同构，不是治理契约的依赖。

### 7.4 跨域排障与首次发布门禁（P0）

- 统一认证、路由与响应中间件（含网关预拒绝、405/404、HEAD/304、错误码、请求号）；对来自不可信边界的追踪重建；受控跳点通过 OpenTelemetry 或等效实现提取、建 Span、注入、导出。治理 Handler 本身目前无技术追踪，不能以 X-Request-ID 充当 Trace ID；所有下游客户端与消息同步接续或 Span Link。排障通过现有环境级结构化日志定位 request_id，并按权威域关联记录查操作/任务/尝试 → invocation → 预占、回执、账本及审计意图；技术 Trace 是可选加速路径，不新建全局业务追踪库；审计业务 trace_id 另行区分。没有采样也必须可按权威记录查证，第三方只承诺平台边界和可取得的非敏感关联号。调额、发布等未知写在查证前保持原命令/消费标识，不重新申请或派发。
- Governance 服务补独立启动、私有 HTTP 监听、健康/就绪检查、真实认证与权威源适配；管理、运行受众隔离。存储、幂等及审计意图必须持久，已知未决不淘汰；原则最低 7 天或更长的业务查证/回执窗口，生产留存须与各域确认。当前单进程实现只允许明确标识的本机测试。
- 设计冻结前先逐项完成治理独立 OpenAPI、接口字段、固定报文及正常/拒绝/未知结果走查；设计阶段不依赖真实服务路由或部署。实现验收再核对实际路由与字段/状态/错误/头/Location 契约测试；生产放行另须真实联调。控制面生产启动必须依赖真实适配，不可回退内存假数据。对未接通的分片返回明确不可用，不能把失败变空列表或额度零。审批、身份、审计、成果等外部权威服务也须分别验收，不归治理服务单方面填补。
- 真实验收至少六组：①跨团队发现/授权/撤权/旧 ETag 拒绝；②发布审批消费丢失与多目标部分成功、阻断并发；③两执行引擎跨实例争抢个人硬额度、重复结算与重启恢复；④真实任务成果、领取过期与恢复、材料任一负责人审批并单次派发（含迟到决议）；⑤连接错环境、危险 URL、不可验证的工作流执行回执拒绝；⑥相同检索两员工差异、撤权旧引用、权限源失败及只凭桌面请求号定位真实超时节点（包括未采样）。本轮固定报文及已收敛模块通过静态检查，不表示上述实现或真实联调已通过。

- **受控排障：** 独立受众＋具名值班身份＋工单限定环境及对象；按精确请求号或类型化引用逐域查权威最小事实。联网故障不伪装为空列表；无采样仍可追溯，禁止全局跨域扫库和返回原始凭据、正文或外部日志。
- **审计：** 源域事务写入最小审计意图，独立审计域持久去重，后续追加结果，不把意图当成功；技术 Trace 不参与审计生成或验权。审计源原协议当前不可读取，写入和查询的拟议接口待源团队核对，不作为已接通或冻结依据。
- **留存提案（待数据责任人、安全及合规确认，非冻结基线）：** 幂等回执至少 7 天，从持久受理起算；入口最小事实及排障关联至少 90 天，技术日志 30 天、采样 Trace 7 天、审计事实 365 天，按事实发生起算；终态业务查证至少 90 天，计量回执和账本至少 365 天，按确认终态起算。未决事实保留至确认终态后再计适用期限；冻结保全及未断开的证据引用延长留存。清理前按数据分类、权威引用、未决和保全逐项核查；不得删除仍会使历史写重新取得准入的去重／围栏记录。期限外统一不推断业务终局，不换键补发；有权查证依原业务 ID 和仍在保留期的权威凭据。

### 7.5 `GET /internal/v1/diagnostic-links` · listDiagnosticLinks

仅受限值班/排障角色，工单授权及服务环境/对象范围；不允许员工令牌/全局BFF扫库。请求只接受精确request_id或一对ref_kind/ref_id，时间限制31天；每个责任域在自身受控运维入口查询本域持久关联或最小入口事实，按(occurred_at,fact_id)稳定排序与游标分页，每页重新验权；隐匿记录与未知ID均空列表，无total。引用泄露也需独立授权；后续逐域按ref查询并独立验权，不使用任意地址。权限不可用503002，域源不可用503003/504001，严禁空表替代错误。技术Trace缺失为null，查证由权威业务记录完成；只可返回第三方已授权非敏感关联引用。查询自身访问审计另记，不递归生成排障索引。

**请求字段**（GET 不发送请求体）：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.Authorization | Bearer | 必填 | 专用受众及对象动作权限 |
| header.X-Request-ID | string | 可选／见约束 | 可信同步上游透传；新入口重新生成 |
| header.traceparent | string | 可选／见约束 | 仅可信上游接续；否则重建 |
| header.tracestate | string | 可选／见约束 | 仅随可信父链 |
| header.X-Task-Delegation | string | 可选／见约束 | 代员工或任务条件必填；验证当前受众、范围及执行纪元 |
| query.request_id | string | 可选／见约束 | 与ref_kind/ref_id二选一 |
| query.ref_kind | REQUEST、TASK、OPERATION、ATTEMPT、CLAIM、INVOCATION、RESERVATION、RECEIPT、LEDGER、AUDIT_EVENT、AUDIT_CHAIN、PROVIDER_REF | 可选／见约束 | 与ref_id同时提供 |
| query.ref_id | string | 可选／见约束 | 精确匹配权威本域关联 |
| query.from | date-time | 必填 | UTC左闭 |
| query.to | date-time | 必填 | UTC右开；最多31天 |
| query.cursor | string | 可选／见约束 | 范围/条件/水位绑定 |
| query.limit | integer | 可选／见约束 | 单页上限 |

**HTTP 200 响应字段**：

| 字段 | 类型／取值 | 必填性 | 含义与约束 |
|---|---|---|---|
| header.X-Request-ID | string | 必填 | — |
| header.Cache-Control | no-store | 必填 | — |
| code | 0 | 必填 | 按上文对应权威事实返回或核验 |
| message | success | 必填 | 按上文对应权威事实返回或核验 |
| data | DiagnosticPage | 必填 | 按上文对应权威事实返回或核验 |
| data.items | DiagnosticFact[] | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].fact_id | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].source | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].request_id | string | 必填 | 可信请求号；异步新号通过业务引用关联 |
| data.items[].environment_ref | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].occurred_at | date-time | 必填 | 来源事实发生时间（UTC） |
| data.items[].stage | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].outcome | ACCEPTED、REJECTED、OBSERVED、SUCCEEDED、FAILED、UNKNOWN | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].error_code | 400001、400002、400003、401001、401002、403001、404001、409001、409002、429003、429004、500001、502001、503001、503002、503003、503004、504001、404002、412001、429001、429002、500002 / null | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].technical_trace_id | string / null | 必填 | 可缺失的技术 Trace，与业务审计链独立 |
| data.items[].refs | CorrelationRef[] | 必填 | 逐条核对可披露性的类型化引用 |
| data.items[].refs[].kind | REQUEST、TASK、OPERATION、ATTEMPT、CLAIM、INVOCATION、RESERVATION、RECEIPT、LEDGER、AUDIT_EVENT、AUDIT_CHAIN、PROVIDER_REF | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].refs[].id | string | 必填 | 按上文对应权威事实返回或核验 |
| data.items[].refs[].owner | string | 必填 | 按上文对应权威事实返回或核验 |
| data.next_cursor | string / null | 必填 | 范围及水位绑定的翻页游标；末页 null |

**错误响应**（`data` 固定为 `null`）：

| HTTP | 错误码 | 含义 |
|---|---|---|
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺少必填字段或请求头 |
| 400 | 400003 | 参数不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已过期 |
| 403 | 403001 | 动作或范围权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 500 | 500001 | 内部异常 |
| 503 | 503001 | 所需数据库不可用 |
| 503 | 503002 | 授权依赖不可用 |
| 503 | 503003 | 其他必要依赖不可用 |
| 503 | 503004 | 容量不足 |
| 504 | 504001 | 等待上游超时 |

**固定报文 · 请求**

```http
GET /internal/v1/diagnostic-links?request_id=req_timeout_001&from=2026-12-20T00%3A00%3A00Z&to=2026-12-21T00%3A00%3A00Z HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_review_001
```

**固定报文 · 成功**

```http
HTTP/1.1 200 OK
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":0,"message":"success","data":{"items":[{"fact_id":"fact_001","source":"metering","request_id":"req_timeout_001","environment_ref":"test","occurred_at":"2026-12-20T04:00:00Z","stage":"usage.reconcile","outcome":"UNKNOWN","error_code":null,"technical_trace_id":null,"refs":[{"kind":"INVOCATION","id":"invocation_id_001","owner":"metering"},{"kind":"RESERVATION","id":"reservation_001","owner":"metering"},{"kind":"TASK","id":"task_001","owner":"task-coordinator"}]}],"next_cursor":null}}
```

**固定报文 · 典型失败**

```http
HTTP/1.1 503 Service Unavailable
X-Request-ID: req_review_001
Cache-Control: no-store
Content-Type: application/json

{"code":503001,"message":"所需数据库不可用","data":null}
```
