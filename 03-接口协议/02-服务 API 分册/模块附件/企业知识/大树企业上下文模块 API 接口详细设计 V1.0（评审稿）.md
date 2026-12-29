# 大树企业上下文模块 API 接口详细设计 V1.0（评审稿）

> 2026-12-26 精简候选；2026-12-28 完成设计侧复审，OpenAPI 冻结和真实联调仍待；无新增公开 `/api/v2` 操作。参见[技术附件](<../../../../01-现行技术方案/模块附件/企业知识/大树企业上下文模块技术方案 V1.0（评审稿）.md>)、[宿主 API](<../../大树企业知识服务 API 接口详细设计-正式版-V1.0.md>)和[公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)。物理宿主 `dashu-knowledge`；同宿主应用端口执行同一授权规则，不新增回环 HTTP 接口。

**设计复审记录（2026-12-28）：** 按[宿主主分册 §5](<../../大树企业知识服务 API 接口详细设计-正式版-V1.0.md>)复核 §1–§5 与逐接口索引：1 项只读解析 + 9 项维护候选与主分册 §2 一致；`kinds`/`resource_refs`/`limit` 边界、原键 + 强 `If-Match`、批准绑定、可信源事件候选、`ref.digest` 与 `content_digest` 分工、64 KiB/10 秒及多项上限候选均与 K1–K8 送审条款及归档逐字段结论一致，未填责任域结论。本文仍为评审稿：设计复审完成不改变契约状态，接口冻结、OpenAPI 冻结、真实联调及 KN-G1–G5 门禁另按主分册 §5 台账移交。

## 1. 公共约定

- 私有 URI `/internal/v1`，HTTPS/mTLS、宿主受众及精确动作短期 Bearer；代员工或任务须可信委托。租户、环境、主体取自认证，运行请求绑定真实 task/attempt 或个人会话，不接受正文或自报头扩权。
- 每次响应回传可信 `X-Request-ID` 并带 `Cache-Control: no-store`；有 JSON 正文时 `Content-Type: application/json`。成功为 `code:0`、`message:"success"`、`data` 为对应对象；失败为六位数字错误码、安全说明、`data:null`。401 带 `WWW-Authenticate: Bearer`；405 无正文并带 `Allow`。公开控制面错误投影不由本候选定义。
- `id` 为 1–128 ASCII `[A-Za-z0-9_.:-]+`；`short` 为 1–256 字符；`text` 为 1–4096 字符；`time` 为 UTC RFC3339；`digest` 为 `sha256:` 加 64 位小写十六进制；`Ref={id,version_id,digest}`，三字段均必填。`scope_kind` 为 `PERSONAL` / `TEAM` / `ENTERPRISE` / `PROJECT`，`scope_ref:id` 指向该类别下的权威对象；`language:short` 为词库语言命名空间，不据此自动切换范围。
- `Page<T>={items:T[],next_cursor:string|null}`；`cursor?` 为服务端返回的不透明字符串，游标绑定可信主体、查询及水位，逐页验权；`limit?` 为分页整数 1–100，默认 50。数组去重，通用上限候选 100，逐操作明确上限优先；数组是否允许空按操作约束。字段标 `?` 可省略，未明确允许的 `null` 拒绝，未知字段拒绝。
- 公共错误：`400001` 结构错误、`400002` 缺参/头、`400003` 值或范围非法、`401001`/`401002` 凭据无效/过期、`403001` 无操作权限、`404001` 不存在/不可见/精确版本失效、`409001` 状态冲突、`409002` 同键异参、`412001` 条件失配、`429001`/`429002` 限流、`500001` 内部错误、`503001`/`503002`/`503003`/`503004` 数据库/授权/必要依赖/容量、`504001` 超时。只读不返回写入幂等或条件错误；必要依赖失败不得返回空集合或用旧授权放行。
- 64 KiB 请求、10 秒截止仍为起始候选。类内条数、跨类合计、宿主请求／响应字节限额及运行端 Token 是不同限制；多个限制同时命中时的取舍、优先级及超限错误线规待联签（见 §5），不静默截断必需材料。

## 2. 只读上下文解析

