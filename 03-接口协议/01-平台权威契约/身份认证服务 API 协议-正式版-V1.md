# 身份认证服务 API 协议-正式版-V1

> **领域服务拆分口径（优先适用）：** 目标不再部署综合 Governance 服务。按总体方案 §2 收敛为十二个核心部署单元：任务中心含计划调度，资源管理含资源、发布和评测，企业集成含办公与通知，企业知识含知识访问与上下文，研发协作含项目（代码索引能力本期延期，集中索引服务/模块与协调仅保留目标宿主归属，见总体方案 §13.3.3 与接口评审状态清单，`startIndexRun` 仅作兼容记录、不注册不调用）；控制面直连宿主，领域权威及 API 保持独立。设计态对象判权归统一权限，权限、审批、审计优先复用企业权威。原工程、代码符号、配置和实测记录均属于迁移前基线，实际宿主装配接线与身份受众切换尚未实施。详见总体方案 §2、§6 及分服务 API。

> 2026-12-25｜正式版，设计审核通过；P0-BG 已评审的目标契约可作为开发基线，尚未通过上线验收。其余标为候选、待冻结或未联验的能力仍按各自门禁处理。维护方：接入域 `dashu-identity`。参见[身份认证服务技术方案](https://www.workbuddy.cn/space/d/IG94Bshbdg6BsG8dJFEVu2)、[全局接口规范 V1.3](https://www.workbuddy.cn/space/d/rQzSXZ9B5nuzBL2Ug9DNzK)、[统一错误码登记](https://www.workbuddy.cn/space/d/B5rmyW0wqELQmimlgLn9i9)。厂商线协议及发送方证明集成处于待决，示例不代表可直接调用。

**平台准入与组织事实（2026-12-23 评审补充）：** 登录、会话与现有身份接口保持不变。所有可由权威目录验证的有效企业成员可登录；资源授权、审批角色不能成为登录前置条件。企业连接须事先启用，员工不须逐人预登记。首次登录在服务端验证权威目录当前成员资格后，复用或自动建立稳定的内部员工主体 `employee_id` 与外部绑定；不新增客户端开户接口，不以业务权限换取登录资格。既有员工绑定、身份源验证、停用及会话失效检查仍保留；只接受已映射员工的现有联调适配器尚未达到此目标。员工归属以企业目录的同租户当前事实为准，权限域消费可信成员关系；不接受客户端、自报部门或旧会话中的组织列表作为授权凭据。目录同步覆盖范围和成员关系读取须经真实企业环境验证，本条不宣称已经上线。

**企业 Web 管理端（2026-12-24 评审补充）：** 新增浏览器候选契约见 §1A，复用稳定员工、企业身份源与现有授权权威；Web 会话、回调及内部核验与桌面原生会话分离。以下 §1 的桌面路径、原生证明和返回结构不变；§1A 尚未实施或冻结，不作为生产调用依据。

## 接口级审核状态（2026-12-26）

按 **HTTP 方法、路径和契约分支** 标注。同一路径的 WORKER、WORKFLOW、桌面及通用草案不共享审核结论。

- **设计审核通过**：可作为 P0-BG 开发基线，仅限下表所列分支；不表示生产接线、运行期联验或上线验收通过。
- **仅试点基线**：只采用已明确登记的隔离试点线规，不自动批准同路径的正式增量，也不表示该试点已通过端到端验收。
- **待独立审核**：目标线规或放行条件尚未闭合，不纳入本次审核通过范围；细节见各接口正文及 §5.2。

### 已通过设计审核：P0-BG

| 方法与路径 | 已通过的契约分支 | 正文 |
|---|---|---|
| `POST /internal/v1/identity/task-bff-credentials` | TaskBFF 目标签发，仅 `BACKGROUND_TASK_SUBMIT` | §3.4.3a |
| `POST /internal/v1/identity/task-bff-credential-verifications` | TaskBFF 目标只读验真，要求 `action`；不批准旧报文作为目标兼容格式 | §3.4.4 |
| `POST /internal/v1/identity/task-login-origins` | 目标来源登记，要求 `action`，回执含 `task_id`、`origin_ref`；不批准旧单字段回执用于目标领取 | §3.5 |
| `POST /internal/v1/identity/runtime-delegations` | 仅 WORKER/TASK 单模型委托签发，沿用选定线规 | §3.4.1 |
| `POST /internal/v1/identity/gateway-token-exchanges` | 仅 WORKER/TASK 单模型凭据兑换与续签，沿用选定线规 | §3.4.1 |
| `POST /internal/v1/identity/gateway-token-verifications` | 仅 WORKER/TASK 单模型核验，以既定报文参与双次核验；正式 Bearer 响应头仍按全局规范对齐 | §3.4.1、§5.1 |

以上六个操作均**未通过上线验收**。批准范围仅为隔离受管环境、单模型、`BACKGROUND`、`runtime_resources=[]`；真实装配、逐跳预算与窗口、故障恢复及单次出站证据仍按 §5.1 验收。控制面、任务中心、Higress 与计量的相邻接口不计入本表的 Identity 审核通过数。

### 其他接口与同路径分支

| 方法与路径 | 本次状态 | 范围或待办 |
|---|---|---|
| `GET /api/v1/identity/login-providers` | 仅试点基线 | §1.1；`tenant_kind` 目标增量待独立审核 |
| `POST /api/v1/identity/password-sessions` | 仅试点基线 | §1.2；仅默认个人租户，不扩至企业 |
| `POST /api/v1/identity/login-transactions` | 仅试点基线 | §1.3；桌面事务，不用于 Web |
| `GET /api/v1/identity/login-transactions/{login_transaction_id}/authorization` | 仅试点基线 | §1.4；目标错误页不按试点放行 |
| `GET /api/v1/identity/callbacks/{connection_id}` 或 `POST /api/v1/identity/callbacks/{connection_id}` | 待独立审核 | §1.5；方法、载荷和正式首登按连接逐一验收 |
| `POST /api/v1/identity/session-exchanges` | 仅试点基线 | §1.6；七字段不变，正式原生证明线规待定 |
| `GET /api/v1/identity/sessions/{session_id}` | 仅试点基线 | §1.7；只读自身会话 |
| `POST /api/v1/identity/sessions/{session_id}/renewals` | 仅试点基线 | §1.8；受管续期及设备权威独立验收 |
| `DELETE /api/v1/identity/sessions/{session_id}` | 仅试点基线 | §1.9；正式原生证明与退出恢复窗口独立定版 |
| `POST /internal/v1/identity/platform-session-verifications` | 仅试点基线 | §5；保留独立平台会话试点线规，不计入六项 |
| `GET /api/v1/identity/web/login-providers` | 待独立审核 | §1A；企业 Web 连接发现 |
| `POST /api/v1/identity/web/login-transactions` | 待独立审核 | §1A；Web 事务及 Cookie 边界 |
| `GET /api/v1/identity/web/callbacks/{connection_id}` | 待独立审核 | §1A；Web 回调和跨族切换 |
| `GET /api/v1/identity/web/session` | 待独立审核 | §1A；当前浏览器会话查询 |
| `POST /api/v1/identity/web/session/renewals` | 待独立审核 | §1A；跨会话族迟到响应 |
| `DELETE /api/v1/identity/web/session` | 待独立审核 | §1A；跨会话族退出与清理 |
| `POST /api/v1/identity/web/browser-initializations` | 待独立审核 | 补充协议 §2.1；只初始化浏览器关联 |
| `POST /internal/v1/identity/web/session-verifications` | 待独立审核 | §1A；BFF 内部 Web 会话验真 |
| `POST /internal/v1/identity/web/admin-delegations` | 待独立审核 | 补充协议 §2.4；管理业务委托签发 |
| `POST /internal/v1/identity/web/admin-delegation-verifications` | 待独立审核 | 补充协议 §2.4；管理业务委托只读验真，返回签发时绑定的 `caller_service_id`，由下游在授权及业务读写前核对本次可信 BFF 入站身份 |
| `GET /internal/v1/identity/directory/organizations` | 待独立审核 | 补充协议 §3.1；受权组织与关系查询 |
| `GET /internal/v1/identity/directory/organizations/{org_id}` | 待独立审核 | 补充协议 §3.1；受权组织详情 |
| `GET /internal/v1/identity/directory/employees` | 待独立审核 | 补充协议 §3.1；受权员工查询 |
| `GET /internal/v1/identity/directory/employees/{employee_id}` | 待独立审核 | 补充协议 §3.1；受权员工详情 |
| `GET /internal/v1/identity/auth-policies/{tenant_id}` | 待独立审核 | §2.1；正式多连接策略读回 |
| `PUT /internal/v1/identity/auth-policies/{tenant_id}` | 待独立审核 | §2.2；正式策略写入与紧急阻断另定 |
| `POST /internal/v1/identity/accounts` | 待独立审核 | §2.3；开户或邀请线规 |
| `PATCH /internal/v1/identity/accounts/{account_id}` | 待独立审核 | §2.4；改名及受权当前资料读回 |
| `POST /internal/v1/identity/accounts/{account_id}/password-resets` | 待独立审核 | §2.5；密码重置线规 |
| `POST /internal/v1/identity/accounts/{account_id}/unlock` | 待独立审核 | §2.6；解锁线规 |
| `POST /internal/v1/identity/accounts/{account_id}/disable` | 待独立审核 | §2.7；密码账号停用与作用域 |
| `POST /internal/v1/identity/bindings` | 待独立审核 | §2.8；管理绑定与独立恢复命令 |
| `DELETE /internal/v1/identity/bindings/{binding_id}` | 待独立审核 | §2.8；管理解绑与在线撤权 |
| `PUT /internal/v1/identity/connections/{connection_id}/employee-bindings/{provider_subject_id}` | 仅试点基线 | §2.9；目录稳定键、首次建档及正式增量待独立审核 |
| `POST /api/v1/identity/gateway-token-exchanges` | 待独立审核 | §3.1；桌面原生兑换与 P0-LOCAL |
| `POST /internal/v1/identity/runtime-delegations` | 待独立审核 | §3.2、§3.4.2；桌面、通用草案及 WORKFLOW 分支，不继承 WORKER 结论 |
| `POST /internal/v1/identity/gateway-token-exchanges` | 待独立审核 | §3.3、§3.4.2；通用草案及 WORKFLOW 分支 |
| `POST /internal/v1/identity/gateway-token-verifications` | 待独立审核 | §3.4、§3.4.2；通用草案及 WORKFLOW 分支 |
| `POST /internal/v1/identity/worker-runtime-verifications` | 仅试点基线 | §3.4.1；独立 Worker 身份及执行读回验真，不计入六项 |
| `POST /internal/v1/identity/workflow-input-verifications` | 待独立审核 | §3.4.2a；目标受众切换与跨进程联验 |
| `POST /internal/v1/identity/workflow-draft-credentials` | 仅试点基线 | §5 平台验真试点分册；设计态目标另审 |
| `POST /internal/v1/identity/workflow-draft-credential-verifications` | 仅试点基线 | §5 平台验真试点分册；设计态目标另审 |
| `POST /internal/v1/identity/workflow-debug-credentials` | 仅试点基线 | §3.4.3；不将固定后台提交用途的目标凭据用作 DEBUG |
| `POST /internal/v1/identity/workflow-debug-credential-verifications` | 仅试点基线 | §3.4.3；DEBUG 正式凭据边界待独立审核 |
| `POST /internal/v1/identity/revocations` | 待独立审核 | §4.1；撤权授权矩阵与适用入口在线拒绝证据 |
| `POST /api/v1/identity/provider-events/{connection_id}` | 待独立审核 | §4.2；握手方法、事件接收和回执按连接定版 |

## 0. 共享约束（所有接口显式引用）

**边界。** 桌面 HTTPS JSON 使用 `/api/v1/identity`；内部 mTLS HTTPS JSON 使用 `/internal/v1/identity`；浏览器和厂商路由是协议例外。路径大小写敏感，禁止尾斜杠，不把非规范路径重写到其他资源。已匹配但方法不支持：`405` 无正文，`Allow`、`X-Request-ID`、`Cache-Control: no-store` 必返；未知路径不是 `405`。对外 Bearer 的 `401` 必填 `WWW-Authenticate`（缺失 `Bearer`，确认无效或过期 `Bearer error="invalid_token"`）。mTLS 握手失败无 HTTP 响应；下述 `401` 指握手后应用拒绝。默认 JSON 顶层仅 `code`（整数）、`message`（字符串）、`data`（对象或 `null`）；错误 `data:null`。`201` 的 `Location` 指向新资源的可用地址。浏览器 `302/303` 无业务正文，`Location` 必填；成功厂商确认按其原生协议。

| Request Header 配置 | 类型、必填、默认 | 约束 |
|---|---|---|
| T：`traceparent` | 字符串；可省略，无默认 | 可信上游按 W3C 注入；无、无效或来源不可信时重建，不用它授权；`tracestate` 可选且只接续受信上下文。 |
| J：`Content-Type` | `application/json`；JSON Body 必填 | 无 Body 不要求；厂商协议单列。 |
| B：`Authorization` | `Bearer <platform_access_token>`；必填 | 只接受此环境、平台注册受众、适用权限与有效会话；不得发送厂商令牌。 |
| K：`Idempotency-Key` | 字符串；必填且无默认，`[A-Za-z0-9_-]{16,128}` | 绑定租户、环境、调用方、操作及规范化业务参数。重复先验权；同键异参 `409002`。每次重试请求号和证明必须更新，但不换原键。 |
| P：`DPoP` | 证明字符串；原生指定接口必填，无默认 | RFC 9449 的证明格式及时间/重放规则作为候选。换码绑定公钥指纹；续期/兑换校验已绑定指纹；兑换另绑定本次会话访问凭证。证明 `jti` 不能当业务幂等键。服务端 nonce 与原生桥接线规冻结前定版。 |
| M：服务身份 | mTLS 握手必需，无普通身份 Header | 证书身份映射到登记服务及授权范围；不可由反代普通 Header 自报。 |

**Response Headers。** 所有实际 HTTP 响应统一返回 `X-Request-ID`（可信入口新建，各次入口重试不同）、`Cache-Control: no-store`；有 JSON Body 时 `Content-Type: application/json`；Bearer `401`、`201`、重定向另用上述条件头；频率超限已知恢复时间可发 `Retry-After`（整数秒）。以下示例 `R1`、`R2` 代表不同响应各自的 `X-Request-ID` 和 `Cache-Control: no-store`，JSON 示例隐含媒体类型，`T` 可省略；尖括号为虚构证明占位。服务间同步逐跳建独立 Span；回调及异步接续方式见 §4。

**类型与默认。** `id` 为 1–128 字符、匹配 `[A-Za-z0-9_.:-]+`；`audience` 同格式但须命中受众登记；`time` 为 UTC RFC 3339；`uint` 为非负整数，必要时另给上限；`secret` 为非空不透明字符串（上线按具体证明配置设上限）。字段除明确标“可选”均必填、不可空、无默认；可选字段省略、不以 `null` 代替，除非显式可空。未知请求字段拒绝。除明确列出外不分页、不接受 ETag、无共享缓存。开发建议：JSON ≤64 KiB，公开请求总预算 10 秒、内部 3 秒、网关审核单次 300 ms；厂商以专项锁版为准。阈值未压测前不作生产承诺。K 非秘密记录建议 24 h，秘密结果恢复窗 30 s；记录不延长凭证有效期。

**公共错误动作。** `400001` 格式错误、`400002` 缺字段/头、`400003` 越界：修正请求；`401001` 缺失或无效、`401002` 确认过期：按凭证流程重新登录、续期或兑换；`403001` 已撤权/超范围：阻止动作；`404001` 不存在或不可披露：不枚举；`409001` 状态冲突：核对，不凭文案换键；`409002` 同键异参：保留原事实，核对参数；`412001` 编辑版本前置条件不匹配：重新读取权威当前版本，由操作者确认后再提交新命令；`429002` 频率限制：退避；`500001` 内部错误、`500002` 托管配置错误：按请求号排查；`503001` 自有必要数据库不可用、`503002` 身份/授权依赖不可用：敏感操作失败关闭，写入结果未知保留原键；`502001` 已确认上游响应不符契约、`504001` 适配器等待上游超时：不要推定上游未执行。错误示例为安全文案，不用于客户端分支。

## 1. 登录与平台会话

### 1.1 listLoginProviders · GET /api/v1/identity/login-providers

**接口概要**

- 方法：`GET`
- 路径：`/api/v1/identity/login-providers`
- 调用方与用途：未登录桌面读取准入入口；

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |

- 适用约定：T。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_hint` | Query | `Id` | 否 | 仅筛选，不是租户证明。 |

- Body：不发送。

**响应约定**

- 响应：`200`，`data.items[]`，每项 `connection_id:id`、`provider:enum(localaccount 平台内部账号,wecom 企业微信,dingtalk 钉钉,feishu 飞书)`、`display_name:string(1–80)`、`login_enabled:boolean`；`next_cursor:null`。

错误 `400003/429002/503001`。

**行为与补充说明**

- 补充表来源：`openapi.desktop-session-pilot.yaml`；原分册的阶段和分支约束仍适用。

只列可展示的启用连接。

**Path：** 无。

**Query：** `tenant_hint:id` 可选，无默认；

省略用当前受控部署公开入口，提供时只作筛选，不是租户证明。

平台内部账号以部署级固定 `connection_id` 展示，不暴露账号或员工信息。

最多 50 条，连接配置超过上限须分部署或改契约，不静默截断；空列表 `[]`。

只读，无 K。

**租户投影（目标增量，未开启）：** `data.items[]` 每个入口增加只读 `tenant_kind`（`personal` / `enterprise`），由 Identity 根据当前环境和登记连接的租户类型提供；

默认个人入口为 `personal`，已核验企业入口为 `enterprise`，隔离测试用途不是第三个枚举。

既有试点不承诺此字段；

客户端无字段时不猜测，不将发现投影当作租户授权。

与控制面 Actor 的候选字段使用相同枚举，不改变 §1.6 七字段会话。

**调用示例**

按 `openapi.desktop-session-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /api/v1/identity/login-providers HTTP/1.1
Host: example.invalid
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "示例内容",
  "data": {
    "items": [],
    "next_cursor": null
  }
}
```

**补充示例**

**示例**：`GET /api/v1/identity/login-providers?tenant_hint=tenant_demo` → `200 R1 {"code":0,"message":"success","data":{"items":[{"connection_id":"corp_demo","provider":"wecom","display_name":"示例企业","login_enabled":true}],"next_cursor":null}}`；非法提示 → `400 R2 {"code":400003,"message":"参数值无效","data":null}`。

### 1.2 passwordLogin · POST /api/v1/identity/password-sessions

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/password-sessions`
- 调用方与用途：Rust 仅针对当前环境的默认个人租户发起平台内部账号密码登录；

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `DPoP` | 见公共约定 | 必填 | 公共配置 P。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |

- 适用约定：T、J、P、K。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_id` | Body | `Id` | 是 | — |
| `account` | Body | string | 是 | minLength=1；maxLength=128 |
| `password` | Body | string / password | 是 | format=password |

- Path/Query：无。

- Body：`tenant_id:id`、`account:string(1–128)`、`password:secret`。

请求不得携带 `employee_id`、`provider_subject_id` 或权限字段；

密码只进 Identity 服务，禁止日志、追踪属性和下游转发。

**服务端流程：** 先以服务端配置核验 `tenant_id` 为当前环境的唯一默认个人租户，再确认 `localaccount` 已启用；

对企业租户或其他非默认租户请求拒绝（不回退、不签发会话），不得以客户端指定租户绕过。

随后在默认个人租户内查找有效内部账号，使用抗离线破解的密码校验材料验证，并原子更新失败计数、锁定状态和登录幂等记录。

账号不存在、密码错误、账号停用和策略未启用使用统一失败语义，不枚举账号。

成功仅返回平台会话，与 §1.6 相同的 `PlatformSession` 字段；

不返回员工目录、密码状态或外部主体。

不存在的内部账号不自动创建，首次开通必须由管理员、邀请或审批流程完成。

**响应约定**

- 响应：`200`，`data` 精确采用 §1.6 的七个字段。

错误 `400001/400002/400003/401001/401002/403001/409001/409002/429002/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.desktop-session-pilot.yaml`；原分册的阶段和分支约束仍适用。

不经过厂商回调，不要求外部身份映射。

密码登录成功后继续使用平台会话、运行委托、治理授权和在线撤权流程；控制面、各领域服务、Worker 不新增密码校验接口。

**调用示例**

按 `openapi.desktop-session-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/password-sessions HTTP/1.1
Host: example.invalid
DPoP: <dpop-proof>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "tenant_id": "tenant_id_demo_001",
  "account": "account_demo_001",
  "password": "example-placeholder-not-a-credential"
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
  "message": "示例内容",
  "data": {
    "session_id": "session_id_demo_001",
    "access_token": "example-placeholder-not-a-credential",
    "refresh_token": "refresh_token_demo_001",
    "token_type": "Bearer",
    "access_expires_at": "2026-12-26T12:00:00Z",
    "refresh_expires_at": "2026-12-26T12:00:00Z",
    "session_expires_at": "2026-12-26T12:00:00Z"
  }
}
```

**补充示例**

**示例**：`POST /api/v1/identity/password-sessions`，`Content-Type: application/json`，`DPoP: <proof>`，`Idempotency-Key: pwd_login_demo_001`，`{"tenant_id":"tenant_demo","account":"alice","password":"<secret>"}` → `200 R1`，返回会话七字段；账号或密码不正确 → `401 R2`，`{"code":401001,"message":"登录凭据无效","data":null}`。

### 1.3 createLoginTransaction · POST /api/v1/identity/login-transactions

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/login-transactions`
- 调用方与用途：Rust 发起系统浏览器登录。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |

