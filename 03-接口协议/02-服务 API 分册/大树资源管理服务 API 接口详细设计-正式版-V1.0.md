# 大树资源管理服务 API 接口详细设计-正式版-V1.0

**文档状态：正式版 V1.0（2026-12-28 按项目确认转正式版，仅为资源管理服务 API 的设计定稿）。** 本文是 `dashu-resource` 的 HTTP 契约主分册，依据[总体技术方案 V3.5](<../../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>) §3、图 2A、§5.4、§11.1 和[资源管理服务技术方案 V1.0](<../../01-现行技术方案/大树资源管理服务技术方案-正式版-V1.0.md>)，共同遵循[领域服务 API 公共约定](<大树领域服务 API 公共约定-正式版-V1.0.md>)与[正式控制面 API V1.0.10](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。原节号、§2 宿主 API 清单、§3 模块附件索引与逐接口定义索引保留，字段及报文唯一正文仍归三份模块附件；本版作为后续实现、联签与验收的现行设计基线。技术主方案已批准，不等于私有 API、增量字段或运行时适配已冻结。

**定稿范围与启用状态（本节为全篇状态解释的权威）：**

| 范围 | 定稿状态 | 启用约束 |
|---|---|---|
| §1 统一入口、鉴权与边界；§2 宿主 API 清单（40 项：资源目录 14／发布 18／评测 8，通用诊断另计）；§3 模块字段与报文归属；§4 公开映射与调用边界；§5 核心 API 走查；§7 验收与冻结条件及逐接口定义索引 | 纳入正式 V1.0 设计基线；29 项可在资源宿主现有三个 OpenAPI 评审文件核对，评测和发布交接共 11 项以模块附件为准、待补机器可读 Schema | 所有私有操作不能仅凭清单认定实际路由已注册；实际身份、受众、权限动作与持久权威仍待联合冻结，[九项待补机器稿与逐接口线规送审清单](<../../openspec/changes/archive/2026-12-28-resource-manager-api/design.md#九项待补机器稿与逐接口线规送审清单>)仍待完成 |
| 三份模块附件（资源目录、发布、AI 评测） | 字段及报文唯一正文仍归对应附件，附件保持 V1.0（评审稿） | 同宿主只有一个私有业务 HTTP 监听，不为每个模块配置独立地址；写命令的 `Idempotency-Key`、适用强 ETag、源字段、枚举及拒绝报文以详细附件为准 |
| §6 本轮增量提案、[RS1–RS8 送审口径](<../../openspec/changes/archive/2026-12-28-resource-manager-api/design.md#推荐决定rs1rs8送审口径不是签认>)与 RM-G1–RM-G5 门禁 | 增量提案不计入 §2；RS1–RS8 为设计侧收敛的送审口径，不是责任域签认；11 项候选默认关闭 | [阶段边界与门禁移交](<../../openspec/changes/archive/2026-12-28-resource-manager-api/design.md#阶段边界与门禁移交>)为 `GATE_PENDING`，移交 ≠ 解除 ≠ 启用；doc-only 归档不关闭门禁，增量规格未并入 `openspec/specs/` |
| 控制面公开 `/api/v2` V1.0.10（26 项公开映射） | 按既有正式协议不变，仅作公开投影核验 | 未联签不投影到公开控制面；不新增公开路由或正式操作 |

本次定版不改变 §1–§7 及逐接口定义索引的既有正文、40 项宿主目录、26 项公开映射、字段与示例，不改变三份模块附件的评审稿状态、公共约定、控制面 V1.0.10 及已归档的 `resource-manager-api` 设计侧收敛材料；已明确的设计不因待联签标记重新选择目标协议。设计定稿不代表责任域联签、契约冻结、候选启用、路由注册、真实联验或生产放行。实质性接口变更须另行评审并通过 OpenSpec 管理。

## 1. 统一入口、鉴权与边界

地址按总体方案 §11.1 落在 `dashu-resource`；同宿主只有一个私有业务 HTTP 监听，不为每个模块配置独立地址。员工经 BFF，运行方凭窄工作负载受众；宿主受众与领域动作同时核验，租户、环境、主体来自可信身份。组内应用端口实际执行与外部 API 同一业务验证，不调用自己的 HTTP；不得跨模块访问仓储或跳过原幂等/条件写。

资源、发布和评测在同一宿主上注册，按模块动作隔离。`GET /catalog` 使用独立运行受众（不增加 `/internal/v1` 前缀），不是管理员目录；包字节从技术入口取。当前发布代次及批准消费由发布模块维护，评测只提交证据。

- 私有接口默认 `/internal/v1`，`GET /catalog` 等原生特殊入口按各自线规。成功/错误为平台三字段信封，真实 HTTP 状态、`X-Request-ID`、`Cache-Control: no-store`、401/405 和条件头遵循公共约定。201/202 的 `Location` 按具体契约指向持久创建的对象或已受理操作的权威查询入口；本宿主的操作与外部审批对象须区分。不能伪造 ID 或将 202 当执行成功。
- 写命令 `Idempotency-Key`、适用强 ETag、源字段、枚举及拒绝报文以详细附件为准；未知结果沿原键查证。同一宿主的 `GET /internal/v1/diagnostic-links?domain=...` 为单一诊断入口，按逻辑模块精确验权，不聚合扫库。

## 2. 宿主 API 清单

下表按方法和路径列出 **40 项宿主操作**：资源目录 14 项，发布 18 项，评测 8 项；通用诊断另计。其中 29 项可在资源宿主现有三个 OpenAPI 评审文件中核对，评测和发布交接共 11 项以模块附件为准、待补机器可读 Schema。§6 为本轮额外的待评审提案。所有私有操作均不能仅凭此清单认定实际路由已注册。

| 所属模块 | 方法与目标路径 | 契约状态 | 现有操作标识（如有） |
|---|---|---|---|
| 资源目录 | `GET /internal/v1/resources` | 原评审迁移 | `listResources` |
| 资源目录 | `POST /internal/v1/resources` | 原评审迁移 | `createResource` |
| 资源目录 | `GET /internal/v1/resources/{resource_id}` | 原评审迁移 | `getResource` |
| 资源目录 | `PATCH /internal/v1/resources/{resource_id}` | 原评审迁移 | `editResource` |
| 资源目录 | `POST /internal/v1/resources/{resource_id}/transfers` | 原评审迁移 | `requestResourceTransfer` |
| 资源目录 | `POST /internal/v1/resources/{resource_id}/transfer-fulfillments` | 原评审迁移 | `fulfillResourceTransfer` |
| 资源目录 | `GET /internal/v1/resources/{resource_id}/relations` | 原评审迁移 | `listRelations` |
| 资源目录 | `GET /internal/v1/versions/{version_id}/dependencies` | 原评审迁移 | `resolveSealedDependencies` |
| 资源目录 | `GET /catalog` | 独立运行受众；目标 `HARNESS` / `WORKFLOW`，旧 `DIFY` 独立兼容；实时重验后才比较 ETag | `getRuntimeCatalog` |
| 资源目录 | `GET /internal/v1/resources/{resource_id}/versions` | 原评审迁移 | `listAuthorizedResourceVersions` |
| 资源目录 | `POST /internal/v1/resources/{resource_id}/versions` | 原评审迁移 | `createAuthorizedResourceVersion` |
| 资源目录 | `GET /internal/v1/resources/{resource_id}/versions/{version_id}` | 原评审迁移 | `getAuthorizedResourceVersion` |
| 资源目录 | `PATCH /internal/v1/resources/{resource_id}/versions/{version_id}` | 原评审迁移 | `editAuthorizedResourceVersion` |
| 资源目录 | `POST /internal/v1/resources/{resource_id}/versions/{version_id}/seal` | 原评审迁移 | `sealAuthorizedResourceVersion` |
| 发布 | `GET /internal/v1/delivery-bindings` | 原评审迁移 | `listBindings` |
| 发布 | `POST /internal/v1/delivery-bindings` | 原评审迁移 | `createBinding` |
| 发布 | `GET /internal/v1/delivery-bindings/{binding_id}` | 原评审迁移 | `getBinding` |
| 发布 | `GET /internal/v1/delivery-bindings/{binding_id}/versions` | 原评审迁移 | `listBindingVersions` |
| 发布 | `POST /internal/v1/delivery-bindings/{binding_id}/versions` | 原评审迁移 | `createBindingVersion` |
| 发布 | `GET /internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}` | 原评审迁移 | `getBindingVersion` |
| 发布 | `PATCH /internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}` | 原评审迁移 | `editBindingVersion` |
| 发布 | `POST /internal/v1/delivery-bindings/{binding_id}/plans/preview` | 原评审迁移 | `previewPlan` |
| 发布 | `POST /internal/v1/delivery-bindings/{binding_id}/submissions` | 原评审迁移 | `submitPlan` |
| 发布 | `POST /internal/v1/delivery-bindings/{binding_id}/operations` | 原评审迁移 | `startPublication` |
| 发布 | `GET /internal/v1/operations` | 原评审迁移 | `listOperations` |
| 发布 | `GET /internal/v1/operations/{operation_id}` | 原评审迁移 | `getOperation` |
| 发布 | `POST /internal/v1/operations/{operation_id}/reconciliations` | 原评审迁移 | `reconcileOperation` |
| 发布 | `POST /internal/v1/delivery-bindings/{binding_id}/blocks` | 原评审迁移 | `blockBinding` |
| 发布 | `GET /internal/v1/delivery-bindings/{binding_id}/submissions/{approval_id}` | 原评审迁移 | `readDeliverySubmissionReceipt` |
| AI 评测 | `POST /internal/v1/evaluation-datasets` | 新私有候选 | `—` |
| AI 评测 | `GET /internal/v1/evaluation-datasets/{dataset_id}` | 新私有候选 | `—` |
| AI 评测 | `POST /internal/v1/evaluation-policies` | 新私有候选 | `—` |
| AI 评测 | `GET /internal/v1/evaluation-policies/{policy_id}` | 新私有候选 | `—` |
| AI 评测 | `POST /internal/v1/evaluation-runs` | 新私有候选 | `—` |
| AI 评测 | `GET /internal/v1/evaluation-runs/{run_id}` | 新私有候选 | `—` |
| AI 评测 | `POST /internal/v1/evaluation-runs/{run_id}/results` | 新私有候选 | `—` |
| AI 评测 | `GET /internal/v1/evaluation-evidence/{evidence_id}` | 新私有候选 | `—` |
| 发布 | `GET /internal/v1/active-bindings` | 交接增量候选 | `—` |
| 发布 | `POST /internal/v1/workflow-publication-targets/resolve` | 交接增量候选 | `—` |
| 发布 | `POST /internal/v1/workflow-publication-operations/lookup` | 交接增量候选 | `—` |

## 3. 模块字段与报文（唯一详细正文）

- [AI 评测详细字段、固定报文、错误与恢复](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)
- [发布详细字段、固定报文、错误与恢复](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)
- [资源目录详细字段、固定报文、错误与恢复](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)

现有机器可读契约位于 `dashu-ai-services/resource/dashu-resource/`：`openapi.resource-catalog-v1-review.yaml`（目录及运行快照）、`openapi.resource-versions-v1-review.yaml`（版本与封存）、`openapi.delivery-v1-review.yaml`（绑定及发布）。上述文件覆盖的目标路径，联调按目标路径与对应 Schema 核对；旧 `/bindings` 等历史报文只用于迁移，不作为新客户端实现依据。若目标 Schema 与本文增量提案有差异，列入冻结清单，不静默变更基线。

同宿主模块附件不是独立服务协议，也不各自生成连接地址或注册独立网关。在正式 API 冻结时按本清单装配统一宿主路由及 OpenAPI；已有 OpenAPI 的 Schema 与相应附件同步，未冻结的候选逐项核对调用身份、权限动作、错误码、Location 及恢复。旧 Governance 三项 Dify 专属操作不得迁入。

## 4. 公开映射与调用边界

下表只列正式公开基线已登记的目标映射。私有目标中的逻辑模块 `dashu-delivery` 仍由 `dashu-resource` 宿主装配。公开地址前缀为 `/api/v2`，私有地址前缀为 `/internal/v1`；BFF 按操作重写目标，不透传凭据和未经映射的 `Location`。

| 正式公开消费者 | 私有目标 | 操作数 | 边界 |
|---|---|---:|---|
| `/api/v2/resources` 下登记、列表、详情、编辑、转交、交接确认、关系与版本读取/编辑 | 同方法、同业务路径，替换前缀 | 11 | 转交与负责人集合变更不等价 |
| `POST /api/v2/resources/{resource_id}/versions/{version_id}/submissions` | `POST /internal/v1/resources/{resource_id}/versions/{version_id}/seal` | 1 | 封存与发布是两件事；不能把前端提交视为已经发布 |
| `/api/v2/delivery-bindings` 下绑定、版本、预览、提交、开始发布和停用 | 同方法、同业务路径，替换前缀 | 11 | 不对公开控制面另增旧 `/bindings` 别名 |
| `/api/v2/operations` 下列表、详情及对账 | 同方法、同业务路径，替换前缀 | 3 | 发布模块持有原操作及逐目标回执；对账不是新发布 |

合计 **26 项正式公开操作**映射到资源宿主；这只是正式公开基线的映射，不代表私有目标已接线。私有 `GET /internal/v1/delivery-bindings/{binding_id}/submissions/{approval_id}` 不新增对应公开入口。

`GET /catalog` 使用独立运行受众，不经公开控制面，也不等同于管理员列表。`GET /internal/v1/active-bindings` 是特定调用方按资源和环境查询实际生效绑定的交接候选，不替代目录快照。其余专用查证、评测及诊断按各自授权和范围开放，不能从公开的 `operation_id` 推导私有服务访问权。`/mcp`、模型推理、下载及知识访问不经本服务代理。

## 5. 核心 API 走查

### 5.1 MCP：登记、封存、批准、发布与运行

![API 图 1：经控制面登记、审批、按原操作发布并运行](../../01-现行技术方案/配图/资源管理API调用链.png)

| 调用 | 输入与前置条件 | 响应及客户端行为 |
|---|---|---|
| `POST /internal/v1/resources` | `kind=MCP`，`key`、`name`、`owner_ref`、`risk_level`、`initial_manifest`；写入键必填。MCP 清单只接受核准的技术引用和工具范围；不接收密钥原文。 | `201`，`Location` 指资源详情；仅登记到此结束，不预取、不再创建草稿。 |
| `GET /internal/v1/resources/{resource_id}/versions`（按需） | 仅续办缺少可信版本 ID 时查询、确认并选定版本。 | 不能从列表顺序或唯一可见项推断初稿；标识冲突或无权停止。 |
| `GET /internal/v1/resources/{resource_id}/versions/{version_id}` | 现行续办先定位；联签后有 `X-Initial-Version-ID` 可直读。 | 核对资源、版本、`DRAFT`、内容和强 ETag；完整新增或编辑回执可直接复用。 |
| `POST /internal/v1/resources/{resource_id}/versions/{version_id}/seal` | 读取确切版本后携带其强 `If-Match`、`Idempotency-Key`，正文 `{"reason":"确认封存此版本"}`。 | `200` 表示封存应答；核对确切版本、摘要及依赖；独立登记审批适用时须先确认批准；陈旧修订拒绝，不得改用当前最新版本重提。 |
| `POST /internal/v1/delivery-bindings/{binding_id}/plans/preview` | `input` 指定动作、资源版本、绑定版本、适用证据和原因；是只读 POST，不送幂等键。 | `200`，展示计划摘要、目标及当前代次；不建审批、不发布。 |
| `POST /internal/v1/delivery-bindings/{binding_id}/submissions` | `Idempotency-Key`；`submission` 包含 `input`、`input_digest`、`preview_digest`、`expected_generation`。首次核验预览并封存适用绑定草稿，用预览摘要和代次约束提交，不用 `If-Match` 替代。 | `201`，返回原审批对象；审批权威核办理资格与计划，不以批准回执展示已生效。 |
| `POST /internal/v1/delivery-bindings/{binding_id}/operations` | `publication` 包含审批 ID、动作、资源版本、绑定版本、输入摘要和预期代次；获批后核对 77/77A 原材料，由授权发布员确认；不重做预览。写入键及请求头见候选 Schema。 | 批准绑定已确证且持久入队，才返回 `202`。若消费结果未知，`504 / 504001`，已知且获准披露时带 `X-Operation-ID`；禁止下发。 |
| `GET /internal/v1/operations/{operation_id}` | 按原操作重验权；响应只保留逐目标最小可见证据。 | `200` 表示成功读取操作，即使操作自身是 `FAILED`。无受理/成功回执不能显示“已发布”。|
| `GET /catalog` | 使用独立运行身份；可带同授权范围的强 `If-None-Match`。 | `200` 返回完整获准快照；每次重验权、发布代次及表示；相同才 `304` 无正文。授权依赖失效不返旧目录、不伪造空列表。 |

现有机器可读发布候选的受理报文（示例为虚构测试数据，省略与逐项 Schema 无关的通用头）：

```http
HTTP/1.1 202 Accepted
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req_demo_001
Location: /internal/v1/operations/operation_001

{"code":0,"message":"success","data":{"operation_id":"operation_001","status":"QUEUED"}}
```

断线后先查原 `operation_id`；未知 ID 且确认仍在幂等窗口内，才以完全相同的请求和键重放。窗口未知或已过时进入待核对，不换键重发。执行者崩溃后扫描原操作；目标已应用则补记回执，确认未应用且当前仍获准才补发，未知继续对账。审批消费未知留在 `AUTHORIZING`；执行后果未知留在 `RECONCILING`。旧附件的 `data.state` 历史样例不能替换上述 `data.status` 受理报文。

### 5.2 发布证据、停用与恢复

![API 图 2：候选隔离探测、代次复核及生效指针提交](../../01-现行技术方案/配图/资源管理运行确认时序.png)

![API 图 3：绑定解除与恢复门禁](../../01-现行技术方案/配图/资源管理解除阻断.png)

- **发布查询：** 必需目标读回一致后只登记待验证候选。隔离探测只使用授权测试身份及无副作用动作；普通请求走仍获准的旧绑定，否则拒绝。探测匹配且最新审批、权限、代次及阻断仍合格，才条件提交正式指针。迟到回执不放行。**候选收紧项：** 指针提交和普通入口确认分开；拟要求目标范围内可服务入口确认当前代次，或有证据证明落后入口已隔离且无法接流量，才记 `SUCCEEDED`。尚未确认、部分失联或证据过期时不得宣告成功。并发停用后，查询不得把历史操作成功当成当前可调用。
- **停用：** `POST /internal/v1/delivery-bindings/{binding_id}/blocks`，`Idempotency-Key`、强 `If-Match` 和 `reason`；`200` 是绑定阻断已持久写入的应答，不代表各入口都已拒绝。停用原子更新发布代次与阻断修订；运行端逐次核权，旧目录、旧地址和旧凭据不能支撑新调用。直连源端无法落实时，转受管入口或不开放。
- **恢复：** 不是发布回滚，也不是重放停用。先持久安装并确认所有相关普通入口的恢复门禁（新实例未读到门禁权威时默认拒绝），原权威才能解除对应阻断。再验其他阻断、权限、代次和恢复探测；超时、重启未恢复门禁状态、新封禁、迟到回执均不放行。回滚使用新计划和新操作，不解除任何阻断。

## 6. 本轮增量提案（不计入 §2，未联签不投影到公开控制面）

下列路径、字段都是评审提案；现有机器可读文件尚未纳入它们，不能作为客户端生成、生产注册或开通依据。

**初稿定位候选。** 不新增操作，复用登记原回执。私有登记 `201` 可附 `X-Initial-Version-ID`；公开 44 的透传须另行联签。授权、缺省和重放见资源目录模块 §1.2。其他增量不自动投影到公开控制面。

| 增量 | 拟议接口与报文 | 验收/失败语义 |
|---|---|---|
| 负责人集合 | `GET /internal/v1/resources/{resource_id}/owners` → `200`，`data={owner_refs,owner_ref}`，返回治理强 ETag；`PATCH` 同路径，`Idempotency-Key` 和该视图的强 `If-Match` 必填，正文 `{add_owner_refs,remove_owner_refs,replacement_owner_ref?,reason}`，返回更新视图和 ETag。`replacement_owner_ref` 可省略，显式 `null` 仅在旧契约允许清除投影时有效。 | `add_owner_refs`、`remove_owner_refs` 是不重叠的主体引用数组，至少一项变更；替代者须是最终集合的有效成员。一个治理命令原子更新集合、来源及单值投影；空集合、移除单值且无法安全处理则拒绝；陈旧修订 `412001`。读取不授予审批权限；审批权威按当前关系校验，生产不得自审。 |
| 运行证据 | 扩展私有 `GET /internal/v1/operations/{operation_id}` 的 `data`，建议 `activation_evidence={target_receipts,probe_receipt,pointer_commit_receipt,entry_confirmation_receipts}`；每条证据至少关联原操作、目标/入口、环境、作用域、代次和观测时间。未产生的单条回执为空，未产生的回执列表为空数组；不能以指针回执冒充入口回执。 | 未满足入口确认条件，按实际后果继续核验或对账，不新增正式公开状态枚举；证据受身份和对象权限过滤，不返回探测凭证、内部配置原文。旧客户端响应兼容性须验证。 |
| 解除并验证恢复 | `POST /internal/v1/delivery-bindings/{binding_id}/blocks/{block_id}/restorations`（仅本域绑定停用），带 `Idempotency-Key`、绑定强 `If-Match`，正文 `{expected_generation,reason,remediation_refs}`；仅在恢复操作与门禁安装意图已持久化后返回 `202`，候选 `data={operation_id,status}`，`Location` 指原操作查询。 | `202` 不代表原阻断已解除或流量恢复；门禁未确认不得请求解除，过期修订、错范围、新阻断不放行。企业封禁/员工撤权仍由原权威办理；本接口不能解除它们。 |

## 7. 验收与冻结条件

| 测试 | 期望及必留证据 |
|---|---|
| 公私字段投影、跨租户与错环境 | 对照正式控制面映射、逐项 Schema、目标动作和受众；BFF 不绕开领域授权。不泄露其他租户的对象、回执或 `Location`。 |
| 登记与续办 | 验证仅登记无后续读取；现行 49→51、候选直读 51、同键重放原初稿、无读权不披露、陈旧 ETag 拒绝。已有有效审批不重申，原预览过期不重算已受理计划。 |
| 幂等、条件写和审批未知 | 同键同参读原结果、异参冲突、并发版本编辑错修订失败；审批消费超时不是 `202`，重启后仍是同一原操作。 |
| 停用与延迟竞态 | 注入目标部分成功、读回不符、迟到探测、落后/失联入口；记录指针回执与普通入口证据，直到达标才能记成功。 |
| 恢复失败和源端撤权 | 解除最后一条阻断后注入入口重启、部分门禁未确认或新封禁，普通请求仍拒绝；用旧地址和旧凭据直达获准测试 MCP，验证绑定停用、封禁及员工撤权。 |
| 评测按策略触发 | 独立 Job 报送样本；错候选、错版本、过期、不完整不能满足门禁，`PASS` 不是批准。不要求评测的策略不因模块未启用而被阻塞。 |

冻结前补齐增量 OpenAPI、身份与错误投影，并用授权只读 MCP 和隔离 Higress 取得真实调用证据；演练原键恢复、恢复门禁重启、多实例确认及旧代次拒绝。静态目录覆盖不能替代运行验证。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /internal/v1/resources`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listResources`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `POST /internal/v1/resources`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`createResource`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `GET /internal/v1/resources/{resource_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getResource`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `PATCH /internal/v1/resources/{resource_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/resources/{resource_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`editResource`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `POST /internal/v1/resources/{resource_id}/transfers`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources/{resource_id}/transfers`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`requestResourceTransfer`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `POST /internal/v1/resources/{resource_id}/transfer-fulfillments`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources/{resource_id}/transfer-fulfillments`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`fulfillResourceTransfer`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `GET /internal/v1/resources/{resource_id}/relations`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/relations`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listRelations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `GET /internal/v1/versions/{version_id}/dependencies`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/versions/{version_id}/dependencies`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`resolveSealedDependencies`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `GET /catalog`

**接口概要**

- 方法：`GET`
- 路径：`/catalog`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：独立运行受众；
- 现有操作标识（如有）：`getRuntimeCatalog`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 契约状态（续）：目标 `HARNESS` / `WORKFLOW`，旧 `DIFY` 独立兼容；
- 契约状态（续）：实时重验后才比较 ETag

**调用示例**

复用同方法、同路径接口在《大树资源目录模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

**请求示例**

```http
GET /catalog?engine=HARNESS HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req_003
If-None-Match: "catalog-001"
```

**响应示例**

```http
HTTP/1.1 304 Not Modified
X-Request-ID: req_003
ETag: "catalog-001"
Cache-Control: private, no-cache, must-revalidate
Vary: Authorization, X-Task-Delegation
```

### `GET /internal/v1/resources/{resource_id}/versions`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/versions`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listAuthorizedResourceVersions`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `POST /internal/v1/resources/{resource_id}/versions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources/{resource_id}/versions`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`createAuthorizedResourceVersion`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.resource-versions-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/resources/resource_id_001/versions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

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

### `GET /internal/v1/resources/{resource_id}/versions/{version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/versions/{version_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getAuthorizedResourceVersion`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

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

### `PATCH /internal/v1/resources/{resource_id}/versions/{version_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/resources/{resource_id}/versions/{version_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`editAuthorizedResourceVersion`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.resource-versions-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PATCH /internal/v1/resources/resource_id_001/versions/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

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

### `POST /internal/v1/resources/{resource_id}/versions/{version_id}/seal`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/resources/{resource_id}/versions/{version_id}/seal`
- 原文归属：2. 宿主 API 清单
- 所属模块：资源目录
- 契约状态：原评审迁移
- 现有操作标识（如有）：`sealAuthorizedResourceVersion`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树资源目录模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树资源目录模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.resource-versions-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/resources/resource_id_001/versions/ref_001/seal HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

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

### `GET /internal/v1/delivery-bindings`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listBindings`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resource_id` | Query | string | 否 | minLength=1；maxLength=128 |
| `environment_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `lane_key` | Query | string | 否 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings HTTP/1.1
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
        "id": "binding_id_001",
        "resource_id": "resource_001",
        "environment_ref": "test",
        "lane_key": "default",
        "generation": 1,
        "active_version_id": null,
        "blocked": false,
        "block_id": null,
        "enforcement_status": "NOT_BLOCKED"
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/delivery-bindings`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`createBinding`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resource_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `environment_ref` | Body | string | 是 | minLength=1；maxLength=128 |
| `lane_key` | Body | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "resource_id": "resource_001",
  "environment_ref": "test",
  "lane_key": "default"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/delivery-bindings/binding_id_001
ETag: "rev-1"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "binding_id_001",
    "resource_id": "resource_001",
    "environment_ref": "test",
    "lane_key": "default",
    "generation": 1,
    "active_version_id": null,
    "blocked": false,
    "block_id": null,
    "enforcement_status": "NOT_BLOCKED"
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getBinding`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/ref_001 HTTP/1.1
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
    "id": "binding_id_001",
    "resource_id": "resource_001",
    "environment_ref": "test",
    "lane_key": "default",
    "generation": 1,
    "active_version_id": null,
    "blocked": false,
    "block_id": null,
    "enforcement_status": "NOT_BLOCKED"
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}/versions`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/versions`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listBindingVersions`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/ref_001/versions HTTP/1.1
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
        "id": "binding_version_id_001",
        "binding_id": "binding_id_001",
        "state": "DRAFT",
        "digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
        "config": {
          "targets": [
            {
              "target_ref": "target_test_001",
              "connection_id": "connection_001",
              "required": true
            }
          ]
        }
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/versions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/versions`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`createBindingVersion`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `base_version_id` | Body | string | 否 | minLength=1；maxLength=128 |
| `config` | Body | `BindingConfig` | 是 | 仅负责人确认的稳定外部标识；不复制CI定义或凭据。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/binding_id_001/versions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "config": {
    "targets": [
      {
        "target_ref": "target_test_001",
        "connection_id": "connection_001",
        "required": true
      }
    ]
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/delivery-bindings/binding_id_001/versions/binding_version_id_001
ETag: "rev-1"
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "binding_version_id_001",
    "binding_id": "binding_id_001",
    "state": "DRAFT",
    "digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "config": {
      "targets": [
        {
          "target_ref": "target_test_001",
          "connection_id": "connection_001",
          "required": true
        }
      ]
    }
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getBindingVersion`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `binding_version_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/binding_id_001/versions/ref_001 HTTP/1.1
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
    "id": "binding_version_id_001",
    "binding_id": "binding_id_001",
    "state": "DRAFT",
    "digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "config": {
      "targets": [
        {
          "target_ref": "target_test_001",
          "connection_id": "connection_001",
          "required": true
        }
      ]
    }
  }
}
```

### `PATCH /internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/versions/{binding_version_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`editBindingVersion`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `binding_version_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `config` | Body | `BindingConfig` | 是 | 仅负责人确认的稳定外部标识；不复制CI定义或凭据。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PATCH /internal/v1/delivery-bindings/binding_id_001/versions/ref_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "config": {
    "targets": [
      {
        "target_ref": "target_test_001",
        "connection_id": "connection_001",
        "required": true
      }
    ],
    "entry_ref": "entry_001"
  }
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
    "id": "binding_version_id_001",
    "binding_id": "binding_id_001",
    "state": "DRAFT",
    "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111",
    "config": {
      "targets": [
        {
          "target_ref": "target_test_001",
          "connection_id": "connection_001",
          "required": true
        }
      ],
      "entry_ref": "entry_001"
    }
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/plans/preview`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/plans/preview`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`previewPlan`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `input` | Body | `PlanInput` | 是 | 发布输入；软件部署必须含不可变制品及当前评审、测试、验收证据；ENABLE必带当前block_id。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/binding_id_001/plans/preview HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "input": {
    "action": "PUBLISH",
    "resource_version_id": "resource_version_001",
    "binding_version_id": "binding_version_id_001",
    "evidence_refs": [],
    "reason": "发布已封存 MCP 版本"
  }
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
    "input": {
      "action": "PUBLISH",
      "resource_version_id": "resource_version_001",
      "binding_version_id": "binding_version_id_001",
      "evidence_refs": [],
      "reason": "发布已封存 MCP 版本"
    },
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "expected_generation": 1,
    "resource_digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "binding_digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "binding_id": "binding_id_001",
    "environment_ref": "test",
    "lane_key": "default",
    "targets": [
      {
        "target_ref": "target_test_001",
        "connection_id": "connection_001",
        "required": true
      }
    ],
    "expires_at": "2026-12-20T04:12:00Z"
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/submissions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/submissions`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`submitPlan`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `submission` | Body | `PlanSubmission` | 是 | 首次提交按preview_digest找回发布域原预览及原截止，核对摘要、代次和当前门禁后封存候选。已受理同键同参当前验权后优先恢复原回执。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/ref_001/submissions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "submission": {
    "input": {
      "action": "PUBLISH",
      "resource_version_id": "resource_version_001",
      "binding_version_id": "binding_version_id_001",
      "evidence_refs": [],
      "reason": "发布已封存 MCP 版本"
    },
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "expected_generation": 1,
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/delivery-bindings/binding_id_001/submissions/approval_release_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "approval_release_001",
    "object_id": "binding_id_001",
    "object_version": "binding_version_id_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "action": "PUBLISH",
    "status": "PENDING",
    "expires_at": "2026-12-21T00:00:00Z",
    "allowed_actions": [
      "approval.read"
    ]
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/operations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/operations`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`startPublication`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树发布模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树发布模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/ref_001/operations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "publication": {
    "approval_id": "approval_release_001",
    "action": "PUBLISH",
    "resource_version_id": "resource_version_001",
    "binding_version_id": "binding_version_id_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "expected_generation": 1
  }
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "QUEUED"
  }
}
```

### `GET /internal/v1/operations`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/operations`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listOperations`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Query | string | 否 | minLength=1；maxLength=128 |
| `status` | Query | `AUTHORIZING` / `QUEUED` / `APPLYING` / `VERIFYING` / `RECONCILING` / `SUCCEEDED` / `FAILED` | 否 | — |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/operations HTTP/1.1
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
        "id": "operation_001",
        "binding_id": "binding_id_001",
        "action": "PUBLISH",
        "resource_id": "resource_001",
        "resource_version_id": "resource_version_001",
        "resource_digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
        "binding_version_id": "binding_version_id_001",
        "binding_digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
        "status": "AUTHORIZING",
        "expected_generation": 1,
        "verified_generation": null,
        "approval_id": "approval_release_001",
        "consumption_ref": null,
        "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "receipts": [
          {
            "target_ref": "target_test_001",
            "required": true,
            "status": "PENDING",
            "apply_evidence_ref": null,
            "readback_evidence_ref": null,
            "observed_at": null
          }
        ],
        "failure_code": null
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/operations/{operation_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/operations/{operation_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getOperation`
- 增量归属：6. 本轮增量提案的 `activation_evidence` 只作该操作响应的未联签候选扩展，不计入 §2 正式目录、不投影公开控制面

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 增量：运行证据
- 验收/失败语义：未满足入口确认条件，按实际后果继续核验或对账，不新增正式公开状态枚举；
- 验收/失败语义（续）：证据受身份和对象权限过滤，不返回探测凭证、内部配置原文。
- 验收/失败语义（续）：旧客户端响应兼容性须验证。

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/operations/ref_001 HTTP/1.1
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
    "id": "operation_001",
    "binding_id": "binding_id_001",
    "action": "PUBLISH",
    "resource_id": "resource_001",
    "resource_version_id": "resource_version_001",
    "resource_digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "binding_version_id": "binding_version_id_001",
    "binding_digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "status": "AUTHORIZING",
    "expected_generation": 1,
    "verified_generation": null,
    "approval_id": "approval_release_001",
    "consumption_ref": null,
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "receipts": [
      {
        "target_ref": "target_test_001",
        "required": true,
        "status": "PENDING",
        "apply_evidence_ref": null,
        "readback_evidence_ref": null,
        "observed_at": null
      }
    ],
    "failure_code": null
  }
}
```

### `POST /internal/v1/operations/{operation_id}/reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/operations/{operation_id}/reconciliations`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`reconcileOperation`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |
| `evidence_refs` | Body | array<`Evidence`> | 是 | maxItems=100 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/operations/ref_001/reconciliations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "reason": "示例说明",
  "evidence_refs": [
    {
      "kind": "COMMIT",
      "ref": "ref_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ]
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
    "id": "operation_001",
    "binding_id": "binding_id_001",
    "action": "PUBLISH",
    "resource_id": "resource_001",
    "resource_version_id": "resource_version_001",
    "resource_digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "binding_version_id": "binding_version_id_001",
    "binding_digest": "sha256:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
    "status": "RECONCILING",
    "expected_generation": 1,
    "verified_generation": null,
    "approval_id": "approval_release_001",
    "consumption_ref": "consumption_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "receipts": [
      {
        "target_ref": "target_test_001",
        "required": true,
        "status": "UNKNOWN",
        "apply_evidence_ref": null,
        "readback_evidence_ref": null,
        "observed_at": null
      }
    ],
    "failure_code": null
  }
}
```

### `POST /internal/v1/delivery-bindings/{binding_id}/blocks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/blocks`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`blockBinding`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/delivery-bindings/ref_001/blocks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "reason": "示例说明"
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
    "id": "binding_id_001",
    "resource_id": "resource_001",
    "environment_ref": "test",
    "lane_key": "default",
    "generation": 2,
    "active_version_id": null,
    "blocked": true,
    "block_id": "block_001",
    "enforcement_status": "PENDING_CONFIRMATION"
  }
}
```

### `GET /internal/v1/delivery-bindings/{binding_id}/submissions/{approval_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/submissions/{approval_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：原评审迁移
- 现有操作标识（如有）：`readDeliverySubmissionReceipt`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`deliveryBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；异步另起请求。 |
| `tracestate` | string | 否 | 仅随可信traceparent使用。 |
| `X-Governance-Delegation` | string | 是 | 代理人必须提交可核验具名员工委托；不能用请求体声明身份。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | string | 是 | 权威关联标识。 |
| `approval_id` | Path | string | 是 | 权威关联标识。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.delivery-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.delivery-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/delivery-bindings/ref_001/submissions/ref_001 HTTP/1.1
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
    "id": "approval_release_001",
    "object_id": "binding_id_001",
    "object_version": "binding_version_id_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "action": "PUBLISH",
    "status": "PENDING",
    "expires_at": "2026-12-21T00:00:00Z",
    "allowed_actions": [
      "approval.read"
    ]
  }
}
```

### `POST /internal/v1/evaluation-datasets`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/evaluation-datasets`
- 原文归属：2. 宿主 API 清单
- 所属模块：AI 评测
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树AI 评测模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/evaluation-datasets/{dataset_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/evaluation-datasets/{dataset_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：AI 评测
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树AI 评测模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `POST /internal/v1/evaluation-policies`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/evaluation-policies`
- 原文归属：2. 宿主 API 清单
- 所属模块：AI 评测
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树AI 评测模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/evaluation-policies/{policy_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/evaluation-policies/{policy_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：AI 评测
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树AI 评测模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `POST /internal/v1/evaluation-runs`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/evaluation-runs`
- 原文归属：2. 宿主 API 清单
- 所属模块：AI 评测
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树AI 评测模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/evaluation-runs/{run_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/evaluation-runs/{run_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：AI 评测
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树AI 评测模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `POST /internal/v1/evaluation-runs/{run_id}/results`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/evaluation-runs/{run_id}/results`
- 原文归属：2. 宿主 API 清单
- 所属模块：AI 评测
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树AI 评测模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/evaluation-evidence/{evidence_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/evaluation-evidence/{evidence_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：AI 评测
- 契约状态：新私有候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树AI 评测模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树AI 评测模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树AI 评测模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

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

### `GET /internal/v1/active-bindings`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/active-bindings`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：交接增量候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树发布模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树发布模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

复用同方法、同路径接口在《大树发布模块 API 接口详细设计 V1.0（评审稿）》中的固定示例；本分册的身份与阶段约束仍适用。

```http
GET /internal/v1/active-bindings?resource_id=res_01&environment_ref=environment_ref_01 HTTP/1.1
Host: service.example.com
Authorization: Bearer <short-lived-token>
X-Request-ID: req-example
```

### `POST /internal/v1/workflow-publication-targets/resolve`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-publication-targets/resolve`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：交接增量候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树发布模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树发布模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.workflow-publication-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-publication-targets/resolve HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "release_target_ref": "release_target_ref_demo_001",
  "workflow_id": "00000000-0000-4000-8000-000000000001",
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
    "release_target_ref": "release_target_ref_demo_001",
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "environment_ref": "environment_ref_demo_001",
    "binding_id": "ref_001",
    "publication": {
      "approval_id": "ref_001",
      "action": "PUBLISH",
      "resource_version_id": "ref_001",
      "binding_version_id": "ref_001",
      "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "expected_generation": 1
    }
  }
}
```

### `POST /internal/v1/workflow-publication-operations/lookup`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-publication-operations/lookup`
- 原文归属：2. 宿主 API 清单
- 所属模块：发布
- 契约状态：交接增量候选
- 现有操作标识（如有）：`—`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树发布模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树发布模块 API 接口详细设计 V1.0（评审稿）](<模块附件/资源管理/大树发布模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.workflow-publication-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-publication-operations/lookup HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Governance-Delegation: X_Governance_Delegation_demo_001
Content-Type: application/json

{
  "release_target_ref": "release_target_ref_demo_001",
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "downstream_key": "demo-command-000001",
  "environment_ref": "environment_ref_demo_001",
  "binding_id": "ref_001",
  "publication": {
    "approval_id": "ref_001",
    "action": "PUBLISH",
    "resource_version_id": "ref_001",
    "binding_version_id": "ref_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "expected_generation": 1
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
    "downstream_key": "demo-command-000001",
    "decision": "ACCEPTED",
    "operation_id": "ref_001"
  }
}
```

### `GET /internal/v1/resources/{resource_id}/owners`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/{resource_id}/owners`
- 原文归属：6. 本轮增量提案（不计入 §2，未联签不投影到公开控制面）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resource_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 增量：负责人集合
- 验收/失败语义：`add_owner_refs`、`remove_owner_refs` 是不重叠的主体引用数组，至少一项变更；
- 验收/失败语义（续）：替代者须是最终集合的有效成员。
- 验收/失败语义（续）：一个治理命令原子更新集合、来源及单值投影；
- 验收/失败语义（续）：空集合、移除单值且无法安全处理则拒绝；
- 验收/失败语义（续）：陈旧修订 `412001`。
- 验收/失败语义（续）：读取不授予审批权限；
- 验收/失败语义（续）：审批权威按当前关系校验，生产不得自审。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/resources/resource_id_demo_001/owners HTTP/1.1
Host: example.invalid
```

### `PATCH /internal/v1/resources/{resource_id}/owners`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/resources/{resource_id}/owners`
- 原文归属：6. 本轮增量提案（不计入 §2，未联签不投影到公开控制面）
- 契约状态：负责人集合私有候选，默认关闭；`GET` 同路径的读取不授予审批权限

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Idempotency-Key` | string | 是 | 原键；同键同参重验权后回原回执，异参 `409002`。 |
| `If-Match` | 强 ETag | 是 | 该负责人集合视图的强 ETag，与资源版本的强 ETag、`If-Governance-Revision` 治理修订不互换；失配 `412001`，缺头 `400002`。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `resource_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `add_owner_refs` | Body | 主体引用数组 | 否 | 与 `remove_owner_refs` 不重叠，至少一项变更。 |
| `remove_owner_refs` | Body | 主体引用数组 | 否 | 与 `add_owner_refs` 不重叠，至少一项变更。 |
| `replacement_owner_ref?` | Body | 主体引用 | 否 | 可省略；显式 `null` 仅在旧契约允许清除投影时有效，替代者须是最终集合的有效成员。 |
| `reason` | Body | string | 见 §6 | 按 §6 增量提案的治理命令要求，不新增缺省值。 |

**响应约定**

本节未单列响应约定；以 §6 增量提案和原协议为准。候选未联签，不构成开发冻结或验收基线。

**行为与补充说明**

- 验收/失败语义：一个治理命令原子更新负责人集合、来源及单值 `owner_ref` 投影；空集合、移除单值且无法安全处理则拒绝；陈旧修订 `412001`。
- 集合维护与 `POST /internal/v1/resources/{resource_id}/transfers` 转交不等价，不自动从集合选人；审批权威按当前关系校验，生产不得自审。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
PATCH /internal/v1/resources/resource_id_demo_001/owners HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/delivery-bindings/{binding_id}/blocks/{block_id}/restorations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/delivery-bindings/{binding_id}/blocks/{block_id}/restorations`
- 原文归属：6. 本轮增量提案（不计入 §2，未联签不投影到公开控制面）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `block_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 增量：解除并验证恢复
- 验收/失败语义：`202` 不代表原阻断已解除或流量恢复；
- 验收/失败语义（续）：门禁未确认不得请求解除，过期修订、错范围、新阻断不放行。
- 验收/失败语义（续）：企业封禁/员工撤权仍由原权威办理；
- 验收/失败语义（续）：本接口不能解除它们。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/delivery-bindings/binding_id_demo_001/blocks/block_id_demo_001/restorations HTTP/1.1
Host: example.invalid
```
