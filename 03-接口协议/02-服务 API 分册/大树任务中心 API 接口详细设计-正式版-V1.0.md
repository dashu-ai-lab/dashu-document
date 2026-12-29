# 大树任务中心 API 接口详细设计-正式版-V1.0

> **2026-12-25 研发范围调整：** `startIndexRun` 及集中 `index-runs` 的既有契约仅供兼容/延期评估，不作为首期实施或验收要求；不静默改变协议语义，退出或兼容另行冻结。实际代码检索在获准桌面/Worker 工作区按需进行。

> `dashu-task` 是物理服务的统一 HTTP 契约主分册。原领域分册归入模块附件，在同一宿主下装配，字段及报文唯一正文保留在对应附件。原评审接口和新候选均不等于实际路由已上线。遵循[技术主方案](<../../01-现行技术方案/大树任务中心服务技术方案-正式版-V1.0.md>)、[公共约定](<大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面协议](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)；核心任务与执行时序以[总体方案 V3.5 图 2A/2B](<../../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>)为基准。

**文档状态：正式版 V1.0（2026-12-28 按项目确认转正式版，仅为任务中心服务 API 的设计定稿）。** 原节号、§2 宿主目录与逐接口定义索引保留，字段及报文唯一正文仍归两份模块附件；本版作为后续实现、联签与验收的现行设计基线。

**定稿范围与启用状态（本节为全篇状态解释的权威）：**