- 适用约定：T、J、K。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Body | `Id` | 是 | — |
| `code_challenge` | Body | `ProofDigest` | 是 | — |
| `redirect_uri` | Body | string / uri | 是 | 只允许 http://127.0.0.1:{1024–65535}/identity/callback。；format=uri |
| `client_state` | Body | `Id` | 是 | — |
| `device_key_thumbprint` | Body | `ProofDigest` | 是 | — |

- Path/Query：无。

- Body：`connection_id:id`；

`code_challenge:string`（43 位 Base64URL，无填充，固定 S256）；

`redirect_uri:string`（只准 `http://127.0.0.1:{1024–65535}/identity/callback`）；

`client_state:id`（客户端每事务独立随机值）；

`device_key_thumbprint:string`（已装配会话兑换的设备绑定桌面分支必填，43 位无填充 Base64URL，须与兑换时实际证明的原生密钥一致）。

该指纹不是设备入管状态；

JSON 不得携带员工 ID。

现行桌面线规见 `dashu-identity/openapi.desktop-session-pilot.yaml`，不用于企业 Web 或未启用会话兑换的旧入口。

**响应约定**

- 响应：`201`，`Location` 指向 §1.3 浏览器入口；`data.login_transaction_id:id`、`authorization_url:绝对HTTPS地址`、`expires_at:time`。

错误 `400001/400002/400003/404001/409001/409002/429002/503001`。

**行为与补充说明**

- 补充表来源：`openapi.desktop-session-pilot.yaml`；原分册的阶段和分支约束仍适用。

同键同参仅在原事务可发起且有效时返回原数据，不续期；匿名速率按连接、可信入口网络和请求特征分层，幂等主体含绑定挑战值。

事务建议 5 分钟。

**调用示例**

按 `openapi.desktop-session-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/login-transactions HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "connection_id": "connection_id_demo_001",
  "code_challenge": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "redirect_uri": "http://127.0.0.1:49152/identity/callback",
  "client_state": "client_state_demo_001",
  "device_key_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

**响应示例**

```http
HTTP/1.1 201 Created
X-Request-ID: demo_001
Cache-Control: no-store
Location: /api/v1/identity/login-transactions/login_transaction_id_demo_001/authorization
Content-Type: application/json

{
  "code": 0,
  "message": "示例内容",
  "data": {
    "login_transaction_id": "login_transaction_id_demo_001",
    "authorization_url": "https://example.invalid/resource",
    "expires_at": "2026-12-26T12:00:00Z"
  }
}
```

**补充示例**

**示例**：`POST /api/v1/identity/login-transactions`，`Content-Type: application/json`，`Idempotency-Key: login_demo_key_0001`，`{"connection_id":"corp_demo","code_challenge":"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA","redirect_uri":"http://127.0.0.1:49152/identity/callback","client_state":"state_demo","device_key_thumbprint":"CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC"}` → `201 R1`，`Location: /api/v1/identity/login-transactions/lt_01/authorization?launch_ticket=<ticket>`，`{"code":0,"message":"success","data":{"login_transaction_id":"lt_01","authorization_url":"https://identity.example.invalid/api/v1/identity/login-transactions/lt_01/authorization?launch_ticket=demo","expires_at":"2026-12-20T00:05:00Z"}}`；非法回环 → `400 R2 {"code":400003,"message":"回跳地址不允许","data":null}`。

### 1.4 redirectToProvider · GET /api/v1/identity/login-transactions/{login_transaction_id}/authorization

**接口概要**

- 方法：`GET`
- 路径：`/api/v1/identity/login-transactions/{login_transaction_id}/authorization`
- 调用方与用途：系统浏览器读取已创建事务的授权入口。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

- 适用约定：T（不信任外部自报）。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `login_transaction_id` | Path | `Id` | 是 | — |
| `launch_ticket` | Query | string | 是 | 短期启动凭据，不记录。 |

- Body：不发送。

**响应约定**

- 响应：`302`，`Location` 为已锁定企业提供方的授权地址，无正文；失败 `400/404/409/503`，安全 HTML 显示请求号，不用 JSON；HTML 返回带合适媒体类型和 `Referrer-Policy: no-referrer`。

**行为与补充说明**

- 补充表来源：`openapi.desktop-session-pilot.yaml`；原分册的阶段和分支约束仍适用。

**Path：** `login_transaction_id:id`。

**Query：** `launch_ticket:secret`，短期、只对应原事务。

安全 HTML 是目标契约，现行试点启动入口失败只返回状态和响应头，不返回正文。

不消费启动票据、无业务写入；同事务可重复导航，真正一次性约束在回调和会话兑换。

**调用示例**

按 `openapi.desktop-session-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /api/v1/identity/login-transactions/login_transaction_id_demo_001/authorization?launch_ticket=launch_ticket_demo_001 HTTP/1.1
Host: example.invalid
```

**响应示例**

```http
HTTP/1.1 302 Found
X-Request-ID: demo_001
Cache-Control: no-store
Location: https://example.invalid/resource
Referrer-Policy: no-referrer
```

**补充示例**

**示例**：`GET /api/v1/identity/login-transactions/lt_01/authorization?launch_ticket=demo` → `302 R1`，`Location: https://provider.example.invalid/authorize?state=provider_demo`，无正文；票据不匹配 → `404 R2`，安全 HTML「登录入口不可用」。

### 1.5 completeProviderLogin · GET 或 POST /api/v1/identity/callbacks/{connection_id}

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/callbacks/{connection_id}`
- 调用方与用途：厂商浏览器授权回调；

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

- 适用约定：不信任外部 T；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

- 响应：成功 `303` 回登记回环，`Location` 查询只有 `login_transaction_id:id`、`exchange_code:secret`、`client_state:id`；无正文。

**行为与补充说明**

每连接仅启用明确登记的方法，未锁定不得放行。

POST 的内容类型、头按厂商锁版。

**Path：** `connection_id:id`。

**Query/Body：** 厂商原生字段、长度、必填及签名条件逐连接补附件；

GET 不发送 Body。

内部适配结果含已验事务键、授权结果、厂商主体和组织。

厂商值不得外传至桌面。

**正式企业入驻前置条件：** 原子占有登录事务并验证外部主体后，按身份技术方案 §2.3 查证同租户权威成员事实并持久化主体及绑定。

已有绑定沿用原主体，首次有效成员按权威标识复用或自动建档，不需要资源授权或逐人批准。

确认不满足准入为 `403`，已确认的身份冲突为 `409`，目录不可核验或绑定提交结果未知为 `503`；

均不发兑换码。

桌面兑换及 Web 签发前复核当前成员和连接状态，停用不得凭先前回调通过。

Web 回调沿用此入驻规则，按 §1A 返回其自身结果。

拒绝、无可信事务或结果未知走安全错误页 `400/403/409/503`，不回跳未经验证地址；不透传堆栈。

原子占有事务，重复不重新换码或签发。

未确知上游换码结果不得重用其授权码。

码建议 60 秒且不越过事务期限。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/callbacks/connection_id_demo_001 HTTP/1.1
Host: example.invalid
```

**响应示例**

```http
HTTP/1.1 303 See Other
```

**补充示例**

**示例**（虚构 GET 适配轮廓，非任何一家线协议）：`GET /api/v1/identity/callbacks/corp_demo?state=provider_demo&code=demo` → `303 R1`，`Location: http://127.0.0.1:49152/identity/callback?login_transaction_id=lt_01&exchange_code=demo&client_state=state_demo`，无正文；state 不匹配 → `400 R2`，安全 HTML「无法完成登录」。

### 1.6 exchangePlatformSession · POST /api/v1/identity/session-exchanges

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/session-exchanges`
- 调用方与用途：Rust 兑换已验证的登录事务。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `DPoP` | 见公共约定 | 必填 | 公共配置 P。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |

- 适用约定：T、J、P、K。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `login_transaction_id` | Body | `Id` | 是 | — |
| `exchange_code` | Body | string / password | 是 | format=password |
| `code_verifier` | Body | string | 是 | — |

- Path/Query：无。

- Body：`login_transaction_id:id`、`exchange_code:secret`、`code_verifier:string`（43–128 位 RFC 7636 字符）。

**响应约定**

- 响应：`200`；`data.session_id:id`、`access_token:secret`、`refresh_token:secret`、`token_type:固定 Bearer`（平台接入受众）、`access_expires_at:time`、`refresh_expires_at:time`、`session_expires_at:time`。

错误 `400001/400002/401001/401002/403001/409001/409002/429002/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.desktop-session-pilot.yaml`；原分册的阶段和分支约束仍适用。

一次性消费与会话写入同事务；原生证明、原键和原请求匹配时仅短窗重取原结果，先复核当前会话；无法安全恢复则重新登录，不作为第二次签发。

`401` 此处非 Bearer 请求，不能误加错误挑战。

**调用示例**

按 `openapi.desktop-session-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/session-exchanges HTTP/1.1
Host: example.invalid
DPoP: <dpop-proof>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "login_transaction_id": "login_transaction_id_demo_001",
  "exchange_code": "exchange_code_demo_001",
  "code_verifier": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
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
  "message": "示例内容",
  "data": {
    "session_id": "session_id_demo_001",
    "access_token": "example-placeholder-not-a-credential",
    "refresh_token": "refresh_token_demo_001",
    "token_type": "Bearer",
    "access_expires_at": "2026-12-26T12:00:00Z",
    "refresh_expires_at": "2026-12-26T12:00:00Z",
    "session_expires_at": "2026-12-26T12:00:00Z"
  }
}
```

**补充示例**

**示例**：`POST /api/v1/identity/session-exchanges`，`Content-Type: application/json`，`DPoP: <proof>`，`Idempotency-Key: sess_demo_key_00001`，`{"login_transaction_id":"lt_01","exchange_code":"sample","code_verifier":"BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB"}` → `200 R1 {"code":0,"message":"success","data":{"session_id":"s_01","access_token":"example-at","refresh_token":"example-rt","token_type":"Bearer","access_expires_at":"2026-12-20T00:10:00Z","refresh_expires_at":"2026-12-20T08:00:00Z","session_expires_at":"2026-12-21T00:00:00Z"}}`；确认码过期 → `401 R2 {"code":401002,"message":"登录凭据已过期","data":null}`。

### 1.7 getPlatformSession · GET /api/v1/identity/sessions/{session_id}

**接口概要**

- 方法：`GET`
- 路径：`/api/v1/identity/sessions/{session_id}`
- 调用方与用途：Rust 核对自身会话。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Authorization` | 见公共约定 | 必填 | 公共配置 B。 |

- 适用约定：T、B。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `session_id` | Path | `Id` | 是 | — |

- Body：不发送。

**响应约定**

- 响应：`200`，`data.session_id:id`、`status:active`、`session_expires_at:time`；不返回凭证。

错误 `401001/401002/403001/404001/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.desktop-session-pilot.yaml`；原分册的阶段和分支约束仍适用。

**Path：** `session_id:id`，须匹配凭证所属会话。

**Query：** 无。

只读，无 K；会话撤销或过期后不能用旧令牌读状态，退出重放见 §1.9。

**调用示例**

按 `openapi.desktop-session-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /api/v1/identity/sessions/session_id_demo_001 HTTP/1.1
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
  "message": "示例内容",
  "data": {
    "session_id": "session_id_demo_001",
    "status": "active",
    "session_expires_at": "2026-12-26T12:00:00Z"
  }
}
```

**补充示例**

**示例**：`GET /api/v1/identity/sessions/s_01`，`Authorization: Bearer example-at` → `200 R1 {"code":0,"message":"success","data":{"session_id":"s_01","status":"active","session_expires_at":"2026-12-21T00:00:00Z"}}`；已过期 → `401 R2`，`WWW-Authenticate: Bearer error="invalid_token"`，`{"code":401002,"message":"登录凭据已过期","data":null}`。

### 1.8 renewPlatformSession · POST /api/v1/identity/sessions/{session_id}/renewals

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/sessions/{session_id}/renewals`
- 调用方与用途：Rust 用上一代刷新凭证续期。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `DPoP` | 见公共约定 | 必填 | 公共配置 P。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |

- 适用约定：T、J、P、K；

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `session_id` | Path | `Id` | 是 | — |
| `refresh_token` | Body | string / password | 是 | format=password |

- Body：`refresh_token:secret`，须绑定路径会话和原生公钥。

**受管状态：** 发送方持有证明不等于设备已入管。

要求设备受管的会话续期及运行授权，由相应服务向可信设备权威核验；

已确认失管返回 `403001`，状态过期且不可刷新或必要依赖不可用返回 `503002`，均不签发新凭证。

不新增客户端自报设备状态字段。

设备权威接线及状态新鲜度须在实施前验收。

**响应约定**

- 响应：`200`，`data` 精确采用 §1.6 的七个字段，返回当前新代凭证，绝对截止保持不变。

错误 `400001/400002/401001/401002/403001/409001/409002/429002/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.desktop-session-pilot.yaml`；原分册的阶段和分支约束仍适用。

不要求有效访问令牌。

**Path：** `session_id:id`。

**Query：** 无。

条件写避免并发双发；超时以相同 K、旧代凭证、相同设备和新证明短窗恢复，已被下一代取代或过窗则不返回旧秘密；已确认异常复用撤销整个凭证族，不能安全恢复但不能认定异常时要求重登。

**调用示例**

按 `openapi.desktop-session-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/sessions/session_id_demo_001/renewals HTTP/1.1
Host: example.invalid
DPoP: <dpop-proof>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "refresh_token": "refresh_token_demo_001"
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
  "message": "示例内容",
  "data": {
    "session_id": "session_id_demo_001",
    "access_token": "example-placeholder-not-a-credential",
    "refresh_token": "refresh_token_demo_001",
    "token_type": "Bearer",
    "access_expires_at": "2026-12-26T12:00:00Z",
    "refresh_expires_at": "2026-12-26T12:00:00Z",
    "session_expires_at": "2026-12-26T12:00:00Z"
  }
}
```

**补充示例**

**示例**：`POST /api/v1/identity/sessions/s_01/renewals`，`Content-Type: application/json`，`DPoP: <proof>`，`Idempotency-Key: renew_demo_key_0001`，`{"refresh_token":"example-rt"}` → `200 R1 {"code":0,"message":"success","data":{"session_id":"s_01","access_token":"example-at-2","refresh_token":"example-rt-2","token_type":"Bearer","access_expires_at":"2026-12-20T00:20:00Z","refresh_expires_at":"2026-12-20T08:10:00Z","session_expires_at":"2026-12-21T00:00:00Z"}}`；已确认刷新过期 → `401 R2 {"code":401002,"message":"登录凭据已过期","data":null}`。

### 1.9 revokePlatformSession · DELETE /api/v1/identity/sessions/{session_id}

**接口概要**

- 方法：`DELETE`
- 路径：`/api/v1/identity/sessions/{session_id}`
- 调用方与用途：Rust 退出自己的会话。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Authorization` | 见公共约定 | 必填 | 公共配置 B。 |
| `DPoP` | 见公共约定 | 必填 | 公共配置 P。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |

- 适用约定：T、B、P、K。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `session_id` | Path | `Id` | 是 | — |

- Body：不发送。

**响应约定**

- 响应：`200`，`data.session_id:id`、`revoked_at:time`。

错误 `400002/401001/401002/403001/404001/409002/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.desktop-session-pilot.yaml`；原分册的阶段和分支约束仍适用。

**Path：** `session_id:id`。

**Query：** 无。

首次执行须正常验权；对同设备同原键的退出回执，短窗可针对本操作验证原令牌真实性、未超原截止、证明及回执绑定，仅返回原撤销时间，不恢复任何权限。

无响应或 `503` 时，Rust 仅可在原设备及回执恢复短窗内以原会话、原 K 和新证明核对该撤销操作，不恢复业务访问；恢复窗结束或服务端返回无法鉴别的 `401` 时，仍清本机凭证并显示「本机已退出，服务端退出未确认」。

没有持久撤销回执不显示服务端已退出；仅本机断开不调用此接口。

只影响该会话及其绑定委托，不撤销独立有效的工作负载授权。

**调用示例**

按 `openapi.desktop-session-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
DELETE /api/v1/identity/sessions/session_id_demo_001 HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
DPoP: <dpop-proof>
Idempotency-Key: example-request-0001
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "示例内容",
  "data": {
    "session_id": "session_id_demo_001",
    "revoked_at": "2026-12-26T12:00:00Z"
  }
}
```

**补充示例**

**示例**：`DELETE /api/v1/identity/sessions/s_01`，`Authorization: Bearer example-at`，`DPoP: <proof>`，`Idempotency-Key: logout_demo_key_001` → `200 R1 {"code":0,"message":"success","data":{"session_id":"s_01","revoked_at":"2026-12-20T00:12:00Z"}}`；访问他人会话 → `404 R2 {"code":404001,"message":"会话不存在或不可访问","data":null}`。

## 1A. 企业 Web 管理端会话（候选契约，未实施）

[Web 管理台 API 补充协议](<../03-客户端消费说明/大树企业 Web 管理台 API 补充协议 V1.0（评审稿）.md>) §2.1 是 Web 批次唯一目标 Cookie、关联初始化和内部验真契约，取代本节旧版单 Cookie 与单句柄验真描述；下表其余接口保留。§2.4 登记管理业务委托签发、验真，§3.1 登记四项目录读。补充协议 §2.1.1 是 Web 页面上下文绑定及 `409003` 的唯一候选线规：`GET /session`、续期、退出须校验 `X-Web-Context`，不因浏览器已换 Cookie 就承认旧页面意图；不影响原生会话线规。均待 Web 独立签审和联验，未实施；不影响桌面及 P0-BG。

### 1A.1 路由、凭证与调用边界

管理域名同源 HTTPS：`/api/v1/identity/web/*` 按路径转发给 Identity，`/api/v2/*` 由现有控制面 BFF 处理；浏览器不得访问 `/internal/*`，也不得使用 Web 会话访问 §1 的原生会话或 §3 的执行凭证接口。租户、环境及浏览器客户端注册由可信入口配置确定，不能由请求体、Cookie 内容或未受信转发头决定。生产首批仅开放已验收的企业 SSO 连接（无密码、桌面回环或原生兑换回退），复用稳定 `(tenant_id, employee_id)`。路径及方法以下表为候选；不改变 §1 的既有请求和返回。

会话凭证由 Identity 签发；浏览器关联 Cookie、每事务 Cookie 和分族 Cookie 的名称、属性、初始化与清理仅以补充协议 §2.1 为准。不同环境使用独立管理域名、客户端注册和会话作用域。凭据不进 URL、响应正文、JavaScript 存储、日志或业务下游；只在同源入口按批准的认证路径处理。首批回调仅支持已登记的顶层 GET 模式。

### 1A.2 接口清单

除回调重定向及明确的空正文外，沿用 §0 JSON 外壳、追踪、`no-store` 和 `405` 规则；不为 Cookie 会话返回 Bearer 挑战。浏览器认证写操作要求 HTTPS 管理页精确 `Origin`；登录启动另要求 `application/json`，拒绝跨源及缺失 Origin，不启用跨域凭证共享。续期、退出和所有启用的 `/api/v2` 浏览器写操作额外要求 `X-CSRF-Token`，由服务端对当前会话绑定值校验。厂商回调不用同源写规则，走独立事务校验。

