# 大树资源目录模块 API 接口详细设计 V1.0（评审稿）

> **模块附件：** 本文保留原字段、报文和业务详细规则，作为 资源管理 服务的内部模块实现依据，不再列为独立物理服务。宿主组合、部署、接口目录以[主分册](<../../大树资源管理服务 API 接口详细设计-正式版-V1.0.md>)为准。

> 目标服务：`dashu-resource`。从原 V1.2 综合契约迁出；逻辑领域归属已定，接口冻结、部署及真实联调尚未完成。原节号保留，跨章引用按[公共约定与索引](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)定位。

**物理部署归属（收敛定案）：** 资源管理 `dashu-resource`。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

资源中心拥有企业资源 ID、元数据、版本及依赖；通过发布服务读取生效绑定/阻断，通过统一权限服务核验对象动作。不持有发布事实、审批状态、包字节或授权表。`/catalog` 仍是独立运行受众（不代理实际内容）。

**适用优先级：** 本文服务归属与文末收敛规则优先；原评审 OpenAPI 的可迁移通用字段、方法和路径用于收敛未完成的旧报文；新服务归属及废止分支以公共约定和本文为准。未收入 OpenAPI 的候选仍待冻结。公共 HTTP、错误、受众及迁移门禁见[公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)。

## 1. 资源目录

治理资源 ID、版本、归属、授权、发布及环境绑定保持原权威和原接口。资源/发布域内统一技术管理适配模块按类型准备 Nacos AI Registry 的 Skill 包/技术版本及适用 MCP、Agent 资源、私有制品库插件、Higress 路由和 Workflow Definition 引用；业务版本与技术版本通过稳定 ID、确切版本、摘要及读回证据关联，不复制技术内容、不新建商品、订阅或消费者模型。技术候选准备不得激活，批准后通过原发布计划及回执生效。运行目录与确切版本解析按当前授权返回受管访问引用，实际包下载、模型、MCP 调用由对应受管入口承担。锁定 Nacos 版本的直连、受控文件读取与下载契约须真实核验后补充下游接口，不改变现有公开路由或将未实现能力视作已接通。

治理层 `resource-catalog`。资源域持有逻辑资源、候选与封存版本；运行目录只聚合已生效且获准的版本。生效绑定以发布模块的记录为准，不把订阅或登记视为授权。

### 类型与字段约定

资源 REGISTERED/ARCHIVED 与版本 DRAFT/SEALED 分别由资源域拥有。登记只原子创建逻辑资源和初始 DRAFT；封存只锁内容与摘要；审批归审批域，生效绑定和阻断归发布域，授权归权限域。无直接从登记到生效的捷径。资源详情采用 `Resource` 投影；版本采用完整 `Version`（见 §1.4 等）。登记中来源在 `initial_manifest.origin_ref` 内，不使用旧 `spec`、`visibility`、顶层 `origin_ref`；`kind` 与详情分支一致。首期纳入九类资源，MODEL/AGENT/KNOWLEDGE_BASE 与其他类型均须在实际适配通过后开放，WORKER 不开放。清单的来源、内容、关联和类型分支以 §1.2 与版本清单结构为准；CODE 与 SERVICE 独立登记，测试/正式部署分别由发布域环境绑定维护。

资源身份 `(tenant,kind,key)` 唯一；重复登记同键同参重放，同键异参 409002，不同键撞稳定身份 409001，无自动合并。管理修订 `X-Governance-Revision` 只针对资源元数据；版本强 ETag、运行快照强 ETag 与管理修订是不同前置条件，不能互换。

发现、管理、消费分别鉴权。仅发现且可申请为 REQUESTABLE；仅发现不可申请为 NOT_AUTHORIZED；已具消费权但生命周期、阻断或兼容门禁未满足为 BLOCKED；当前授权且已生效、未阻断、兼容才 AVAILABLE，`available=true` 等价于 AVAILABLE。仅发现时敏感字段明确为 null、runtime_refs=[]、compatibility=UNKNOWN，只展示审核过的申请摘要。管理权限不自动生效或消费；不可发现且无独立读取/管理权不返回存在性。依赖源不可用不是业务拒绝：503002（身份/权限）或 503003/504001（其他必需源），不将故障变空列表或可用。

`GET /catalog` 是独立运行受众，不是 `/internal/v1/resources` 的别名；其完整快照与每次调用的授权/租约/额度门禁分离。相关契约独立保存在 `openapi.resource-catalog-v1-review.yaml`（9 个操作）和 `openapi.resource-versions-v1-review.yaml`（5 个操作）。控制面 `1.0.7-review` 仅为消费者投影核对，不是治理 OpenAPI 的跨文件依赖。

### 1.1 可见资源列表：`GET /internal/v1/resources`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Path | — | — | 无。 |
| — | Body | — | — | 不发送 Body。 |

**Query 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| kind | Query | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 否/不可空 | 资源类别 |
| status | Query | REGISTERED / ARCHIVED | 否/不可空 | 权威状态 |
| q | Query | string 1–256字符 | 否/不可空 | 获准展示字段的检索词 |
| project_ref | Query | string 1–128字符 | 否/不可空 | 项目引用；不得扩大授权 |
| environment_ref | Query | string 1–128字符 | 否/不可空 | 可信环境 |
| lane_key | Query | string 1–128字符 | 否/不可空 | 可信泳道 |
| available | Query | boolean | 否/不可空 | 是否当前获准且生效可用 |
| access_state | Query | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 否/不可空 | 发现/消费投影状态 |
| compatibility | Query | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 否/不可空 | 目标引擎兼容性 |
| runtime_ref | Query | string 1–128字符 | 否/不可空 | 按行为约束 |
| owner_ref | Query | string 1–128字符 | 否/不可空 | 获准负责人引用 |
| group_ref | Query | string 1–128字符 | 否/不可空 | 组织引用 |
| origin_ref | Query | string 1–128字符 | 否/不可空 | 权威来源引用 |
| cursor | Query | string 1–2048字符 | 否/不可空 | 不透明范围绑定游标 |
| limit | Query | integer 1–100 | 否/不可空 | 每页条数，默认50最大100 |

**响应约定**

**响应 Header：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| data.items[].active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的生效版本 |
| data.items[].access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.items[].compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.items[].runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |
| data.next_cursor | string 1–2048字符 / null | 是/可空 | 下一页游标，无下一页为null |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
| --- | --- | --- |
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

**行为与补充说明**

**行为：** BFF传可信服务身份及员工委托。

发现、管理、消费动作独立。

筛选kind和q只依据获准展示字段；

按owner/group/origin/status/runtime筛选必须先有相应管理权限，否则403001，不得利用筛选推断隐藏字段。

project_ref须获准，environment_ref仅能匹配可信环境，lane_key必须处于授权范围；

未给出时取唯一可信上下文，不能推导为通配。

available=true等价于AVAILABLE；

false为其余可见项。

排序按稳定资源ID升序，limit默认50、最大100；

游标绑定租户、主体、环境、项目、筛选及稳定候选水位，每页重新验权；

撤权条目不返回，游标错范围/过期400003。

授权源失败503002，发布/兼容事实无法取得503003或504001，不用空列表冒充正常。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/resources HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
        "id": "id_001",
        "kind": "MCP",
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

