# 大树知识访问模块 API 接口详细设计 V1.0（评审稿）

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 企业知识 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树企业知识服务 API 接口详细设计-正式版-V1.0.md>)为准。

> 目标服务：`dashu-knowledge`。从原 V1.2 综合契约迁出；逻辑领域归属已定，接口冻结、部署及真实联调尚未完成。原节号保留，跨章引用按[公共约定与索引](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)定位。

**物理部署归属（收敛定案）：** 企业知识 `dashu-knowledge` 的知识访问模块。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

知识访问服务独立提供获准检索与引用读取；知识原文及源 ACL 归源系统，RAGFlow 仅执行已限制的检索；与上下文模块共同部署于企业知识服务，复用知识源，不新建知识镜像。

**适用优先级：** 本文服务归属与文末收敛规则优先；原评审 OpenAPI 的可迁移通用字段、方法和路径用于收敛未完成的旧报文；新服务归属及废止分支以公共约定和本文为准。未收入 OpenAPI 的候选仍待冻结。公共 HTTP、错误、受众及迁移门禁见[公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)。

**设计复审记录（2026-12-28）：** 按[宿主主分册 §5](<../../大树企业知识服务 API 接口详细设计-正式版-V1.0.md>)复核 §6.1/§6.2、模块验收与消费者映射：2 项迁移操作与目标 `openapi.knowledge-v1-review.yaml` 一致；`resource_ids` 1–16 唯一、`query` 1–2000、`limit` 1–50 默认 10、`next_cursor` 固定 `null`、`updated_at` UTC RFC 3339、`document.digest` 与 `excerpt` 定位分工、锁版只取可信绑定、收费检索未验收关闭，均与归档逐字段结论及 K1–K8 送审条款一致。登记一处措辞观察项：§6.1 错误表 `400003` 条件栏未单列「确证不兼容组合」（行为段已明确），按 KN-G2 联签时同步，不改字段或线规。本文仍为评审稿：接口冻结、部署与真实联调不在本次复审范围。

## 6. 知识访问

企业知识宿主的 `knowledge-access` 模块按需启用。RAGFlow 提供检索候选，权威源负责权限及精确文档版本。本章是知识访问迁移评审契约，不是控制面 Schema 的运行依赖；BFF 转换受托认证并同构投影消费字段。旧 `knowledge_base_refs/top_k/language/filter/Hit/include_snippet` 不再是协议字段，不留旧草案别名。源端内部仍可用自己的检索结构。此批仅收敛本章两条操作。

### 类型与字段约定

`Citation` 是受管、可再次验权的精确版本引用；`CitationList` 是有限 Top-K 结果，`next_cursor` 固定 null。`id` 格式见字段表。权限与版本必须可证实，不返回索引伪造的标题或片段。受限知识不得以固定应用凭据替代要求的真实员工授权。

### 6.1 按可信上下文检索获准内容：`POST /internal/v1/knowledge/retrievals`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/knowledge/retrievals`
- 调用方：控制面 BFF（受托查询）、Harness 受管访问层、大树工作流可信节点。**语义：** 只读，无业务建单或幂等键。

**请求 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | Bearer 短期服务凭据 | 是／不可空 | 无 | 知识宿主受众、服务身份、环境与精确动作；实际受众值、动作映射与旧受众兼容待联签 |
| X-Request-ID | id（1–128，ASCII 字母、数字、_ . : -） | 否／不可空 | 可信入口生成 | 同一同步链路透传；重试为新请求号 |
| traceparent | W3C Trace Context 字符串 | 否／不可空 | 可信入口生成或接续 | 无效或不可信则重建，不作为授权 |
| tracestate | W3C Trace Context 字符串 | 否／不可空 | 无 | 仅可信父链保留 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 等效可信身份绑定时可省略 | 代员工或任务访问时必须有可验证的员工／任务委托；BFF 不传桌面令牌 |
| Content-Type | application/json | 是／不可空 | 无 | 请求编码 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Path | — | — | 无。 |
| — | Query | — | — | 无。 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_ids | Body | id[]，1–16，唯一 | 是／不可空 | 显式知识资源 ID，按可信锁定版本或未锁版交互的获准生效版本解析 dataset；默认值或来源：无 |
| query | Body | string 1–2000 | 是／不可空 | 检索文本；默认值或来源：无 |
| project_ref | Body | id（1–128，ASCII 字母、数字、_ . : -） | 否／不可空 | 项目引用；若传入须与可信范围匹配；默认值或来源：可信上下文 |
| limit | Body | integer 1–50 | 否／不可空 | 最多返回条数；默认值或来源：10 |

**响应约定**

**响应 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 可信入口 | 本次请求关联号 |
| Cache-Control | string | 是／不可空 | no-store | 不得缓存受限内容 |
| Content-Type | application/json | 有 JSON 时必填 | 无 | 响应格式 |
| WWW-Authenticate | Bearer challenge | 401 必填 | 无 | 认证挑战 |
| Retry-After | 非负整数秒 | 429/503 可选 | 无 | 重试等待 |