| 方法及路径 | 请求与调用者 | 成功与约束 |
|---|---|---|
| `GET /api/v1/identity/web/login-providers` | 浏览器；无参数、无正文 | `200`，`data` 仅含 `items[]`（最多 50 项，无分页）；沿用 §1.1 的连接项结构，仅返回当前部署已启用的企业 Web SSO 连接（`wecom/dingtalk/feishu`，`login_enabled=true`，显示名 1–80 字符），不暴露账号；超限按 §1.1 不静默截断。 |
| `POST /api/v1/identity/web/login-transactions` | 浏览器；`connection_id:id`，可选 `return_to:string`（相对管理页面，默认管理首页） | `200`，`data` 返回 `authorization_url`（已登记企业提供方的绝对 HTTPS 地址）及 `expires_at:time`，不返回 `Location`。Identity 设置短期事务 Cookie，浏览器再导航到授权地址；Identity 校验连接及站内路由白名单，不得用 `return_to` 决定回调 URI。仅接受规范站内路径及对应路由允许的非敏感查询参数，拒绝绝对地址、协议相对地址、非规范编码和不在白名单的路径。新的登录启动替换当前浏览器的待完成事务；不重试旧回调。 |
| `GET /api/v1/identity/web/callbacks/{connection_id}` | 厂商浏览器导航；已登记连接原生 `code/state` 或受控失败参数，无正文 | 成功 `303` 到已校验站内路径，设置新会话 Cookie、清除事务 Cookie。服务端核对事务 Cookie、state、连接、租户/环境、精确 HTTPS 回调，以及适用的 nonce、PKCE 与成员身份；换码及本地签发不得重复。拒绝或结果未知走安全错误页及请求号，禁止回跳未知地址、重用上游码。 |
| `GET /api/v1/identity/web/session` | 浏览器；当前 Cookie，无参数 | `200`，`data` 含 `expires_at:time`（当前有效截止）、`absolute_expires_at:time`、`csrf_token:secret`；只读，不隐式续期。浏览器仅在内存保存 CSRF 值。 |
| `POST /api/v1/identity/web/session/renewals` | 浏览器；当前 Cookie、Origin、`X-CSRF-Token`，无正文 | `200`，返回与查询相同字段及新 Cookie；原子轮换句柄和 CSRF，保留原绝对截止；旧句柄不能用于业务请求。 |
| `DELETE /api/v1/identity/web/session` | 浏览器；当前 Cookie、Origin、`X-CSRF-Token`，无正文 | 持久撤销当前会话后 `204` 并清除同属性 Cookie；不退出桌面或其他独立会话。失效 `401`；依赖故障 `503` 不显示服务端退出成功。 |
| `POST /api/v1/identity/web/browser-initializations` | 浏览器；精确 Origin，无 Query/Body；补充协议 §2.1 | `204`；只初始化关联，不登录、不签发会话。 |
| `POST /internal/v1/identity/web/session-verifications` | 仅受信 BFF mTLS；`browser_handle`、`session_candidates` 和其余严格字段见补充协议 §2.1 | `200`，返回稳定员工、租户、环境、`expires_at`；不返回句柄或执行凭证。Identity 选取当前族当前代；BFF 从实际路由确定读写。不判业务授权。 |

### 1A.3 状态、并发与错误

- 登录事务、会话均由 Identity 持久化；事务建议 5 分钟。Web 空闲与绝对截止建议 30 分钟、8 小时，实施冻结时验证并公布租户策略，不因续期延长绝对截止。登录成功更换句柄，不能把登录前状态升级为会话；退出、停用与到期不可恢复。
- 同一会话并发续期只允许一次轮换，不向旧句柄重发秘密；客户端应串行续期，结果未知时查询当前浏览器会话，若无法确认可用会话则重新登录，不盲重试续期或业务写。业务操作仍按原幂等键和既有回查规则处理。登录响应不提供二次兑换，回调重放不能签发新会话。
- **续期与退出以服务端会话族为准。** 每次正式登录创建独立会话族，应用侧不公开族 ID；Cookie 和 CSRF 只标识其中当前一代。续期与退出对同一族串行提交（同一事务锁或等价的原子条件更新）。只有当前一代的有效句柄及匹配 CSRF 可发起退出；退出提交后整族不可用，已经发出、晚到或被浏览器重新写入的续期 Cookie 也不能恢复它。退出先提交时后续续期拒绝；续期先提交导致旧代退出失败时，返回失效 `401`，不清除可能属于新代的 Cookie，也不提示服务端退出成功。客户端只可携原 `X-Web-Context` 查询同族当前代并取得当前 CSRF；能确认仍为原族且用户再次明确确认，才可重新提交退出。不同上下文按补充协议 §2.1.1 阻断并废弃旧退出意图；无法取得当前代或结果未知则显示未确认。并发验收须覆盖双标签页、响应乱序、退出提交后旧代及新代均拒绝。此为候选契约，未实施。
- 缺失或无效 `401001`，确认过期 `401002`；Origin/CSRF、已确认越权或成员停用按 `403001`；同次轮换冲突 `409001`，速率限制 `429002`，必要存储或目录故障 `503001/503002`。回调使用安全页面而非 JSON，失败只显示请求号。对组织变化、撤权和服务不可用按 §4 及业务契约判断，不用旧 Cookie 里的任何组织或角色事实兜底。

## 2. 租户认证策略与内部账号管理

租户类型、环境归属、企业连接及目录成员键由受信登记和权威证据确定，不新增客户端输入。目标允许同一获准企业的同提供方多个不同应用，连接应逐条核验；旧实现按登录方式去重，在策略读写及迁移未通过前不得宣称同提供方多连接已开放。新增准入登记不改变桌面会话报文或现有错误语义。各连接必须以权威证据把应用范围内的主体解析到同一企业租户的唯一目录命名空间和稳定员工键；该键用于主体去重，外部四元组仅用于绑定去重。不能可靠解析的连接不得启用首次自动入驻；跨目录别名映射未冻结前不支持自动归并。冲突或未知不签发、不覆盖绑定，也不按姓名、邮箱或手机号匹配。正式环境按技术方案 §6.1 从身份空库基线初始化，旧试点兼容脚本不作为发布前置。

§2.1–2.8 只允许登记的控制面管理服务或身份管理服务通过 mTLS 调用；不对桌面开放。管理写操作必须携带幂等键、可信审计主体和理由，服务端按租户及对象管理权限校验，成功后递增适用版本并产生审计及必要撤权事实。§2.9 是独立目录同步入口，以来源版本幂等并使用目录专用身份，不接受管理服务或员工凭据代替。

