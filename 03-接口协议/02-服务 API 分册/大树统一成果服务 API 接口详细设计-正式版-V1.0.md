# 大树统一成果服务 API 接口详细设计-正式版-V1.0

**文档状态：正式版 V1.0（2026-12-26 同步成果技术方案精简修订）。** 文档定版不等于所有线规冻结、实施准入或生产放行；接纳保护、决定交换等未定项继续按 A0 门禁处理。

> 接纳保护补充约定：`ACCEPTANCE` 只返回完整性证据，不阻止清理。任务中心另按原决定申请精确版本保护，终态与决定同事务；成果服务只有在查到该持久决定已收口后才释放保护。该交换线规待联合冻结，不计入现有操作清单，不经员工读权接口。父版本传递来源及后台空来源出证规则见主方案 §6.1.1。

> [A0 独立 OpenSpec 评审稿](<../../../openspec/changes/archive/2026-12-28-implement-unified-artifact-service/api.md>)覆盖 W1 单根 JSON、后台小文本，以及 08–14 读取与访问候选。该稿为新编评审材料，已于 2026-12-28 按设计交付封版归档，不是历史原稿或全域线规；归档不等于契约冻结、实施准入或生产放行，实施准入仍按联签门禁。

**物理部署归属（收敛定案）：** 统一成果 `dashu-artifact`。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

- 评审材料：[覆盖和缺口台账](<../../../openspec/changes/archive/2026-12-28-implement-unified-artifact-service/api.md>)、[A0 OpenAPI 3.1 评审子集](<../../../openspec/changes/archive/2026-12-28-implement-unified-artifact-service/artifact-service.openapi.draft.yaml>)；均不代表全域线规完成。
- [技术方案](<../../01-技术方案/大树统一成果服务技术方案-正式版-V1.0.md>)
- 基准时序：[总体方案 V3.5 图 2B](<../../01-技术方案/大树总体技术方案-正式版-V3.5.md>)（成果读链与终态接纳）

## 接口目录

| 方法与路径 | 用途 |
|---|---|
| `POST /internal/v1/artifact-submissions` | 按原执行坐标及逐 slot 来源清单申请提交；跨纪元补提交须受独立决定及同一执行围栏约束；Body 上限 65,536 字节 |
| `GET /internal/v1/artifact-submissions/{submission_id}` | 查批次与上传要求 |
| `PUT /internal/v1/artifact-uploads/{upload_id}/parts/{part_no}` | 按精确段坐标及摘要上传 |
| `GET /internal/v1/artifact-uploads/{upload_id}/parts/{part_no}` | 查原段持久回执 |
| `POST /internal/v1/artifact-submissions/{submission_id}/commitments` | 异步提交封存操作 |
| `GET /internal/v1/artifact-operations/{operation_id}` | 查原提交操作与结果 |
| `GET /internal/v1/artifact-commitments` | `FACT` 查原事实，`ACCEPTANCE` 按精确原证明取独立完整性证据，均不授内容访问或恢复许可 |
| `GET /internal/v1/tasks/{task_id}/artifacts` | 按当前权限及根任务真实接纳结果读取成果列表 |
| `GET /internal/v1/artifacts/{artifact_id}/versions/{version_id}` | 指定不可变版本元数据 |
| `GET /internal/v1/artifacts/{artifact_id}` | 当前授权逻辑成果元数据 |
| `POST /internal/v1/artifacts/{artifact_id}/head-decisions` | 按原决定及条件更新逻辑头 |
| `POST /internal/v1/artifacts/{artifact_id}/access-tickets` | 当前主体和设备范围的访问票据 |
| `GET /api/v1/artifact-access/{ticket_id}/content` | 受管 HTTPS 内容读取与 Range |
| `HEAD /api/v1/artifact-access/{ticket_id}/content` | 无正文的内容元数据与条件响应 |

## WORKFLOW 写入与接纳（W1 待联签）

成果服务在创建、每段上传、封存受理和后台最终提交前分别调用 [Engine API §4.5.3.1](<大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>) 的独立只读证据端，另核验任务中心当前资格。只按原绑定、实际持有者及原意图核验，拒绝跨阶段复用；失租、撤权、过期或证据缺失停止推进。已在途操作按原键只读查证，不能以拒绝准入推断未写。此端不属于成果服务的入站目录。

操作 07 `GET /internal/v1/artifact-commitments` 的 `FACT` 与 `ACCEPTANCE` 语义见[成果技术方案](<../../01-技术方案/大树统一成果服务技术方案-正式版-V1.0.md>)及 Engine §4.5.3。根引用为原 `proof.root_result_ref` 对应的确切 `version_id`。下文提供 W1 WORKFLOW/RELEASE 首条链路和接纳保护三项交换报文。[W1 单根 JSON 候选机器稿](<../../../openspec/changes/archive/2026-12-27-workflow-engine-api/openapi.artifact-workflow-w1-review.yaml>)仅核验本节明确的报文形状，不注册运行路由；A14 形状仍以任务中心 WORKFLOW 候选为准。此子集不替代全域 A0 归档、完整 OpenAPI、权限登记、联验或冻结。