**补充示例**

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

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Path | — | — | 无。 |
| — | Query | — | — | 无。 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| kind | Body | MCP / SKILL / PLUGIN / CODE / SERVICE / WORKFLOW / MODEL / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| key | Body | string 1–128字符 | 是/不可空 | 租户及类型内稳定登记键 |
| name | Body | string 1–256字符 | 是/不可空 | 显示名称 |
| owner_ref | Body | string 1–128字符 | 是/不可空 | 获准负责人引用 |
| group_ref | Body | string 1–128字符 | 否/不可空 | 组织引用 |
| project_ref | Body | string 1–128字符 | 否/不可空 | 项目引用；不得扩大授权 |
| risk_level | Body | LOW / MEDIUM / HIGH | 是/不可空 | 治理风险等级 |
| initial_manifest | Body | ResourceManifest | 是/不可空 | 完整初始草稿清单 |
| initial_manifest.origin_ref | Body | string 1–128字符 | 是/不可空 | 权威来源引用 |
| initial_manifest.content_ref | Body | Ref | 是/不可空 | 锁定制品/内容引用 |
| initial_manifest.content_ref.id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.content_ref.version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.content_ref.digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.description | Body | string 1–4096字符 | 是/不可空 | 授权展示摘要或清单说明 |
| initial_manifest.relations | Body | Relation[] ≤100 | 是/不可空 | 锁定关联版本 |
| initial_manifest.relations[].resource_id | Body | string 1–128字符 | 是/不可空 | 资源ID |
| initial_manifest.relations[].version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.relations[].purpose | Body | string 1–256字符 | 是/不可空 | 关联用途 |
| initial_manifest.details | Body | ResourceDetails | 是/不可空 | kind匹配的严格分支 |
| initial_manifest.details.(MCPDetails).kind | Body | MCP | 是/不可空 | 资源类别 |
| initial_manifest.details.(MCPDetails).protocol_version | Body | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(MCPDetails).endpoint_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(MCPDetails).tool_keys | Body | string 1–128字符[] ≤100 | 是/不可空 | 精确授权工具键集合 |
| initial_manifest.details.(SkillDetails).kind | Body | SKILL | 是/不可空 | 资源类别 |
| initial_manifest.details.(SkillDetails).package_ref | Body | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(SkillDetails).package_ref.id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(SkillDetails).package_ref.version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(SkillDetails).package_ref.digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(SkillDetails).runtime_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(SkillDetails).dependency_refs | Body | Ref[] ≤100 | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| initial_manifest.details.(SkillDetails).dependency_refs[].id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(SkillDetails).dependency_refs[].version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(SkillDetails).dependency_refs[].digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(PluginDetails).kind | Body | PLUGIN | 是/不可空 | 资源类别 |
| initial_manifest.details.(PluginDetails).package_ref | Body | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(PluginDetails).package_ref.id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(PluginDetails).package_ref.version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(PluginDetails).package_ref.digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(PluginDetails).host_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(PluginDetails).interface_version | Body | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(PluginDetails).dependency_refs | Body | Ref[] ≤100 | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| initial_manifest.details.(PluginDetails).dependency_refs[].id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(PluginDetails).dependency_refs[].version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(PluginDetails).dependency_refs[].digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(CodeDetails).kind | Body | CODE | 是/不可空 | 资源类别 |
| initial_manifest.details.(CodeDetails).repository_id | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(CodeDetails).path | Body | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(CodeDetails).commit_sha | Body | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(CodeDetails).function_description | Body | string 1–4096字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(CodeDetails).review_binding_ref | Body | string 1–128字符 | 否/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ServiceDetails).kind | Body | SERVICE | 是/不可空 | 资源类别 |
| initial_manifest.details.(ServiceDetails).service_key | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ServiceDetails).function_description | Body | string 1–4096字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ServiceDetails).code_relations | Body | Relation[] ≤100 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ServiceDetails).code_relations[].resource_id | Body | string 1–128字符 | 是/不可空 | 资源ID |
| initial_manifest.details.(ServiceDetails).code_relations[].version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(ServiceDetails).code_relations[].purpose | Body | string 1–256字符 | 是/不可空 | 关联用途 |
| initial_manifest.details.(WorkflowDetails).kind | Body | WORKFLOW | 是/不可空 | 资源类别 |
| initial_manifest.details.(WorkflowDetails).definition_ref | Body | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(WorkflowDetails).definition_ref.id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(WorkflowDetails).definition_ref.version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(WorkflowDetails).definition_ref.digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(WorkflowDetails).input_schema_ref | Body | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(WorkflowDetails).input_schema_ref.id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(WorkflowDetails).input_schema_ref.version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(WorkflowDetails).input_schema_ref.digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(WorkflowDetails).approval_policy_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(WorkflowDetails).dependency_refs | Body | Ref[] ≤100 | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| initial_manifest.details.(WorkflowDetails).dependency_refs[].id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(WorkflowDetails).dependency_refs[].version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(WorkflowDetails).dependency_refs[].digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(ModelDetails).kind | Body | MODEL | 是/不可空 | 资源类别 |
| initial_manifest.details.(ModelDetails).logical_model_id | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ModelDetails).capabilities | Body | string 1–128字符[] ≤100 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ModelDetails).route_refs | Body | string 1–128字符[] ≤100 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ModelDetails).data_class | Body | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(ModelDetails).quota_policy_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).kind | Body | AGENT | 是/不可空 | 资源类别 |
| initial_manifest.details.(AgentDetails).entry_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).protocol | Body | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).io_schema_ref | Body | Ref | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).io_schema_ref.id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(AgentDetails).io_schema_ref.version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(AgentDetails).io_schema_ref.digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(AgentDetails).dependency_refs | Body | Ref[] ≤100 | 是/不可空 | 封存锁定的依赖闭包或清单依赖 |
| initial_manifest.details.(AgentDetails).dependency_refs[].id | Body | string 1–128字符 | 是/不可空 | 权威对象ID |
| initial_manifest.details.(AgentDetails).dependency_refs[].version_id | Body | string 1–128字符 | 是/不可空 | 确切版本ID |
| initial_manifest.details.(AgentDetails).dependency_refs[].digest | Body | string | 是/不可空 | 权威SHA-256摘要 |
| initial_manifest.details.(AgentDetails).permission_bound_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(AgentDetails).budget_policy_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).kind | Body | KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| initial_manifest.details.(KnowledgeDetails).source_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).dataset_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).environment_ref | Body | string 1–128字符 | 是/不可空 | 可信环境 |
| initial_manifest.details.(KnowledgeDetails).data_scope_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).data_class | Body | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| initial_manifest.details.(KnowledgeDetails).policy_ref | Body | string 1–128字符 | 是/不可空 | 受该字段类型及权威来源限制 |

**响应约定**

**响应 Header：HTTP 201**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Location | string | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| data.active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的生效版本 |
| data.access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
| --- | --- | --- |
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

**行为与补充说明**

**行为：** 仅受权登记者可代表获准owner/group/project登记。

kind与initial_manifest.details.kind一致；

首期九类登记目标，尚未接通的类型关闭时409001，WORKER或未知kind非法。

验证权威来源、内容摘要、关联双方版本、同租户ACL；

SERVICE仅关联独立CODE版本，独立测试/生产部署由发布绑定持有；

引用不授予权限。

按租户+kind+稳定key（大小写敏感，按ID约束. 不做静默大小写转换）唯一，资源REGISTERED、初始DRAFT及幂等回执/关联审计意图同一持久事务；

不得初建生效绑定。

201 Location指私有详情，不表示封存、审批、发布或消费授权。

不同键同身份冲突409001；

同键异参409002；

原键同输入重新验权后返回原201及原Location，若旧回执字段已失去读取权限则拒绝而不是泄露。

未知结果在已确认保留窗口内沿原键恢复，超期或未知期限人工查证。

