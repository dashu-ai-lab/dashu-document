# 大树 Workflow Definition API 接口详细设计-正式版-V1.0

> **领域服务拆分口径（优先适用）：** 目标不再部署综合 Governance 服务。按总体方案 §2 收敛为十二个核心部署单元：任务中心含计划调度，资源管理含资源、发布和评测，企业集成含办公与通知，企业知识含知识访问与上下文，研发协作含项目（代码索引能力本期延期，集中索引服务/模块与协调仅保留目标宿主归属，见总体方案 §13.3.3 与接口评审状态清单，`startIndexRun` 仅作兼容记录、不注册不调用）；控制面直连宿主，领域权威及 API 保持独立。设计态对象判权归统一权限，权限、审批、审计优先复用企业权威。原工程、代码符号、配置和实测记录均属于迁移前基线，实际宿主装配接线与身份受众切换尚未实施。详见总体方案 §2、§6 及分服务 API。

**2026-12-26｜正式版 V1.0（设计已定稿）｜内部 HTTP v1｜所有者：Workflow Definition**

2026-12-25 通过设计评审；2026-12-26 将复审后的 Workflow Definition API 协议确认为正式版 V1.0，作为实现、跨域联签与联调基线。§2A 保留早期 W3 迁移对照，§2B 为当前定版增量。此次定版不改变既有 W1/W3 线规、其他服务的契约状态或首期范围，不代表目标 OpenAPI 已完成联签、新增能力已接线、联调已通过或生产已放行。

以[总体技术方案 V3.5 图 2A、2B](<../../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>)和[工作流定义服务技术方案 §2A–§7](<../../01-现行技术方案/大树工作流定义服务技术方案-正式版-V1.0.md>)为设计依据，结合[工作流引擎方案 §4、§7](<../../01-现行技术方案/大树工作流引擎技术方案-正式版-V1.0.md>)、[接口与事件设计规范](<../../02-约束与规范/03 - 接口与事件设计规范 V1.3.md>)和[统一错误码](<../../02-约束与规范/05 - 平台统一错误码规范 V1.2.md>)。运行接口见[Workflow Engine API](<大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>)。公开入口以控制面 API V1.0.10 §42A 为准。

**正式封版结论：** 本次按技术方案复核内部契约，修正 §2.9 对账视图请求头适用范围并补齐正文、示例及机器契约的线规约束，已完成相关九份技术方案的时序与调用边界同步。32 项操作及本版已确认的设计内容正式定稿，维持 V1.0，作为后续编码、联签和验收的唯一现行 Definition API 设计基线；实质性接口变更须另行评审并通过 OpenSpec 管理。W1 基线 11 项、目标增量 21 项、首期禁用与公开入口范围均不变；设计态在线判权、执行读权及对账治理、异步发布委托恢复、迁入依赖判权和未冻结的私有线规、生产参数仍按相应条款联签，目标联调及生产放行另行验收。设计复核证据见[已归档的 OpenSpec 变更记录](<../../openspec/changes/archive/2026-12-27-workflow-definition-api/design.md>)，正式规格见[workflow-definition-api](<../../openspec/specs/workflow-definition-api/spec.md>)。

**封版后增量联签材料：** [D1–D6 待决契约及签认单](<../../openspec/changes/archive/2026-12-28-workflow-definition-api-joint-contracts/design.md>)已明确设计态在线判权、执行/对账证据截止、原发布授权引用恢复、迁入依赖授权、`DEF-TEST-01` 联调档及 W3 三字段受理兼容的推荐方案。D2 已同步未启用的机读治理候选，其余方案待各责任域实际签认后才进入活动契约；本版 32 项正式操作及目标联调状态不变。

## 0. 逐接口评审与验收状态

截至 2026-12-26，**32 项接口设计评审通过**，其中 W1 基线 11 项、定版增量 21 项。按 `openapi.workflow-definition.target.v1.yaml`（1.1.0）逐项核对 HTTP 方法、路径、`operationId`、成功响应及 `401` 声明；目标文件和 W1 基线文件均通过 OpenAPI 3.1 校验。表中路径省略 `/internal/v1` 前缀，§2A 的迁移对照不重复计数。

**联调状态单独记录。**“待验收”表示本版尚未登记该接口在目标宿主上的联调通过证据，不表示未实现或测试失败。历史基线测试、静态校验均不能替代目标联调。“首期不适用”不计入首期功能放行，仍须按对应条款核验禁用和无旁路。对适用项按 §3 完成对应验收后，逐行更新为“通过”，附验收日期、环境、版本和用例或报告链接。设计评审通过不替代跨域联签；设计态在线判权（§1）、W1 执行读取（§2.9）、异步发布委托恢复（§2.10）和迁入依赖判权（§2B.2）须分别满足各自的联签及接线验收门槛，不得统一放行。迁入开放前，Definition、资源域及统一权限须联签目标空间的判定主体、作用域及权威证据；发起员工本人可用或资源在目录可见，均不能替代目标空间可授权的证据。

| 接口 | 方法与相对路径 | operationId | 设计评审 | 目标联调 |
|---|---|---|---|---|
| §2.1 新建定义 | `POST /workflow-definitions` | `createWorkflowDefinition` | 通过 | 待验收 |
| §2.2 列出定义 | `GET /workflow-definitions` | `listWorkflowDefinitions` | 通过 | 待验收 |
| §2.3 读取定义元数据 | `GET /workflow-definitions/{workflow_id}` | `getWorkflowDefinition` | 通过 | 待验收 |
| §2.4 读取草稿 | `GET /workflow-definitions/{workflow_id}/draft` | `getWorkflowDraft` | 通过 | 待验收 |
| §2.5 保存草稿 | `PUT /workflow-definitions/{workflow_id}/draft` | `replaceWorkflowDraft` | 通过 | 待验收 |
| §2.6 校验草稿 | `POST /workflow-definitions/{workflow_id}/validations` | `validateWorkflowDraft` | 通过 | 待验收 |
| §2.7 封存版本 | `POST /workflow-definitions/{workflow_id}/versions` | `createWorkflowVersion` | 通过 | 待验收 |
| §2.8 列出版本 | `GET /workflow-definitions/{workflow_id}/versions` | `listWorkflowVersions` | 通过 | 待验收 |
| §2.9 读取确切版本 | `GET /workflow-definitions/{workflow_id}/versions/{version_id}` | `getWorkflowVersion` | 通过 | 待验收 |
| §2.10 提交发布 | `POST /workflow-definitions/{workflow_id}/versions/{version_id}/publications` | `submitWorkflowPublication` | 通过 | 待验收 |
| §2.11 查询操作 | `GET /workflow-definition-operations/{operation_id}` | `getWorkflowDefinitionOperation` | 通过 | 待验收 |
| §2B.1 列出组件 | `GET /workflow-components` | `listWorkflowComponents` | 通过 | 待验收 |
| §2B.1 读取组件版本 | `GET /workflow-components/{type}/versions/{node_version}` | `getWorkflowComponentVersion` | 通过 | 待验收 |
| §2B.1 登记组件版本 | `PUT /workflow-components/{type}/versions/{node_version}` | `registerWorkflowComponentVersion` | 通过 | 待验收 |
| §2B.1 检查组件可用性 | `GET /workflow-components/{type}/versions/{node_version}/availability` | `getWorkflowComponentAvailability` | 通过 | 待验收 |
| §2B.1 弃用组件版本 | `POST /workflow-components/{type}/versions/{node_version}/deprecations` | `deprecateWorkflowComponentVersion` | 通过（后续目标契约） | 首期不适用，后续开放另验；首期仅核验不注册、不授权、旧入口不可绕过 |
| §2B.2 初始化个人空间 | `PUT /workflow-spaces/personal` | `ensurePersonalWorkflowSpace` | 通过 | 待验收 |
| §2B.2 列出空间 | `GET /workflow-spaces` | `listWorkflowSpaces` | 通过 | 待验收 |
| §2B.2 创建共享空间 | `POST /workflow-spaces` | `createWorkflowSpace` | 通过 | 待验收 |
| §2B.2 读取空间 | `GET /workflow-spaces/{space_id}` | `getWorkflowSpace` | 通过 | 待验收 |
| §2B.2 更新空间 | `PATCH /workflow-spaces/{space_id}` | `updateWorkflowSpace` | 通过 | 待验收 |
| §2B.2 归档空间 | `POST /workflow-spaces/{space_id}/archives` | `archiveWorkflowSpace` | 通过 | 待验收 |
| §2B.2 列出成员 | `GET /workflow-spaces/{space_id}/members` | `listWorkflowSpaceMembers` | 通过 | 待验收 |
| §2B.2 添加成员 | `POST /workflow-spaces/{space_id}/members` | `addWorkflowSpaceMember` | 通过 | 待验收 |
| §2B.2 更新成员角色 | `PATCH /workflow-spaces/{space_id}/members/{member_ref}` | `updateWorkflowSpaceMemberRole` | 通过 | 待验收 |
| §2B.2 移除成员 | `DELETE /workflow-spaces/{space_id}/members/{member_ref}` | `removeWorkflowSpaceMember` | 通过 | 待验收 |
| §2B.2 退出空间 | `POST /workflow-spaces/{space_id}/departures` | `leaveWorkflowSpace` | 通过 | 待验收 |
| §2B.2 迁入共享空间 | `POST /workflow-definitions/{workflow_id}/space-transfers` | `transferWorkflowToSharedSpace` | 通过 | 待验收 |
| §2B.2 归档工作流 | `POST /workflow-definitions/{workflow_id}/archives` | `archiveWorkflowDefinition` | 通过 | 待验收 |
| §2B.3 读取调试投影 | `POST /workflow-definitions/{workflow_id}/versions/{version_id}/debug-projections` | `projectWorkflowDebugScope` | 通过 | 待验收 |
| §2B.3 调试受理门禁 | `PUT /workflow-definitions/{workflow_id}/debug-admissions/{admission_id}` | `updateWorkflowDebugAdmission` | 通过 | 待验收 |
| §2B.4 发布受理门禁 | `PUT /workflow-definitions/{workflow_id}/publication-admissions/{admission_id}` | `updateWorkflowPublicationAdmission` | 通过 | 待验收 |

## 1. 边界与通用合同

- Definition 拥有流程身份、唯一可变草稿、不可变版本、依赖清单和写操作回执。控制面 BFF 在受信服务身份和已验证的员工上下文中消费设计态接口；引擎只读获授权的确切封存版本，不读取草稿。审批域管理审批决定及批准消费记录；发布域向审批域发起核验与消费，并负责环境激活和回滚。Definition 只提交发布意图、返回权威引用，不代替审批或发布生效。创作台不调用内部路由，不直接访问 Nacos 管理接口、数据库或引擎运行路由。
- `workflow_id`、`version_id`、本域 `operation_id` 均为服务生成的 UUID 字符串。`tenant_id`、`environment_ref` 由受信上下文决定，不接受请求体身份字段。`Ref` 是不可解析的非空业务引用，必须按用途、环境和对象检查；时间用 UTC RFC 3339；`revision`、`version_no` 为正十进制字符串，避免前端数字精度损失。摘要为 `sha256:` 加 64 位小写十六进制。`limit` 为整数，建议默认 50、上限 100；`cursor` 不透明，绑定筛选、排序及授权范围。
- 请求严格校验，未知字段拒绝；响应消费方忽略新增可选字段，不把未知状态解释成成功。Bearer 缺失或无效用 `401001`，已确认过期用 `401002`；`401` 必带 `WWW-Authenticate`，缺凭据用 `Bearer`，确认无效或过期可用 `Bearer error="invalid_token"`。已认证但无动作权限用 `403001`，或按对象隐藏规则返回 `404001`；身份／判权权威不可用不得当作认证失败。普通响应 `{"code":0,"message":"success","data":{}}`；失败 `data:null`；特定生命周期冲突的脱敏分类只通过 §2B.4 响应头返回。错误码使用项目登记值。列表为 `items` 和 `next_cursor`（无下一页为 `null`）。所列数据字段默认必须且不可空，`?` 表示可缺省，`| null` 表示字段必有但值可空；无列出的查询参数、请求体或响应头则不发送。JSON 写入请求使用 `application/json`。

| 请求头 | 线上类型/格式 | 必填性与来源 |
|---|---|---|
| `Authorization` | `Bearer <token>` | 所有路径必带；由受信服务提供，验证服务身份、受众、用途和作用域；代员工分支还须验证员工上下文，Engine 精确读回走 §2.9 的当前执行读权 `EXECUTION_READ/VERSION`，不使用浏览器原始身份头代替 |
| `X-Request-ID` | 字符串 | 可选；无效或缺省按平台规范生成；所有响应通过同名头返回 |
| `traceparent` | W3C 字符串 | 可选；无效/缺省按规范重建 |
| `tracestate` | W3C 字符串 | 可选；仅随有效 `traceparent` 接受，不透传敏感值 |
| `Content-Type` | `application/json` | 有请求体的接口必填；其他接口不适用 |
| `Idempotency-Key` | 1–256 字符的不透明字符串 | 声明为写入的 POST/PUT/PATCH/DELETE 必填，只读 POST 除外；调用方生成，每次真实新意图用新键 |
| `If-Match` | 带双引号的单个强 ETag（3–160 字符） | 保存/封存、迁入和工作流归档使用当前草稿标签；空间变更、成员操作及空间归档使用该空间标签。拒绝弱标签、通配符和列表；不能跨类型或对象 ID 复用标签。 |

**幂等与并发。** 幂等范围为租户、环境、稳定业务调用方、操作类型。员工代办写入的业务调用方取受信的原员工稳定主体与代理服务稳定主体组合；不接受自报主体，不以短期委托、访问令牌、会话或实例标识分域。换令牌、重启或切换同一代理服务实例不改变键域；不同员工即便请求及键相同，也不共享回执或异参冲突记录，仍独立判权。专用内部工作负载按稳定服务主体分域，并遵守 §2B.4 的门禁坐标约束。摘要覆盖目标路径、条件及规范化请求，不含变化的令牌和追踪头。先鉴权，再核对原键，最后才判断新写入的当前 ETag。同键同摘要返回原状态、正文及业务响应头（追踪头按本次请求），同键异参 `409002`。缺条件头用 `400002`，条件头存在但格式非法用 `400003`；格式正确而不匹配目标资源当前标签才返回 `412001`。强标签必须绑定服务端确定的资源类型、对象 ID 和当前修订；不得只比较修订号。旧键的授权重放不因当前标签推进改为 `412001`。首次保存按当前草稿修订条件更新；影响 DSL、布局或草稿元数据的写均推进修订。键保留建议至少 7 天且覆盖最大重试窗口；未核对发布意图不得到期清除。窗口外只按已有回执或权威记录查证，不用新键补发。键域切换前须核对存量键的原主体及操作归属；只按可证明的原归属续接，不把旧的共用键直接当作新键域命中。结果未知或归属无法确认时保留原操作核对，不回放他人回执、不按新键域补写；启用前收口旧写入口。所有读写默认 `Cache-Control: no-store`。

**设计态在线判权（目标契约）。** Control Plane BFF 转递受信员工委托；Identity 验真服务、员工、作用域及委托有效性。Definition 按服务端路由确定动作和目标，调用 统一权限服务在线判定；对象过滤和写入、重放仍由 Definition 执行。对象明确不可见时按相应接口规则隐藏对象，权威不可用则返回依赖失败，不返回列表、对象或旧回执。此判定不要求任务或派发，不复用 DEBUG、Engine `VERSION_READ` 或发布凭据。统一权限服务生产数据源、动作与凭据契约未冻结，本说明不发布新路由、不改变现有请求正文。

### 1.1 数据结构