### 原写入关闭与查证（W1 联签候选）

新增 A0 候选写操作 `POST /internal/v1/artifact-write-closures`，仅 Engine 的专用停止工作负载（mTLS 与独立受众）；由任务中心按原运行及原写入纪元登记不可撤回的停止决定。成果服务在本地锁外通过任务中心 A10 的 `ARTIFACT_STOP_DECISION_VERIFY` 候选阶段核对该决定的原绑定和有效的调用资格，再在本域围栏内提交。该决定只封闭原成果写入，不授执行、成果读取或删除权；候选操作不并入既有正式目录。

- 请求：严格 JSON `{task_id,attempt_id,source_kind:WORKFLOW,execution_id,epoch,purpose,submission_key,commit_key,stop_decision_ref}`，全必填；`execution_id` 为原 `run_id`，`epoch` 为原写入纪元，其他类型沿用 WORKFLOW 原提交。租户和环境从认证上下文取得。`Idempotency-Key` 固定使用原 `stop_decision_ref`；同键异参 `409002`，可见原坐标不符 `409001`，不向越界请求披露原事实。其余格式、身份、不可见和依赖错误沿用成果方案 §5.2，不把失败响应当作关闭事实。
- 受理：与创建、分段准入、封存受理、最终提交共用原执行写入围栏。即使批次尚未创建，也必须先在该围栏持久化止写记录，阻止迟到创建；已经在途的物理对象写仅查原键，不能靠本地授权过期认定已停止。`202 data` 精确回显原坐标与 `stop_decision_ref`，附 `closure_ref,closed_at`，只证明已受理止写，不证明已排空；同键同参按现有授权重放原回执。
- 查证：既有操作 07 的 WORKFLOW `FACT` 对单独获准的关闭查证身份可返回 `write_closure:{closure_ref,stop_decision_ref,submission_key,commit_key,closed_at,state,drained_at}`，沿用原查询坐标和成功信封。无可信记录时该字段省略；其他用途不返回。`state=DRAINING` 时 `drained_at:null`；只有权威确认所有原段、批次和封存已裁决且无迟到写入时为 `DRAINED`，满足 `closed_at <= drained_at <= checked_at`。`checked_at` 是主库查证时间。历史不完整、对象供应方无法证明物理操作已收口或旧写者未隔离，均不得返回 `DRAINED`。关闭状态与原提交事实并列：如已 `COMMITTED`，仍按操作 07 回原证明；不因关闭而抹除。对账结束并满足保留规则前，不得清理未决证据或使关闭围栏失效。

**无批次关闭查证分支（W1 待联签）。** 操作 07 的 `FACT` 在无原批次但有可信关闭记录时，仍返回 HTTP 200、标准成功信封，`data` 严格为 `{task_id,attempt_id,source_kind:WORKFLOW,execution_id,epoch,purpose,checked_at,submission:null,operation:null,proof:null,write_closure}`；所有字段必填，`write_closure` 非空且形状及时间约束同上。请求使用原六坐标和 `evidence_use=FACT`，不要求知道 `proof_ref`，调用者须具备独立关闭事实读权（Engine 停止身份或任务中心对账身份）；原键及决定从关闭记录返回并与请求方已登记值比对。此无批次分支不得返回虚构批次、封存证明或可接纳引用，也不适用于 `ACCEPTANCE`。存在原批次时仍使用原 FACT 批次/操作/证明规则及关闭扩展，不把真实事实置空。无批次且无可信关闭记录不能返回本分支，更不能当作 DRAINED。即便没有批次，仍须证明围栏已持久关闭且所有在途创建、段及最终提交均已裁决；证据不足只返回 DRAINING 或权威故障，不提供排空证明。重复查询同一关闭记录保持原 `closure_ref,closed_at`，允许 DRAINING 单向推进到 DRAINED，不因应答丢失产生新关闭。完整 A0 联签须以此分支为独立响应变体，禁止要求其携带非空批次或 proof。

### 接纳保护的责任边界（A0 待联签）

