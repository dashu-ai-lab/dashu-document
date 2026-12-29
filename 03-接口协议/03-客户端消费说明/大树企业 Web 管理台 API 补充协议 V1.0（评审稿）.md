# 大树企业 Web 管理台 API 补充协议 V1.0（评审稿）

**文档状态：V1.0 评审稿（2026-12-26；目标接口，待 Identity、控制面、权限域及目录权威联合评审）。** 只补 M0/M1 缺口；不改变已审核的 P0-BG、桌面 Bearer 线规或任何生产开放状态。目标宿主为现有控制面与 Identity，接口版本为 `/api/v2`、`/api/v1/identity/web/*` 与 `/internal/v1`；按[归档索引](<../../归档索引.md>) 的四层编排，本文位于 ③ 客户端消费说明层。

> **文档性质与格式标注：** 本文按联合评审需要登记「目标契约候选」，字段、Schema 与路由的唯一候选来源是 §5 所列两份 `openapi.web-admin-target.yaml`；正式字段及报文字典仍归 ① 控制面／身份协议与 ② 服务 API 分册，本层不另设正式字段或路由，不作为第二套契约，也不因候选登记表示接口联签、真实联验或生产放行。「逐接口定义索引（原目录条目展开）」仅作导航，不代替详细规格；§3.1 的 4 项内部目录操作按 §5 属 M1-B 待权威验证，暂不入该索引，随对应 OpenAPI 按同一体例补齐。

## 1. 基线与通用协议

依据[总体技术方案 V3.5](<../../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>) §2.5、§11.3、§14.11、[控制面 API 协议](<../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>) 01–03 和领域操作、[身份认证 API 协议](<../01-平台权威契约/身份认证服务 API 协议-正式版-V1.md>) §1A。新增操作由现有控制面承接，不建 Web 专用 BFF 或业务库；目录事实由 Identity 对接获准的企业目录，权限域在线判权，不建立第二组织权威。

公共业务响应沿用 `code/message/data`（成功 `0/success`），`X-Request-ID`、`Cache-Control: no-store`；所有 GET 无正文。ID 为 1–128 字符、`^[A-Za-z0-9_.:-]+$`；时间为 UTC RFC3339；显示名 1–256 字符。新增字段、动作和路径均为候选登记，不代表已有部署。拒绝未知或重复查询参数。浏览器不得传操作者、租户或环境来扩大范围。业务下游调用通过可信控制面服务身份与受众绑定的当前员工委托；不得透传 Cookie、CSRF、桌面令牌或自报权限范围。仅 Identity 的 Web 验真及委托签发接收入参所需的结构化会话秘密，不透传原始 Cookie 头。

## 2. M0：Web 接入及管理准入

### 2.1 已有会话操作的接入约束

浏览器 Identity 原六条路由保留，新增一条关联初始化。管理域名入口及 BFF 只接受 Web Cookie，带 `Authorization` 拒绝 `400003`（含混用），不回退到桌面 Bearer；桌面部署入口不启用 Web 分支。01 环境接口可匿名；登录后管理台只调用 `GET /api/v2/admin/access` 取得当前员工和可见模块，不调用桌面 `GET /api/v2/me`。初始化和登录启动校验精确 HTTPS Origin，不要求尚未发放的 CSRF；厂商 GET 回调仅走专用事务检查。续期、退出及已启用的业务写由入口验 Origin、Identity 验当前 CSRF；GET 无业务写副作用。

**唯一 Web 目标 Cookie 线规（待联合签审）：** `__Host-dashu_web_browser` 为稳定浏览器关联、`__Host-dashu_web_tx_<transaction_ref>` 为单次登录事务、`__Host-dashu_web_<family_ref>` 为分族会话。`__Host-dashu_web_` 分族名只匹配 32 位小写十六进制后缀，保留名不匹配；事务后缀同规则。所有 Cookie 设置 `Path=/; Secure; HttpOnly; SameSite=Lax`，无 Domain。关联值和族句柄是不透明秘密，关联本身不是身份；Cookie 和 CSRF 不转发至业务下游。

- `POST /api/v1/identity/web/browser-initializations`：无 Query/Body；精确 Origin，返回 `204`。无关联且没有残余管理 Cookie 时建立服务端关联并设置关联 Cookie；已有有效关联时不发新 Cookie；失效关联或残余 Cookie 返回 `409001`，明确引导清站点 Cookie 后重新登录，不自动选旧族。初始化由同源跨标签独占锁串行，持锁至响应处理完成；不支持该能力、初始化结果未知或关联超限时不启动登录。服务端安全仍不依赖锁：回调、续期、验真都要求匹配当前有效关联，关联不一致不得验出任何旧身份。已有有效关联的普通登录、回调、续期、退出均不改写该 Cookie。
- 登录启动绑定关联和单调登录序号，独立事务 Cookie 与该次 state 匹配。回调只消费关联下最新且仍有效的事务，原子切换当前族，废止原族，随后只设置新族 Cookie 并清该次事务 Cookie；旧回调不清理新事务。只验当前族当前代；退出撤销当前族，只清该族 Cookie；迟到旧族响应即使写回浏览器也不能覆盖或激活新族。废弃 Cookie 仅按已确认不可复活的名称限量清理。重复保留名、重复族名、超 8 个族/事务 Cookie（合计）或管理 Cookie 合计超过 8 KiB 返回 `400003`，不降级。外部回调仍遵循安全错误页规则。
- `POST /internal/v1/identity/web/session-verifications`：只接登记 BFF mTLS。以 `browser_handle:secret` 和 `session_candidates:[{family_ref:id,session_handle:secret}]` 替代单 `session_handle`；候选限 8 项，BFF 仅按固定 Cookie 名语法提取、不能挑选身份；保留 `environment_ref`、`tenant_id`、`operation=READ|WRITE`，`WRITE` 必填 `csrf_token` 与 `expected_web_context`、`READ` 不接受 `csrf_token`；`READ` 须带 `expected_web_context`，仅首次 `admin/access` 的 READ 可带 `initial_admin_access:true` 显式省略，Identity 只接受登记 BFF mTLS 对端与该次准入请求绑定后核验该标志，不接受客户端自报。其他 READ 省略按 `400002`、非法组合按 `400003`。Identity 权威选择当前族与代并核对成员状态，返回稳定员工、租户、环境、`expires_at` 与 `web_context`。验真不是管理授权，也不授业务委托。