| 类型 | 数据结构 |
|---|---|
| `DSL` | `schema_version:string`、`workflow_id:UUID`、`inputs:map<FieldSpec>`、`outputs:map<FieldSpec>`、`policy:object`、`nodes:NodeSpec[]`、`edges:EdgeSpec[]`；初建传 `initial_dsl` 时省略 `workflow_id`，服务补入。`FieldSpec` 至少含 `type`（`string/integer/number/boolean/object/array`）、`required?`、`nullable?`；数组/对象对子结构及受管材料引用约束由 DSL Schema 定版；`policy` 空对象使用已批准默认策略，不能放宽平台限制 |
| `NodeSpec` / `EdgeSpec` | 节点 `id,type,node_version` 必填；`inputs?`、`outputs?`、`config?`、`timeout_ms?`、`error_policy?`、`container?`；资源节点 `resource_ref:{resource_id,version,action}` 必填。连线 `source,target` 必填，`source_port?,target_port?` 为明确端口；值绑定仅 `{"var":["node_id","key"]}` 或 `{"literal":值}` 等已登记形式 |
| `Layout` | `nodes?:map<{x:number,y:number,width?:number,height?:number,collapsed?:boolean}>`、`viewport?:{x:number,y:number,zoom:number}`；仅设计态，不参与执行摘要。其它显示能力随 Schema 扩展 |
| `Summary` / `Draft` | `Summary={workflow_id,name,owner_ref,status:ACTIVE或ARCHIVED,updated_at}`；`Draft=Summary+{dsl,layout,revision,draft_digest}`，由响应头给出强 ETag |
| `VersionSummary` / `Version` | `VersionSummary={workflow_id,version_id,version_no,source_revision,purpose,definition_digest,manifest_digest,created_at}`；`purpose=DEBUG或RELEASE_CANDIDATE`。`Version=VersionSummary+{dsl,layout?,dependency_manifest,engine_compatibility}`。清单逐项含 `resource_id,version,action,interface_digest?,artifact_digest?`，资源类型要求的摘要不可缺；`engine_compatibility` 含 `dsl_schema_version`、`node_registry_revision`、`engine_contract_major`，均为字符串。调用方不得从该对象推断已发布或已授权 |
| `ValidationResult` | `revision`、`mode:DEBUG或RELEASE`、`valid:boolean`、`issues[]`、`dependency_manifest?`。问题项 `severity:ERROR或WARNING`、`path:JSON Pointer`、`node_id:string或null`、`message:string`；它是图诊断，不是第二套业务错误码 |
| `Receipt` | `operation_id,workflow_id,version_id:UUID或null,kind,state,downstream_ref:Ref或null,created_at,updated_at`。`kind=CREATE/SAVE/SEAL/PUBLISH/ARCHIVE`；`state=PENDING/CONFIRMED/REJECTED/RECONCILING`，仅描述本域动作或向发布域交接结果 |

## 2. 接口详细设计

**W1 接线边界（2026-12-24）：** W1 共 11 个目标操作，现有受管控制面 HTTP 适配器只配置定义列表、草稿读取、草稿保存三个操作；其他八项不得以演示适配、内部路由存在或目标 OpenAPI 生成成功认定已接通。 桌面和 Web 如开放创作台均使用同一控制面设计态接口；管理入口权限、发布审批资格、草稿查看、草稿写入、封存及试运行分别在线判定。浏览器 Cookie 由控制面认证，转为面向 Definition 的受信服务身份及原员工委托，不能转发 Cookie 或用管理角色代替委托。 §2.6、§2.7 内部既有 DEBUG 分支不代表已对外开放。外部 W1 仅接受 RELEASE 和 RELEASE_CANDIDATE；W3 按 §2A 另行开放。

### 2.1 新建定义 · `createWorkflowDefinition`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-definitions`
- 调用方：控制面 BFF。
- 授权要求：调用方须有当前作用域的创建权限，以及指定该归属的权限。
- 机器契约：`openapi.workflow-definition.v1.yaml`；接线状态见本章 W1 接线边界。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | `Bearer <token>` | 是 | 受信服务凭据及员工委托；OpenAPI 认证方案为 `ServiceBearer`。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |
| `Idempotency-Key` | string | 是 | 1–256 字符；幂等范围及重放按本分册公共约定。 |
| `X-Request-ID` | string | 否 | 请求关联标识；缺失或不合法时生成新值。 |
| `traceparent` | W3C Trace Context | 否 | 有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链。 |
| `tracestate` | string | 否 | 仅随有效 `traceparent` 处理；当前无批准的供应商状态处理器，不透传。 |

**请求参数**

无 Path 或 Query 参数。

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `name` | Body | string | 是 | 1–256 字符；去除首尾空白后不得为空。 |
| `owner_ref` | Body | `Ref` | 是 | 归属引用，1–256 字符。 |
| `initial_dsl` | Body | `DSL` | 是 | 初始 DSL，见 §1.1；不传 `workflow_id`，由服务补入。 |
| `layout` | Body | `Layout` | 否 | 草稿布局；省略时默认 `{}`。 |

**响应约定**

- 成功状态：`201 Created`。
- 权限错误：无创建权限时返回 `403 / 403001`。

| 响应项 | 位置 | 类型／格式 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | Header | string | 当前请求的关联标识。 |
| `Location` | Header | URI reference | 新建草稿的 URI。 |
| `ETag` | Header | 强 ETag | 当前草稿的实体标签。 |
| `data.draft` | Body | `Draft` | 初始草稿，见 §1.1。 |
| `data.operation_id` | Body | UUID | 本次创建的操作 ID。 |

**行为与补充说明**

- 原子创建：流程定义、初始修订和操作回执在同一原子操作内创建。
- 草稿门槛：初建允许保存尚不能封存的流程图。

**调用示例**

身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-definitions HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "name": "示例内容",
  "owner_ref": "owner_ref_demo_001",
  "initial_dsl": {
    "schema_version": "1.0",
    "inputs": {},
    "outputs": {},
    "policy": {},
    "nodes": [],
    "edges": []
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: demo_001
ETag: "draft-demo-1"
Location: /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/draft
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "draft": {
      "workflow_id": "00000000-0000-4000-8000-000000000001",
      "name": "示例内容",
      "owner_ref": "owner_ref_demo_001",
      "status": "ACTIVE",
      "updated_at": "2026-12-26T12:00:00Z",
      "dsl": {
        "workflow_id": "00000000-0000-4000-8000-000000000001",
        "schema_version": "1.0",
        "inputs": {},
        "outputs": {},
        "policy": {},
        "nodes": [],
        "edges": []
      },
      "layout": {},
      "revision": "1",
      "draft_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "operation_id": "00000000-0000-4000-8000-000000000001"
  }
}
```

### 2.2 列出定义 · `listWorkflowDefinitions`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-definitions`
- 调用方：BFF，仅查可见定义。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `owner_ref` | Query | `Ref` | 否 | minLength=1；maxLength=256 |
| `status` | Query | `ACTIVE` / `ARCHIVED` | 否 | default=ACTIVE |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | string | 否 | 与作用域及筛选绑定的不透明游标 |

- Path 无。

- 无 Body。

**响应约定**

- 成功响应：`200 data={items:Summary[],next_cursor}`，按 `updated_at DESC,workflow_id DESC`。
- 游标不适用当前筛选或作用域 `400003`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-definition.v1.yaml`；原分册的阶段和分支约束仍适用。

不返回草稿、依赖和隐蔽项目。

**调用示例**

按 `openapi.workflow-definition.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-definitions HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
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
    "items": [],
    "next_cursor": "next_cursor_demo_001"
  }
}
```

### 2.3 读取定义元数据 · `getWorkflowDefinition`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}`
- 调用方：BFF，定义可见权限。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |

**响应约定**

- 成功响应：`200 data=Summary`，不返回草稿 ETag，不允许用元数据读权限窥视草稿。

**行为与补充说明**

- 补充表来源：`openapi.workflow-definition.v1.yaml`；原分册的阶段和分支约束仍适用。

Query/Body 无。

不可见 `404001`。

**调用示例**

按 `openapi.workflow-definition.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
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
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "name": "示例内容",
    "owner_ref": "owner_ref_demo_001",
    "status": "ACTIVE",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### 2.4 读取草稿 · `getWorkflowDraft`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/draft`
- 调用方：BFF，要求草稿读取权限。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |

**响应约定**

- 成功响应：`200 data=Draft`，返回强 `ETag`，与 PUT 对准同一草稿资源。

**行为与补充说明**

- 补充表来源：`openapi.workflow-definition.v1.yaml`；原分册的阶段和分支约束仍适用。

Query/Body 无。

不支持用历史版本标签保存。

不可见 `404001`。

**调用示例**

按 `openapi.workflow-definition.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/draft HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "draft-demo-1"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "name": "示例内容",
    "owner_ref": "owner_ref_demo_001",
    "status": "ACTIVE",
    "updated_at": "2026-12-26T12:00:00Z",
    "dsl": {
      "workflow_id": "00000000-0000-4000-8000-000000000001",
      "schema_version": "1.0",
      "inputs": {},
      "outputs": {},
      "policy": {},
      "nodes": [],
      "edges": []
    },
    "layout": {},
    "revision": "1",
    "draft_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

### 2.5 保存草稿 · `replaceWorkflowDraft`

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/draft`
- 调用方：BFF，要求草稿写权限。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | minLength=1；maxLength=256 |
| `If-Match` | string | 是 | 草稿的单个强 ETag |
| `Content-Type` | `application/json` | 是 | 请求正文格式，按本分册公共约定。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |
| `dsl` | Body | 按 Schema 分支 | 是 | 全量替换；正文中的工作流 ID 须与路径一致。 |
| `layout` | Body | `Layout` | 是 | — |

- Query 无。

**响应约定**

- 成功响应：`200 data={revision,draft_digest,operation_id}` 和新 `ETag`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-definition.v1.yaml`；原分册的阶段和分支约束仍适用。

允许结构完整但尚缺连线或绑定的草稿；

归档 `409001`，过期 ETag `412001`，缺条件头 `400002`。

同键重放不推进第二次修订。

**调用示例**

按 `openapi.workflow-definition.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PUT /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/draft HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "draft-demo-1"
Content-Type: application/json

{
  "dsl": {
    "schema_version": "1.0",
    "inputs": {},
    "outputs": {},
    "policy": {},
    "nodes": [],
    "edges": [],
    "workflow_id": "00000000-0000-4000-8000-000000000001"
  },
  "layout": {}
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "draft-demo-2"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "revision": "1",
    "draft_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "operation_id": "00000000-0000-4000-8000-000000000001"
  }
}
```

### 2.6 校验当前保存修订 · `validateWorkflowDraft`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/validations`
- 调用方：BFF，要求草稿读取及对应模式的校验权限。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Content-Type` | `application/json` | 是 | 请求正文格式，按本分册公共约定。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |
| `revision` | Body | `Decimal` | 是 | — |
| `mode` | Body | `Mode` | 是 | 取值：`DEBUG`、`RELEASE`。 |

- Query 无。

**响应约定**

- 成功响应：`200 data=ValidationResult`。
- 请求体不合法 `400001/400002/400003`，修订已经不是当前草稿 `409001`，必要依赖不可用 `503002/503003` 而非“校验通过”。

**行为与补充说明**

- 补充表来源：`openapi.workflow-definition.v1.yaml`；原分册的阶段和分支约束仍适用。

图本身校验失败为 `valid:false`，非传输错误。

`valid:true` 不得包含 `ERROR`；

`valid:false` 必须至少包含一条 `ERROR`，两者都可带 `WARNING`。

校验不持久化、不运行任何节点。

**调用示例**

按 `openapi.workflow-definition.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/validations HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Content-Type: application/json

{
  "revision": "1",
  "mode": "DEBUG"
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
    "revision": "1",
    "mode": "DEBUG",
    "valid": false,
    "issues": [
      {
        "severity": "ERROR",
        "path": "/nodes",
        "node_id": null,
        "message": "当前引擎要求唯一结束节点"
      }
    ]
  }
}
```

### 2.7 封存版本 · `createWorkflowVersion`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/versions`
- 调用方：BFF，按 DEBUG 或发布候选分别授权。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | minLength=1；maxLength=256 |
| `If-Match` | string | 是 | 草稿的单个强 ETag |
| `Content-Type` | `application/json` | 是 | 请求正文格式，按本分册公共约定。 |

- 适用约定：通用头、`Content-Type`、`Idempotency-Key`、`If-Match`（明确引用父流程当前草稿标签，不是版本列表的标签）；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |
| `revision` | Body | `Decimal` | 是 | — |
| `purpose` | Body | `Purpose` | 是 | 取值：`DEBUG`、`RELEASE_CANDIDATE`。 |

- Query 无。

**响应约定**

- 成功响应：`201 data={version:VersionSummary,operation_id}`，`Location` 指向版本详情。

**行为与补充说明**

- 补充表来源：`openapi.workflow-definition.v1.yaml`；原分册的阶段和分支约束仍适用。

独立校验并锁定依赖；

在事务内再次核对修订和摘要、分配序号、写版本及回执。

校验未通过时 `409001`，诊断走 §2.6；

旧 ETag `412001`。

不创建根任务或发布意图，不激活任何版本；

发布须另行调用 §2.10。

**调用示例**

按 `openapi.workflow-definition.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/versions HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "draft-demo-1"
Content-Type: application/json

{
  "revision": "1",
  "purpose": "DEBUG"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: demo_001
Location: /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/versions/00000000-0000-4000-8000-000000000001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "version": {
      "workflow_id": "00000000-0000-4000-8000-000000000001",
      "version_id": "00000000-0000-4000-8000-000000000001",
      "version_no": "1",
      "source_revision": "1",
      "purpose": "DEBUG",
      "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "created_at": "2026-12-26T12:00:00Z"
    },
    "operation_id": "00000000-0000-4000-8000-000000000001"
  }
}
```

### 2.8 列出版本 · `listWorkflowVersions`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/versions`
- 调用方：BFF，权限不足的版本不进入分页。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |
| `purpose` | Query | `Purpose` | 否 | — |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | string | 否 | 与作用域及筛选绑定的不透明游标 |

- Query：`purpose?,limit?,cursor?`；

- 无 Body。

**响应约定**