### `POST /internal/v1/contexts/resolve`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/contexts/resolve`
- 调用方：有任务或会话专用委托的 Harness/Engine/Worker；实际受众、动作和委托承载待联签。
- 契约状态：私有只读候选，替代未冻结的清单创建/读回；不改变既有检索和引用入口。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | `Bearer <短期服务凭据>` | 是 | 校验环境、宿主受众和本操作动作；不透传桌面令牌。 |
| `X-Task-Delegation` | 受信短期委托字符串 | 条件必填 | 参照知识访问候选的承载；代员工／任务须有可信委托，等效可信绑定时可省略此头。实际签发与验证待联签。 |
| `X-Request-ID` | `id` | 否 | 同步受信上游透传，可信入口补齐，重试使用新请求号。 |
| `traceparent` | W3C Trace Context 字符串 | 否 | 缺失、无效或不受信任时按公共约定重建。 |
| `tracestate` | W3C Trace Context 字符串 | 否 | 仅随可信父链保留，不作为授权。 |
| `Content-Type` | `application/json` | 是 | JSON 请求。 |

不发送 `Idempotency-Key` 或 `If-Match`，没有 Path 或 Query 业务参数。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `context_kind` | Body | `TASK` / `INTERACTIVE` | 是 | 分别绑定可信 task/attempt 或个人会话。 |
| `context_ref` | Body | `id` | 是 | 只用于匹配可信委托所指的任务/会话，不作为委托或版本证明。 |
| `project_ref` | Body | `id` | 否 | 如提供须匹配可信项目范围，省略不扩权。 |
| `kinds` | Body | 枚举数组，1–3 项，唯一 | 是 | `GLOSSARY` / `MEMORY` / `KNOWLEDGE`；仅选可信任务、封存定义或会话已启用的类别。 |
| `resource_refs` | Body | `Ref[]`，唯一 | 是 | 含 `KNOWLEDGE` 时为 1–16 项，否则必须为 `[]`；锁版按实际执行绑定核验请求中的精确资源版本。未锁版交互亦仅接受获准的当前生效版本，不用当前版本顶替失效引用。 |
| `query` | Body | `string`，1–2000 字符 | 是 | 候选查询文本。 |
| `limit` | Body | `int`，1–50，默认 10 | 否 | 每个所选类别最终返回的候选上限，不是召回窗口，也不是完整输入预算。 |

**响应约定**

- HTTP 200：带 §1 响应 Header 和信封，`data` 为 §4 的 `ContextCandidates`。`context_ref` 为已核验的上下文；`items` 只包含所选类别的获准候选，无项时为 `[]`；`policy_revision` 为本次权威策略修订，不授予日后读取；`expires_at` 不晚于最早授权或来源期限，无更短期限时取服务短时效。`ContextItem.citation_id` 对 `KNOWLEDGE` 必填。无 `Location`、`manifest_id`、游标或清单读回。

| HTTP／错误码 | 解析分支 |
| --- | --- |
| 200／`0` | 所请求类别的必要权威检查成功后返回结果；无获准候选才返回空。知识资源可见但无获准文档时不发起知识召回。 |
| 400／`400001`、`400002` | 结构非法或缺少必填字段／适用请求头。 |
| 400／`400003` | 空、重复或非法类别，引用个数与类别不一致、重复引用、值越界，或获准资源确证不兼容。非空非法输入不转成空数组。 |
| 401／`401001`、`401002`；403／`403001` | 凭据无效或过期；调用动作未授权、缺少必要可信委托、上下文/项目与委托不符或请求了未启用类别。 |
| 404／`404001` | 任一请求资源不可见、不存在、精确版本失效或不匹配实际锁版绑定；整次拒绝，不用当前版本顶替。 |
| 503／`503001`、`503002`、`503003`、`503004`；504／`504001` | 对所选类别，必要的数据库、授权、锁版/能力证据或检索等依赖不可用、容量不足或请求超时；整次失败，不返回部分结果。 |

其余适用的公共错误见 §1。若权威正常但调用方无法证明实际锁版绑定，不放行检索；实际绑定的权威证据与缺证线规仍须联签，不能由请求自报决定。

**行为与补充说明**