#### 2.1.1 页面会话上下文绑定（仅 Web 候选）

- Identity 为每个正式登录会话族生成独立不透明 `web_context`（固定 32 位小写十六进制），绑定同一浏览器关联、族、员工、租户及环境。同族续期保持不变，每次正式登录换值（含同员工重新登录）。它不是 Cookie 名后缀、会话句柄、CSRF、身份声明或凭证；不能凭它验出身份。浏览器只在当前页内存持有，不写入 URL、持久存储或日志。
- 全新管理壳首次进入允许不带 `X-Web-Context` 请求 `GET /api/v2/admin/access`，成功在同名响应头返回本次已验真并获准的上下文。已建立上下文的页面刷新准入时须带旧期望值；真正重载或用户明确重新进入时才可启动新页面上下文，且不恢复旧表单、旧确认或待发请求。`GET /session`、续期、退出及所有已启用的受保护业务请求必须携带该头；公开环境、连接发现、关联初始化、登录启动和回调不使用该头。候选不新增路径。
- Identity 先按当前 Cookie 核验成员、族和代，再比较期望上下文；BFF 从单一头解析 `expected_web_context` 送内部验真，不能从 Cookie 猜值或用新值替换。只有受信 BFF 为首次 `admin/access` 发起的 READ 验真可带 `initial_admin_access:true` 省略 `expected_web_context`，Identity 以登记 BFF mTLS 对端与该次准入请求绑定核验该标志，成功返回 `web_context`；其他 READ 省略按 `400002`、非法组合按 `400003`。BFF 对该请求的 Check／投影委托均使用验真返回的同一上下文；其他请求的验真及全部委托签发均须匹配原期望。委托仍绑定当前族及代并按 §2.4 在线核验；不会把页面头转发给领域服务。比较须在返回 CSRF、签发委托、续期／退出提交之前完成，续期与退出以当前族和代的原子条件校验；不主张跨域已受理业务写可回滚。
- 必填头缺失 `400/400002`；重复、格式错误 `400/400003`；Cookie 已验证有效但请求携带的页面上下文已失效或不匹配，返回 **`409/409003`（Web 候选：页面会话上下文已变更）**，不返回新员工、上下文或 CSRF，不设置或清理 Cookie，不产生业务副作用。无效或过期 Cookie 仍为 `401001/401002`；同族当前 Cookie 下 CSRF 错误仍按 `403001`。`409003` 不混用浏览器初始化、业务状态冲突 `409001` 或幂等冲突 `409002`，已按[平台统一错误码规范 V1.2](<../../02-约束与规范/05 - 平台统一错误码规范 V1.2.md>) 登记为 Web 候选同步业务拒绝（HTTP 409），登记不等于该分支已联签或启用。
- 客户端遇 `409003` 清本页受权数据、表单、待发队列和退出意图，并丢弃该页面代次迟到响应；不自动拿新上下文或新 CSRF 续办。对已经发送、结果未知的业务命令只保留原查证标识，不重放旧动作；由当前获权用户明确发起只读查证。重新进入后必须重新核对并确认新业务意图。跨标签变化通知仅可帮助更快清屏，不代替服务端比较。

### 2.2 新增 `GET /api/v2/admin/access` · getAdminAccess

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/admin/access`
- 调用方：有效企业 Web 会话。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Web-Context` | `WebContext` | 否 | 仅全新管理壳首次入壳可省略；已绑定页面须带原值，缺失 400002、重复或格式错误 400003、不匹配 409003，不返回新上下文或 CSRF。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 机器契约未声明显式请求参数。 |

**响应约定**

成功 `200`：`X-Web-Context` 响应头必填，取本次 Identity 验真返回的上下文；`data` 不变。已有页面带同名期望头时只校验、不切换。

**行为与补充说明**

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

无 Path、Query、Body。

候选权限动作 `admin.access` 由权限域登记，独立于 `identity.me`；

无默认员工或管理员角色授权。

控制面先通过 §1A 验真，再在线核验该环境的 `admin.access` 准入动作；

准入允许后按已启用业务路由计算管理能力投影。

没有进入资格返回 `403001`，即使 `/api/v2/me` 成功也不得显示管理壳。

必要权威不可用返回 `503002`。

准入只取决于当前有效企业 Web 会话及 `admin.access` 的在线允许判定，不要求存在已开放业务页面。

M0 或其他批次没有可用管理页时仍返回 `200`，仅允许进入空管理壳，不授予任何业务权限。

```json
{"code":0,"message":"success","data":{"employee_id":"employee_12","pages":[]}}
```

`data` 仅含 `employee_id:id`（取自本次 Web 会话验真）和 `pages:string[]`（必填、去重，可为空）。

候选页面键：`overview`、`resources`、`approvals`、`releases`、`authorization`、`directory`；

首批 M1-A 只评估 `resources`、`approvals`、`releases`。

不返回角色、动作列表或策略版本；

策略版本只在服务端用于一致性核对。

每次业务调用仍验当前 `admin.access` 与具体动作和对象；

禁用管理台不撤销独立桌面权限。

权限映射：准入调用权限域 `authorization/check`，`subject_ref` 为当前 `employee_id`，`object_kind=ADMIN_CONSOLE`、`object_ref=environment_ref`、`action=admin.access`，租户/环境由可信委托绑定，`scope={}` 表示不附加项目筛选，不授全租户数据权限。

投影复用 `authorization/capability-projections`，取同一主体、环境和当前策略版本，与已启用路由及下表取交集。