### 2.1 getAuthPolicy · GET /internal/v1/identity/auth-policies/{tenant_id}

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/identity/auth-policies/{tenant_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | string | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_id` | Path | `Id` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.admission-revocation-target.yaml`；原分册的阶段和分支约束仍适用。

读取租户认证策略：租户类型、启用的登录方式、外部连接、同一企业的多连接配置、组织目录来源和入驻模式。

租户类型及默认租户归属由服务端权威确定；

独立企业租户仅允许已核验的企业微信、飞书、钉钉企业连接，禁止通过策略修改启用密码或个人登录，也不得把已放行企业连接改成逐人审批、资源授权或预绑定才准入；

准入仍须命中当前有效成员事实。

上述新增约束待实现及契约冻结。

不得返回密码校验材料或未授权租户信息。

`404001` 不枚举租户。

**调用示例**

按 `openapi.admission-revocation-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /internal/v1/identity/auth-policies/tenant_id_demo_001 HTTP/1.1
Host: example.invalid
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "示例内容",
  "data": {
    "tenant_id": "tenant_id_demo_001",
    "tenant_kind": "personal",
    "revision": 1,
    "methods": [
      {
        "method": "localaccount"
      }
    ],
    "allow_multi_source": false,
    "directory_source": "internal",
    "enrollment_mode": "admin"
  }
}
```

### 2.2 putAuthPolicy · PUT /internal/v1/identity/auth-policies/{tenant_id}

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/identity/auth-policies/{tenant_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | string | 否 | — |
| `Idempotency-Key` | string | 是 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `tenant_id` | Path | `Id` | 是 | — |
| `expected_revision` | Body | integer | 是 | minimum=0 |
| `methods` | Body | `Methods` | 是 | 外部连接 ID 不得重复（服务端跨项校验），允许相同提供方多个应用。；minItems=1；maxItems=50 |
| `allow_multi_source` | Body | boolean | 是 | — |
| `directory_source` | Body | `DirectorySource` | 是 | — |
| `enrollment_mode` | Body | `EnrollmentMode` | 是 | — |
| `reason` | Body | string | 是 | 服务端另校验 UTF-8 字节数不超过 500；minLength=1；maxLength=500 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.admission-revocation-target.yaml`；原分册的阶段和分支约束仍适用。

更新完整策略快照。

目标 JSON 必填 `expected_revision:uint`（首次创建为 `0`，更新为当前版本）、`methods`（1–50 个启用入口）、`allow_multi_source:boolean`（多于一个入口必须为 `true`）、`directory_source`（`internal` / `wecom` / `dingtalk` / `feishu`）、`enrollment_mode`（`admin` / `invite` / `approval` / `directory`）、`reason`（非空，最多 500 UTF-8 字节，不含凭据）。

`methods[]` 项为 `method`（`localaccount` / `wecom` / `dingtalk` / `feishu` / `wechat`）；

外部入口必须引用本租户、本环境已核验的 `connection_id`，按连接 ID 全局去重，允许同一提供方的多个不同应用；

`localaccount` 至多一项且不填连接 ID。

连接来源类型不可改写。

默认个人租户只允许密码及已开放的个人认证来源，目录为 `internal`；

独立企业租户仅允许同一已核验企业的企业来源，`enrollment_mode=directory`，目录来源须匹配服务端登记的唯一权威目录，不接受以登录应用代替目录权威。

禁止 `localaccount`、`wechat` 或逐人审批准入。

目录具体实例由可信登记确定，不由请求自报。

策略不得改变租户类型、环境归属或目录成员键。

目标 GET/PUT 成功均为 `200`，返回 `tenant_id`、`tenant_kind`（`personal` / `enterprise`，只读）、`revision`、`methods`（按 `method,connection_id` 稳定排序）、`allow_multi_source`、`directory_source`、`enrollment_mode`。

GET 使用 T、M，无正文，只返回当前生效策略。

PUT 使用 T、J、M、K，管理主体由可信委托取得。

幂等范围含环境、租户、管理主体及操作；

匹配原键先复核权限。

可读原回执期间，同键同参返回该命令实际提交的版本和原快照，即使已有后续版本；

不重复执行变更，也不表示返回版本仍生效。

要确认当前生效状态应另行 GET。

同键异参为 `409002`；

无原回执且 `expected_revision` 与当前策略修订不符时，目标返回 `412 / 412001`。

仅版本匹配但当前业务状态明确禁止变更时返回 `409 / 409001`；

两类拒绝均不作为推断旧命令未提交的依据。

拒绝跨租户对象 `404001`、无管理权限 `403001`，权威不可用 `503002`。

当前试点已按审计快照恢复原提交版本，但版本冲突仍返回 `409001`，按 method 去重、最多五项、响应无 `tenant_kind`；

目标状态码、租户与多连接契约须在调用双方同步切换后另验。

策略、审计和认证来源生效/撤权事实必须原子提交；

不能确认登录来源可用或完成撤权时不得写入新版本。

禁止隐式切换或在来源故障时自动回退其他来源。

认证来源停用只撤销依赖该来源的会话和委托，不改变内部员工主体。

当前仅提供显式组合的 PostgreSQL 适配器；

实际部署仍需接入租户管理员鉴权与生效/撤权权威，不默认开放。

**调用示例**

按 `openapi.admission-revocation-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
PUT /internal/v1/identity/auth-policies/tenant_id_demo_001 HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "expected_revision": 1,
  "methods": [
    {
      "method": "localaccount"
    }
  ],
  "allow_multi_source": false,
  "directory_source": "internal",
  "enrollment_mode": "admin",
  "reason": "示例内容"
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
  "message": "示例内容",
  "data": {
    "tenant_id": "tenant_id_demo_001",
    "tenant_kind": "personal",
    "revision": 1,
    "methods": [
      {
        "method": "localaccount"
      }
    ],
    "allow_multi_source": false,
    "directory_source": "internal",
    "enrollment_mode": "admin"
  }
}
```

### 2.3 createInternalAccount · POST /internal/v1/identity/accounts

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/accounts`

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

创建或邀请已有内部员工账号。

请求包括 `tenant_id`、`employee_id`、租户内账号标识、初始密码设置方式和审计理由；

不得由客户端直接提交明文密码进入日志或消息系统。

账号创建必须命中既有员工事实，不自动创建员工。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/identity/accounts HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "tenant_id": "tenant_demo_001",
  "employee_id": "employee_demo_001"
}
```

### 2.4 updateInternalAccount · PATCH /internal/v1/identity/accounts/{account_id}

**接口概要**

- 方法：`PATCH`
- 路径：`/internal/v1/identity/accounts/{account_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `account_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

成功 `200` 返回 `data:{account_id,revision,generation,status}`，其中 `revision` 是改名后的资料修订号，`generation` 是不受改名影响的密码代次。

**行为与补充说明**

仅修改默认个人租户内部密码账号的登录名，不修改账号 ID、`employee_id`、密码或状态。

路径 `account_id:id`；

请求头 T、J、M、K；

Body 严格仅含 `tenant_id:id`、`login:string`（1–128 UTF-8 字节，无首尾空白）、`expected_revision`（正整数，当前账号资料修订号；新账号从 `1` 开始；上限小于 JSON 最大安全整数）、`reason:string`（1–500 UTF-8 字节，非全空白），均必填且不可为 null。

`tenant_id` 只作范围定位，实际权限由服务端核验。

同键同参重新授权后取原提交回执，不改写账号或审计；

同键异参 `409002`，无原回执且资料修订不匹配时目标返回 `412 / 412001`；

版本匹配但登录名已占用时返回 `409 / 409001`。

候选 026 当前对两类冲突均返回 `409001`，独立切换后才能按目标验收。

未知结果用同原键核对；

遇修订冲突须读回受权的当前资料版本，不得将旧请求换键覆盖。

当前受权资料读接口尚未装配；

不得直接发布为完整后台管理能力。

停用、解锁、重置密码使用各自命令，不能通过 PATCH 顺带更新。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
PATCH /internal/v1/identity/accounts/account_id_demo_001 HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "expected_revision": 1,
  "login": "login_demo_001",
  "reason": "示例内容",
  "tenant_id": "tenant_id_demo_001"
}
```

### 2.5 resetInternalAccountPassword · POST /internal/v1/identity/accounts/{account_id}/password-resets

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/accounts/{account_id}/password-resets`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `account_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

管理员触发密码重置，使用一次性设置流程或受控临时凭据；不返回可长期复用的明文密码。密码代次递增，旧会话和旧密码不得恢复。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/identity/accounts/account_id_demo_001/password-resets HTTP/1.1
Host: example.invalid
```

### 2.6 unlockInternalAccount · POST /internal/v1/identity/accounts/{account_id}/unlock

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/accounts/{account_id}/unlock`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `account_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

清除锁定状态并保留审计事实；不能恢复已禁用账号。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/identity/accounts/account_id_demo_001/unlock HTTP/1.1
Host: example.invalid
```

### 2.7 disableInternalAccount · POST /internal/v1/identity/accounts/{account_id}/disable

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/accounts/{account_id}/disable`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `account_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

停用个人租户内部密码账号并提交该账号来源的撤权；

后续依赖该账号的登录、续期、委托兑换和网关核验均拒绝。

不扩大为员工全局停用；

确需员工级撤权使用 §4.1。

保留任务及审计归属，不删除历史事实。

§2.3–2.7 仅管理默认个人租户密码账号，不作为企业员工开户入口。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/identity/accounts/account_id_demo_001/disable HTTP/1.1
Host: example.invalid
```

### 2.8 createIdentityBinding / deleteIdentityBinding

`POST /internal/v1/identity/bindings` 与 `DELETE /internal/v1/identity/bindings/{binding_id}` 用于受审计的外部身份绑定和解绑。企业绑定仅以当前有效的权威目录成员事实为依据；邀请、审批或管理员核验只能补充审计证据，不能代替成员资格。服务端校验同环境、租户、连接和目录稳定成员键，禁止按姓名、邮箱、手机号合并，禁止人工覆盖冲突映射。首次企业登录按 §1.5 自动建档，不要求调用管理绑定接口。解绑只撤销该来源及其依赖授权，不删除内部员工；个人身份绑定采用个人租户自身的获准来源规则。

**候选管理适配器边界（027，未开放）：** 创建和解绑均先由专用授权器核验目标，取得可信环境、连接及审计主体。创建只登记已有、当前有效且未被管理员禁用的权威映射；环境字段若存在仅作一致性断言。创建回执 `data:{binding_id,status:registered}` 只证明原登记命令已提交；同环境、租户、主体和原键的同参重放只返回原登记回执，不读作当前有效，也不改 `active`、`verified_until` 或审计；同键异参为 `409002`。解绑返回 `data:{binding_id,status:unlinked}`；同键同参回原结果，同键异参 `409002`，不重复写审计。首次解绑原子写入管理员禁用事实、推进当前绑定失效边界并撤销该来源的桌面会话；目录同步不得解除管理员禁用，试点对企图重新设为活跃的快照返回 `403001`，不声称已应用。正式恢复须由单独授权命令建立新有效事实且不得复活旧会话／委托；恢复路由和跨服务撤权尚未装配。旧版 026/027 已落库的环境须另评迁移，不在原库覆盖候选脚本。

### 2.9 syncEmployeeBinding · PUT /internal/v1/identity/connections/{connection_id}/employee-bindings/{provider_subject_id}

**接口概要**

- 方法：`PUT`
- 路径：`/internal/v1/identity/connections/{connection_id}/employee-bindings/{provider_subject_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Path | 见原约定 | 是 | 路径占位参数。 |
| `provider_subject_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

成功 `200` 返回 `source_revision,active,verified_until`；

**行为与补充说明**

**现有试点：** 仅接受登记的目录同步专用 mTLS 身份；

T、J，无 K（由连接、外部主体及来源版本保障幂等）。

租户、环境、提供方和应用由可信连接确定。

两个路径参数均为 `id`。

请求严格包含 `employee_id:id`、`source_revision`（正 int64）、`active:boolean`、`verified_until:time`（最多微秒精度）。

不是登录许可或凭据。

相同版本及字段返回原事实，不延长核验时限；

旧版本或同版本变化拒绝；

核验有效期试点最多 15 分钟，停用原子撤销已有会话。

错误及线规见 `openapi.binding-sync-pilot.yaml`，未知响应以原版本及字段核对。

**目标增量（未实现）：** 复用同一路径及回执，企业请求另必填 `directory_ref:id`、`directory_member_ref:id`，`employee_id` 可省略；

若提供只作一致性断言，不是分配主体的依据。

服务端以权威目录稳定成员键复用或原子建档（候选迁移 029），核验来自登记目录的成员及连接事实；

未知成员的停用快照不得创建有效员工。

跨应用对同一成员并发首次建档只能产生一个主体。

旧来源版本 `409001`、同版本异参 `409002`、映射冲突 `409001`；

`source_revision` 是源事件排序与去重坐标，不是客户端编辑前置条件，不使用 `412001`。

不得自动换绑。

停用、遗漏事件后补偿、核验到期均须更新在线拒绝事实；

新版本恢复资格不恢复旧会话或旧委托。

版本必须由权威源为每个绑定单调推进，不能以到达时间替代；

漏送、跳号或来源切换须先核对权威快照。

目标增量未通过迁移、目录源真实排序及在线撤权验收前，只能使用原试点报文。

**管理变更与撤权作用域（目标）：** `PATCH /accounts/{account_id}` 不接受状态转换字段；

停用只由 `/disable` 受理，解锁不恢复已停用账号。

账号写操作在冻结前补齐字段白名单、缺省／null 规则、条件修订、同键回执及冲突映射。

目录同步的 `active` 只表示当前连接的绑定是否有效，不作为员工状态写接口；

单连接解绑不得撤销其他有效连接。

员工级停用只能由有权目录或管理调用方携带员工级证据走 §4.1；

新事实不得恢复旧会话或旧委托。

状态未知不等于员工停用，也不能用旧正向权限继续放行。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
PUT /internal/v1/identity/connections/connection_id_demo_001/employee-bindings/provider_subject_id_demo_001 HTTP/1.1
Host: example.invalid
```

## 3. 运行委托及网关凭证

**凭据不互用：** §1.6/§1.8 的平台 `Bearer` 只用于平台接入；§1.7 使用平台访问凭据，§1.9 还要求原生持有证明，续期使用刷新凭据及原生证明，不依赖当前访问令牌。§3.1 同时核对平台访问凭据与原生证明，返回的受约束凭据只供登记的受管网关，不接受平台 `Bearer` 直接推理。原生网关 DPoP 挑战、重放窗口和错误行为仍须双方按路由联合冻结，不改变现有试点。普通直连 MCP 不走本节签发或兑换，由源端实施其业务鉴权；只有明确受管的 MCP 使用独立受众和受管入口。

### 3.0 首批执行鉴权矩阵与固定请求样例

本节冻结首批调用方向、证明归属和验收边界；不改变公开 OpenAPI，不把候选接口标成已接线。原生登录、续期与退出继续按 §1 执行。

| 场景 | 向哪里申请 | Identity 必须核验的权威事实 | 目标凭据与限制 |
|---|---|---|---|
| 桌面交互 `HARNESS/INTERACTIVE` | Rust 原生层 → BFF `POST /api/v2/runtime-delegations`；BFF → Identity 委托签发 | 当前平台会话、实际受管设备、交互会话归属及租户/环境、当前权限、精确配置。客户端 `session_id` 只是定位值 | 原生层用 §3.1 兑换；仅目标网关可用，不可用于正式任务或任务预算 |
| 桌面正式任务 `HARNESS/TASK` | 先由同一受管设备经 BFF 领取 `LOCAL`，再调用同一公开委托路径 | 除上述设备及平台会话外，向任务中心查当前 `LOCAL` 任务、尝试、领取、执行纪元及精确配置；取消请求、终态、过期或旧纪元拒绝 | 领取引导引用不等于委托或令牌；原生层独立兑换，不能使用后台租约 |
| 后台 `WORKER/TASK` | 独立 Worker 身份经任务中心领取 `BACKGROUND`，直连 Identity §3.4.1 | Identity 以专用动作身份回读任务中心；使用 `worker-runtime-authorizations` 判定及必要绑定/配置读回，不信自报员工或环境 | 使用 §3.4.1 的严格报文；临时凭据绑定实际证书、原租约和单一模型目标；续租不自动续签 |
| 运行目录与实际网关 | `GET /catalog` 使用独立运行目录受众；模型与 MCP 按目标分别授权 | 实际网关从受信连接确定自身受众，验证持有者、当前策略、配置版本、会话或执行围栏；目录、浏览权限与网关调用不互认 | 各受众及动作单独登记；具体部署值不得由客户端指定。发送前最终复核，依赖不明不发；原调用未知不换键重发 |

**桌面固定样例**：以下两条均为 `POST /api/v2/runtime-delegations`，使用当前原生平台访问凭据、`Content-Type: application/json` 和各自的 `Idempotency-Key`。仅返回委托引用、绑定、实际受众和截止，不返回网关令牌。BFF 不能直接把下列公开报文转发成 §3.2 的内部报文；桌面受信证明的签发与读回仍需接线验证。

```json
{"execution_subject":"HARNESS","context":{"kind":"INTERACTIVE","session_id":"session_demo"},"target":{"kind":"MODEL_GATEWAY","runtime_config_ref":{"id":"cfg_demo","version_id":"v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"}}}
```

```json
{"execution_subject":"HARNESS","context":{"kind":"TASK","task_id":"task_demo","attempt_id":"attempt_demo","claim_id":"claim_demo","epoch":1},"target":{"kind":"MODEL_GATEWAY","runtime_config_ref":{"id":"cfg_demo","version_id":"v1","digest":"sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"}}}
```

**验收顺序**：先按 §3.4.1 验 `P0-BG`，再独立验 `P0-LOCAL`。两条均须拒绝错误受众、错误持有者、旧纪元和撤权后的新调用；上游超时未知须保持原调用坐标查证。已经通过的组件测试、旧治理试点和临时凭据兑换不代替真实网关的预占、发送、结算及受管成果回读。

### 3.1 exchangeNativeGatewayToken · POST /api/v1/identity/gateway-token-exchanges

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/gateway-token-exchanges`
- 调用方与用途：受管 Rust 以原委托兑换或续签。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `Authorization` | 见公共约定 | 必填 | 公共配置 B。 |
| `DPoP` | 见公共约定 | 必填 | 公共配置 P。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |

- 适用约定：T、J、B、P、K。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `delegation_ref` | Body | id | 见原约定 | 原文字段说明见下。 |
| `audience` | Body | id`（必须等于原委托实际受众） | 见原约定 | 原文字段说明见下。 |

- Path/Query：无。

- Body：`delegation_ref:id`、`audience:id`（必须等于原委托实际受众）。

**响应约定**

- 响应：`200`，`data.access_token:secret`、`token_type:DPoP`（候选线规）、`audience:id`、`expires_at:time`。

错误 `400001/400002/401001/401002/403001/404001/409001/409002/429002/503001/503002`。

**行为与补充说明**

同键同参有效时短窗恢复原结果，不延长；续签是新兑换，用新键且原委托有效。

网关令牌不得进 React、普通日志或提示词，不用续签结果自动重放原推理请求。

**调用示例**

按 `openapi.identity-execution-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/gateway-token-exchanges HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
DPoP: <dpop-proof>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "binding": {
    "task_id": "task_001",
    "attempt_id": "attempt_001",
    "claim_id": "claim_001",
    "epoch": 1,
    "effective_runtime_config_ref": {
      "id": "effective_config_001",
      "version_id": "effective_config_v1",
      "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
    }
  },
  "delegation_ref": "delegation_model_001",
  "mode": "EXCHANGE",
  "prior_credential_id": null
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
    "credential_id": "credential_001",
    "access_token": "fixture_not_a_credential",
    "token_type": "Bearer",
    "audience": "model-gateway-test",
    "target": {
      "kind": "MODEL_GATEWAY",
      "runtime_config_ref": {
        "id": "effective_config_001",
        "version_id": "effective_config_v1",
        "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
      }
    },
    "expires_at": "2026-12-20T04:06:00Z",
    "binding": {
      "task_id": "task_001",
      "attempt_id": "attempt_001",
      "claim_id": "claim_001",
      "epoch": 1,
      "effective_runtime_config_ref": {
        "id": "effective_config_001",
        "version_id": "effective_config_v1",
        "digest": "sha256:ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
      }
    }
  }
}
```

**补充示例**

**示例**：`POST /api/v1/identity/gateway-token-exchanges`，`Content-Type: application/json`，`Authorization: Bearer example-at`，`DPoP: <proof>`，`Idempotency-Key: native_xchg_key_001`，`{"delegation_ref":"dlg_01","audience":"gw-model-demo"}` → `200 R1 {"code":0,"message":"success","data":{"access_token":"example-gt","token_type":"DPoP","audience":"gw-model-demo","expires_at":"2026-12-20T00:14:00Z"}}`；受众不符 → `403 R2 {"code":403001,"message":"不允许该调用范围","data":null}`。

### 3.2 issueRuntimeDelegation · POST /internal/v1/identity/runtime-delegations

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/runtime-delegations`
- 调用方与用途：控制面（仅桌面路径）、Worker；

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerBearer`。 |

- 适用约定：T、J、M、K。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `execution_subject` | Body | `WORKER` | 是 | — |
| `context` | Body | `TaskContext` | 是 | — |
| `target` | Body | `Target` | 是 | — |
| `authorization_ref` | Body | id`（由各自权威域发出、身份域读回，绑定调用者、租户、环境及原员工；不等于网关令牌） | 见原约定 | 原文字段说明见下。 |
| `runtime_config_ref` | Body | id | 见原约定 | 原文字段说明见下。 |
| `execution_target` | Body | enum(harness,worker,dify) | 见原约定 | 原文字段说明见下。 |
| `context_kind` | Body | enum(interactive,task) | 见原约定 | 原文字段说明见下。 |
| `target_kind` | Body | enum(model,mcp) | 见原约定 | 原文字段说明见下。 |
| `resource_version_ref` | Body | id | 见原约定 | 原文字段说明见下。 |

- Path/Query：无。

- Body：`authorization_ref:id`（由各自权威域发出、身份域读回，绑定调用者、租户、环境及原员工；不等于网关令牌）、`runtime_config_ref:id`、`execution_target:enum(harness,worker,dify)`、`context_kind:enum(interactive,task)`、`target_kind:enum(model,mcp)`、`resource_version_ref:id`、`tool_refs[]:id`（仅 MCP，可选；省略不扩大权限，按授权证明中的明确子集，无子集拒绝）。

任务证明读回 `task_id,attempt_id,claim_id,epoch` 或 Dify 节点证明；

交互只准 harness 且须读回原生会话及设备。

不得自报 `employee_id`、`audience` 或扩大版本范围。

证明发行与读回契约待专项冻结。

**响应约定**

- 响应：`200`，`data.delegation_ref:id`、`audience:id`、`environment_ref:id`、`context_kind`、`execution_target`、`model_refs[]:id`（模型恰一确切版本；MCP 空数组）、`policy_revision:id`、`expires_at:time`。

错误 `400001/400002/400003/401001/403001/404001/409001/409002/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.worker-credentials-pilot.yaml`；原分册的阶段和分支约束仍适用。

大树工作流节点按 §3.4.2 的 WORKFLOW 分支申请。

以下 `dify` 取值仅属历史平铺报文对照，不是大树目标实现。

同键有效重放返原引用和原截止；确知委托过期且仍有权 `409001`，终态不恢复；未确定首笔结果不换键。

此响应不含令牌。

**调用示例**

按 `openapi.worker-credentials-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/identity/runtime-delegations HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Authorization: Bearer <service-or-user-token>
```

**补充示例**

**示例**：`POST /internal/v1/identity/runtime-delegations`，`mTLS: control-plane（握手注记，非 Header）`，`Content-Type: application/json`，`Idempotency-Key: delegate_demo_key_01`，`{"authorization_ref":"authz_01","runtime_config_ref":"cfg_01","execution_target":"harness","context_kind":"interactive","target_kind":"model","resource_version_ref":"mv_01"}` → `200 R1 {"code":0,"message":"success","data":{"delegation_ref":"dlg_01","audience":"gw-model-demo","environment_ref":"demo","context_kind":"interactive","execution_target":"harness","model_refs":["mv_01"],"policy_revision":"pr_01","expires_at":"2026-12-20T00:20:00Z"}}`；同键不同配置 → `409 R2 {"code":409002,"message":"同一幂等键请求不一致","data":null}`。

### 3.3 exchangeWorkloadGatewayToken · POST /internal/v1/identity/gateway-token-exchanges

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/gateway-token-exchanges`
- 调用方与用途：Worker 或大树工作流引擎的受信节点执行工作负载以自身服务身份兑换。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerBearer`。 |

- 适用约定：T、J、M、K。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding` | Body | `Binding` | 是 | — |
| `delegation_ref` | Body | `Id` | 是 | — |
| `mode` | Body | `EXCHANGE` / `RENEW` | 是 | — |
| `prior_credential_id` | Body | 按 Schema 分支 | 是 | — |
| `audience` | Body | id | 见原约定 | 原文字段说明见下。 |

- Path/Query：无。

- Body：`delegation_ref:id`、`audience:id`；

原租约/节点权限由身份服务在线读回，不接收员工登录令牌。

**响应约定**

- 响应：`200`，`data.access_token:secret`、`token_type:Bearer`（证书约束，不是普通可转用 Bearer）、`audience:id`、`expires_at:time`。

错误 `400001/400002/401001/403001/404001/409001/409002/429002/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.worker-credentials-pilot.yaml`；原分册的阶段和分支约束仍适用。

旧 Dify 专属身份桥不作为目标开发；

新工作流执行证明须绑定实际运行、节点、任务尝试、执行纪元和发布版本，身份域在线核验后才可兑换，精确字段与工作流专项契约另行收敛。

同键恢复、续签策略同 §3.1；领用与使用必须满足证书绑定及执行尝试，租约续期独立。

**调用示例**

按 `openapi.worker-credentials-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/identity/gateway-token-exchanges HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Authorization: Bearer <service-or-user-token>
```

**补充示例**

**示例**：`POST /internal/v1/identity/gateway-token-exchanges`，`mTLS: worker-demo（握手）`，`Content-Type: application/json`，`Idempotency-Key: workload_xchg_key_1`，`{"delegation_ref":"dlg_worker","audience":"gw-model-demo"}` → `200 R1 {"code":0,"message":"success","data":{"access_token":"example-wgt","token_type":"Bearer","audience":"gw-model-demo","expires_at":"2026-12-20T00:14:00Z"}}`；旧租约 → `403 R2 {"code":403001,"message":"执行授权已失效","data":null}`。

### 3.4 verifyGatewayToken · POST /internal/v1/identity/gateway-token-verifications

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/gateway-token-verifications`
- 调用方与用途：仅登记的 Higress 运行入口；

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerGatewayBearer`。 |

- 适用约定：T、J、M。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `credential_id` | Body | `Id` | 是 | — |
| `binding` | Body | `Binding` | 是 | — |
| `audience` | Body | `Id` | 是 | — |
| `target` | Body | `Target` | 是 | — |
| `holder_proof_ref` | Body | `Id` | 是 | — |
| `access_token` | Body | secret`（禁止记录） | 见原约定 | 原文字段说明见下。 |
| `invocation_id` | Body | id | 见原约定 | 原文字段说明见下。 |
| `stage` | Body | enum(admission,pre_upstream) | 见原约定 | 原文字段说明见下。 |
| `environment_ref` | Body | id | 见原约定 | 原文字段说明见下。 |
| `action` | Body | id | 见原约定 | 原文字段说明见下。 |
| `resource_version_ref` | Body | id | 见原约定 | 原文字段说明见下。 |
| `tool_ref` | Body | id`（MCP 调用工具时条件必填） | 见原约定 | 原文字段说明见下。 |
| `sender_binding_ref` | Body | id`（网关已验原始持有证明或 mTLS 发送方后的绑定指纹；只接受受信网关提交，不接受外部 Header 填充） | 见原约定 | 原文字段说明见下。 |

- Path/Query：无。

- Body：`access_token:secret`（禁止记录）、`invocation_id:id`、`stage:enum(admission,pre_upstream)`、`audience:id`、`environment_ref:id`、`action:id`、`resource_version_ref:id`、`tool_ref:id`（MCP 调用工具时条件必填）、`sender_binding_ref:id`（网关已验原始持有证明或 mTLS 发送方后的绑定指纹；只接受受信网关提交，不接受外部 Header 填充）。

**响应约定**

- 响应：`200`，`data.delegation_ref:id`、`tenant_id:id`、`employee_id:id/null`（键必须有，只有获准无人归因应用可空；员工任务不可空）、`execution_subject_ref:id`、`policy_revision:id`、`project_ref:id/null`（键必须有，无项目时才空）、`task_id:id/null`、`attempt_id:id/null`（键必须有，交互时为空），`verified_at:time`；仅说明此次校验，不是可再用的准入票据。

错误 `400001/400002/401001/401002/403001/404001/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.worker-gateway-verification-pilot.yaml`；原分册的阶段和分支约束仍适用。

验证物理调用，预占后最终检查。

POST 只读判定；无 K，不写计量或消费原始网关请求的证明两次，预上游检查复核同一 `invocation_id` 的真实绑定和新权威状态；不可缓存正向许可。

**调用示例**

按 `openapi.worker-gateway-verification-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/gateway-token-verifications HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "credential_id": "credential_id_demo_001",
  "binding": {
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "claim_id": "claim_id_demo_001",
    "epoch": 1,
    "effective_runtime_config_ref": {
      "id": "id_demo_001",
      "version_id": "version_id_demo_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  },
  "audience": "audience_demo_001",
  "target": {
    "kind": "MODEL_GATEWAY",
    "runtime_config_ref": {
      "id": "id_demo_001",
      "version_id": "version_id_demo_001",
      "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  },
  "holder_proof_ref": "holder_proof_ref_demo_001"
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
  "message": "示例内容",
  "data": {
    "credential_id": "credential_id_demo_001",
    "binding": {
      "task_id": "task_id_demo_001",
      "attempt_id": "attempt_id_demo_001",
      "claim_id": "claim_id_demo_001",
      "epoch": 1,
      "effective_runtime_config_ref": {
        "id": "id_demo_001",
        "version_id": "version_id_demo_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    },
    "audience": "audience_demo_001",
    "target": {
      "kind": "MODEL_GATEWAY",
      "runtime_config_ref": {
        "id": "id_demo_001",
        "version_id": "version_id_demo_001",
        "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    },
    "execution_subject_ref": "execution_subject_ref_demo_001",
    "tenant_ref": "tenant_ref_demo_001",
    "employee_id": "employee_id_demo_001",
    "project_ref": "project_ref_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "lane_key": "lane_key_demo_001",
    "authorization_ref": "authorization_ref_demo_001",
    "checked_at": "2026-12-26T12:00:00Z",
    "valid_until": "2026-12-26T12:00:00Z"
  }
}
```

**补充示例**

**示例**：`POST /internal/v1/identity/gateway-token-verifications`，`mTLS: gateway-demo（握手）`，`Content-Type: application/json`，`{"access_token":"example-gt","invocation_id":"call_01","stage":"pre_upstream","audience":"gw-model-demo","environment_ref":"demo","action":"infer","resource_version_ref":"mv_01","sender_binding_ref":"proof_01"}` → `200 R1 {"code":0,"message":"success","data":{"delegation_ref":"dlg_01","tenant_id":"tenant_demo","employee_id":"emp_01","execution_subject_ref":"device_01","policy_revision":"pr_01","project_ref":null,"task_id":null,"attempt_id":null,"verified_at":"2026-12-20T00:12:05Z"}}`；权限服务不可达 → `503 R2 {"code":503002,"message":"当前无法核验授权","data":null}`。

### 3.4.1 WORKER/TASK 首条后台联调的具体线规（现有适配器）

首条 `BACKGROUND` 任务使用下列已经有处理器的 WORKER/TASK 分支。§3.2–3.4 的通用草案用于语义追溯，不是该分支的可发送报文；不可混用旧平铺字段或把本分支当成其他执行主体的实现。秘密只在可信工作负载及实际网关边界中处理。

**本轮评审决定：** 首批保持现行 WORKER/TASK 请求与响应，Higress 负责两阶段关联；不把 `access_token`、`invocation_id` 或 `stage` 加进现行 Body，不以请求头代替网关验证的持有者证明。核验操作以 `dashu-identity/openapi.worker-gateway-verification-pilot.yaml` 为现行适配器线规，仅用于该分支联调，不代表生产路由已开放。企业 Web 会话仍按 §1A 独立评审，不纳入本轮上线判断。

| 现有路径 | WORKER/TASK 实际请求字段及回执 |
|---|---|
| `POST /internal/v1/identity/runtime-delegations` | mTLS、专用工作负载凭据、幂等键；Body 为 `execution_subject=WORKER`、`context={kind:TASK,task_id,attempt_id,claim_id,epoch}`、`target={kind:MODEL_GATEWAY,runtime_config_ref:{id,version_id,digest}}`，模型目标不传 `resource_ids`。回执含独立 `delegation_ref`、`execution_subject`、`audience`、`environment_ref`、`context`、`target`、`model_refs`、`expires_at`、`policy_revision`，不能与领取引导引用等同。 |
| `POST /internal/v1/identity/gateway-token-exchanges` | 同一工作负载及原委托；Body 为 `binding={task_id,attempt_id,claim_id,epoch,effective_runtime_config_ref:{id,version_id,digest}}`、`delegation_ref`、`mode=EXCHANGE\|RENEW`、`prior_credential_id`（EXCHANGE 为 null；RENEW 为原凭据 ID）。回执含 `credential_id,access_token,token_type,audience,target,expires_at,binding`。短期凭据上界不超过委托及领取，适配器最大配置为 5 分钟；不因续签延长原委托。 |
| `POST /internal/v1/identity/gateway-token-verifications` | 实际受管网关固定 mTLS 证书决定 audience；Authorization 为待核验 Bearer，不再放 Body。Body 为 `credential_id,binding,audience,target,holder_proof_ref`。网关实际验证发送方后提供 holder 证明，不接受 Worker 自报 Header；Identity 读当前持有者、任务执行绑定、锁定配置与凭据，再通过专属 mTLS 调 任务中心 `/internal/v1/worker-runtime-authorizations`，并重验身份事实。返回实际归因、`authorization_ref,checked_at,valid_until` 及请求绑定；当前 `valid_until=checked_at`，仅是时点判定，不是未来有效的物理发送许可。 |

**同一物理调用的两次核验（P0-BG 目标门禁）：** 先采用不改现有 WORKER 报文的兼容路径。Higress 的受信运行入口为一次物理调用建立唯一 `invocation_id`，记录原请求绑定（持有者、尝试/领取/纪元、锁定配置、确切目标和本次凭据标识），把两次 Identity 请求各自的请求号和核验结果关联到该调用。首次核验在额度预占之前；同一调用取得首次发送权后、写入发送意图及实际出站之前，以同一绑定重新请求 Identity。第二次必须查当前权威、比对原绑定，不得复用首次许可；失败、错绑或结果未知均不出站，按计量规则处理确定未发送的预占。`invocation_id`、阶段和结果须进入受信审计，不从外部自报认定；Identity 当前只作每次时点判定，不持有发送权。若后续需要 Identity 直接核对调用级关联，须单独评审 WORKER 报文中的 `invocation_id` 与 `stage`，不得将通用草案字段直接送入现行严格对象。实际接线及证据仍待验证。

**P0-BG 计量交接与恢复授权（H-04／M-04 联审候选）。** 以计量 API 的逐操作会签节及 `openapi.task-metering-handoff-v1-review.yaml` 的 `x-p0-bg-authorization.operations` 为准。Identity 会签现有短期服务凭据的实际工作负载、目标宿主受众、持有者绑定、有效期和验真接线；不新增按接口签发流程。接收服务用真实调用者和固定路由动作查授权矩阵，并核验可信租户环境及业务对象。历史恢复不补签旧任务委托、不取得发送权；新准入及物理出站前仍按本节核验当前委托。不因新增候选签发或扩大实际权限。

**网关放行证据（Higress、Identity、计量联验）：** 正常调用须按同一 `invocation_id` 查到两次不同的 Identity 请求号、相同的调用绑定、预占与首次发送权回执、`SEND_INTENT` 以及唯一出站记录。再分别验证两次之间撤权、绑定变化、第二次核验超时：均无出站，且确定未发送的预占有对应计量处理记录。重放只返回原回执，不再取得发送权。证据只保留引用与判定，不记录凭据。未通过不得放行 P0-BG。

Identity→任务中心在线目标验权统一使用 `/internal/v1/worker-runtime-authorizations`。省略 `phase` 保持原网关核验；`ISSUE` 的 `credential_id`、`delegation_ref`、`expected_policy_revision` 均为显式空字符串，读取真实当前策略版本；`EXCHANGE` 仅 `credential_id` 为空，`RENEW` 三者均传实际标识。新阶段仅支持单模型，拒绝 null、未知阶段、虚假引导委托及不匹配版本。`GovernanceWorkerExecutionPolicy` 从可信部署配置取得 audience，复用专用 mTLS、完整请求回显和实时授权读取。该客户端是候选组件，未因此完成生产进程装配或跨域原子撤权。

领取查证、实际委托签发、兑换和网关验证受众分开；通过其中一项不能推导其余项已可调用。真实同步模型出站须由网关按可信输入上界、输出上限及锁定费率一次向计量申请额度预占与首次发送权；网关仍须复核当前授权、执行纪元及许可，并独立持久化 SEND_INTENT 后才物理发送一次；原键重放仅返回回执，不再授发送权；上游超时未知不得用新凭据重发。WORKER 适配器及部分主库依赖已有实现，不代表签发、授权发布、完整 Authority、真实网关及进程接线已完成。首条验收采用总体 V3.5 §14.2 P0-BG；P0-LOCAL 使用桌面原生身份及租约另验，不能采用 WORKER 证明替代。

**单模型委托持久签发（候选实现）：** Identity 在在线目标验权以后，按租户、环境、Worker 工作负载与原幂等键存储唯一签发事实，锁定 holder、任务/尝试/领取/epoch、精确配置、单模型及 `authorization_ref`、`policy_revision`。同键合法恢复返回原委托和原到期时间；仍有权但同键输入变更返回 `409002`，不将旧委托改绑到新策略版本。原试点档到期时间不晚于领取、持有者登记或本地 TTL 的最早截止；目标 P0-BG 按下述固定任务委托上界签发，不沿用此租约截断规则；受管来源在事务内核验，撤权后新键和旧键均不能绕过来源限制。迁移 `019_worker_delegation_issue.sql` 不启动服务、不授予生产账号权限；本切片不替代 任务中心 的在线签发/兑换决策，不代表已验证真实领取、兑换 HTTP 或网关调用。

**执行读回凭据（候选组件，不新增路由）：** Identity 在已验证 Worker holder 后，为自身调用 任务中心 的执行绑定和配置读回，分别签发 `taskRecovery`、`runtimeRead` 专用不透明凭据。候选迁移 `020_worker_execution_read.sql` 仅保存凭据摘要，绑定实际 Worker holder、Identity 出站叶证书以及精确 `task_id/attempt_id/claim_id/epoch`。凭据最多 30 秒且不超过 holder 和出站证书期限；每次验真读取 Identity 主库，拒绝错证书、错用途、错坐标、过期及 holder 撤销，不回退 `workerRuntime`。签发角色只能写入凭据记录，验真角色只读；不授予 任务中心 跨库访问。凭据只证明身份和请求范围，当前领取及锁定配置仍由 任务中心 路由查证。已接入 Identity 读回客户端构造及 任务中心 在线验真适配。隔离 `-worker-coordination-pilot` 可用独立读回验真 DSN 显式启用该验证分支；此进程不签发凭据，不开放委托或兑换入口，配置见本地部署手册 §5。

**在线验真报文：** 复用专属 任务中心 固定 mTLS 的 `POST /internal/v1/identity/worker-runtime-verifications`。原 `workerRuntime` 仍使用 `worker_bearer`、`certificate_thumbprint`。执行读回使用独立严格对象 `read_bearer`、`reader_certificate_thumbprint`、`audience=taskRecovery|runtimeRead`、`binding={task_id,attempt_id,claim_id,epoch}`；`reader_certificate_thumbprint` 必须来自 任务中心 所验真的读回连接，不能取请求头。成功仅返回 `subject_kind=WORKER`、租户/环境/通道/Worker 范围及原 audience、证书指纹、binding 回显，不返回凭据。任务中心 核对关联 ID、`no-store`、回显和范围；确切拒绝凭据返回 `401001`，依赖异常失败关闭，不回退原形状、不缓存。验真成功不意味着当前领取或运行配置已经核验。锁定配置可含 `harness_plan` V1；Identity 只使用该配置的授权投影，拒绝显式 null、无效形状或未知计划版本，不解析或执行计划内容。完整计划校验由治理发布与 Worker 运行边界负责。

**目标委托期限交接（2026-12-27，待联签）：** 目标 P0-BG 沿用原路线。ISSUE 从任务中心取得固定 `delegation_not_after`；Identity 以该上界和原持有者登记、叶证书、治理授权及本地 TTL 的较早截止持久签发唯一原委托，不受首次滚动租约截断。同 run_key 不得换键另签或延长截止；原键恢复只返回原期限。签发要求当前领取和授权有效，固定期限不足以覆盖执行及交付预算则不放行。EXCHANGE、RENEW 及省略 phase 的网关核验均从原持久委托记录读取实际 `delegation_expires_at`，通过既有专用 mTLS 授权请求交接，不采信 Worker 自报。每次均重新核验当前租约、实际持有者和撤权；网关短期凭据不得超过当前租约、原委托或自身 TTL。任务中心绑定、网关 OPEN 及部署 EXECUTE 时序见任务协调 API 附件 §4.12，目标机器稿 `dashu-ai-services/task/dashu-task/openapi.worker-task-background-target-v1-review.yaml`。旧兼容档不变。

#### 3.4.1a Worker 直读及领取窗口签发（目标评审档，未联签）

此节新增两个 Identity 私有候选操作，均只接受 TLS 1.3 mTLS、在线核验的专用 Worker 工作负载凭据和受信登记；不接受员工、模型或跨用途凭据。成功使用现有 `200 data` 封装及 `Cache-Control: no-store`，严格 JSON、无查询；正文不准自报租户、泳道、证书指纹。签发使用原 `Idempotency-Key`；合法同键重取不刷新期限，错参拒绝，依赖未知不签发。操作登记的真实凭据受众及原路由验真接线待联签。

目标签发及验真仅对可信不可变登记 `contract_profile=P0_BG_TARGET_V1` 开放；PILOT 仅对明确隔离的旧登记开放，不从请求头、字段、phase 或失败选择档位。Identity 从实际验真的工作负载关联唯一当前登记，以原 registration_ref 和档位持久绑定窗口凭据、直读凭据及目标委托；原签发键恢复及在线验真核对原绑定与现时授权，不因迁移、换证或回滚改档。任务中心依原 run_key 持久档复核，Identity→任务中心授权交接按原档严格报文；缺期限字段不回退兼容分支。登记未知、歧义或目标身份错档拒绝；已确认历史只读查证按独立权限执行。具体见任务中心 C02.3，不增加 Worker 自报字段，保持已有认证受众和读取角色边界。

| 操作 | 请求及回执 | 权威与边界 |
|---|---|---|
| `POST /internal/v1/identity/worker-execution-read-credentials` | `{audience,binding:{task_id,attempt_id,claim_id,epoch}}`；每次只允许 `taskRecovery` 或 `runtimeRead`。回显 `audience,binding,expires_at`，返回独立不透明 `read_bearer`。 | 专用签发动作 `worker.execution-read.issue`；绑定已验证叶证书和已登记逻辑 Worker。最多 30 秒且不晚于持有者登记、出站证书期限；不要求模型委托，不以本次签发证明有效租约或配置权。任务中心在每次读回在线验真后，以自身权威复验现时领取、动作与锁定配置，拒绝调用方错绑。 |
| `POST /internal/v1/identity/worker-claim-admissions` | `{}`；返回 `window_id,not_before,expires_at,admission_credential`。凭据仅用于 `X-Worker-Claim-Admission`，不替代领取的 mTLS 和 `workerRuntime`。 | 专用签发动作 `worker.claim-admission.issue`；从登记取得租户、环境、逻辑实例、泳道、登记连续性和证书绑定。窗口凭据为受众限定的权威认证事实，由任务中心在首次决定事务内核对时效及原键窗口，Identity 不读取队列或分配领取。见任务中心 C02.3。 |

执行读回沿用 §3.4.1 的验真请求和现有路径，凭据内部持久绑定读者角色。原 Identity 自身读回仍为 `IDENTITY_PROXY`，新 Go 宿主直读为 `WORKER_DIRECT`；验真成功对目标档回显 `reader_kind`，任务中心按实际所验连接、凭据档与独立路由动作核对，不接受客户端自报角色。分开记录凭据用途、实际读者、叶证书、原 holder 和绑定；无跨角色、跨受众替换或历史凭据回退。任务中心查证现时领取不依赖 Identity 先读同一任务配置，避免递归验权。候选操作及回显以[独立 Worker 目标档 OpenAPI](<../../../dashu-ai-services/access/dashu-identity/openapi.worker-background-target-v1-review.yaml>)为机器评审稿，不取代现有 Identity 试点协议。领取入口由任务中心通过 `/internal/v1/identity/worker-claim-admission-verifications` 在线验证窗口凭据及实际 Worker 叶证书；只返回窗口、登记和时点事实，不查询队列、不授权开工。任务中心不持写锁等待 Identity，取得可信回显后在本域事务复验首执行时限及登记／作用域。相关档位须联签后启用。

#### 3.4.1b 后台小文本成果工作负载身份档（联签候选）

沿用已批准的服务工作负载签发与验真机制，不复用模型委托，不新增面向 Worker 的签发路由。授予项必须按签发者、真实 mTLS 工作负载、证书绑定、目标域、受众、动作及环境逐条登记；证书轮换后重新获取相应身份，不延展原执行期限。凭据只证明当前工作负载获准执行该动作，不证明原领取、原事实或接纳条件成立。接收端发现错受众、错调用方、证书不符、撤销或无法验真即拒绝；没有签认的实际服务注册不开放。

| 调用方 → 接收方 | 独立受众（候选） | 用途 |
|---|---|---|
| Worker → 成果 | `artifact.background.write` | 原领取实时资格另由任务中心证实；无独立历史查证、接纳或员工读权 |
| 任务中心 → 成果 | `artifact.background.fact.read`、`artifact.background.acceptance.read`、`artifact.background.hold.write`、`artifact.background.hold.read` | 逐动作签发与校验，不能用 FACT 代替接纳或借保护读写结果 |
| 成果 → 任务中心 | `task.artifact.background.eligibility.read`、`task.artifact-acceptance-decision.read` | 分别核验原写阶段、查原持久决定；不支持代员工或普通 Worker 调用 |

### 3.4.2 WORKFLOW/TASK 节点委托线规（评审稿，签发持久化组件已实现）

复用 §3.2–3.4 三个路径，按 `execution_subject=WORKFLOW` 区分严格对象，不重用 `WORKER` 的 `claim_id` 或历史 `dify` 分支。只接受受信 Engine 工作负载和受信网关；保持原 mTLS、认证、追踪及幂等要求。`dispatch_grant_ref` 只由 任务中心 与 Engine 启动链使用，**不是 Identity 签发或兑换的输入**。工作流节点只在 Engine 已受理运行并持久化调用意图以后申请委托。

- `binding`：`task_id,attempt_id,run_id,node_execution_id,execution_epoch,version_id,invocation_id`，均必填；运行/节点/版本 ID 为 UUID，纪元为正十进制字符串，其他 ID 依权威域。`target`：`kind`（W1 `MCP`，W2 再纳入 `MODEL_GATEWAY`）、`resource_version_ref`、`action` 和条件必填 `tool_ref`（MCP）；仅一个确切版本和动作，不接受任意 URL。租户、环境、员工与受众来自权威读回或受信配置，不接受自报。

| 既有路径 | WORKFLOW 请求与回执增量 |
|---|---|
| `POST /internal/v1/identity/runtime-delegations` | Engine 专用身份请求 `execution_subject,binding,target,authorization_ref`。Identity 调用 任务中心 WORKFLOW 验权 `ISSUE`，由后者核对 Engine 节点证明；通过后返回 `delegation_ref,execution_subject,binding,target,audience,expires_at,policy_revision`，不返回令牌。持久绑定调用参数、实际持有者及原键 |
| `POST /internal/v1/identity/gateway-token-exchanges` | 同一持有者请求 `execution_subject,binding,target,delegation_ref,mode=EXCHANGE`；W1 不开放 WORKFLOW 续签。回执为 `credential_id,access_token,token_type,audience,expires_at,binding,target`；兑换前核验 `EXCHANGE` 及原委托，旧纪元或撤权不可兑换。不接收员工会话或 Dify 凭据 |
| `POST /internal/v1/identity/gateway-token-verifications` | 受信网关提交 `execution_subject,binding,target,credential_id,holder_proof_ref`，待核验短期 Bearer 用 `Authorization`，网关 mTLS 决定受众；以 `VERIFY` 读回实时绑定和策略。返回实际员工归因、`authorization_ref,policy_revision,checked_at,binding,target`；不把一次成功当作可缓存未来发送凭据 |

Identity 从存储的委托/凭据读回原 `authorization_ref`，提交[任务中心 API §5.0.3](<../02-服务 API 分册/模块附件/任务中心/大树任务协调模块 API 接口详细设计 V1.0（评审稿）.md>)，不接受兑换方自报替换；跨域回显须核对，并把 Engine 证明的 `execution_subject_ref` 与实际受信持有者对应，不能取请求头自报。换纪元、撤权、租约/截止过期后拒绝新签/兑换/核验；相同节点物理调用失败未知时，不通过新键、换委托绕过对账。物理发送仍由网关完成原有计量和最终准入，证据不可替代。错误使用既有登记值；旧 Worker 报文、接口行为和 P0-BG/P0-LOCAL 验收不受影响。

**实施进度（拆分前）：** 旧 Governance 三阶段判定组件及 Identity 出站客户端已实现；客户端使用固定旧 Governance HTTPS 源、专用 TLS 1.3 mTLS 身份和按阶段取得的服务凭据。只读 POST 不带幂等键；成功证据需核对全部节点坐标、实际执行持有者、环境、预期受众及证据时窗，兑换与验证另核对原员工归因。仅协议匹配的 `409 / 409001` 表示原尝试运行绑定尚不可用，不能视为签发成功、撤权或启动未受理；上层仅允许对原尝试和原请求有限重查，不改委托、兑换或物理调用的幂等键。Identity 签发用例已调用该端口并持久化原记录（候选迁移 `023_workflow_delegation_issue.sql`）。同键重放逐次在线核验，返回原委托及原期限，不续期；同意图换键或异参不另发委托，策略修订变化或过期不返回旧引用。`runtime-delegations` 已增加可注入的 WORKFLOW 分支：仅匹配独立 TLS 1.3 Engine 证书的请求进入新处理器，再核验专用服务凭据；其他对端仍走原 Worker 分支，正文不能选择认证路径。兑换前检查已支持由单独的主库只读角色读取原委托，在线核对 `EXCHANGE` 后再读原记录，拒绝换持有者、旧纪元、参数错绑、策略修订变化与在途过期。可注入的 `gateway-token-exchanges` WORKFLOW 分支已复用该检查，并用独立 Engine 兑换动作身份接入。候选迁移 `024_workflow_credential_exchange.sql` 按原委托和作用域内命令摘要双重防重；已验权的同键请求恢复原短期凭据及期限，不续签、不换键。只存认证加密恢复密文，秘密不出 Identity 到日志；部署需提供专用恢复密钥。`VERIFY` 用例以受信网关与持有者作用域为前提，核对令牌秘密、原节点和当前治理，再读本地凭据与委托；该入口尚未挂载，不能称已联通网关。默认生产进程仍未装配真实 Engine、网关身份和恢复密钥。

### 3.4.2a 工作流 INPUT_READ 服务身份核验（候选契约）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/workflow-input-verifications`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | string | 否 | — |
| `traceparent` | string | 否 | — |
| `tracestate` | string | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `input_bearer` | Body | string | 是 | minLength=43；maxLength=43 |
| `certificate_thumbprint` | Body | string | 是 | minLength=64；maxLength=64 |

**响应约定**

成功 `200 / code=0`，`data` 包含 `tenant_id`、`environment_ref`、`engine_ref`、`certificate_thumbprint`、`audience`、`expires_at`。

**行为与补充说明**

- 补充表来源：`openapi.workflow-input-identity-target.yaml`；原分册的阶段和分支约束仍适用。

`POST /internal/v1/identity/workflow-input-verifications` 仅供 Governance 专用 TLS 1.3 双向认证对端调用，须校验已验证叶证书摘要。

请求 JSON 不超过 4 KiB，只含 `input_bearer`（32 字节随机数的规范无填充 base64url）和 `certificate_thumbprint`（实际 Engine TLS 叶证书的 64 位小写十六进制 SHA-256 摘要）。

不得传入受众、员工委托、幂等键或其他认证头。

迁移前固定受众为 `governance:INPUT_READ`；

目标迁为 `dashu-task:INPUT_READ`，必须与任务中心、Engine、Identity 的凭据登记及校验一并切换，当前实现尚未改动。

无效、错绑、未生效、过期或撤权统一 `403/403001`；

非法线规 `400/400001`；

权威不可用 `503/503002`。

所有响应 `Cache-Control: no-store`，不返回原始密钥或员工访问权限。

每次读取主库，证书与凭据双期限及撤权生效，凭据最长五分钟。

候选迁移 025 提供独立持有者及凭据摘要表、终止撤权和分权；

登记必须来自可信部署方，不开放自登记。

任务中心 仍须独立判定原派发与输入策略。

当前读用例和可注入路由、客户端已实现，生产凭据登记、监听装配及跨进程验收未完成。

**W1 联合评审增量（未联签，优先解释本节旧迁移受众）**：现行权威机器评审稿为 `dashu-ai-services/access/dashu-identity/openapi.workflow-input-identity-target.yaml`，不改历史归档。

保留同一核验路径及原两字段、六字段成功投影和 400/403/503 错误分支；

新增两套互斥的受信用途登记档 DEBUG、RELEASE，仅由 Identity 实际验证的任务中心 TLS 1.3 mTLS 客户端身份选择，不由正文、凭据内容、普通 Header 或失败回退选择。

每档分别绑定接收宿主、租户、环境、独立受众、实际 Engine 持有者、允许的 Engine 叶证书摘要及核验客户端身份；

实际受众字符串与证书映射待三方联签，旧 `governance:INPUT_READ` 和单一 `dashu-task:INPUT_READ` 只描述历史/迁移候选，不作为 W1 两档的共同受众。

**J02/J06 联调登记候选（仅隔离测试环境）。** 下表给出可比对的受众字符串及逻辑身份，非生产证书主体或实际登记。每行独立绑定租户、环境、调用方工作负载、接收服务、动作与可信证书映射；无唯一匹配即拒绝。生产值和证书映射由部署权威与对端逐项确认。

| 受信调用方 → 接收方 | 用途 | 联调受众 |
|---|---|---|
| Engine 调试输入 → 任务中心 A12 | `workflow.debug.input.read` | `dashu-task:INPUT_READ:DEBUG` |
| Engine 正式输入 → 任务中心 A13 | `workflow.release.input.read` | `dashu-task:INPUT_READ:RELEASE` |
| Engine 执行 → Definition §2.9 | 确切版本 | `dashu-workflow-definition:VERSION_EXECUTION` |
| 任务中心对账 → Definition §2.9 | `RECONCILIATION_POLICY` | `dashu-workflow-definition:RECONCILIATION_POLICY` |
| Definition 执行核验 → 任务中心 A10 | `EXECUTION_READ/VERSION` | `dashu-task:EXECUTION_READ:VERSION` |
| Definition 治理核验 → 任务中心 A10 | `RECONCILIATION_POLICY_READ` | `dashu-task:RECONCILIATION_POLICY_READ` |

仅前两行经本节输入验真端口。A12、A13 各自选用不同的任务中心 mTLS 核验客户端，Identity 根据实际对端选择登记档，任务中心逐项比对六字段与本地预期，错档按 403001 拒绝。后四行使用各自受信服务凭据，不转发输入凭据或上游 Bearer，不因验真成功免除当前授权核验。实际 MCP 查证许可由原服务登记，不能借用本表受众。

一个凭据只能属于一档；

无登记、映射歧义、错档或错绑拒绝，不凭证书轮换或重新核验延长原凭据。

请求中的证书摘要来自任务中心已验证的 Engine 入站连接，不是任务中心自身的客户端证书摘要。

成功必须逐项返回权威身份及实际受众、证书摘要，`expires_at` 不晚于凭据、证书及登记有效期限的最早值；

最长五分钟指凭据有效期，不是缓存时长或输入授权时长。

返回前复核撤权，权威未知不得返回身份。

任务中心 A12/A13 须比对全部回显和预期用途后独立核对执行/输入授权，不互用另一档凭据；

核验本身不创建、签发或续期凭据。

405 无正文并带 Allow、X-Request-ID、Cache-Control；

握手失败无 HTTP 响应。

实际凭据登记、签发接线、证书映射、切换及跨进程撤权验收仍未完成。

**私有监听部署（候选）**：使用 `identity-api --workflow-input-identity --listen <私网 IP:端口>` 独立运行，不合并登录、BFF 或 Worker 监听。

仅允许明确回环或私网 IP。

`IDENTITY_WORKFLOW_INPUT_READER_DSN` 仅连接已应用候选迁移 025 的主库并使用独立读角色；

启动时不迁移。

服务端证书和私钥分别由 `IDENTITY_WORKFLOW_INPUT_TLS_CERT_FILE`、`IDENTITY_WORKFLOW_INPUT_TLS_KEY_FILE` 挂载；

迁移前入站 Governance 客户端信任由 `IDENTITY_WORKFLOW_INPUT_GOVERNANCE_CA_FILE` 和 `IDENTITY_WORKFLOW_INPUT_GOVERNANCE_CERT_SHA256` 指定。

任一依赖缺失或误用登记写角色时拒绝启动，不降级至 HTTP。

监听可用不代表 Engine 凭据签发、治理输入权限或完整链路就绪。

**调用示例**

按 `openapi.workflow-input-identity-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。

**请求示例**

```http
POST /internal/v1/identity/workflow-input-verifications HTTP/1.1
Host: example.invalid
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "示例内容",
  "data": {
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "engine_ref": "engine_ref_demo_001",
    "audience": "audience_demo_001",
    "certificate_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "expires_at": "2026-12-26T12:00:00Z"
  }
}
```

### 3.4.3 工作流设计态和发布交接凭据（目标约束，未实现）

| 调用链 | 受众、代表主体与动作边界 |
|---|---|
| BFF → Definition | Definition 受众的 BFF 服务身份＋原员工上下文；限设计态请求及提交发布。Definition 每次校验当前对象权限，包括读回和重放。 |
| Definition → 发布服务 | 发布服务受众的 Definition 服务身份＋原发起员工发布委托；绑定租户、环境和该次发布意图的确切版本及目标。解析、提交、原键查证分别授权。后台从受控发布授权引用在线取得短期凭据，不保存或重放员工令牌。员工或该授权失效、撤销，以及依赖不可用时不披露回执、不重交。 |
| 任务中心 → Definition | Definition 受众的 任务中心 服务身份＋原员工受限调试上下文；限确切 DEBUG 版本的受理校验，不复用发布或运行委托。 |
| Engine → Definition → 发布服务 | 每跳使用接收方受众的服务凭据；运行事实来自 任务中心 的当前派发记录。Definition 核对 Engine 持有者并在线复核 `VERSION_READ`，不把派发引用用作 Bearer，不要求节点 `WORKFLOW/TASK`。 |

Identity 验证或签发服务及员工凭据，不替统一权限服务判定对象权限，Definition 以当前动作执行判定。已验证的 BFF 会话不能原样跨服务透传；发布授权引用只用于在线重验，引用、批准号和幂等键均不授予权限。本节不改变 §3.4.2。

**DEBUG 受理委托线规（评审实现，默认不开放）**：本地密码试点可通过 `-enable-workflow-debug-credentials` 显式启用，要求已启用任务 BFF 凭据与平台 mTLS 验真，配置 `IDENTITY_WORKFLOW_DEBUG_KEY_FILE`（独立 32 字节挂载密钥）、迁移前既有 Governance 客户端证书及专用 Definition 客户端 CA 和证书固定值。默认不开放，缺必要配置拒绝启动。该试点装配不表示 W1 生产服务已开放。固定受众 `workflow-definition-debug`，签名域与草稿、发布、运行委托分离。只绑定 `read-debug-version`、确切 `workflow_id` 和 `version_id`（规范小写 UUID），不授权草稿、版本列表、DSL 或任何执行动作。

| 私有操作 | 唯一调用方 | JSON 请求 | `200 data` |
|---|---|---|---|
| `POST /internal/v1/identity/workflow-debug-credentials` | 任务中心，独立 mTLS 证书固定值 | `audience, workflow_id, version_id, service_token, delegation`（末两项为当次 BFF 已验证的原凭据） | `{credential}`（专用紧凑 Bearer） |
| `POST /internal/v1/identity/workflow-debug-credential-verifications` | Definition，独立 mTLS 证书固定值 | `audience, workflow_id, version_id, credential` | `{employee_id, tenant_id, environment_ref, audience, service, workflow_id, version_id}`；`service=governance` |

签发和验真均在线复核原员工会话，期限不得超过原 BFF 委托（最长 30 秒）；会话撤销、刷新或范围变化时失败关闭。凭据只存在当次调用内，不保存到任务或发布记录。Definition 还须独立认证直接调用的 任务中心 服务主体、核对路由的确切对象和当前调试权限，身份验真成功不是调试许可。非授权证书、错受众、错版本、原凭据撤权，以及权威不可用时拒绝，不返回身份投影。其余设计态与发布委托线规、后台授权引用的创建与有效期、受众及动作注册值仍待登记，未登记不开放。

### 3.4.3a issueTaskBFFCredentials · POST /internal/v1/identity/task-bff-credentials（P0-BG 目标）

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/task-bff-credentials`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | string | 否 | 仅接续可信 mTLS 上游的有效 W3C 上下文；否则重建，不用于身份或幂等。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `access_token` | Body | `Secret` | 是 | minLength=1 |
| `audience` | Body | `taskBff` | 是 | — |
| `action` | Body | `BACKGROUND_TASK_SUBMIT` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.background-task-identity-target.yaml`；原分册的阶段和分支约束仍适用。

仅受信控制面提交适配器以专用 mTLS 身份调用。

公开交办请求通过现有 `/api/v2/tasks` 入口；

控制面验证当次原生平台会话，并根据受信路由和已确认的执行模式发起该操作，不允许客户端自报动作或指定私有受众。

此操作只证明员工身份和交办用途；

任务中心仍负责预览、对象授权、预算、任务受理和领取。

- **请求：** T、J、M，无 Path、Query 或 `Idempotency-Key`。严格 JSON ≤8192 字节，仅允许 `access_token:secret`、`audience:固定 taskBff`、`action:固定 BACKGROUND_TASK_SUBMIT`，三项必填。原生平台访问凭据与该次请求同源，由控制面在认证边界获取，不能是刷新、Web、上游、Worker 或网关凭据。两端不得记录正文或凭据。
- **响应：** `200`，`data:{service_token,delegation,audience,action,expires_at}`，两项凭据为非空不透明值；`audience/action` 原样回显。绑定原原生会话及其访问凭据代次、用户、租户、环境、控制面身份和动作；期限不超过 30 秒及原凭据截止的较早者。二者成对使用，只经受信连接交付任务中心，禁止写任务表或回传桌面。缺失/非法字段 `400002/400001`，无效/过期凭据 `401001/401002`，调用方或作用域不符 `403001`，存储或权威不可核验 `503001/503002`。
- **下游交接：** BFF 通过登记的直连 mTLS 调用任务中心 `POST /internal/v1/tasks`，用 `Authorization: Bearer <service_token>` 和 `X-Task-Delegation: <delegation>` 成对承载。该入口的 `BACKGROUND` 员工分支两头均必填；BFF 丢弃外部自报的委托头并重建下游认证头，不转发原生平台访问令牌或其他普通身份头。任务中心从实际方法、路径和已确认的执行模式派生 `BACKGROUND_TASK_SUBMIT`，通过专用只读对端调用 §3.4.4，再以独立写入对端调用 §3.5；不接受请求自报动作或切换至 `LOCAL`。原 `Idempotency-Key` 继续承载业务命令。提交凭据不用于 `GET /internal/v1/task-operations/{operation_id}`，读操作使用既有独立受众的受权读取身份与当前对象权限。
- **行为与恢复：** 临时身份签发不提交任务、不消费业务动作。已受理的同键同参请求重新认证并检查当前对象权限后返回原回执，不重新登记或重验旧预览。尚未确认受理时，只有同一仍有效原会话、原认证来源和原动作能按原键恢复。同一会话仅发生正常访问凭据轮换时，可用新一代平台凭据重签新的 TaskBFF 凭据对；旧凭据对不复用，原任务键、请求摘要、会话/来源与 `task_id` 不变。原会话已退出、撤销、超绝对截止或更换会话时，不恢复未决提交；持当前合法查询身份且有已可见 `operation_id` 时只读查证，否则由原领域受权对账，不把查无结果当作未受理，不换键重交。
- **示例：** 专用控制面 mTLS `POST /internal/v1/identity/task-bff-credentials`，`Content-Type: application/json`，`{"access_token":"<platform-credential>","audience":"taskBff","action":"BACKGROUND_TASK_SUBMIT"}` → `200 R1`，`{"code":0,"message":"success","data":{"service_token":"<service-token>","delegation":"<delegation>","audience":"taskBff","action":"BACKGROUND_TASK_SUBMIT","expires_at":"2026-12-25T12:30:30Z"}}`；非授权服务身份 → `403 R2`，`{"code":403001,"message":"不允许该调用范围","data":null}`。

**调用示例**

按 `openapi.background-task-identity-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/task-bff-credentials HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "access_token": "example-placeholder-not-a-credential",
  "audience": "taskBff",
  "action": "BACKGROUND_TASK_SUBMIT"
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
    "service_token": "service_token_demo_001",
    "delegation": "delegation_demo_001",
    "audience": "taskBff",
    "action": "BACKGROUND_TASK_SUBMIT",
    "expires_at": "2026-12-26T12:00:00Z"
  }
}
```

### 3.4.4 TaskBFFVerify · POST /internal/v1/identity/task-bff-credential-verifications

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/task-bff-credential-verifications`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | string | 否 | 仅接续可信 mTLS 上游的有效 W3C 上下文；否则重建，不用于身份或幂等。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `service_token` | Body | `Secret` | 是 | minLength=1 |
| `delegation` | Body | `Secret` | 是 | minLength=1 |
| `audience` | Body | `taskBff` | 是 | — |
| `action` | Body | `BACKGROUND_TASK_SUBMIT` | 是 | — |

**响应约定**

成功 `200`，现有适配器 `data` 包含 `session_id`、`employee_id`、`tenant_id`、`environment_ref`、`audience`、`access_expires_at`、`device_thumbprint`；它们是身份投影，不是可转发的授权或任务来源凭证。

**行为与补充说明**

- 补充表来源：`openapi.background-task-identity-target.yaml`；原分册的阶段和分支约束仍适用。

**边界：** 仅任务中心登记的专用只读 mTLS 对端调用。

该证书不得签发 BFF 凭据、登记任务来源或兑换网关令牌。

该路径只读取当前原生会话与身份事实，不判断任务受理资格，不消费凭据、不写业务状态、无幂等键。

已隔离验证专用对端与拒绝边界，不代表正式部署已开放。

**请求：** T、J、M，无 Path 或 Query 参数；严格 JSON（最多 8192 字节），仅 `audience`（固定 `taskBff`）、`service_token:secret`、`delegation:secret`，三项均必填。

两个凭据来自受信 BFF，禁止登记为任务字段或进入日志。

`access_expires_at` 是平台访问凭据截止，不保证后续请求仍获准。

**P0-BG 目标增量：** 请求另必填 `action=BACKGROUND_TASK_SUBMIT`，须匹配 §3.4.3a 凭据所绑定动作；

成功仍为身份投影，额外回显 `action`。

`access_expires_at` 仍是原平台访问凭据截止，而非短期 TaskBFF 凭据有效期。

挂载目标操作时不接受缺少 `action` 的旧报文，试点线规不变。

**失败：** 格式或缺字段 `400001/400002`，缺失或无效凭据 `401001`、确认过期 `401002`，无权对端、错受众、错动作或已确认拒绝 `403001`；

存储、目录或必要权威不可用返回 `503001/503002`。

不得把核验失败映射成任务不存在或回退到旧会话缓存。

所有回执 `no-store`，响应丢失只能重新在线核验，不可据此推定来源已登记。

**调用示例**

按 `openapi.background-task-identity-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/task-bff-credential-verifications HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "service_token": "service_token_demo_001",
  "delegation": "delegation_demo_001",
  "audience": "taskBff",
  "action": "BACKGROUND_TASK_SUBMIT"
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
    "session_id": "session_id_demo_001",
    "employee_id": "employee_id_demo_001",
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "audience": "taskBff",
    "action": "BACKGROUND_TASK_SUBMIT",
    "access_expires_at": "2026-12-26T12:00:00Z",
    "device_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  }
}
```

**补充示例**

**示例：** 专用任务只读 mTLS `POST /internal/v1/identity/task-bff-credential-verifications`，`Content-Type: application/json`，`{"audience":"taskBff","action":"BACKGROUND_TASK_SUBMIT","service_token":"<service-token>","delegation":"<delegation>"}` → `200 R1`，`{"code":0,"message":"success","data":{"session_id":"s_demo","employee_id":"emp_demo","tenant_id":"tenant_demo","environment_ref":"local-managed","audience":"taskBff","action":"BACKGROUND_TASK_SUBMIT","access_expires_at":"2026-12-25T12:35:00Z","device_thumbprint":"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"}}`；凭据作用域不符 → `403 R2`，`{"code":403001,"message":"不允许该调用范围","data":null}`。

### 3.5 recordTaskLoginOrigin · POST /internal/v1/identity/task-login-origins

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/task-login-origins`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | string | 否 | 仅接续可信 mTLS 上游的有效 W3C 上下文；否则重建，不用于身份或幂等。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `service_token` | Body | `Secret` | 是 | minLength=1 |
| `delegation` | Body | `Secret` | 是 | minLength=1 |
| `audience` | Body | `taskBff` | 是 | — |
| `action` | Body | `BACKGROUND_TASK_SUBMIT` | 是 | — |
| `task_id` | Body | `Id` | 是 | — |
| `tenant_id` | Body | `Id` | 是 | — |
| `environment_ref` | Body | `Id` | 是 | — |
| `employee_id` | Body | `Id` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 补充表来源：`openapi.background-task-identity-target.yaml`；原分册的阶段和分支约束仍适用。

仅供启用认证策略的 Task Authority 私有后台任务提交链路使用。

目标要求直连 mTLS、固定独立的登记客户端证书，并仅授权 `recordTaskLoginOrigin`；

与 `TaskBFFVerify` 的专用只读证书及操作分离，两者不得互用。

拒绝控制面、桌面、Worker 及历史夹具证书；

正式任务中心登记身份的部署配置和实际注册待冻结，不认作已装配。

请求为严格 JSON，不接受查询参数，必填 `audience=taskBff`、`service_token`、`delegation`、`task_id`、`tenant_id`、`environment_ref`、`employee_id`。

Identity 在线核验委托与平台会话；

后三个范围字段仅作交叉核对，不得用于自报身份。

认证来源从会话存储派生，不接收外部账号、密码、来源名或会话 ID 作为输入。

凭据不得落日志。

本接口现有线规仅覆盖员工原生会话发起的后台任务。

目标任务中心须区分原生会话、Web 会话及独立的计划/服务授权来源；

后两者的可信证明与持久来源映射尚待冻结，不得伪造桌面委托或保存员工访问令牌。

任务发起来源用于追溯及适用撤权范围，不等于后续执行许可；

独立授权仍须在线核验员工状态、授权与任务绑定，单端退出不误撤独立有效授权。

历史 Governance 专用证书和装配仅属试点，目标切换为任务中心专用身份并重新验收。

**目标请求与回执：** T、J、M，无 Path 或 Query；

在上文七字段之外另必填 `action=BACKGROUND_TASK_SUBMIT`，与 §3.4.3a 所签发动作及任务中心已核准的实际交办匹配；

最大 8192 字节。

目标成功为 `200`、`data:{task_id,origin_ref}`，两字段均必填且为 `id`、不可空；

`origin_ref` 是 Identity 持久化的不可变来源引用，仅供审计和对账，不是执行或查询授权。

试点不含 `action`、仅回 `data:{task_id}`；

同一租户环境的生产方与消费方须同步切换，不能靠宽松解码或补造字段兼容。

**键及错误：** 不新增公共 `Idempotency-Key`，以可信租户、环境内的同一任务和不可变来源绑定为对账坐标。

先验当前使用资格，再允许同任务同来源取得同一持久结果；

同任务不同来源禁止替换。

目标线规：格式或缺字段 `400001/400002`，任务引用越界 `400003`，无效或过期凭据 `401001/401002`，身份／范围／动作不符 `403001`，已授权且可披露的来源绑定冲突 `409001`，必要存储或权威故障 `503001/503002`；

未确认持久化不返回成功。

现行错误映射以实际处理器为准，目标冲突码不得反推试点行为。

**跨域提交：** Task Authority 必须先在任务中心提交原命令坐标、规范化请求摘要、原会话及稳定 `task_id` 的不可领取登记意图，再首次调用 Identity；

不能仅在会随提交失败回滚的任务事务里分配 `task_id`。

来源登记未决跨进程只能读回该绑定，凭据不得落库。

Identity 在同一租户、环境和任务 ID 下，以原稳定会话及从权威派生的具体来源核对原记录；

正常凭据代次变化不改变来源，改会话或来源不得覆盖。

任务中心必须匹配同一 `task_id` 的持久化确认并在任务受理事务中记入确切 `origin_ref`，才能提交可领取状态。

响应未知时在有效原来源下按同一任务和来源核对，不换任务 ID；

原来源失效而无法核对时保持不可领取，不借另一会话覆盖。

未知响应或任务事务失败可以留下未发布任务的来源记录，但不会使任务可领取。

已受理命令重放按任务接口重新鉴权并返回原回执，不重新登记。

部署中不得混用绕过来源登记的旧任务入口。

**目标回执放行证据（任务中心、Identity 联验）：** 试点单字段回执不得打开目标环境的领取开关。

同一任务须能核对 Identity 持久化的来源及任务中心持久化的同一 `origin_ref`；

缺字段、错绑或响应未知时必须不可领取。

原来源仍有效时按原任务、原来源对账；

同源恢复得到同一引用，异源不得覆盖。

两端须同步启用目标回执验收，不允许在调用方补造 `origin_ref`。

**调用示例**

按 `openapi.background-task-identity-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/task-login-origins HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "service_token": "service_token_demo_001",
  "delegation": "delegation_demo_001",
  "audience": "taskBff",
  "action": "BACKGROUND_TASK_SUBMIT",
  "task_id": "task_id_demo_001",
  "tenant_id": "tenant_id_demo_001",
  "environment_ref": "environment_ref_demo_001",
  "employee_id": "employee_id_demo_001"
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
    "task_id": "task_id_demo_001",
    "origin_ref": "origin_ref_demo_001"
  }
}
```

**补充示例**

**示例（目标）：** 专用 Task Authority mTLS `POST /internal/v1/identity/task-login-origins`，`Content-Type: application/json`，`{"audience":"taskBff","action":"BACKGROUND_TASK_SUBMIT","service_token":"<service-token>","delegation":"<delegation>","task_id":"task_demo","tenant_id":"tenant_demo","environment_ref":"local-managed","employee_id":"emp_demo"}` → `200 R1`，`{"code":0,"message":"success","data":{"task_id":"task_demo","origin_ref":"origin_demo"}}`；改用只读证书 → `403 R2`，`{"code":403001,"message":"不允许该调用范围","data":null}`，任务不可领取。

**历史试点启动装配（仅隔离或旧基线，不是正式上线步骤）：** 现有企业登录启动方式在同时开启 `-enable-wecom-login -enable-session-exchange -enable-platform-verification -enable-task-bff-credentials` 时，可显式追加 `-enable-task-login-origins`；

未追加时不装配登记。

使用与登录、换码和会话查证相同的 Identity 主库和租户策略。

启动前校验 `008_internal_accounts.sql` 与候选 `008_runtime_facts.sql`、`011_task_login_origin.sql` 所需对象及权限（不自动迁移）：针对已有登录角色，策略表与方式表只供查询，来源表仅授予 `SELECT, INSERT`，不得允许更新、删除或清空来源；

管理事务使用独立角色。

登记仅接受专属 Governance 客户端证书的直连 TLS 验证，不复用控制面或目录证书。

受策略管理的租户必须整体切换，不得并行保留绕过策略的旧登录实例；

旧 Governance 的 `-pilot` 业务装配固定要求该登记，不提供关闭开关；

新 `BACKGROUND` 提交在登记失败、超时或回执不匹配时回滚，不进入队列。

`LOCAL` 不走该登记，已受理的幂等重放不重新登记。

隔离本机 OIDC 可用 `identity-managed-task` 显式装配同一路由，要求 `local-managed`、专用库和角色、候选迁移 `018_local_task_login_origin.sql` 及预登记的 `local-test` 来源；

不修改企业认证方式枚举。

该隔离库由具名操作员停用指定来源并持久撤销会话和任务来源，重新启用不恢复旧记录。

原仅登录入口不登记，也不能在已迁移的隔离任务库上降级启动。

## 4. 撤权及企业事件

**放行与时效：** 厂商事件的持久接收不等于员工已撤权。每个企业连接按真实验收冻结目录新鲜度、源变化到平台确认的最大时限及漏送告警；过期且不可核验时须阻止需要该事实的新准入，未知不得当作在职或离职。平台权威撤权提交之后，新准入不能由旧会话、令牌或缓存继续放行，不等待事件下发；调岗按当前组织关系重新授权，不误撤仍有效的独立个人授权。桌面和 Web 各自会话独立，员工级停用同时约束双端及其员工归因的运行授权。

### 4.1 submitIdentityRevocation · POST /internal/v1/identity/revocations

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/revocations`
- 调用方与用途：受权管理服务或身份状态同步服务，分别按租户及撤权类型授予权限。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | 见公共约定 | 可选 | 公共配置 T。 |
| `Content-Type` | 见公共约定 | JSON Body 必填 | 公共配置 J。 |
| `Idempotency-Key` | 见公共约定 | 必填 | 公共配置 K。 |

- 适用约定：T、J、M、K。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `target_kind` | Body | `TargetKind` | 是 | — |
| `target_id` | Body | `Id` | 是 | — |
| `tenant_id` | Body | `Id` | 是 | — |
| `reason` | Body | `source_unlinked` / `employee_disabled` / `device_unmanaged` / `manual_security` / `delegation_invalidated` | 是 | — |
| `evidence_ref` | Body | `Id` | 是 | — |

- Path/Query：无。

- Body：`target_kind:enum(binding,session,employee,delegation)`、`target_id:id`、`tenant_id:id`（选择范围，须验证权限）、`reason:enum(source_unlinked,employee_disabled,device_unmanaged,manual_security,delegation_invalidated)`、`evidence_ref:id`（权威事项、事件或审计引用，不能是未校验的源 payload）。

**响应约定**

- 响应：`200`，`data.revocation_id:id`、`target_kind`、`target_id:id`、`revoked_at:time`。

错误 `400001/400002/400003/401001/403001/404001/409002/503001/503002`。

**行为与补充说明**

- 补充表来源：`openapi.admission-revocation-target.yaml`；原分册的阶段和分支约束仍适用。

环境从受信调用方登记确定，不增加客户端自报字段。

目标授权须同时核验实际调用方、环境、租户、target_kind、target_id、reason 及 evidence_ref 的作用域和来源；不得仅凭租户级操作权限撤销任意对象。

先验权再重放，跨范围不可披露返回 `404001`，已知无动作权限返回 `403001`。

成功以原子提交可被全部适用在线验权点立即消费的权威拒绝状态和发件箱为准，不表示外部通知已送达；现行处理器向专用授权器传递实际请求的 TLS 上下文和完整待核验范围（租户、目标、原因、证据），首次写入和同键重放均先授权。

注入接口已具备，生产权威授权器尚未接线；候选 028 持久化撤权记录和发件箱不证明全部在线检查已接线。

正式开放前须验证登录、续期、Web/BFF、委托签发兑换、网关及受影响后台来源拒绝旧凭据；依赖无法核验时失败关闭；同键重放返回原事实，新动作不能用重复事件重激活或覆盖原撤权。

独立后台任务只有在独立授权仍有效时不受单次桌面退出影响；员工全局停用仍拒绝该员工归因的后台调用。

**回执幂等（候选仓储 028）：** 以受信环境、租户、已登记服务调用方、可信审计主体、撤权操作和原键隔离。

环境、调用方和审计主体由专用授权器返回，不来自请求字段；

调用方标识在证书轮换后必须保持稳定。

先复核当前权限，再读取或创建回执；

同范围同键同参并发仅提交一条撤权事实和一条发件箱记录，返回相同撤权 ID 和原提交时间；

同范围同键异参返回 `409002`。

并发事务无法确认结果时返回 `503002`，保留原键核对。

候选 028 只用于未部署基线，已有旧版 028 的环境须另评迁移，不得原地覆盖。

**正式放行门禁（不新增公开字段）：** 授权器在写入及读取同键回执前必须取得可信调用方及完整目标、原因和权威证据上下文。

目标不在可见范围时不披露；

权威不可达不等于对象不存在。

发布前按技术方案 §5.1 核验全部适用入口直接消费可见的权威拒绝事实；

异步通知只用于在途取消、对账和审计。

未通过矩阵前不得向正式环境注册本写操作，也不得把候选仓储回执作为在线生效证明。

**撤权放行证据：** 以 Identity 权威提交为分界，使用同一组撤权前有效的凭据，逐项留存撤权后新请求的请求号、拒绝结果和权威记录引用。

覆盖适用的登录、桌面续期、Web/BFF、委托签发与兑换、两阶段网关及受影响的后台来源；

未装配的入口单列为未通过，不用试点或仓储结果替代。

另验依赖不可达时失败关闭、同键重放不重复生效、单端退出不误撤有效独立授权、员工停用拒绝该员工归因的后台调用。

厂商发现时延与平台提交后生效分别取证。

**调用示例**

按 `openapi.admission-revocation-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/revocations HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "target_kind": "binding",
  "target_id": "target_id_demo_001",
  "tenant_id": "tenant_id_demo_001",
  "reason": "source_unlinked",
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
  "message": "示例内容",
  "data": {
    "revocation_id": "revocation_id_demo_001",
    "target_kind": "binding",
    "target_id": "target_id_demo_001",
    "revoked_at": "2026-12-26T12:00:00Z"
  }
}
```

**补充示例**

**示例**：`POST /internal/v1/identity/revocations`，`mTLS: identity-sync（握手）`，`Content-Type: application/json`，`Idempotency-Key: revoke_demo_key_001`，`{"target_kind":"employee","target_id":"emp_01","tenant_id":"tenant_demo","reason":"employee_disabled","evidence_ref":"directory_change_01"}` → `200 R1 {"code":0,"message":"success","data":{"revocation_id":"rv_01","target_kind":"employee","target_id":"emp_01","revoked_at":"2026-12-20T00:13:00Z"}}`；越租户 → `404 R2 {"code":404001,"message":"对象不存在或不可访问","data":null}`。

### 4.2 receiveProviderIdentityEvent · POST /api/v1/identity/provider-events/{connection_id}

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/provider-events/{connection_id}`
- 调用方与用途：企业身份变更通知；

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

- 适用约定：厂商原生签名及媒体类型待逐连接锁定，不信任外部 T。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

- 响应：源协议成功确认（成功码与 Body 由附件锁定）；只有验真并可靠持久接收后确认，失败按厂商重试契约，不返回平台写入成功。

**行为与补充说明**

不承接审批和消息事件。

**Path：** `connection_id:id`。

**Query/Body：** 厂商原始协议；

尽可能保留验真必需的原始字节，只在受控收件箱最短留存。

握手挑战若要求 GET 或特殊应答，须另登记方法/状态，未定版不默认开放。

收件箱按来源+作用域+事件 ID 去重，结果未知不重复应用，以权威目录读回对账。

载荷上限、超时、验签、挑战、重试期限与回执需为每个平台单独补齐。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 仅演示合成测试适配；测试签名须按适配器规则补齐，不适用真实厂商回调。 不以本示例推定正式响应或必填字段。

```http
POST /api/v1/identity/provider-events/connection_id_demo_001 HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "event_id": "evt_demo",
  "type": "user.changed"
}
```

**补充示例**

**示例**（合成测试适配，不代表厂商）：`POST /api/v1/identity/provider-events/corp_demo`，`Content-Type: application/json`，测试签名 `<signature>`，`{"event_id":"evt_demo","type":"user.changed"}` → 持久接收 `204 R1` 无 Body；签名未通过 → `403 R2` 无 Body；真实厂商的确认码及正文以锁版附件替换。

## 5. 非 HTTP 事件、追踪与发布要求

**对照总体 V3.5 的分批放行清单：** 下列各行独立验收，不把候选接口、处理器单测或另一批次的回执当作放行证据。

| 范围 | 现行线规与未满足条件 | 必须留存的证据 |
|---|---|---|
| 本机 P0-BG | 用隔离身份与独立库走真实链路。`openapi.worker-credentials-pilot.yaml` 描述现行 WORKER 签发/兑换，与 `openapi.worker-gateway-verification-pilot.yaml` 联用；不等企业账号或企业 Web。 | 任务来源登记、真实委托与短期凭据、计量预占和同一物理调用两次核验；未完成不据此放行。 |
| P0-LOCAL／受管续期 | 桌面 DPoP 证明不是设备入管证明。原生兑换处理器有构造入口，但生产启动尚未装配真实受管设备权威和原生兑换后端。 | 用实际权威核验受管、确认失管及依赖不可用三类；后两者不发新凭据。另验实际 LOCAL 领取、旧纪元拒绝及受撤权约束的独立网关访问。 |
| 正式企业登录 | 现行企业微信回调只读取已有有效映射。待接企业连接的真实目录权威与并发安全的首次建档，沿用原回调、兑换路径，不新增客户端开户接口。 | 有效未登记员工首次登录成功且并发复用唯一员工主体；停用、错租户、目录不可达、提交未知均不发码或会话。 |
| 正式撤权 | 处理器已要求专用、按目标和证据授权的注入接口；生产授权器及各在线入口仍须联验，路由保持未装配。 | 使用撤权前有效凭据验证提交后各入口拒绝；按 §4.1 分别记录权威提交与源变化发现时延。 |

**identity.revocation-committed.v1。** 身份域事务发件箱 → 网关流终止协作方／任务域／审计域；消息至少一次，消费方按 `source + event_id` 幂等记录，不以事件替代新调用在线验权。信封 `event_id:id`、`type:固定 identity.revocation-committed`、`schema_version:整数1`、`source:id`、`tenant_id:id`、`environment:id`、`aggregate_id:id`、`occurred_at:time`、`correlation_id:id`；`payload.revocation_id:id`、`payload.target_kind`、`payload.target_id:id`，不带秘密，不承诺全局顺序。追踪放消息元数据 `traceparent/request_id`，异步另开 Trace 时用 Span Link；回调从平台侧新建 Trace，与已验证的登录事务或来源事件号关联。未采样仍须可由请求号查到权威撤权和物理调用记录。示例：`event_id=evt_01，aggregate_id=emp_01，payload={revocation_id:rv_01,target_kind:employee,target_id:emp_01}`；重复送达不再发新的撤权操作。

**OpenAPI 评审基线。** `dashu-identity/openapi.admission-revocation-target.yaml` 描述 §2.1、§2.2、§2.9、§4.1 四项目标操作；不覆盖全部身份接口，不作为现有服务调用依据。`openapi.binding-sync-pilot.yaml`、`openapi.platform-verification-pilot.yaml` 继续记录试点实际线规，不以目标文件覆盖。归档 `identity-core.openapi.draft.yaml` 属历史草案。桌面、Web、管理账号、各执行证明分支和厂商锁版仍须归并为完整分层 OpenAPI 后统一冻结。

### 5.1 P0-BG 联合评审与验收（目标，未联验）

`dashu-identity/openapi.background-task-identity-target.yaml` 描述 TaskBFF 签发、只读验真、来源登记三个目标操作，与平台会话验真、WORKER 委托／兑换／网关核验的分册分开。首条仅限隔离受管、单模型 `BACKGROUND` 且 `runtime_resources=[]`；不混用通用草案、WORKFLOW 或旧试点响应。不把 Web、计划及厂商接入作为前置。

| 顺序与权威 | 必须保留的关联证据 | 验收反例 |
|---|---|---|
| ① 控制面发起，Identity 签发，任务中心专证只读验真 | 当前会话与动作、固定受众、两端请求号；不保存凭据 | 错动作、错受众、已撤销会话、只读证书调用写入均拒绝 |
| ② Task Authority 登记，Identity 持久回执，任务事务落库后可领 | 原 `task_id`、Identity 与任务中心的同一 `origin_ref`，以及独立 `operation_id` | 丢应答、单字段旧回执、错 `task_id`、缺引用或异源重试均不得开放领取；同源恢复同一引用 |
| ③ Worker 领取并获取受约束凭据 | 同一任务、尝试、领取、纪元、锁版配置和受众 | 旧纪元、错持有者、错目标或源失效不签发；来源引用不是执行许可 |
| ④ Higress 首验 → 计量原子预占与首次发送权 → Higress 最终复核 → 持久 `SEND_INTENT` → 单次出站 | 同一 `invocation_id`、两次不同 Identity 请求号、同一调用绑定／最终报文摘要、预占／派发引用、唯一发送意图和出站证据 | 两次之间撤权、推进纪元、第二次超时、首次许可丢失、仅有重放回执、意图提交未知或进程重启恢复均不新增出站；许可不得重放 |
| ⑤ 原调用对账及成果回读 | 按原调用与发布版本的可信结算和成果读取证据 | 未知保留原调用与适用占额，不凭超时释放、不换键补发、不显示虚假完成 |

调用顺序以总体 V3.5 图 2B 和计量 §3.4.1 的合并准入目标为准。旧分步预占/准入只作既有试点：不得作为目标替代，更不得在合并请求超时后降级。Higress 不改 WORKER 核验 Body，由受信网关绑定两次核验和最终发送；Identity 回执不授予发送权。最终拒绝或未知时，按原调用向计量查证，仅依据计量契约认可的确证释放；已越过最终准入的在途按原回执取消、对账。合并准入的目标私有报文见计量 §3.4.1 与 `openapi.background-invocation-admission-target.yaml`；先按同一原调用验证首次许可与只读查证的区分，再联合确认逐跳超时预算、保留窗口及真实部署证据，未联验不开放目标批次。

**计量授权边界（M-04，业务已定）。** 新调用准入核验受管网关和当前任务委托，网关最终复核不得复用首验结论。历史查证、对账、结算、释放及网关专用证据读取分别校验当前服务身份、目标动作、租户环境及原对象；不要求原员工委托续期，不因查证获权而授予写账或发送权。正式动作名、受众、委托头和签发校验方式须与计量、网关及调用方会签，本条不新增凭据或权限。

### 5.2 后续独立批次的整改设计（不阻塞 P0-BG，尚未冻结）

| 批次 | 拟采用的方案 | 独立放行反例 |
|---|---|---|
| 正式企业准入 | 正常启用策略至少一条来源；紧急阻断另存 Identity 权威标记并优先于策略，由独立获权管理通道写入，不要求故障厂商在线。解除需单独授权、重新核验连接和比较当前修订。目标只定行为，路径、载荷和授权责任人须联合冻结。 | 最后一条来源可阻断；旧事务、码、适用会话及委托不再放行；不回退，解除后不恢复旧会话。 |
| 正式撤权 | 按 §4.1 冻结目标、允许原因、证据权威、目标匹配及在线检查点：绑定只接受确切连接/来源事实，单会话只接受该会话的退出、安全或设备证据，员工只接受该租户员工停用事实或经登记的等效授权，委托只接受与原委托绑定的终止或任务/租约事实。缺登记组合默认拒绝，不将人工调用方身份等同于证据。 | 各目标验错绑、越租户、依赖超时、同键重放、撤权提交后旧凭据及不受影响范围；异步确认不代替在线拒绝。 |
| 企业 Web | 候选由服务端保留当前浏览器会话族指针，轮换与退出只操作所属族的 Cookie；以分族名称、当前族原子切换及限量清理隔离迟到响应。不靠前端串行，不影响其他浏览器或设备。命名、防止旧事务覆盖新族、Cookie 上限和降级行为在 §1A 联合定版前不作承诺。 | 登录 B 后分别交付 A 的迟到回调、续期或退出响应，A 不恢复，B 不被清除，业务不归错员工。 |
| 桌面管理及 LOCAL | 补齐开户、重置、解锁、停用及绑定恢复线规、账号当前资料读契约；另冻原生证明与恢复窗、受管设备真实权威和确切 LOCAL 任务绑定。 | 不接受暗改状态、不恢复旧凭据；确认失管和无法查证分别拒绝，不以 WORKER 通过替代。 |
| 工作流、计划／服务、个人微信及厂商事件 | 分别冻结持有者证明、来源授权、个人租户限制与逐连接事件线规。不让计划保存员工会话，不用消息送达代替在线撤权。 | 跨受众、错归因、回调重放和漏送对账分别验收；未冻结的目标能力保持关闭。 |

**待冻结项。** 发布前必须产出并审查完整 OpenAPI 实体文件（共享 Header、鉴权方案、完整字段、响应与 route method 判定必须机器校验），并同步桌面、控制面、Higress 和工作负载。厂商实际线规、原生 DPoP nonce/重放窗口、授权证明读回、Higress 双次校验与 mTLS 转发信任、超时/留存上限按真实联调定版；若已有经验证的标准令牌兑换协议则只保留一条线上契约并更新本文件。不得把草案或模拟响应视为实现证据。

## 逐接口定义索引（原目录条目展开）

以下保留原分册对正式、候选与消费映射的区分。下表未定义的字段不新增；已有独立权威正文的入口继续以原分册或模块附件为准。

### `POST /internal/v1/identity/platform-session-verifications`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/platform-session-verifications`
- 原文归属：其他接口与同路径分支
- 本次状态：仅试点基线

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `access_token` | Body | string | 是 | — |
| `audience` | Body | `control-plane-api` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 范围或待办：§5；
- 范围或待办（续）：保留独立平台会话试点线规，不计入六项

- 补充表来源：`openapi.platform-verification-pilot.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.platform-verification-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/platform-session-verifications HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "access_token": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "audience": "control-plane-api"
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
    "session_id": "session_id_demo_001",
    "employee_id": "employee_id_demo_001",
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "audience": "control-plane-api",
    "access_expires_at": "2026-12-26T12:00:00Z"
  }
}
```

### `GET /api/v1/identity/web/login-providers`

**接口概要**

- 方法：`GET`
- 路径：`/api/v1/identity/web/login-providers`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：1A.2 接口清单

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 机器契约未声明显式请求参数。 |

**响应约定**

- 成功与约束：`200`，`data` 仅含 `items[]`（最多 50 项，无分页）；
- 成功与约束（续）：沿用 §1.1 的连接项结构，仅返回当前部署已启用的企业 Web SSO 连接（`wecom/dingtalk/feishu`，`login_enabled=true`，显示名 1–80 字符），不暴露账号；
- 成功与约束（续）：超限按 §1.1 不静默截断。

**行为与补充说明**

- 范围或待办：§1A；
- 范围或待办（续）：企业 Web 连接发现
- 请求与调用者：浏览器；
- 请求与调用者（续）：无参数、无正文

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /api/v1/identity/web/login-providers HTTP/1.1
Host: example.invalid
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
    "items": []
  }
}
```

### `POST /api/v1/identity/web/login-transactions`

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/web/login-transactions`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：1A.2 接口清单

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Origin` | string / uri | 是 | 必须精确匹配部署 HTTPS Origin |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Body | `Id` | 是 | minLength=1；maxLength=128 |
| `return_to` | Body | string | 否 | 规范站内允许路径；省略为首页；minLength=1 |

**响应约定**

- 成功与约束：`200`，`data` 返回 `authorization_url`（已登记企业提供方的绝对 HTTPS 地址）及 `expires_at:time`，不返回 `Location`。
- 成功与约束（续）：Identity 设置短期事务 Cookie，浏览器再导航到授权地址；
- 成功与约束（续）：Identity 校验连接及站内路由白名单，不得用 `return_to` 决定回调 URI。
- 成功与约束（续）：仅接受规范站内路径及对应路由允许的非敏感查询参数，拒绝绝对地址、协议相对地址、非规范编码和不在白名单的路径。
- 成功与约束（续）：新的登录启动替换当前浏览器的待完成事务；
- 成功与约束（续）：不重试旧回调。

**行为与补充说明**

- 范围或待办：§1A；
- 范围或待办（续）：Web 事务及 Cookie 边界
- 请求与调用者：浏览器；
- 请求与调用者（续）：`connection_id:id`，可选 `return_to:string`（相对管理页面，默认管理首页）

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/web/login-transactions HTTP/1.1
Host: example.invalid
Origin: https://example.invalid
Content-Type: application/json

{
  "connection_id": "connection_id_demo_001"
}
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Set-Cookie: demo_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "authorization_url": "https://example.invalid/resource",
    "expires_at": "2026-12-26T12:00:00Z"
  }
}
```

### `GET /api/v1/identity/web/callbacks/{connection_id}`

**接口概要**

- 方法：`GET`
- 路径：`/api/v1/identity/web/callbacks/{connection_id}`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：1A.2 接口清单

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `connection_id` | Path | `Id` | 是 | minLength=1；maxLength=128 |
| `code` | Query | `Secret` | 否 | 不透明秘密，不得记录；minLength=1 |
| `state` | Query | `Secret` | 否 | 不透明秘密，不得记录；minLength=1 |

**响应约定**

- 成功与约束：成功 `303` 到已校验站内路径，设置新会话 Cookie、清除事务 Cookie。
- 成功与约束（续）：服务端核对事务 Cookie、state、连接、租户/环境、精确 HTTPS 回调，以及适用的 nonce、PKCE 与成员身份；
- 成功与约束（续）：换码及本地签发不得重复。
- 成功与约束（续）：拒绝或结果未知走安全错误页及请求号，禁止回跳未知地址、重用上游码。

**行为与补充说明**

- 范围或待办：§1A；
- 范围或待办（续）：Web 回调和跨族切换
- 请求与调用者：厂商浏览器导航；
- 请求与调用者（续）：已登记连接原生 `code/state` 或受控失败参数，无正文

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /api/v1/identity/web/callbacks/connection_id_demo_001 HTTP/1.1
Host: example.invalid
```

**响应示例**

```http
HTTP/1.1 303 See Other
X-Request-ID: demo_001
Cache-Control: no-store
Set-Cookie: demo_001
Location: demo_001
```

### `GET /api/v1/identity/web/session`

**接口概要**

- 方法：`GET`
- 路径：`/api/v1/identity/web/session`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：1A.2 接口清单

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Web-Context` | `WebContext` | 是 | 非凭证；须匹配当前已验会话族，匹配失败返回 409003，不返回新上下文或 CSRF。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 机器契约未声明显式请求参数。 |

**响应约定**

- 成功与约束：`200`，`data` 含 `expires_at:time`（当前有效截止）、`absolute_expires_at:time`、`csrf_token:secret`；
- 成功与约束（续）：只读，不隐式续期。
- 成功与约束（续）：浏览器仅在内存保存 CSRF 值。

**行为与补充说明**

- 范围或待办：§1A；
- 范围或待办（续）：当前浏览器会话查询
- 请求与调用者：浏览器；
- 请求与调用者（续）：当前 Cookie，无参数

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
GET /api/v1/identity/web/session HTTP/1.1
Host: example.invalid
X-Web-Context: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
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
    "expires_at": "2026-12-26T12:00:00Z",
    "absolute_expires_at": "2026-12-26T12:00:00Z",
    "csrf_token": "csrf_token_demo_001"
  }
}
```

### `POST /api/v1/identity/web/session/renewals`

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/web/session/renewals`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：1A.2 接口清单

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Origin` | string / uri | 是 | 必须精确匹配部署 HTTPS Origin |
| `X-CSRF-Token` | `Secret` | 是 | 不透明秘密，不得记录；minLength=1 |
| `X-Web-Context` | `WebContext` | 是 | 非凭证；须匹配当前已验会话族，匹配失败返回 409003，不返回新上下文或 CSRF。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 机器契约未声明显式请求参数。 |

**响应约定**

- 成功与约束：`200`，返回与查询相同字段及新 Cookie；
- 成功与约束（续）：原子轮换句柄和 CSRF，保留原绝对截止；
- 成功与约束（续）：旧句柄不能用于业务请求。

**行为与补充说明**

- 范围或待办：§1A；
- 范围或待办（续）：跨会话族迟到响应
- 请求与调用者：浏览器；
- 请求与调用者（续）：当前 Cookie、Origin、`X-CSRF-Token`，无正文

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /api/v1/identity/web/session/renewals HTTP/1.1
Host: example.invalid
Origin: https://example.invalid
X-CSRF-Token: X_CSRF_Token_demo_001
X-Web-Context: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

**响应示例**

```http
HTTP/1.1 200 OK
X-Request-ID: demo_001
Cache-Control: no-store
Set-Cookie: demo_001
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "expires_at": "2026-12-26T12:00:00Z",
    "absolute_expires_at": "2026-12-26T12:00:00Z",
    "csrf_token": "csrf_token_demo_001"
  }
}
```

### `DELETE /api/v1/identity/web/session`

**接口概要**

- 方法：`DELETE`
- 路径：`/api/v1/identity/web/session`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：1A.2 接口清单

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Origin` | string / uri | 是 | 必须精确匹配部署 HTTPS Origin |
| `X-CSRF-Token` | `Secret` | 是 | 不透明秘密，不得记录；minLength=1 |
| `X-Web-Context` | `WebContext` | 是 | 非凭证；须匹配当前已验会话族，匹配失败返回 409003，不返回新上下文或 CSRF。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 机器契约未声明显式请求参数。 |