任务中心在原运行绑定时锁定总截止 `accept_before`，再持久生成原 `acceptance_id` 并申请保护，精确绑定原证明、原版本集合及原总截止；保护申请与清理关闸由成果服务同一围栏裁决。应答丢失按同一 `acceptance_id` 查原保护；成果服务释放前必须按同一 ID 查任务中心原持久 `ACCEPTED` 或 `CLOSED_WITHOUT_ACCEPTANCE`，不能用 TTL 或超时替代。任务中心取得的 Engine 终态证据遵循 Engine API §4.5.3.2，不能用本域提交证明或员工可见性替代。WORKFLOW 的 `CLOSED_WITHOUT_ACCEPTANCE` 只证明该 `acceptance_id` 已关闭，不证明原运行的接纳入口永久封闭。入口关闭、资格暂失和合法取消按任务协调模块 API 裁决；A0 未签重取时禁用。获准重取时须先核实旧决定已关闭且未接纳，新 ID 只能锁定同一原证明、确切版本和原总截止，不重开旧 ID，不以旧保护实际释放作为重取前置。成果服务只查同一 acceptance_id 的权威持久关闭/接纳事实后释放保护，不要求根任务已终态或实际清理完成才释放，也不得以根任务 FAILED/CANCELLED、期限耗尽或 Engine SUCCEEDED 代替决定事实；原封存证明不改写。完整 A0 路径、报文和 OpenAPI 仍按本分册归档门禁联签，不在这里将候选当作已冻结接口。

### A0 WORKFLOW/RELEASE 首条链路报文（第二阶段联签稿）

本节只覆盖 W1 单根 JSON，不覆盖 DEBUG、多文件、后台、本机及员工读取；不等于全域 A0 归档完成。复用目录操作及下列保护交换；禁止以通用成果身份或 BACKGROUND 工作负载进入此分支。写入、原事实读取、接纳取证、保护申请、保护查询和决定查询均按操作使用独立授权，凭实际 mTLS + 专用 Bearer 判定，实际登记值待 Identity 联签。所有 JSON 对象拒绝额外字段；下列字段默认必填且非空，`?` 表示可省略，显式 `null` 仅在定义处允许。使用平台标准成功/失败信封；时间为 UTC RFC3339，HTTP epoch 为规范正 int64 十进制字符串，所有成果摘要为 `sha256:<64位小写十六进制>`；同一写入坐标的键与原摘要按成果方案 §3.2、Engine §4.5.3.1 比对。

- `WriteBinding`：`task_id,attempt_id,source_kind=WORKFLOW,purpose=RELEASE,run_id,execution_epoch,lease_owner_ref,input_snapshot_ref,workflow_id,workflow_version_id,definition_digest,dependency_manifest_digest,deadline_at,project_ref,budget_ref`；无项目或原预算引用分别明确为 null，不接受正文提供租户或环境，后两者取可信上下文。版本 ID 不是成果版本 ID，`dependency_manifest_digest` 不是成果清单摘要。`FactCoordinates`：`task_id,attempt_id,source_kind=WORKFLOW,execution_id,epoch,purpose=RELEASE`；`execution_id=run_id`、`epoch` 为原写入纪元。
- `Item`：`slot=1,name,media_type=application/json,size_bytes,digest,role=ROOT_RESULT,parts`；`parts` 严格一个 `{part_no:1,size_bytes,digest}`，与文件实际字节一致，非空且不超过 1 MiB 及锁定策略上限。不收父版本，不以重编码后摘要替换原字节。`Upload`：`slot,upload_id,part_no,size_bytes,digest`。`Submission`：`submission_id,submission_key,manifest_digest,state,uploads`，状态按成果方案 §4.2，`uploads` 回显原固定计划。
- `Proof`：`proof_ref,submission_id,root_result_ref,artifact_refs,manifest_digest,binding_digest,committed_at`；`artifact_refs` 只含一个完整 `{id,version_id,digest}`；`root_result_ref` 等于该项的 `version_id`，`digest` 等于 Engine `result_write_digest`。`Operation`：`operation_id,submission_id,status,proof,failure_code`；`status=ACCEPTED|VERIFYING|SUCCEEDED|FAILED|RECOVERY_REQUIRED`，仅 `SUCCEEDED` 的 `proof` 非空，仅 `FAILED` 的 `failure_code` 非空。未知不得伪造失败或空证明代表未提交。