检查和投影版本不一致或依赖未知时返回 `503002`，不拼装旧结果。

准入检查明确拒绝才返回 `403001`；

检查允许但投影与部署白名单交集为空时返回 `200`，`pages=[]`。

M0 固定返回 `pages=[]`，不调用能力投影；

存在已启用业务路由时仍按上述同版本规则取得投影，仅返回开放且获准的页面键；

未知结果不得伪装为空集。

详情动作仍检查具体对象。

页面可见性不授该页其他动作。

| 页面 | 最小入口动作（任一已启用且获准才展示） |
| --- | --- |
| `overview` | `admin.overview` |
| `resources` | 控制面 43 或 45 登记动作 |
| `approvals` | `approval.list` 或 `approval.read` |
| `releases` | 发布绑定列表／详情 61、63，或既有发布操作列表／详情 72、73 的登记动作；仅查证获准的 SKILL/PUBLISH |
| `authorization` | 80、84、89 的登记动作 |
| `directory` | `directory.organizations.read` 或 `directory.employees.read` |

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /api/v2/admin/access HTTP/1.1
Host: example.invalid
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
X-Web-Context: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "employee_id": "employee_12",
    "pages": []
  }
}
```

### 2.3 Web 方法与业务用途白名单

| 批次 | 候选允许项（按控制面编号锁定实际方法和路径） |
|---|---|
| M0 | 已登记 Web Identity 会话路由及关联初始化；控制面仅 01 和 `GET /api/v2/admin/access`；桌面 02 不进入 Web 白名单 |
| M1-A 最小闭环 | 43/45/49/51 资源读，44 登记及初稿、50 已有资源新增候选、52/53 编辑及封存，76/77/77A/78 治理审批，61/63/72/73 发布绑定与回执读；仅 §2.3.1 选定的 SKILL/PUBLISH，待联合签审。52/53/78 保留各自强 ETag；不要求从 Web 执行发布才能查证已有权威回执 |
| M1 条件开放，默认关闭 | 03 概览、54 关系、80/82/84/86/89 权限读、§3 目录；46 编辑资源元数据、69–71 发布预览/送审/执行、74 对账、75 封禁及 85/87/88/90/91 授权治理分别验收。发布执行、封禁、授权撤销的证据不能由最小闭环替代 |
| M2 待独立评审 | 工作流模板/版本、流程实例、任务、事件的受权只读观测；未通过独立评审前不加入实际白名单 |

**本阶段管理台不做任务执行入口。** 不开放业务流程发起、工作流试跑/运行、普通或自主任务提交、计划/定时/事件触发配置，以及派发、重试、重派发、继续、取消、领取或续租；不开放模型调用、执行委托签发或兑换。禁止通过通用命令、代理、批量操作、治理审批或发布接口变相触发这些动作。76/77/77A/78 只允许已登记的治理对象和动作；凡审批通过会启动/恢复业务流程、工作流或任务的，不在 Web 决策范围，审批域按权威对象与动作拒绝，不按浏览器传入标签放行。资源送审、治理审批和发布回执读取不是任务发起；治理发布若有启动业务执行的副作用，不纳入 Web 开放范围。

网关与 BFF 默认拒绝未登记方法＋路径；BFF 和领域权威再检查用途、资源类型、动作和对象，不以 HTTP 方法单独分类（例如发布预览是 POST，但有独立开关）。未开放方法按通用路由规则处理；已开放但动作无权为 `403001`，对象不可见 `404001`。白名单及首个资源类型未签审前不转为上线配置。

### 2.3.1 首批开发范围与唯一权限登记

决策：M1-A 仅选 `SKILL`（已登记的不可变技能包及运行时引用），复用 `SkillDetails`，不新建资源类型或上传、构建、试跑接口。相比 SERVICE/CODE 的流水线关系、WORKFLOW 的执行语义，首批只验证静态资源治理和既有发布事实查证。实际包与来源必须由现有资源权威确认；无可用制品则阻断对应动作，不能伪造包。其他类型不开放。

| 对象及用途 | 操作编号 | 权限动作（沿用控制面） |
|---|---|---|
| SKILL 资源 | 43/44/45 | `resource.list` / `resource.create` / `resource.read` |
| SKILL 版本 | 49/50/51/52/53 | `resource.version.list` / `resource.version.create` / `resource.version.read` / `resource.version.edit` / `resource.version.seal` |
| SKILL 发布治理审批 | 76/77/77A/78 | `approval.list` / `approval.read`（77A 还须满足原输入字段权限） / `approval.decide` |
| SKILL 既有发布绑定及发布操作查证 | 61/63/72/73 | `binding.list` / `binding.read` / `release.operation.list` / `release.operation.read` |

审批仅允许发布域创建的 SKILL `PUBLISH` 治理审批（77A 原发布输入分支、权威发布绑定及锁定计划反向确认资源类型、版本及用途）；不新增审批业务动作或输入 Schema。登记审核若为前置条件须走既有已验收治理入口，不强行纳入 Web 77A。Web 只办理既有 `APPROVE` / `RETURN` 决议，不自动消费批准、不激活绑定、不触发任务；发布须另由已授权的既有入口独立发起，若现有审批通过会自动执行则该对象不准入。若权威不能证明上述关联则拒绝，禁止只按客户端 action 或名称匹配。发布查询仅允许关联 SKILL 的绑定及 `PUBLISH` 操作，不查通用任务 operation。列表由各权威在授权与用途过滤后分页；详情、输入快照及写入复核相同谓词。不支持权威过滤就关闭对应操作，不能让 BFF 事后删页。版本修改、封存与决议仍执行原强 ETag、幂等及审批条件。

权限登记只保留一份受版本控制的逻辑清单：上述编号展开方法/路径、受众服务、动作、READ/WRITE 和对象用途，公开准入路由直接引用权限域受限查询登记：始终调用 Check，仅在存在已开放业务路由时调用能力投影；不从公开路由动作推导下游委托。`admin.access` 是 Check 的被检查动作，不是可签发用途；不登记 Web `identity.me`。01 匿名无委托。向权限域签发的委托动作分别为 `authorization.check`（仅允许检查当前员工的 ADMIN_CONSOLE/admin.access）、`authorization.capability-projections`（仅当前员工与环境）；二者均为 READ，只读 POST 不要求业务写 CSRF。它们是服务调用用途，不是新增员工授权动作。领域业务服务自身的下游判权沿已有可信服务调用机制，不向其他受众转发 BFF 委托。具体部署服务 ID 由已有服务身份配置映射，不把环境地址写进权限动作，不新增动态策略 DSL。Identity 签发、BFF 路由、网关方法白名单及领域用途检查按同一登记版本核对；领域仍在线判权。`ADMIN_CONSOLE`/`admin.access` 由现有权限域受审计的管理员授权机制授予已入驻有效员工，可沿用原角色/绑定；首个管理员经现有受控初始化机制授予，不通过 Web 自助提权，不以身份连接或邮箱名单替代权限事实；没有合法初始授权路径时管理台保持关闭。无需创建 Web 专用角色库、权限缓存或数据库。

M1-B 条件扩展：目录、治理概览、资源元数据编辑、发布执行、授权与撤权均默认关闭且分别验收；不是 M1-A 前置，也不将 A 通过视为总体 §14.11 全部通过。M1-A 不提供概览首页、组织树或全局搜索；只需资源、审批、发布查证三个入口。权限域无法提供受权目录集合时不为此扩建目录或权限平台；概览不能以列表遍历替代权威统计。明确取舍：减少首批依赖和维护面，牺牲首批组织导航和统计完整性，在对应权威能力通过后按原协议逐项启用。

### 2.4 管理业务委托（新增两项 Identity 内部操作）

| 操作 | 请求 | 成功 `data` |
|---|---|---|
| `POST /internal/v1/identity/web/admin-delegations` | §2.1 Web 验真的同形 JSON（含实际读写与 WRITE CSRF），`expected_web_context` 始终必填、不接受 `initial_admin_access`；另含 `audience:id`、`action:id` | `{delegation:secret,audience:id,action:id,expires_at:time}` |
| `POST /internal/v1/identity/web/admin-delegation-verifications` | `delegation:secret`、`action:id`；仅登记的受众服务以 mTLS 调用，受众从可信连接确定 | `{employee_id:id,tenant_id:id,environment_ref:id,audience:id,action:id,caller_service_id:id,expires_at:time}` |

签发只允许登记 BFF mTLS 调用；Identity 重新验当前族、当前代、成员、受信租户/环境及受众×动作×读写登记。该签发用于安全地传递员工身份，不代替 `admin.access` 或对象授权；权限域的准入检查及投影同样使用针对该服务的专用委托，不依赖准入结果先行存在。受众登记用实际部署服务与逻辑领域动作绑定，资源管理宿主内资源和发布动作分别限定。BFF 发往业务下游时重建 `Authorization: Bearer <service_token>`（既有服务认证负责取得和校验该接收方的服务凭据）及 `X-Admin-Delegation: <delegation>`；不接受客户端传入同名委托，不透传 Web 凭据。逻辑域分别使用各自受众和动作，不转用后台执行凭据。

委托为不透明短期引用，期限上限 30 秒且不得超过当前会话；与 BFF 调用方、受众、动作、主体、租户、环境、会话族及代次绑定。签发时 Identity 从已认证的 BFF mTLS 对端及服务身份登记提取规范化 `caller_service_id`（稳定服务身份 ID，不是证书序列号），绑定到委托，不接受请求自报。下游先认证该次业务入站连接并校验服务 Bearer 与可信 mTLS 对端属于同一登记 BFF，保留该连接解析出的规范化服务身份；再以自身登记 mTLS 身份向 Identity 验真，本地确定 `action`。Identity 以受众服务的可信连接确认受众，成功回执原样返回签发时绑定的 `caller_service_id`，不将验真调用方误作原 BFF。下游在进行对象授权、返回受保护数据或受理任何业务写入之前，必须将回执的 `caller_service_id` 与该次业务入站连接解析出的 BFF 身份精确比较，同时核对受众、动作、租户和环境；缺字段或不合规回执按 `502001` 拒绝，身份登记或权威不可确认按 `503002` 拒绝。禁止以 HTTP 自报头、浏览器字段、转发的证书文本或其他请求的身份替代该连接证据；验真成功不允许跨请求复用。错受众/调用方/动作或成员明确停用拒绝 `403001`，失效与已确认过期分别按 `401001/401002`，必要权威未知 `503002`。切换/退出/轮换后旧委托不得用于新请求；已被权威域受理命令使用原回执规则，不因委托失效自动撤销或重交。两条内部 POST 仅签发与只读验真，不持久化业务事实、不带业务幂等键。凭据不得进入日志、缓存或浏览器。

## 3. M1：目录读取（新增四项对外操作）

| 方法及路径 | 查询 | 成功 data | 候选动作 |
|---|---|---|---|
| `GET /api/v2/admin/organizations` | 可选 `parent_org_id`、`root_only`、`employee_id`、`q`、`cursor`、`limit`；前三者至多传一项 | `Page<Organization>` | `directory.organizations.read` |
| `GET /api/v2/admin/organizations/{org_id}` | 无 | `Organization` | `directory.organizations.read` |
| `GET /api/v2/admin/employees` | 可选 `org_id`、`q`、`cursor`、`limit` | `Page<Employee>` | `directory.employees.read` |
| `GET /api/v2/admin/employees/{employee_id}` | 无 | `Employee` | `directory.employees.read` |

四项均要求企业 Web 准入及当前查询权；目录选择权不等于角色绑定、授权或撤权写权限。`parent_org_id` 查直接子组织，`root_only=true` 仅查目录中的真实根组织（隐藏父级不视为根；其他取值拒绝），`employee_id` 查该员工的可见直接组织关系。员工按指定组织查直接成员，不隐式包含下级。成员关系须同时满足端点可见和关系可见，过滤对象不可见按 404，不以空列表掩盖。省略范围表示全部当前可见对象，不是整个租户。`q` 为非空 1–128 字符、去首尾空白后按显示名不区分大小写包含匹配；不搜索手机号、邮箱、外部身份 ID。`limit` 整数 1–100 默认 50，`cursor` 不透明 1–2048 字符。按稳定 ID 升序分页，员工去重。游标绑定当前主体、会话、环境、规范筛选、上次已返回的稳定 ID、查询可见集合的目录/权限版本、截止时间（自首屏起 5 分钟，不续期）；版本改变或过期 `400003` 并从首屏重查。比较的是同一查询可见范围的版本，不使用全租户同步序号泄露无权对象变化。每页先重新验动作与过滤对象权限，再验游标和版本，授权后按稳定 ID 取下一页；权威无法证明版本或新鲜度时返回 `503003`，授权依赖不可确认返回 `503002`。不通过游标授予权限。不返回无权总数。

| Schema | 必填字段及约束 |
|---|---|
| `Organization` | `org_id:id`、`display_name:string`、`parent_org_id:id|null`（根或父级不可见均 null，禁止泄露）、`status:ACTIVE/INACTIVE` |
| `Employee` | `employee_id:id`、`display_name:string`、`status:ACTIVE/INACTIVE`、不内嵌组织数组；完整可见关系通过组织列表 `employee_id` 分页读取 |
| `Page<T>` | `items:T[]`（不超过 limit）、`next_cursor:string|null`（末页 null）、`source_revision:id`、`observed_at:time` |

详情返回对应对象并附同名 `source_revision`、`observed_at` 字段。状态来自当前目录权威；不是登录会话状态或业务授权。员工接口只列已具有平台稳定员工映射的可见成员；未入驻人员不展示、不自动建档，不把目录供应商 ID 当作员工 ID。`source_revision` 是该调用者可见结果的非空不透明版本，不暴露厂商同步号；`observed_at` 是权威确认目录快照有效的时间。派生字段与响应必须基于同一可见版本。停用已入驻员工可供有权者查证，但不能授予新权限；授予时仍需由权限域重新核验成员资格。查询组织或员工不可见与不存在均为 `404001`（过滤 ID 同理）；无动作权限为 `403001`。权威不可达、无法确认新鲜度或权限时失败关闭，不返回缓存正向结果；目录同步时间不能冒充本次在线核验时间。首期仅查，不维护企业原生组织关系。

### 3.1 下游目录线规

新增候选 `GET /internal/v1/identity/directory/organizations`、`GET /internal/v1/identity/directory/organizations/{org_id}`、`GET /internal/v1/identity/directory/employees`、`GET /internal/v1/identity/directory/employees/{employee_id}`。仅登记控制面 mTLS 与该服务受众的服务凭据、当前员工委托。查询、响应及错误沿用 §3；可信主体及租户由凭据核实，目录读取服务与权限域在线核对具体可见对象及关系后才分页，不得先取全租户分页再由 BFF 过滤。凭据按 §2.4，Identity 对自己签发的目录委托在进程内验真，仍将绑定的 `caller_service_id` 与本次目录请求的可信 BFF mTLS 对端及服务 Bearer 身份按 §2.4 核对，不能因本地验真省略原调用方检查。当前授权范围由权限域按可信操作者、组织及关系事实提供；不得递归回调同一面向 BFF 的目录接口。双方须验证能在读取有界页前完成可见集合约束；没有受权查询路径或权威新鲜度证明时保持关闭，不退回全租户扫描。BFF 仅规范转换，不存目录表；Identity 只读取已核验且可确认当前性的目录事实，目录供应方及同步协议不在此新增。

## 4. M1：治理概览下游补齐

沿用 `GET /api/v2/admin/overview` 03 的无 Query、无 Body 和原 Overview 字段。03 在 Web 分支由管理域名的 Cookie-only 接入取代正式 03 的桌面 `Authorization: Bearer` 请求头（§2.1），并按 §2.1.1 携带 `X-Web-Context`；原无 Query／Body、Overview 字段、错误映射与分片状态不变，桌面正式契约及开放状态不变。该分支属 M1 条件开放、默认关闭，未登记进首批 Web 目标 OpenAPI。首期只显示当前授权范围，不承诺组织筛选；下钻只有在原列表接口能表达同一计数口径与权限时才启用。独立候选下游读操作如下（路径待所属领域确认，不是浏览器接口）：

| 方法及路径 | `data` 必填字段 | 计数口径 |
|---|---|---|
| `GET /internal/v1/resources/admin-summary` | `resource_count`、`as_of` | 以 43 默认列表的受权集合按资源 ID 去重，不因分页限额缩减 |
| `GET /internal/v1/approvals/admin-summary` | `pending_review_count`、`as_of` | 以 Web 76 的受权治理审批集合过滤 `PENDING` 且 `expires_at > as_of`，按审批 ID 去重；不计任务运行审批 |
| `GET /internal/v1/admin/binding-summary` | `pending_release_count`、`reconciling_count`、`published_count`、`as_of` | 仅当前环境受权发布绑定。前两项只看当前绑定代次且权威确认尚在处理的 `PUBLISH` 操作，并分别按绑定 ID 去重：待发布 `AUTHORIZING/QUEUED/APPLYING/VERIFYING`，对账中 `RECONCILING`；同一绑定两类并存时只计对账中。已发布按当前 `active_version_id` 非空且 `blocked=false` 计数，不以历史 `SUCCEEDED` 替代；可能与进行中升级重叠，三项不得相加读作总数 |

下游无 Query/Body，按 §2.4 验证委托及对应领域对象范围。计数为整数 0–9007199254740991；`as_of:time` 取权威计算所用读视图的时间，禁止用 BFF 收包时间填充。原 03 `shards` 固定对应 `resource`、`approval`、`delivery`：成功 `AVAILABLE/as_of/0`；确认无权 `UNAVAILABLE/null/403001`；未接入或必要依赖故障 `UNAVAILABLE/null/503003`；上游不符合契约 `502001`、超时 `504001`，同样标为不可用。不可用分片的所有关联计数为 null；只有经授权且证实为空才为 0。全局会话、准入和授权依赖错误按原 HTTP 返回，不包装成分片可用；若只分片失败仍按 03 回分片状态。所有分片独立，不承诺跨域原子快照。仅当原列表能表达同一对象类型、范围和状态谓词时开放下钻，不保留一个与计数不一致的入口。组织筛选待后续独立契约，03 仍无 Query。

## 5. 错误、恢复及验收

新增读接口公共错误：400001 结构错误、400002 缺必填字段或请求头（含 `X-Web-Context`）、400003 参数、游标或请求头值不合法、401001 无效会话、401002 确认过期、403001 已确认越权、404001 对象不存在/不可见、409003 页面会话上下文已变更（Web 候选，见 §2.1.1）、429002 限流、500001 内部错误、502001 上游契约错误、503002 身份/权限依赖不可用、503003 必要依赖不可用、504001 超时（按正式控制面错误映射）；`409003` 按统一错误码规范 V1.2 的 2026-12-28 增补登记，登记不等于该候选分支已启用。Cookie 分支不返回 Bearer 挑战；405 无正文含 Allow 并遵循通用路由头。所有新增读操作无幂等键、无条件写头。目标总截止 10 秒、请求量上限 64 KiB，逐跳预算联合评审，不宣称生产承诺。

- M0 准入验收：有效企业会话且 `admin.access` 允许、业务路由全部关闭时返回 `200` 和 `{employee_id,pages:[]}`，且不调用能力投影；进入空壳后直调业务路由仍拒绝。无准入权返回 `403001`，不返回员工 ID 或页面；管理域名直调桌面 `/api/v2/me` 不受理，Identity 不接受以 `admin.access` 作为委托签发用途。身份或权限权威未知按既有错误规则失败关闭。M1 投影明确为空仍允许进入空壳，投影未知或版本不一致返回 `503002`。
- 委托原调用方验收：登记 BFF A 签发的委托仅能用于原 BFF A 的已认证入站请求。登记 BFF B 携带该委托且受众、动作均正确时，验真可能返回 A 的绑定，但下游必须在业务授权和读写前拒绝；服务 Bearer 与 mTLS 身份不一致、伪造调用方头、缺少回执绑定、跨请求复用均不得放行。覆盖 Identity 本地目录验真及正常同一登记服务换证场景，比较稳定身份而非证书序列号；负例不能产生数据泄露或业务写入。
- 未登录、普通员工、受权管理员及不同组织负责人分别测试，直接访问已开放 API、错环境、混合凭证、CSRF 失败、权限变化与目录不可达均不得越权；列表、搜索、详情、父级及成员关系均不得泄露无权对象；旧游标不可跨主体使用。
- 真实浏览器测试跨族迟到响应、刷新、退出与切换账号；客户端为每次会话上下文维护本地请求代际，身份或授权范围变化时清缓存并丢弃旧响应；该代际不是认证凭证，也不代替服务端族校验。
- 精简路径验收（不新增线规）：管理壳首次受保护请求仅 `admin/access`，没有预读 Identity session、桌面 `/me` 或未进入模块的列表；缺当前代 CSRF 才在需使用时读取 session。仅有详情权限者可走原对象深链，列表仍拒绝；操作查证权限不误判为绑定读权。
- 按请求轨迹验证最短读路径：已知确切版本仅发 51，不前置 43/45/49；普通审批查看只发 77，明确办理后 77/77A 可在同一上下文并行，顺序互换也不得提前放开 78。分别注入返回顺序变化、强 ETag／摘要不一致、一份无权、跨标签换族；不得展示未完成核对的办理材料或提交决议。发布历史正常只发 73，用户要查当前时以原 `binding_id` 直接发 63，不发 61 或重复 73。只统计业务读取，不省略会话上下文、逐次权威验权、适用 CSRF、条件头或原幂等。
- 新资源 44 创建原子初稿，不跟发 50；仅登记不查版本；现行 44 不提供初稿 ID 或 ETag，续办用 49/51 选择并读确切版本。待联签的 `X-Initial-Version-ID` 仅在获准透传后允许跳过 49，仍须 51；错版或撤权即停止。完整 50/52/53 回执直接消费同一版本及新 ETag；53 不自动开 SKILL 发布审批。办理读取 77A 的锁定输入和强 ETag，版本／摘要／修订冲突不发送 78；可信 78 同步回执不强制紧接 GET，更不触发发布。
- 跨标签验收：甲打开旧表单后，乙登录且两人都有权办理同一审批。甲页面携原上下文与浏览器当前 Cookie 请求会话／发决定／退出，均须 `409003`，不返回乙的 CSRF，不产生决定，不注销乙；同员工重新登录同样阻断旧页。同族正常轮换保持上下文，旧 CSRF 不放行；切换若发生在 BFF 验真与委托签发之间，不得签发新族委托。读取也不得把新账号数据混进旧页面。
- 只读续期验收：普通浏览不增加会话探测或心跳；进入长时间观测可按需读取会话截止，仅用户明确选择继续时续期；过期或续期未知按 Identity 原会话规则处理，不自动重放业务写。
- 发布读回复用 72/73，有可信原 Location/operation_id 直达 73，不先扫 72；73 只证明该次操作结果。仅用户要核对「当前生效」且有权限时查询 63，展示该绑定当前权威版本、代次、阻断和实际入口可确认状态；未读取、越权或证据不足时显示「未核验当前生效」。验证历史成功后换版或阻断，不把历史成功显示为当前生效。74 及其他发布写操作不在 M1-A；刷新不触发任何发布写入。
- M1-A 按 §2.3.1 选定 SKILL/PUBLISH；必须验证 Web 候选与桌面读回同 ID/版本、审批并发去重且批准不自动执行、由既有独立发布入口产生的原回执查证。负例覆盖其他资源类型、其他审批用途、通用任务 operation；列表先过滤再分页，详情/输入/决议按同一谓词拒绝。M2 健康、告警、知识管理目录尚缺明确权威及场景，不自拟通用运维或知识 CRUD 路由，单独建批次。
- **执行边界负测：** 用有治理权限的真实 Web 会话直调任务提交、流程启动、工作流试跑、计划创建、重派发、租约及执行凭据路由，均不得受理；用同一个治理审批或发布入口请求会引起业务执行的对象/动作，必须拒绝且任务、流程、派发记录无新增；同时确认已授权的治理审批不受误伤。
- **跨域、数据负测：** 错受众、错动作、旧族/旧代及权限撤销后复用委托均拒绝；员工有超过 100 条可见关系时逐页无遗漏；被隐藏的父组织不进入根查询；目录有效范围变化后旧游标失败；部分概览故障为 null、授权内真空集为 0，发布对账与历史成功不重复计数。
- 本补充未获独立设计审核；M0/M1-A 的候选机器契约已登记：[Identity Web 目标 OpenAPI](<../../../dashu-ai-services/access/dashu-identity/openapi.web-admin-target.yaml>)（10 项）、[控制面 Web 目标 OpenAPI](<../../../dashu-ai-services/access/dashu-control-plane/openapi.web-admin-target.yaml>)（18 条首批路由登记，含 1 项新增准入 `getAdminAccess` 与 17 项复用共享接口）。路由登记以此机器清单为唯一候选来源，本文按用途分组说明；共享字段沿用[控制面目标 OpenAPI](<../../../dashu-ai-services/access/dashu-control-plane/openapi.control-v2-target.yaml>)，不复制第二份业务 Schema。M1-B 的 4 项外部目录、4 项内部目录、3 项汇总待权威验证后再生成 OpenAPI，不纳入首批实现。实际服务身份、SKILL 包源和审批/发布权威适配仍须联合签审；开关实际启用前跑真实 mTLS、浏览器与双端联验。本文不是生产实现或联验证据。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `POST /api/v1/identity/web/browser-initializations`

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/web/browser-initializations`
- 原文归属：2.1 已有会话操作的接入约束

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Origin` | string / uri | 是 | 必须精确匹配部署 HTTPS Origin |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 机器契约未声明显式请求参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 原接口说明：无 Query/Body；
- 原接口说明（续）：精确 Origin，返回 `204`。
- 原接口说明（续）：无关联且没有残余管理 Cookie 时建立服务端关联并设置关联 Cookie；
- 原接口说明（续）：已有有效关联时不发新 Cookie；
- 原接口说明（续）：失效关联或残余 Cookie 返回 `409001`，明确引导清站点 Cookie 后重新登录，不自动选旧族。
- 原接口说明（续）：初始化由同源跨标签独占锁串行，持锁至响应处理完成；
- 原接口说明（续）：不支持该能力、初始化结果未知或关联超限时不启动登录。
- 原接口说明（续）：服务端安全仍不依赖锁：回调、续期、验真都要求匹配当前有效关联，关联不一致不得验出任何旧身份。
- 原接口说明（续）：已有有效关联的普通登录、回调、续期、退出均不改写该 Cookie。

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/web/browser-initializations HTTP/1.1
Host: example.invalid
Origin: https://example.invalid
```