**响应约定**

- 成功与约束：持久撤销当前会话后 `204` 并清除同属性 Cookie；
- 成功与约束（续）：不退出桌面或其他独立会话。
- 成功与约束（续）：失效 `401`；
- 成功与约束（续）：依赖故障 `503` 不显示服务端退出成功。

**行为与补充说明**

- 范围或待办：§1A；
- 范围或待办（续）：跨会话族退出与清理
- 请求与调用者：浏览器；
- 请求与调用者（续）：当前 Cookie、Origin、`X-CSRF-Token`，无正文

- 补充表来源：`openapi.web-admin-target.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.web-admin-target.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
DELETE /api/v1/identity/web/session HTTP/1.1
Host: example.invalid
Origin: https://example.invalid
X-CSRF-Token: X_CSRF_Token_demo_001
X-Web-Context: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

**响应示例**

```http
HTTP/1.1 204 No Content
X-Request-ID: demo_001
Cache-Control: no-store
Set-Cookie: demo_001
```

### `POST /api/v1/identity/web/browser-initializations`

**接口概要**

- 方法：`POST`
- 路径：`/api/v1/identity/web/browser-initializations`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：1A.2 接口清单

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Origin` | string / uri | 是 | 必须精确匹配部署 HTTPS Origin |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| — | — | — | — | 机器契约未声明显式请求参数。 |