**响应正文：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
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
| --- | --- | --- | --- |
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
| 504 | `504001` | 等待上游超时 | 普通只读可换请求号重查；潜在收费出站未知先按原调用查证，不返回旧结果 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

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

**行为与补充说明**

**行为：** 先认证并校验资源发现与使用权限，将候选范围限制到源 ACL 允许的确切文档版本；

索引只产候选，返回前再核对每条权限、版本和摘要。

任一请求资源不存在或不可见则整次拒绝 404；

无命中文档且权威访问检查成功才返回空数组。

源 ACL 无法检查则整次失败，不降级使用索引或缓存。

**版本与复用：** 锁版运行按已验证的任务/节点绑定核对每个资源的预期版本，不能仅凭 `resource_ids` 解析最新版本；

交互未锁版才取当前生效版本。

版本不可用或不符按不可见处理，必要绑定权威故障按依赖失败处理。

资源可见且授权文档集合为空时直接返回空结果，不发起召回。

返回前个别片段失效则在原候选窗口内按序补位，最终应用 `limit`；

资源不可见整次拒绝。

同一请求直接展示 `CitationList` 不逐条调用 §6.2；

打开、后续注入或恢复时按原引用重新核验。

**检索配置（技术主方案 §4.1，目标约束）：** 本批保持下述请求字段不变。

服务端按获准资源版本解析检索方式、候选窗口、评分阈值、混合权重、可选重排及元数据筛选；

`limit` 是最终返回总数，不是向量召回候选数。

多知识库先限定源权限；

每个存在获准文档且可共同检索的数据集组只发一次原生 RAGFlow 检索，直接使用经验证的原生排序，仅跨兼容分组才合并排序，逐片段复核。

异构分值不得直接比较；

静态组合由配置/封存/发布方依据知识服务已验证的版本和环境能力预检；

对当前获准但确证不兼容的动态组合，沿用 400003，在发起检索前整次拒绝；

能力依赖无法核验为 503003，不返回部分结果；

任一必要权限或检索依赖失败不返回伪造空数组。

节点级配置覆盖及引用展示配置如需新增字段，须另作 Schema 增量评审，与资源版本和执行绑定共同冻结，不恢复历史字段别名。

**检索模型调用：** 纯索引查询不申请生成模型费用预占。

优先本地 Embedding/Rerank；

收费外部模型复用受管网关与计量契约，以真实工作负载和原员工/任务归因申请目标短期凭据。

检索接口不接收厂商密钥，不新增费用预算字段；

未具备对应模型类型的受管鉴权、计价上界、准入、可信用量和原调用查证能力时不开放收费路径。普通不涉及潜在收费出站的只读重试可使用新请求号；它不代表新出站权限。尚无出站意图时可在锁定范围内重新解析；已登记意图且不能证明未发送，或出站结果未知时，按原调用标识和输入摘要查证、结算，不换键重发。仅确证未发送且原协议允许续办时，才可重验权后用原输入续办；撤权后不得读受限结果、继续发送或发布。已提交步骤不重跑。实际受众、计价及恢复接口由网关、计量、Identity 和知识服务按具体模型联合确认。

**调用示例**

按 `openapi.knowledge-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/knowledge/retrievals HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "resource_ids": [
    "kb-01"
  ],
  "query": "整理部署手册"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": "cit-01",
        "document": {
          "id": "doc-01",
          "version_id": "ver-01",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "title": "部署手册",
        "excerpt": "检查目标环境",
        "source_ref": "source-01",
        "fragment_ref": "frag-01",
        "position": "第1节",
        "updated_at": "2026-12-19T12:00:00Z"
      }
    ],
    "next_cursor": null
  }
}
```

**补充示例**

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

### 6.2 重新验权读取引用：`GET /internal/v1/knowledge/citations/{citation_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/knowledge/citations/{citation_id}`
- 调用方：控制面 BFF（受托查询）、Harness 受管访问层、大树工作流可信节点。**语义：** 只读，无业务建单或幂等键。

**请求 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| Authorization | Bearer 短期服务凭据 | 是／不可空 | 无 | 知识宿主受众、服务身份、环境与精确动作；实际受众值、动作映射与旧受众兼容待联签 |
| X-Request-ID | id（1–128，ASCII 字母、数字、_ . : -） | 否／不可空 | 可信入口生成 | 同一同步链路透传；重试为新请求号 |
| traceparent | W3C Trace Context 字符串 | 否／不可空 | 可信入口生成或接续 | 无效或不可信则重建，不作为授权 |
| tracestate | W3C Trace Context 字符串 | 否／不可空 | 无 | 仅可信父链保留 |
| X-Task-Delegation | 短期签名委托字符串 | 条件必填／不可空 | 等效可信身份绑定时可省略 | 代员工或任务访问时必须有可验证的员工／任务委托；BFF 不传桌面令牌 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |
| — | Body | — | — | 不发送 Body。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| citation_id | Path | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 引用标识；默认值或来源：无 |

**响应约定**