| HTTP 操作 | 请求 | 成功响应及约束 |
|---|---|---|
| `POST /internal/v1/artifact-submissions` | `Idempotency-Key=submission_key`；`{binding,manifest_schema_version,storage_policy_ref,manifest_digest,items}`，仅一个 Item | `201 Submission`，Location 指向原批次；原键同参在重新核权后回原受理，不延期；异参 `409002` |
| `GET /internal/v1/artifact-submissions/{submission_id}` | 无正文或 Query | `200 Submission`；仅对应原写方当前读权，不代替停写后的治理 FACT |
| `PUT /internal/v1/artifact-uploads/{upload_id}/parts/{part_no}` | `part_no=1`；`application/octet-stream`、`Content-Length`、`Content-Digest`（RFC 9530 的 `sha-256`、原字节），正文为原段字节 | `200 {upload_id,part_no,state:VERIFIED,size_bytes,digest}`；先核对固定长度/摘要，遇原段未知不得盲重写 |
| `GET /internal/v1/artifact-uploads/{upload_id}/parts/{part_no}` | 同原段，无正文或 Query | `200 {upload_id,part_no,state,size_bytes,digest}`；`PENDING|INTENT|VERIFIED|UNKNOWN`，长度和摘要是原清单期望，只有 VERIFIED 证明实际字节已验证 |
| `POST /internal/v1/artifact-submissions/{submission_id}/commitments` | `Idempotency-Key=commit_key`；`{manifest_digest,binding_digest}`，摘要按成果方案 §3.2 的原清单/绑定计算，编码及向量须联签 | `202 {operation_id,submission_id,status:ACCEPTED}`，Location 指向原操作；原键同参回原受理，不表示成功 |
| `GET /internal/v1/artifact-operations/{operation_id}` | 无正文或 Query | `200 Operation`；成功必须包含原不可变证明；已失去写方读权则走独立事实读权 |
| `GET /internal/v1/artifact-commitments` | Query `FactCoordinates,evidence_use=FACT,proof_ref?` | `200 {FactCoordinates,checked_at,submission,operation,proof,write_closure?}`（坐标展开）。有批次时 `submission` 非空；未受理封存 `operation=null`；未证实提交 `proof=null`；COMMITTED 的证明必须非空且与成功操作一致。关闭分支按上节。给定 `proof_ref` 须比对原坐标及原提交；不匹配不得回其他证明 |
| `GET /internal/v1/artifact-commitments` | Query `FactCoordinates,evidence_use=ACCEPTANCE,proof_ref` | `200 {FactCoordinates,proof,evidence_ref,version_ids,retention_revision,checked_at,expires_at}`；精确证明及版本集、实际仍可保护的内容和保留资格经权威核验才出证；不是保护，不授正文访问。原事实暂不可核查不得发正向证据 |
| `POST /internal/v1/artifact-write-closures` | 原写入关闭节的严格请求 | `202` 按原决定回关闭受理；仅 FACT 的同坐标 `DRAINED` 是排空依据 |

创建、段上传、封存受理、最终提交依次执行 Engine 原意图核验及[任务协调 A10 `ARTIFACT_WRITE_VERIFY`](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)，两份判定不得替换、跨阶段复用。锁外核验，在各自不可逆准入点严格复核有效期、回显和本地围栏。提交受理与实际封存分开；最终证据失效、远端不可用或写入不明时停止推进，只查原键，不因失败响应推定未写。格式错误 `400001`，认证失败 `401001/401002`，可见但无资格 `403001`，越界/不可见 `404001`，可见原状态或坐标冲突 `409001`，同键异参 `409002`，权威故障 `503001/503002/503003` 按责任域区分；无原批次与可信关闭记录不返回成功排空事实。大小、媒体类型和校验失败沿用成果方案 §5.2；错误 `data:null`。

### A0 WORKFLOW 接纳保护三项交换（第二阶段联签稿）

| HTTP 操作与身份 | 严格形状 | 裁决 |
|---|---|---|
| `PUT /internal/v1/artifact-acceptance-holds/{acceptance_id}`；任务中心保护申请身份 | `{proof_ref,evidence_ref,retention_revision,version_ids,accept_before}`；`version_ids` 为原证明唯一确切版本数组。`200 Hold` | 路径 ID 为唯一幂等锚点；创建前核验原任务中心登记、证明、版本、截止及证据，并与清理围栏串行；同键异参 `409002`，已关闭、已清理或证据失效不得创建。已存在同参只返回原保护当前事实，不重建或续期 |
| `GET /internal/v1/artifact-acceptance-holds/{acceptance_id}`；任务中心原保护读身份 | 无正文或 Query；`200 Hold` | 丢回执后按原 ID 重查；未知、暂不可查或无原记录不是可换 ID 的证明 |
| `GET /internal/v1/artifact-acceptance-decisions/{acceptance_id}`；成果服务原决定读身份 | 无正文或 Query；响应见任务协调 A14 WORKFLOW 分支 | A14 是任务中心权威，只允许与原保护绑定逐项匹配的已持久 `ACCEPTED` 或 `CLOSED_WITHOUT_ACCEPTANCE` 触发释放。ACCEPTED 还必须匹配 `hold_ref`；关闭先于迟到保护、原决定无 hold_ref 时可按同一 ID 及原绑定释放。`PENDING`、`UNKNOWN`、错误、回执未知或到期不释放 |