- 成功响应：`200 data={items:VersionSummary[],next_cursor}`，按 `version_no DESC`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-definition.v1.yaml`；原分册的阶段和分支约束仍适用。

不给引擎提供“取最新版本”解析接口。

**调用示例**

按 `openapi.workflow-definition.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/versions HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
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
    "items": [],
    "next_cursor": "next_cursor_demo_001"
  }
}
```

### 2.9 读取确切版本 · `getWorkflowVersion`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/versions/{version_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | — | 使用 §1 的受信服务凭据；代员工分支仍校验员工上下文。 适用条件：必填 |
| `X-Request-ID` | — | — | 沿用 §1 追踪约定。 适用条件：可选 |
| `traceparent` | — | — | 沿用 §1 追踪约定。 适用条件：可选 |
| `tracestate` | — | — | 仅随有效 `traceparent` 使用。 适用条件：可选 |
| `X-Workflow-Task-ID` | 字符串 | W1 执行、待联签治理分支必填 | 原任务 ID。 |
| `X-Workflow-Attempt-ID` | 字符串 | W1 执行、待联签治理分支必填 | 原尝试 ID。 |
| `X-Workflow-Run-ID` | UUID | W1 执行、待联签治理分支必填 | 原运行 ID。 |
| `X-Workflow-Execution-Epoch` | 正 int64 十进制字符串 | W1 执行、待联签治理分支必填 | 执行读取取当前执行纪元；治理取原对账推进纪元，两者不互换。 |
| `X-Workflow-Version-View` | `RECONCILIATION_POLICY` | 待联签治理分支必填 | 仅限任务中心对账专用身份；其他分支不得发送。 |
| `X-Workflow-Dispatch-Grant` | 不透明引用 | 仅隔离历史 Engine 分支必填 | 原派发引用，不是凭据；不得与坐标或视图头混传。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | UUID | 是 | 原工作流 ID。 |
| `version_id` | Path | UUID | 是 | 确切封存版本 ID。 |

- Query：无。

- Body：无。

**响应约定**

按已认证调用方区分三个既有分支及一个 W1 待联签治理视图：

| 调用方 | 当前授权与响应 |
| --- | --- |
| BFF | 受信服务身份＋面向 Definition 的员工上下文，按对象审阅权限返回 `200 data=Version`，仅此设计态分支可包含 `layout`。 |
| Engine（W1 执行读取） | 专用服务身份＋下述四个执行坐标头。Definition 向任务中心 A10 在线核验 `EXECUTION_READ/VERSION`，核对原绑定、当前执行资格、用途及双摘要后返回不含布局的 `Version`。不授予运行之外的浏览权。 |
| 任务中心（仅历史迁移） | 旧 `GET` 仅供已登记的 1.0 DEBUG 整图调用滚动兼容：专用服务身份＋面向 Definition 的原员工委托，核对原员工对确切版本的当前调试权限；返回 `200 data={version:VersionSummary,dependency_manifest}`，不返回 DSL 或布局。目标调试受理统一走 §2B.3 的 `POST …/debug-projections`，即使新投影失败也不得回退旧 `GET`。 |

同一路由按已认证调用方验证响应：BFF 用 `VersionEnvelope`，Engine 的 W1 与隔离迁移分支均用 `EngineVersionEnvelope`（禁止出现 `layout`，即使为 `{}` 或 `null`），旧任务中心投影仍用 `DebugProjectionEnvelope`。

联合响应 Schema 仅描述路由可返回的形状，不能替代按调用方验收。

**W1 治理查证视图 `RECONCILIATION_POLICY`（待联签，不新增路径）。** 仅任务中心对账专用 mTLS 身份及 Definition 专用受众，显式带 `X-Workflow-Version-View: RECONCILIATION_POLICY`，以及本节四个坐标头（此分支第四头为对账推进纪元，不授执行权），按原 workflow_id/version_id 查询。禁止混用旧 grant、员工委托和执行身份。Definition 锁外向任务中心 A10 以自身专用受众核验 `RECONCILIATION_POLICY_READ`，转交已验证的调用工作负载标识与原 task/attempt/run/epoch/workflow/version 六坐标，不转发 Bearer；任务中心按自身持久绑定与独立对账资格校验，不再回调 Definition 或 Engine，不要求原执行权、租约或员工浏览资格仍有效。A10 请求字段为 `{phase,caller_workload_id,task_id,attempt_id,run_id,execution_epoch,workflow_id,version_id}`，成功完整回显并返回 `purpose,definition_digest,manifest_digest,policy_revision,checked_at,expires_at`；其他 A10 错误及时窗沿用公共线规。Definition 核对本地确切封存版本及双摘要、证据有效期后才返回。

成功使用独立 `ReconciliationPolicyEnvelope`。按[封版后 D2 候选修订](<../../openspec/changes/archive/2026-12-28-workflow-definition-api-joint-contracts/design.md#d2-执行读权与治理查证同一路径不同凭据和证据截止>)，未启用的治理视图 200 data 严格为 `{task_id,attempt_id,run_id,execution_epoch,workflow_id,version_id,purpose,definition_digest,manifest_digest,policy_schema_version,policies,checked_at,expires_at}`。`task_id/attempt_id` 使用 1–128 字符 `[A-Za-z0-9_.:-]`；时间使用 UTC 六位微秒 `Z`。`checked_at` 取原 A10 证据时刻，`expires_at` 取 A10 原有效截止、当前凭据/政策界限及 `checked_at` 加本档最大年龄的最早值（`W1-TEST-01` 为 5 秒），不得刷新或延长；应用须验 `checked_at<expires_at` 且权威当前时间上界严格早于截止，任务中心签终态前重新检查有效性，过期按原意图重查。此修订仅同步隔离机器候选，非活动响应。`policies` 是确切封存版本的规范化失败/终止策略记录，元素 `{node_path,failure_policy,ancestor_policies}` 均必填；`node_path` 是封存稳定路径，`failure_policy` 包含该节点对明确失败、可信未执行的处理、重试边界、失败分支或整图终止的规则；`ancestor_policies` 按内到外顺序列出作用域及汇合/迭代失败传播规则（根节点无祖先则空数组）。策略值仅依据原 DSL、组件锁及原规则版本解释，不返回业务表达式正文、凭据、布局、完整 DSL 或输入。规范化策略具体枚举/结构与编码向量须按已封存语法联签；旧版本不能准确解释则拒绝，不以新策略替代。任务中心将 Engine 原 node_path 与策略记录及实际节点提交事实比对；无法确定整图必然失败时不签 FAILED。历史保留覆盖未决对账。错视图或混传 400003，错身份/无权/不可见及依赖故障按本节既有错误，不回退其他视图。既有三个响应分支不变，未联签不得启用此第四分支。

**J02 策略投影候选 `policy_schema_version=1.0`（非 DSL 新语法）。** 只投影可准确识别的封存规则；不能无损表达的分支显式标为不可裁决。`node_path` 采用原定义的非空节点 ID 数组，按 §2B.5 的 1.1 路径比较规则逐段 UTF-8 升序排列，前缀在先；每个封存节点恰一条。`failure_policy` 严格为 `{rejected,not_executed,max_retries}`，前两项分别对应权威 `REJECTED`、`NOT_EXECUTED`，枚举 `FAIL_SCOPE|FAIL_GRAPH|FOLLOW_BRANCH|RETRY|UNRESOLVED`；`max_retries` 为原规则允许的额外尝试次数（非负安全整数，零表示无重试）。`ancestor_policies` 按内到外列全体封存祖先，每项 `{node_path,kind,on_child_failure}`，路径为严格前缀，`kind=SUBGRAPH|JOIN|ITERATION|LOOP`，传播枚举 `FAIL_SCOPE|FAIL_GRAPH|CONTINUE|UNRESOLVED`。不增设运行期缺省值。不能精确表达的条件、错误分类或重试耗尽行为一律标 `UNRESOLVED`；不可识别的封存版本仍按原规则拒绝。

同一祖先如同时具有多种传播规则且不能唯一表达，标 `UNRESOLVED`，不得任选一条。`FAIL_SCOPE` 只终止当前作用域，须逐层核对传播及实际提交事实；根作用域失败等同整图失败。`FAIL_GRAPH` 仅表明策略允许终止，不能替代取消、排空及原事实核验。`FOLLOW_BRANCH`、`RETRY`、`CONTINUE` 或 `UNRESOLVED` 均不得单凭该条签失败决定，也不授予重发权。路径重复、缺失、顺序错误、祖先不完整或双摘要冲突均不出具可用策略。示例见 Engine API §4.9.1。

**行为与补充说明**

- 其他适用请求头沿用 §1。

跨域授权不接受自报员工或作用域，权威不可用时失败关闭。

父子 ID 或作用域不匹配 `404001`；

可披露父资源但确切版本不存在 `404002`。

上述目标分支未完成生产接线前不得放行。

**W1 执行读取（设计已确定，接入待联签）：** [Engine API §4.1、§4.5.1、§4.7](<大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>)规定首次加载、重启和恢复重载均须先完成任务中心运行绑定。

Engine 同时传 `X-Workflow-Task-ID`、`X-Workflow-Attempt-ID`、`X-Workflow-Run-ID`、`X-Workflow-Execution-Epoch`，恢复使用新纪元。

`workflow_id/version_id` 取路径，`engine_subject_ref` 取已认证服务身份。

Definition 逐项核对 A10 回显、原绑定、契约档及有效时窗，Engine 再核对原双摘要。

原派发授权过期不阻断仍获准的执行，也不延长原授权。

`X-Workflow-Dispatch-Grant` 与 `VERSION_READ` 仅限已登记的隔离历史迁移链。

按受信部署及身份确定分支，禁止凭请求头切换。

W1 Engine 执行读取禁止旧 grant、视图头、坐标缺项及失败回退。`X-Workflow-Dispatch-Grant` 仅供已登记的隔离历史 Engine 分支，禁止与任一坐标头或视图头混传。BFF 和历史任务中心 DEBUG 投影都不得发送上述五头，也不得发送视图头。

唯一非 Engine 例外是待联签的任务中心专用治理视图：验真专用 mTLS 身份及受众后才识别 `RECONCILIATION_POLICY`，四个坐标头须完整齐备，第四头只承载对账推进纪元；不接受旧 grant、执行身份、员工委托或缺项降级。头本身不能切换调用者身份；该候选不进入两份 OpenAPI 的活动响应分支，未联签不返回治理正文。

未绑定、撤权、旧纪元或不可验证时不返回正文。

跨域未联签前不开放 W1 执行读取。

该读取与任务中心 RELEASE INPUT_READ、Engine §2.10 及绑定前元数据查证为 W1 正式链路共同冻结前置条件；

绑定前查证不得用于此处，版本与输入分别核验现时读权。

**调用示例**

以下为 BFF 设计态读取示例，使用已验真的服务身份及原员工委托，不传 Engine 或治理头。身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/versions/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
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
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "version_no": "1",
    "source_revision": "1",
    "purpose": "DEBUG",
    "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "created_at": "2026-12-26T12:00:00Z",
    "dsl": {
      "workflow_id": "00000000-0000-4000-8000-000000000001",
      "schema_version": "1.0",
      "inputs": {},
      "outputs": {},
      "policy": {},
      "nodes": [{"id":"start","type":"start","node_version":"1"},{"id":"end","type":"end","node_version":"1"}],
      "edges": [{"source":"start","target":"end"}]
    },
    "dependency_manifest": [],
    "engine_compatibility": {
      "dsl_schema_version": "1.0",
      "node_registry_revision": "node_registry_revision_demo_001",
      "engine_contract_major": "engine_contract_major_demo_001"
    }
  }
}
```

**治理查证请求示例（待联签，仅协议核对，不可调用）**

```http
GET /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/versions/00000000-0000-4000-8000-000000000002 HTTP/1.1
Host: example.invalid
Authorization: Bearer <task-reconciliation-service-token>
X-Workflow-Version-View: RECONCILIATION_POLICY
X-Workflow-Task-ID: task-demo-001
X-Workflow-Attempt-ID: attempt-demo-001
X-Workflow-Run-ID: 00000000-0000-4000-8000-000000000003
X-Workflow-Execution-Epoch: 2
```

由任务中心对账工作负载使用专用 mTLS 发出；此处 `2` 是原对账推进纪元。返回形状见本节治理视图，不是上方 `Version` 响应。

### 2.10 提交发布 · `submitWorkflowPublication`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/versions/{version_id}/publications`
- 调用方：BFF，仅具备提交资格的发起人。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | minLength=1；maxLength=256 |
| `Content-Type` | `application/json` | 是 | 请求正文格式，按本分册公共约定。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |
| `version_id` | Path | `UUID` | 是 | format=uuid |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |
| `release_target_ref` | Body | `WorkflowReleaseTargetRef` | 是 | 1–128 个字符，仅限 `[A-Za-z0-9_.:-]`；原样透传。 |

- Path：`workflow_id,version_id`；

- Query 无。

- Body：`reason:string`（非空）、`release_target_ref:WorkflowReleaseTargetRef`（发布域签发的 1–128 字符不透明引用，字符集 `[A-Za-z0-9_.:-]`，原值传递；属于当前环境）。

**响应约定**

- 成功响应：目标 `202 data={operation_id,status:"ACCEPTED"}`，`Location` 指向 §2.11（BFF 改写为 `/api/v2/workflow-definition-operations/{operation_id}`）。

**行为与补充说明**

- 本节字段表及示例以 `openapi.workflow-definition.target.v1.yaml` 为准。历史 `openapi.workflow-definition.v1.yaml` 仅用于既有基线兼容，不作为目标调用依据。

新提交的 `release_target_ref` 必须取自[控制面 API §77A 审批原输入读回](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)中该次确切获批计划的非空字段。

BFF 只转发；

不得用审批 ID、绑定 ID、预览结果或当前目标拼接，缺引用不得发起。

重放保持原请求及原键；

不得因审批已消费、字段不再披露而重新申请或更换原引用。

Definition 仍先验证当前访问权和原键，不把引用视为发布授权。

本域持久化意图与下游去重键后才返回。

首次响应丢失时按原键同参重放本域受理回执，不把后来状态伪装成首次受理响应；已知本域 `operation_id` 则查询 §2.11，不重复提交。目标链路使用本域 `operation_id` 作为下游键，不转用 BFF 的幂等键。

`state` 只由操作查询返回。

再异步向发布域交接；

只允许 `RELEASE_CANDIDATE` 和当前可发布定义，否则 `409001`。

交接沿用[发布服务交接 §5.0.4](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)，由 Definition 使用本服务的发布宿主专用受众＋mTLS，并传当前有效的原员工 `X-Governance-Delegation`。

先调用 `POST /internal/v1/workflow-publication-targets/resolve`，核对目标元组和双摘要，将其与返回的 `environment_ref,binding_id,publication` 及稳定下游键一并持久化，再把原 `{publication}` 投递到唯一写入口 `POST /internal/v1/delivery-bindings/{binding_id}/operations`。

Definition 写入资格只覆盖确切工作流绑定的 `PUBLISH`，不借用控制面身份，不新增审批或写入旁路。

发布响应不确定时，不论是否已取得下游 `X-Operation-ID`，均调用私有 `POST /internal/v1/workflow-publication-operations/lookup`，传原目标元组和已固化的 `downstream_key,environment_ref,binding_id,publication`，不调用通用操作 GET。

`ACCEPTED` 只绑定原操作并确认交接；

`PENDING`（或不确定写入响应带可见原 ID）在内部持久保存原 ID，重启沿同一查证轨迹恢复；

公开回执保持 `RECONCILING`，不填已确认的 `downstream_ref`、不重交；

`NOT_ACCEPTED` 仅凭永久拒绝证据收口。

`ABSENT` 仅在原键仍有效、权威账本窗口完整并确认无原受理、无批准消费或在途消费、此前未取得原下游 ID，且复验当前授权、原批准及原绑定代次后，才可同键同材料重交。

`UNKNOWN`、查证失败或原 ID 不一致都继续待核对，不重交、不覆盖；

不重新解析成新绑定、不换键重发。

交接成功不是审批通过或环境生效；

已知发布域不可用但意图已持久化仍按原回执查询，不伪造回滚。

**交接受理的事务边界。** 首次提交时，Definition 在同一本地事务内检查工作流及所属空间的迁入／归档门禁、登记 `PUBLICATION_PENDING`、持久化原意图与下游键；提交成功才返回 `202`。与 §2B.2 生命周期门禁使用相同串行化边界：门禁先取得则新提交返回 `409001`，不产生受理；受理在先则迁入／归档按在途事实拒绝，不得穿过交接空窗。已受理的同键同参重放仍按当前授权返回原回执。确定拒绝后可结算本地在途；确认交接后，仅凭能保证原操作已纳入 `LIFECYCLE` 的发布域持久受理回执接续本地在途，并在同一本地事务记录原下游引用、结算本域在途。旧档回执不保证该语义、回执未知或权威能力未验收时，不以汇总布尔值代替原操作证据，继续保留本地在途。§2B.4 的生效 `OPEN` 仍独立保留。

**异步委托恢复（Definition／身份域／发布域联签增量，未联签不启用）。** 只持久化原员工主体引用、租户／环境、确切目标和操作坐标等非凭据事实，不保存员工令牌或短期委托。由身份域基于经认证的 Definition 专用身份、已持久化且可验证的原意图和当前授权提供短期、限受众、限动作及原操作的委托。不凭请求自报员工，不替换员工，不以服务权限补足员工权限；具体签发接口与动作拆分待联签。