- 显式知识检索走[知识访问 §6.1](<大树知识访问模块 API 接口详细设计 V1.0（评审稿）.md>)，混合候选才在确实选择且获准 `KNOWLEDGE` 时走同宿主检索端口；已有节点结果不再对同批结果召回。未选类别不访问其数据或依赖；仅请求词库不访问记忆或 RAGFlow；未启用任何类别的运行端不调用本接口。
- 在召回前核验资源可见性、版本、组合资格及源 ACL，返回前复核源权限、版本与摘要。可按相关性及范围优先级截取可选候选；不可用候选替代权威精确读取的必需材料。不调用任务模板、历史、代码索引或生成模型服务。
- 普通只读重试可得到当前结果，不承诺原快照。使用收费检索模型而原出站可能已发送或结果未知时，按原调用标识及输入摘要查证，不能盲目重发。收费检索路线不因本候选获得启用许可。
- 后续打开、注入、换接收人或恢复时，通过引用或 entry 详情重新验权、核对原版本和摘要；无证时仅可剔除能独立分离的可选内容，必需证据阻断，不更换任务锁定输入。Harness/Engine 在实际模型调用前负责完整 Token 预算，随现有运行记录保存实际采用的精确引用；知识服务不创建清单。

**调用示例（虚构数据）**

```http
POST /internal/v1/contexts/resolve HTTP/1.1
Authorization: Bearer <运行端专用凭据>
X-Task-Delegation: <可信任务委托>
X-Request-ID: req-context-1
Content-Type: application/json

{"context_kind":"TASK","context_ref":"task-01","kinds":["GLOSSARY"],"resource_refs":[],"query":"评审示例说明"}

HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-context-1

{"code":0,"message":"success","data":{"context_ref":"task-01","items":[],"policy_revision":"policy-01","expires_at":"2027-01-01T09:02:00Z"}}
```

同一请求若命中获准词项，可返回下列非空响应体。示例中的 `ref.digest` 是虚构版本摘要，`content_digest` 只覆盖 `content` 展示的 UTF-8 字节；不预设详情端如何复现这些字节。

```json
{"code":0,"message":"success","data":{"context_ref":"task-01","items":[{"ref":{"id":"term-01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"kind":"GLOSSARY","content":"按已批准的范围处理","content_digest":"sha256:0ee79844063d5b00dab1cb125a297f2ca0f00135a4838a71350165f0df4eeff5","priority":0}],"policy_revision":"policy-01","expires_at":"2027-01-01T09:02:00Z"}}
```

## 3. 词库和记忆维护

### 维护公共 Header 和写入规则

- 认证、追踪 Header 同 §2；代员工动作使用可信委托。JSON 写命令发送 `Content-Type: application/json`，GET 无请求体。不将 `X-Request-ID` 用作幂等键。
- 维护 POST/PATCH 均须 `Idempotency-Key`（1–128 ASCII）；GET 不发送写幂等键。需要条件写的操作必须给出同一对象当前版本的单个带双引号强 `If-Match`；缺头为 `400002`，弱标签、通配符、列表或其他不合法格式为 `400003`，合法强标签但与目标版本不符为 `412001`，均不覆盖数据。`ETag` 为不透明版本条件，不替代 `version_id` 或内容摘要。可信源事件以源版本校验为条件，不以普通 BFF 的 `If-Match` 或批准作为信任依据。
- 先核验当前操作权限，再按原租户、环境、可信调用方、操作、原键和原输入摘要查证；原输入保留同一对象、原正文及适用的原条件头。已提交且仍获准的同键同参恢复原结果，不重新比较已推进的当前版本、不重复写或消费批准；恢复回执中的内容仍须满足当前读取许可。授权失败或受限旧版本不因持有原键而重返正文。同键异参为 `409002`；只有首次条件写才比较当前标签。原回执丢失：已有权威对象 ID 优先按原操作查证；未获 ID 时保持原请求及原键查证或按公共约定重放，不换键、不把新详情推断成原写入结果。
- 共享范围的创建、变更、纠正和普通失效须有当前维护权限及适用批准。若策略要求批准，`approval_ref:Ref` 条件必填，并核验批准确实适用于原对象／范围、动作及原输入摘要；不自动提升范围。未确认批准不得写；批准消费结果未知只走原键查证，不能再次消费。复用现行审批流程，批准后按精确原输入执行；下表的 200/201 仅表示写入成功，不能以 202 或空成功替代已提交事实，也不新增审批状态接口。批准承载、绑定字节、消费恢复及未知结果的具体 HTTP 线规待联签。
- 词库和记忆写入以稳定 `entry_id` 形成新版本，并在事务中切换唯一当前标记和记录最小审计事实；外部内容只保存精确受管 Ref，不复制源原文。过期、撤销、旧版本均不走普通读／候选召回返回正文；失效写回执仅给元数据并由权威按留存规则清理。源事件是可选的主动清理触发，不替代在线验权；从备份恢复时独立权威水位不足即关闭受影响范围读取，不复活删除内容。