`Hold={acceptance_id,hold_ref,status,proof_ref,version_ids,accept_before}`，`status=HELD|RELEASED`；已释放保留可查原事实。保护申请前任务中心已持久登记 `PENDING`；成果服务在锁外用同一 A14 核验原 ID、PENDING、原写入坐标、证明、版本和截止，再在本域围栏按当前证据裁决。A14 读取不依赖保护回执；若关闭与迟到保护交错，任务中心不得接纳已关闭 ID，成果服务按原终态释放，不声称跨库原子。任务中心只用确定 `HELD` 回执进入根接纳事务，最终提交点仍复核资格、取消、同一原证明及总截止。成果侧仅在 A14 原决定出证后释放，决策响应丢失或成果重启只查原 ID。不同接纳 ID 永不复用、关闭后不重开。W1 默认不启用换 ID 重取；必须另签 A0 重取规则才可按原证明、原版本及原总截止办理。以上候选报文不改变其他来源，也不把权限登记、OpenAPI 或真实故障验收视为完成。

**联验报文用例（待执行）。** 复用 `P1-10-35`、`P1-10-39` 和 `P1-10-46`～`48`，不新增验收编号：

| 用例 | 可接受的结果 | 必须拒绝的结果 |
|---|---|---|
| 封存已受理且应答丢失 | 原操作重查；只有持久成功回原 `Proof` | 把 202 当成功，或改键重封存 |
| 无批次但已受理止写 | 200 FACT 三项为 null，且含可信关闭记录；只有已排空才返回 DRAINED | 伪造批次、把空查证或权限错误当作 DRAINED |
| 保护已登记但应答丢失 | GET 同一 ID，回原 HELD 或已发生的 RELEASED | 换 ID 盲重试；用 ACCEPTANCE 完整性证据代替保护 |
| 单 ID 先关闭、保护迟到 | 不接纳；以原 A14 关闭决定释放确切保护 | 以 PENDING、UNKNOWN、缺证或 TTL 释放；把单 ID 关闭当根接纳永久关闭 |
| 阶段身份或原纪元不符 | 本次不出正向证据，继续按原事实核对 | 用 Engine 证据代任务中心许可，或复用前一阶段成功证据 |

## BACKGROUND 小文本成果（P0_BG_TARGET_V1 联签候选）

本节是既有成果操作的受限后台分支，[后台成果联合评审 OpenAPI](<openapi.worker-background-artifact-v1-review.yaml>)是该分支的候选报文约束，不替代完整 A0，不适用于 WORKFLOW、LOCAL、多文件或调试。成果端按真实认证身份及任务中心原领取确定分支；`source_kind` 仅供比对。阶段授权与清理保护分别由任务中心、成果服务持有；执行端不能接纳、释放或代理员工读取。

| 分面 | 候选授权档（均为实际调用方服务 mTLS + 独立 Bearer） | 原绑定 |
|---|---|---|
| 创建、分段、封存及当前写方读取原回执 | `artifact.background.write`，绑定真实 Worker 叶证书；不得用模型委托、`runtimeRead` 或员工票据替代 | 原 `task_id/attempt_id/claim_id/epoch`、Worker、泳道、租户、环境、确切生效配置；写权限只在原领取仍有效时成立 |
| 成果端实时核验 | `task.artifact.background.eligibility.read`，仅成果服务 | 任务中心后台成果资格只读端；原绑定、阶段、原清单摘要、原调用/网关证据；不回调成果服务，不产生接纳决定 |
| `FACT` | `artifact.background.fact.read`，仅任务中心恢复角色 | 原成果坐标；不要求旧 Worker 仍有写资格，不授新写、读取正文或保护 |
| `ACCEPTANCE`、保护申请及原保护读取 | 分别为 `artifact.background.acceptance.read`、`artifact.background.hold.write`、`artifact.background.hold.read`，仅任务中心对应角色 | 精确原 `proof_ref`、候选决定及版本集合；证明完整性不阻止清理 |
| 查接纳决定 | `task.artifact-acceptance-decision.read`，仅成果服务 | 任务中心 A14、原 `acceptance_id`；不能由原 Worker 或员工代查 |

**写入约束。** 只接收 `RELEASE`、一个 `PRIMARY` 小文本 slot（`slot=1`、一个段、无父版本）。大小、媒体类型和有效期以获批锁定的存储策略为准，未配置即不放行。`binding` 使用成果方案 §3.1 BACKGROUND 结构，加原 `invocation_id`、确切 `model_ref`，不收 Worker 无权提供的 `gateway_receipt_ref`；禁用 WORKFLOW `run_id`、`root_result_ref` 及 LOCAL `device_ref`。可信宿主代理仅从 Higress 的目标后台成功模型 HTTPS 响应头 `X-Dashu-Invocation-ID` 取得原调用关联，SSE 同样取响应头且不向沙箱透传；确切模型 Ref 取原锁版配置。成果 HTTP 的 `epoch` 是无前导零的正 int64 十进制字符串。创建清单用原 `submission_key`；封存用原 `commit_key`；派生、段摘要及清单摘要沿用成果方案 §3.2、§5.2，不建第二套键。