- **可证明尚未尝试写入：** 可重新取得受限委托后继续原操作，成功固化的材料不重解析；临时无法取得则保持待处理，禁止写入。确认永久拒绝时，先持久关闭所有执行者的写入资格，再收口为 `REJECTED`。
- **已尝试或无法证明未尝试：** 首次调用前持久标记可能已写入；接管后缺委托或续取失败仍保持 `RECONCILING`。仅凭获准的同意图查证委托查询，不能用查证许可写入；只有符合既有 `ABSENT` 条件并取得当前写入授权，才可按原键原材料重交。委托过期、撤权或查证不可用均不是下游永久拒绝证据。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/versions/00000000-0000-4000-8000-000000000002/publications HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "reason": "示例内容",
  "release_target_ref": "release_target_ref_demo_001"
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: demo_001
Location: /internal/v1/workflow-definition-operations/00000000-0000-4000-8000-000000000003
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "00000000-0000-4000-8000-000000000003",
    "status": "ACCEPTED"
  }
}
```

### 2.11 查询操作 · `getWorkflowDefinitionOperation`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-definition-operations/{operation_id}`
- 调用方：BFF，须能看对应操作及作用域。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 通用请求头 | 见公共约定 | 按公共约定 | 沿用本分册通用 Header 定义。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | `UUID` | 是 | format=uuid |

**响应约定**

- 成功响应：`200 data=Receipt`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-definition.v1.yaml`；原分册的阶段和分支约束仍适用。

Query/Body 无。

`PUBLISH + CONFIRMED` 必须有非空、能经权威解析的 `downstream_ref`，表示已获得发布域交接回执；

产品按下游操作查发布状态，不认为已激活。

`PUBLISH + REJECTED` 表示确定没有可继续跟踪的下游受理：`downstream_ref:null`，且须返回脱敏 `failure_reason`：`APPROVAL_REJECTED/TARGET_NOT_AVAILABLE/POLICY_DENIED/VERSION_NOT_ELIGIBLE/PUBLISH_REJECTED`。

不能确认已拒绝，或存在需要查证的下游操作时保持 `RECONCILING`，不根据超时选拒绝分类。

`PUBLISH` 的 `PENDING`、`RECONCILING` 和 `REJECTED` 均返回 `downstream_ref:null`；下游原 ID 即使已知，在确认交接前也不通过此字段披露。非 `PUBLISH + REJECTED` 分支不返回 `failure_reason`。

客户端不解析文案决定重试。

滚动期间仅将保证新终态字段的实例接入目标响应契约，既有基线不强行切换。

首次提交响应丢失且没有 ID 时，先按原键重放，不通过猜测 ID 查证。

W1 无独立归档入口；目标工作流归档见 §2B.2，不能代替发布域停用、取消或回滚。Definition 不提供回滚或草稿自动合并接口，不以直接更新定义表替代治理流程。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 构造，沿用 §2.10 返回的 `Location` 和原操作 ID。

**请求示例**

```http
GET /internal/v1/workflow-definition-operations/00000000-0000-4000-8000-000000000003 HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
```

**响应示例：交接待核对**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "00000000-0000-4000-8000-000000000003",
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "version_id": "00000000-0000-4000-8000-000000000002",
    "kind": "PUBLISH",
    "state": "RECONCILING",
    "downstream_ref": null,
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:01Z"
  }
}
```

同一操作的终态三字段示例（其余回执字段保留，`updated_at` 按实际更新时间返回）：

- 确定拒绝：`{"state":"REJECTED","downstream_ref":null,"failure_reason":"APPROVAL_REJECTED"}`。
- 交接确认：`{"state":"CONFIRMED","downstream_ref":"publication_operation_001"}`，省略 `failure_reason`；按授权查询该发布操作，不显示已生效。

## 2A. W3 创作台增量契约（候选，待冻结）

本节仍记录 BFF → Engine 的候选接线。目标组件契约维护权威见[定义服务 §2A](<../../01-现行技术方案/大树工作流定义服务技术方案-正式版-V1.0.md#2a-组件定义库>)；未来由 Definition 聚合 Engine 能力后再评审下游切换，不把该目标视为当前报文或已接通接口。

| 外部方法与路径（`/api/v2` 下） | 请求 | 响应及权威映射 |
|---|---|---|
| `GET /workflow-node-capabilities` | 可选 `limit`（默认 50、最大 100）、`cursor`；无正文，需当前编排资格 | `200 data={registry_revision,items,next_cursor}`，由 BFF 使用受信员工委托访问 Engine 的既有 `GET /internal/v1/workflow-node-capabilities`；不另建目录表。游标绑定当前租户、环境、主体、筛选与修订，跨页漂移拒绝并重新读取，不返回混合修订。 |
| `POST /workflow-definitions/{workflow_id}/validations` | 在现有 `revision,mode` 中增量允许 `DEBUG`；无幂等键、不启动执行 | 映射 §2.6，同一 `ValidationResult`。DEBUG 与 RELEASE 各自校验当前动作资格；图诊断失败仍为 `200 valid:false`。 |
| `POST /workflow-definitions/{workflow_id}/versions` | 在现有 `revision,purpose` 中增量允许 `DEBUG`，提供 `If-Match` 与原幂等键 | 映射 §2.7，返回 `201`、同一确切版本位置；DEBUG 快照不可变，不属于可发布候选。 |
| `POST /workflow-definitions/{workflow_id}/versions/{version_id}/debug-runs` | Path 为两个 UUID；`input_values` 对象，`material_refs` 可选且默认 `[]`；必填原幂等键 | 不进入 Definition 运行路径；BFF 交 任务中心 DEBUG 受理，`202 data={operation_id,status:"ACCEPTED",task_id}`（两 ID 独立，仅表示持久受理），`Location` 指向 `/api/v2/task-operations/{operation_id}`；使用既有任务、事件、成果与取消接口。 |

节点能力项按已存在的引擎契约投影：`type:string,node_version:string,config_schema:object,input_ports:string[],output_ports:string[],supported_resource_kinds:string[],availability:AVAILABLE或DISABLED`；与当前 Engine API 既有枚举一致，配置 Schema 方言与扩展能力待正式冻结。只有实际装配、编译兼容、环境准入及当前授权同时满足才可展示可用；分页以 `(type,node_version)` 组合定位，同一类型的多个版本不得漏读。`registry_revision` 非空，`next_cursor` 为不透明游标或 `null`。无权或已确认停用的能力不能被旧目录恢复；目录依赖故障按既有 `503002/503003` 语义，不伪装为空列表。Definition 封存重新读取当前兼容性、锁定依赖和两份摘要；旧布局或校验结果不替代封存时校验。

试运行只允许确切 DEBUG 版本；非 DEBUG 版本或当前禁止调试 `409001`，无权按 `403001/404001`，必要依赖不可用失败关闭。任务中心 验证确切版本及当前员工动作、输入 Schema、材料、依赖、预算和隔离后才创建任务与派发；不接收客户端传入运行委托或发布引用，不创建正式流程实例，不执行未批准的生产副作用。试运行成功不授予发布资格；需要发布时从保存的草稿重新按 RELEASE 校验，并封存新的 RELEASE_CANDIDATE，走 §2.10。W1 的 DEBUG 与 RELEASE 均须在运行绑定后按 §2.9 以 Engine 专用身份和四个执行坐标头核验 `EXECUTION_READ/VERSION`。首次加载、重启及获准恢复均使用当前纪元，不使用浏览器会话或原派发授权。旧 `VERSION_READ` 和 `X-Workflow-Dispatch-Grant` 仅限已登记的隔离历史迁移，不作失败回退。

W3 仍属候选：控制面仓库 `openapi.workflow-w3-review.yaml` 单独描述上述四项增量，现有 W1 公开路径、字段枚举及目标 OpenAPI 不改变。上表的 `status` 来自早期 W3 候选机器稿；控制面正式 §42A 对早期候选仅列 `operation_id,task_id`，另在后续目标候选明确列 `status:"ACCEPTED"`。早期档差异待控制面联签，不从本内部 API 反推公开报文；时序只标持久受理、原操作及 `Location`。任务中心内部 DEBUG 受理不等于已提供私有 HTTP 入口；接线前须冻结该入口与授权受众。受理后按原操作查证，已知幂等窗口内同键同参恢复原回执，窗口不明或已过则待核对，禁止换键重建；撤权后不得返回原回执。待权限动作、受众签发、分页/节点兼容和真实调试闭环验收后单独冻结。

## 2B. 定版增量：组件目录、空间、归档与节点调试

`openapi.workflow-definition.target.v1.yaml` 是本节及 11 项基础操作的定版机器契约，独立于 `openapi.workflow-definition.v1.yaml`；文件名中的 `target` 表示目标实现基线，而非已接线的生产契约。§2A 保留早期 W3 候选供迁移对照，不作为本节目标权威。新增操作默认只接受 BFF 原员工委托；目录登记/下架只接受专用平台维护身份，Engine 精确读组件只接受用途受限的服务凭据，调试投影只接受任务中心专用身份及原员工委托。均未接线，不覆盖已装配 API。

### 2B.1 组件定义库

内部路径统一在 `/internal/v1` 下，组件主键为 `(type,node_version)`。详情及列表返回 `Component`，包含名称、分类、用途、适用模式、配置/输入/输出 JSON Schema 2020-12、控制端口、表单控件及联动、依赖声明、执行约束和契约摘要。Schema 中只允许本地引用；默认值在服务端按声明验证和应用，UI 提示不能充当校验。组件摘要对同一版本的不可变声明计算，不混入目录修订、当前版本指针或环境结果。版本下架只禁止新选用与新封存；历史快照不改写，实际运行仍查环境准入与撤权。

| 内部方法与路径 | 输入约束 | 成功与行为 |
|---|---|---|
| `GET /workflow-components` | `mode?,limit?,cursor?` | `200 {registry_revision,items,next_cursor}`；当前可发现的每类型一个已发布版本，按 `type ASC`，每页重新判权。不可用但可发现的组件仍显示，且不得被标为可运行。游标固定目录修订、筛选、调用人及环境；修订漂移返回 `400003`，从第一页重读。 |
| `GET /workflow-components/{type}/versions/{node_version}` | Engine 必须提供 `contract_digest`，BFF 可选 | `200 {registry_revision,component}`；历史版本按权限读取，Engine 只读明确版本和摘要，不取得目录枚举权；摘要不符 `409001`。 |
| `GET /workflow-components/{type}/versions/{node_version}/availability` | `contract_digest` 必填；环境从受信请求上下文取 | `200 {registry_revision,engine_revision,availability,sandbox_required,checks}`。目录、处理器、环境、授权必须分别给 `PASS/FAIL`；沙箱是否必需由确切声明及安全策略推导，不由调用方传入，所有代码组件均须检查。`sandbox_required:true` 仅接受沙箱 `PASS/FAIL`，`false` 只接受 `NOT_APPLICABLE`。任一检查失败则 `DISABLED`，所有必需项通过才 `AVAILABLE`；权威未知返回 `503002/503003`。不代表某一 DSL 所绑定资源已获授权。 |
| `PUT /workflow-components/{type}/versions/{node_version}` | `Idempotency-Key`；`{expected_registry_revision,declaration:ComponentDeclaration}` | `201`，`Location: /internal/v1/workflow-components/{type}/versions/{node_version}` 指向新登记的确切版本；凭证据登记即发布。同一目录事务比较修订、插入不可变版本、切换当前指针并推进修订。版本占用或修订冲突 `409001`，不插入半成功条目；同键重放仍返回原结果。维护身份可读取同域目录的当前修订，不取得员工可用性权限。 |
| `POST /workflow-components/{type}/versions/{node_version}/deprecations` | `Idempotency-Key`；`reason,expected_registry_revision` | **仅保留目标契约，首期不装配、不授予调用权限。** 待[定义服务 §3](<../../01-现行技术方案/大树工作流定义服务技术方案-正式版-V1.0.md>)门禁验收后，`200` 标记 `DEPRECATED`；若为当前版本清除指针，不回退旧版；修订冲突 `409001`。 |

目标 BFF 目录读由 Definition 提供；历史 `workflow-node-capabilities` 响应不能原地改形。页面可并行查询已展示条目的实时可用性，或由 BFF 聚合；Definition 按页批量复核 Engine 能力时使用 Engine 专用能力查询，不以 N 次客户端读替代封存/发布检查。Engine 不返回组件 Schema。能力批查使用 Definition 专用受众＋mTLS；按 `type,node_version,contract_digest` 检查请求与回包同长度、同顺序、逐项吻合，缺项、重复、错序、非法枚举或与 `sandbox_required` 不符均视为依赖结果不可判定，返回 `503002/503003`，不返回部分可用或从历史结果推导 PASS；代码节点另验语言、执行隔离配置和按节点尝试独立沙箱，不能靠目录已发布或历史成功记录放行。权限、资源与能力都须在运行前再次判定。

### 2B.2 空间、成员、应用迁入及归档

内外部路径按本版契约由 BFF 映射；仅在生产接线并通过联调验收后启用。共享空间 `space_id` 为 UUID，`kind=PERSONAL|SHARED`，`status=ACTIVE|ARCHIVED`，时间 UTC RFC 3339、`revision` 为正十进制字符串。`ADMIN/EDITOR/RUNNER` 是空间角色模板，不授予独立资源权限、试运行或发布批准。人员只接收企业员工 `member_ref`，禁止自报租户。创建共享空间、成员/归档等写入要求原幂等键；共享空间条件写使用空间详情的强 ETag，编辑/迁入/归档工作流使用草稿 ETag，不混用。空间已被修改返回 `412001`；空间/应用跨边界对象不可见 `404001`。所有成员变更推进空间修订。`If-Match` 先验格式，服务端在重放检查之后再检查当前值。

| 内部方法与路径（同前缀） | 请求与成功 | 调用资格、约束 |
|---|---|---|
| `PUT /workflow-spaces/personal` | 无正文，原幂等键；`200 Space` 和 `ETag` | BFF 首次进入时调用；同企业员工唯一，普通 GET 不初始化；不提供独立用户管理 UI。 |
| `GET /workflow-spaces` | `status?,limit?,cursor?`；`200 SpacePage` | 默认 ACTIVE，列表按 `(updated_at,space_id) DESC`，只读当前可见空间。 |
| `POST /workflow-spaces` | `name,description?`；`201 Space`、`Location`、`ETag` | 企业级创建权；同事务创建共享空间和首位管理员。 |
| `GET /workflow-spaces/{space_id}` | `200 Space`、`ETag` | 当前访问权；归档记录仅供可授权管理员查看。 |
| `PATCH /workflow-spaces/{space_id}` | `name?,description?` 至少一项；`200 Space`、新 `ETag` | 空间管理员，强 ETag；`description:""` 清空。 |
| `POST /workflow-spaces/{space_id}/archives` | `reason`，强 ETag；`200 Space`、新 `ETag` | 管理员；无未归档应用、生效发布、在途试运行/发布。与新建、迁入串行；不级联删除或停用。 |
| `GET /workflow-spaces/{space_id}/members` | `limit?,cursor?`；`200 MemberPage` | 管理员；按 `member_ref ASC`，游标绑定空间修订和当前授权。 |
| `POST /workflow-spaces/{space_id}/members` | `member_ref,role`，强 ETag；`201 Member`、新空间 `ETag`、指向新成员关系的 `Location: /internal/v1/workflow-spaces/{space_id}/members/{member_ref}` | 管理员；只接纳本企业有效员工，重复关系 `409001`。BFF 改写为相同后缀的 `/api/v2` URI；不新增成员详情 GET，列表仍用于读回。 |
| `PATCH /workflow-spaces/{space_id}/members/{member_ref}` | `role`，强 ETag；`200 Member`、新空间 `ETag` | 管理员；禁止降级最后一位有效管理员。 |
| `DELETE /workflow-spaces/{space_id}/members/{member_ref}` | 无正文，强 ETag；`200 Space`、新空间 `ETag` | 管理员；禁止移除最后一位有效管理员；同一幂等规则。 |
| `POST /workflow-spaces/{space_id}/departures` | 无正文，强 ETag；`200 {space_id}`，不回传已失权的空间详情 | 当前成员退出本人，最后一位有效管理员须先交接；退出成功后的重放仅在仍获操作回执访问权时返回原回执，否则 `403001/404001`。 |
| `POST /workflow-definitions/{workflow_id}/space-transfers` | `target_space_id`，草稿强 ETag；`200 Draft`、新草稿 `ETag` | 源转移权＋目标接收权；仅个人到共享，未正式发布且无在途发布或试运行；当前草稿依赖须在目标空间可授权，不迁移资源授权。 |
| `POST /workflow-definitions/{workflow_id}/archives` | `reason`，草稿强 ETag；`200 Receipt`、新草稿 `ETag` | 定义归档权；首期要求已由发布域停用生效发布，并且没有在途发布/调试。归档不承担撤销、取消、回滚或物理删除。 |

目标创建新增可选 `space_id`；缺省从可信员工上下文解析个人空间（原子唯一初始化），`owner_ref` 保留且不得与目标归属/授权冲突。列表新增 `space_id` 筛选；元数据与草稿返回空间归属；普通保存不接受 `space_id`。迁入只更新归属并推进草稿修订；历史封存仍保留原 ID 和摘要，正文、依赖及调试成果按各自权限读。迁入持有同一生命周期门禁期间，Definition 按本次草稿强 ETag 锁定的修订，向依赖权威核对该草稿已绑定的资源及工具动作在目标空间是否可授权；提交时复核草稿修订仍匹配。明确不可授权则按 §2B.4 持久拒绝并返回 `409001`，由用户先在源空间改绑；权威不可用或无法确认则返回 `503002/503003`，保留原意图对账，不更新归属。不自动改绑、不授予或迁移资源权限，也不重写历史快照。企业管理员接管无有效维护人的空间保留受控运维流程，不把普通成员自动提权。

迁入及归档前 Definition 须先持久化设计态操作门禁，在校验外部发布/任务事实期间阻断同对象的新发布交接、DEBUG 受理，以及空间下的新建或迁入；只做一次“当前无任务”查询不够。并发受理方须先经 Definition 的同一门禁登记在途意图，结算不明就保留阻断。门禁、修订、在途事实的对账及接管须联合验收，未接通时失败关闭。可披露的阻塞类别以平台允许的错误详情返回，禁止透出无权任务、人员或资源标识。

### 2B.3 DSL、封存及调试

目标 DSL 增量使用 `schema_version:"1.1"`；`1.0` 旧图、摘要及读取不重写。1.1 声明 `mode=WORKFLOW|CHATFLOW` 和 `triggers:[{node_id}]`，允许组件声明约束下的多个根触发器；一次运行只选中一个确定的入口。`container` 只用于明确支持子图的组件，含本地 `nodes,edges`，变量引用按图作用域解析，子图与父图仅通过声明的输入、输出边界交互。节点深度最多 8 层、全图节点 500、边 2500（包括子图）；不允许跨层直连。1.1 允许 `{object:{字段:Binding}}` 递归组装，不能同时携带 `var` 或 `literal`；仅用于相应组件明确接受的字段。1.1 的资源引用 `resource_ref:{resource_id,version}` 与工具动作 `tool_action_ref:{resource_id,version,action}` 分离，单节点不得混填；历史 1.0 路径不改。组件配置与端口仍以精确目录声明校验；不放宽未知字段。知识节点按定义方案 §2B.3、§2C.1 与知识访问 API 实际能力映射：查询最多 2000 字符、使用 `limit`，不提前开放 `min_score` 和 `filters`。

封存 1.1 时 Version 新增 `component_locks[]`，逐节点记录 `node_path,type,node_version,contract_digest`。全量节点路径、组件锁与资源清单均须被 `manifest_digest` 覆盖；`definition_digest` 仍不含布局。调试投影、发布交接和 Engine 确切版读取以同一对摘要校验；发布前重新验证当前依赖及环境，不能重用旧验证结果抵消撤权或沙箱缺失。历史 1.0 仍按原摘要规则读取，不补写虚构的组件锁。

**节点标识联评增量（待签认）。** 两档以封存 `Node.id` 非空原字符串为准；控制面目标投影、触发节点、组件锁、依赖、诊断及 DEBUG 路径各段按原值匹配，不追加 256 字符限制，不改写历史版本。路径层数和整体报文预算保持独立，见 Engine §4.9C。

试运行继续复用任务中心 `POST /internal/v1/workflow-debug-runs` 及原受理回执。请求新增可选 `scope`：省略或 `{kind:"GRAPH"}` 则按整图；`{kind:"NODE",node_path:["loop","llm"]}` 则按从根到目标的不透明节点 ID 数组选择唯一节点。多入口整图 DEBUG 须在 `GRAPH` 范围内提供 `trigger_node_id`，按确切版本校验；单入口可省略，与显式传唯一入口按同一范围规范化。正式运行入口只取经发布绑定的可信触发事实，不接受 DEBUG 入口覆盖。首期目标只接纯值调试：`material_refs` 兼容省略或 `[]`，非空在 BFF 和任务中心持久受理前明确拒绝（`400003`），不返回 `202`，不新建门禁、快照或任务。`input_values` 是该范围的全部测试输入；需要受管文件、文档或其它材料的参数与节点本期不开放试运行。拒绝在 `input_values` 内嵌或转义提交受管引用来绕开分类，按投影 Schema 和实际节点输入类型判定，不把普通文本误判为材料。出站凭据、真实生产输出引用和自报运行身份同样不得传入；单节点不执行上游、子图、下游或分支调度，只允许明示支持独立试运行的组件，不允许容器节点、触发器或需要真实调度上下文的节点直接单试。

#### 2B.3.1 读取不可变 DEBUG 投影

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/versions/{version_id}/debug-projections`
- 调用方：任务中心 → Definition，使用任务中心 mTLS。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | 投影专用受众。 |
| `X-Task-Delegation` | — | 是 | 面向本投影动作的原员工委托。 |
| `Content-Type` | — | 是 | `application/json`。 |
| `X-Request-ID` | — | 否 | 按 §1。 |
| `traceparent` | — | 否 | 按 §1。 |
| `tracestate` | — | 否 | 按 §1。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | — | 是 | 原工作流 ID。 |
| `version_id` | Path | — | 是 | 确切 DEBUG 版本 ID。 |
| `scope` | Body | — | 是 | `DebugScope`，按 §2B.3 的整图和单节点分支解析。 |

**响应约定**

- 响应：`200 {version,dsl_schema_version,scope,input_schema,dependency_manifest,component_locks?,node_dependency_keys?}`（版本分支见 §2B.5）；单节点只返回该节点直接测试所需的输入 Schema、锁和依赖；整图返回整图投影。任务中心验证测试输入、权威依赖、沙箱、额度后持久化受理；`scope` 与两份整版摘要进入幂等、执行授权与派发绑定，Engine 核对范围、投影源与精确版本后执行。DEBUG 的 `202` 仍指向任务操作，不是执行成功。旧调试发起方无 `scope` 时保持整图语义。

**行为与补充说明**

- 副作用：只读；无幂等键，不创建任务。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/versions/00000000-0000-4000-8000-000000000001/debug-projections HTTP/1.1
Host: example.invalid
Authorization: Bearer <task-projection-service-token>
X-Task-Delegation: <task-delegation>
Content-Type: application/json

{
  "scope": {
    "kind": "GRAPH"
  }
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
    "dsl_schema_version": "1.0",
    "version": {
      "workflow_id": "00000000-0000-4000-8000-000000000001",
      "version_id": "00000000-0000-4000-8000-000000000001",
      "version_no": "1",
      "source_revision": "1",
      "purpose": "DEBUG",
      "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "created_at": "2026-12-26T12:00:00Z"
    },
    "scope": {
      "kind": "GRAPH"
    },
    "input_schema": {},
    "dependency_manifest": []
  }
}
```

#### 2B.3.2 更新调试受理门禁

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/debug-admissions/{admission_id}`
- 调用方：任务中心 → Definition，使用任务中心 mTLS。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | — | 是 | 原工作流 ID。 |
| `admission_id` | Path | — | 是 | 任务中心先持久化的全局唯一受理意图 ID。 |
| `state` | Body | — | 是 | `OPEN` 或 `CLOSED`。 |
| `version_id` | Body | — | `OPEN` 必填 | 确切 DEBUG 版本。 |
| `scope` | Body | — | `OPEN` 必填 | 规范化 `DebugScope`。 |
| `evidence_ref` | Body | — | `CLOSED` 必填 | 同一意图的权威终态或永久拒绝证据。 |

**响应约定**

- 响应：`200` 返回门禁当前状态，不返回过期许可。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | 调试准入专用受众。 |
| `Idempotency-Key` | — | 是 | 各阶段各用稳定原键。 |
| `X-Task-Delegation` | — | 仅 `OPEN` 必填 | `CLOSED` 不使用员工委托。 |
| `Content-Type` | — | 是 | `application/json`。 |
| `X-Request-ID` | — | 否 | 按 §1。 |
| `traceparent` | — | 否 | 按 §1。 |
| `tracestate` | — | 否 | 按 §1。 |

**行为与补充说明**

- 分支规则：两阶段均须使用调试准入专用受众＋任务中心 mTLS，不能用投影、控制面或发布身份互换。`OPEN` 请求传 `{state,version_id,scope}`，必带原员工 `X-Task-Delegation`（缺失 `400002`）；Definition 在线判权并在同一事务内检查迁入/归档门禁和登记在途。`CLOSED` 传 `{state,evidence_ref}`，不使用员工委托，仅接受同任务中心工作负载；Definition 以专用查证身份从任务中心读回原员工、环境、工作流、确切版本及规范范围一致的终态或永久拒绝证据；拒绝凭证要求任务中心已持久化“不能再受理”的状态，不能用查无记录代替。`200 {admission_id,state}` 返回当前门禁状态，即便重放早先的 OPEN 也不返回过期许可。关闭后不得重开，重试按原意图查证；掉线、过期和未知结果不自动释放。任务中心在持有 OPEN 的情况下，从同一意图原子生成任务与派发、或写入拒绝，不允许换 ID 绕过。

**目标外部接线：** 公开 `/api/v2` 操作以[控制面正式 API §42A 的显式白名单和独立目标候选](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)为准，不能从内部路径换前缀推导。组件登记/弃用、调试投影、治理视图和两类受理门禁不开放外部路径。个人空间初始化由 BFF 在首次进入时触发。既有 `/api/v2/.../debug-runs` 保持响应和 `Location`；仅目标版放开 `scope` 并交任务中心。控制面目标契约见 `dashu-ai-services/access/dashu-control-plane/openapi.workflow-target-review.yaml`，在独立候选中声明 W1/目标创作台、空间、成员、迁入、归档、组件读及调试；个人空间初始化仅 BFF 内部触发。节点可用性只允许员工委托，组件登记、弃用及内部发布/调试身份不暴露。公开请求只使用控制面认证，不透传浏览器提交的派发凭据、员工身份或服务受众。正式启用前联合冻结权限动作和接线，保持旧控制面 W1 与旧 W3 文件不变。内部 Bearer 认证失败、动作拒绝与对象隐藏按 §1 分类；已认证的动作拒绝不触发重新登录。

| HTTP / 平台错误码 | 触发条件 | 调用方处理 |
| --- | --- | --- |
| `400 / 400001–400003` | 报文不合法、缺必填头、无效/失配游标或测试输入类型不匹配 | 纠正请求；目录修订变化重新分页。 |
| `403 / 403001`、`404 / 404001–404002` | 当前动作无权、对象不披露或可披露父对象下无确切版本 | 不刷新旧回执、不维持旧权限；按当前访问范围处理。 |
| `409 / 409001`、`409 / 409002` | 状态/快照冲突、有在途操作、最后管理员保护；原键异参 | 查证状态；异参不是可重试错误，仍未知时不得换键重建。 |
| `412 / 412001` | 陈旧草稿或空间 ETag | 重新读取并由调用方合并，不自动覆盖。 |
| `503 / 503002–503003` | 权威依赖故障、不可判定或超时 | 失败关闭；只在原键有效或可查证条件下恢复。 |

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

`OPEN`：使用任务中心 mTLS、调试准入专用服务凭据及面向本次准入的原员工委托。

```http
PUT /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/debug-admissions/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <task-admission-service-token>
X-Task-Delegation: <employee-admission-delegation>
Idempotency-Key: debug-admission-open-0001
Content-Type: application/json

{
  "state": "OPEN",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "scope": {
    "kind": "GRAPH"
  }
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
    "admission_id": "00000000-0000-4000-8000-000000000001",
    "state": "OPEN"
  }
}
```

`CLOSED`：沿用同一准入 ID，使用关闭阶段的独立稳定键和权威终态证据；仍使用同一任务中心工作负载，不发送员工委托。

```http
PUT /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/debug-admissions/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <task-admission-service-token>
Idempotency-Key: debug-admission-closed-0001
Content-Type: application/json