| 范围 | 定稿状态 | 启用约束 |
|---|---|---|
| §1–§3 宿主边界、§2 基础档目录分档、§2.1 Worker 后台目标档 5 项、§2.2 P0-BG 计量交接 11 项、模块字段报文归属及逐接口定义索引 | 纳入正式 V1.0 设计基线；`check_task_api.py` 的 74/74 目录与机器契约对应、58/58 基础档机器覆盖是静态一致性结论 | 机器稿文件名中的 `review`/`target` 为历史稳定文件坐标；实际身份、受众、路由、权限动作与持久权威仍待联合冻结和接线，不宣称候选已挂载或已注册 |
| §4 联合验收、§4.1 逐接口通过状态、§5 方案追溯与联合待决矩阵、§5A 研发主线受理私有候选 | 设计侧验收判据、待决矩阵及候选分档与默认禁用状态定稿 | `目录通过`/`投影通过`/`专项通过` 不等于私有协议冻结或现场验收；`POST /internal/v1/rd-task-acceptances` 等候选仍待联合签认，不新增正式操作、不开放发起入口 |
| §6 权限动作候选、A01–A14／C01–C03 联合评审、A08-R 与已移交的 11 组门禁 | 设计规则、评审编号与候选形状定稿；25 项权限动作仍不登记，11 组门禁均为 `GATE_PENDING`，见[阶段边界与门禁移交](<../../openspec/changes/archive/2026-12-27-task-center-api/design.md#阶段边界与门禁移交>) | 移交 ≠ 解除 ≠ 启用；逐组回签、权限登记单、4 步真实联验及证据类型仍按承接的实施／验收 change 收证，候选不挂载 |
| 控制面公开 `/api/v2` V1.0.10 | 按既有正式协议不变，仅作公开投影核验 | 不新增公开路由或正式操作；公开接口通过状态不传递到下游私有接口 |

本次定版不改变 §1–§6 及逐接口定义索引的既有正文、目录、字段与示例，不改变 74 项目录与 OpenAPI 静态对应、两份模块附件的评审稿状态、公共约定、控制面 V1.0.10 及对端正式线规；已明确的设计不因待会签标记重新选择目标协议，原评审记录中的待会签、候选及待确认标记对上表已定稿范围仅表示尚待实现接线或真实验证。设计定稿不代表责任域联签、契约冻结、权限登记、候选启用、路由注册、真实联验或生产放行；`check_task_api.py` 的 `GATE_PENDING` 11 组不关闭，TC-01–TC-07 增量规格未合并进 `openspec/specs/`，主规格基线不变。实质性接口变更须另行评审并通过 OpenSpec 管理。

## 1. 统一入口、鉴权与边界

地址按总体方案 §11.1 落在 `dashu-task`；同宿主只有一个私有业务 HTTP 监听，不为每个模块配置独立地址。员工经 BFF，运行方凭窄工作负载受众；宿主受众与领域动作同时核验，租户、环境、主体来自可信身份。组内应用端口实际执行与外部 API 同一业务验证，不调用自己的 HTTP；不得跨模块访问仓储或跳过原幂等/条件写。

计划调度调用协调模块使用进程内受理端口，而非访问自身 HTTP；`scheduled-task-acceptances` 是独立契约及潜在跨宿主适配边界。Worker 主动领取、运行配置、调试输入按各自受众。根任务及尝试归任务中心；成果列表 `listTaskArtifacts` 已归成果服务，不注册旧任务列表副本。

- 私有接口默认 `/internal/v1`，`GET /catalog` 等原生特殊入口按各自线规。成功/错误为平台三字段信封，真实 HTTP 状态、`X-Request-ID`、`Cache-Control: no-store`、401/405 和条件头遵循公共约定。201/202 的 `Location` 按具体契约指向持久创建的对象或已受理操作的权威查询入口。任务中心持有的任务和操作由本宿主查询；`requestRequirementReview` 由任务中心协调，但审批对象归企业审批权威。返回审批引用时按对应契约指向其受控查询入口，不在任务中心伪造审批对象或查询路径。202 不等于执行成功或审批通过。
- 写命令 `Idempotency-Key`、适用强 ETag、源字段、枚举及拒绝报文以详细附件为准；未知结果沿原键查证。同一宿主的 `GET /internal/v1/diagnostic-links?domain=...` 为单一诊断入口，按逻辑模块精确验权，不聚合扫库。

### 1.1 结果上报与成果接纳（联合冻结候选）

`completeClaim` / `completeWorkerClaim` 接收的是报告，不把客户端的 `Ref` 或结果状态当证据。任务中心用独立接纳动作查执行终止、真实调用和计量、现纪元及确切成果版本；不得复用要求已有接纳记录的员工列表、详情或票据接口。当前 `Complete` 的 `VerifyResult` 与 `AuthorizeArtifacts` 调用边界须按此适配；员工判权保留在终态后的读路径，执行本身越权仍阻断接纳。

**后台计量门禁（联审候选）：** 依[任务协调附件 §4.7.1、§4.12](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)，任务中心在本域短事务之外，先按原四元组查证网关调用集合 `CLOSED`，再读取计量 `readAttemptMeteringFacts` 并逐项核验；在终态事务中仍需核验当前纪元并绑定原 `closure_ref` 与查证结果。无确证的空集合、未决、错绑或冲突均不接纳成功。该读取独立于成果服务的接纳决定查证，不延长执行租约，也不向任务中心开放计量写入。仅适用 P0-BG，不扩展本机或工作流。

任务中心持久登记 `acceptance_id`（服务端生成并与原结果命令幂等绑定），在无任务写锁时取得成果域的精确版本保护回执，再在本库短事务核对现纪元、取消、决定状态、有效期及证据绑定，原子保存终态与 `ACCEPTED`；不能接纳则按权威事实关闭为 `CLOSED_WITHOUT_ACCEPTANCE`，未知保留待核对。关旧决定与写成功互斥；原命令重放不因证据过期改写已完成终态。提供给成果域的是独立窄只读决定事实，不回调成果服务、不返回用户票据；具体线规待联合冻结，不新增当前已注册的路由。BACKGROUND 无外部输入首验另由窄执行事实端依据锁定配置和受控记录证明空来源。详见[成果服务主方案](<../../01-现行技术方案/大树统一成果服务技术方案-正式版-V1.0.md>) §5.2.2、§6.1.1。

## 2. 宿主 API 清单

下表涵盖旧评审迁移操作、既有公开消费者私有投影和新增评审候选（按方法和路径去重）；候选通用诊断入口另按公共约定。原评审操作仍需确认实际身份、路由和持久权威；未收入机器可读 OpenAPI 的新操作和增量待冻结，不能当作生产注册。

| 所属模块 | 方法与目标路径 | 契约状态 | 现有操作标识（如有） |
|---|---|---|---|
| 任务协调 | `GET /internal/v1/tasks` | 原评审迁移 | `listTasks` |
| 任务协调 | `POST /internal/v1/tasks` | 原评审迁移 | `startTask` |
| 任务协调 | `POST /internal/v1/task-drafts/preview` | 原评审迁移 | `previewTask` |
| 任务协调 | `GET /internal/v1/tasks/{task_id}` | 原评审迁移 | `getTask` |
| 任务协调 | `GET /internal/v1/task-operations/{operation_id}` | 原评审迁移 | `getTaskOperation` |
| 任务协调 | `GET /internal/v1/tasks/{task_id}/events` | 原评审迁移 | `listTaskEvents` |
| 任务协调 | `POST /internal/v1/tasks/{task_id}/cancellations` | 原评审迁移 | `cancelTask` |
| 任务协调 | `POST /internal/v1/tasks/{task_id}/continuations` | 原评审迁移 | `continueTask` |
| 任务协调 | `POST /internal/v1/tasks/{task_id}/claims` | 原评审迁移 | `claimTask` |
| 任务协调 | `GET /internal/v1/tasks/{task_id}/claims/{claim_id}` | 原评审迁移 | `getClaim` |
| 任务协调 | `POST /internal/v1/tasks/{task_id}/claims/{claim_id}/renewals` | 原评审迁移 | `renewClaim` |
| 任务协调 | `POST /internal/v1/tasks/{task_id}/claims/{claim_id}/events` | 原评审迁移 | `recordClaimEvent` |
| 任务协调 | `POST /internal/v1/tasks/{task_id}/claims/{claim_id}/results` | 原评审迁移 | `completeClaim` |
| 任务协调 | `GET /internal/v1/workflow-templates` | 原评审迁移 | `listTemplates` |
| 任务协调 | `GET /internal/v1/workflow-templates/{template_id}/versions/{version_id}` | 原评审迁移 | `getTemplateVersion` |
| 任务协调 | `POST /internal/v1/workflow-templates/recommendations` | 原评审迁移 | `recommendTemplates` |
| 任务协调 | `GET /internal/v1/workflow-instances` | 原评审迁移 | `listFlows` |
| 任务协调 | `POST /internal/v1/workflow-instances` | 原评审迁移 | `startFlow` |
| 任务协调 | `GET /internal/v1/workflow-instances/{workflow_instance_id}` | 原评审迁移 | `getFlow` |
| 任务协调 | `POST /internal/v1/workflow-instances/{workflow_instance_id}/material-confirmations` | 原评审迁移 | `confirmMaterials` |
| 任务协调 | `POST /internal/v1/workflow-instances/{workflow_instance_id}/resubmissions` | 原评审迁移 | `resubmitFlow` |
| 任务协调 | `POST /internal/v1/workflow-instances/{workflow_instance_id}/dispatch-reconciliations` | 原评审迁移 | `reconcileDispatch` |
| 任务协调 | `GET /internal/v1/todos` | 原评审迁移 | `listTodos` |
| 任务协调 | `GET /internal/v1/todos/{todo_id}` | 原评审迁移 | `getTodo` |
| 任务协调 | `GET /internal/v1/todos/count` | 原评审迁移 | `getTodoCount` |
| 任务协调 | `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding` | 原评审迁移 | `readCurrentTaskExecutionBinding` |
| 任务协调 | `POST /internal/v1/worker-claims` | 原评审迁移 | `claimNextBackgroundTask` |
| 任务协调 | `GET /internal/v1/worker-tasks/{task_id}/claims/{claim_id}` | 原评审迁移 | `readWorkerClaim` |
| 任务协调 | `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/renewals` | 原评审迁移 | `renewWorkerClaim` |
| 任务协调 | `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/events` | 原评审迁移 | `recordWorkerClaimEvent` |
| 任务协调 | `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/results` | 原评审迁移 | `completeWorkerClaim` |
| 任务协调 | `POST /internal/v1/worker-runtime-authorizations` | 原评审迁移 | `checkWorkerRuntimeAuthorization` |
| 任务协调 | `POST /internal/v1/runtime-config-resolutions` | 原评审迁移 | `resolveRuntimeConfig` |
| 任务协调 | `GET /internal/v1/runtime-configs/{config_id}/versions/{version_id}` | 原评审迁移 | `readEffectiveRuntimeConfig` |
| 任务协调 | `POST /internal/v1/interactive-runtime-config-resolutions` | 原评审迁移 | `resolveInteractiveRuntimeConfig` |
| 任务协调 | `POST /internal/v1/interactive-runtime-sessions/{session_id}/closures` | 原评审迁移 | `closeInteractiveRuntimeSession` |
| 任务协调 | `POST /internal/v1/non-task-runtime-config-checks` | 原评审迁移 | `checkNonTaskRuntimeConfig` |
| 计划调度 | `POST /internal/v1/schedule-plans` | 新私有候选 | `createSchedulePlan` |
| 计划调度 | `GET /internal/v1/schedule-plans` | 新私有候选 | `listSchedulePlans` |
| 计划调度 | `GET /internal/v1/schedule-plans/{plan_id}` | 新私有候选 | `getSchedulePlan` |
| 计划调度 | `PATCH /internal/v1/schedule-plans/{plan_id}` | 新私有候选 | `updateSchedulePlan` |
| 计划调度 | `POST /internal/v1/schedule-plans/{plan_id}/state-changes` | 新私有候选 | `changeSchedulePlanState` |
| 计划调度 | `GET /internal/v1/schedule-plans/{plan_id}/occurrences` | 新私有候选 | `listScheduleOccurrences` |
| 计划调度 | `POST /internal/v1/schedule-event-occurrences` | EVENT 延期候选，不纳入首期 | `recordScheduleEvent` |
| 计划调度 | `POST /internal/v1/schedule-occurrences/{occurrence_id}/reconciliations` | 新私有候选 | `reconcileScheduleOccurrence` |
| 任务协调 | `GET /internal/v1/projects/{project_id}/tasks` | 公开投影候选 | `listProjectTasks` |
| 任务协调 | `POST /internal/v1/requirements/{requirement_id}/reviews` | 公开投影候选 | `requestRequirementReview` |
| 任务协调 | `POST /internal/v1/repositories/{repository_id}/index-runs` | 兼容／延期评估，不纳入首期 | `startIndexRun` |
| 任务协调 | `POST /internal/v1/dev-tasks` | 公开投影候选 | `startDevTask` |
| 任务协调 | `POST /internal/v1/quota-prechecks` | 联合评审未冻结 | `checkTaskQuota` |
| 任务协调 | `POST /internal/v1/workflow-debug-runs` | 交接增量候选 | `acceptWorkflowDebugRun` |
| 任务协调 | `POST /internal/v1/workflow-debug-admission-checks` | Definition 专用只读门禁候选 | `checkWorkflowDebugAdmission` |
| 任务协调 | `POST /internal/v1/workflow-runtime-authorizations` | 交接增量候选 | `authorizeWorkflowRuntime` |
| 任务协调 | `POST /internal/v1/workflow-debug-inputs/read` | 交接增量候选 | `readWorkflowDebugInputs` |
| 任务协调 | `POST /internal/v1/workflow-release-inputs/read` | W1 正式发布输入只读候选，待联合登记 | `readWorkflowReleaseInput` |
| 任务协调 | `POST /internal/v1/scheduled-task-acceptances` | 跨宿主交接候选，A08-R 未联签不挂载 | `acceptScheduledTask` |
| 任务协调 | `GET /internal/v1/task-materials` | 联合评审未冻结 | `listTaskSourceMaterials` |
| 任务协调 | `GET /internal/v1/artifact-acceptance-decisions/{acceptance_id}` | 联合评审未冻结，成果服务专用只读 | `getArtifactAcceptanceDecision` |

### 2.1 Worker 后台目标档（独立评审，不新增路由）

以下五项均由 `dashu-task` 接收，在 `openapi.worker-task-background-target-v1-review.yaml` 中独立存档。每项与基础档有意共用方法、路径和 `operationId`，不计作第二条注册；只有可信首次登记或原持久绑定决定 `P0_BG_TARGET_V1`，不得按请求形状、缺头或验权失败回退基础档，不得同时挂载两个处理器。未联签不切档；任务中心、Identity、Worker/部署共同确认原登记、窗头、证书、配置与换证／恢复证据，见 C02/C03。2026-12-27 [Worker 候选版审核归档](<../../openspec/changes/archive/2026-12-27-harness-worker-api/design.md#joint-sign-off>)已记录本地审核同意 BG-J01–BG-J05（覆盖 D1–D18）；文档候选已封版，正式契约仍未联签、未启用。逐环境登记、双后端、20 秒出口保护与 40 秒停止交付预留的实测及 REL-05 验收均不能由本地审核替代。

| 宿主 | 方法与目标路径 | 契约状态 | 操作标识 |
|---|---|---|---|
| dashu-task | `POST /internal/v1/worker-claims` | P0_BG_TARGET_V1 待联签 | `claimNextBackgroundTask` |
| dashu-task | `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding` | P0_BG_TARGET_V1 待联签 | `readCurrentTaskExecutionBinding` |
| dashu-task | `GET /internal/v1/runtime-configs/{config_id}/versions/{version_id}` | P0_BG_TARGET_V1 待联签 | `readEffectiveRuntimeConfig` |
| dashu-task | `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/results` | P0_BG_TARGET_V1 待联签 | `completeWorkerClaim` |
| dashu-task | `POST /internal/v1/worker-runtime-authorizations` | P0_BG_TARGET_V1 待联签 | `checkWorkerRuntimeAuthorization` |

### 2.2 P0-BG 计量交接（按接收宿主分列，不挂载）

`openapi.task-metering-handoff-v1-review.yaml` 按 `x-owner` 标明接收宿主：两项在任务中心、四项在计量、五项在模型网关适配层。相同 `/internal/v1` 前缀不是同一宿主；调用方不能用任务中心凭据或入口替代计量、网关身份。以下独立于 §2 基础目录；正式设计基线不等于已登记权限或已启用，均待 M-04／真实联验。追踪头沿用协调附件的公共引用，不参与权威、幂等或授权判断。

| 宿主 | 方法与目标路径 | 契约状态 | 操作标识 |
|---|---|---|---|
| dashu-task | `GET /internal/v1/tasks/{task_id}/root-budget-basis` | 计量交接待联合登记 | `readRootBudgetBasis` |
| dashu-task | `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/root-budget-binding` | 计量交接待联合登记 | `readExecutionRootBudgetBinding` |
| dashu-metering | `POST /internal/v1/root-budget-preparations/{preparation_id}` | 计量交接待联合登记 | `prepareRootBudget` |
| dashu-metering | `GET /internal/v1/root-budget-preparations/{preparation_id}` | 计量交接待联合登记 | `readRootBudgetPreparation` |
| dashu-metering | `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/metering-facts` | 计量交接待联合登记 | `readAttemptMeteringFacts` |
| model-gateway-adapter | `POST /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-gate` | 计量交接待联合登记 | `initializeAttemptInvocationGate` |
| model-gateway-adapter | `POST /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-closure` | 计量交接待联合登记 | `closeAttemptInvocations` |
| model-gateway-adapter | `GET /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-closure` | 计量交接待联合登记 | `readAttemptInvocationClosure` |
| model-gateway-adapter | `GET /internal/v1/gateway/tasks/{task_id}/attempts/{attempt_id}/invocation-closures/{closure_ref}/members/{invocation_id}` | 计量交接待联合登记 | `readClosedAdmissionMember` |
| dashu-metering | `POST /internal/v1/usage/invocations/{invocation_id}/admission-finalizations` | 计量交接待联合登记 | `finalizeUnknownBackgroundAdmission` |
| model-gateway-adapter | `GET /internal/v1/gateway/invocations/{invocation_id}/metering-evidence` | 计量交接待联合登记 | `readInvocationMeteringEvidence` |

## 3. 模块字段与报文（唯一详细正文）

- [任务协调详细字段、固定报文、错误与恢复](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)
- [计划调度详细字段、固定报文、错误与恢复](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)

同宿主模块附件不是独立服务协议，也不各自生成连接地址或注册独立网关。在正式 API 冻结时按本清单装配统一宿主路由及 OpenAPI；已有 OpenAPI 的 Schema 与相应附件同步，未冻结的候选逐项核对调用身份、权限动作、错误码、Location 及恢复。旧 Governance 三项 Dify 专属操作不得迁入。

## 4. 联合验收

以 §2 每行作为验收项，不按旧路由反向决定目标。`dashu-task/check_task_api.py` 检查主清单与机器契约双向对应、共享报文同步；非零退出阻止契约冻结，不能通过删除候选清单或填充占位响应规避。计划调度 8 项及受理适配 1 项纳入 `openapi.schedule-review.yaml`，尚未注册。`quota-prechecks`、`task-materials` 和 `artifact-acceptance-decisions` 已在协调 OpenAPI 登记具体报文，以 `JOINT_REVIEW_REQUIRED` 显式阻断冻结；确认标准见协调附件 §6 和本分册 §6.3。机器覆盖 58/58 只说明登记完整，不替代逐项联合评审与真实装配验收。

| 验收域（覆盖 §2 对应每条操作） | 必须补齐的可追溯证据 |
|---|---|
| 根任务、项目投影、待办、标准流程 | 公开和私有的路径、状态、字段、Location；BFF 代员工和对象动作；实际挂载；任务操作、审批引用及待办的各自权威；分页撤权、同键异参、并发审批续办、重启恢复。 |
| 本机与后台 Harness | 设备与 Worker 身份隔离；领取、续租、事件、结果的真实 HTTP 回包；锁定配置、围栏和占位事务；旧纪元、竞争取消、撤权和未知回执；后台独立验证分档公平、积压出队和可信释放。 |
| 工作流、调试与跨引擎 | Definition/Engine 的独立动作与身份；任务、派发、原 run、最后节点和输入版本的权威关联；取消与在途派发、原键查证、单次续办；不得用旧 Dify 路径替代。 |
| 计划和外部事件 | BFF、事件核验、运维与内部协调权限分开；计划修订与发生持久化；同发生受理一次、停用与派发先后、丢回执恢复；[A08-R](#a08-receipt-readback) 未签认不挂载跨宿主 HTTP 适配；不存在公开投影时不注册公开入口。 |
| 成果保护、材料和额度 | 精确版本保护、接纳决定、实际计量与读权分离；相应服务持有权威数据；分别验证未知、撤权和重复读取，无假空页或假终态。 |

- 核验上述路由无重复、实际宿主路径/受众和公开消费者双向字段投影；每个模块保留正常、拒绝、重复、未知回执及过期/撤权测试。
- 同进程调用和外部调用均走应用用例，验证模块事务、数据隔离、宿主重启及原键恢复，不能因共享进程而跳过权威检查。
- 发布前补齐候选机器可读 OpenAPI、实际路由和数据角色；静态目录完整不代表实际装配或生产验收。
- 首期可直接校验的候选：后台领取成功必须使用 `P0WorkerPullResult`，不得接受通用非空资源清单；计划创建与修改只允许 CRON。运行配置三处资源选集使用与 `TaskInput` 同一按 `resource_ref.id` 判重约束（`x-unique-resource-id` 需要业务语义校验，通用 JSON Schema 不会执行该扩展）。
- 计划与调试按统一幂等键及追踪约定；调试错误信封按实际 HTTP 状态限缩业务码。8 个首期相关计划操作与 5 个工作流操作（含 W1 正式发布输入候选）及 1 个成果决定查证操作的具体权限动作仍须联合登记；延期 EVENT 不计入首期门禁，不注册路由。只有受众、说明或通过 Schema 校验都不等于权限动作已定。

### 4.1 逐接口通过状态（2026-12-26）

**读法：** `目录通过` 仅指 §2 路径与 OpenAPI 一致；`投影通过` 另指同名公开/私有操作的成功状态码集合一致；`专项通过` 仅指表中点明的静态检查通过，可与前两项并列。**以上均不是接口正式冻结或现场验收通过。** 本表没有登记已完成私有协议全项签认或现场验收的接口，不据此变更已正式发布的公开协议。`待核/待签` 指主要剩余条件，不取代 §5、§6 和各模块门禁；`延期` 不因目录通过而启用。

| 操作 | 已通过的检查 | 私有冻结状态／剩余条件 |
|---|---|---|
| `listTasks` | 目录、投影通过 | 待核 C01 读身份与授权分页 |
| `startTask` | 目录、投影通过；P0-BG 提交身份分支有静态约束 | 待核 C01 其他分支及原操作回读，不将 P0-BG 通过扩展到全接口 |
| `previewTask` | 目录、投影通过 | 待核 C01 员工上下文；预览不创建、不预占、不授执行 |
| `getTask` | 目录、投影通过；快照水位 `0` 专项通过 | 待核 C01 对象可见性及读受众 |
| `getTaskOperation` | 目录、投影通过 | 待核 C01 独立读权；不凭地址、提交凭据或原键授读 |
| `listTaskEvents` | 目录、投影通过；事件起始序号及水位边界专项通过 | 待核 C01 读权、撤权续页及失效游标现场证据 |
| `cancelTask` | 目录、投影通过；专用 `200` 报文专项通过 | 待签停止、未决副作用及 A10 跨域竞争口径 |
| `continueTask` | 目录、投影通过 | 待签普通续改是新根还是原根新尝试及原键查证；C01 |
| `claimTask` | 目录、投影通过 | 待签 C01 原员工与设备身份载体；LOCAL 单独验收 |
| `getClaim` | 目录、投影通过 | 待签 C01 原设备绑定及独立读权 |
| `renewClaim` | 目录、投影通过 | 待签 C01；现场验证围栏、撤权及续租竞争 |
| `recordClaimEvent` | 目录、投影通过 | 待签 C01；现场验证原坐标、旧纪元及事件重放 |
| `completeClaim` | 目录、投影通过；保持 `200 data:Task` | 待签 C01/C03 原回执披露及 A14 成果接纳 |
| `listTemplates` | 目录、投影通过 | 待核 C01 当前员工与 Definition 按权过滤 |
| `getTemplateVersion` | 目录、投影通过 | 待核 C01、确切定义版本和读权 |
| `recommendTemplates` | 目录、投影通过 | 待核 C01、推荐结果不越过对象权限 |
| `listFlows` | 目录、投影通过 | 待核 C01 授权分页及任务／运行投影 |
| `startFlow` | 目录、投影通过；保留 `201` 已创建语义 | 待签内部 WORKFLOW 受理、绑定及丢回执恢复 |
| `getFlow` | 目录、投影通过 | 待核 C01 原实例／运行的可见性边界 |
| `confirmMaterials` | 目录、投影通过 | 待签当前版本材料、原待办和审批一次续办 |
| `resubmitFlow` | 目录、投影通过 | 待签旧决议失效与当前版本一次续办 |
| `reconcileDispatch` | 目录、投影通过 | 待签 Engine 原派发事实及未知回执处理；不重派 |
| `listTodos` | 目录、投影通过 | 待核 C01 当前办理资格与权威源 |
| `getTodo` | 目录、投影通过 | 待核 C01 对象与当前办理资格 |
| `getTodoCount` | 目录、投影通过 | 待核 C01，计数与列表同源，不将未知返回为零 |
| `readCurrentTaskExecutionBinding` | 目录通过 | 待签可信隔离、恢复限制解除及原运行绑定 |
| `claimNextBackgroundTask` | 目录通过；固定 `{}`、P0-BG 领取报文和身份组合专项通过 | 待签 C02 原键归属、三项期限、超窗查证；待验公平及容量 |
| `readWorkerClaim` | 目录通过；Worker 身份组合专项通过 | 待核 C02；只查当前资格，不恢复原轮询决定 |
| `renewWorkerClaim` | 目录通过；身份组合与 `CONTINUE/CANCEL` 报文专项通过 | 待验撤权、取消竞争和租约；不据续租结果推断停止 |
| `recordWorkerClaimEvent` | 目录通过；Worker 身份组合专项通过 | 待验原领取坐标、旧纪元和事件重放 |
| `completeWorkerClaim` | 目录通过；Worker 身份组合及 `200 data:Task` 静态口径 | 待签 C03 原回执披露及 A14 成果接纳 |
| `checkWorkerRuntimeAuthorization` | 目录通过 | 待核 Identity 对端实际受众、当前资格及撤权 |
| `resolveRuntimeConfig` | 目录通过；共享资源判重口径有静态检查 | 待核锁定发布、配置来源与运行态授权 |
| `readEffectiveRuntimeConfig` | 目录通过；`CONFIRM/EXECUTE` 坐标约束有静态检查 | 待核各分支实际受众与当前尝试绑定 |
| `resolveInteractiveRuntimeConfig` | 目录通过；共享资源判重口径有静态检查 | 待核交互会话身份和配置版本锁定 |
| `closeInteractiveRuntimeSession` | 目录通过 | 待核原会话、现时权限和重复关闭的实际回执 |
| `checkNonTaskRuntimeConfig` | 目录通过；契约仅保留 INTERACTIVE 分支 | 待核非任务只读身份及与任务执行准入隔离 |
| `createSchedulePlan` | 目录通过；CRON、停用、代次 `1`、空下次时间专项通过 | A01 待登记 |
| `listSchedulePlans` | 目录通过 | A02 待登记；授权分页 |
| `getSchedulePlan` | 目录通过 | A03 待登记；对象读权与 ETag |
| `updateSchedulePlan` | 目录通过 | A04 待登记；条件写与旧发生隔离 |
| `changeSchedulePlanState` | 目录通过；正式方案的停用/资格胜出原则已对齐 | A05 待登记；资格证据及竞态待验 |
| `listScheduleOccurrences` | 目录通过；`ACCEPTED` 须有任务及操作标识专项通过 | A06 待登记；员工／运维读权限 |
| `recordScheduleEvent` | 目录通过，仅保留候选 | 延期，首期不挂载 |
| `reconcileScheduleOccurrence` | 目录通过 | A07 待登记；原键只读查证受 A08-R 约束 |
| `listProjectTasks` | 目录、投影通过 | 待核项目权威与员工范围交集，分页不扩大权限 |
| `requestRequirementReview` | 目录、投影通过 | 待签需求版本和审批权威交接；审批对象不归任务中心 |
| `startIndexRun` | 目录、投影通过，仅保留兼容口径 | 延期，首期不挂载 |
| `startDevTask` | 目录、投影通过；主任务业务唯一与需求版本边界已对齐 | 待签跨命令键重复受理回包、阶段及交付轮次 |
| `checkTaskQuota` | 目录通过，已有候选报文 | R3/R4 未冻结；账户归因、单位与零价覆盖 |
| `acceptWorkflowDebugRun` | 目录通过 | A09 待登记；精确定义和调试范围待联验 |
| `checkWorkflowDebugAdmission` | 目录通过 | A11 待登记；Definition 专用只读资格 |
| `authorizeWorkflowRuntime` | 目录通过；八阶段、原绑定及命令查证专项通过 | A10 待登记；A10-D/V/F 受众、撤权、并发与查证待签 |
| `readWorkflowDebugInputs` | 目录通过；八坐标及原契约档专项通过 | A12 待登记；DEBUG 专用 Identity 及撤权待验 |
| `readWorkflowReleaseInput` | 目录通过；运行、纪元、双摘要和空材料专项通过 | A13 待登记；RELEASE 专用 Identity 及撤权待验 |
| `acceptScheduledTask` | 目录通过；固定请求及 `202` 样例专项通过 | A08 待登记；A08-R 未签不挂载跨宿主 HTTP 适配 |
| `listTaskSourceMaterials` | 目录通过；多源聚合不是直接投影 | R1/R2 未冻结；版本唯一解析、跨源分页与逐页撤权 |
| `getArtifactAcceptanceDecision` | 目录通过；三种 `200` 样例专项通过 | A14 动作待登记，接口未冻结；现时读权与精确保护匹配 |

## 5. 方案追溯与联合待决矩阵

本节按业务能力补充 §2 的逐操作登记。使用 `check_task_api.py --matrix` 按方法和完整宿主路径核对操作、公开投影、机器契约与权限登记，再回到本节判断适用范围和冻结阻塞。已对齐的报文不代表其后续状态迁移及权威证据一并冻结。变更待决项须带各权威方确认的报文、状态转换、条件写、拒绝与原键查证规则，不通过沿用旧实现补定。

控制面 `openapi.control-v2-handoff-review.yaml` 是独立交接候选，不得直接替换正式公开或目标私有报文。其 `Task` 新增 `settlement_state` 与 `delivery_visibility`，须与成果接纳和计量事实联合评审；正式公开、私有协调和交接候选的 `TaskEvent.sequence` 均从 `1` 起；`after_sequence=0` 与空任务流快照水位 `snapshot_sequence=0` 仍合法。领取内上报序号是独立编号空间：`STARTED` 固定为 `1`，`PROGRESS` 从 `2` 起且按同一领取连续接纳。私有 `Task` 快照与正式公开基线一致：`QUEUED`、`RECONCILING` 的 `artifact_refs` 必须为空数组，不新增字段、不把事件或原操作回执当作成果下载授权。

| 能力 / 关联操作 | 方案依据、调用方与事实权威 | 已有线规及冻结阻塞 |
|---|---|---|
| 普通任务、项目投影与待办：`previewTask`、`startTask`、`listTasks`、`getTask`、`listProjectTasks`、任务操作、事件及待办查询 | 总体方案 V3.5 图 2A/2B、任务中心主方案、控制面 V1.0.10；BFF 代员工，任务中心持有根任务、受理操作和任务事件，各待办源持有办理事实 | 普通提交 `202`、查询 `200`，需求任务必须带项目；撤权不得伪装空结果；`409001` 从任务快照水位续读。标准流程不复用普通提交报文。 |
| 本机与后台协议：本机 claim、Worker 主动领取、续租／事件／结果，以及运行配置和运行授权 | 任务中心主方案 §3.5、§4.2、§4.5，协调附件 §4.8–4.12；任务中心持有当前尝试与领取，Identity 签发凭据，运行网关核验动作 | 本机与 Worker 不共用领取，续租不续签凭据；Worker 续租须区分 `CONTINUE/CANCEL`。P0-BG 只验单模型且 `runtime_resources=[]`，不启用插件、MCP、Skill 或内置工具；P0-LOCAL 独立验收，不自动转后台。 |
| 安全恢复、后台容量与可信释放：领取、执行绑定、续租、取消、结果 | 任务中心主方案 §3.5、§4.2、§4.5；任务中心决策，Worker/运行环境提供退出、隔离或未执行的可核验证据 | 联合定稿 `WAIT/UNKNOWN/SAFE` 的证据、当前纪元围栏、解除恢复限制的条件写、原命令查证及执行位释放。后台公平状态、占位与领取须持久一致；租约过期、删除受理或容量观测都不是释放证据。 |
| 根预算与闭合事实：`prepareRootBudget`、`readRootBudgetPreparation`、`closeAttemptInvocations`、`readAttemptInvocationClosure`、`readAttemptMeteringFacts` | 总体方案 V3.5 图 2B、任务中心 §4、§4.3；任务中心协调，网关持有关闭与调用集合，计量持有根账户与账本 | 适用时只准备一次；可信匹配 `READY` 直接进入派发复验，回执未知才查原准备。可信匹配的完整 `CLOSED` 独立与计量快照核对，空集也核对；仅账务未决只刷新计量，闭合证据不可验真才查网关。候选报文见 `openapi.task-metering-handoff-v1-review.yaml`，不是宿主统一目录中的一组新增路由；权限和真实 `BG-M04` 待验。 |
| 成果保护与接纳决定：`completeClaim`、`completeWorkerClaim` 及工作流结果交接 | 总体方案 V3.5 图 2B、统一成果方案 §5.2.2、§6.1.1；任务中心持有接纳决定，成果服务持有精确版本及保护，计量服务持有账本 | §1.1 的目标边界已登记；待联合冻结保护回执、决定读取、失效与并发取消、终态原子落库及丢回执恢复。上报成功、员工有读权或只做完整性核验均不证明已接纳。 |
| 标准流程受理与普通成果续改：`startFlow`、`startTask`、`continueTask` | 总体方案 V3.5 图 2A/2B、任务中心主方案；BFF 代员工，任务中心持有实例、根任务和尝试，Engine 持有运行 | 公开流程 `201` 只证明实例持久创建；内部 WORKFLOW 受理命令、对象绑定、幂等、失败查证须联合冻结。普通成果续改拟新建根任务、保留父任务和原成果 Ref；执行重试仍属于原根。按控制面 §3.9 联验同键唯一受理、原历史不变及 09 → 08 查证，待联签。 |
| Engine 派发、取消与恢复：`reconcileDispatch`、`cancelTask`、工作流运行授权 | 任务中心 §4.2–4.4、Workflow Engine 技术方案；任务中心持有派发意图，Engine 持有 `run_id`、节点及停止事实 | 待定在途派发、停止核验与原运行恢复报文、状态映射、证据及超时回读。无 Harness 领取不证明 Engine 未启动；禁止换派发键、用历史 Dify 路由或假终态替代。 |
| 工作流授权与跨引擎子任务：A09–A13、W2/W3 交接 | Workflow Engine 专项 API §2A；Definition 核准定义校验，Engine 持有父运行，任务中心持有子任务 | 四项既有工作流候选加一项 W1 正式发布输入只读候选；运行授权按阶段区分，不将 DEBUG 当作 RELEASE。调试限授权对象及确切范围，单节点不回退整图。W2/W3 仍需联合确认父 run／节点／纪元／原意图绑定、唯一续办与丢回执查证。 |
| 审批一次续办：材料确认、退回重提、需求评审与审批后执行 | 任务中心主方案 §4.3–4.4、审批专项；审批域持有决议，任务中心持有版本化待续办状态，Engine 推进原运行 | 重提是 `200 + ReviewConfirmation`；待冻结决定与确切版本、待办和执行节点绑定，一次消费及并发/重启恢复；不因审批通过重起整个运行。 |
| 计划发生与派发资格：计划组、`scheduled-task-acceptances`、发生查证 | 计划调度附件；计划模块持有计划修订和发生，协调模块持有受理结果；同宿主走应用端口 | CRON 为首期。正式方案 §3.4 已定：停用先提交则旧发生不得取得资格；资格先提交只归入原在途交接；停用后不重发旧代次，同发生最多受理一次，未知按原键查证，已受理任务不自动取消。仍待联签资格证据及期限、原键查证的受众和 HTTP 回执读回（A08-R）。`EVENT` 保留候选登记，首期关闭。 |
| 研发主子任务与交付轮次：`startDevTask`、项目任务、需求评审 | 总体 §13.3、项目空间附件；项目域持有需求，任务中心持有研发任务与尝试，各交付权威持有其事实 | 总体 §13.3 已定：按可信租户、项目、需求和研发主线用途唯一受理主任务，与 HTTP 命令键分离；需求版本锁定本轮输入，不进入主任务唯一键。换键并发或新版本重审不得创建第二根；实质变更使旧批准失效，迟到回执只留历史。由任务中心评审前受理增量先建立或查回主线，仅开放只读分析；评审后的 `startDevTask` 按原 `approval_id` 必填契约推进既有主线，不创建根。评审前请求指定已建档需求的确切版本、修订和受权分析范围，返回主任务及原操作引用。增量路径及重复受理回包见 §5A 候选，阶段/轮次交接仍待联签，不从阶段或交付状态倒推根任务状态。`startIndexRun` 不纳入首期。 |
| 额度预检、任务材料：`checkTaskQuota`、`listTaskSourceMaterials` | 总体方案 V3.5 图 2B、公共约定、计量 `checkTaskBudget`；计量持有账本，BFF 聚合，任务中心只返回任务来源分片 | 已有报文候选。按协调附件 §6.3 的 R1–R4 联合确认任务来源 `Ref` 可唯一解析、跨源游标不漏项、计量归因与单单位估算、零价及非费用额度覆盖。两项未联合冻结，不注册路由。 |

### 5A. 研发主线受理与技术评审交接（私有候选）

`POST /internal/v1/rd-task-acceptances`，受信 BFF 代员工，独立 `Idempotency-Key`。请求必填 `project_id:id, requirement_id:id, requirement_version_id:id, requirement_revision:positive_int, primary_service_ref:id, repository_id:id, base_commit:commit_sha, paths:string[], runtime_config_ref:RuntimeConfigRef, execution_mode:LOCAL|BACKGROUND`。范围仅只读，禁止写仓、推送、发布；任务中心复核当前项目成员、主责及 CODE 关系、需求版本、负责人、执行资源、预算和模板版本。`202 data:TaskAccepted={task_id,operation_id,status:QUEUED|ACCEPTED}`，Location 指向 `/internal/v1/task-operations/{operation_id}`；原键同参恢复，换键同业务输入返回既有受理，不重复派发。输入实质变化不得由本首次受理命令隐式推进；须按原主线显式恢复或重评。无权、错版本或错绑定按公共错误，状态冲突 409001；未知先查原操作，不建第二根。已终态根不复活。

**评审与开发交接：** `requestRequirementReview` 的现行公开 `spec:Ref` 保留；任务中心按需求、当前版本、原主线和该 Ref 解析唯一完整 `SpecBinding`，若多条候选无法唯一确定则 409001，禁止按最新时间选择。新增私有候选 `POST /internal/v1/requirements/{requirement_id}/reviews` 接收 `binding_id:id, binding_digest:digest, reason:text`，由任务中心读回完整绑定与责任范围，构造审批输入并使用已有 `approval-requests`；201 返回原 Approval 及其查询 Location。所有实际修改责任范围通过后才解锁显式 `startDevTask`，不自动派发。后者必须以批准锁定的 binding、当前需求版本和原主线复核 `repository_id,base_commit,paths`；缺主线或不匹配拒绝。重复批准与重复启动不得产生第二次派发；新轮次沿原主线按既有整改规则。正式公开 Schema 不变，私有路由、公开增量与机器契约联签后方可注册。

## 6. 权限动作与原命令查证联合评审

### 6.1 逐操作动作候选（未登记）

本表以公共约定、[计划调度附件](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)、[Workflow Engine API](<大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>) §2.1–2.9 和协调附件的工作流交接为依据。`A01–A14` 是**评审编号**，不是权限键。下表动作名只供权威方确认或改名；OpenAPI 只挂评审编号，不写正式 `x-permission-action`，不授权、不部署。计划部分由任务中心、权限、Identity 和控制面确认；工作流部分由任务中心、权限、Identity、Definition 和 Engine 确认，涉及员工代办再由控制面确认。

| 评审编号 | 操作 | 可信调用方、候选动作与对象 | 必须核对的边界 |
|---|---|---|---|
| A01 | `createSchedulePlan` | BFF 代员工；`schedule.plan.create`；在获准计划范围内创建 | 校验目标发布、绑定输入及业务委托；无项目范围不得自报扩大；创建停用记录，不建任务。 |
| A02 | `listSchedulePlans` | BFF 代员工；`schedule.plan.list`；获权计划集合 | 游标绑定租户、环境、主体与过滤，每页重验；权限依赖失效不返回假空页。 |
| A03 | `getSchedulePlan` | BFF 代员工；`schedule.plan.read`；路径 `plan_id` | 仅返回同对象获权表示和强 ETag；知道 ID 或持列表游标不授详情权。 |
| A04 | `updateSchedulePlan` | BFF 代员工；`schedule.plan.update`；`plan_id` 及当前修订 | 首次写校验 If-Match、原计划类型、依赖及委托；旧发生不可归入新修订。 |
| A05 | `changeSchedulePlanState` | BFF 代员工；`schedule.plan.change-state`；`plan_id` 与目标状态 | 动作须校验具体迁移；启用重验 CRON 条件与授权，停用不暗示取消已受理任务。 |
| A06 | `listScheduleOccurrences` | BFF 代员工或运维服务分别验权；`schedule.occurrence.list`；原 `plan_id` 及时间区间 | 运维受众不替代范围许可；员工不继承运维字段；未知发生不伪装成无记录。 |
| A07 | `reconcileScheduleOccurrence` | 运维或计划协调工作负载分别验权；`schedule.occurrence.reconcile`；原 `occurrence_id/generation` | 只核对原受理意图；持原键约束的查证不得启动第二次发生、重新派发或替员工补权。 |
| A08 | `acceptScheduledTask` | 计划协调工作负载＋原业务委托；`schedule.occurrence.accept`；精确发生、修订与目标输入 | 同宿主应用端口同样验权；受理动作不接收 BFF/运维代替；证明原发生已具备派发资格，按发生稳定键唯一受理。 |
| A09 | `acceptWorkflowDebugRun` | BFF 代员工；`workflow.debug.start`；精确定义版本与规范范围 | Definition `OPEN` 不等于任务已受理；写前校验纯值及范围。`202` 是任务操作，不是启动成功或授权整图。 |
| A10 | `authorizeWorkflowRuntime` | Engine：`DISPATCH`、`DISPATCH_FACT_READ`、候选 `COMMAND_DECISION_VERIFY`；Definition：历史 `VERSION_READ`、候选 `EXECUTION_READ`（仅 `read_kind=VERSION`）；Identity：`ISSUE`、`EXCHANGE`、`VERIFY`。八阶段分别判权。 | 不以路由级动作或自报 `phase` 替代判权。派发绑定原尝试、用途及范围；事实查证只读原尝试及经验证的查证者资格，不延长旧许可；历史版本读取绑定原派发，现时版本读取绑定原 run、纪元、版本及经验证的 Engine 身份。节点分支复核原运行、节点、纪元、调用与目标。判定证据不签令牌、不授最终出站许可。 |
| A11 | `checkWorkflowDebugAdmission` | Definition 查证专用受众；`workflow.debug.admission.read`；原 `workflow_id/admission_id/evidence_ref` | 只回读已持久且匹配的终结证据，不发放输入、节点、派发许可；未终结或权威未知保持待核对。 |
| A12 | `readWorkflowDebugInputs` | Engine `INPUT_READ` 专用受众；`workflow.debug.input.read`；原 `task_id/attempt_id`、当前 `run_id/execution_epoch`、定义版本与纯值快照 | 当前纪元、原契约档与双摘要一并校验；仅目标档回显持久范围，不向无执行坐标旧报文回退。不能用 BFF、节点委托或派发授权代替，不读正式运行输入或含材料快照。 |
| A13 | `readWorkflowReleaseInput` | Engine 正式发布输入专用受众；建议 `workflow.release.input.read`；仅已绑定运行的 `INPUT_READ` | 核验原任务、尝试、运行、纪元、定义版本与输入快照；在线复核现时授权，回显原坐标和双摘要。未联签材料拒绝读取，失败不返回部分值；不得改走 DEBUG 或复用 A12 许可。 |
| A14 | `getArtifactAcceptanceDecision` | 成果服务专用 mTLS 与独立决定读取受众；建议 `task.artifact-acceptance-decision.read`；原 `acceptance_id` | 仅查原接纳决定，不回调成果、不签票、不修改任务。任务中心、成果、Identity、权限服务共同确认，见 §6.3。 |

A10 的候选动作按上述阶段顺序分别为 `workflow.runtime.dispatch.check`、`workflow.runtime.dispatch-fact.read`、`workflow.runtime.command-decision.verify`、`workflow.runtime.version-read.check`、`workflow.runtime.execution-version.read`、`workflow.runtime.node.issue.check`、`workflow.runtime.node.exchange.check`、`workflow.runtime.node.verify.check`。新增只读动作仅供联评；命令决定核验专用受众不授予其他阶段，也不消费决定。`EXECUTION_READ` 的版本读取不覆盖 A13；A12 与 A13 虽同为 `INPUT_READ`，仍按用途和受众隔离。通用 `ServiceBearer` 只描述凭据形式，不证明专用受众或阶段许可。

共同验收须分别注入错租户/环境、正确受众但错对象或错阶段、撤权后同键重放、依赖未知。合法身份不等于动作许可，合法动作不等于对象可见；拒绝、隐匿与依赖未知走各操作现有错误分支，不输出原结果或纯值输入。EVENT 不占 A01–A14 的任何授权编号，继续延期；上线前另行登记。

### 6.2 联评先裁决的查证情形

#### A10、A12、A13：工作流跨域读权与撤权

依据 [Engine 专项 API](<大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>) §4.5.1、§4.7、§4.9A、[Identity 协议](<../01-平台权威契约/身份认证服务 API 协议-正式版-V1.md>) §3.4.2、§3.4.2a 及协调附件 §5.0.3。以下为联评验收条件，不是受众注册表。`x-review-phase-callers`、`x-review-input-purpose` 和两种输入 Bearer 方案名仅用于追溯。每跳取实际工作负载、mTLS、接收方和用途绑定的短期凭据；不转发上一跳 Bearer，不以自报主体或阶段选取认证路径。

| 交接 | 正向证据 | 必须拒绝或保持待核对 |
|---|---|---|
| A10 · Engine → 任务中心 | `DISPATCH` 仅首次接纳；`DISPATCH_FACT_READ` 以原任务、尝试和经验证的原查证者判定独立事实读权。 | grant 过期后仍可按现时事实读权查证，不能重发 Start。查证者撤权、身份错绑或绑定不全不得返回正向事实。 |
| A10 · Definition → 任务中心 | `VERSION_READ` 仅迁移链。W1 首次加载、重启及获准恢复重载均用 `EXECUTION_READ/VERSION`（恢复用新纪元），不以原派发有效期判定当前读权。核对原任务、尝试、运行、当前纪元、定义与版本、实际 Engine 主体。Definition 须从验证后的上下文提取主体；四个执行坐标头全有，不能混传旧 grant。 | 缺头、混传、旧纪元、错主体、未绑定、撤权均不得读取；不得降级到 `VERSION_READ`。证据的 `expires_at` 不晚于依赖凭据、策略、许可和原运行截止中的最早时刻。 |
| A10 · Identity → 任务中心 | `ISSUE`、`EXCHANGE`、`VERIFY` 分别核对原节点意图、持有者、调用、资源版本及动作。兑换和验证核对原委托，验证再核对凭据。 | 旧纪元、换持有者、策略撤销或到期即拒绝；事实读权、版本读权和输入读权均不授节点许可。 |
| A10 · Engine 命令决定核验 | 独立 Engine 受众＋mTLS；按原命令种类、决定、原键、发起主体、任务／尝试／运行和预期纪元验真。恢复必须绑定检查点，取消禁止检查点。 | 不用其他阶段凭据，不在任务中心消费决定。撤销、过期或已知无权拒绝；不可见不披露；可披露的绑定或纪元冲突用 `409001`，依赖未知不发正向证据。 |
| A12 · Engine → 任务中心 | 当前 DEBUG 纯值请求在原六字段上成组增加 `run_id`、`execution_epoch`；回显八个坐标、双摘要和原持久 `contract_profile`。仅 `TARGET` 回显原 `scope`，`BASELINE` 必须省略。 | 当前档缺坐标直接拒绝，不回退旧六字段报文；错用途、撤权或路径不符不返回输入，不能回退整图；可披露的绑定或纪元冲突用 `409001`，依赖故障按权威错误分支处理。 |
| A13 · Engine → 任务中心 | RELEASE 额外核对已绑定 `run_id`、现时 `execution_epoch`，回显全部坐标、双摘要和 `purpose=RELEASE`；当前 `material_refs=[]`。 | 不用 DEBUG 凭据或旧纪元，拒绝非空材料及调试范围。已知撤权 `403001`，不可披露 `404001`，可披露的绑定冲突 `409001`，依赖故障按 W1 错误表返回 `503`；不返回部分值。 |

**A10 的 W1 增量（默认关闭）。** `openapi.workflow-debug-target.v1.yaml` 的 `x-w1-joint-review` 另列五个阶段，不计为新增路由：成果服务调用 `ARTIFACT_WRITE_VERIFY` 和 `ARTIFACT_STOP_DECISION_VERIFY`；Engine 使用 `ARTIFACT_STOP_DECISION_READ` 和 `RECONCILIATION_DECISION_READ`；工作流定义服务使用 `RECONCILIATION_POLICY_READ`。按原执行及原用途验证各自专用身份、确切证据与时限，不能用普通版本读权、执行授权或其他阶段代换。止写决定不证明排空，对账决定不授予恢复执行；身份或证据未确认时不返回正向结论。W1 停驻后恢复与 W3 活动运行在原纪元消费仍分开评审。

**待联签的受众隔离。** Identity §3.4.2a 将 `governance:INPUT_READ`、`dashu-task:INPUT_READ` 标为历史／迁移候选；J02/J06 已列独立的 `dashu-task:INPUT_READ:DEBUG` 与 `dashu-task:INPUT_READ:RELEASE` 隔离联调候选。此为设计值，非实际生产登记；任务中心、Identity 与 Engine 仍须确认真实受众、证书映射和专用核验客户端，以下联评建议不授访问权。Identity §3.4.2a 已补充 W1 联合评审增量，权威机器候选为 `dashu-ai-services/access/dashu-identity/openapi.workflow-input-identity-target.yaml`。任务中心的 `openapi.workflow-debug-target.v1.yaml` 以 `x-review-identity-verification` 保留对端报文快照，五个 Schema 必须与该权威候选一致；不是新增宿主路由或已批准部署的契约。

| 交接步骤 | 建议约束与拒绝条件 |
|---|---|
| 登记 | Identity 由可信部署方登记两套互斥档案。每档绑定接收方任务中心、唯一用途、独立受众、租户、环境、Engine 持有者、允许的 Engine 叶证书摘要和任务中心核验客户端身份。实际受众值与证书映射待三方签认；同一凭据不得同时命中两档。无登记、自报或映射歧义不得放行。 |
| Engine → 任务中心 | Engine 按真实用途取得短期凭据，经 TLS 1.3 mTLS 调 A12 或 A13。任务中心从已认证连接取 Engine 实际叶证书摘要，不接受普通 Header 覆盖；按受信路由及预登记策略选择对应的核验客户端，不按请求体 `phase`、凭据内容或失败结果切换。 |
| 任务中心 → Identity | 保留 `POST /internal/v1/identity/workflow-input-verifications`，建议以两套独立、预登记的任务中心 mTLS 客户端身份选择核验档，Identity 按实际对端查档。请求仅 `input_bearer`（32 字节规范无填充 base64url）、`certificate_thumbprint`（64 位小写十六进制 SHA-256），JSON ≤4 KiB；禁止自报受众、用途、员工、额外认证头及幂等键。不能用任务中心客户端证书摘要代替 Engine 摘要。 |
| 身份回显 | Identity 每次读主库，核验档案、持有者、凭据和证书绑定及双期限。成功只回 `tenant_id,environment_ref,engine_ref,certificate_thumbprint,audience,expires_at`。任务中心逐项比对可信环境、实际 Engine、预期受众、证书及剩余有效期；身份成立后仍独立核对原尝试、用途、绑定和现时对象权限。任何缺项、错绑或无法验证均不返回输入。 |
| 撤权与换证 | 凭据最长五分钟，证书、凭据及登记的有效期限取最早值；返回前复核当前资格。撤销凭据、持有者或证书后不得复用旧正向结果。换证须重新登记并获取匹配凭据；不得用原凭据配新证书。读回不续期，响应 `no-store`，凭据及正文不入日志、追踪、回执或任务记录。 |
| 错误与切换 | Identity 非法线规 `400001`，无效、错绑、过期或撤权 `403001`，权威不可用 `503002`；失败 `data:null`，握手失败无 HTTP 响应。任务中心不透传对端错误正文；已知拒绝按本端拒绝分支，依赖未知按 A12 `503003`、A13 `503002` 处理。核验请求自身构造错误或回显异常不得伪装成用户参数错误。三方按登记档同步切换，禁止旧受众、通用受众或另一用途作为失败回退。 |

**联签反例。** 对两种输入分别交叉交换凭据、核验客户端、叶证书和受众回显，另测旧受众、缺失登记、错租户/环境、过期、撤权、轮换及主库不可用。只有同档且全部绑定一致、当前对象权限通过时才可返回纯值。必须提交两档实际登记、切换和拒绝证据；若无法提供两套专用核验身份，须另行评审协议变更，不能靠同一 `phase` 或 URL 代替隔离。

**原绑定证据。** Engine 目标 `OriginalBinding` 与任务中心 `OriginalWorkflowBinding` 均要求 DEBUG 回显原 `scope`，RELEASE 必须有 `release_ref` 且禁止 `scope`。启动请求的无歧义整图省略例外不适用于证据。历史记录缺失范围或各域不一致时保持待核对，不补写 `GRAPH`，不能据此重派或判定未受理。

**Definition 版本读取。** 依据 [Definition API §2.9](<大树 Workflow Definition API 接口详细设计-正式版-V1.0.md>)，两份机器评审稿的 `getWorkflowVersion` 以 `x-request-header-requirements` 记录四分支。BFF 与任务中心旧调试投影均禁止旧 grant、任一执行坐标头及 `X-Workflow-Version-View`；仅 BFF 可读布局，旧投影只返版本摘要及依赖。Engine 迁移链只传原 grant 引用，W1 只传四个完整执行坐标头，均禁止视图头；两者均用 `EngineVersionEnvelope`，不得出现 `layout`（包括 null 或空对象）。独立的 `RECONCILIATION_POLICY` 仅是待联签治理候选，须以任务中心专用对账身份同时带四个对账坐标头与视图头，使用独立响应，不属于这四个既有角色分支。先核实主体和允许的授权链，再校验头组合；不得由头选择身份。重复、空值、部分四头或混传走 `400`，已知越权走 `403`，不通过旧链重试。四头中的纪元须另验正 int64 上界。扩展需专门校验，不能依赖通用 OpenAPI 逐头校验；W1 仍待联签。

**共同反例。** 逐一替换调用方、用途、租户、环境、尝试、版本、快照、运行或纪元；在读取前、读取中、返回前分别撤权，模拟策略依赖超时与重启。所有读取禁止缓存；同一原坐标重查不续期。返回前再验权，消费方核对全部重复坐标、范围、摘要及证据时窗；任一不符均不加载、不调度。Schema 只能核对形状，跨报文相等、实际身份和撤权竞态须另附联验证据。

#### 原命令查证

| 情形 | 推荐裁决与证据（不新增已冻结报文） |
|---|---|
| 计划停用与受理竞争（A05/A07/A08） | 先以计划权威已持久的派发资格和停用裁决出顺序，不能只比较请求到达时间。停用先胜时禁止新的受理，保留原发生查证；原资格先胜但协调回执未知时，由计划以原发生键查协调端，仅回读同一结果，不借停用重发，也不把原结果未知判为未执行。已确认受理仍可按原操作查证。资格证据/期限、争抢原子边界与明确拒绝后的状态须由计划和协调共同签认。 |
| 调试受理或 Definition 关门回执丢失（A09/A11） | 已知任务 `operation_id` 时走任务中心原操作；未知则在有效窗口核对原受理键，Definition 走原 admission 坐标读持久证据。404、超时或只查不到任务 `Location` 都不证明未受理；禁止更换键、版本或单节点范围以重发。联合验证接受/关闭各自的真相源、跨进程恢复和同键异参拒绝。 |
| Engine 启动、取消或恢复回执丢失（A10 相关） | 任务中心持原派发/决定及原键，Engine 持原 `run_id`、命令操作和执行纪元；不能混用与任务受理操作 ID。已知引擎命令 ID 查 Engine 原命令，随后查同一运行；未知用原命令键核对。取消受理不等于停止，恢复必须消耗原权威决定且只推进同一 run；不因超时或旧纪元创建替代运行。联合验证取消胜出、迟到旧纪元和停机重启。 |
| 图/节点范围变化或纯值输入撤权（A09–A12） | 调试创建归一化的 `GRAPH` 或 `NODE` 要与封存版本、输入快照、派发及 Engine 读回一致。单节点缺失或冲突不得回退整图；运行期的 `INPUT_READ` 仍按当前权限重验，不沿用启动时许可，也不把来源故障伪装成空输入。 |

解除动作门禁须记录确认人、实际权限键及其策略注册、对象/阶段范围、受众身份和上述反例证据；涉及多阶段的 A10 须逐分支核对，不用一个通用动作摘要替代。解除动作门禁也不自动关闭 R1–R4、跨域恢复协议及真实联验门禁。

<a id="a10-command-decision-signoff"></a>

#### A10 命令决定三方签认与并发联验（当前未联签）

以任务中心正式技术方案 §4.2–4.3、Engine API [§4.9A–4.9B](<大树 Workflow Engine API 接口详细设计-正式版-V1.0.md>) 为准。下列只细化 `COMMAND_DECISION_VERIFY` 与原命令查证的上线条件，不新增端口或令牌签发能力，不选择未登记的实际受众，不把短期证据视作分布式锁。

**先区分四种证据。** ①任务中心持久的**原决定**只表明治理意图；②A10 的**正向核验证据**只是有时效的只读判断；③Engine 的**命令回执**才证明命令在原运行围栏下已处理；④执行停止、任务终态、计量结清分别由各自权威证明。②不能补写③，③的 `NOOP` 不证明④。原决定核验调用与 Engine 原事实查询走各自身份和受众，不能用一种凭据替代另一种；A10 的 `DISPATCH_FACT_READ` 按 Engine §4.9C 逐项核准原尝试或原决定读权，不证明取消／恢复已提交。命令模式请求与响应均须附完整 `run_id,command_kind,decision_ref`；原写权撤销后仍按现时独立读权核准。任务中心验收原查询、决定、回执及纪元一致性，拒绝错分支或错坐标。

| 签认项 | 推荐裁决 | 必须提交的联验依据 |
|---|---|---|
| `A10-D` 专用身份 | Engine → 任务中心的命令决定核验只收专用 Engine 工作负载 mTLS＋命令决定受众 Bearer；依据受信实际身份与绑定，不凭报文里的 `phase` 或 `command_subject_ref` 选择身份。任务中心 → Engine 的命令写入及原命令只读查证分别验权；合法服务身份不等于能查任意原决定。 | Identity／权限、任务中心与 Engine 确认生产者、接收宿主、实际受众、动作登记、证书映射和撤权路径；出示通用受众、错阶段、反向复用、错发起主体及跨租户隔离证据。 |
| `A10-V` 证据时窗与撤权 | 推荐先联签**有上界的证据窗口＋已知撤权失败关闭**。核验前读取现时决定与政策；提交时复核权威时间、证据期限、已知撤权与本地运行围栏。不晚于 `expires_at` 含义按建议取**到点即失效**；恢复额外受原业务及检查点期限限制，取消能否跨业务截止只看独立治理许可及其自身证据期限。不因换证、失败重试、缓存命中或重复查证延长旧证据；已知撤权必须拒绝，依赖不可确认不凭旧许可继续。**撤权发生在签发与提交之间、尚未传播到 Engine**的处理必须由各方明确；如要求撤权全局即时生效，应先证明可串行的跨域围栏，不能把一次远端复查声称为即时撤回。 | Identity／权限与任务中心签认撤权的权威时点、传播失效模型及许可上界；Engine 签认提交前检查、时钟失准处理和可观测证据。实际期限、传播预算和取舍不在本节代签。 |
| `A10-F` 竞争、重放与查证 | 任务中心串行登记取消与恢复意图；Engine 是实际运行纪元权威，在同一原运行事务内比较纪元／检查点、写决定消费、原命令回执和命令查证事实。远程核验不持该事务写锁。取消先进入有效围栏时不得继续恢复；恢复先提交推进纪元时，较旧取消证据不得直接写新纪元。若仍需取消，由权威查清原命令及当前运行后重新裁定，不把原命令未知当作换键理由。同键同参且当前获准，先回已提交原结果，即使原核验证据已过期；同键异参按 Engine 命令 `409002`，不把不同键或新决定混进原回执。 | 任务中心与 Engine 提供两种提交顺序、消费唯一性、回执丢失与重启证据；事实记录、回执与原决定坐标可一致读回。关闭前不清理查证副本；只剩墓碑、查无记录或超时均不能证明未受理、允许第二次执行或计量为零。 |

**冻结反例（现场未执行）。** 测试须在两端留下可对照的授权修订、原决定引用、命令关联、预期／实际纪元、事务及权威事实，不记录 Bearer、输入或完整查询串。

| 编号 | 注入场景 | 必须观察到的结果 |
|---|---|---|
| `A10-D1` | 合法 Engine 工作负载＋专用受众核验原决定 | 正向证据只读、原坐标全回显；不写消费，不授节点发送。 |
| `A10-D2` | 通用 Bearer、反向凭据、专用 Bearer 改报其他阶段、无 mTLS | 拒绝；无正向证据，不回退通用受众。 |
| `A10-D3` | 错租户／环境／原发起主体；同一作用域下错预期纪元 | 不可见边界不披露；仅授权可披露的绑定冲突走 `409001`。 |
| `A10-V1` | 核验前已知撤权或权威读取失败 | 已知拒绝与依赖未知分开，无正向证据，不用缓存续期。 |
| `A10-V2` | 正向核验后、Engine 提交前撤权；分别注入已知撤权与传播滞后 | 已知撤权不写；滞后按签认模型和实测上界验收，未给出可验证模型则不放行。 |
| `A10-V3` | 恰到期、时钟不可确认、恢复检查点先到期、取消持独立许可跨业务截止 | 到期或时钟失准不得写；恢复受最早截止；取消不继承已失效的恢复证据，须独立核验。 |
| `A10-F1` | 同一运行上分别让取消先提交和恢复先提交；回传迟到证据 | 仅获胜围栏生效；旧证据不能改写新纪元；不得发生第二次恢复或新节点发送。 |
| `A10-F2` | 并发同键、同键异参、不同键复用同一决定；取消合法 NOOP | 一次消费与原回执；异参 `409002`；复用原决定不二次生效；只有新合法取消决定才能按状态提交 NOOP，不能当作停止。 |
| `A10-F3` | 暂停在 Engine 事务提交前／后，丢响应并重启；普通回执已过期 | 以原决定查证同事务事实。按 §4.9B 区分 `RECORDED`、`RECORDED_EVIDENCE_EXPIRED`、`UNKNOWN`；后两类不补回执、不重派、不宣称未受理。依赖故障保持错误，不伪造 `UNKNOWN`。 |
| `A10-F4` | 核验后暂停提交、封闭签发、重启、到期后迟到提交 | 按 Engine §4.9C 排空后重新对账。未证明提交上界或存在未决事实时不得关闭；关闭证据成对回显，拒绝单独时间和逆序时间。 |
| `A10-F5` | 原命令 UNKNOWN，人工结案，保留期届满 | 不改变对账状态，不回显关闭时间对，不清理、不重派。后续取得可信原事实，仍须排空后逐项核对并持久关闭；Engine 独立校验关闭证据及保留条件。 |

**门禁：**三个签认项均待确认。没有现场证据前只保留评审契约；不串接实际凭据，不挂载新路由，也不通过静态测试解除撤权、串行或命令证据保留门禁。

<a id="a08-receipt-readback"></a>

#### A08-R：计划受理的授权读回（待联合签认）

计划模块持有原发生和派发资格，任务中心持有原受理决定和回执。同宿主走应用端口；响应丢失，`reconcileScheduleOccurrence` 只协调按稳定发生键查原决定，不是新的受理入口。HTTP 候选保留既有 `202` 形状和 `Location` 值，`getTaskOperation` 未登记 `scheduleCoordinator` 读取资格；该地址不授读权。跨宿主适配在签认前不挂载，不借员工委托、不扩大普通操作读取、不换键重发。

| 验收 | 必须证明 |
|---|---|
| `A08-R1` | 停用先提交，旧发生不能取得资格；资格先提交，只有原在途交接可被查证，不能重发旧代次。 |
| `A08-R2` | 受理已提交但响应丢失且调用方仅持原发生坐标：凭签认的只读契约恢复同一任务／操作；未知与未受理可区分，重启不建第二根。 |
| `A08-R3` | 确认 HTTP `Location` 的合法读取主体、受众、对象动作及错范围／撤权／权威不可用行为；仅持地址或原键不授权。 |

### 6.3 A14 成果接纳决定及保护释放（联合评审）

依据[成果主方案 §5.2.2、§6.1](<../../01-现行技术方案/大树统一成果服务技术方案-正式版-V1.0.md>)。任务中心持有唯一接纳决定；成果服务持有保护与清理闸。三项均为候选，不增加释放写入口，不开放给 BFF、员工或执行端。

WORKFLOW 由任务中心在首次或恢复接纳时查 Engine 原运行终态和确切结果，在终态事务固化核验后的原证据引用、原证明纪元及 Ref 集；普通可见性只读端只返回任务中心已接纳事实及当前可见性，不再次调用 Engine 或成果服务。已确认的证据完整性异常走有审计的披露冻结，不改已持久化的终态；权威暂不可用不会推翻已查证的历史事实。

| 顺序 | 权威与交接 | 失败及恢复 |
|---|---|---|
| 1. 取证、登记并申请 | 已知原 `proof_ref` 时直接取 `ACCEPTANCE` 证据；未知才用 `FACT` 发现。任务中心持久登记原 `acceptance_id`、结果意图和不可延长的 `accept_before`，在写锁外向成果域 `acquireArtifactAcceptanceHold` 申请。幂等键等于原 ID；成果按证据、保留修订和全部版本在同一清理围栏内裁决。 | `ACCEPTANCE` 证据不等于保护。同键异参拒绝；响应丢失按原 ID 调 `getArtifactAcceptanceHold`，历史回执不证明当前仍为 `HELD`。 |
| 2. 接纳或关闭 | 任务中心在同一决定行的短事务内复核原保护、当前尝试与纪元、取消、资格和期限。成功与 `ACCEPTED` 同事务提交；不能继续时持久关闭为 `CLOSED_WITHOUT_ACCEPTANCE`。 | 关闭与接纳互斥且不可逆。未确认保护不写成功；期限届满或重启按原决定收口，不能换键、延长期限或借迟到回执推进。 |
| 3. 只读查证 | 成果服务以独立工作负载和专用受众调用 A14，路径只传原 `acceptance_id`，无 Body、Query、幂等键或员工委托。三项均接续可信追踪，不能以追踪头验权。 | `200 data={acceptance_id,status,decision}`。错误 `data:null`；不可见、冲突、超时、撤权或权威不可用均保留保护，按原 ID 有界重查或转人工核对。 |

以下是 A14 既有评审档的 `200` 响应样例；请求为 `GET /internal/v1/artifact-acceptance-decisions/acceptance_001`，无请求体。W1 `WORKFLOW` 待联签档按协调 OpenAPI 的 `x-w1-joint-review.reviewOperation.successData` 单独核验：该档还返回 `checked_at`；`PENDING`、`ACCEPTED`、`CLOSED_WITHOUT_ACCEPTANCE` 均带原 `accept_before`，其 `version_ids` 与成果 W1 `VersionSet` 一致，恰含一个成果版本 UUID（静态对齐，仍待联签；不改活动通用档及 BACKGROUND）。`UNKNOWN` 和 `PENDING` 均不构成释放依据。既有档样例不得作为 W1 的通过证据；所有分支均须校验完整原绑定。

<!-- a14-response-examples -->
```json
[
  {"code":0,"message":"success","data":{"acceptance_id":"acceptance_001","status":"UNKNOWN","decision":null}},
  {"code":0,"message":"success","data":{"acceptance_id":"acceptance_001","status":"ACCEPTED","decision":{"task_id":"task_001","attempt_id":"attempt_001","source_kind":"WORKFLOW","purpose":"RELEASE","execution_id":"00000000-0000-4000-8000-000000000001","epoch":"1","proof_ref":"proof_001","version_ids":["version_001"],"hold_ref":"hold_001","decided_at":"2026-12-26T00:00:00Z"}}},
  {"code":0,"message":"success","data":{"acceptance_id":"acceptance_001","status":"CLOSED_WITHOUT_ACCEPTANCE","decision":{"task_id":"task_001","attempt_id":"attempt_001","source_kind":"WORKFLOW","purpose":"RELEASE","execution_id":"00000000-0000-4000-8000-000000000001","epoch":"1","proof_ref":"proof_001","version_ids":["version_001"],"hold_ref":null,"decided_at":"2026-12-26T00:00:00Z"}}}
]
```

**释放判定。** 成果在本域事务核对可信租户和环境、原 ID、任务、尝试、来源、用途、执行标识、纪元、证明引用及排序去重后的完整版本集合。任何不符均保留保护并告警；不拿任务当前状态或新版本替代原决定。

| 原决定 | 允许动作 |
|---|---|
| `UNKNOWN`，`decision=null` | 保留保护。不是未受理、已关闭或可释放证明。 |
| `ACCEPTED` | 必须有完全匹配的 `hold_ref` 和持久决定，才能解除该原保护。 |
| `CLOSED_WITHOUT_ACCEPTANCE` | 非空 `hold_ref` 必须匹配。空值只允许任务中心在未取得原保护回执时已永久关闭，且迟到保护与全部不可变原坐标一致；不得据此接受结果。 |

释放只解除该保护，不授予物理删除、员工读取或计量结清资格。重复查证不得重复释放。联验须覆盖清理先关闸、保护先取得、两类回执丢失、取消竞争、期限后迟到保护、空引用错绑、版本漏项及重启恢复；纪元正 int64 上界、版本顺序、原键一致性及跨报文相等由语义校验承担。

#### 6.3.1 BACKGROUND 接纳决定分支（P0-BG 候选）

A14 既有候选路径不变。已决定时 `decision.source_kind=BACKGROUND`，`purpose=RELEASE`，`execution_id` 为原 `claim_id`，`epoch` 为原成果 HTTP 十进制字符串；无 `root_result_ref`。`proof_ref` 和 `version_ids` 必须与成果证明一致。任务中心内部另保留原 Worker、泳道、配置和调用的证据绑定；成果服务按本域原绑定核对决定，不用自报字段授权。工作流示例与分支不变。以下为该接口 `200` 后台响应示例：

```json
{"code":0,"message":"success","data":{"acceptance_id":"acceptance_01","status":"ACCEPTED","decision":{"task_id":"task_01","attempt_id":"attempt_01","source_kind":"BACKGROUND","purpose":"RELEASE","execution_id":"claim_01","epoch":"1","proof_ref":"proof_01","version_ids":["version_01"],"hold_ref":"hold_01","decided_at":"2026-12-27T02:00:20Z"}}}
```

Worker 失租后不补报、不写成果。首次接纳或获权恢复时，任务中心缺可信原证明才按原 `task_id/attempt_id/claim_id/epoch`（`execution_id=claim_id`）及成果用途查 `FACT`。确认原证明后，以其 `proof_ref` 查 `ACCEPTANCE`，核对原意图和确切 Ref 集，再按已登记的原 `acceptance_id` 核对保护；原执行纪元与当前接纳围栏分别核验，不能把新纪元写入原证明。404、超时、错证或未决不证明未写或完成，保持 `RECONCILING` 或按权威取消/失败规则收口，不重发物理调用。停止、调用、计量和保护未齐不得写成功；终态和接纳决定同事务持久化。

#### 6.3.2 读取后台成果实时资格：`GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/worker-artifact-eligibility`（候选）

**接口概要**

- `getWorkerArtifactEligibility` 仅供成果服务按阶段读取后台目标档实时资格。任务中心核验原写资格、空外部来源及原发送事实，不回调成果服务、不建单；此操作不签发成果证明。

**请求 Header**

| Header | 类型 | 必填 | 说明 |
|---|---|---|---|
| `Authorization` | Bearer | 是 | `task.artifact.background.eligibility.read`；并验证成果服务 mTLS。 |

**请求参数**

| 参数 | 位置 | 类型 | 必填 | 说明 |
|---|---|---|---|---|
| `task_id`,`attempt_id` | Path | ID | 是 | 原任务及尝试。 |
| `claim_id`,`epoch` | Query | ID、正 int64 十进制字符串 | 是 | 原领取；与成果坐标同线规。 |
| `worker_ref`,`invocation_id` | Query | ID | 是 | 来自成果服务真实认证及原提交记录，分别匹配持有者和真实调用。 |
| `manifest_digest` | Query | SHA-256 摘要 | 是 | 关联原清单；不代表其内容已验证。 |
| `stage` | Query | 枚举 | 是 | `RESERVE`、`UPLOAD`、`COMMIT`、`FINALIZE`；不可跨阶段用。 |

**响应约定**

- `200`：返回原 `claim_id,epoch,worker_ref,invocation_id,manifest_digest,stage`，以及 `lease_expires_at,expires_at,source_fact,gateway_fact`。`source_fact` 只在真实输入记录足以证明时返回 `EMPTY_EXTERNAL`，绑定 slot 1。有效截止取当前租约、任务、授权截止及已签认的证据短上界之最早值；无批准上界不签发。
- 仅获后台目标投影专门授权的任务中心按原 `invocation_id` 通过既有 `readGatewaySendReceipt` 查证，通用回执读权不包含此投影。核对原调用、发送 `CONFIRMED` 及 `background_binding={tenant_id,environment_ref,task_id,attempt_id,claim_id,epoch,model_ref}`，逐项匹配可信租户、环境、原领取和锁版单模型。可复用同一精确绑定已验真的不可变发送事实，不缓存当前资格。
- 每阶段重新核验目标档、原登记和绑定、租约、取消、员工实时资格及受管输入事实。`gateway_fact={dispatch_ref,request_digest,state:CONFIRMED,model_ref}` 只投影原发送的派发 ID、请求 SHA-256 摘要、确认状态及模型版本 `Ref`，与同一响应的调用、清单、阶段及有效期绑定，不是结算或终态。Worker 和成果服务均不取得网关读权。
- 成果服务将阶段事实与原提交的 `invocation_id`、`model_ref`、清单及本地真实请求、泳道、配置逐项比较，最终短事务内再核验证据有效；旧证据不可跨阶段使用。缺关联、错调用或模型、发送未确认、越权、失租、取消、来源记录缺失或依赖未知均不签发肯定证据，不推进写入；拒绝不表示原物理写不存在。

**调用示例**

```http
GET /internal/v1/tasks/task_01/attempts/attempt_01/worker-artifact-eligibility?claim_id=claim_01&epoch=1&worker_ref=worker_01&invocation_id=inv_01&manifest_digest=sha256%3A1111111111111111111111111111111111111111111111111111111111111111&stage=FINALIZE HTTP/1.1
Host: task.internal.example
Authorization: Bearer <artifact-eligibility-read>
```

```json
{"code":0,"message":"success","data":{"claim_id":"claim_01","epoch":"1","worker_ref":"worker_01","invocation_id":"inv_01","manifest_digest":"sha256:1111111111111111111111111111111111111111111111111111111111111111","stage":"FINALIZE","lease_expires_at":"2026-12-27T02:00:40Z","expires_at":"2026-12-27T02:00:22Z","source_fact":"EMPTY_EXTERNAL","gateway_fact":{"dispatch_ref":"dispatch_ref_01","request_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"CONFIRMED","model_ref":{"id":"model_01","version_id":"v1","digest":"sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}}}}
```

### 6.4 C01–C03：协调入口调用身份、轮询与结果回执（联合评审）

本节只收敛既有操作；C01–C03 是评审索引，不是权限动作或身份受众。不增路由、不改变公开协议、不解除 §4、§6.1 和 R1–R4 门禁。

#### C01：BFF 代员工和设备

依据控制面 V1.0.10 §1、Identity §3.4.3a–§3.5、协调附件 §4.8–4.11。**身份事实必须存在；传输载体能否省略是另一件事。** 对协调稿原 25 条委托头可选操作分类如下；另有 `listTaskSourceMaterials`、`checkTaskQuota` 已规定头必填，仍是 R1–R4 候选，不计入这 25 条。

| 操作范围 | 已定 | 不从现状推定 |
|---|---|---|
| `startTask`（1 条） | P0-BG 员工分支：按实际路由和已确认的 `submission.input.execution_mode=BACKGROUND` 核对提交用途，登记直连 mTLS + 成对的服务 Bearer 和 `X-Task-Delegation`；头必填，不把公开访问令牌、外部来头、普通服务凭据当成替代。查 `getTaskOperation` 使用独立读受众和现时权限，不复用提交凭据。 | 同一操作的 LOCAL 分支不套用 BACKGROUND 凭据档案；其他来源不借此伪造原生会话。 |
| `claimTask`、`getClaim`、`renewClaim`、`recordClaimEvent`、`completeClaim`（5 条） | BFF 代可信原员工和受管设备；继续执行必须匹配当前租约、设备和纪元。查原结果另校验现时查证权。 | 尚无可据以省略头的已登记等效档案；如需等效上下文，由 Identity、BFF 和任务中心签认具体载体、验证方、绑定字段和撤销规则，不提前开免委托分支。 |
| 其余 19 条 | `listTasks`、`previewTask`、`getTask`、`getTaskOperation`、`listTaskEvents`、`cancelTask`、`continueTask`；`listTemplates`、`getTemplateVersion`、`recommendTemplates`；`listFlows`、`startFlow`、`getFlow`、`confirmMaterials`、`resubmitFlow`、`reconcileDispatch`；`listTodos`、`getTodo`、`getTodoCount`。均为员工上下文下的对象访问或代办，逐操作重验。 | 不把可选头解释成接受纯服务身份；确认专用头、独立读受众或等效档案之后再定机器必填规则，不能以 mTLS 或服务 Bearer 单独推出任意员工身份。 |

联验：正确凭据对可进入业务门禁；缺一头、不同会话或用途的两头、直连身份错误、已撤权均阻断；查证不得复用提交凭据，LOCAL/BACKGROUND 不因失败互相回退。不同身份错误按 Identity 正式线规及对象隐匿规则映射。

#### C02：Worker 主动领取的幂等作用域

依据任务中心正式方案 §3.5、§4.2 和协调附件 §4.12。`claimNextBackgroundTask` 正文固定 `{}`；无 Query。已定：按可信租户、环境、Worker 实例、动作隔离并核验泳道；原键未知只在确认的重放窗口内按同作用域查证，不创建第二次领取。确知空回执（三项 `null`）才用新键发起下一轮，依赖故障不伪装为空。即便原回执仍可披露，也不续租、不重新准入，开工必须重新确认绑定。

- **早期兼容档查证建议（未联签，非目标档重放许可）：**同一个仍登记的实例，在证书或短期凭据正常换代后，如身份权威能证明仍是原逻辑实例和原绑定，可继续按获准的查证路径核对原键；目标档按 C02.3 执行，换证后禁止写式重放，转受限查证。不得以证书字节、Bearer 字面、请求号、服务端容量或队列变化作为请求异参。实例、租户、环境或泳道不匹配时，不返回旧回执，也不能把跨泳道、跨实例切换用作未知轮询重试。泳道究竟是幂等命名空间还是原绑定校验，以及退出、重登记、超窗后的查证入口与留存期，由 Identity、Worker 和任务中心共同确认；具备独立新轮询资格不等于原轮询未发生。
- **错误边界：**本路由不新增 `409002`；没有第二种合法请求体。错正文按请求结构拒绝；身份或可见性拒绝不泄露旧键；`409001` 仅用于已授权可披露的无效状态。其他有业务参数的 Worker 命令仍按同作用域同键异参规则执行。联验至少覆盖空／有任务两类回执丢失、并发同键、进程重启、换证仍同实例、不同实例／泳道、撤权及留存窗外，不以模拟空回执放行。

<a id="c02-1-worker-claim-recovery-review"></a>

##### C02.1：原键归属与窗外查证（推荐方案，待权威方联签）

依据任务中心正式方案 §3.5.3、§4.2，Harness Worker 正式方案 §2、§3 进程入口与协调层，Identity 正式协议 §3.4.1 及《接口与事件设计规范》V1.3 §2。领取和容量记录由任务中心持有；Worker 独占 journal 只保存恢复坐标；Identity §3.4.1 的执行凭据以已知领取为前提，并不证明某次轮询是否持久领取，也不定义换证后的原键归属。

**推荐归属。** 查重坐标为可信租户、原环境、登记的逻辑 Worker 实例、`claimNextBackgroundTask`、`Idempotency-Key`。原泳道及原登记连续性绑定到该坐标，**不把泳道、后端或登记代次加作旧键可重新进入的新命名空间**；同一逻辑实例的旧键在新泳道／重登记后只能拒绝恢复或交权威查证，不当首次执行。不同逻辑实例各自隔离，但不得接管原实例 journal 或转交原键进行恢复。逻辑实例须由经验证的工作负载登记取得，不用证书字节、Pod 名称、宿主名、后端标签或报文自报推断；如果登记方不足以证明跨代连续性，按不同身份处理，原意图交受限查证，不假定新实例没有旧领取。证书／Bearer 换代只能在原实例与原绑定仍可证并且现时获准时查证原轮询，绝不重用已撤销凭据，也不自动取得绑定旧证书的执行权限。此处为早期查证建议；目标档 C02.3 不允许换证后的写式原键重放。

**推荐持久化与时间边界。** Worker 在首次出站前持久化原键、原可信登记引用、原环境／泳道和首次发送时间，不存凭据正文；重启不刷新时钟或换键。任务中心在领取、容量占用及公平计数的同一提交中登记原轮询决定；空回执也要记录该轮确证为空的决定，否则空回包丢失后同键可能领到后来出现的任务。客户端从首次发送起计算承诺重放窗口；服务端保留时间须覆盖该窗口及约定的网络迟到边界，并保留未决记录。保留截止不是业务决定，不能让可能迟到的旧请求重新进入首次派发；联签须给出过期拒绝或最小防重记录及其可验证边界。当前报文没有可验证的首次发送时间，不用客户端时间戳或新请求号弥补服务端证明，也不把公开控制面的七天开发基线直接写成此私有路由的正式留存值。

| 场景 | 推荐查证与可验收结果 |
|---|---|
| 同实例同绑定，窗口内；原有领／原确空 | 原键返回原类型、原业务坐标，不重查队列、不再次占位、不续租。原空且当前新任务已入队仍回原空；新轮询用新键。 |
| 两请求同键竞争，或事务提交后进程崩溃 | 只持久化一个有领／空决定；有领时只记一份占位与公平计数。查重状态暂不可确认不派发第二次，也不回成功空。 |
| 证书/Bearer 正常换代，原绑定可证 | 早期兼容档方案仅建议获权查原键；目标档换证后不得调用领取接口重放，按 C02.3 转获权 `readWorkerClaim`（已有坐标）或受限原键查证。凭据变化不产生新请求、不延长原窗口；若需开工，仍单独核验当前 Claim 和执行授权。 |
| 同一登记主体迁泳道、重登记或同名 Worker／Pod 被替换 | 不向新身份披露原回执；不因换泳道或使用原键而重领。仅原权威可核对旧坐标；当前独立新轮询资格不证明旧领取未发生。 |
| 撤权、权限未知或权威不可用 | 先验当前权限；对应拒绝、隐匿或依赖错误，不给原输入、配置或空轮询成功。撤权不等于已停止、释放容量或结清计量。 |
| 超窗／窗口未知，journal 已有 `task_id`、`claim_id` | 不再调用写式领取重放。若现身份对原坐标仍获准，用既有 `readWorkerClaim` 查看当前领取资格；该读取不是原轮询回执，也不能单独证明安全回收。不可见或无权限走原权威查证。 |
| 超窗／窗口未知，仅有原键，没有领取坐标 | 不猜 `task_id`、`claim_id`，不把 `getTaskOperation`、通用 `diagnostic-links` 或新的写轮询当已存在的原键查证 API。推荐由任务中心以受限人工／内部只读查证按原可信坐标查持久决定；采用下述具名查证流程，责任及留存期限待联签。只证实原轮询空或原事务永久未领取且不会迟到提交时，才结束该未决轮询并允许下一意图另用新键。 |
| 超窗后的 404、卷丢失、记录淘汰或无法获得权威证明 | 仍是未知，不当“未领取”；不自动换键、不跨实例重跑、不释放原执行位。若可能已有领取，按任务中心 §4.2 的证据与围栏推进恢复。 |

**签认清单。** Identity／部署权威确认逻辑实例、原泳道、登记代次与换证连续性的可信映射；任务中心确认原事件与容量的事务提交、重复占位反例、主动重放窗、服务端防迟到边界及仅键查证；Worker 确认持久 journal、重启仍按首次发送计时、窗外禁写重放。三方应共同签认原回执可披露字段与拒绝映射。未完成前不新增查证路由、请求字段、业务枚举或错误码，不把候选当已部署能力。

<a id="c02-2-worker-claim-signoff"></a>

**仅原键查证流程（联签候选，不新增 HTTP 路由）**

- 发起方：Worker 运维责任人提交具名工单，提供原键、原登记、原租户／环境／泳道及事件时间，不提交令牌正文。
- 承接方：任务中心值班责任人核验现时权限及可信历史登记，使用受限内部只读权限按原作用域查询；越权不披露存在性。
- 最小结论：确空、永久未提交、已领取或未知；已领取仅向获权主体披露原坐标及恢复指引，不披露任务正文或凭据。永久未提交须权威证明未提交且永久阻断迟到提交。
- 审计与留存：保存工单号、具名查证者、权限依据、时间、原键受控关联、证据引用及结论；未决证据不得按固定 TTL 清除，具体期限待联签。
- 失败处理：无记录、超时、404、淘汰或冲突均为未知，保留原意图并升级任务中心恢复；不续租、不改决定、不换键重领。

##### C02.2：三方签认单与上线前反例

下列是供签认的推荐裁决，不是新增接口或已取得的签认。签认记录必须逐项提交「确认／退回、责任方、证据引用、适用环境及版本、未满足项」；单方签认不解除门禁。

| 编号 | 建议裁决 | 签认方与最低证据 |
|---|---|---|
| `C02-I` 实例连续性 | 同一逻辑实例不是“同一证书或还叫原名”。原窗口内按原键恢复须当次认证有效、有现时查证权限，登记权威证明原租户、环境、逻辑实例、泳道与登记连续性均成立；目标档写式恢复还必须是原叶证书及原有效窗口（C02.3），换证后即使连续性可证也仅走获准查证。仅凭换发凭据、同名 Pod、共享服务账号或相同 journal 不够；确认为新实例或连续性未知只走受限查证。 | Identity／部署签认可信映射、轮换、销毁重建和多实例并发的取证办法；Worker 签认不会跨实例迁用 journal；任务中心以当前身份及原绑定做比对。 |
| `C02-T` 窗口与防迟到 | 分开确认**客户端允许重放的截止、服务端可读原回执的截止、服务端允许首执行的截止**。客户端以已持久化首次发送为基准，到达截止即停止写重放；服务端以权威时间、受信入站与持久围栏限制首执行。**已见旧键**由原决定或压缩防重记录拦截；**此前从未到达服务端的迟到包**，没有记录可查，必须有独立可信的新鲜度证明才能被认作新请求。 | 任务中心／接入方签认首执行凭证或等效的受信准入边界；Worker 签认重启、时钟异常和代理重试不延长原窗口；Identity 核对凭据换代不刷新原轮询时效。交付上限、清理条件和故障注入证据；无有效区分办法则不放行。 |
| `C02-Q` 仅凭原键查证 | 首批推荐**任务中心内部只读查证＋具名值班工单授权**，不开放给 Worker 自助查询，不注册诊断或业务路由。以原可信作用域＋精确原键定位单次轮询；不能跨域或跨实例枚举。可披露时最少给原轮询处理事实及受权查证引用；输入、锁版配置、委托引用、凭据、账本、成果及当前执行许可不随查证返回。 | 任务中心签认事实来源、谁可发起、对象与字段裁剪和访问审计；Identity／部署签认受限身份与环境；Worker 签认仅凭干预后的确证事实结束未决轮询。需要后续在线契约时独立评审。 |

**关键反例。** 现有 `POST /internal/v1/worker-claims` 的正文恒为 `{}`。若两个请求在权威首次看到时具有相同可信作用域、凭据状态和键格式，一个其实是很久前未到达的请求，另一个是刚生成的新轮询，仅靠查询幂等表的“没有记录”无法区分二者。请求号、首次到达时间、客户端自报时间、代理接到请求后临时补上的时间均不能证明原命令何时开始；缩短客户端窗口或对已见键留存更久也不能解决此前未见的旧包。**若现有传输边界无法提供可信证明，须先评审准入线规增量，再允许承诺跨窗口防重；本轮不预定义凭证字段、签发方式或留存数值。**

**仅键查证的内部判定（业务事实，不是线上枚举）。**

| 权威可证明的事实 | 最小披露与后续动作 |
|---|---|
| 原轮询已持久领取 | 有当前且原对象级可见权限时，可给原任务／尝试／领取／纪元的受权引用；不回原 `P0WorkerPullResult` 正文。要判断现时能否执行，还需独立核验当前 Claim；失效领取始终不能续活。 |
| 原轮询已持久确空 | 只给该轮已决为空的证明，不表示当前队列仍空。不返回领取坐标；可按当前准入另起轮询。 |
| 原轮询确未领取且已永久封闭 | 必须有持久关闭决定且与首次提交互斥，足以阻断原在途请求晚到提交。此分支是运营查证事实，不造 `200` 空领取回包；确认后方可另起新意图。 |
| 暂无法判定 | 缺记录、仍在途、对账超时、记录已淘汰或缺连续性，一律不得关闭未决、不自动换键。无权与权威不可用按现有运维权限边界处理，不给原对象事实。 |

**冻结反例（现场验证未执行）。** 记录原业务坐标、数据库决定和占位／公平计数变化，不能只截图 HTTP 回包。`C02-I1` 换证且连续可证、`C02-I2` 同名新实例或迁泳道、`C02-I3` 原实例撤权与对端未知分别验证原回执可查或正确阻断；`C02-T1` 首次与重放分别卡在截止前、等于截止、截止后，`C02-T2` 已确空回包丢失后队列进新任务，`C02-T3` 首次从未入站的请求跨截止迟到，`C02-T4` 压缩防重后旧键迟到，`C02-T5` 持久化提交前后断电或两进程并发；`C02-Q1` 确曾领取但已退役，`C02-Q2` 已封闭后原请求迟到，`C02-Q3` 记录不存在或已清理，`C02-Q4` 错工单、跨租户或字段越权。凡未证明终局者不得转为空轮询；凡历史回执不得产生新领取、占位、续租、释放容量或实际调用。

##### C02.3：首次执行窗口目标档（2026-12-26，待三方签认）

此节收敛 C02.2 的准入选择；此前“未预定义字段”仅描述旧评审档。仅目标档要求 `X-Worker-Claim-Admission` 和新幂等键形状；不改领取路由、`{}` 正文和有领／确空回包。禁止目标实例回退到试点档。

**可信契约档锁定（2026-12-27，待联签）：** 部署权威在已认证的不可变登记修订中预先确定 `contract_profile`，隔离试点为 `PILOT`，当前后台目标为 `P0_BG_TARGET_V1`。任务中心对领取先验证实际 Worker mTLS、Bearer 及可信租户／环境／泳道／逻辑实例，以唯一现行受管登记确定契约档，然后按该档检查 Header、请求及准入；缺登记、错绑、歧义、档位未知或权威不可用均失败关闭。目标头缺失按 400002 拒绝，绝不按试点处理。已见原键从原持久轮询决定取得锁定档，原绑定和现时权限须同时成立；空回执也保存原档及登记引用。成功领取事务将 `contract_profile` 与原 `registration_ref/slot_ref`、run_key 及原窗口关联持久化；后续查询、事件、续租、读回、Identity 授权交接、结果、部署控制及证据使用原绑定，先验实际调用主体及原坐标，再按原档裁决。错档、归属未知或执行登记无效不接纳新的执行性写入；获准的历史只读查证按原事实处理。原登记停用或到期不撤销经独立授权且原坐标可证的 CLOSE、停止、回收及取证资格；此类收口不恢复执行资格，以原不可变绑定查证，未知不补造停止或释放事实。不得根据请求字段缺失、头、phase、版本、凭据字串、当前部署切换或异常回退推定档位；契约档不是新的幂等命名空间。未明确归属的历史记录不默认视作 PILOT。

**迁移规则：** 试点与目标必须由受信配置及不同登记修订明确隔离；迁移只对停止旧轮询且原意图、领取、容量及在途写入已核实的后续新意图生效。目标登记不得回退 PILOT；停用目标或回滚服务版本只阻断新执行，并保留原档恢复与取证能力，不能重解释原键或旧 run_key。两档共用 HTTP 路径不等于共用准入定义，`contract_profile` 仅为内部权威事实，不增加 Worker 报文字段或运行链路往返。

- Identity 经当前 Worker mTLS 和登记在线授权签发可跨同一窗口多个顺序轮询使用的短期窗口凭据。受众仅任务中心 `worker.claim`；绑定唯一 `window_id`、当前证书、租户、环境、逻辑实例、泳道、登记连续性、权威 `not_before/expires_at`。任务中心按可信校验接线验真，不采信客户端时间。`Idempotency-Key` 为 `window_id + '_' + nonce`，二者各为 22 字符 base64url 无填充，固定第 23 字符为分隔；新轮询 nonce 独立随机，恢复保留原键、原窗口元数据及首次发送时间，不持久化凭据正文。不得改用新窗口或新键恢复旧意图。
- **首次执行：** 仅当原键在当前可信作用域未见、当前窗口凭据有效且与键前缀及认证连接匹配时进入首次执行；任务中心以同一权威时间基准在持久领取／确空决定的事务内复验窗口与受理资格，窗口为 `[not_before, expires_at)`，过期拒绝。持久记录确保同键只提交一次并绑定原窗口；不得从代理到达时间或新凭据时间为旧键重新授予首执行权。依赖未知失败关闭。
- **已见键：** 合法原窗口内且当前仍有查证权时仅恢复原决定，不读新队列、不占第二个执行位。本目标档首期不对换证开放写式重放：原证书或原窗口凭据不可用时，转受限查证；新窗口凭据不可用于原键首次执行或重放。窗口内同一叶证书、同一登记范围仅可从 Identity 重取原窗口凭据，不得延长其时效；取不到则转受限查证。窗外、仅剩原键或连续性未知严格按 C02.1/C02.2 内部受限查证。记录保留覆盖重放窗、在途边界和未决处置；清理不得突破首执行窗口。重取使用原窗口签发幂等键；仅保存该键和必要窗口元数据，不记录窗口凭据正文。目标档以本节收敛 C02.1/C02.2 的候选选择，不把此前换证恢复建议作为本档的写式重放许可。首期时间候选见 [Worker API §4.1](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；确切回执保留范围及运维职责由三方签认，不借用公开 API 基线。
- **拒绝语义：** 缺目标档请求头为 `400002`，键形状错误为 `400003`，无效凭据为 `401001`，错绑定为 `403001` 或按对象隐匿为 `404001`，已认证但窗口已关闭且当前请求不能重放为 `409001`，权威不可用为既有 503。均不返回确空或触发派发。

**机器稿适用范围：** 通用协调稿用于核对基础字段，不是后台目标档的完整输入门禁。目标档对重放使用原持久档，对首次轮询使用可信登记选档，并按 `openapi.worker-task-background-target-v1-review.yaml` 验证必填准入头、固定 45 字符原键及 `SUCCEEDED` 的非空确切成果引用。缺头、换证尝试重放、空引用或旧纪元不得靠通用稿通过而放行；不把这些后台目标限制套给 LOCAL。C02/C03 的实际选档和查证权仍待联签。

**目标档配置与委托交接（2026-12-27，待联签）：** 非空领取锁定生效配置 v2，直读同一引用并返回完整计划；基础配置版本不变。沿用现有 Identity 授权路由，通过 ISSUE 锁定原委托上界、EXCHANGE 验证并绑定原委托真实截止，网关 OPEN 后登记 EXECUTE；滚动租约与原委托绝对期限独立。详见协调附件 §4.12 及 Worker API §2.4、§4。

#### C03：结果回执与当前任务快照

依据任务中心正式方案 §4.2–4.3、协调附件 §4.11–4.12、主分册 §1.1 及 A14。`completeClaim` 和 `completeWorkerClaim` 保持 `200 data:Task`，按下表分别判定。`outcome` 是上报意图；不能把它当服务端终态，也不能替代同尝试成果保护、可信停止或计量证据。

| 场景 | 回执与验收 |
|---|---|
| Worker 结果意图未知、成功无可用成果引用、失租或无报告权 | 不构造新报告；历史回执只查原决定。任务中心按取消、失租或到期扫描原领取，独立封闭并恢复，不等待 Worker 补报。仅适用于 `completeWorkerClaim`，见 [Worker API §4.3](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)。 |
| 首次有效报告、终态证据已齐 | 仅在当前权限、有效领取和纪元围栏内接纳；持久决策后才返回已确认的任务快照。取消与成果接纳的竞争走原决定围栏，不按到达顺序覆盖。 |
| 首次有效报告、必要外部事实未决 | 若已持久记录处理并进入 `RECONCILING`，回包只证明原报告已处理及当时处于核对状态；若连持久处理都没确认，不伪造 `200`。不可用时沿用既有错误分支，不新增成功终态。 |
| 响应丢失、原键同参；后续已换纪元或已终结 | 仅原坐标、原请求且仍具查证资格时恢复原持久处理回执，不再写状态、开工、续租、接纳或变更成果。现时撤权优先；要看当前根任务另查权威快照，不混入新尝试。回执与现时可见性冲突时，推荐拒绝恢复完整回执而非临时改写为另一尝试；控制面 §3.9 提案为整份拒绝、不裁剪；需由任务中心、权限及成果域联合确认原查证权、确切版本可见性与拒绝口径。 |
| 旧纪元从未持久处理、同键异参或查证权未知 | 不进入新写；可信对象且已知旧纪元按状态冲突，同作用域同键异参 `409002`，无权／不可见／必要权威不可用走现有拒绝或未知分支。不得根据响应超时、404 或缺失回执补发。 |

联签前不对两条结果接口套用取消接口的状态白名单；不同状态分支和旧回执披露范围须有反例证据。联验覆盖重复提交只写一次、首次失败码非法、A/B 尝试换代、撤权优先、取消并发以及 A14／计量未知，不得以 OpenAPI 示例代替真实权威证据。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `GET /internal/v1/tasks`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listTasks`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `status` | Query | `QUEUED` / `RUNNING` / `WAITING_APPROVAL` / `WAITING_EXTERNAL` / `RECOVERING` / `CANCEL_REQUESTED` / `RECONCILING` / `SUCCEEDED` / `FAILED` / `CANCELLED` | 否 | — |
| `kind` | Query | `OPEN_TASK` / `REQUIREMENT` / `WORKFLOW` / `DEVELOPMENT` | 否 | — |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks HTTP/1.1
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
        "kind": "OPEN_TASK",
        "project_ref": null,
        "status": "QUEUED",
        "stage": "示例名称",
        "attempt_id": null,
        "execution_mode": "LOCAL",
        "operation_id": "operation_001",
        "material_refs": [
          {
            "id": "id_001",
            "version_id": "version_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          }
        ],
        "artifact_refs": [],
        "snapshot_sequence": 1,
        "updated_at": "2026-12-19T12:00:00Z",
        "allowed_actions": [
          "allowed_actions_001"
        ],
        "runtime_profile": "MODEL",
        "runtime_config_ref": {
          "id": "runtime_config_001",
          "version_id": "runtime_config_v1",
          "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        }
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/tasks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`startTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "submission": {
    "input": {
      "kind": "OPEN_TASK",
      "project_ref": "project_001",
      "instruction": "整理已授权的材料",
      "material_refs": [
        {
          "id": "material_001",
          "version_id": "material_v1",
          "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
        }
      ],
      "execution_mode": "LOCAL",
      "runtime_config_ref": {
        "id": "runtime_config_001",
        "version_id": "runtime_config_v1",
        "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      },
      "runtime_resources": [
        {
          "kind": "MCP",
          "resource_ref": {
            "id": "res_orders",
            "version_id": "ver_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "tool_keys": [
            "orders.read"
          ]
        }
      ]
    },
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/task-operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "QUEUED",
    "task_id": "task_001"
  }
}
```

### `POST /internal/v1/task-drafts/preview`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/task-drafts/preview`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`previewTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/task-drafts/preview HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "input": {
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "instruction": "整理已授权的材料",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "execution_mode": "LOCAL",
    "runtime_config_ref": {
      "id": "runtime_config_001",
      "version_id": "runtime_config_v1",
      "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    },
    "runtime_resources": [
      {
        "kind": "MCP",
        "resource_ref": {
          "id": "res_orders",
          "version_id": "ver_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "tool_keys": [
          "orders.read"
        ]
      }
    ]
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
      "kind": "OPEN_TASK",
      "project_ref": "project_001",
      "instruction": "整理已授权的材料",
      "material_refs": [
        {
          "id": "material_001",
          "version_id": "material_v1",
          "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
        }
      ],
      "execution_mode": "LOCAL",
      "runtime_config_ref": {
        "id": "runtime_config_001",
        "version_id": "runtime_config_v1",
        "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      },
      "runtime_resources": [
        {
          "kind": "MCP",
          "resource_ref": {
            "id": "res_orders",
            "version_id": "ver_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "tool_keys": [
            "orders.read"
          ]
        }
      ]
    },
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "budget": {
      "status": "AVAILABLE",
      "estimated_units": "10",
      "unit": "TOKEN"
    },
    "allowed_execution_modes": [
      "LOCAL"
    ],
    "missing_permissions": [],
    "blocking_issues": [],
    "expected_outputs": [
      "摘要"
    ],
    "expires_at": "2026-12-20T04:10:00Z",
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "continuation": null,
    "effective_runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  }
}
```

### `GET /internal/v1/tasks/{task_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/task_001 HTTP/1.1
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
    "id": "task_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "QUEUED",
    "stage": "示例名称",
    "attempt_id": "attempt_001",
    "execution_mode": "LOCAL",
    "operation_id": "operation_001",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [],
    "snapshot_sequence": 1,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  }
}
```

### `GET /internal/v1/task-operations/{operation_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/task-operations/{operation_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getTaskOperation`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `operation_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/task-operations/ref_001 HTTP/1.1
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
    "id": "operation_001",
    "task_id": "task_001",
    "status": "QUEUED",
    "failure_code": null,
    "updated_at": "2026-12-20T04:02:00Z"
  }
}
```

### `GET /internal/v1/tasks/{task_id}/events`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/events`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listTaskEvents`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `after_sequence` | Query | integer | 否 | minimum=0；maximum=9007199254740991 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/ref_001/events HTTP/1.1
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
        "event_id": "event_001",
        "sequence": 2,
        "task_id": "task_001",
        "attempt_id": "attempt_001",
        "type": "STARTED",
        "occurred_at": "2026-12-20T04:02:00Z",
        "summary": "示例说明",
        "artifact_ref": null
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/tasks/{task_id}/cancellations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/cancellations`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`cancelTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_id_001/cancellations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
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
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "task_id_001",
    "kind": "OPEN_TASK",
    "project_ref": null,
    "status": "RECONCILING",
    "stage": "CANCEL_REQUESTED",
    "attempt_id": null,
    "execution_mode": "LOCAL",
    "operation_id": "operation_001",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "artifact_refs": [],
    "snapshot_sequence": 1,
    "updated_at": "2026-12-19T12:00:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "runtime_config_001",
      "version_id": "runtime_config_v1",
      "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    }
  }
}
```

### `POST /internal/v1/tasks/{task_id}/continuations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/continuations`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`continueTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/continuations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "artifact_refs": [
    {
      "id": "material_001",
      "version_id": "material_v1",
      "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
    }
  ],
  "submission": {
    "input": {
      "kind": "OPEN_TASK",
      "project_ref": "project_001",
      "instruction": "整理已授权的材料",
      "material_refs": [
        {
          "id": "material_001",
          "version_id": "material_v1",
          "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
        }
      ],
      "execution_mode": "LOCAL",
      "runtime_config_ref": {
        "id": "runtime_config_001",
        "version_id": "runtime_config_v1",
        "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      },
      "runtime_resources": [
        {
          "kind": "MCP",
          "resource_ref": {
            "id": "res_orders",
            "version_id": "ver_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "tool_keys": [
            "orders.read"
          ]
        }
      ]
    },
    "preview_digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/task-operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "QUEUED",
    "task_id": "task_001"
  }
}
```

### `POST /internal/v1/tasks/{task_id}/claims`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/claims`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`claimTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/claims HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "attempt_id": "attempt_001"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/tasks/task_001/claims/claim_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "claim_id": "claim_001",
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "epoch": 1,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_001"
  }
}
```

### `GET /internal/v1/tasks/{task_id}/claims/{claim_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/claims/{claim_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getClaim`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `task_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `claim_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/task_001/claims/claim_001 HTTP/1.1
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
    "claim_id": "claim_001",
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "epoch": 1,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_001"
  }
}
```

### `POST /internal/v1/tasks/{task_id}/claims/{claim_id}/renewals`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/claims/{claim_id}/renewals`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`renewClaim`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/claims/claim_001/renewals HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "epoch": 1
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
    "claim_id": "claim_001",
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "epoch": 1,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_001"
  }
}
```

### `POST /internal/v1/tasks/{task_id}/claims/{claim_id}/events`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/claims/{claim_id}/events`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`recordClaimEvent`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/claims/ref_001/events HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "event": {
    "event_id": "event_001",
    "epoch": 1,
    "sequence": 1,
    "type": "STARTED",
    "summary": "示例说明"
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
    "id": "task_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "RUNNING",
    "stage": "示例名称",
    "attempt_id": "attempt_001",
    "execution_mode": "LOCAL",
    "operation_id": "operation_001",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [],
    "snapshot_sequence": 2,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  }
}
```

### `POST /internal/v1/tasks/{task_id}/claims/{claim_id}/results`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/tasks/{task_id}/claims/{claim_id}/results`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`completeClaim`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/tasks/task_001/claims/ref_001/results HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "epoch": 1,
  "outcome": "SUCCEEDED",
  "artifact_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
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
    "id": "task_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "SUCCEEDED",
    "stage": "示例名称",
    "attempt_id": "attempt_001",
    "execution_mode": "LOCAL",
    "operation_id": "operation_001",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "snapshot_sequence": 3,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  }
}
```

### `GET /internal/v1/workflow-templates`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-templates`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listTemplates`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-templates HTTP/1.1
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
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "name": "示例名称",
        "description": "示例说明"
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/workflow-templates/{template_id}/versions/{version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-templates/{template_id}/versions/{version_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getTemplateVersion`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `template_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `version_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-templates/ref_001/versions/version_001 HTTP/1.1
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
    "id": "version_id_001",
    "version_id": "version_001",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "name": "示例名称",
    "inputs": [
      {
        "key": "key_001",
        "label": "示例名称",
        "value_type": "STRING",
        "required": true
      }
    ],
    "approval_policy_ref": "approval_policy_ref_001",
    "execution_mode": "LOCAL"
  }
}
```

### `POST /internal/v1/workflow-templates/recommendations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-templates/recommendations`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`recommendTemplates`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `intent` | Body | string | 是 | minLength=1；maxLength=4096 |
| `project_ref` | Body | string | 否 | minLength=1；maxLength=128 |
| `material_refs` | Body | array<`Ref`> | 是 | maxItems=100 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-templates/recommendations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "intent": "示例说明",
  "material_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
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
    "items": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "name": "示例名称",
        "description": "示例说明"
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/workflow-instances`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-instances`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listFlows`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `template_id` | Query | string | 否 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-instances HTTP/1.1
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
        "task_id": "task_001",
        "template": {
          "id": "id_001",
          "version_id": "version_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "status": "DRAFT",
        "material_refs": [
          {
            "id": "id_001",
            "version_id": "version_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          }
        ],
        "current_approval": null,
        "dispatch_status": "NOT_STARTED",
        "dispatch_operation_id": null,
        "receipt_ref": null,
        "review_draft": null
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/workflow-instances`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-instances`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`startFlow`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `input` | Body | `FlowInput` | 是 | 提交明确已发布模板和确认输入；任务中心锁定审批策略版本。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-instances HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "input": {
    "template_id": "template_001",
    "template_version_id": "template_version_001",
    "template_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "inputs": [
      {
        "key": "key_001",
        "value": "示例名称"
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
Location: /internal/v1/workflow-instances/id_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "task_id": "task_001",
    "template": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "status": "DRAFT",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "current_approval": null,
    "dispatch_status": "NOT_STARTED",
    "dispatch_operation_id": null,
    "receipt_ref": null,
    "review_draft": null
  }
}
```

### `GET /internal/v1/workflow-instances/{workflow_instance_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/workflow-instances/{workflow_instance_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getFlow`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_instance_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/workflow-instances/ref_001 HTTP/1.1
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
    "id": "workflow_instance_001",
    "task_id": "task_001",
    "template": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "status": "WAITING_MATERIAL_CONFIRMATION",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "current_approval": null,
    "dispatch_status": "NOT_STARTED",
    "dispatch_operation_id": null,
    "receipt_ref": null,
    "review_draft": {
      "resource_id": "resource_001",
      "material_refs": [
        {
          "id": "id_001",
          "version_id": "version_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        }
      ],
      "scope": {},
      "submission_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  }
}
```

### `POST /internal/v1/workflow-instances/{workflow_instance_id}/material-confirmations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-instances/{workflow_instance_id}/material-confirmations`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`confirmMaterials`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `If-Match` | string | 是 | — |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_instance_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `resource_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `material_refs` | Body | array<`Ref`> | 是 | maxItems=100 |
| `submission_digest` | Body | string | 是 | — |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-instances/ref_001/material-confirmations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "resource_id": "resource_001",
  "material_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ],
  "submission_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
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
    "current_approval": {
      "approval_id": "approval_001",
      "resource_id": "resource_001",
      "material_version_id": "material_version_001",
      "policy_version_ref": "policy_version_ref_001",
      "status": "PENDING"
    }
  }
}
```

### `POST /internal/v1/workflow-instances/{workflow_instance_id}/resubmissions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-instances/{workflow_instance_id}/resubmissions`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`resubmitFlow`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-instances/ref_001/resubmissions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "returned_approval_id": "returned_approval_001",
  "material_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ],
  "reason": "示例说明",
  "submission_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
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
    "current_approval": {
      "approval_id": "approval_001",
      "resource_id": "resource_001",
      "material_version_id": "material_version_001",
      "policy_version_ref": "policy_version_ref_001",
      "status": "PENDING"
    }
  }
}
```

### `POST /internal/v1/workflow-instances/{workflow_instance_id}/dispatch-reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-instances/{workflow_instance_id}/dispatch-reconciliations`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`reconcileDispatch`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_instance_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `operation_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-instances/ref_001/dispatch-reconciliations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "operation_id": "operation_001",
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
    "id": "workflow_instance_001",
    "task_id": "task_001",
    "template": {
      "id": "id_001",
      "version_id": "version_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "status": "DRAFT",
    "material_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "current_approval": null,
    "dispatch_status": "RECONCILING",
    "dispatch_operation_id": "operation_001",
    "receipt_ref": null,
    "review_draft": null
  }
}
```

### `GET /internal/v1/todos`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/todos`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`listTodos`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `kind` | Query | `APPROVAL` / `TASK` / `MATERIAL_CONFIRMATION` | 否 | — |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/todos HTTP/1.1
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
        "kind": "APPROVAL",
        "object_id": "object_001",
        "object_version": "object_version_001",
        "approval_id": null,
        "title": "示例名称",
        "project_ref": null,
        "requester_ref": null,
        "status": "PENDING",
        "due_at": null,
        "allowed_actions": [
          "allowed_actions_001"
        ]
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/todos/{todo_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/todos/{todo_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getTodo`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `todo_id` | Path | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/todos/ref_001 HTTP/1.1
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
    "id": "todo_id_001",
    "kind": "APPROVAL",
    "object_id": "object_001",
    "object_version": "object_version_001",
    "approval_id": null,
    "title": "示例名称",
    "project_ref": null,
    "requester_ref": null,
    "status": "PENDING",
    "due_at": null,
    "allowed_actions": [
      "allowed_actions_001"
    ]
  }
}
```

### `GET /internal/v1/todos/count`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/todos/count`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`getTodoCount`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskBff`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `kind` | Query | `APPROVAL` / `TASK` / `MATERIAL_CONFIRMATION` | 否 | — |
| `project_ref` | Query | string | 否 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/todos/count HTTP/1.1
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
    "count": 1,
    "as_of": "2026-12-19T12:00:00Z"
  }
}
```

### `GET /internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/tasks/{task_id}/attempts/{attempt_id}/execution-binding`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`readCurrentTaskExecutionBinding`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/tasks/task_001/attempts/attempt_001/execution-binding?claim_id=ref_001&epoch=1 HTTP/1.1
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
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "claim_id": "claim_001",
    "epoch": 1,
    "execution_mode": "LOCAL",
    "device_ref": "device_001",
    "delegation_ref": "delegation_001",
    "expires_at": "2026-12-20T04:10:00Z",
    "effective_runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    },
    "tenant_ref": "tenant_001",
    "employee_id": "employee_001",
    "project_ref": "project_001",
    "environment_ref": "test",
    "lane_key": "main"
  }
}
```

### `POST /internal/v1/worker-claims`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-claims`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`claimNextBackgroundTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-claims HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{}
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
    "claim": {
      "claim_id": "claim_bg_001",
      "task_id": "task_bg_001",
      "attempt_id": "attempt_bg_001",
      "epoch": 2,
      "expires_at": "2026-12-20T04:10:00Z",
      "delegation_ref": "delegation_bg_001"
    },
    "input": {
      "kind": "OPEN_TASK",
      "project_ref": "project_001",
      "instruction": "整理已授权的材料",
      "material_refs": [
        {
          "id": "material_001",
          "version_id": "material_v1",
          "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
        }
      ],
      "execution_mode": "BACKGROUND",
      "runtime_config_ref": {
        "id": "runtime_config_001",
        "version_id": "runtime_config_v1",
        "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      },
      "runtime_resources": []
    },
    "effective_runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "effective_bg_v1",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

### `GET /internal/v1/worker-tasks/{task_id}/claims/{claim_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`readWorkerClaim`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/worker-tasks/task_bg_001/claims/claim_bg_001 HTTP/1.1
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
    "claim_id": "claim_bg_001",
    "task_id": "task_bg_001",
    "attempt_id": "attempt_bg_001",
    "epoch": 2,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_bg_001"
  }
}
```

### `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/renewals`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/renewals`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`renewWorkerClaim`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/claim_bg_001/renewals HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "epoch": 2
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
    "claim_id": "claim_bg_001",
    "task_id": "task_bg_001",
    "attempt_id": "attempt_bg_001",
    "epoch": 2,
    "expires_at": "2026-12-20T04:10:00Z",
    "delegation_ref": "delegation_bg_001",
    "next_action": "CONTINUE"
  }
}
```

### `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/events`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/events`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`recordWorkerClaimEvent`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/ref_001/events HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "event": {
    "event_id": "event_001",
    "epoch": 2,
    "sequence": 1,
    "type": "STARTED",
    "summary": "示例说明"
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
    "id": "task_bg_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "RUNNING",
    "stage": "示例名称",
    "attempt_id": "attempt_bg_001",
    "execution_mode": "BACKGROUND",
    "operation_id": "operation_bg_001",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [],
    "snapshot_sequence": 2,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "effective_bg_v1",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

### `POST /internal/v1/worker-tasks/{task_id}/claims/{claim_id}/results`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-tasks/{task_id}/claims/{claim_id}/results`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`completeWorkerClaim`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)；[大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-tasks/task_bg_001/claims/ref_001/results HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "epoch": 2,
  "outcome": "SUCCEEDED",
  "artifact_refs": [
    {
      "id": "id_001",
      "version_id": "version_001",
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
    "id": "task_bg_001",
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "status": "SUCCEEDED",
    "stage": "示例名称",
    "attempt_id": "attempt_bg_001",
    "execution_mode": "BACKGROUND",
    "operation_id": "operation_bg_001",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "artifact_refs": [
      {
        "id": "id_001",
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    ],
    "snapshot_sequence": 3,
    "updated_at": "2026-12-20T04:02:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ],
    "runtime_profile": "MODEL",
    "runtime_config_ref": {
      "id": "effective_bg_001",
      "version_id": "effective_bg_v1",
      "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
    }
  }
}
```

### `POST /internal/v1/worker-runtime-authorizations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/worker-runtime-authorizations`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`checkWorkerRuntimeAuthorization`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/worker-runtime-authorizations HTTP/1.1
Host: example.invalid
X-Request-ID: req-demo-001
Content-Type: application/json

{
  "tenant_ref": "tenant_001",
  "environment_ref": "test",
  "lane_key": "main",
  "worker_ref": "worker_instance_001",
  "employee_id": "employee_001",
  "project_ref": "project_001",
  "task_id": "task_bg_001",
  "attempt_id": "attempt_bg_001",
  "claim_id": "claim_bg_001",
  "epoch": 2,
  "effective_runtime_config_ref": {
    "id": "effective_bg_001",
    "version_id": "effective_bg_v1",
    "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
  },
  "holder_proof_ref": "holder_001",
  "audience": "models",
  "credential_id": "credential_001",
  "delegation_ref": "runtime_delegation_001",
  "expected_policy_revision": "policy_001",
  "target_kind": "MODEL_GATEWAY",
  "resource_ids": []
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
    "request": {
      "tenant_ref": "tenant_001",
      "environment_ref": "test",
      "lane_key": "main",
      "worker_ref": "worker_instance_001",
      "employee_id": "employee_001",
      "project_ref": "project_001",
      "task_id": "task_bg_001",
      "attempt_id": "attempt_bg_001",
      "claim_id": "claim_bg_001",
      "epoch": 2,
      "effective_runtime_config_ref": {
        "id": "effective_bg_001",
        "version_id": "effective_bg_v1",
        "digest": "sha256:1111111111111111111111111111111111111111111111111111111111111111"
      },
      "holder_proof_ref": "holder_001",
      "audience": "models",
      "credential_id": "credential_001",
      "delegation_ref": "runtime_delegation_001",
      "expected_policy_revision": "policy_001",
      "target_kind": "MODEL_GATEWAY",
      "resource_ids": []
    },
    "authorization_ref": "decision_001",
    "policy_revision": "policy_001"
  }
}
```

### `POST /internal/v1/runtime-config-resolutions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/runtime-config-resolutions`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`resolveRuntimeConfig`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`runtimeResolver`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 否 | 代理员工／设备时条件必填；验独立受众与委托链；不等同于模型网关凭据。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `runtime_config_ref` | Body | `RuntimeConfigRef` | 是 | 仅由任务中心解析的不可变引用。目录返回基础配置；解析后配置锁定基础模型、执行范围、所选资源及依赖、允许工具和绑定代次。引用不是凭据，不含上游地址或厂商Key。 |
| `runtime_resources` | Body | array<`RuntimeResourceSelection`> | 是 | 按资源 ID 唯一；不得以不同版本、摘要或类型重复选择同一资源。；maxItems=100 |
| `engine` | Body | `HARNESS` | 是 | — |
| `execution_mode` | Body | `LOCAL` / `BACKGROUND` | 是 | — |
| `project_ref` | Body | 按 Schema 分支 | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/runtime-config-resolutions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "runtime_config_ref": {
    "id": "runtime_config_001",
    "version_id": "runtime_config_v1",
    "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
  },
  "runtime_resources": [
    {
      "kind": "MCP",
      "resource_ref": {
        "id": "res_orders",
        "version_id": "ver_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      },
      "tool_keys": [
        "orders.read"
      ]
    }
  ],
  "engine": "HARNESS",
  "execution_mode": "LOCAL",
  "project_ref": "project_001"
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
    "effective_runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    },
    "preview_expires_at": "2026-12-20T04:10:00Z"
  }
}
```

### `GET /internal/v1/runtime-configs/{config_id}/versions/{version_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/runtime-configs/{config_id}/versions/{version_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`readEffectiveRuntimeConfig`
- 后台目标档（待联签）仅接受 `EXECUTE`，不继承原通用 `CONFIRM` 分支。已受理尝试不因原预览到期拒绝读回，仍独立复验现时租约、锁版配置、发布围栏及权限；详见协调附件 §5.6。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树 Harness Worker API 接口详细设计-正式版-V1.0](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例（原通用档，非后台目标档）**

按 `openapi.runtime-config-v1-review.yaml` 的通用 `CONFIRM` 操作示例构造；身份凭据与业务 ID 均为示例值。后台目标档的 `EXECUTE` 示例见 [Worker API §1.7](<大树 Harness Worker API 接口详细设计-正式版-V1.0.md#17-读取锁定运行配置>)，不使用以下 `CONFIRM` 请求。

**请求示例**

```http
GET /internal/v1/runtime-configs/ref_001/versions/ref_001?digest=sha256%3Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa&phase=CONFIRM HTTP/1.1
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
    "effective_runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    },
    "base_runtime_config_ref": {
      "id": "runtime_config_001",
      "version_id": "runtime_config_v1",
      "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    },
    "model_resource_ref": {
      "id": "res_model",
      "version_id": "model_v3",
      "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
    },
    "logical_model_id": "logical_model_001",
    "runtime_resources": [
      {
        "kind": "MCP",
        "resource_ref": {
          "id": "res_orders",
          "version_id": "ver_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "tool_keys": [
          "orders.read"
        ]
      }
    ],
    "dependency_refs": [],
    "binding_fences": [
      {
        "resource_ref": {
          "id": "res_model",
          "version_id": "model_v3",
          "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
        },
        "binding_id": "binding_model",
        "generation": 2
      },
      {
        "resource_ref": {
          "id": "res_orders",
          "version_id": "ver_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "binding_id": "binding_001",
        "generation": 1
      }
    ],
    "engine": "HARNESS",
    "execution_mode": "LOCAL",
    "project_ref": "project_001",
    "environment_ref": "test",
    "lane_key": "main",
    "binding_generation_ref": "generation_001",
    "preview_expires_at": "2026-12-20T04:10:00Z"
  }
}
```

### `POST /internal/v1/interactive-runtime-config-resolutions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/interactive-runtime-config-resolutions`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`resolveInteractiveRuntimeConfig`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`interactiveNative`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `context` | Body | `InteractiveExecutionContext` | 是 | — |
| `runtime_config_ref` | Body | `RuntimeConfigRef` | 是 | 仅由任务中心解析的不可变引用。目录返回基础配置；解析后配置锁定基础模型、执行范围、所选资源及依赖、允许工具和绑定代次。引用不是凭据，不含上游地址或厂商Key。 |
| `runtime_resources` | Body | array<`RuntimeResourceSelection`> | 是 | 按资源 ID 唯一；不得以不同版本、摘要或类型重复选择同一资源。；maxItems=100 |
| `project_ref` | Body | 按 Schema 分支 | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/interactive-runtime-config-resolutions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "context": {
    "kind": "INTERACTIVE",
    "session_id": "interactive_session_001"
  },
  "runtime_config_ref": {
    "id": "runtime_config_001",
    "version_id": "runtime_config_v1",
    "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
  },
  "runtime_resources": [
    {
      "kind": "MCP",
      "resource_ref": {
        "id": "res_orders",
        "version_id": "ver_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      },
      "tool_keys": [
        "orders.read"
      ]
    }
  ],
  "project_ref": "project_001"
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
    "context": {
      "kind": "INTERACTIVE",
      "session_id": "interactive_session_001"
    },
    "platform_session_id": "platform_session_001",
    "device_ref": "device_001",
    "expires_at": "2026-12-20T04:10:00Z",
    "effective_runtime_config_ref": {
      "id": "interactive_config_001",
      "version_id": "interactive_config_v1",
      "digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
    },
    "tenant_ref": "tenant_001",
    "employee_id": "employee_001",
    "project_ref": "project_001",
    "environment_ref": "test",
    "lane_key": "main"
  }
}
```

### `POST /internal/v1/interactive-runtime-sessions/{session_id}/closures`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/interactive-runtime-sessions/{session_id}/closures`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`closeInteractiveRuntimeSession`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`interactiveNative`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `session_id` | Path | string | 是 | 不透明对象标识；按路径组合读回并验权。 |
| 请求体整体 | Body | `EmptyExecutionInput` | 是 | 固定为 `{}`。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/interactive-runtime-sessions/interactive_session_001/closures HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{}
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
    "session_id": "interactive_session_001",
    "state": "CLOSED",
    "closed_at": "2026-12-20T04:02:00Z"
  }
}
```

### `POST /internal/v1/non-task-runtime-config-checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/non-task-runtime-config-checks`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：原评审迁移
- 现有操作标识（如有）：`checkNonTaskRuntimeConfig`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`nonTaskRuntimeRead`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `context` | Body | `NonTaskExecutionContext` | 是 | — |
| `effective_runtime_config_ref` | Body | `RuntimeConfigRef` | 是 | 仅由任务中心解析的不可变引用。目录返回基础配置；解析后配置锁定基础模型、执行范围、所选资源及依赖、允许工具和绑定代次。引用不是凭据，不含上游地址或厂商Key。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.runtime-config-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.runtime-config-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/non-task-runtime-config-checks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "context": {
    "kind": "INTERACTIVE",
    "session_id": "interactive_session_001"
  },
  "effective_runtime_config_ref": {
    "id": "interactive_config_001",
    "version_id": "interactive_config_v1",
    "digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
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
    "binding": {
      "context": {
        "kind": "INTERACTIVE",
        "session_id": "interactive_session_001"
      },
      "platform_session_id": "platform_session_001",
      "device_ref": "device_001",
      "expires_at": "2026-12-20T04:10:00Z",
      "effective_runtime_config_ref": {
        "id": "interactive_config_001",
        "version_id": "interactive_config_v1",
        "digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
      },
      "tenant_ref": "tenant_001",
      "employee_id": "employee_001",
      "project_ref": "project_001",
      "environment_ref": "test",
      "lane_key": "main"
    },
    "configuration": {
      "effective_runtime_config_ref": {
        "id": "interactive_config_001",
        "version_id": "interactive_config_v1",
        "digest": "sha256:9999999999999999999999999999999999999999999999999999999999999999"
      },
      "base_runtime_config_ref": {
        "id": "runtime_config_001",
        "version_id": "runtime_config_v1",
        "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      },
      "model_resource_ref": {
        "id": "res_model",
        "version_id": "model_v3",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      },
      "logical_model_id": "logical_model_001",
      "runtime_resources": [
        {
          "kind": "MCP",
          "resource_ref": {
            "id": "res_orders",
            "version_id": "ver_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "tool_keys": [
            "orders.read"
          ]
        }
      ],
      "dependency_refs": [],
      "binding_fences": [
        {
          "resource_ref": {
            "id": "res_model",
            "version_id": "model_v3",
            "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
          },
          "binding_id": "binding_model",
          "generation": 2
        },
        {
          "resource_ref": {
            "id": "res_orders",
            "version_id": "ver_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          },
          "binding_id": "binding_001",
          "generation": 1
        }
      ],
      "engine": "HARNESS",
      "execution_mode": "LOCAL",
      "project_ref": "project_001",
      "environment_ref": "test",
      "lane_key": "main",
      "binding_generation_ref": "generation_001",
      "preview_expires_at": "2026-12-20T04:10:00Z"
    }
  }
}
```

### `POST /internal/v1/schedule-plans`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/schedule-plans`
- 原文归属：2. 宿主 API 清单
- 所属模块：计划调度
- 契约状态：新私有候选
- 现有操作标识（如有）：`createSchedulePlan`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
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

```http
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

### `GET /internal/v1/schedule-plans`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/schedule-plans`
- 原文归属：2. 宿主 API 清单
- 所属模块：计划调度
- 契约状态：新私有候选
- 现有操作标识（如有）：`listSchedulePlans`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/schedule-plans HTTP/1.1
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
    "items": [],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/schedule-plans/{plan_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/schedule-plans/{plan_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：计划调度
- 契约状态：新私有候选
- 现有操作标识（如有）：`getSchedulePlan`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/schedule-plans/plan_id_01 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```http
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

### `PATCH /internal/v1/schedule-plans/{plan_id}`

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/schedule-plans/{plan_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：计划调度
- 契约状态：新私有候选
- 现有操作标识（如有）：`updateSchedulePlan`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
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

```http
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

### `POST /internal/v1/schedule-plans/{plan_id}/state-changes`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/schedule-plans/{plan_id}/state-changes`
- 原文归属：2. 宿主 API 清单
- 所属模块：计划调度
- 契约状态：新私有候选
- 现有操作标识（如有）：`changeSchedulePlanState`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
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

```http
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

### `GET /internal/v1/schedule-plans/{plan_id}/occurrences`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/schedule-plans/{plan_id}/occurrences`
- 原文归属：2. 宿主 API 清单
- 所属模块：计划调度
- 契约状态：新私有候选
- 现有操作标识（如有）：`listScheduleOccurrences`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/schedule-plans/plan_id_demo_001/occurrences?from=2026-12-26T12%3A00%3A00Z&to=2026-12-26T12%3A00%3A00Z HTTP/1.1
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
    "items": [],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/schedule-event-occurrences`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/schedule-event-occurrences`
- 原文归属：2. 宿主 API 清单
- 所属模块：计划调度
- 契约状态：EVENT 延期候选，不纳入首期
- 现有操作标识（如有）：`recordScheduleEvent`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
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

```http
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

### `POST /internal/v1/schedule-occurrences/{occurrence_id}/reconciliations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/schedule-occurrences/{occurrence_id}/reconciliations`
- 原文归属：2. 宿主 API 清单
- 所属模块：计划调度
- 契约状态：新私有候选
- 现有操作标识（如有）：`reconcileScheduleOccurrence`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树计划调度模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树计划调度模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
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

```http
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

### `GET /internal/v1/projects/{project_id}/tasks`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/projects/{project_id}/tasks`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：公开投影候选
- 现有操作标识（如有）：`listProjectTasks`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`serviceBearer`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 是 | BFF 代表员工调用本接口时必填；验签、受众、当前授权及委托范围。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `project_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `status` | Query | `QUEUED` / `RUNNING` / `WAITING_APPROVAL` / `WAITING_EXTERNAL` / `RECOVERING` / `CANCEL_REQUESTED` / `RECONCILING` / `SUCCEEDED` / `FAILED` / `CANCELLED` | 否 | — |
| `cursor` | Query | string | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | integer | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.domain-projection-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.domain-projection-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/projects/ref_001/tasks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Task-Delegation: <task-delegation>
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
        "kind": "OPEN_TASK",
        "project_ref": null,
        "status": "QUEUED",
        "stage": "示例名称",
        "attempt_id": null,
        "execution_mode": "LOCAL",
        "operation_id": "operation_001",
        "material_refs": [
          {
            "id": "id_001",
            "version_id": "version_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          }
        ],
        "artifact_refs": [],
        "snapshot_sequence": 1,
        "updated_at": "2026-12-19T12:00:00Z",
        "allowed_actions": [
          "allowed_actions_001"
        ],
        "runtime_profile": "MODEL",
        "runtime_config_ref": {
          "id": "runtime_config_001",
          "version_id": "runtime_config_v1",
          "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
        }
      }
    ],
    "next_cursor": null
  }
}
```

### `POST /internal/v1/requirements/{requirement_id}/reviews`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/requirements/{requirement_id}/reviews`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：公开投影候选
- 现有操作标识（如有）：`requestRequirementReview`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`serviceBearer`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 是 | BFF 代表员工调用本接口时必填；验签、受众、当前授权及委托范围。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `requirement_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `spec` | Body | `Ref` | 是 | 不可变版本引用；由权威源校验，不能只按名称关联。 |
| `evidence` | Body | array<`Evidence`> | 是 | maxItems=100 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.domain-projection-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.domain-projection-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/requirements/ref_001/reviews HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Task-Delegation: <task-delegation>
Content-Type: application/json

{
  "spec": {
    "id": "id_001",
    "version_id": "version_001",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "evidence": [
    {
      "kind": "COMMIT",
      "ref": "ref_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  ],
  "reason": "示例说明"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/approvals/id_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "id": "id_001",
    "object_id": "object_001",
    "object_version": "object_version_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "action": "action_001",
    "status": "PENDING",
    "expires_at": "2026-12-19T12:00:00Z",
    "allowed_actions": [
      "allowed_actions_001"
    ]
  }
}
```

### `POST /internal/v1/repositories/{repository_id}/index-runs`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/repositories/{repository_id}/index-runs`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：兼容／延期评估，不纳入首期
- 现有操作标识（如有）：`startIndexRun`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`serviceBearer`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 是 | BFF 代表员工调用本接口时必填；验签、受众、当前授权及委托范围。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `repository_id` | Path | string | 是 | minLength=1；maxLength=128 |
| `commit_sha` | Body | string | 是 | minLength=1；maxLength=256 |
| `path` | Body | string | 是 | minLength=1；maxLength=256 |
| `reason` | Body | string | 是 | minLength=1；maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.domain-projection-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.domain-projection-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/repositories/ref_001/index-runs HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Task-Delegation: <task-delegation>
Content-Type: application/json

{
  "commit_sha": "示例名称",
  "path": "示例名称",
  "reason": "示例说明"
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/task-operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "QUEUED",
    "task_id": "task_001"
  }
}
```

### `POST /internal/v1/dev-tasks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/dev-tasks`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：公开投影候选
- 现有操作标识（如有）：`startDevTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`serviceBearer`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |
| `X-Task-Delegation` | string | 是 | BFF 代表员工调用本接口时必填；验签、受众、当前授权及委托范围。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `requirement_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `spec` | Body | `Ref` | 是 | 不可变版本引用；由权威源校验，不能只按名称关联。 |
| `approval_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `repository_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `base_commit` | Body | string | 是 | minLength=1；maxLength=256 |
| `paths` | Body | array<string> | 是 | maxItems=100 |
| `execution_mode` | Body | `LOCAL` / `BACKGROUND` | 是 | — |
| `runtime_config_ref` | Body | `RuntimeConfigRef` | 是 | 仅由任务中心解析的不可变引用。目录返回基础配置；解析后配置锁定基础模型、执行范围、所选资源及依赖、允许工具和绑定代次。引用不是凭据，不含上游地址或厂商Key。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.domain-projection-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.domain-projection-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/dev-tasks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
X-Task-Delegation: <task-delegation>
Content-Type: application/json

{
  "requirement_id": "requirement_001",
  "spec": {
    "id": "id_001",
    "version_id": "version_001",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "approval_id": "approval_001",
  "repository_id": "repository_001",
  "base_commit": "示例名称",
  "paths": [
    "示例名称"
  ],
  "execution_mode": "LOCAL",
  "runtime_config_ref": {
    "id": "runtime_config_001",
    "version_id": "runtime_config_v1",
    "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
  }
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: ref_001
Cache-Control: no-store
Location: /internal/v1/task-operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "QUEUED",
    "task_id": "task_001"
  }
}
```

### `POST /internal/v1/quota-prechecks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/quota-prechecks`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：联合评审未冻结
- 现有操作标识（如有）：`checkTaskQuota`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/quota-prechecks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Task-Delegation: <task-delegation>
Content-Type: application/json

{
  "input": {
    "kind": "OPEN_TASK",
    "project_ref": "project_001",
    "instruction": "整理已授权的材料",
    "material_refs": [
      {
        "id": "material_001",
        "version_id": "material_v1",
        "digest": "sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
      }
    ],
    "execution_mode": "LOCAL",
    "runtime_config_ref": {
      "id": "runtime_config_001",
      "version_id": "runtime_config_v1",
      "digest": "sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    },
    "runtime_resources": [
      {
        "kind": "MCP",
        "resource_ref": {
          "id": "res_orders",
          "version_id": "ver_001",
          "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        },
        "tool_keys": [
          "orders.read"
        ]
      }
    ]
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
    "status": "AVAILABLE",
    "estimated_units": "10",
    "unit": "TOKEN"
  }
}
```

### `POST /internal/v1/workflow-debug-runs`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-debug-runs`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：交接增量候选
- 现有操作标识（如有）：`acceptWorkflowDebugRun`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.workflow-debug-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-debug-runs HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "input_values": {}
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: demo_001
Cache-Control: no-store
Location: /internal/v1/task-operations/00000000-0000-4000-8000-000000000001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "00000000-0000-4000-8000-000000000001",
    "task_id": "00000000-0000-4000-8000-000000000001",
    "status": "ACCEPTED"
  }
}
```

### `POST /internal/v1/workflow-debug-admission-checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-debug-admission-checks`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：Definition 专用只读门禁候选
- 现有操作标识（如有）：`checkWorkflowDebugAdmission`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`DefinitionDebugEvidenceBearer`。 |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |
| `traceparent` | string | 否 | minLength=1；maxLength=256 |
| `tracestate` | string | 否 | minLength=1；maxLength=512 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `workflow_id` | Body | `UUID` | 是 | format=uuid |
| `admission_id` | Body | `UUID` | 是 | format=uuid |
| `evidence_ref` | Body | `Ref` | 是 | minLength=1；maxLength=1024 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.workflow-debug-target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-debug-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-debug-admission-checks HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "admission_id": "00000000-0000-4000-8000-000000000001",
  "evidence_ref": "evidence_ref_demo_001"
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
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "admission_id": "00000000-0000-4000-8000-000000000001",
    "evidence_ref": "evidence_ref_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "employee_id": "employee_id_demo_001",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "scope": {
      "kind": "GRAPH"
    },
    "outcome": "TASK_TERMINAL"
  }
}
```

### `POST /internal/v1/workflow-runtime-authorizations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-runtime-authorizations`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：交接增量候选
- 现有操作标识（如有）：`authorizeWorkflowRuntime`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.workflow-debug-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-runtime-authorizations HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "phase": "COMMAND_DECISION_VERIFY",
  "kind": "CANCEL",
  "decision_ref": "decision_ref_demo_001",
  "command_key": "command_key_demo_001",
  "command_subject_ref": "command_subject_ref_demo_001",
  "task_id": "task_id_demo_001",
  "attempt_id": "attempt_id_demo_001",
  "run_id": "00000000-0000-4000-8000-000000000001",
  "expected_execution_epoch": "1"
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
    "policy_revision": "policy_revision_demo_001",
    "checked_at": "2026-12-26T12:00:00Z",
    "expires_at": "2026-12-26T12:00:00Z",
    "phase": "COMMAND_DECISION_VERIFY",
    "kind": "CANCEL",
    "decision_ref": "decision_ref_demo_001",
    "command_key": "command_key_demo_001",
    "command_subject_ref": "command_subject_ref_demo_001",
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "expected_execution_epoch": "1"
  }
}
```

### `POST /internal/v1/workflow-debug-inputs/read`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-debug-inputs/read`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：交接增量候选
- 现有操作标识（如有）：`readWorkflowDebugInputs`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.workflow-debug-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-debug-inputs/read HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "phase": "INPUT_READ",
  "task_id": "task_id_demo_001",
  "attempt_id": "attempt_id_demo_001",
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "input_snapshot_ref": "input_snapshot_ref_demo_001",
  "run_id": "00000000-0000-4000-8000-000000000001",
  "execution_epoch": "1"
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
    "phase": "INPUT_READ",
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "input_snapshot_ref": "input_snapshot_ref_demo_001",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "execution_epoch": "1",
    "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "contract_profile": "BASELINE",
    "input_values": {}
  }
}
```

### `POST /internal/v1/workflow-release-inputs/read`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/workflow-release-inputs/read`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：W1 正式发布输入只读候选，待联合登记
- 现有操作标识（如有）：`readWorkflowReleaseInput`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`WorkflowReleaseInputBearer`。 |
| `X-Request-ID` | string | 否 | minLength=1；maxLength=128 |
| `traceparent` | string | 否 | maxLength=256 |
| `tracestate` | string | 否 | maxLength=512 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `phase` | Body | `INPUT_READ` | 是 | — |
| `task_id` | Body | `WorkflowRef` | 是 | minLength=1；maxLength=128 |
| `attempt_id` | Body | `WorkflowRef` | 是 | minLength=1；maxLength=128 |
| `run_id` | Body | `UUID` | 是 | format=uuid |
| `workflow_id` | Body | `UUID` | 是 | format=uuid |
| `version_id` | Body | `UUID` | 是 | format=uuid |
| `input_snapshot_ref` | Body | `WorkflowRef` | 是 | minLength=1；maxLength=128 |
| `execution_epoch` | Body | `WorkflowEpoch` | 是 | 正十进制 int64 字符串，语义校验上界。；maxLength=19 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.workflow-debug-target.v1.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.workflow-debug-target.v1.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/workflow-release-inputs/read HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "phase": "INPUT_READ",
  "task_id": "task_id_demo_001",
  "attempt_id": "attempt_id_demo_001",
  "run_id": "00000000-0000-4000-8000-000000000001",
  "workflow_id": "00000000-0000-4000-8000-000000000001",
  "version_id": "00000000-0000-4000-8000-000000000001",
  "input_snapshot_ref": "input_snapshot_ref_demo_001",
  "execution_epoch": "1"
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
    "phase": "INPUT_READ",
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "workflow_id": "00000000-0000-4000-8000-000000000001",
    "version_id": "00000000-0000-4000-8000-000000000001",
    "input_snapshot_ref": "input_snapshot_ref_demo_001",
    "execution_epoch": "1",
    "purpose": "RELEASE",
    "definition_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "manifest_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "input_values": {},
    "material_refs": []
  }
}
```

### `POST /internal/v1/scheduled-task-acceptances`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/scheduled-task-acceptances`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：交接增量候选
- 现有操作标识（如有）：`acceptScheduledTask`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`scheduleCoordinator`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `Idempotency-Key` | string | 是 | minLength=16；maxLength=128 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `plan_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `generation` | Body | integer | 是 | minimum=1；maximum=9007199254740991 |
| `occurrence_id` | Body | string | 是 | minLength=1；maxLength=128 |
| `occurrence_key` | Body | string | 是 | minLength=1；maxLength=128 |
| `target_ref` | Body | `Ref` | 是 | 不可变版本引用；由权威源校验，不能只按名称关联。 |
| `input_ref` | Body | `Ref` | 是 | 不可变版本引用；由权威源校验，不能只按名称关联。 |
| `authorization_ref` | Body | string | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.schedule-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.schedule-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/scheduled-task-acceptances HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "plan_id": "plan_001",
  "generation": 1,
  "occurrence_id": "occurrence_001",
  "occurrence_key": "schedule_occurrence_001",
  "target_ref": {
    "id": "target_001",
    "version_id": "target_v1",
    "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "input_ref": {
    "id": "input_001",
    "version_id": "input_v1",
    "digest": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  },
  "authorization_ref": "authorization_001"
}
```