**阶段核验。** 成果服务只用本节独立受众向任务中心调用既有 `getWorkerArtifactEligibility`，不直接读网关。任务中心用既有 `readGatewaySendReceipt` 核实原 `invocation_id`、目标后台绑定与 `CONFIRMED` 送出事实；每个 `RESERVE / UPLOAD / COMMIT / FINALIZE` 阶段返回的肯定资格，除原领取、顶层 `invocation_id`、原 `manifest_digest`、阶段、租约及资格期限等字段外，必含 `gateway_fact={dispatch_ref,request_digest,state:CONFIRMED,model_ref}`。成果服务须把可信资格的调用、模型、原领取、清单、阶段和期限逐项与原提交及当前动作对照；不把响应头、Worker 自报模型或空来源数组当作证明。任务中心另核验 `source_fact=EMPTY_EXTERNAL`。已验证的不可变送出事实可以复用，但不缓存当前资格、不替代独立计量闭合或任务终态。缺响应头、原调用或模型错绑、送出未确认、资格失效或权威未知均不推进写入，不猜引用，不因拒绝推定原写未发生。

| 操作 | 必须使用的原参数及响应锚点 | 拒绝、未知与恢复 |
|---|---|---|
| `reserveArtifactSubmission` | `Idempotency-Key=submission_key`；JSON `binding,manifest_schema_version,storage_policy_ref,manifest_digest,items`；`201 Location` 指向原批次，返回 `submission_id,submission_key,manifest_digest,state,uploads` | 同键原回执不延长期限；异参 `409002`；回执未知时在原有效写资格内仅同键同参，失租交任务中心查原坐标 |
| `uploadArtifactPart` | 原 `upload_id` 与 `part_no=1`，`Content-Type: application/octet-stream`、`Content-Length`、`Content-Digest`；`200` 只返回 `upload_id,part_no,state=VERIFIED,size_bytes,digest`，长度及摘要取已验证实际字节 | 核对原清单和实际字节；要续写必须仍有当前 `UPLOAD` 资格，且 PUT 在原段事务内再次确认未启动、无在途写者并原子登记唯一写者。`VERIFIED` 同参只读回执；`INTENT`、`UNKNOWN` 不重复物理写 |
| `getArtifactPart` | 仍有当前写资格时，按原 `upload_id` 与 `part_no=1` 只读，不传正文或 Query；`200` 返回 `upload_id,part_no,state,size_bytes,digest` | `PENDING` 仅在权威确认从未启动该段写入且无在途写者时返回；`INTENT` 表示原写意图已登记，`UNKNOWN` 表示事实未确认。只有 `VERIFIED` 带实际长度和摘要，其余两字段为 `null`，期望值仍取原清单，不从响应复制 |
| `commitArtifactSubmission` | 原 `submission_id`、`Idempotency-Key=commit_key`、JSON `manifest_digest,binding_digest`；`202 Location` 指向原 `operation_id`，返回 `operation_id,status,submission_id` | 创建、段上传、封存受理及最终提交前均复验本阶段实时资格；资格失效不推进写入，但不得据此断言原提交不存在 |
| `getArtifactOperation` | 原 `operation_id`；只在 `SUCCEEDED` 返回原 `proof_ref` 与非空精确 Ref 集 | Worker 只在成功回执与原清单匹配且仍有报告权时上报；回执和历史事实不能替代接纳 |
| `lookupArtifactCommitment` | Query 必填 `task_id,attempt_id,source_kind=BACKGROUND,execution_id,epoch,purpose=RELEASE,evidence_use`；`execution_id` 等于原 `claim_id`；`ACCEPTANCE` 必填 `proof_ref`，`FACT` 发现可省略 | `FACT` 可返回原提交或原批次/操作状态，不出完整性证据；`ACCEPTANCE` 返回原证明及限时 `evidence_ref`、精确版本集、保留修订和 `expires_at`，不出保护；404、超时或不可见均不证明未写 |

**原段丢响应。** PUT 未到达时，GET 如能权威确认 `PENDING` 且当前资格仍有效，Worker 只可在原 `upload_id + part_no` 续写原字节；若 GET 后另一写者先登记，实际 PUT 复验阻止第二次物理写。GET 返回 `INTENT`、`UNKNOWN`、超时或 404 均不是重写依据；`VERIFIED` 则核对实际长度、摘要后继续原封存。失租时 Worker 不再上传，也不能用旧写身份查证；任务中心用本域恢复身份核对原批次或原操作，不代写段。

**原证明发现与接纳。** Worker 成功报告仍只带原 `artifact_refs`，不增加证明字段。任务中心缺可信 `proof_ref` 时先按原领取与成果用途查 `FACT`；确认原证明后才以其 `proof_ref` 查 `ACCEPTANCE`，核对确切 Ref 集及限时完整性，再按已登记的原 `acceptance_id` 核对保护。已有可信原证明无需补查 `FACT`。查无、超时、原证明错绑或状态未决均不宣告未写或接纳成功。