### 权威操作表

表中 `?` 只表示可按规则省略，不允许 `null`。`entry_id` 均为路径 `id`。各行列出完整业务字段，通用请求／响应 Header、错误和写入顺序见 §1 及本节上文；`Location` 必须指向同一宿主的新权威对象详情路径。

| 方法及路径（省略 `/internal/v1`） | 调用方 | 专用请求 Header | 业务参数及条件 | 成功响应及版本行为 |
| --- | --- | --- | --- | --- |
| GET `/glossary-entries` | BFF／获准运行端 | 无写入头 | Query：`scope_kind`, `scope_ref`, `language?`, `q?:short`, `cursor?`, `limit?` | 200 `Page<GlossaryEntry>`；仅当前、可见、有效词项，逐页验权。 |
| POST `/glossary-entries` | BFF 代维护者 | 原键 | Body：`scope_kind`, `scope_ref`, `language`, `term:short`, `definition:text`, `synonyms:short[]`, `source_ref:Ref`, `approval_ref?`；同范围同语言规范化词项仅一条有效记录。 | 201 `GlossaryEntry`，权威详情 `Location`、强 `ETag`。 |
| GET `/glossary-entries/{entry_id}` | BFF／获准运行端 | 无写入头 | 仅 Path `entry_id`；复核当前授权、版本及来源。 | 200 `GlossaryEntry`、强 `ETag`；不可见、已失效不返回正文。 |
| PATCH `/glossary-entries/{entry_id}` | BFF 代维护者 | 原键、强 `If-Match` | Path `entry_id`；Body：内容修改用 `definition?:text`, `synonyms?:short[]`, `source_ref?:Ref`（至少一个）；失效只用 `state:INVALIDATED`，不与内容字段混改；两支均按策略传 `approval_ref?`，仅批准字段不是业务变更。 | 200 `GlossaryEntry`、强 `ETag`；版本原子切换；失效回执不含 `definition`/`synonyms`。 |
| POST `/memory-entries` | BFF 代获准写入者 | 原键 | Body：`scope_kind`, `scope_ref`, `source_ref?:Ref`, `content_ref?:Ref`, `content?:text`, `confidence:decimal`（0..1，十进制字符串）, `expires_at:time`, `approval_ref?`；`content_ref` 与 `content` 恰一；来源规则见下。 | 201 `MemoryEntry`，权威详情 `Location`、强 `ETag`；本域短文本返回其生成的 `content_ref`。 |
| GET `/memory-entries` | BFF 代员工 | 无写入头 | Query：`scope_kind`, `scope_ref`, `cursor?`, `limit?`。 | 200 `Page<MemoryEntry>`；仅当前、可见、有效条目，逐页验权。 |
| GET `/memory-entries/{entry_id}` | BFF／获准运行或恢复角色 | 无写入头 | 仅 Path `entry_id`；复核当前权限、版本、来源及内容。 | 200 `MemoryEntry`、强 `ETag`；按内容权限给获准正文，不能证明原版本或内容时不供精确复用。 |
| POST `/memory-entries/{entry_id}/corrections` | BFF 代维护者 | 原键、强 `If-Match` | Path `entry_id`；Body：`content_ref?:Ref` 与 `content?:text` 恰一、`source_ref?:Ref`（同创建规则）、`reason:text`, `approval_ref?`。 | 200 `MemoryEntry`、强 `ETag`；新版本停用旧版本召回，沿用原范围、期限和置信度。 |
| POST `/memory-entries/{entry_id}/invalidations` | BFF 代维护者／受信源权威 | 均用原键；BFF 强 `If-Match` 必填 | Path `entry_id`；Body：`reason:text`；BFF 普通支按策略传 `approval_ref?`，不得以自报 `source_event_id` 代替批准或条件；受信源支 `source_event_id:id` 必填且核验实际源修订，撤权通知不是普通批准。 | 200 `MemoryEntry`、强 `ETag`；失效回执不含 `content`，旧版本不再返回正文。 |