{
  "state": "CLOSED",
  "evidence_ref": "debug_terminal_evidence_001"
}
```

### 2B.4 兼容切换、发布提交门禁与错误回执

**混布与回滚。** §2.9 的旧任务中心投影仅保留给专用任务中心身份及原员工委托，且仅限 1.0 DEBUG 整图。1.1 及单节点必须走 §2B.3。`Summary/Draft.space_id` 在同一路由为可选，已知归属才返回，不传 `null` 或虚构 ID；新增按空间筛选及迁入等能力仅路由到支持新契约的实例。切换顺序为 Definition 先双读、调用方完成升级、老调用归零并过约定回滚窗口后再单独评审退役。1.1 写入前要确认所有相关读者都能解析 1.1；写入后不回滚到只懂 1.0 的读取方，不重写历史。门禁启用前必须禁止新旧写入口混布绕行，并清点存量在途发布/调试，把它们纳入对账或等到权威终态。旧读路由可保留，不意味旧写实现可绕过门禁。

#### 2B.4.1 更新发布域提交门禁

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/publication-admissions/{admission_id}`
- 调用方：发布服务 → Definition，使用发布工作负载 mTLS。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | — | 是 | 发布宿主专用受众。 |
| `Idempotency-Key` | — | 是 | 各阶段各用稳定原键。 |
| `Content-Type` | — | 是 | `application/json`。 |
| `X-Request-ID` | — | 否 | 按 §1。 |
| `traceparent` | — | 否 | 按 §1。 |
| `tracestate` | — | 否 | 按 §1。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | — | 是 | 原工作流 ID。 |
| `admission_id` | Path | — | 是 | 发布服务先持久化的准入意图 ID。 |
| `state` | Body | — | 是 | `OPEN` 或 `CLOSED`。 |
| `action` | Body | — | `OPEN` 必填 | `ACTIVATE` 或 `ROLLBACK`。 |
| `binding_ref` | Body | — | `OPEN` 必填 | 原发布绑定引用。 |
| `operation_ref` | Body | — | `OPEN` 必填 | 原待提交操作引用。 |
| `version_id` | Body | — | `OPEN` 必填 | 确切可发布版本。 |
| `definition_digest` | Body | — | `OPEN` 必填 | 锁定定义摘要。 |
| `manifest_digest` | Body | — | `OPEN` 必填 | 锁定清单摘要。 |
| `evidence_ref` | Body | — | `CLOSED` 必填 | 同原意图的权威提交或永久拒绝证据。 |

**响应约定**

- 成功响应：`200 data={admission_id,state}`，返回原意图的当前门禁状态；重放 `OPEN` 不返回过期许可。

**行为与补充说明**

- 限制：BFF 和员工不能直接调用；许可不替代发布时的业务验权。

- 分支规则：发布服务须先持久登记唯一 `admission_id` 与待提交操作；`OPEN` 请求带 `action:ACTIVATE|ROLLBACK,binding_ref,operation_ref,version_id,definition_digest,manifest_digest`。Definition 验证当前归属、确切可发布版本和双摘要，在事务内检查工作流及所属空间的生命周期门禁并登记在途。此许可不替代审批、版本/资源现态及发布域自身权限验证。

凡能新建、恢复、更换生效工作流绑定的提交（包括审批通过后的异步生效、重试、回滚、接管恢复），均须确认其持有对应 **当前 OPEN**；纯停用不要求 OPEN，且不能借停用分支重新激活。发布域在自己事务内锁定操作和绑定并核对精确 OPEN 坐标、原许可结果与操作未终结，按所锁定的目标提交。多目标操作先按 `workflow_id` 升序登记全部目标再提交；任何未获许可都不得部分生效。Definition 不会在操作仍可提交时关闭 OPEN；因此 OPEN 持续期间，Definition 不可能完成该工作流的迁入/归档。只查一个瞬时许可、先放行再异步生效都不满足此约束。