### 申请后台接纳保护：`PUT /internal/v1/artifact-acceptance-holds/{acceptance_id}`

**接口概要**

- 调用方：任务中心专用工作负载；原接纳登记已持久化。
- 幂等锚点：路径中的原 `acceptance_id`，无额外幂等键。

**请求 Header**

| Header | 类型 | 必填 | 说明 |
|---|---|---|---|
| `Authorization` | Bearer | 是 | `artifact.background.hold.write`；同时校验服务 mTLS。 |
| `Content-Type` | 媒体类型 | 是 | `application/json`。 |

**请求参数**

| 参数 | 位置 | 类型 | 必填 |
|---|---|---|---|
| `acceptance_id` | Path | 不透明 ID | 是 |
| `proof_ref`,`evidence_ref`,`retention_revision` | Body | 不透明 ID | 是 |
| `version_ids` | Body | 单元素版本 ID 数组 | 是 |
| `accept_before` | Body | UTC RFC3339 | 是 |

**响应约定**

- `200`：返回 `acceptance_id,hold_ref,status,proof_ref,version_ids,accept_before`；首次取得为 `HELD`，同键读回当前状态，不重建已释放保护。
- `409`：原键异参、清理已关闸、证据失效或不能在截止前完成；不改写原约束。
- 完整匹配原证明、版本及保留修订才能取得。与清理串行裁决；保护不授员工读权。过 `accept_before` 不能接纳，但不能自动释放保护。

**调用示例**

```http
PUT /internal/v1/artifact-acceptance-holds/acceptance_01 HTTP/1.1
Host: artifact.internal.example
Authorization: Bearer <task-hold-write>
Content-Type: application/json

{"proof_ref":"proof_01","evidence_ref":"evidence_01","retention_revision":"retention_01","version_ids":["version_01"],"accept_before":"2026-12-27T02:00:30Z"}
```

### 查原后台接纳保护：`GET /internal/v1/artifact-acceptance-holds/{acceptance_id}`

**接口概要**

- 调用方：任务中心专用工作负载；仅查原决定对应的保护，不重放 PUT。

**请求 Header**

| Header | 类型 | 必填 | 说明 |
|---|---|---|---|
| `Authorization` | Bearer | 是 | `artifact.background.hold.read`；同时校验服务 mTLS。 |

**请求参数**

| 参数 | 位置 | 类型 | 必填 |
|---|---|---|---|
| `acceptance_id` | Path | 不透明 ID | 是 |

**响应约定**

- 无 Query 或 Body。`200` 字段同申请回执，`status=HELD` 或 `RELEASED`。未知、404、超时或错绑定不证明持有或释放，不推进成功。
- 仅当成果服务取得 A14 的原持久决定并核对完整后台绑定，才在本域释放；不提供释放命令。

**调用示例**

```http
GET /internal/v1/artifact-acceptance-holds/acceptance_01 HTTP/1.1
Host: artifact.internal.example
Authorization: Bearer <task-hold-read>
```

```json
{"code":0,"message":"success","data":{"acceptance_id":"acceptance_01","hold_ref":"hold_01","status":"HELD","proof_ref":"proof_01","version_ids":["version_01"],"accept_before":"2026-12-27T02:00:30Z"}}
```

## A0 08–14 读取、逻辑头与内容访问（待联签）