记忆创建与纠正默认要提交 `source_ref`；只对经可信确认动作、由员工本人提交的自有短文本，才可省略并在同一写事务中按稳定原键与确认摘要生成本域来源 Ref（复用原回执，不新增确认表）。单有内联文本或调用方自报的确认不是替代条件；外部 `content_ref` 必须有可核验来源。核验内容分级与来源，禁止秘密和未经许可的第三方敏感内容。受信源事件必须由实际源权威提供、核对与目标条目相关的源修订；来源、事件承载、重放和乱序处理仍待联签，不以报文自报开通事件写路径。

### 固定走查示例（虚构数据）

前置：员工已通过可信动作确认自己的短文本、获准在个人范围写入，此次省略 `source_ref`；响应中的源引用由服务生成。仅内联内容的示例摘要按所示文本计算，确认与版本摘要为虚构权威值，不能用此样本推导其冻结算法。

```http
POST /internal/v1/memory-entries HTTP/1.1
Authorization: Bearer <BFF 专用凭据>
X-Task-Delegation: <已验证员工委托>
X-Request-ID: req-memory-1
Idempotency-Key: demo-memory-1
Content-Type: application/json

{"scope_kind":"PERSONAL","scope_ref":"employee-01","content":"技术文档使用中文标题","confidence":"0.9","expires_at":"2027-01-01T09:02:00Z"}

HTTP/1.1 201 Created
Location: /internal/v1/memory-entries/mem-01
ETag: "rev-media-1"
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-memory-1

{"code":0,"message":"success","data":{"entry_id":"mem-01","version_id":"v1","digest":"sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","scope_kind":"PERSONAL","scope_ref":"employee-01","source_ref":{"id":"confirmation-01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"content_ref":{"id":"mem-01","version_id":"v1","digest":"sha256:fbb8d33249008c5f925ccdb31b96c014e7d17c0bfb96fd7b68c98b6e1ef2036c"},"confidence":"0.9","expires_at":"2027-01-01T09:02:00Z","state":"ACTIVE"}}
```

首次纠正使用同一条目获准返回的当前标签；本例继续满足员工本人可信确认条件。若写入回执丢失，查证仍用 `demo-correction-1`、原正文及 `"rev-media-1"`，不改成新标签。

```http
POST /internal/v1/memory-entries/mem-01/corrections HTTP/1.1
Authorization: Bearer <BFF 专用凭据>
X-Task-Delegation: <已验证员工委托>
X-Request-ID: req-memory-2
Idempotency-Key: demo-correction-1
If-Match: "rev-media-1"
Content-Type: application/json

{"content":"技术文档使用简体中文标题","reason":"补充语言约定"}
```

预期 HTTP 200，新的强 `ETag`、`version_id` 和内容引用，范围、期限与置信度保持不变；普通详情读只能取授权下当前版本，不用它证明旧 `v1` 仍有效。普通列表空页可返回 `{"code":0,"message":"success","data":{"items":[],"next_cursor":null}}`；授权依赖不可用为 HTTP 503 `{"code":503002,"message":"授权依赖不可用","data":null}`，已撤销的详情为 HTTP 404 `{"code":404001,"message":"对象不存在或不可见","data":null}`。

## 4. 响应对象

| 类型 | 字段（`?` 可省略，其余必填） |
| --- | --- |
| `ContextCandidates` | `context_ref:id`, `items:ContextItem[]`, `policy_revision:id`, `expires_at:time` |
| `ContextItem` | `ref:Ref`（词库／记忆条目版本或知识文档版本）, `kind:GLOSSARY/MEMORY/KNOWLEDGE`, `content:text`, `content_digest:digest`, `citation_id?:id`（`KNOWLEDGE` 必填，可经原引用接口读取）, `priority:int`（非负，越小越优先） |
| `GlossaryEntry` | `entry_id:id`, `version_id:id`, `digest:digest`, `scope_kind`, `scope_ref:id`, `language:short`, `term:short`, `definition?:text`, `synonyms?:short[]`, `source_ref:Ref`, `state:ACTIVE/INVALIDATED`（ACTIVE 时 `definition`/`synonyms` 必填，失效写回执不含两字段） |
| `MemoryEntry` | `entry_id:id`, `version_id:id`, `digest:digest`, `scope_kind`, `scope_ref:id`, `source_ref:Ref`, `content_ref:Ref`, `content?:text`（仅在获准详情读时提供，失效不得返回）, `confidence:decimal`（0..1，十进制字符串）, `expires_at:time`, `state:ACTIVE/INVALIDATED/EXPIRED` |