**响应约定**

- 成功与约束：`204`；
- 成功与约束（续）：只初始化关联，不登录、不签发会话。

**行为与补充说明**

- 范围或待办：补充协议 §2.1；
- 范围或待办（续）：只初始化浏览器关联
- 请求与调用者：浏览器；
- 请求与调用者（续）：精确 Origin，无 Query/Body；
- 请求与调用者（续）：补充协议 §2.1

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
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：1A.2 接口清单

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

**响应约定**

- 成功与约束：`200`，返回稳定员工、租户、环境、`expires_at`；
- 成功与约束（续）：不返回句柄或执行凭证。
- 成功与约束（续）：Identity 选取当前族当前代；
- 成功与约束（续）：BFF 从实际路由确定读写。
- 成功与约束（续）：不判业务授权。

**行为与补充说明**

- 范围或待办：§1A；
- 范围或待办（续）：BFF 内部 Web 会话验真
- 请求与调用者：仅受信 BFF mTLS；
- 请求与调用者（续）：`browser_handle`、`session_candidates` 和其余严格字段见补充协议 §2.1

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
  "operation": "READ"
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
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核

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

- 范围或待办：补充协议 §2.4；
- 范围或待办（续）：管理业务委托签发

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
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核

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

- 范围或待办：补充协议 §2.4；
- 范围或待办（续）：管理业务委托只读验真，返回签发时绑定的 `caller_service_id`，由下游在授权及业务读写前核对本次可信 BFF 入站身份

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

