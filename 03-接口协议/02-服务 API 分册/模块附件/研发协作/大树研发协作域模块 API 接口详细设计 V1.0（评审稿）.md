# 大树研发协作域模块 API 接口详细设计 V1.0（评审稿）

本分册为 `dashu-rd` 同宿主研发域唯一字段正文。仅设计候选，不改变公开 V1.0.10；项目管理、任务、审批、Git、成果各保留唯一权威。遵循[领域公共约定](<../../大树领域服务 API 公共约定-正式版-V1.0.md>)及[宿主路由目录](<../../大树研发协作服务 API 接口详细设计-正式版-V1.0.md>)。首期单仓，集中索引、独立 CI 延期。

## 1. 共同规则

私有基址 `/internal/v1`，可信身份、租户环境与动作验权；BFF 传可信员工委托。写入携带 Idempotency-Key，重放先重新验权，同键异参 409002；未知结果按原键原参恢复。响应为 `{code,message,data}`；201 带可读 Location。`id`、`Ref`、`digest`、`time` 沿用公共约定；`Ref` 含 id、version_id、digest。`commit_sha` 为 Git 权威确认的完整对象 ID，不接受分支名替代。以下未标可选字段均必填非空；不可变绑定不覆盖，历史读取须重新验权。

## 2. 规格绑定

### POST /internal/v1/requirements/{requirement_id}/spec-bindings

调用方：受信 BFF（规格维护者）、获准只读分析协调方。创建前核验当前需求版本和项目修订、原主线及项目资源关系；以可信来源回读每个 Ref。首期报文：

| 字段 | 类型 | 含义 |
|---|---|---|
| requirement_version_id | id | 不可变需求版本 |
| requirement_revision | positive_int | 当前需求修订 |
| task_id | id | 原研发主任务 |
| spec, design, tasks | Ref | 规格、方案和实施计划的不可变成果引用；tasks 不是执行子任务 |
| evidence | Ref[] | 影响证据，可为空但不能代替责任范围 |
| primary_service_ref | id | 当前主责 SERVICE |
| repository_id | id | 获准 CODE 对应 Git 仓库，须核对登记映射 |
| baseline_commit | commit_sha | 仓库确切基准 |
| paths | string[] | 明确的拟修改范围，非空 |
| review_scope_ref | Ref | 影响与实际责任范围的不可变清单 |

201 返回上述字段及 `binding_id:id, requirement_id:id, binding_digest:digest`；Location 指向下述 GET。权威计算完整绑定摘要（规范化字段、路径排序去重及 Ref），相同完整绑定在同需求版本与主线下唯一；换版、基准、范围或规格变更建立新绑定，不覆盖旧批准。任务中心必须用不可变绑定 ID/摘要及当前项目事实审批和派发。创建不批准、不启动执行。建绑定与换版并发时旧绑定只能保留历史；后续受理、批准消费与写仓前必须再次核验当前权威。

### GET /internal/v1/requirements/{requirement_id}/spec-bindings/{binding_id}

BFF、任务中心、审批服务按当前授权读取；200 返回上述完整绑定。同一需求和规格 Ref 可能存在多个不同绑定，禁止按规格名称、最新时间或单独 spec Ref 猜测。不存在或不可见 404001，依据当前动作判断旧绑定不可放行；旧记录可获准历史读取。

## 3. 研发追溯

### POST /internal/v1/requirements/{requirement_id}/trace-relations

调用方仅为获准的任务、审批、交付或成果权威服务，按事件类型授权，不要求人重新录证。正文如下：

| 字段 | 类型 | 约束 |
|---|---|---|
| source_event_id | id | 按可信源、租户、环境唯一；来源从认证取得 |
| requirement_version_id, binding_id, task_id | id | 精确绑定原需求、规格及主线 |
| delivery_round | positive_int 或 null | 交付类必填，评审前事件为 null |
| attempt_id | id 或 null | 执行事件必填；非执行事件为 null |
| relation | object | `{kind,ref,evidence_ref?}`；kind 为 TASK/APPROVAL/COMMIT/PR/CHECK/TEST/ARTIFACT/ACCEPTANCE；证据类须有可读不可变 Ref |
| occurred_at | time | 源事件时间，不作为排序裁决依据 |

200 返回已登记原关系和 `source_event_id`；同源事件同内容返回原关系，异内容 409002。验证源对象、绑定及轮次与代次；历史迟到事件可入历史，不推进当前阶段。交付 Commit/检查引用还须核对仓库、ref、commit SHA；不能凭摘要认定通过。未知写重放原请求；不写任务或审批状态，不新增交付事实副本。

### GET /internal/v1/requirements/{requirement_id}/traceability

私有扩展查询：`requirement_version_id?:id, delivery_round?:positive_int, binding_id?:id`；省略时依据项目、任务权威确定当前对象，不选最新时间。显式历史查询须验权；歧义 409001。200 返回 `requirement_id, requirement_version_id, binding_id|null, task_id|null, delivery_round|null, spec:Ref|null, evidence:Evidence[], task_ids:id[], approval_ids:id[], completeness:NOT_READY|INCOMPLETE|COMPLETE, missing_kinds:string[]`。每条证据附 `binding_id, delivery_round, attempt_id`（不适用为 null）；Evidence 原字段 kind/ref/digest 保留。无规格为 NOT_READY；已确认缺项为 INCOMPLETE；授权或必要权威未知返回对应 503，不伪造缺项、空证据或 COMPLETE。敏感项按源权限过滤，不能安全分割则拒绝，不泄露无权项数量。COMPLETE 仅表示当前适用证据齐备，不代表审批通过或验收关闭。

Evidence 私有 kind 沿用公开 COMMIT/REVIEW/TEST/ACCEPTANCE/ARTIFACT/DEPLOYMENT（INDEX 仅历史），PR 的评审证据投影 REVIEW，CHECK 的测试类事实投影 TEST，其他检查不得冒充测试；任务和审批关系分别投影 ID 列表，不能凭关系类型生成证据。公开数组各至多 100，超限不能宣称全集或用于验收放行；候选私有扩展分页待联签。公开 `getTraceability` 仍按 V1.0.10 固定 Schema 投影；不能表达无规格或无法安全完整投影时返回已有状态冲突或依赖错误，不制造 Ref。新增查询字段与扩展返回仅私有候选，公开增量另行冻结。验收提交由项目管理按本接口当前证据及各权威回读构造输入，员工不重复填证。

## 4. 验收条件

同规格不同仓库/范围必须明确区分；错版本、解绑、撤权及旧批准不能派发。验证同源事件重复与乱序、跨轮次或错 Commit、Git 检查未知、合法分支验收及依赖 MR 的仓库；当前证据与历史严格隔离。仅项目管理启用时无需调用本域。不改变既有公开接口、不登记生产路由；联签后同步机器可读契约及测试。