`content_digest` 目标为实际返回 `content` 的 UTF-8 字节的 SHA-256；`ref.digest` 为权威版本摘要，不等同片段正文摘要。知识引用按现有 Citation 读取，以原 `citation_id`、文档版本和片段定位取证；词库/记忆用 `entry_id` 定位，并比较原 `version_id` 和权威摘要。各出口能否复现候选正文的同一字节（包含裁剪、空白、字符规范化和编码），须以对端的明确规则及固定正反样本联签；不能从相同版本或相同引用推断正文相同。当前授权与精确版本、正文证据任一不能证明时，不复用；不以任意 URL 替代 Ref，不新增通用验权入口。

## 5. 联合冻结与验收

以下为静态评审用例，不表示已经联签、实现或真实联调。联验须对照企业知识主方案 §7、上下文技术附件 §5；诊断复用宿主公共入口，仅查本域获准事实。

| 评审样本 | 前置或输入 | 预期分支和断言 |
| --- | --- | --- |
| 解析：仅词库、合法空 | §2 报文，可信任务启用词库，词库权威正常但无命中 | `200`、`items=[]`；无记忆／RAGFlow 调用、无业务建单。重复请求按当前结果，无写幂等。未启用任何类别则知识服务零调用。 |
| 解析：非法或无权类别 | `kinds=[]`、重复 `GLOSSARY`、只选词库却给知识 Ref；或形状正确但可信任务未启用该类别 | 前三项 `400003`，未启用 `403001`；必填 `resource_refs` 缺失为 `400002`。不得召回未选或未授权类别。 |
| 解析：锁版、多库和依赖 | 混合类别且资源之一错版；或资源均可见但组合确证不兼容；或必要授权／检索不可用 | 分别 `404001`、`400003`、`503002`／`503003`；不切当前版、不部分成功、不返回空。资源获准且无获准文档时才跳过召回。 |
| 复用：撤权、错版本或错字节 | 首次使用后来源不可见；或当前详情返回新版本；或版本相同但不能复现候选正文 | 源不可见的详情为 `404001`；即使仍可读条目元数据，也不能把缺正文或非原内容当复用证据。后续不得披露或注入，必需项阻断。 |
| 维护：词库创建、读取、修改和失效 | 在同范围/语言首次创建；用获准详情的 `ETag` 修改；另以当前标签独立失效；对照同次改内容和 `state` | `201` 指向新对象详情，列表和详情按当前授权读取；两次合法修改均 `200`，版本原子切换，失效无定义和同义词；混改不写。 |
| 维护：范围、内容或来源错误 | 记忆同时传 `content` 与 `content_ref`、两者都不传、外部引用没有 `source_ref`；或只自报员工确认 | 输入无效，不写版本；内容分级或范围未获准不得写，不自动将个人记忆提升为共享。 |
| 维护：版本竞争 | 条件写缺标签、给 `W/"rev-media-1"` 或 `*`，或另一写入已推进版本且用新键传旧强标签 | 分别 `400002`、`400003`、`412001`；没有当前版本切换或批准消费。 |
| 维护：回执丢失与异参 | §3 创建或纠正已提交但回执丢失；原调用继续获准；然后改变正文保留同键 | 首次按原操作和原条件查证，同键同参恢复原 201 或 200、无重复版本或批准；同键异参 `409002`。撤权后重试先验权，不返原正文。 |
| 维护：批准未决 | 共享写的批准未取得、与原对象／动作／摘要不符，或消费已发出但未知 | 前者不写；未知只用原坐标查证，不再次消费、不换键、不把未知标成提交成功。具体错误响应待联签。 |
| 维护：普通失效与可信事件 | BFF 持当前标签和必要批准失效；授权源提供可验证且匹配的事件；对照 BFF 自报事件或事件指向错误源修订 | 普通成功 `200`，仅元数据；真实事件仅在联签后按同一写入安全规则处理；假事件/错修订不能绕开批准或条件写。普通读撤销版本 `404001`；恢复备份时独立水位缺证不开读。 |
| 候选：多种上限重合 | 多类候选在各自 `limit` 内，但同时撞上合计／字节或完整输入 Token 预算 | 不默认为已联签的统一阈值或优先级，不静默丢必需项。运行端负责真实模型输入预算，服务端限额线规见下。 |