**初稿直达（候选，待联合冻结）。** 登记事务已创建唯一初稿，原回执关联该版本 ID。仅在当前主体有权读取该版本且关联可证时，`201` 可附单个 `X-Initial-Version-ID` 响应头，值为原初稿 `version_id`（1–128 字符，匹配 `^[A-Za-z0-9_.:-]+$`）。重放按原关联，不取当前最新版本。未获版本读权或旧回执无关联时不披露该头；原回执本身不可见或授权未知仍按既有拒绝规则。不得回填猜测值。`Location` 仍指资源详情，正文不变，不返回初稿 ETag。BFF 只透传，未联签不启用。

仅登记不查版本。

续办有可信 ID 直读 §1.9；

无头按 §1.8 查询并确认选定版本，再读 §1.9。

列表排序、可见性裁剪及分页均不能证明本次初稿身份。

多值、非法或不一致的头，版本不属于该资源、已封存、无权或查证失败均停止草稿办理，不能回退到猜选。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| Idempotency-Key | string 16–128字符 | 是/不可空 | 按公共协议 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| Content-Type | application/json | 是/不可空 | JSON正文 |

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/resources HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "kind": "MCP",
  "key": "key_001",
  "name": "示例名称",
  "owner_ref": "owner_ref_001",
  "risk_level": "LOW",
  "initial_manifest": {
    "origin_ref": "origin_ref_001",
    "content_ref": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "description": "示例说明",
    "relations": [
      {
        "resource_id": "resource_001",
        "version_id": "version_001",
        "purpose": "示例名称"
      }
    ],
    "details": {
      "kind": "MCP",
      "protocol_version": "示例名称",
      "endpoint_ref": "endpoint_ref_001",
      "tool_keys": [
        "tool_keys_001"
      ]
    }
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "kind": "MCP",
    "key": "key_001",
    "name": "示例名称",
    "description": "示例说明",
    "owner_ref": "owner_ref_001",
    "group_ref": null,
    "project_ref": null,
    "origin_ref": "origin_ref_001",
    "risk_level": "LOW",
    "status": "REGISTERED",
    "allowed_actions": [
      "resource.read",
      "resource.edit"
    ],
    "active_version_id": null,
    "access_state": "NOT_AUTHORIZED",
    "compatibility": "UNKNOWN",
    "runtime_refs": []
  }
}
```

**补充示例**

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

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Body | — | — | 不发送 Body。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string 1–128字符 | 是/不可空 | 资源ID |

**Query 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| environment_ref | Query | string 1–128字符 | 否/不可空 | 可信环境 |
| lane_key | Query | string 1–128字符 | 否/不可空 | 可信泳道 |

**响应约定**

**响应 Header：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| X-Governance-Revision | string 1–128字符 | 条件/不可空 | 资源域治理修订；不是 HTTP ETag；详情仅在可编辑或移交时返回。 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| data.active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的生效版本 |
| data.access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
| --- | --- | --- |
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

**行为与补充说明**

**行为：** 不可发现且无独立管理/读取授权的资源统一404001；

可发现但无消费/管理权仅返回审核过的申请摘要；

key、owner_ref、group_ref、project_ref、origin_ref、risk_level、active_version_id为null，runtime_refs为空，compatibility=UNKNOWN，不返回治理修订。

管理者按字段权限读；

只有可编辑或移交时返回X-Governance-Revision。

该修订是局部治理前置条件，不表示整个聚合详情或版本的ETag。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/resources/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
X-Governance-Revision: ref_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "resource_id_001",
    "kind": "MCP",
    "key": "key_001",
    "name": "示例名称",
    "description": "示例说明",
    "owner_ref": "owner_ref_001",
    "group_ref": null,
    "project_ref": null,
    "origin_ref": "origin_ref_001",
    "risk_level": "LOW",
    "status": "REGISTERED",
    "allowed_actions": [
      "resource.read",
      "resource.edit"
    ],
    "active_version_id": null,
    "access_state": "NOT_AUTHORIZED",
    "compatibility": "UNKNOWN",
    "runtime_refs": []
  }
}
```

**补充示例**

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

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources/{resource_id}/versions`

**请求 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| Authorization | 治理 Bearer 短期服务凭据 | 是 | 否 | — | 治理专用受众，不接收桌面令牌 |
| Content-Type | application/json | 是 | 否 | — | 请求编码 |
| traceparent | string | 否 | 否 | — | 仅可信父链接续 |
| Idempotency-Key | string（16–128 字符） | 是 | 否 | — | 写操作原键；结果未知保留原键 |
| X-Request-ID | string（1–128 字符） | 否 | 否 | — | 本次请求关联号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工办理时须有签名委托或等效可信绑定 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string（1–128 字符） | 是 | 资源 ID；可空：否 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| base_version_id | Body | string（1–128 字符） | 否 | 同资源基线；省略不隐式继承；可空：否 |
| manifest | Body | ResourceManifest | 是 | 完整清单，字段详见「版本读回清单结构」；可空：否 |

**响应约定**

**响应 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128 字符） | 是 | 否 | — | 本次请求关联号 |
| Cache-Control | no-store | 是 | 否 | — | no-store |
| Location | string | 是 | 否 | — | 仅创建，指向 §1.9 私有同版本读取 |
| ETag | string | 是 | 否 | — | 原回执或当前版本的强 ETag |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| X-Operation-ID | ID | 写失败且已分配、授权可见时 | 否 | — | 原命令，仅查证，不进入失败体 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**响应正文：HTTP 201**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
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
| --- | --- | --- |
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

**行为与补充说明**

**直接调用方：** 控制面 BFF，携带可信委托执行管理命令，不直连数据库。

**行为：** 创建新的 DRAFT 版本。

manifest 是完整治理清单；

可选 base_version_id 只记录已核验的同资源基线，不隐式合并清单，也不接受跨资源基线。

201 只表示版本已持久创建，Location 指向 §1.9 同资源新版本。

幂等、审计及写入查证适用本章「资源版本写入公共约定」。

**调用示例**

按 `openapi.resource-versions-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/resources/resource_id_001/versions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json
Idempotency-Key: example-request-0001

{
  "manifest": {
    "origin_ref": "origin_ref_001",
    "content_ref": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "description": "示例说明",
    "relations": [
      {
        "resource_id": "resource_001",
        "version_id": "version_001",
        "purpose": "示例名称"
      }
    ],
    "details": {
      "kind": "MCP",
      "protocol_version": "示例名称",
      "endpoint_ref": "endpoint_ref_001",
      "tool_keys": [
        "tool_keys_001"
      ]
    }
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
ETag: "rev-1"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "version_id_001",
    "resource_id": "resource_id_001",
    "state": "DRAFT",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest": {
      "origin_ref": "origin_ref_001",
      "content_ref": {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      },
      "description": "示例说明",
      "relations": [
        {
          "resource_id": "resource_001",
          "version_id": "version_001",
          "purpose": "示例名称"
        }
      ],
      "details": {
        "kind": "MCP",
        "protocol_version": "示例名称",
        "endpoint_ref": "endpoint_ref_001",
        "tool_keys": [
          "tool_keys_001"
        ]
      }
    },
    "registration_approval_id": null
  }
}
```

**补充示例**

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

### 1.5 封存候选版本：`POST /internal/v1/resources/{resource_id}/versions/{version_id}/seal`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources/{resource_id}/versions/{version_id}/seal`