详见[A0 评审台账 §A0 08–14](<../../../openspec/changes/archive/2026-12-28-implement-unified-artifact-service/api.md#a0-0814>)及同目录机器稿。08–10 只返回授权元数据，11 由任务中心独立决定并按原 head 比较，12 绑定原版本及设备，13–14 由受管内容源逐次核权。控制面 19–21 不增加路由，不能以普通运行详情、旧票据或当前 head 代替原版本。治理验真、原键查证、设备证明与 HTTP 例外待联签。

## 控制面消费归属

`listTaskArtifacts`、`getArtifact`、`issueArtifactTicket` 均以成果服务为目标；BFF 只转换已授权元数据及票据，不传文件正文。公开路径和 Schema 保持现行 121 项基线。WORKFLOW 只由任务中心在首次或恢复接纳时核验引擎终态及原 `result_ref`；普通读取（含票据签发及兑付）只取任务中心已接纳的确切 Ref 与当前可见性，并在线核验当前主体、对象和来源权限，不回查 Engine。执行方正常只取原封存操作回执，批次、分段及 FACT 查证按需调用，均不替代任务中心的 ACCEPTANCE 与接纳保护。成果提交成功不等于根任务成功或普通用户可读。本次流程修订已纳入 2026-12-26 正式技术设计基线；不等于接口已联合评审或冻结。A0 详细线规须补齐，私有受众、Location、票据绑定和容量限制按联合冻结结果执行。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `POST /internal/v1/artifact-submissions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/artifact-submissions`
- 原文归属：接口目录
- 用途：按原执行坐标及逐 slot 来源清单申请提交；
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 用途（续）：跨纪元补提交须受独立决定及同一执行围栏约束；
- 用途（续）：Body 上限 65,536 字节

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/artifact-submissions HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/artifact-submissions/{submission_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/artifact-submissions/{submission_id}`
- 原文归属：接口目录
- 用途：查批次与上传要求
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `submission_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/artifact-submissions/submission_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `PUT /internal/v1/artifact-uploads/{upload_id}/parts/{part_no}`

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/artifact-uploads/{upload_id}/parts/{part_no}`
- 原文归属：接口目录
- 用途：按精确段坐标及摘要上传
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `upload_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `part_no` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
PUT /internal/v1/artifact-uploads/upload_id_demo_001/parts/1 HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/artifact-uploads/{upload_id}/parts/{part_no}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/artifact-uploads/{upload_id}/parts/{part_no}`
- 原文归属：接口目录
- 用途：查原段持久回执
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `upload_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `part_no` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/artifact-uploads/upload_id_demo_001/parts/1 HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/artifact-submissions/{submission_id}/commitments`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/artifact-submissions/{submission_id}/commitments`
- 原文归属：接口目录
- 用途：异步提交封存操作
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `submission_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/artifact-submissions/submission_id_demo_001/commitments HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/artifact-operations/{operation_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/artifact-operations/{operation_id}`
- 原文归属：接口目录
- 用途：查原提交操作与结果
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/artifact-operations/operation_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/artifact-commitments`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/artifact-commitments`
- 原文归属：接口目录
- 用途：`FACT` 查原事实，`ACCEPTANCE` 按精确原证明取独立完整性证据，均不授内容访问或恢复许可
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 未在本处逐字段定义；沿用原说明或权威分册，不推定为空。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/artifact-commitments HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/tasks/{task_id}/artifacts`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/artifacts`
- 原文归属：接口目录
- 用途：按当前权限及根任务真实接纳结果读取成果列表
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/tasks/task_id_demo_001/artifacts HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/artifacts/{artifact_id}/versions/{version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/artifacts/{artifact_id}/versions/{version_id}`
- 原文归属：接口目录
- 用途：指定不可变版本元数据
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `artifact_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `version_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/artifacts/artifact_id_demo_001/versions/version_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/artifacts/{artifact_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/artifacts/{artifact_id}`
- 原文归属：接口目录
- 用途：当前授权逻辑成果元数据
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `artifact_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/artifacts/artifact_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/artifacts/{artifact_id}/head-decisions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/artifacts/{artifact_id}/head-decisions`
- 原文归属：接口目录
- 用途：按原决定及条件更新逻辑头
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `artifact_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/artifacts/artifact_id_demo_001/head-decisions HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/artifacts/{artifact_id}/access-tickets`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/artifacts/{artifact_id}/access-tickets`
- 原文归属：接口目录
- 用途：当前主体和设备范围的访问票据
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `artifact_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

**控制面 21 接入候选（待联签）**：首次签发和有效的同键恢复均返回可核验的私有动作绑定证据，绑定同一票据的受管 URL、原绝对截止、确切 `id/version_id/digest` 和唯一原动作 `READ` 或 `DOWNLOAD`。私有回执显式回显动作或给出等价的权威证明，不能由控制面回填；凭证继续按签发主体、环境、设备与实际读取时的当前权限约束。缺证据、错配动作或错绑票据时不得转交 URL；不得把有效期续签或追认为另一动作。私有字段与证明承载未冻结；公开接口仍使用既有 `Ticket`，实际读链仍由成果服务逐次裁决。其余响应约定以权威协议为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/artifacts/artifact_id_demo_001/access-tickets HTTP/1.1
Host: example.invalid
```

### `GET /api/v1/artifact-access/{ticket_id}/content`

**接口概要**

- 方法：`GET`
- 路径：`/api/v1/artifact-access/{ticket_id}/content`
- 原文归属：接口目录
- 用途：受管 HTTPS 内容读取与 Range
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Range` | 见原约定 | 见原约定 | `Range` |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `ticket_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /api/v1/artifact-access/ticket_id_demo_001/content HTTP/1.1
Host: example.invalid
```

### `HEAD /api/v1/artifact-access/{ticket_id}/content`

**接口概要**

- 方法：`HEAD`
- 路径：`/api/v1/artifact-access/{ticket_id}/content`
- 原文归属：接口目录
- 用途：无正文的内容元数据与条件响应
- 权威线规状态：见页首 OpenSpec 覆盖台账；未覆盖的来源/视图仍待联签，下表不补造缺失线规。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `ticket_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
HEAD /api/v1/artifact-access/ticket_id_demo_001/content HTTP/1.1
Host: example.invalid
```