**响应示例**

```http
HTTP/1.1 204 No Content
X-Request-ID: demo_001
Cache-Control: no-store
Set-Cookie: demo_001
```

### `POST /internal/v1/identity/web/session-verifications`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/web/session-verifications`
- 原文归属：2.1 已有会话操作的接入约束

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `browser_handle` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `session_candidates` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `environment_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `tenant_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `operation` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `csrf_token` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `expected_web_context` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `initial_admin_access` | Body | 按分支 | 按分支 | 仅首次 `admin/access` 的 READ 验真可带 `true` 省略期望上下文，见下。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 原接口说明：只接登记 BFF mTLS。
- 原接口说明（续）：以 `browser_handle:secret` 和 `session_candidates:[{family_ref:id,session_handle:secret}]` 替代单 `session_handle`；
- 原接口说明（续）：候选限 8 项，BFF 仅按固定 Cookie 名语法提取、不能挑选身份；
- 原接口说明（续）：保留 `environment_ref`、`tenant_id`、`operation=READ|WRITE`，`WRITE` 必填 `csrf_token` 与 `expected_web_context`、`READ` 不接受 `csrf_token`。
- 原接口说明（续）：`READ` 须带 `expected_web_context`，仅首次 `admin/access` 可带 `initial_admin_access:true` 省略；其他省略按 400002、非法组合按 400003，Identity 绑定登记 BFF mTLS 对端与该次准入核验该标志。
- 原接口说明（续）：Identity 权威选择当前族与代并核对成员状态，返回稳定员工、租户、环境、`expires_at` 与 `web_context`。
- 原接口说明（续）：验真不是管理授权，也不授业务委托。

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/web/session-verifications HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "browser_handle": "browser_handle_demo_001",
  "session_candidates": [],
  "environment_ref": "environment_ref_demo_001",
  "tenant_id": "tenant_id_demo_001",
  "operation": "READ",
  "initial_admin_access": true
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
    "employee_id": "employee_id_demo_001",
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "expires_at": "2026-12-26T12:00:00Z",
    "web_context": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