### `GET /internal/v1/identity/directory/organizations`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/identity/directory/organizations`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核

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

- 范围或待办：补充协议 §3.1；
- 范围或待办（续）：受权组织与关系查询

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/identity/directory/organizations HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/identity/directory/organizations/{org_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/identity/directory/organizations/{org_id}`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核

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

- 范围或待办：补充协议 §3.1；
- 范围或待办（续）：受权组织详情

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/identity/directory/organizations/org_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/identity/directory/employees`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/identity/directory/employees`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核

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

- 范围或待办：补充协议 §3.1；
- 范围或待办（续）：受权员工查询

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/identity/directory/employees HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/identity/directory/employees/{employee_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/identity/directory/employees/{employee_id}`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核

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

- 范围或待办：补充协议 §3.1；
- 范围或待办（续）：受权员工详情

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 不以本示例推定正式响应或必填字段。

```http
GET /internal/v1/identity/directory/employees/employee_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/identity/bindings`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/bindings`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核
- 原文归属：2.8 createIdentityBinding / deleteIdentityBinding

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

- 范围或待办：§2.8；
- 范围或待办（续）：管理绑定与独立恢复命令
- 原接口说明：与 `DELETE /internal/v1/identity/bindings/{binding_id}` 用于受审计的外部身份绑定和解绑。
- 原接口说明（续）：企业绑定仅以当前有效的权威目录成员事实为依据；
- 原接口说明（续）：邀请、审批或管理员核验只能补充审计证据，不能代替成员资格。
- 原接口说明（续）：服务端校验同环境、租户、连接和目录稳定成员键，禁止按姓名、邮箱、手机号合并，禁止人工覆盖冲突映射。
- 原接口说明（续）：首次企业登录按 §1.5 自动建档，不要求调用管理绑定接口。
- 原接口说明（续）：解绑只撤销该来源及其依赖授权，不删除内部员工；
- 原接口说明（续）：个人身份绑定采用个人租户自身的获准来源规则。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/identity/bindings HTTP/1.1
Host: example.invalid
```

### `DELETE /internal/v1/identity/bindings/{binding_id}`

**接口概要**

- 方法：`DELETE`
- 路径：`/internal/v1/identity/bindings/{binding_id}`
- 原文归属：其他接口与同路径分支
- 本次状态：待独立审核

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `binding_id` | Path | 见原约定 | 是 | 路径占位参数。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 范围或待办：§2.8；
- 范围或待办（续）：管理解绑与在线撤权

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
DELETE /internal/v1/identity/bindings/binding_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/identity/worker-runtime-verifications`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/worker-runtime-verifications`
- 原文归属：其他接口与同路径分支
- 本次状态：仅试点基线

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`taskVerification`。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `read_bearer` | Body | `Secret` | 是 | 不透明凭据，不得入日志或 journal；minLength=1 |
| `reader_certificate_thumbprint` | Body | `Thumbprint` | 是 | 实际叶证书 DER 的 SHA-256 小写十六进制 |
| `audience` | Body | `ReadAudience` | 是 | — |
| `binding` | Body | `RunKey` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 范围或待办：§3.4.1；
- 范围或待办（续）：独立 Worker 身份及执行读回验真，不计入六项

- 补充表来源：`openapi.worker-background-target-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.worker-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/worker-runtime-verifications HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Content-Type: application/json

{
  "read_bearer": "example-placeholder-not-a-credential",
  "reader_certificate_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "audience": "taskRecovery",
  "binding": {
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "claim_id": "claim_id_demo_001",
    "epoch": 1
  }
}
```

**响应示例**

```http
HTTP/1.1 200 OK
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "reader_kind": "WORKER_DIRECT",
    "subject_kind": "WORKER",
    "audience": "taskRecovery",
    "binding": {
      "task_id": "task_id_demo_001",
      "attempt_id": "attempt_id_demo_001",
      "claim_id": "claim_id_demo_001",
      "epoch": 1
    },
    "reader_certificate_thumbprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "lane_ref": "lane_ref_demo_001",
    "worker_ref": "worker_ref_demo_001",
    "checked_at": "2026-12-26T12:00:00Z",
    "expires_at": "2026-12-26T12:00:00Z"
  }
}
```

### `POST /internal/v1/identity/workflow-draft-credentials`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/workflow-draft-credentials`
- 原文归属：其他接口与同路径分支
- 本次状态：仅试点基线

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `audience` | Body | `workflow-definition-management` | 是 | — |
| `operation` | Body | `DraftOperation` | 是 | — |
| `access_token` | Body | `SessionSecret` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 范围或待办：§5 平台验真试点分册；
- 范围或待办（续）：设计态目标另审

- 补充表来源：`openapi.platform-verification-pilot.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.platform-verification-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/identity/workflow-draft-credentials HTTP/1.1
Host: example.invalid
Content-Type: application/json

{
  "audience": "workflow-definition-management",
  "operation": "listWorkflowDefinitions",
  "access_token": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

### `POST /internal/v1/identity/workflow-draft-credential-verifications`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/workflow-draft-credential-verifications`
- 原文归属：其他接口与同路径分支
- 本次状态：仅试点基线

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 机器契约未声明 Header 字段；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `audience` | Body | `workflow-definition-management` | 是 | — |
| `operation` | Body | `DraftOperation` | 是 | — |
| `service_token` | Body | `SessionSecret` | 是 | — |
| `delegation` | Body | `DraftDelegation` | 是 | maxLength=4096 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 范围或待办：§5 平台验真试点分册；
- 范围或待办（续）：设计态目标另审

- 补充表来源：`openapi.platform-verification-pilot.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.platform-verification-pilot.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。

**请求示例**

```http
POST /internal/v1/identity/workflow-draft-credential-verifications HTTP/1.1
Host: example.invalid
```

**响应示例**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "employee_id": "employee_id_demo_001",
    "tenant_id": "tenant_id_demo_001",
    "environment_ref": "environment_ref_demo_001",
    "audience": "workflow-definition-management",
    "operation": "listWorkflowDefinitions"
  }
}
```

### `POST /internal/v1/identity/workflow-debug-credentials`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/workflow-debug-credentials`
- 原文归属：其他接口与同路径分支
- 本次状态：仅试点基线
- 原文归属：3.4.3 工作流设计态和发布交接凭据（目标约束，未实现）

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

- 范围或待办：§3.4.3；
- 范围或待办（续）：不将固定后台提交用途的目标凭据用作 DEBUG
- 唯一调用方：任务中心，独立 mTLS 证书固定值
- JSON 请求：`audience, workflow_id, version_id, service_token, delegation`（末两项为当次 BFF 已验证的原凭据）
- `200 data`：`{credential}`（专用紧凑 Bearer）

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/identity/workflow-debug-credentials HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/identity/workflow-debug-credential-verifications`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/workflow-debug-credential-verifications`
- 原文归属：其他接口与同路径分支
- 本次状态：仅试点基线
- 原文归属：3.4.3 工作流设计态和发布交接凭据（目标约束，未实现）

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

- 范围或待办：§3.4.3；
- 范围或待办（续）：DEBUG 正式凭据边界待独立审核
- 唯一调用方：Definition，独立 mTLS 证书固定值
- JSON 请求：`audience, workflow_id, version_id, credential`
- `200 data`：`{employee_id, tenant_id, environment_ref, audience, service, workflow_id, version_id}`；
- `200 data`（续）：`service=governance`

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 正文没有可核实的完整示例，此处只展示已知请求要素，不可直接发送。 不以本示例推定正式响应或必填字段。

```http
POST /internal/v1/identity/workflow-debug-credential-verifications HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/identity/worker-execution-read-credentials`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/worker-execution-read-credentials`
- 原文归属：3.4.1a Worker 直读及领取窗口签发（目标评审档，未联签）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerIssuance`。 |
| `Idempotency-Key` | string | 是 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `audience` | Body | `ReadAudience` | 是 | — |
| `binding` | Body | `RunKey` | 是 | — |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求及回执：`{audience,binding:{task_id,attempt_id,claim_id,epoch}}`；
- 请求及回执（续）：每次只允许 `taskRecovery` 或 `runtimeRead`。
- 请求及回执（续）：回显 `audience,binding,expires_at`，返回独立不透明 `read_bearer`。
- 权威与边界：专用签发动作 `worker.execution-read.issue`；
- 权威与边界（续）：绑定已验证叶证书和已登记逻辑 Worker。
- 权威与边界（续）：最多 30 秒且不晚于持有者登记、出站证书期限；
- 权威与边界（续）：不要求模型委托，不以本次签发证明有效租约或配置权。
- 权威与边界（续）：任务中心在每次读回在线验真后，以自身权威复验现时领取、动作与锁定配置，拒绝调用方错绑。

- 补充表来源：`openapi.worker-background-target-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.worker-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/worker-execution-read-credentials HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{
  "audience": "taskRecovery",
  "binding": {
    "task_id": "task_id_demo_001",
    "attempt_id": "attempt_id_demo_001",
    "claim_id": "claim_id_demo_001",
    "epoch": 1
  }
}
```

**响应示例**

```http
HTTP/1.1 200 OK
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "audience": "taskRecovery",
    "binding": {
      "task_id": "task_id_demo_001",
      "attempt_id": "attempt_id_demo_001",
      "claim_id": "claim_id_demo_001",
      "epoch": 1
    },
    "expires_at": "2026-12-26T12:00:00Z",
    "read_bearer": "example-placeholder-not-a-credential"
  }
}
```

### `POST /internal/v1/identity/worker-claim-admissions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/identity/worker-claim-admissions`
- 原文归属：3.4.1a Worker 直读及领取窗口签发（目标评审档，未联签）

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | Bearer | 是 | 认证方案（OpenAPI 名称）：`workerIssuance`。 |
| `Idempotency-Key` | string | 是 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| 请求体整体 | Body | object | 是 | 固定为 `{}`。 |

**响应约定**

本节未单列响应约定；以原协议或权威分册为准。

**行为与补充说明**

- 请求及回执：`{}`；
- 请求及回执（续）：返回 `window_id,not_before,expires_at,admission_credential`。
- 请求及回执（续）：凭据仅用于 `X-Worker-Claim-Admission`，不替代领取的 mTLS 和 `workerRuntime`。
- 权威与边界：专用签发动作 `worker.claim-admission.issue`；
- 权威与边界（续）：从登记取得租户、环境、逻辑实例、泳道、登记连续性和证书绑定。
- 权威与边界（续）：窗口凭据为受众限定的权威认证事实，由任务中心在首次决定事务内核对时效及原键窗口，Identity 不读取队列或分配领取。
- 权威与边界（续）：见任务中心 C02.3。

- 补充表来源：`openapi.worker-background-target-v1-review.yaml`；原分册的阶段和分支约束仍适用。

**调用示例**

按 `openapi.worker-background-target-v1-review.yaml` 的对应操作构造；身份凭据与业务 ID 均为示例值。

**请求示例**

```http
POST /internal/v1/identity/worker-claim-admissions HTTP/1.1
Host: example.invalid
Authorization: Bearer <service-or-user-token>
Idempotency-Key: example-request-0001
Content-Type: application/json

{}
```

**响应示例**

```http
HTTP/1.1 200 OK
Cache-Control: no-store
Content-Type: application/json

{
  "code": 0,
  "message": "success",
  "data": {
    "window_id": "aaaaaaaaaaaaaaaaaaaaaa",
    "not_before": "2026-12-26T12:00:00Z",
    "expires_at": "2026-12-26T12:00:00Z",
    "admission_credential": "admission_credential_demo_001"
  }
}
```