发布域完成提交或持久拒绝后，从同事务落库的权威记录生成 `evidence_ref`，通过 `CLOSED` 请求关闭；定义域专用身份通过发布宿主 `openapi.workflow-publication-target.v1.yaml` 中的权威读回核对分支、动作、工作流、版本、绑定、意图与终态。`ADMISSION_OUTCOME` 的 `404001` 或 `503` 均不是关闭证据；`LIFECYCLE` 的不可判定不等于无生效发布。生效与权威绑定必须原子可读；只有持久拒绝且任何旧执行者都不能再提交时才可证明拒绝。未知、过期、响应丢失或仅查无记录不关闭门禁；按原意图对账。`CLOSED` 先到时，只有核验到绑定同一意图的永久拒绝证据才能写关闭墓碑，并拒绝晚到的 OPEN；登记未完成而结果未知，不得猜测。协调过程不引入分布式提交：两域分别原子落库、按原键重放和对账。迁入/归档的本地门禁以原幂等操作及单调执行纪元绑定；权威读回期间持续阻断新准入，提交时事务内再次确认门禁仍归当前操作、纪元未过期且 ETag 未变。恢复/接管须以原操作和新纪元继续，不得让旧执行者再提交。

**生命周期门禁退出（迁入及两类归档）。** 已成功、已确认业务拒绝、结果未知是三条不同分支。成功时，在本地事务内校验操作归属、纪元和 ETag，提交变更、保存可重放响应、释放本操作门禁。若已确认有在途发布/调试、已有生效发布或其他足以拒绝的事实，在本地事务内持久记录明确拒绝、关闭本操作的提交资格，并释放本操作持有的全部门禁；只有该事务确认后才返回 `409001`（条件确实失配则 `412001`）。不关闭原发布/调试的 OPEN，不释放其他操作的门禁。客户端同键同参仍在当前授权下重放该终态；业务条件改变后由用户重新发起，使用新键。若无足以拒绝的事实且权威结果未知，或本地终态提交结果未知，返回 `503002/503003`，保持未结操作进入对账；临时 503 不缓存为永久幂等结果，原键重试只能查证或恢复同一操作，禁止换键。恢复应按已持久化的原操作和纪元判断门禁状态，不从 HTTP 超时推断已释放。

**两阶段幂等例外（发布与调试共用）。** 同一 `admission_id` 的 `OPEN` 与 `CLOSED` 各用独立稳定 `Idempotency-Key`；同阶段重试用原键。初次登记原子固定可信租户、环境、工作流及阶段业务坐标：调试含原员工、版本和规范范围，发布含动作、绑定、操作、版本及双摘要；`CLOSED` 先到的永久拒绝证据也必须足以确定同一完整坐标。同时按 `admission_id` 校验坐标，不能只查幂等键。授权范围内同键异参 `409002`，换键且已有坐标冲突 `409001`，不能改写坐标或返回许可；与原坐标相同的重复请求只返回当前 `state` 而非旧许可，`CLOSED` 不可重开、不可作为受理依据。证据回读校验调用域的稳定服务身份，不绑定单个 Pod。调试的 CLOSED 先到也仅在权威已永久拒绝时建立墓碑；任务中心据同一持久意图的状态原子提交任务，杜绝关闭后再受理。

**可消费冲突。** 仅空间归档、工作流归档和迁入的 `409001` 可返回响应头 `X-Workflow-Blockers`。类别为 `ACTIVE_WORKFLOWS/ACTIVE_RELEASE/PUBLICATION_PENDING/DEBUG_PENDING/LIFECYCLE_IN_PROGRESS/PREVIOUSLY_PUBLISHED`；按此顺序去重、逗号隔开且不带空格，只列调用方有权获知的类别。无可披露类别或 `409002` 不返回该头；失败正文仍为 `data:null`，遵循平台接口规范。BFF 经当前权限复核后仅转发枚举头，不传任意明细或对象 ID；跨源调用须显式暴露该头。权威未知仍为 `503002/503003`；`412001` 仍只表示 ETag 过期。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PUT /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/publication-admissions/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <publication-admission-service-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "state": "OPEN",
  "action": "ACTIVATE",
  "binding_ref": "binding_ref_demo_001",
  "operation_ref": "operation_ref_demo_001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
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
    "admission_id": "00000000-0000-4000-8000-000000000001",
    "state": "OPEN"
  }
}
```

`CLOSED`：沿用原发布工作负载和同一准入 ID，使用关闭阶段的独立稳定键；仅在具备权威提交或永久拒绝证据时发送。成功响应仍为 `200 data={admission_id,state}`，本例为 `CLOSED`。

```http
PUT /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/publication-admissions/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <publication-admission-service-token>
Idempotency-Key: publication-admission-closed-0001
Content-Type: application/json

{
  "state": "CLOSED",
  "evidence_ref": "publication_outcome_evidence_001"
}
```

### 2B.5 1.1 封存与摘要一致性

1.1 的封存版本 `dependency_manifest` 只接受 `kind:RESOURCE|TOOL_ACTION`；前者无 `action`，后者必须有 `action`。封存图至少一个节点，`component_locks` 与所有节点（含容器及其内部节点、不含布局）按根到节点的路径一一对应；拒绝漏锁、重复路径（包括同路径但不同摘要）、多余锁、类型/版本不符。Definition 在封存事务前做语义校验并在提交时复核草稿及目录事实，Engine 读回时独立按同一规范验证。Schema 能拒绝空锁、完全重复项和错分支，不能代替跨树路径对账。1.1 每版最多封存 100 项去重后的依赖，按 `(kind,resource_id,version,action或空串)` 计数；同一个依赖被多个节点引用仍只计一项。目标校验响应必填 `dsl_schema_version`（`1.0` 或 `1.1`，由 Definition 按实际保存修订读取，不能由客户端、BFF 或缺省值猜测）。1.1 分支约束依赖类型和上限，1.0 分支只接受其历史依赖形状；旧无标记响应只由旧契约承载，不允许供给目标路由。超限时图校验 `200 valid:false` 并返回 `ERROR`，不得返回截断的依赖清单；封存重新计数并拒绝（`409001`），不生成版本。详情及调试投影返回完整已封存集合或完整范围子集，不截断、不分页伪造摘要。1.0 历史读回不补设此上限、不重写快照；目标 BFF 对历史详情允许完整透出，不对 1.1 放宽。

1.1 同时封存 `node_dependency_keys:[{node_path,dependency_keys}]`。逐节点存一条归因（包括无依赖的空数组），覆盖当前节点被允许使用的全部已固定直接依赖及运行前必须授权的间接依赖，按组件声明的解析规则在封存时展平。`dependency_keys` 使用 `{kind,resource_id,version,action?}`，不含可变别名；每个键必须匹配本版 `dependency_manifest` 唯一条目，清单内每项必须被至少一个节点引用。父容器不因包含子图而自动继承子节点依赖；需要容器自身权限的依赖单独声明。若某个执行分支依赖无法封存到确定的精确版本和动作，拒绝封存，不在调试时扩大范围。Definition 和 Engine 均校验路径覆盖、归因、实际配置及锁一致。

目标调试投影返回 `dsl_schema_version`；1.1 单节点按所选节点路径准确返回一条锁、一条归因和被这些键引用的依赖列表，整图返回整版锁、归因与依赖；1.0 只允许整图，沿用旧依赖形状且不返回锁或归因。任务中心校验节点路径与投影归因一致、依赖集合恰好等于键集合，再逐项在线确认授权；投影异常不受理。Engine 按完整封存材料检查实际派发范围，不能以其它节点的依赖或整图权限补足单节点运行。投影不是完整封存材料，不能从它重算整版摘要；Engine 读取完整不可变版本后重算并核对双摘要与派发绑定。

1.1 摘要输入统一采用 RFC 8785 JCS 的 UTF-8 输出，拒绝重复 JSON 键、非有限数以及超出安全整数范围的整数（需精确长整数时按组件声明传字符串）。持久化经验证、已补齐默认值的规范 DSL 后计算，后续读取不再套用新默认值。`definition_digest` 对这个完整 DSL 计算，不包含 `layout` 或回执字段；DSL 中的数组保持已封存顺序。`manifest_digest` 对 `{"schema_version":"1.1","component_locks":[...],"dependency_manifest":[...],"node_dependency_keys":[...]}` 计算：锁和归因均按 `node_path` 逐段比较 UTF-8 字节升序，前缀较短者先；全局依赖和每节点的键数组均按 `(kind,resource_id,version,action或空串)` 比较 UTF-8 字节排序。全局同键且内容一致合并，同键而摘要等内容不同拒绝封存；节点键去重，不得遗漏空归因项。1.1 尚未冻结，旧候选中不含归因的 1.1 样稿须重新封存为新候选，不背填旧摘要。两者统一以 `sha256:` 加小写十六进制表示。1.0 原算法和历史内容均不变。

**跨服务校验向量**（每个 JSON 块以单行 UTF-8 内容计算，不含行尾换行；组件摘要为测试占位值，不代表正式目录）：

```json
{"edges":[],"inputs":{},"mode":"WORKFLOW","nodes":[{"id":"start","node_version":"1","type":"start"}],"outputs":{},"policy":{},"schema_version":"1.1","triggers":[{"node_id":"start"}],"workflow_id":"65e81382-8acd-4a86-b05e-64605431d06b"}
```

`definition_digest = sha256:3bf00a21bf0648ffd77a00569410efd1bcb72029c825f9597044925dc4e70093`

```json
{"component_locks":[{"contract_digest":"sha256:0000000000000000000000000000000000000000000000000000000000000000","node_path":["start"],"node_version":"1","type":"start"}],"dependency_manifest":[],"node_dependency_keys":[{"dependency_keys":[],"node_path":["start"]}],"schema_version":"1.1"}
```

`manifest_digest = sha256:d1735d49cfbdfcddd8283ea5eb79d81653660801cbbaed09b12c01c9cc56cf66`

## 3. 示例与验收

保存请求（此处仅演示允许保存但不能直接封存的空图）：

```json
{"dsl":{"workflow_id":"65e81382-8acd-4a86-b05e-64605431d06b","schema_version":"1.0","inputs":{},"outputs":{},"nodes":[],"edges":[],"policy":{}},"layout":{}}
```

保存响应（新 `ETag` 通过响应头返回）：

```json
{"code":0,"message":"success","data":{"revision":"13","draft_digest":"sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef","operation_id":"ecfab029-6716-45b4-88a5-b79fb088ca8a"}}
```

1. 两位编辑者使用相同 ETag 保存只有一位成功；断线按原键重放返回原修订，不覆盖他人变化。布局变化推进修订但不改变执行摘要。
2. 相同封存键只生成一个不可变版本；封存后继续改草稿不影响运行；调试版不能正式发布或跨环境读取。
3. 发布域已受理但响应丢失时只按原键查证；未读回生效前不可发起；旧撤权不因回滚或版本历史恢复。
4. 请求总截止、HTTP 最大载荷字节数、游标有效期和幂等键生产保留时长尚待联调确认；节点、边、依赖条目等结构上限不等于 HTTP 载荷上限。按接口规范入口设置总截止、下游使用剩余预算；写请求超时只查状态或按 §1 原键恢复，不以超时断定未受理。实际键保留须公布并覆盖最长重试窗口；§1 的建议不等于已冻结生产窗口。

目标报文对照（分别为两次独立的试运行意图，实际提交使用不同的幂等键）：

```json
{"input_values":{"question":"如何申请授权？"},"material_refs":[]}
```

```json
{"scope":{"kind":"NODE","node_path":["llm"]},"input_values":{"prompt":"如何申请授权？"},"material_refs":[]}
```

组件表单中的变量组装示例：旧 `{"literal":{"question":"固定问题"}}` 是常量；目标 `{"object":{"question":{"var":["start","question"]}}}` 才逐字段求值，不将变量路径当字面量。

**增量联调放行检查单：**

- [ ] 旧 1.0 报文、枚举和版本摘要不变；1.1 未声明的绑定、资源动作和跨作用域连线被拒绝。
- [ ] 组件登记并发、同键重放、不可变摘要、弃用后历史精确读取分别验证。
- [ ] 目录已发布但处理器不匹配、沙箱未就绪、员工无权、权威故障均不误报可执行。
- [ ] 两位管理员并发退出或降级不能绕过最后有效管理员保护。
- [ ] 双方有权且本次修订的已绑定依赖在目标空间可授权才可迁入；私有依赖不可授权则 `409001`，权威未知则 `503002/503003` 并按原意图对账，两者均不更新归属。迁入与保存冲突不覆盖草稿，不自动改绑或转移权限，不改写历史版本。
- [ ] 迁入/归档与 DEBUG、审批后生效及回滚竞争时只有合法顺序能提交；确认业务冲突先释放本操作门禁才回 `409001`，且原发布/调试可继续；未知不释放，旧写不能旁路，接管后旧纪元不能提交。
- [ ] 使用两个共享依赖的节点联调，其中 A 另绑定一个独立动作；A 投影包含共享依赖及独立动作，B 只含共享依赖，伪造缺失或额外键均不受理。
- [ ] 外部目标契约可接受旧整图以及 `scope:NODE`，不接受内部凭据；Definition 的 `202 ACCEPTED`、发布域受理和环境生效分别展示。
- [ ] `valid:true` 加 `ERROR` 和 `valid:false` 无 `ERROR` 均被拒绝；缺失/失效 Bearer 的 `401` 和有效但无权的 `403` 分开处理。
- [ ] 任务中心和发布宿主的专用受众不能互调，mTLS 工作负载须匹配；DEBUG 投影和准入凭据不可互换。调试 OPEN 缺委托拒绝；员工撤权后，只能依据同意图权威终态完成 CLOSED，不能继续准入。
- [ ] 两阶段独立键、同键异参 `409002`、换键改坐标 `409001`、晚到 OPEN、重复 CLOSED、已关闭 OPEN 重放及重启查证分别验证；员工、环境、版本、调试范围或发布坐标与原意图不匹配的证据不得关闭或建立墓碑。
- [ ] 注入能力批查缺项、重项、错序、非法检查值和必需沙箱 `NOT_APPLICABLE`，Definition 一律拒绝报可用；Engine 对权威未知不返回部分成功。同一 `(type,node_version)` 多摘要不得出现在同批请求；冲突输入映射 `400003`（评审候选）。
- [ ] W1 确切版本读权：核对任务中心 EXECUTION_READ/VERSION 回显的原受信 `contract_profile` 和完整原绑定；基础档不含范围，目标 DEBUG 必含原持久范围，档位不符不返回正文、不回退旧 grant。参见 Engine API §4.9A，待联签。
- [ ] 所有创建 `201` 返回所建对象 `Location`；目标契约声明的草稿或空间 `ETag` 在对应成功响应中必返，并可用于下一次该对象的条件写。
- [ ] 并发登记只一方切换同一目录修订；旧列表无 `space_id` 和旧 1.0 调试投影在滚动期可消费。
- [ ] 封存和调试投影的 1.0/1.1 分支互斥；1.1 漏锁、重复路径、错版本、缺依赖类型拒绝；跨服务通过两条摘要向量。
- [ ] 迁入/归档 409001 只携带允许的阻塞类别，409002 不带详情，503 不冒充确定阻塞。
- [ ] 归档不撤销发布、不级联终止任务；对隐藏对象不披露阻塞项标识。
- [ ] 单节点只执行目标节点；输入 Schema、材料、预算与沙箱不足时不受理。
- [ ] 调试原键、投影、派发和实际执行范围一致；撤权后旧回执不恢复权限。
- [ ] BFF、Definition、Engine、任务中心的调用身份、路由、错误码和生成契约联合核对。
- [ ] 100 项依赖完整读回；101 项拒绝校验和封存，不截断；1.0 历史版本不改写。
- [ ] 处理器或必需沙箱检查失败返回 `DISABLED`，检查权威不可用返回 `503`。
- [ ] 发布交接已确认必有下游引用，明确拒绝必有脱敏分类，未知保持待核对。
- [ ] 旧 DEBUG 整图在权威范围允许时省略 `scope` 仍可运行；目标 NODE 在授权和输入快照任一缺失或不匹配时拒绝，不能退回整图。
- [ ] 非空材料在 BFF/任务中心均返回 `400003`、无 `202` 且无受理记录；1.1 校验结果缺版本标记不进入目标响应。
- [ ] 发布证据分支错配、缺坐标、`404001` 或 `503` 均不能关闭门禁；部分环境不可判定时不生成全部为假的事实。
- [ ] Engine 重启和任务中心接管后，原 DEBUG 的 `Run.scope` 可读回；缺范围或范围不一致不创建绑定、不换键重派。
- [ ] Definition 专用发布受众＋mTLS＋原员工委托可调用唯一 `delivery-bindings` 写入口，但不能访问通用操作查询或执行非工作流发布；原控制面分支不受影响。
- [ ] 原材料可直接组装写入与查证请求；目标映射变化仍核验原绑定，同键异材料返回 `409002`。首次响应丢失后若已落 `AUTHORIZING`，lookup 回 `PENDING` 与同一 ID；重启继续查证，持久受理后才确认，只消费一次批准。
- [ ] 审批原输入按目标 Schema 校验：符合条件返回非空引用；无目标发布权、审批失效或已消费时省略；原已受理请求仍可按当前授权以原键和原请求重放。
- [ ] 发布引用覆盖 1／128 字符原样往返与空串／129 字符／非法字符拒绝；验证发布域签发、审批原输入持久化、授权读回及 Definition 原样提交和私有解析；无字段权则省略，原记录不变。
- [ ] 确切版本 GET 按已认证调用方验证响应：BFF 有设计态审阅权时可返回布局；两条 Engine 读链均拒绝响应出现任何 `layout` 值；旧任务中心 GET 投影仅供已登记的 1.0 DEBUG 整图兼容，只返回版本摘要及依赖，不返回 DSL 或布局。目标调试仅走 POST 投影，投影失败不回退；1.1 整图及任何单节点均不得走旧 GET。
- [ ] 同一员工换令牌或切换同一代理服务实例，当前授权成立时仍重放原键原回执；共享空间两名员工通过同一代理提交相同键（同参或异参）不互读回执、不触发对方键的异参冲突，各自动作仍受对象状态、ETag 和当前权限约束。
- [ ] Definition、身份域、发布域先联签原意图证明、员工及环境绑定、受众、有效期、撤权和分动作权限；查证与写入权限分离，是否可查证由权威裁决。联签及验收前不启用异步恢复路径。
- [ ] 重启及委托过期分别覆盖尚未尝试写入、已尝试且丢回执两种情况；无合法委托不投递，查证委托不能写入，未知不终结，批准最多消费一次。
- [ ] 发布域 `202`／`ACCEPTED` 后到首次生效 `OPEN` 前并发迁入或归档；完整 `LIFECYCLE` 读回须见在途，旧档回执或权威不可用时本地在途不结算。验证终态与适用生效／历史事实切换无空窗。
- [ ] 发布受理与迁入／工作流归档／空间归档分别覆盖双方先取得门禁的顺序；阻断后无新受理，受理后到权威接续期间无归档空窗。首期维护身份走在线下架和旧入口均失败，目录修订不变。
- [ ] `UNKNOWN`、`PENDING`、`404`、`503` 不重交；`ABSENT` 也必须满足 §2.10 的完整权威账本、无受理及无批准消费/在途消费、无已知下游 ID、原键有效和当前准入复验条件，才可按原键原材料重交。已知 ID 后查到 `ABSENT` 或不同 ID 保持待核对。
- [ ] 缺条件头、弱标签、通配符、列表、正确语法但错误资源或已推进的标签分别验证；错误不覆盖数据。成员创建和组件登记的 `201 Location` 匹配新资源身份，BFF 不透出内部路径。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /api/v2/workflow-node-capabilities`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/workflow-node-capabilities`
- 原文归属：2A. W3 创作台增量契约（候选，待冻结）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`bearerAuth`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |

**响应约定**

- 响应及权威映射：`200 data={registry_revision,items,next_cursor}`，由 BFF 使用受信员工委托访问 Engine 的既有 `GET /internal/v1/workflow-node-capabilities`；
- 响应及权威映射（续）：不另建目录表。
- 响应及权威映射（续）：游标绑定当前租户、环境、主体、筛选与修订，跨页漂移拒绝并重新读取，不返回混合修订。

**行为与补充说明**

- 请求：可选 `limit`（默认 50、最大 100）、`cursor`；
- 请求（续）：无正文，需当前编排资格

- 补充表来源：`openapi.workflow-w3-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-w3-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /api/v2/workflow-node-capabilities HTTP/1.1
Host: example.invalid
Authorization: Bearer <control-access-token>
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
    "registry_revision": "registry_revision_demo_001",
    "items": [],
    "next_cursor": "next_cursor_demo_001"
  }
}
```

### `POST /api/v2/workflow-definitions/{workflow_id}/validations`

**接口概要**

- 方法：`POST`
- 路径：`/api/v2/workflow-definitions/{workflow_id}/validations`
- 原文归属：2A. W3 创作台增量契约（候选，待冻结）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

- 响应及权威映射：映射 §2.6，同一 `ValidationResult`。
- 响应及权威映射（续）：DEBUG 与 RELEASE 各自校验当前动作资格；
- 响应及权威映射（续）：图诊断失败仍为 `200 valid:false`。

**行为与补充说明**

- 请求：在现有 `revision,mode` 中增量允许 `DEBUG`；
- 请求（续）：无幂等键、不启动执行

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
POST /api/v2/workflow-definitions/00000000-0000-4000-8000-000000000001/validations HTTP/1.1
Host: example.invalid
Authorization: Bearer <control-access-token>
Content-Type: application/json

{
  "revision": "1",
  "mode": "DEBUG"
}
```