### `POST /internal/v1/identity/web/admin-delegations`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/web/admin-delegations`
- 原文归属：2.4 管理业务委托（新增两项 Identity 内部操作）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `browser_handle` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `session_candidates` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `environment_ref` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `tenant_id` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `operation` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `csrf_token` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `expected_web_context` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `audience` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |
| `action` | Body | 按分支 | 按分支 | 各分支约束见机器契约；不是所有字段同时必填。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求：§2.1 Web 验真的同形 JSON（含实际读写与 WRITE CSRF），`expected_web_context` 始终必填、不接受 `initial_admin_access`；
- 请求（续）：另含 `audience:id`、`action:id`
- 成功 `data`：`{delegation:secret,audience:id,action:id,expires_at:time}`

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/web/admin-delegations HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "browser_handle": "browser_handle_demo_001",
  "session_candidates": [],
  "environment_ref": "environment_ref_demo_001",
  "tenant_id": "tenant_id_demo_001",
  "operation": "READ",
  "audience": "audience_demo_001",
  "action": "action_demo_001",
  "expected_web_context": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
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
    "delegation": "delegation_demo_001",
    "audience": "audience_demo_001",
    "action": "action_demo_001",
    "expires_at": "2026-12-26T12:00:00Z"
  }
}
```

### `POST /internal/v1/identity/web/admin-delegation-verifications`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/web/admin-delegation-verifications`
- 原文归属：2.4 管理业务委托（新增两项 Identity 内部操作）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `delegation` | Body | `Secret` | 是 | 不透明秘密，不得记录；minLength=1 |
| `action` | Body | `Id` | 是 | minLength=1；maxLength=128 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求：`delegation:secret`、`action:id`；
- 请求（续）：仅登记的受众服务以 mTLS 调用，受众从可信连接确定
- 成功 `data`：`{employee_id:id,tenant_id:id,environment_ref:id,audience:id,action:id,caller_service_id:id,expires_at:time}`

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/web/admin-delegation-verifications HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "delegation": "delegation_demo_001",
  "action": "action_demo_001"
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
    "employee_id": "employee_id_demo_001",
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "expires_at": "2026-12-26T12:00:00Z",
    "audience": "audience_demo_001",
    "action": "action_demo_001",
    "caller_service_id": "caller_service_id_demo_001"
  }
}
```

### `GET /api/v2/admin/organizations`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/admin/organizations`
- 原文归属：3. M1：目录读取（新增四项对外操作）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `parent_org_id` | Query | 见原约定 | 否 | 原文字段说明见下。 |
| `root_only` | Query | 见原约定 | 否 | 原文字段说明见下。 |
| `employee_id` | Query | 见原约定 | 否 | 原文字段说明见下。 |
| `q` | Query | 见原约定 | 否 | 原文字段说明见下。 |
| `cursor` | Query | 见原约定 | 否 | 原文字段说明见下。 |
| `limit` | Query | 见原约定 | 否 | 原文字段说明见下。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 查询：可选 `parent_org_id`、`root_only`、`employee_id`、`q`、`cursor`、`limit`；
- 查询（续）：前三者至多传一项
- 成功 data：`Page<Organization>`
- 候选动作：`directory.organizations.read`

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /api/v2/admin/organizations HTTP/1.1
Host: example.invalid
```

### `GET /api/v2/admin/organizations/{org_id}`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/admin/organizations/{org_id}`
- 原文归属：3. M1：目录读取（新增四项对外操作）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `org_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 查询：无
- 成功 data：`Organization`
- 候选动作：`directory.organizations.read`

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /api/v2/admin/organizations/org_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `GET /api/v2/admin/employees`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/admin/employees`
- 原文归属：3. M1：目录读取（新增四项对外操作）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `org_id` | Query | 见原约定 | 否 | 原文字段说明见下。 |
| `q` | Query | 见原约定 | 否 | 原文字段说明见下。 |
| `cursor` | Query | 见原约定 | 否 | 原文字段说明见下。 |
| `limit` | Query | 见原约定 | 否 | 原文字段说明见下。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 查询：可选 `org_id`、`q`、`cursor`、`limit`
- 成功 data：`Page<Employee>`
- 候选动作：`directory.employees.read`

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /api/v2/admin/employees HTTP/1.1
Host: example.invalid
```

### `GET /api/v2/admin/employees/{employee_id}`

**接口概要**

- 方法：`GET`
- 路径：`/api/v2/admin/employees/{employee_id}`
- 原文归属：3. M1：目录读取（新增四项对外操作）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `employee_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 查询：无
- 成功 data：`Employee`
- 候选动作：`directory.employees.read`

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /api/v2/admin/employees/employee_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/resources/admin-summary`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/resources/admin-summary`
- 原文归属：4. M1：治理概览下游补齐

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