**请求 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| Authorization | 治理 Bearer 短期服务凭据 | 是 | 否 | — | 治理专用受众，不接收桌面令牌 |
| Content-Type | application/json | 是 | 否 | — | 请求编码 |
| traceparent | string | 否 | 否 | — | 仅可信父链接续 |
| Idempotency-Key | string（16–128 字符） | 是 | 否 | — | 写操作原键；结果未知保留原键 |
| If-Match | string | 是 | 否 | — | 读取 §1.9 返回的单个强 ETag；缺失 400002，弱标签、通配符或多个值 400003 |
| X-Request-ID | string（1–128 字符） | 否 | 否 | — | 本次请求关联号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工办理时须有签名委托或等效可信绑定 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string（1–128 字符） | 是 | 资源 ID；可空：否 |
| version_id | Path | string（1–128 字符） | 是 | 所属资源内的版本 ID；可空：否 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| reason | Body | string（1–4096 字符） | 是 | 封存事项说明，由审计按最小必要记录；可空：否 |

**响应约定**

**响应 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128 字符） | 是 | 否 | — | 本次请求关联号 |
| Cache-Control | no-store | 是 | 否 | — | no-store |
| ETag | string | 是 | 否 | — | 原回执或当前版本的强 ETag |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| X-Operation-ID | ID | 写失败且已分配、授权可见时 | 否 | — | 原命令，仅查证，不进入失败体 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**响应正文：HTTP 200**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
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
| --- | --- | --- |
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
| 412 | `412001` | 条件修订失配：If-Match 或等效编辑版本前置条件与权威当前修订不匹配 |
| 429 | `429002` | 请求频率超限 |
| 500 | `500001` | 服务内部异常 |
| 502 | `502001` | 上游响应不符合契约 |
| 503 | `503001` | 所需数据库确认不可用 |
| 503 | `503002` | 身份或权限依赖不可用 |
| 503 | `503003` | 必需依赖不可用 |
| 503 | `503004` | 服务容量耗尽 |
| 504 | `504001` | 等待上游超时 |

失败体 `data=null`。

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

{"code":412001,"message":"条件修订失配：If-Match 或等效编辑版本前置条件与权威当前修订不匹配","data":null}
```

**行为与补充说明**

**直接调用方：** 控制面 BFF，携带可信委托执行管理命令，不直连数据库。

**行为：** 仅 DRAFT 可封存；

reason 是操作说明。

资源域对当前草稿和权威事实计算摘要，不接收客户端 digest；

返回同一版本 ID 和 SEALED。

需要登记审批时引用可确认的独立审批事实，不得编造已通过；

所需前置事实无法确认时不得返回封存成功。

封存不修改发布绑定、不激活环境，也不等于审批通过。

幂等、审计及写入查证适用本章「资源版本写入公共约定」。

**登记审批分支。** 封存只锁定版本。策略不要求独立 `REGISTER` 时引用为 `null`，不建登记审批。要求时由资源域按原封存命令派生稳定审批请求，锁定资源、版本及摘要；确认可查引用后才返回成功，引用不代表批准。跨域提交未知时保留封存事实与原请求，按原键查证，不回滚已封存内容或重建申请。未获批准、失效或权威不可用时不进入发布预览；未具备独立办理契约的场景不开放。

**调用示例**

按 `openapi.resource-versions-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/resources/resource_id_001/versions/ref_001/seal HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"

{
  "reason": "示例说明"
}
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
    "id": "version_id_001",
    "resource_id": "resource_id_001",
    "state": "SEALED",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest": {
      "origin_ref": "origin_ref_001",
      "content_ref": {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      },
      "description": "示例说明",
      "relations": [
        {
          "resource_id": "resource_001",
          "version_id": "version_001",
          "purpose": "示例名称"
        }
      ],
      "details": {
        "kind": "MCP",
        "protocol_version": "示例名称",
        "endpoint_ref": "endpoint_ref_001",
        "tool_keys": [
          "tool_keys_001"
        ]
      }
    },
    "registration_approval_id": null
  }
}
```

**补充示例**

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

### 1.6 解析封存依赖：`GET /internal/v1/versions/{version_id}/dependencies`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/versions/{version_id}/dependencies`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |
| — | Body | — | — | 不发送 Body。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| version_id | Path | string 1–128字符 | 是/不可空 | 租户内唯一根版本标识 |

**响应约定**

**响应 Header：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| --- | --- | --- |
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

**行为与补充说明**

**行为：** version_id为租户内唯一版本标识，发布域或受管装配调用者须能读取根版本与全部锁定依赖。

只接受SEALED；

DRAFT返回409001。

返回去重、确定排序的传递依赖闭包，全为锁定的resource_id/version_id；

根digest来自封存版本，不以当前生效版本替换。

根或任一依赖不可见404001，已知无操作权限403001，权限源失败503002；

源不可验证或依赖不一致不得返回部分成功。

此接口不声明运行可用或授权。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 按公共协议 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/versions/version_id_001/dependencies HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "version_id": "version_id_001",
    "dependency_refs": [],
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

**补充示例**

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

**接口概要**

- 方法：`GET`
- 路径：`/catalog`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Path | — | — | 无。 |
| — | Body | — | — | 不发送 Body。 |

**Query 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| engine | Query | `HARNESS` / `WORKFLOW`；`DIFY` 仅旧实现兼容 | 是/不可空 | 受众与实际引擎一致；`DIFY` 保持独立范围，不回退或映射到 `WORKFLOW` |
| project_ref | Query | string 1–128字符 | 否/不可空 | 只能收窄可信项目范围 |

**兼容与负向语义：** 新消费者使用 `WORKFLOW`，是否移除 `DIFY` 由部署消费者盘点与流量证据决定。

非单个强 ETag 视为未命中，不返回 `304`。

对象级撤权返回 `200` 完整替换（可以为空），范围级拒绝返回对应 `401/403`，权威不可用返回适用 `503`；

错误不允许缓存复用。

调用方在身份变化、撤权或重验失败时不以旧快照进行新装配。

当前 handler 的轻量响应及测试夹具不证明本节完整投影、权威接线或真实消费者已通过。

**响应约定**

**响应 Header：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | private, no-cache, must-revalidate | 是/不可空 | 按行为约束 |
| ETag | string | 是/不可空 | 按行为约束 |
| Vary | Authorization, X-Task-Delegation | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| data.items[].(ModelCatalogItem).binding_generation | integer 0–9007199254740991 | 是/不可空 | 绑定的发布代次 |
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
| data.items[].(McpCatalogItem).binding_generation | integer 0–9007199254740991 | 是/不可空 | 绑定的发布代次 |
| data.items[].(McpCatalogItem).capability_ref | string 1–128字符 | 是/不可空 | 受管能力定位引用，非凭据 |
| data.items[].(McpCatalogItem).kind | MCP | 是/不可空 | 资源类别 |
| data.items[].(McpCatalogItem).tool_keys | string 1–128字符[] ≤100 | 是/不可空 | 当前连接及确切版本的可选工具键，不是调用凭据或下游授权 |
| data.items[].(OtherCatalogItem).resource_id | string 1–128字符 | 是/不可空 | 资源ID |
| data.items[].(OtherCatalogItem).version_id | string 1–128字符 | 是/不可空 | 确切版本ID |
| data.items[].(OtherCatalogItem).digest | string | 是/不可空 | 权威SHA-256摘要 |
| data.items[].(OtherCatalogItem).display_name | string 1–256字符 | 是/不可空 | 受该字段类型及权威来源限制 |
| data.items[].(OtherCatalogItem).binding_id | string 1–128字符 | 是/不可空 | 发布权威绑定 |
| data.items[].(OtherCatalogItem).binding_generation | integer 0–9007199254740991 | 是/不可空 | 绑定的发布代次 |
| data.items[].(OtherCatalogItem).capability_ref | string 1–128字符 | 是/不可空 | 受管能力定位引用，非凭据 |
| data.items[].(OtherCatalogItem).kind | SKILL / PLUGIN / SERVICE / WORKFLOW / AGENT / KNOWLEDGE_BASE | 是/不可空 | 资源类别 |
| data.items[].(OtherCatalogItem).tool_keys | string 1–128字符[] ≤0 | 是/不可空 | 精确授权工具键集合 |