### `POST /api/v2/workflow-definitions/{workflow_id}/versions`

**接口概要**

- 方法：`POST`
- 路径：`/api/v2/workflow-definitions/{workflow_id}/versions`
- 原文归属：2A. W3 创作台增量契约（候选，待冻结）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

- 响应及权威映射：映射 §2.7，返回 `201`、同一确切版本位置；
- 响应及权威映射（续）：DEBUG 快照不可变，不属于可发布候选。

**行为与补充说明**

- 请求：在现有 `revision,purpose` 中增量允许 `DEBUG`，提供 `If-Match` 与原幂等键

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `201`；响应体见本接口定义。

```http
POST /api/v2/workflow-definitions/00000000-0000-4000-8000-000000000001/versions HTTP/1.1
Host: example.invalid
Authorization: Bearer <control-access-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "revision": "1",
  "purpose": "DEBUG"
}
```

### `POST /api/v2/workflow-definitions/{workflow_id}/versions/{version_id}/debug-runs`

**接口概要**

- 方法：`POST`
- 路径：`/api/v2/workflow-definitions/{workflow_id}/versions/{version_id}/debug-runs`
- 原文归属：2A. W3 创作台增量契约（候选，待冻结）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `version_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

- 响应及权威映射：不进入 Definition 运行路径；
- 响应及权威映射（续）：BFF 交 任务中心 DEBUG 受理，`202 data={operation_id,status:"ACCEPTED",task_id}`（两 ID 独立，仅表示持久受理），`Location` 指向 `/api/v2/task-operations/{operation_id}`；
- 响应及权威映射（续）：使用既有任务、事件、成果与取消接口。

**行为与补充说明**

- 请求：Path 为两个 UUID；
- 请求（续）：`input_values` 对象，`material_refs` 可选且默认 `[]`；
- 请求（续）：必填原幂等键

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v2/workflow-definitions/00000000-0000-4000-8000-000000000001/versions/00000000-0000-4000-8000-000000000002/debug-runs HTTP/1.1
Host: example.invalid
Authorization: Bearer <control-access-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "input_values": {},
  "material_refs": []
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
Location: /api/v2/task-operations/op_demo_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "op_demo_001",
    "status": "ACCEPTED",
    "task_id": "task_demo_001"
  }
}
```

### `GET /internal/v1/workflow-components`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-components`
- 原文归属：2B.1 组件定义库

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `mode` | Query | `WORKFLOW` / `CHATFLOW` | 否 | — |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | string | 否 | 与作用域及筛选绑定的不透明游标 |

**响应约定**

- 成功与行为：`200 {registry_revision,items,next_cursor}`；
- 成功与行为（续）：当前可发现的每类型一个已发布版本，按 `type ASC`，每页重新判权。
- 成功与行为（续）：不可用但可发现的组件仍显示，且不得被标为可运行。
- 成功与行为（续）：游标固定目录修订、筛选、调用人及环境；
- 成功与行为（续）：修订漂移返回 `400003`，从第一页重读。

**行为与补充说明**

- 输入约束：`mode?,limit?,cursor?`

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-components HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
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
    "items": [],
    "next_cursor": "next_cursor_demo_001",
    "registry_revision": "registry_revision_demo_001"
  }
}
```

### `GET /internal/v1/workflow-components/{type}/versions/{node_version}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-components/{type}/versions/{node_version}`
- 原文归属：2B.1 组件定义库

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `type` | Path | string | 是 | minLength=1；maxLength=256 |
| `node_version` | Path | string | 是 | minLength=1；maxLength=256 |
| `contract_digest` | Query | `Digest` | 否 | — |

**响应约定**

- 成功与行为：`200 {registry_revision,component}`；
- 成功与行为（续）：历史版本按权限读取，Engine 只读明确版本和摘要，不取得目录枚举权；
- 成功与行为（续）：摘要不符 `409001`。

**行为与补充说明**

- 输入约束：Engine 必须提供 `contract_digest`，BFF 可选

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-components/type_demo_001/versions/node_version_demo_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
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
    "registry_revision": "registry_revision_demo_001",
    "component": {
      "name": "示例内容",
      "category": "category_demo_001",
      "description": "description_demo_001",
      "modes": [
        "WORKFLOW"
      ],
      "config_schema": {},
      "input_schema": {},
      "output_schema": {},
      "control_ports": {
        "inputs": [],
        "outputs": [],
        "rules": []
      },
      "ui_schema": {},
      "resource_bindings": [],
      "execution": {
        "handler": "handler_demo_001",
        "single_node_debug": false,
        "requires_node_sandbox": false,
        "side_effect": "NONE",
        "behavior": "behavior_demo_001",
        "failure_policy": "failure_policy_demo_001",
        "recovery_policy": "recovery_policy_demo_001"
      },
      "evidence_ref": "evidence_ref_demo_001",
      "type": "type_demo_001",
      "node_version": "node_version_demo_001",
      "contract_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "state": "PUBLISHED"
    }
  }
}
```

### `GET /internal/v1/workflow-components/{type}/versions/{node_version}/availability`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-components/{type}/versions/{node_version}/availability`
- 原文归属：2B.1 组件定义库

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `type` | Path | string | 是 | minLength=1；maxLength=256 |
| `node_version` | Path | string | 是 | minLength=1；maxLength=256 |
| `contract_digest` | Query | `Digest` | 是 | — |

**响应约定**

- 成功与行为：`200 {registry_revision,engine_revision,availability,sandbox_required,checks}`。
- 成功与行为（续）：目录、处理器、环境、授权必须分别给 `PASS/FAIL`；
- 成功与行为（续）：沙箱是否必需由确切声明及安全策略推导，不由调用方传入，所有代码组件均须检查。
- 成功与行为（续）：`sandbox_required:true` 仅接受沙箱 `PASS/FAIL`，`false` 只接受 `NOT_APPLICABLE`。
- 成功与行为（续）：任一检查失败则 `DISABLED`，所有必需项通过才 `AVAILABLE`；
- 成功与行为（续）：权威未知返回 `503002/503003`。
- 成功与行为（续）：不代表某一 DSL 所绑定资源已获授权。

**行为与补充说明**

- 输入约束：`contract_digest` 必填；
- 输入约束（续）：环境从受信请求上下文取

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/workflow-components/type_demo_001/versions/node_version_demo_001/availability?contract_digest=sha256%3Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
```

**响应示例：不要求沙箱且所有必要检查通过**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "registry_revision": "registry_revision_demo_001",
    "engine_revision": "engine_revision_demo_001",
    "availability": "AVAILABLE",
    "sandbox_required": false,
    "checks": {
      "catalog": "PASS",
      "handler": "PASS",
      "environment": "PASS",
      "sandbox": "NOT_APPLICABLE",
      "authorization": "PASS"
    }
  }
}
```

### `PUT /internal/v1/workflow-components/{type}/versions/{node_version}`

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/workflow-components/{type}/versions/{node_version}`
- 原文归属：2B.1 组件定义库

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `type` | Path | string | 是 | minLength=1；maxLength=256 |
| `node_version` | Path | string | 是 | minLength=1；maxLength=256 |
| `expected_registry_revision` | Body | string | 是 | minLength=1；maxLength=256 |
| `declaration` | Body | `ComponentDeclaration` | 是 | — |

**响应约定**

- 成功与行为：`201`，`Location: /internal/v1/workflow-components/{type}/versions/{node_version}` 指向新登记的确切版本；
- 成功与行为（续）：凭证据登记即发布。
- 成功与行为（续）：同一目录事务比较修订、插入不可变版本、切换当前指针并推进修订。
- 成功与行为（续）：版本占用或修订冲突 `409001`，不插入半成功条目；
- 成功与行为（续）：同键重放仍返回原结果。
- 成功与行为（续）：维护身份可读取同域目录的当前修订，不取得员工可用性权限。

**行为与补充说明**

- 输入约束：`Idempotency-Key`；
- 输入约束（续）：`{expected_registry_revision,declaration:ComponentDeclaration}`

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PUT /internal/v1/workflow-components/type_demo_001/versions/node_version_demo_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <component-maintenance-service-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "expected_registry_revision": "expected_registry_revision_demo_001",
  "declaration": {
    "name": "示例内容",
    "category": "category_demo_001",
    "description": "description_demo_001",
    "modes": [
      "WORKFLOW"
    ],
    "config_schema": {},
    "input_schema": {},
    "output_schema": {},
    "control_ports": {
      "inputs": [],
      "outputs": [],
      "rules": []
    },
    "ui_schema": {},
    "resource_bindings": [],
    "execution": {
      "handler": "handler_demo_001",
      "single_node_debug": false,
      "requires_node_sandbox": false,
      "side_effect": "NONE",
      "behavior": "behavior_demo_001",
      "failure_policy": "failure_policy_demo_001",
      "recovery_policy": "recovery_policy_demo_001"
    },
    "evidence_ref": "evidence_ref_demo_001"
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: demo_001
Location: /internal/v1/workflow-components/type_demo_001/versions/node_version_demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "registry_revision": "registry_revision_demo_001",
    "component": {
      "name": "示例内容",
      "category": "category_demo_001",
      "description": "description_demo_001",
      "modes": [
        "WORKFLOW"
      ],
      "config_schema": {},
      "input_schema": {},
      "output_schema": {},
      "control_ports": {
        "inputs": [],
        "outputs": [],
        "rules": []
      },
      "ui_schema": {},
      "resource_bindings": [],
      "execution": {
        "handler": "handler_demo_001",
        "single_node_debug": false,
        "requires_node_sandbox": false,
        "side_effect": "NONE",
        "behavior": "behavior_demo_001",
        "failure_policy": "failure_policy_demo_001",
        "recovery_policy": "recovery_policy_demo_001"
      },
      "evidence_ref": "evidence_ref_demo_001",
      "type": "type_demo_001",
      "node_version": "node_version_demo_001",
      "contract_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "state": "PUBLISHED"
    }
  }
}
```