**响应 Header**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
| X-Request-ID | id（1–128，ASCII 字母、数字、_ . : -） | 是／不可空 | 可信入口 | 本次请求关联号 |
| Cache-Control | string | 是／不可空 | no-store | 不得缓存受限内容 |
| Content-Type | application/json | 有 JSON 时必填 | 无 | 响应格式 |
| WWW-Authenticate | Bearer challenge | 401 必填 | 无 | 认证挑战 |
| Retry-After | 非负整数秒 | 429/503 可选 | 无 | 重试等待 |

**响应正文：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 默认值或来源 | 含义与约束 |
| --- | --- | --- | --- | --- |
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
| --- | --- | --- | --- |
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
| 504 | `504001` | 等待上游超时 | 普通只读可换请求号重查；潜在收费出站未知先按原调用查证，不返回旧结果 |

失败体：`code` 为表中编号，`message` 为安全文本，`data` 固定为 `null`。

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

**行为与补充说明**

**行为：** 按引用 ID 解析锁定文档版本、摘要和来源，每次重新检查资源使用权限、当前文档 ACL 及版本是否仍允许读取；

动作或所需委托不足按 `403001`；对象不可见或精确版本失效按 `404001`；权威不可用按 `503002/503003`，不返回旧摘录。

返回与检索同形的 `Citation`，不支持 `include_snippet`，不重新召回或以当前版本替换。`document.digest` 是文档版本摘要，不是片段内容摘要；`source_ref`、`fragment_ref` 仅用于定位，不授予权限。候选实际采用的正文与 `excerpt` 是否逐字节等同，以及它们如何成为成果的逐 slot 来源证据，尚待联合冻结。无法证明原版本或实际采用内容时，只剔除可独立分离的可选项，必需内容阻断。原文权限仍由源系统负责。

**调用示例**

按 `openapi.knowledge-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/knowledge/citations/cit-01 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "cit-01",
    "document": {
      "id": "doc-01",
      "version_id": "ver-01",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "title": "部署手册",
    "excerpt": "检查目标环境",
    "source_ref": "source-01",
    "fragment_ref": "frag-01",
    "position": "第1节",
    "updated_at": "2026-12-19T12:00:00Z"
  }
}
```

**补充示例**

**请求**：

```http
GET /internal/v1/knowledge/citations/cit-01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-k2
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

### 模块验收与待决事项

| 固定报文走查 | 预期协议结果 |
|---|---|
| 请求省略 limit；有权且命中 cit-01 | 200，按 10 条上限，返回完整 Citation 与 next_cursor=null；同一响应可直接交给控制面，不补造摘要。 |
| 空资源数组、17 个资源、重复 ID、query 超 2000、limit=51 | 400003，data=null；两侧一致拒绝，不静默缩减。 |
| 当前有权但无命中 | 200，items=[]、next_cursor=null；获准文档集合为空时 RAGFlow 调用为 0。 |
| 同组两库获准；一个片段返回前失效 | 只召回一次，按原窗口顺序补位；首次展示引用读回为 0。 |
| 动态组合确证不兼容／组合能力无法核实 | 分别为 400003／503003；不召回、不返回部分成功。 |
| 锁版请求只有自报资源 ID，或可信绑定版本已变 | 不使用当前版本顶替；未能证明绑定时阻断，具体缺绑定错误待联签。 |
| 检索成功后员工撤权，再读 cit-01 | 404001，不返回旧摘录。 |
| 源 ACL 不可用 | 503002，不以空列表或旧索引掩盖依赖故障。 |
| 技术 Trace 未采样 | 仍按请求号定位调用方、可信主体、授权判定、文档版本及结果；日志只记录允许的关联标识，不记查询原文、摘录或凭据。 |

以上为设计走查目标，不是实测服务结果。排障查询权限及留存期依公共约定仍待全平台统一。


## 消费者映射与收敛要求（原 §7）

**知识访问（P0）**：已收敛至 §6 的逐接口字段表及示例，两条消费者映射保留作核对，具体字段和行为以 §6 为唯一本文定义。控制面消费结构同构，不是治理契约的依赖。


| 原模块 | 控制面 operationId | 外部方法/路径（省略 /api/v2） | 私有目标（省略 /internal/v1） | 对照原设计 |
|---|---|---|---|---|
| 知识 | `retrieveKnowledge` | `POST /knowledge/retrievals` | `POST /knowledge/retrievals` | 原有语义，须收敛字段/门禁 |
| 知识 | `readCitation` | `GET /knowledge/citations/{citation_id}` | `GET /knowledge/citations/{citation_id}` | 原有语义，须收敛字段/门禁 |

## 机器可读详细契约与路由清单

目标宿主评审稿只覆盖下表两项迁移接口。线上公开协议不变，旧 Governance YAML 仅作为迁移对照，不是第二宿主注册依据；原厂商废止路由不迁入目标。路径均以 `/internal/v1` 为前缀。

| 目标评审 OpenAPI | 方法与路径 |
|---|---|
| [openapi.knowledge-v1-review.yaml](<../../../../../dashu-ai-services/knowledge/dashu-knowledge/openapi.knowledge-v1-review.yaml>) | `POST /knowledge/retrievals`<br/>`GET /knowledge/citations/{citation_id}` |

运维查证复用公共约定中的 `GET /internal/v1/diagnostic-links`，仅返回本域获准事实。