HTTP 304：X-Request-ID、ETag、Cache-Control、Vary 均必填；无正文、无JSON信封。

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
| --- | --- | --- |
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

**行为与补充说明**

**确切绑定投影（目标增量，未冻结）：** 发布域按同一选路快照给出绑定引用、代次、资源版本／摘要及锁定的消费依赖；

目录组装遇并发变化重新读取，不能返回混合视图或基于旧快照返回 `304`。

任务受理时重新核验并锁定同一组引用，实际入口核对当前消费资格和阻断。

依赖可引用不等于可消费；

旧任务只按明确允许的旧代次继续，不能静默改投新版本。

此段不为当前兼容响应新增必填字段。

**行为：** 独立运行受众，拒绝管理/BFF令牌；

HARNESS 须受管设备及可信本人/任务绑定，WORKFLOW 须核验实际节点、运行和当前尝试，不接受自报个人身份。

环境取身份，project_ref只能收窄可信范围，泳道取唯一可信上下文；

无法确定则拒绝。

逐项核对REGISTERED、确切SEALED摘要、适用登记批准、发布域生效绑定/代次及全部必需目标实际核验、未阻断、引擎兼容、依赖和授权。

MCP只列获准tool_keys，空工具不列；

其他类型tool_keys=[]；

CODE不进入运行目录。

SERVICE/AGENT等仅有已生效的受管能力适配才列。

无直连地址、令牌、原生配置。

capability_ref是不可转让的定位引用而非能力凭据。

目录只是完整选择快照，不证明调用成功/预算充分；

装配锁确切版本/摘要，入口逐物理调用再验权、租约、生效版本/代次、阻断、参数与预占。

旧选择不得绕行或自动升级。

If-None-Match仅接受单个强ETag；

每次先重验可信身份、当前授权、绑定与阻断、引擎兼容、依赖和权限修订，取得一致快照后才比较；

匹配同一范围返回304无正文，否则200完整替换。

ETag绑定可信租户/主体/执行上下文/设备或应用/环境/项目/泳道/引擎、授权修订及每项绑定代次和规范化表示；

按resource_id/version_id/capability_ref及工具键排序；

变化期间有界复读，不能证明一致则503003；

源失败不得304、不得伪造200空表或使用旧目录新装配。

只允许同一受管会话私有缓存及每次重新验证；

切换身份/环境或撤权清除旧选择。

缓存的已运行会话不豁免入口重验。

快照过大按503004拒绝，不截断、不提供增量日志。

MODEL条目同时提供display_name、稳定logical_model_id、能力代码、可选执行模式及基础runtime_config_ref；

resource_id/version_id/digest仍指封存资源。

目录仅展示当前可消费项；

管理发现或申请权限不等于消费。

模型投影不可用不得把未确认模型列为可调用；

同范围重验且完整表示相同才304，字段及基础配置变更都影响ETag。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 独立运行受众 |
| traceparent | string | 否/不可空 | 按公共协议 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| If-None-Match | string | 否/不可空 | 同一可信范围的一个强ETag；不接受通配或列表 |

**调用示例**

原接口固定报文。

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

**补充示例**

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

**与控制面 V1.0.10-review 对接：** 资源中心 私有能力 `ResolveRuntimeConfig` 接收基础模型引用、确切 Skill/MCP/插件和工具选集、执行模式、引擎和项目；

从调用方凭据校验主体及环境/泳道，复核发布、权限和依赖，将生效版本、摘要、代次和工具范围固化，返回 `effective_runtime_config_ref`。

同资源不重复选择，禁止自动加工具、换版或扩大权限。

接口接入须由治理、任务、身份团队联调确认；