- `data` 必填字段：`resource_count`、`as_of`
- 计数口径：以 43 默认列表的受权集合按资源 ID 去重，不因分页限额缩减

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/resources/admin-summary HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/approvals/admin-summary`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/approvals/admin-summary`
- 原文归属：4. M1：治理概览下游补齐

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

- `data` 必填字段：`pending_review_count`、`as_of`
- 计数口径：以 Web 76 的受权治理审批集合过滤 `PENDING` 且 `expires_at > as_of`，按审批 ID 去重；
- 计数口径（续）：不计任务运行审批

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/approvals/admin-summary HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/admin/binding-summary`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/admin/binding-summary`
- 原文归属：4. M1：治理概览下游补齐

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

- `data` 必填字段：`pending_release_count`、`reconciling_count`、`published_count`、`as_of`
- 计数口径：仅当前环境受权发布绑定。
- 计数口径（续）：前两项只看当前绑定代次且权威确认尚在处理的 `PUBLISH` 操作，并分别按绑定 ID 去重：待发布 `AUTHORIZING/QUEUED/APPLYING/VERIFYING`，对账中 `RECONCILING`；
- 计数口径（续）：同一绑定两类并存时只计对账中。
- 计数口径（续）：已发布按当前 `active_version_id` 非空且 `blocked=false` 计数，不以历史 `SUCCEEDED` 替代；
- 计数口径（续）：可能与进行中升级重叠，三项不得相加读作总数

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/admin/binding-summary HTTP/1.1
Host: example.invalid
```