### `POST /internal/v1/workflow-components/{type}/versions/{node_version}/deprecations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-components/{type}/versions/{node_version}/deprecations`
- 原文归属：2B.1 组件定义库

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `type` | Path | string | 是 | minLength=1；maxLength=256 |
| `node_version` | Path | string | 是 | minLength=1；maxLength=256 |
| `reason` | Body | string | 是 | minLength=1；maxLength=1024 |
| `expected_registry_revision` | Body | string | 是 | minLength=1；maxLength=256 |

**响应约定**

- 成功与行为：**仅保留目标契约，首期不装配、不授予调用权限。
- 成功与行为（续）：** 待[定义服务 §3](<../../01-现行技术方案/大树工作流定义服务技术方案-正式版-V1.0.md>)门禁验收后，`200` 标记 `DEPRECATED`；
- 成功与行为（续）：若为当前版本清除指针，不回退旧版；
- 成功与行为（续）：修订冲突 `409001`。

**行为与补充说明**

- 输入约束：`Idempotency-Key`；
- 输入约束（续）：`reason,expected_registry_revision`

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-components/type_demo_001/versions/node_version_demo_001/deprecations HTTP/1.1
Host: example.invalid
Authorization: Bearer <component-maintenance-service-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "reason": "示例内容",
  "expected_registry_revision": "expected_registry_revision_demo_001"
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
    "registry_revision": "registry_revision_demo_001",
    "component": {
      "name": "示例内容",
      "category": "category_demo_001",
      "description": "description_demo_001",
      "modes": [
        "WORKFLOW"
      ],
      "config_schema": {},
      "input_schema": {},
      "output_schema": {},
      "control_ports": {
        "inputs": [],
        "outputs": [],
        "rules": []
      },
      "ui_schema": {},
      "resource_bindings": [],
      "execution": {
        "handler": "handler_demo_001",
        "single_node_debug": false,
        "requires_node_sandbox": false,
        "side_effect": "NONE",
        "behavior": "behavior_demo_001",
        "failure_policy": "failure_policy_demo_001",
        "recovery_policy": "recovery_policy_demo_001"
      },
      "evidence_ref": "evidence_ref_demo_001",
      "type": "type_demo_001",
      "node_version": "node_version_demo_001",
      "contract_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "state": "PUBLISHED"
    }
  }
}
```

### `PUT /internal/v1/workflow-spaces/personal`

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/workflow-spaces/personal`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 机器契约未声明显式请求参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：无正文，原幂等键；
- 请求与成功（续）：`200 Space` 和 `ETag`
- 调用资格、约束：BFF 首次进入时调用；
- 调用资格、约束（续）：同企业员工唯一，普通 GET 不初始化；
- 调用资格、约束（续）：不提供独立用户管理 UI。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PUT /internal/v1/workflow-spaces/personal HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "space-demo-1"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "space_id": "00000000-0000-4000-8000-000000000001",
    "kind": "PERSONAL",
    "status": "ACTIVE",
    "name": "示例内容",
    "description": "description_demo_001",
    "revision": "1",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### `GET /internal/v1/workflow-spaces`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-spaces`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `status` | Query | `ACTIVE` / `ARCHIVED` | 否 | default=ACTIVE |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | string | 否 | 与作用域及筛选绑定的不透明游标 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`status?,limit?,cursor?`；
- 请求与成功（续）：`200 SpacePage`
- 调用资格、约束：默认 ACTIVE，列表按 `(updated_at,space_id) DESC`，只读当前可见空间。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-spaces HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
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
    "items": [],
    "next_cursor": "next_cursor_demo_001"
  }
}
```

### `POST /internal/v1/workflow-spaces`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-spaces`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `name` | Body | string | 是 | minLength=1；maxLength=256 |
| `description` | Body | string | 否 | maxLength=1024 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`name,description?`；
- 请求与成功（续）：`201 Space`、`Location`、`ETag`
- 调用资格、约束：企业级创建权；
- 调用资格、约束（续）：同事务创建共享空间和首位管理员。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-spaces HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "name": "示例内容"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: demo_001
Location: /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001
ETag: "space-demo-1"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "space_id": "00000000-0000-4000-8000-000000000001",
    "kind": "SHARED",
    "status": "ACTIVE",
    "name": "示例内容",
    "description": "description_demo_001",
    "revision": "1",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### `GET /internal/v1/workflow-spaces/{space_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-spaces/{space_id}`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `space_id` | Path | `UUID` | 是 | format=uuid |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`200 Space`、`ETag`
- 调用资格、约束：当前访问权；
- 调用资格、约束（续）：归档记录仅供可授权管理员查看。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "space-demo-1"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "space_id": "00000000-0000-4000-8000-000000000001",
    "kind": "PERSONAL",
    "status": "ACTIVE",
    "name": "示例内容",
    "description": "description_demo_001",
    "revision": "1",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### `PATCH /internal/v1/workflow-spaces/{space_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/workflow-spaces/{space_id}`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |
| `If-Match` | string | 是 | 只接受单个带双引号的强 ETag；不接受弱标签、通配符或列表。只可使用本操作指定的草稿或空间资源的标签；不能跨资源类型或 ID。非法格式/缺头 400；格式合法但不匹配 412。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `space_id` | Path | `UUID` | 是 | format=uuid |
| `name` | Body | string | 否 | minLength=1；maxLength=256 |
| `description` | Body | string | 否 | maxLength=1024 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`name?,description?` 至少一项；
- 请求与成功（续）：`200 Space`、新 `ETag`
- 调用资格、约束：空间管理员，强 ETag；
- 调用资格、约束（续）：`description:""` 清空。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。

**请求示例**

```http
PATCH /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "space-demo-1"
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "space-demo-2"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "space_id": "00000000-0000-4000-8000-000000000001",
    "kind": "PERSONAL",
    "status": "ACTIVE",
    "name": "示例内容",
    "description": "description_demo_001",
    "revision": "1",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### `POST /internal/v1/workflow-spaces/{space_id}/archives`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-spaces/{space_id}/archives`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |
| `If-Match` | string | 是 | 只接受单个带双引号的强 ETag；不接受弱标签、通配符或列表。只可使用本操作指定的草稿或空间资源的标签；不能跨资源类型或 ID。非法格式/缺头 400；格式合法但不匹配 412。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `space_id` | Path | `UUID` | 是 | format=uuid |
| `reason` | Body | string | 是 | minLength=1；maxLength=1024 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`reason`，强 ETag；
- 请求与成功（续）：`200 Space`、新 `ETag`
- 调用资格、约束：管理员；
- 调用资格、约束（续）：无未归档应用、生效发布、在途试运行/发布。
- 调用资格、约束（续）：与新建、迁入串行；
- 调用资格、约束（续）：不级联删除或停用。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001/archives HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "space-demo-1"
Content-Type: application/json

{
  "reason": "示例内容"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "space-demo-2"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "space_id": "00000000-0000-4000-8000-000000000001",
    "kind": "PERSONAL",
    "status": "ACTIVE",
    "name": "示例内容",
    "description": "description_demo_001",
    "revision": "1",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### `GET /internal/v1/workflow-spaces/{space_id}/members`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-spaces/{space_id}/members`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `space_id` | Path | `UUID` | 是 | format=uuid |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |
| `cursor` | Query | string | 否 | 与作用域及筛选绑定的不透明游标 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`limit?,cursor?`；
- 请求与成功（续）：`200 MemberPage`
- 调用资格、约束：管理员；
- 调用资格、约束（续）：按 `member_ref ASC`，游标绑定空间修订和当前授权。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001/members HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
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
    "items": [],
    "next_cursor": "next_cursor_demo_001"
  }
}
```

### `POST /internal/v1/workflow-spaces/{space_id}/members`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-spaces/{space_id}/members`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |
| `If-Match` | string | 是 | 只接受单个带双引号的强 ETag；不接受弱标签、通配符或列表。只可使用本操作指定的草稿或空间资源的标签；不能跨资源类型或 ID。非法格式/缺头 400；格式合法但不匹配 412。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `space_id` | Path | `UUID` | 是 | format=uuid |
| `member_ref` | Body | `Ref` | 是 | minLength=1；maxLength=256 |
| `role` | Body | `ADMIN` / `EDITOR` / `RUNNER` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`member_ref,role`，强 ETag；
- 请求与成功（续）：`201 Member`、新空间 `ETag`、指向新成员关系的 `Location: /internal/v1/workflow-spaces/{space_id}/members/{member_ref}`
- 调用资格、约束：管理员；
- 调用资格、约束（续）：只接纳本企业有效员工，重复关系 `409001`。
- 调用资格、约束（续）：BFF 改写为相同后缀的 `/api/v2` URI；
- 调用资格、约束（续）：不新增成员详情 GET，列表仍用于读回。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001/members HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "space-demo-1"
Content-Type: application/json

{
  "member_ref": "member_ref_demo_001",
  "role": "ADMIN"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: demo_001
ETag: "space-demo-2"
Location: /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001/members/member_ref_demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "member_ref": "member_ref_demo_001",
    "role": "ADMIN",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### `PATCH /internal/v1/workflow-spaces/{space_id}/members/{member_ref}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/workflow-spaces/{space_id}/members/{member_ref}`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |
| `If-Match` | string | 是 | 只接受单个带双引号的强 ETag；不接受弱标签、通配符或列表。只可使用本操作指定的草稿或空间资源的标签；不能跨资源类型或 ID。非法格式/缺头 400；格式合法但不匹配 412。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `space_id` | Path | `UUID` | 是 | format=uuid |
| `member_ref` | Path | `Ref` | 是 | minLength=1；maxLength=256 |
| `role` | Body | `ADMIN` / `EDITOR` / `RUNNER` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`role`，强 ETag；
- 请求与成功（续）：`200 Member`、新空间 `ETag`
- 调用资格、约束：管理员；
- 调用资格、约束（续）：禁止降级最后一位有效管理员。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PATCH /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001/members/member_ref_demo_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "space-demo-1"
Content-Type: application/json

{
  "role": "ADMIN"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "space-demo-2"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "member_ref": "member_ref_demo_001",
    "role": "ADMIN",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### `DELETE /internal/v1/workflow-spaces/{space_id}/members/{member_ref}`

**接口概要**

- 方法：`DELETE`
- 路径：`/internal/v1/workflow-spaces/{space_id}/members/{member_ref}`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |
| `If-Match` | string | 是 | 只接受单个带双引号的强 ETag；不接受弱标签、通配符或列表。只可使用本操作指定的草稿或空间资源的标签；不能跨资源类型或 ID。非法格式/缺头 400；格式合法但不匹配 412。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `space_id` | Path | `UUID` | 是 | format=uuid |
| `member_ref` | Path | `Ref` | 是 | minLength=1；maxLength=256 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：无正文，强 ETag；
- 请求与成功（续）：`200 Space`、新空间 `ETag`
- 调用资格、约束：管理员；
- 调用资格、约束（续）：禁止移除最后一位有效管理员；
- 调用资格、约束（续）：同一幂等规则。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
DELETE /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001/members/member_ref_demo_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "space-demo-1"
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "space-demo-2"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "space_id": "00000000-0000-4000-8000-000000000001",
    "kind": "PERSONAL",
    "status": "ACTIVE",
    "name": "示例内容",
    "description": "description_demo_001",
    "revision": "1",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```

### `POST /internal/v1/workflow-spaces/{space_id}/departures`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-spaces/{space_id}/departures`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |
| `If-Match` | string | 是 | 只接受单个带双引号的强 ETag；不接受弱标签、通配符或列表。只可使用本操作指定的草稿或空间资源的标签；不能跨资源类型或 ID。非法格式/缺头 400；格式合法但不匹配 412。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `space_id` | Path | `UUID` | 是 | format=uuid |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：无正文，强 ETag；
- 请求与成功（续）：`200 {space_id}`，不回传已失权的空间详情
- 调用资格、约束：当前成员退出本人，最后一位有效管理员须先交接；
- 调用资格、约束（续）：退出成功后的重放仅在仍获操作回执访问权时返回原回执，否则 `403001/404001`。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-spaces/00000000-0000-4000-8000-000000000001/departures HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "space-demo-1"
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
    "space_id": "00000000-0000-4000-8000-000000000001"
  }
}
```

### `POST /internal/v1/workflow-definitions/{workflow_id}/space-transfers`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/space-transfers`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |
| `If-Match` | string | 是 | 只接受单个带双引号的强 ETag；不接受弱标签、通配符或列表。只可使用本操作指定的草稿或空间资源的标签；不能跨资源类型或 ID。非法格式/缺头 400；格式合法但不匹配 412。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |
| `target_space_id` | Body | `UUID` | 是 | format=uuid |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`target_space_id`，草稿强 ETag；
- 请求与成功（续）：`200 Draft`、新草稿 `ETag`
- 调用资格、约束：源转移权＋目标接收权；
- 调用资格、约束（续）：仅个人到共享，未正式发布且无在途发布或试运行；
- 调用资格、约束（续）：当前草稿依赖须在目标空间可授权，不迁移资源授权。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/space-transfers HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "draft-demo-1"
Content-Type: application/json

{
  "target_space_id": "00000000-0000-4000-8000-000000000002"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "etag-demo-2"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "name": "示例内容",
    "owner_ref": "owner_ref_demo_001",
    "status": "ACTIVE",
    "updated_at": "2026-12-26T12:00:00Z",
    "dsl": {
      "workflow_id": "00000000-0000-4000-8000-000000000001",
      "schema_version": "1.0",
      "inputs": {},
      "outputs": {},
      "policy": {},
      "nodes": [],
      "edges": []
    },
    "layout": {},
    "revision": "2",
    "space_id": "00000000-0000-4000-8000-000000000002",
    "draft_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

### `POST /internal/v1/workflow-definitions/{workflow_id}/archives`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-definitions/{workflow_id}/archives`
- 原文归属：2B.2 空间、成员、应用迁入及归档

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`ServiceBearer`。 |
| `X-Request-ID` | string | 否 | 调用方请求标识，缺失或不合法则生成新值 |
| `traceparent` | string | 否 | W3C 父上下文，有效时接续 Trace ID 并生成本跳 Span ID，否则创建新链 |
| `tracestate` | string | 否 | 仅随有效父上下文处理，本评审实现无批准供应商状态处理器故不透传 |
| `Idempotency-Key` | string | 是 | 以可信租户、环境、业务调用方及操作类型划分键域。员工代办使用原员工与代理服务的稳定主体组合， 不按令牌、会话或实例划分；专用内部调用使用稳定服务主体，并校验门禁业务坐标。重放先复核当前授权。 |
| `If-Match` | string | 是 | 只接受单个带双引号的强 ETag；不接受弱标签、通配符或列表。只可使用本操作指定的草稿或空间资源的标签；不能跨资源类型或 ID。非法格式/缺头 400；格式合法但不匹配 412。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Path | `UUID` | 是 | format=uuid |
| `reason` | Body | string | 是 | minLength=1；maxLength=1024 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求与成功：`reason`，草稿强 ETag；
- 请求与成功（续）：`200 Receipt`、新草稿 `ETag`
- 调用资格、约束：定义归档权；
- 调用资格、约束（续）：首期要求已由发布域停用生效发布，并且没有在途发布/调试。
- 调用资格、约束（续）：归档不承担撤销、取消、回滚或物理删除。

- 补充表来源：`openapi.workflow-definition.target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-definition.target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-definitions/00000000-0000-4000-8000-000000000001/archives HTTP/1.1
Host: example.invalid
Authorization: Bearer <bff-service-credential-with-verified-employee-delegation>
Idempotency-Key: example-request-0001
If-Match: "draft-demo-1"
Content-Type: application/json

{
  "reason": "示例内容"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
ETag: "draft-demo-2"
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "00000000-0000-4000-8000-000000000001",
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "kind": "CREATE",
    "state": "PENDING",
    "downstream_ref": "downstream_ref_demo_001",
    "created_at": "2026-12-26T12:00:00Z",
    "updated_at": "2026-12-26T12:00:00Z"
  }
}
```