本文不增加桌面或身份域路由。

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

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/versions`

**请求 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| Authorization | 治理 Bearer | 是 | 否 | — | 治理短期服务凭据，不接收桌面令牌 |
| traceparent | string | 否 | 否 | — | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string | 否 | 否 | — | 可信同步请求号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工访问须有可验证委托或等效身份绑定 |

**请求参数**

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string 1–128 | 是 | 资源 ID；可空：否 |

**Query 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| state | Query | DRAFT / SEALED | 否 | 版本状态，不表示发布已生效；可空：否 |
| cursor | Query | string 1–2048 | 否 | 由前页返回；可空：否 |
| limit | Query | integer 1–100 | 否 | 单页上限；可空：否；默认值：50 |

**Body 参数**

不发送。

**响应约定**

**响应 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| X-Request-ID | string 1–128 | 是 | 否 | — | 本次同步请求号 |
| Cache-Control | no-store | 是 | 否 | — | 禁止缓存 |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**响应正文：HTTP 200**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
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
| --- | --- | --- |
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

**行为与补充说明**

**直接调用方：** 控制面 BFF，通过可信员工身份访问治理管理接口。

**行为与查证：** 按当前管理读取权限重新验权。

按创建顺序倒序，以版本 ID 为稳定决胜键。

游标绑定主体、租户、环境、资源、state、有效 limit 和首屏水位；

已获准时篡改、跨条件使用返回 400003。

只有获准而无命中才返回空列表。

不使用幂等键；

失败用新请求号重查。

未采样也应能按请求号查对象、授权结论和结果；

不记录清单正文、游标原值或凭据。

**调用示例**

按 `openapi.resource-versions-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/resources/ref_001/versions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
        "id": "id_001",
        "resource_id": "resource_001",
        "state": "DRAFT",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "manifest": {
          "origin_ref": "origin_ref_001",
          "content_ref": {
            "id": "id_001",
            "version_id": "version_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "description": "示例说明",
          "relations": [
            {
              "resource_id": "resource_001",
              "version_id": "version_001",
              "purpose": "示例名称"
            }
          ],
          "details": {
            "kind": "MCP",
            "protocol_version": "示例名称",
            "endpoint_ref": "endpoint_ref_001",
            "tool_keys": [
              "tool_keys_001"
            ]
          }
        },
        "registration_approval_id": null
      }
    ],
    "next_cursor": null
  }
}
```

**补充示例**

**请求**

```http
GET /internal/v1/resources/resource_001/versions?state=DRAFT&limit=50 HTTP/1.1
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-rv1
```

### 1.9 资源版本详情：`GET /internal/v1/resources/{resource_id}/versions/{version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/versions/{version_id}`

**请求 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| Authorization | 治理 Bearer | 是 | 否 | — | 治理短期服务凭据，不接收桌面令牌 |
| traceparent | string | 否 | 否 | — | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string | 否 | 否 | — | 可信同步请求号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工访问须有可验证委托或等效身份绑定 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string 1–128 | 是 | 资源 ID；可空：否 |
| version_id | Path | string 1–128 | 是 | 精确版本 ID；可空：否 |

**Body 参数**

不发送。

**响应约定**

**响应 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| X-Request-ID | string 1–128 | 是 | 否 | — | 本次同步请求号 |
| Cache-Control | no-store | 是 | 否 | — | 禁止缓存 |
| ETag | string | 是 | 否 | — | 强校验值，供后续写入使用 |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**响应正文：HTTP 200**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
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
| --- | --- | --- |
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

**行为与补充说明**

**直接调用方：** 控制面 BFF，通过可信员工身份访问治理管理接口。

**行为与查证：** 按资源与版本组合查找并重新验权，不可披露使用 404001；

仅允许探知版本存在性时使用 404002。

详情返回强 ETag，不支持 304。

不使用幂等键；

失败用新请求号重查。

未采样也应能按请求号查对象、授权结论和结果；

不记录清单正文、游标原值或凭据。

**调用示例**

按 `openapi.resource-versions-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/resources/resource_001/versions/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
    "id": "version_id_001",
    "resource_id": "resource_001",
    "state": "DRAFT",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest": {
      "origin_ref": "origin_ref_001",
      "content_ref": {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      },
      "description": "示例说明",
      "relations": [
        {
          "resource_id": "resource_001",
          "version_id": "version_001",
          "purpose": "示例名称"
        }
      ],
      "details": {
        "kind": "MCP",
        "protocol_version": "示例名称",
        "endpoint_ref": "endpoint_ref_001",
        "tool_keys": [
          "tool_keys_001"
        ]
      }
    },
    "registration_approval_id": null
  }
}
```

**补充示例**

**请求**

```http
GET /internal/v1/resources/resource_001/versions/version_id_001 HTTP/1.1
Authorization: Bearer <service-token>
X-Task-Delegation: <delegation>
X-Request-ID: req-rv2
```

### 1.10 编辑候选版本：`PATCH /internal/v1/resources/{resource_id}/versions/{version_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/resources/{resource_id}/versions/{version_id}`

**请求 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| Authorization | 治理 Bearer 短期服务凭据 | 是 | 否 | — | 治理专用受众，不接收桌面令牌 |
| Content-Type | application/json | 是 | 否 | — | 请求编码 |
| traceparent | string | 否 | 否 | — | 仅可信父链接续 |
| Idempotency-Key | string（16–128 字符） | 是 | 否 | — | 写操作原键；结果未知保留原键 |
| If-Match | string | 是 | 否 | — | 读取 §1.9 返回的单个强 ETag；缺失 400002，弱标签、通配符或多个值 400003 |
| X-Request-ID | string（1–128 字符） | 否 | 否 | — | 本次请求关联号 |
| tracestate | string | 否 | 否 | — | 仅随可信父链保留 |
| X-Task-Delegation | string | 条件必填 | 否 | — | 代员工办理时须有签名委托或等效可信绑定 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string（1–128 字符） | 是 | 资源 ID；可空：否 |
| version_id | Path | string（1–128 字符） | 是 | 所属资源内的版本 ID；可空：否 |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| manifest | Body | ResourceManifest | 是 | 完整清单，字段详见「版本读回清单结构」；可空：否 |

**响应约定**

**响应 Header**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
| X-Request-ID | string（1–128 字符） | 是 | 否 | — | 本次请求关联号 |
| Cache-Control | no-store | 是 | 否 | — | no-store |
| ETag | string | 是 | 否 | — | 原回执或当前版本的强 ETag |
| Content-Type | application/json | 是 | 否 | — | JSON 响应 |
| X-Operation-ID | ID | 写失败且已分配、授权可见时 | 否 | — | 原命令，仅查证，不进入失败体 |
| WWW-Authenticate | Bearer challenge | 401 时是 | 否 | — | 认证挑战 |
| Retry-After | 非负整数秒 | 否 | 否 | — | 429/503 可返回 |

**响应正文：HTTP 200**

| 字段 | 类型与约束 | 必填 | 可空 | 默认值 | 含义 |
| --- | --- | --- | --- | --- | --- |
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
| --- | --- | --- |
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
| 412 | `412001` | 条件修订失配：If-Match 或等效编辑版本前置条件与权威当前修订不匹配 |
| 429 | `429002` | 请求频率超限 |
| 500 | `500001` | 服务内部异常 |
| 502 | `502001` | 上游响应不符合契约 |
| 503 | `503001` | 所需数据库确认不可用 |
| 503 | `503002` | 身份或权限依赖不可用 |
| 503 | `503003` | 必需依赖不可用 |
| 503 | `503004` | 服务容量耗尽 |
| 504 | `504001` | 等待上游超时 |

失败体 `data=null`。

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

{"code":412001,"message":"条件修订失配：If-Match 或等效编辑版本前置条件与权威当前修订不匹配","data":null}
```

**行为与补充说明**

**直接调用方：** 控制面 BFF，携带可信委托执行管理命令，不直连数据库。

**行为：** 仅 DRAFT 可用完整 manifest 替换，不是字段合并；

原子校验来源、内容引用和关联。

返回同一版本 ID、DRAFT 状态和当前强 ETag。

首次命令头有效但修订不匹配返回 412001；

修订匹配而版本已封存返回 409001。

幂等、审计及写入查证适用本章「资源版本写入公共约定」。

**调用示例**

按 `openapi.resource-versions-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PATCH /internal/v1/resources/resource_id_001/versions/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"

{
  "manifest": {
    "origin_ref": "origin_ref_001",
    "content_ref": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "description": "示例说明",
    "relations": [
      {
        "resource_id": "resource_001",
        "version_id": "version_001",
        "purpose": "示例名称"
      }
    ],
    "details": {
      "kind": "MCP",
      "protocol_version": "示例名称",
      "endpoint_ref": "endpoint_ref_001",
      "tool_keys": [
        "tool_keys_001"
      ]
    }
  }
}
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
    "id": "version_id_001",
    "resource_id": "resource_id_001",
    "state": "DRAFT",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest": {
      "origin_ref": "origin_ref_001",
      "content_ref": {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      },
      "description": "示例说明",
      "relations": [
        {
          "resource_id": "resource_001",
          "version_id": "version_001",
          "purpose": "示例名称"
        }
      ],
      "details": {
        "kind": "MCP",
        "protocol_version": "示例名称",
        "endpoint_ref": "endpoint_ref_001",
        "tool_keys": [
          "tool_keys_001"
        ]
      }
    },
    "registration_approval_id": null
  }
}
```

**补充示例**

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

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/resources/{resource_id}`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string 1–128字符 | 是/不可空 | 资源ID |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| name | Body | string 1–256字符 | 否/不可空 | 显示名称 |
| risk_level | Body | LOW / MEDIUM / HIGH | 否/不可空 | 治理风险等级 |

**响应约定**

**响应 Header：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| X-Governance-Revision | string 1–128字符 | 是/不可空 | 资源域治理修订；不是 HTTP ETag；详情仅在可编辑或移交时返回。 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| data.active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的生效版本 |
| data.access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 当前业务状态或确认输入不允许操作 |
| 409 | 409002 | 同一幂等键对应的请求内容不一致 |
| 412 | 412001 | 条件修订失配：If-Match 或等效编辑版本前置条件与权威当前修订不匹配 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库确认不可用 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**行为与补充说明**

**行为：** 只接受非空PATCH name/risk_level，拒绝owner、key、kind、origin、状态和环境绑定写入。

首次在权威资源事务中原子比较If-Governance-Revision；

旧修订412001，匹配但状态冲突409001。

改风险触发旧批准/权限重新核查；

权限与发布入口在复核完成前不新增有效授权。

命令重放先重新鉴权，再查原键回执，不以新修订拒绝已完成的同参重放；

变更修订或请求内容算异参409002。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| Idempotency-Key | string 16–128字符 | 是/不可空 | 按公共协议 |
| If-Governance-Revision | string 1–128字符 | 是/不可空 | 与资源域当前修订原子比较；缺失400002，不匹配412001 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| Content-Type | application/json | 是/不可空 | JSON正文 |

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PATCH /internal/v1/resources/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Governance-Revision: If_Governance_Revision_demo_001
Content-Type: application/json

{
  "name": "新示例名称"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
X-Governance-Revision: ref_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "resource_id_001",
    "kind": "MCP",
    "key": "key_001",
    "name": "新示例名称",
    "description": "示例说明",
    "owner_ref": "owner_ref_001",
    "group_ref": null,
    "project_ref": null,
    "origin_ref": "origin_ref_001",
    "risk_level": "LOW",
    "status": "REGISTERED",
    "allowed_actions": [
      "resource.read",
      "resource.edit"
    ],
    "active_version_id": null,
    "access_state": "NOT_AUTHORIZED",
    "compatibility": "UNKNOWN",
    "runtime_refs": []
  }
}
```

**补充示例**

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

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/relations`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Body | — | — | 不发送 Body。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string 1–128字符 | 是/不可空 | 资源ID |

**Query 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| version_id | Query | string 1–128字符 | 否/不可空 | 确切版本ID |
| cursor | Query | string 1–2048字符 | 否/不可空 | 不透明范围绑定游标 |
| limit | Query | integer 1–100 | 否/不可空 | 每页条数，默认50最大100 |

**响应约定**

**响应 Header：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| --- | --- | --- |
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

**行为与补充说明**

**行为：** 本端及相关端资源/版本均须可读；

隐匿其他端点，不泄露条数、名称或ID。

version_id限定本端版本，缺省按所有授权版本查；

无权或不存在的指定版本统一404001。

方向相对本端，OUTBOUND为本端引用对端，INBOUND为对端引用本端；

不得用依赖关系自动授予权限。

按(direction,local_version_id,resource_id,version_id,purpose)稳定排序并按共同游标规则分页。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/resources/ref_001/relations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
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
        "direction": "OUTBOUND",
        "local_version_id": "local_version_001",
        "resource_id": "resource_001",
        "version_id": "version_001",
        "purpose": "示例名称"
      }
    ],
    "next_cursor": null
  }
}
```

**补充示例**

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

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources/{resource_id}/transfers`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string 1–128字符 | 是/不可空 | 资源ID |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| new_owner_ref | Body | string 1–128字符 | 是/不可空 | 拟接收负责人 |
| reason | Body | string 1–4096字符 | 是/不可空 | 操作原因 |

**响应约定**

**响应 Header：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 当前业务状态或确认输入不允许操作 |
| 409 | 409002 | 同一幂等键对应的请求内容不一致 |
| 412 | 412001 | 条件修订失配：If-Match 或等效编辑版本前置条件与权威当前修订不匹配 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库确认不可用 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**行为与补充说明**

**行为：** 资源移交申请不改变归属；

校验当前转出权限、新负责人可接收、当前治理修订与归属。

审批输入由资源域规范化并锁定租户、资源、旧/新负责人、基线修订和理由。

只有确认审批域持久建立原审批后返回200 Approval；

BFF在其自身/approvals读取路径使用201 Location。

审批域失败或结果未知沿原命令和确定性申请键核对，不再创建第二份申请。

审批域具体创建/消费契约仍须独立收敛。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| Idempotency-Key | string 16–128字符 | 是/不可空 | 按公共协议 |
| If-Governance-Revision | string 1–128字符 | 是/不可空 | 与资源域当前修订原子比较；缺失400002，不匹配412001 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| Content-Type | application/json | 是/不可空 | JSON正文 |

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/resources/ref_001/transfers HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Governance-Revision: If_Governance_Revision_demo_001
Content-Type: application/json

{
  "new_owner_ref": "new_owner_ref_001",
  "reason": "示例说明"
}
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
    "id": "approval_001",
    "object_id": "resource_id_001",
    "object_version": "gov_rev_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "action": "resource.transfer",
    "status": "PENDING",
    "expires_at": "2026-12-19T12:00:00Z",
    "allowed_actions": [
      "approval.read"
    ]
  }
}
```

**补充示例**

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

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources/{resource_id}/transfer-fulfillments`

**请求 Header**

本节未单列请求头；公共鉴权与传输约定仍按原协议执行。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | Query | — | — | 无。 |

**Path 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| resource_id | Path | string 1–128字符 | 是/不可空 | 资源ID |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| approval_id | Body | string 1–128字符 | 是/不可空 | 原审批ID |
| input_digest | Body | string | 是/不可空 | 审批锁定输入摘要 |

**响应约定**

**响应 Header：HTTP 200**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| X-Request-ID | string 1–128字符 | 是/不可空 | 响应请求追踪号 |
| Cache-Control | no-store | 是/不可空 | 按行为约束 |
| X-Governance-Revision | string 1–128字符 | 是/不可空 | 资源域治理修订；不是 HTTP ETag；详情仅在可编辑或移交时返回。 |
| Content-Type | application/json | 是/不可空 | 有JSON正文 |

**响应正文**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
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
| data.active_version_id | string 1–128字符 / null | 是/可空 | 当前环境泳道已核验且可披露的生效版本 |
| data.access_state | AVAILABLE / REQUESTABLE / BLOCKED / NOT_AUTHORIZED | 是/不可空 | 发现/消费投影状态 |
| data.compatibility | COMPATIBLE / ADAPTER_REQUIRED / INCOMPATIBLE / UNKNOWN | 是/不可空 | 目标引擎兼容性 |
| data.runtime_refs | string 1–128字符[] ≤100 | 是/不可空 | 可披露受管能力引用 |

**错误响应**（失败 data=null；按 HTTP、数字码升序）

| HTTP | 数字码 | 条件 |
| --- | --- | --- |
| 400 | 400001 | 请求结构不合法 |
| 400 | 400002 | 缺必填参数或请求头 |
| 400 | 400003 | 参数值不合法 |
| 401 | 401001 | 凭据缺失或无效 |
| 401 | 401002 | 凭据已确认过期 |
| 403 | 403001 | 对象或动作权限不足 |
| 404 | 404001 | 对象不存在或不可见 |
| 409 | 409001 | 当前业务状态或确认输入不允许操作 |
| 409 | 409002 | 同一幂等键对应的请求内容不一致 |
| 412 | 412001 | 条件修订失配：If-Match 或等效编辑版本前置条件与权威当前修订不匹配 |
| 429 | 429002 | 请求频率超限 |
| 500 | 500001 | 服务内部异常 |
| 502 | 502001 | 上游响应不符合契约 |
| 503 | 503001 | 所需数据库确认不可用 |
| 503 | 503002 | 身份或权限依赖不可用 |
| 503 | 503003 | 必需依赖不可用 |
| 503 | 503004 | 服务容量耗尽 |
| 504 | 504001 | 等待上游超时 |

**行为与补充说明**

**行为：** 仅经批准的资源移交才办理；

资源域读取审批权威内容，比对审批ID、摘要、原基线及当前具名授权，原子校验修订，先持久登记消费意图，用同一业务消费ID核对批准消费；

不因HTTP键变化再次消费。

确认消费并完成原子归属更新与审计后才返回200及新修订。

旧权限/批准按新归属修订复核，权威入口在切换未确认期间拒绝受影响的新操作。

未知保持原操作待核对；

审批消费与权限域切换真实契约另待冻结。

**调用方与请求头**

| 字段 | 类型与格式 | 必填／可空 | 含义与约束 |
| --- | --- | --- | --- |
| Authorization | Bearer 短期凭据 | 是/不可空 | 私有治理受众 |
| traceparent | string | 否/不可空 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| Idempotency-Key | string 16–128字符 | 是/不可空 | 按公共协议 |
| If-Governance-Revision | string 1–128字符 | 是/不可空 | 与资源域当前修订原子比较；缺失400002，不匹配412001 |
| X-Request-ID | string 1–128字符 | 否/不可空 | 可信同步请求号 |
| tracestate | string | 否/不可空 | 仅随可信父链保留 |
| X-Task-Delegation | string | 否/不可空 | 代员工办理时须有签名委托或等效可信绑定 |
| Content-Type | application/json | 是/不可空 | JSON正文 |

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/resources/ref_001/transfer-fulfillments HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Governance-Revision: If_Governance_Revision_demo_001
Content-Type: application/json

{
  "approval_id": "approval_001",
  "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: no-store
X-Governance-Revision: ref_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "resource_id_001",
    "kind": "MCP",
    "key": "key_001",
    "name": "示例名称",
    "description": "示例说明",
    "owner_ref": "new_owner_ref_001",
    "group_ref": null,
    "project_ref": null,
    "origin_ref": "origin_ref_001",
    "risk_level": "LOW",
    "status": "REGISTERED",
    "allowed_actions": [
      "resource.read",
      "resource.edit"
    ],
    "active_version_id": null,
    "access_state": "NOT_AUTHORIZED",
    "compatibility": "UNKNOWN",
    "runtime_refs": []
  }
}
```

**补充示例**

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
| 登记到生效 | 201 REGISTERED/DRAFT 可结束；续办有 ID 直读详情，无 ID 先选再读。按强 ETag 封存 → 适用登记审批 → 预览、发布审批、人工触发 → 目标、候选与普通入口确认。新增或编辑完整回执可直接核对，不跳过强 ETag。 |
| 刷新运行目录 | 同范围重新验权、绑定代次与权限修订一致才 304；授权变化、阻断或生效版本变化时 200 新全量或拒绝；权限故障 503002；其他事实源失败 503/504，不返回旧快照。 |
| 工具入口 | 目录仅允许选择；锁确切版本、摘要、工具键，入口逐次核查授权、执行身份、租约/纪元、发布代次、阻断及预占；任何旧目录或旧引用均不绕过。 |
| 负责人移交与风险变化 | 比较治理修订；旧批准/授权重新核查；消费回执未知按原ID查证。审批与权限权威接口另待独立冻结，不能宣称已真实闭环。 |

以上仅固定报文和设计走查；实际并发、缓存、安全撤权、外部源及审批消费未联调，实际部署、持久化、保留窗口和SLA仍属后续验收。


## 消费者映射与收敛要求（原 §7）

**资源目录（P0）**：本轮以第 1 章 14 个逐接口和两份独立 OpenAPI 为唯一本文定义；原消费者映射保留作为追溯，含移交、关系和治理修订。登记输入与控制面 `createResource` 同构，由资源域验证稳定身份、归属、引用及完整初始清单后原子创建 REGISTERED 与 DRAFT。发现脱敏、管理修订及使用授权相互独立，运行目录使用独立受众、当前绑定的发布代次/权限修订及全量快照 ETag，304 无正文且重验权。移交内部申请受理返回 200 Approval；BFF 仅在确认审批域已持久创建且对外审批路径可读时返回 201 Location。审批、权限域真实接口约定及消费/切换读回仍待独立收敛。


| 原模块 | 控制面 operationId | 外部方法/路径（省略 /api/v2） | 私有目标（省略 /internal/v1） | 对照原设计 |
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

## 机器可读详细契约与路由清单

现阶段复用迁移前工程中的相应完整 OpenAPI（请求/响应 Schema、头、错误与固定示例）；按下表拆迁服务入口，未改变线上协议。路径均以 `/internal/v1` 为前缀，原厂商废止路由不迁入目标。

| 评审 OpenAPI 文件（旧工程路径） | 方法与路径 |
|---|---|
| [openapi.resource-catalog-v1-review.yaml](<../../../../../dashu-ai-services/resource/dashu-resource/openapi.resource-catalog-v1-review.yaml>) | `GET /resources`<br/>`POST /resources`<br/>`GET /resources/{resource_id}`<br/>`PATCH /resources/{resource_id}`<br/>`POST /resources/{resource_id}/transfers`<br/>`POST /resources/{resource_id}/transfer-fulfillments`<br/>`GET /resources/{resource_id}/relations`<br/>`GET /versions/{version_id}/dependencies`<br/>`GET /catalog` |
| [openapi.resource-versions-v1-review.yaml](<../../../../../dashu-ai-services/governance/dashu-governance/openapi.resource-versions-v1-review.yaml>) | `GET /resources/{resource_id}/versions`<br/>`POST /resources/{resource_id}/versions`<br/>`GET /resources/{resource_id}/versions/{version_id}`<br/>`PATCH /resources/{resource_id}/versions/{version_id}`<br/>`POST /resources/{resource_id}/versions/{version_id}/seal` |

运维查证复用公共约定中的 `GET /internal/v1/diagnostic-links`，仅返回本域获准事实。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /catalog`

**接口概要**

- 方法：`GET`
- 路径：`/catalog`
- 原文归属：机器可读详细契约与路由清单
- 权威机器契约：`openapi.resource-catalog-v1-review.yaml`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`runtimeBearer`。 |
| `traceparent` | string | 否 | — |
| `X-Request-ID` | string | 否 | 可信同步请求号 |
| `tracestate` | string | 否 | 仅随可信父链保留 |
| `X-Task-Delegation` | string | 否 | 代员工办理时须有签名委托或等效可信绑定 |
| `If-None-Match` | string | 否 | 同一可信范围的单个强 ETag；弱标签、通配或列表不命中，返回当前完整快照 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `engine` | Query | `HARNESS` / `WORKFLOW` / `DIFY` | 是 | 与运行受众相符；WORKFLOW 核验实际节点、运行及当前尝试；DIFY 仅保留独立旧兼容范围，不与 WORKFLOW 互相回退或复用 ETag |
| `project_ref` | Query | string | 否 | 只能收窄可信项目范围 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.resource-catalog-v1-review.yaml`；原分册的阶段和分支约束仍适用。
- 运行目录入口按主分册 §1/§2 不加 `/internal/v1` 前缀，使用独立运行受众；每次先重验身份、授权、依赖、绑定及阻断，再比较同一范围的单个强 `If-None-Match`。单项资源撤回以 `200` 返回去除该项的完整新快照，目录权限撤回则失败关闭，均不用 `304` 保留含已撤项的旧列表。
- `Cache-Control: private, no-cache, must-revalidate`、`Vary` 与 `304` 无正文是该入口对公共 `Cache-Control: no-store` 的登记例外，不外推到 `/internal/v1`；`DIFY` 仅旧实现兼容，不与 `WORKFLOW` 互为别名或共享 ETag；`tool_keys` 是锁定范围，不是执行拦截。

**调用示例**

按 `openapi.resource-catalog-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /catalog?engine=HARNESS HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: ref_001
Cache-Control: private, no-cache, must-revalidate
Vary: Authorization, X-Task-Delegation
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "engine": "HARNESS",
    "environment_ref": "test",
    "lane_key": "main",
    "project_ref": "project_001",
    "policy_revision": "policy_001",
    "items": [
      {
        "resource_id": "res_model",
        "version_id": "model_v3",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
        "kind": "MODEL",
        "display_name": "企业通用模型",
        "binding_id": "binding_model",
        "binding_generation": 2,
        "capability_ref": "cap_model",
        "tool_keys": [],
        "logical_model_id": "logical_model_001",
        "capabilities": [
          "CHAT",
          "TOOL_CALLING"
        ],
        "execution_modes": [
          "LOCAL",
          "BACKGROUND"
        ],
        "runtime_config_ref": {
          "id": "runtime_config_001",
          "version_id": "runtime_config_v1",
          "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        }
      },
      {
        "resource_id": "res_orders",
        "version_id": "ver_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "kind": "MCP",
        "display_name": "订单查询",
        "binding_id": "binding_001",
        "binding_generation": 1,
        "capability_ref": "cap_orders",
        "tool_keys": [
          "orders.read"
        ]
      }
    ]
  }
}
```