**响应示例**

```http
HTTP/1.1 202 Accepted
X-Request-ID: demo_001
Cache-Control: no-store
Location: /internal/v1/task-operations/operation_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "operation_id": "operation_001",
    "status": "ACCEPTED",
    "task_id": "task_001"
  }
}
```

### `GET /internal/v1/task-materials`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/task-materials`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：联合评审未冻结
- 现有操作标识（如有）：`listTaskSourceMaterials`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| 见权威接口 | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 见权威接口 | — | — | — | [大树任务协调模块 API 接口详细设计 V1.0（评审稿）](<模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)的对应方法与路径。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/task-materials HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
X-Task-Delegation: <task-delegation>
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
        "version_id": "version_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "name": "示例名称",
        "source_ref": "source_ref_001"
      }
    ],
    "next_cursor": null
  }
}
```

### `GET /internal/v1/artifact-acceptance-decisions/{acceptance_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/artifact-acceptance-decisions/{acceptance_id}`
- 原文归属：2. 宿主 API 清单
- 所属模块：任务协调
- 契约状态：联合评审未冻结，成果服务专用只读
- 现有操作标识（如有）：`getArtifactAcceptanceDecision`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`artifactAcceptanceDecisionRead`。 |
| `traceparent` | string | 否 | 可信上游合法上下文可接续；桌面、自报或无效上下文不作父链，由可信入口重建；不是权限或幂等依据 |
| `X-Request-ID` | string | 否 | 可信同步链透传；独立异步请求另生成。 |
| `tracestate` | string | 否 | 只与可信 traceparent 一起使用。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `acceptance_id` | Path | `AcceptanceId` | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.task-coordination-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.task-coordination-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/artifact-acceptance-decisions/acceptance_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
traceparent: demo_001
tracestate: demo_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "acceptance_id": "acceptance_001",
    "status": "UNKNOWN",
    "decision": null
  }
}
```