| 待联签事项 | 责任方与所需证据 | 当前阻断 |
| --- | --- | --- |
| 宿主受众、精确动作、委托承载及真实锁版绑定 | Knowledge／Identity／BFF／Harness／Engine／Worker 和资源权威：实际签发、验证、执行绑定及兼容组合证据 | 不将候选 Header、动作或自报版本视为生产授权。 |
| 精确正文复现 | Knowledge、源与运行端：显示同一 `citation_id`／entry 版本如何复现 `content` 字节，明确版本和正文摘要的分别覆盖以及对端固定向量 | 缺少可验证对端不能复用受限内容。 |
| 审批绑定／未知与可信源事件 | 审批权威、源、Identity、Knowledge：绑定身份／原输入、证明格式、消费及原键查证，以及事件版本、乱序、重放和明确错误 | 不假造审批成功、事件来源或未知错误线规，不重复消费。 |
| 多种上限及冲突 | 宿主、知识访问和运行端：分开量测请求字节、响应字节、类内及跨类条数、检索候选窗口、截止时间与实际 Token；联签同时命中的顺序、错误及可选裁剪准则 | 64 KiB、10 秒及一般数组上限均不作为已冻结全局阈值，不能据候选上限认定必需材料齐备。 |

## 逐接口定义索引（原目录条目展开）

以下九项均为私有维护候选；仅用于定位 §3 的权威操作表、§4 的对象和 §5 的正反样本。公共 Header 见 §1–§2，本索引不另定义字段、授权或状态码。

### `GET /internal/v1/glossary-entries`

Query：`scope_kind`、`scope_ref` 必填，`language`、`q`、`cursor`、`limit` 可省略；无写入头。200 `Page<GlossaryEntry>`，当前可见有效项，合法空页见 §3。

### `POST /internal/v1/glossary-entries`

`Idempotency-Key` 必填。Body：`scope_kind`、`scope_ref`、`language`、`term`、`definition`、`synonyms`、`source_ref` 必填，`approval_ref` 按策略必填；同范围同语言规范化词项唯一。201 `GlossaryEntry`，详情 `Location`、强 `ETag`，原键查证见 §3。

### `GET /internal/v1/glossary-entries/{entry_id}`

Path：`entry_id` 必填，无写入头；在线复核权限、版本及来源。200 `GlossaryEntry`、强 `ETag`，不可见/失效无正文。

### `PATCH /internal/v1/glossary-entries/{entry_id}`

Path：`entry_id` 必填；`Idempotency-Key` 和强 `If-Match` 必填。Body：`definition`、`synonyms`、`source_ref` 至少一项，或单独使用 `state:INVALIDATED`；`approval_ref` 按策略必填，不计入变更字段。200 `GlossaryEntry`、强 `ETag`，失效回执省略定义和同义词。

### `POST /internal/v1/memory-entries`

`Idempotency-Key` 必填。Body：`scope_kind`、`scope_ref`、`confidence`、`expires_at` 必填；`content_ref`／`content` 恰一；`source_ref` 仅在 §3 的可信员工确认短文本分支可省略，`approval_ref` 按策略必填。201 `MemoryEntry`，详情 `Location`、强 `ETag`，见 §3 固定报文。

### `GET /internal/v1/memory-entries`

Query：`scope_kind`、`scope_ref` 必填，`cursor`、`limit` 可省略；无写入头。200 `Page<MemoryEntry>`，按当前权限和期限过滤，合法空页见 §3。

### `GET /internal/v1/memory-entries/{entry_id}`

Path：`entry_id` 必填，无写入头；复核当前权限、来源及内容。200 `MemoryEntry`、强 `ETag`，仅按权限提供内容，精确复用须核对 §4。

### `POST /internal/v1/memory-entries/{entry_id}/corrections`

Path：`entry_id` 必填；`Idempotency-Key` 和强 `If-Match` 必填。Body：`reason` 必填，`content_ref`／`content` 恰一，`source_ref` 沿用创建条件，`approval_ref` 按策略必填。200 `MemoryEntry`、强 `ETag`；新版本原子切换，期限和置信度不变，旧版本不召回。

### `POST /internal/v1/memory-entries/{entry_id}/invalidations`

Path：`entry_id`、Body `reason` 及 `Idempotency-Key` 必填。BFF 普通支须强 `If-Match`、按策略给 `approval_ref`；可信源支须 `source_event_id` 及可验证的实际源修订，自报无效，源线规待联签。200 `MemoryEntry`、强 `ETag`，失效回执无正文，旧版本不得由普通详情读回。
