# 大树审批服务 API 接口详细设计 V1.0（评审稿）

> 2026-12-24 · 评审候选，未冻结、未登记生产路由。依据[独立技术设计](<../../../01-技术方案/企业复用与网关扩展/大树审批服务技术方案-正式版-V1.0.md>)、[领域服务公共约定](<../大树领域服务 API 公共约定-正式版-V1.0.md>)及[公开控制面契约](<../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)。候选私有 API 只向批准的调用方开放；不新增 `/api/v2` 操作。既有公开接口字段、枚举与状态以当前 OpenAPI 为权威；私有部署和身份适配须另行冻结。

**物理部署归属（收敛定案）：** 优先复用企业审批权威；缺口另评。本文是逻辑领域 API 分册，不代表独立进程或域名。组内调用经应用端口，外部按宿主地址和领域动作路由；方法、业务路径、字段、状态、幂等范围及业务事实归属不变。受众按宿主与动作联合冻结，不能通过同部署绕过授权。共用监听器的诊断入口须按公共约定明确目标领域。

## 0. 协议方案（依据总体方案 V3.5，评审候选）

**依据与状态：** 本节按[总体方案 V3.5](<../../../01-技术方案/大树总体技术方案-正式版-V3.5.md>) §2/§2.0.1/§11.1 及图 2A 时序基准、[接口评审状态清单](<../../04-索引与台账/接口评审状态清单.md>)、[领域服务公共约定](<../大树领域服务 API 公共约定-正式版-V1.0.md>)与[公开控制面契约](<../../01-平台权威契约/大树控制面 API 协议-正式版-V1.0.10.md>)整理审批域协议分层，不改变本册逐接口线规；接口状态以状态清单为唯一权威，文档变更按其「变更顺序（固化）」。`dashu-approval` 是逻辑领域标识，优先复用企业审批权威与现有内网地址，沿用宿主服务地址、监听及工作负载身份，不计入十二个核心部署单元，不预设独立域名或进程；缺口自建见[审批服务技术方案 §7](<../../../01-技术方案/企业复用与网关扩展/大树审批服务技术方案-正式版-V1.0.md>)。

**分层与接口来源：**

| 层 | 操作／路径 | 状态口径 | 来源 |
|---|---|---|---|
| 控制面公开 | `listApprovals`、`getApproval`、`getApprovalInputs`、`decideApproval`、`withdrawApproval` | 状态清单「审批、角色与授权」列为 ✅ 通过 | 公开控制面契约 V1.0.10 |
| 私有消费契约（§2） | `/internal/v1/approvals` 及详情、输入、决议、撤回 | 既有公开契约的内部消费映射，保留路径、Schema、错误与业务 ID | 公共约定 §消费者公共规则 |
| 私有候选（§3.1–§3.4） | `approval-requests`、`consumptions`、`consumptions/{consumption_id}`、`eligibility-checks` | 候选（默认关闭），不挂载、不注册、不生成生产客户端 | 仅向批准的调用方开放 |
| 协作候选（§3.5） | 复用受理、消费、查证与资格核验 | 联合评审候选、待联签 | 总体方案 §2 流程精简候选 |

不新增 `/api/v2` 操作、审批决定接口或通用审批编排 API，不另建审批队列；浏览器和桌面不直连私有方法。

**身份与受众：** 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS 与面向该宿主及准确领域动作的短期 `Authorization: Bearer`；受众按宿主与动作联合冻结，不复用其他服务受众，也不能通过同部署绕过授权。BFF 代员工需可信委托，租户/环境取认证而不接受自报 Header/Body；Identity 事实与权限服务判定分离，逐操作核验环境、租户、动作、对象及当前范围，跨域事实不可用失败关闭。

**报文、幂等与错误：** 三字段信封 `code`/`message`/`data`，失败用已登记六位错误码且 HTTP 同步状态前三位一致、`data:null`；`X-Request-ID` 与可选 `traceparent`，响应 `Cache-Control: no-store`。GET 与明确只读 POST 不发幂等键，其他写必填 `Idempotency-Key`；条件修改用强 ETag `If-Match`，缺头 `400002`、失配 `412001`。重放先验当前权限再查原键同参回执，同键异参 `409002`；未知写按原键/原业务 ID 查证，不以空页、旧许可、零值或假成功代替。消费未知选码 `ERR-01` 仍为 `GATE_PENDING`，不扩写 `504001` 语义、不编造编号。

**时序与跨域对应（图 2A）：** 业务域按 `action`、`policy_ref`、`object_ref`/`object_version`、`input_ref`/`input_digest` 与 `expires_at` 发起，审批域验证来源、锁定输入及环节规则后返 201 与本域 Location；具名有权人依当前环节和资格决议，首次有效决议只推进一次；业务域以稳定 `consumption_id` 消费并按原键查证，人工与自动共用原消费 ID。通知只作唤醒，消费不代替应用证明；审批通过不等于发布/授权/调额生效，副作用由业务所有者执行，同次申请只建一个审批对象。

**冻结与验收门禁：** 未完成正式动作/受众登记、源权威接线、数据库事务、逐接口完整内部 OpenAPI 机器校验与真实联调前禁止启用（§6）；按固定报文验证正常、缺字段、当前撤权、跨租户/环境、冲突、依赖故障及未知恢复。文档评审通过、缺口登记或联验材料齐备均不等于契约冻结、路由注册或生产放行。

## 1. 公共约定与数据类型

- 私有 URI 前缀 `/internal/v1`，HTTPS/mTLS、面向该服务和动作的短期 `Authorization: Bearer`；BFF 代员工需可信委托，服务调用按专用身份。运行或源事件需核实实际主体与来源。租户/环境取认证，不接受自报 Header/Body；不复用其他服务受众。
- `X-Request-ID`（入口生成或可信同步传递），`traceparent`/`tracestate` 可选，响应 `X-Request-ID`、`Cache-Control: no-store`；JSON 请求 `Content-Type: application/json`。GET、明确只读 POST 不发送幂等键；其他 POST/PATCH 必填 `Idempotency-Key`（1–128 ASCII），条件修改 `If-Match` 按逐项声明；缺少条件头为 400002，修订不匹配为 412001。强 ETag 由源生成，不是权限证明。重放先验当前权限，再查原键同参回执；同键异参 409002。
- 成功 `{"code":0,"message":"success","data":...}`；失败 `{"code":503002,"message":"授权依赖不可用","data":null}`（示例）。401 带 WWW-Authenticate；未知路径 404001，方法不支持 405 无正文及 Allow。202 仅受理，201 只在对象持久且 Location 可查时返回，不等于业务生效；Location 使用本域路径，BFF 仅重写有对应公开操作的地址。
- 表中 `?` 表示可省略，`|null` 表示明确可空；其余必填且非空，未知入参拒绝。`id` 不透明 1–128 ASCII；`short` 字符串 1–256；`text` 1–4096（上下文内容另受预算限制）；`time` UTC RFC3339；`digest` sha256: + 64 位小写十六进制；`int` 非负 JSON 安全整数，`positive_int` 正整数，`decimal` 精确十进制字符串；`bool` 布尔；`Ref={id,version_id,digest}`；`cursor` 不透明，`limit` 默认 50、1–100。数组去重、长度上限按业务冻结（候选 100）；`Page<T>={items:T[],next_cursor:string|null}`，不返回未授权总数；游标绑定主体、范围、查询、水位并每页验权。
- 新候选通用错误：400001 结构错误/400002 缺参或头/400003 值或范围非法；401001/401002 身份无效/过期；403001 明确无权、404001 隐藏或不存在；409001 状态不允许、409002 同键异参、412001 条件修订失配；429001/429002 并发/频率，500001 内部错误，503001/503002/503003/503004 DB/授权/依赖/容量未知，504001 上游超时。只读不返回写幂等错误；无 If-Match 的操作不使用 412。依赖故障不得用空页、旧许可、零值或假成功代替；未知写按原键与业务 ID 查证。候选 JSON 上限 64 KiB（运行内容/数据面独立约束），起始截止 10 秒，跨服务缩短；容量、留存及 SLA 待验收。



## 2. 现有公开接口消费契约

### `GET /internal/v1/approvals` · listApprovals

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/approvals`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `status` | Query | `PENDING&#124;APPROVED&#124;RETURNED&#124;WITHDRAWN&#124;EXPIRED` | 否 | — |
| `object_id` | Query | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `cursor` | Query | `string` | 否 | minLength=1；maxLength=2048 |
| `limit` | Query | `integer` | 否 | minimum=1；maximum=100；default=50 |

**响应约定**

成功 HTTP `200`，`data: ApprovalList`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/approvals`；

私有同形路径为目标候选，未部署。

动作 `approval.list`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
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
    ],
    "next_cursor": null
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/approvals HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/approvals/{approval_id}` · getApproval

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/approvals/{approval_id}`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**响应约定**

成功 HTTP `200`，`data: Approval`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `ETag`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/approvals/{approval_id}`；

**详情增量（待联签）**：仅本操作在 `RETURNED` 且当前获准读取原决议意见时返回 `return_reason`（1–4096 字符），取原有效退回决议的 `reason`，与原审批、对象版本和摘要绑定。重提后按旧 ID 独立验权。无意见读权但可见审批时省略；权威不可用返回依赖错误，不以空串或缓存代替。列表、写回执、审计不扩展。

私有同形路径为目标候选，未部署。

动作 `approval.read`；

BFF 受信身份及当前员工委托。

按权威域及当前数据权限读取/办理。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "approval_id_001",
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

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/approvals/approval_id_demo_001 HTTP/1.1
Host: example.invalid
```

### `GET /internal/v1/approvals/{approval_id}/inputs` · getApprovalInputs

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/approvals/{approval_id}/inputs`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**响应约定**

成功 HTTP `200`，`data: ApprovalInputs`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `ETag`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `GET /api/v2/approvals/{approval_id}/inputs`；

私有同形路径为目标候选，未部署。

动作 `approval.inputs.read`；

BFF 受信身份及当前员工委托。

已验权审批人、独立发布人（只限发布输入）或获准审阅者读取不可变锁定输入；

逐项核对源对象/版本与scope披露权限，不能仅凭Approval可见或ID前缀授权。

当前ETag与getApproval同源，object_version和input_digest须一致；

决议用该ETag作为If-Match，发布执行使用原锁定输入和摘要。

**B2 原稿增量（待联签）**：控制面 §3.8 的 `WORKFLOW_REVIEW` 仅限受控文本试点。任务中心提交原实例、材料版本、完整原稿、引用、范围、资源、策略版本及草稿摘要；审批域持久锁定并按原输入计算摘要。按原审批 ID 验权返回 77A，与 77 同修订。失效待办仅供获准历史读取；首次决议复核当前申请与完整原绑定，禁止按当前草稿重建、截断或替换。申请人读权与办理权分开；调额仍走独立方案。

**移交输入增量（待联签）**：资源域锁定原审批输入或不可变引用，审批域按原 ID 读取并核验 `kind=RESOURCE_TRANSFER`、`approval_id`、`object_id=resource_id`、`object_version=governance_revision`、`input_digest`、`scope`、`old_owner_ref`、`new_owner_ref`、`reason`。摘要覆盖确切原输入及范围。当前审批人按字段权限读取，强 ETag 与详情同源。禁止用现任负责人补齐；缺失或错配不得决议，依赖不可用按既有错误处理。未联签前不开放此分支。

其他审批类型明确不支持时409001；

不可见404001，权限源故障503002，锁定输入权威不可用503003；

禁止回传凭据。

无请求体。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "kind": "PUBLICATION",
    "approval_id": "approval_id_001",
    "object_id": "binding_id_001",
    "object_version": "object_version_001",
    "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "scope": {
      "resource_id": "resource_id_001",
      "environment_ref": "test"
    },
    "resource_id": "resource_001",
    "plan": {
      "input": {
        "action": "PUBLISH",
        "resource_version_id": "resource_version_001",
        "binding_version_id": "binding_version_001",
        "evidence_refs": [
          {
            "kind": "COMMIT",
            "ref": "ref_001",
            "digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
          }
        ],
        "reason": "示例说明"
      },
      "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "expected_generation": 1,
      "resource_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "binding_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "binding_id": "binding_id_001",
      "environment_ref": "test",
      "lane_key": "lane_key_001",
      "targets": [
        {
          "target_ref": "target_ref_001",
          "connection_id": "connection_001",
          "required": true
        }
      ],
      "expires_at": "2026-12-19T12:00:00Z",
      "preview_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    }
  }
}
```

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
GET /internal/v1/approvals/approval_id_demo_001/inputs HTTP/1.1
Host: example.invalid
```

### `POST /internal/v1/approvals/{approval_id}/decisions` · decideApproval

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/approvals/{approval_id}/decisions`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |
| `If-Match` | `string` | 是 | pattern=^"[^"\r\n]+"$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `action` | Body | `APPROVE&#124;RETURN` | 是 | — |
| `object_version` | Body | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `input_digest` | Body | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |
| `reason` | Body | `string` | 是 | minLength=1；maxLength=4096 |

```json
{
  "action": "APPROVE",
  "object_version": "object_version_001",
  "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "reason": "示例说明"
}
```

**响应约定**

成功 HTTP `200`，`data: Approval`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `ETag`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `412`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/approvals/{approval_id}/decisions`；

私有同形路径为目标候选，未部署。

动作 `approval.decide`；

BFF 受信身份及当前员工委托。

具名审批人须在提交时重新核对当前办理资格，禁止自批或Agent代办；

资源审批由对应资源的有权负责人办理，首个有效批准即通过；

后续决议不能重复通过或放行；

退回按独立规则处理。

摘要必须一致。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "approval_id_001",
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

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/approvals/approval_id_demo_001/decisions HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "action": "APPROVE",
  "object_version": "object_version_001",
  "input_digest": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "reason": "示例说明"
}
```

### `POST /internal/v1/approvals/{approval_id}/withdrawals` · withdrawApproval

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/approvals/{approval_id}/withdrawals`

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `traceparent` | `string` | 否 | — |
| `Idempotency-Key` | `string` | 是 | minLength=16；maxLength=128；pattern=^[A-Za-z0-9_-]+$ |
| `If-Match` | `string` | 是 | pattern=^"[^"\r\n]+"$ |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

**Body 参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `reason` | Body | `string` | 是 | minLength=1；maxLength=4096 |

```json
{
  "reason": "示例说明"
}
```

**响应约定**

成功 HTTP `200`，`data: Approval`。

**响应 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `X-Request-ID` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Cache-Control` | 见公共约定 | 按响应条件 | 见本分册公共响应头约定。 |
| `Location` | 见公共约定 | 按响应条件 | 存在时由权威领域生成。 |

原响应头适用条件：`X-Request-ID`, `Cache-Control`, `ETag`（Location 若存在由领域生成，BFF 仅映射对应公开地址）。

错误 HTTP / code：`400`, `401`, `403`, `404`, `409`, `412`, `429`, `500`, `502`, `503`, `504`；

**行为与补充说明**

**现有公开映射：** `POST /api/v2/approvals/{approval_id}/withdrawals`；

私有同形路径为目标候选，未部署。

动作 `approval.withdraw`；

BFF 受信身份及当前员工委托。

仅未决申请且申请者或获授权人员可撤回。

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": "approval_id_001",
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

具体数字错误及处理见公共约定与公开源操作的错误示例，不改变 HTTP 状态。

**调用示例**

依据本文已列字段演示请求；身份凭据与业务 ID 均为示例值。 已定义的成功状态为 `200`；响应体见本接口定义。

```http
POST /internal/v1/approvals/approval_id_demo_001/withdrawals HTTP/1.1
Host: example.invalid
Idempotency-Key: example-request-0001
If-Match: "etag-demo-1"
Content-Type: application/json

{
  "reason": "示例说明"
}
```

## 3. 新增私有接口候选

### 3.1 `POST /internal/v1/approval-requests`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/approval-requests`
- 调用方：资源/发布/权限/计量/任务业务所有者，以及获准项目管理域（仅需求验收）。

**研发评审与验收输入（候选，复用本接口）：** 技术评审由任务中心发起，验收由项目管理发起；候选动作分别为 `requirement.review`、`requirement.acceptance`，按可信域及动作授权，不新增审批服务或决定路由。`object_ref=requirement_id`，`object_version=requirement_version_id`，`input_ref` 指向调用权威已持久化的不可变输入，`input_digest=input_ref.digest`，`policy_ref` 为当前获准规则，`expires_at` 按规则确定。评审输入锁定原 task_id、binding_id/摘要、基准及责任范围；验收输入锁定当前需求版本、标准摘要、验收提交 ID、轮次、候选 Commit/成果/测试引用及验收责任。审批服务在线核验来源及办理资格，按可信来源、对象、动作和提交 ID 去重，同键原参恢复 201 及原 Location；换键同提交不创建新待办，异参冲突。复用 GET approvals/{approval_id}、inputs、decisions、withdrawals；撤销办理资格由审批权威确认，需求域条件写推进业务状态，旧决定仅留历史。审批结果不自动派发开发或生产发布。新增动作与机器契约待联签。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Idempotency-Key` | 见原约定 | 是 | 按 §1 幂等约定。 |
| `Authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `object_ref` | Body | `id` | 是 | — |
| `object_version` | Body | `id` | 是 | — |
| `action` | Body | `short` | 是 | — |
| `input_digest` | Body | `digest` | 是 | — |
| `input_ref` | Body | `Ref` | 是 | — |
| `policy_ref` | Body | `Ref` | 是 | — |
| `expires_at` | Body | `time` | 是 | — |

**响应约定**

成功 HTTP `201`，`data: Approval`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

**行为：** 由权威服务验证来源、锁定输入及环节规则；

Location=/internal/v1/approvals/{id}。

Location 必须为本域可读原记录。

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/approval-requests
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-31
Content-Type: application/json
Idempotency-Key: demo-31

{"object_ref":"object_ref_01","object_version":"object_version_01","action":"resource.read","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"expires_at":"2027-01-01T09:02:00Z"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-31
Location: /internal/v1/approvals/approval_01

{"code":0,"message":"success","data":{"id":"approval_01","object_id":"object_ref_01","object_version":"object_version_01","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","action":"resource.read","status":"PENDING","expires_at":"2027-01-01T09:02:00Z","allowed_actions":[]}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/approval-requests
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-31
Content-Type: application/json
Idempotency-Key: demo-31

{"object_ref":"object_ref_01","object_version":"object_version_01","action":"resource.read","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","input_ref":{"id":"input_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"policy_ref":{"id":"policy_ref_01","version_id":"v1","digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},"expires_at":"2027-01-01T09:02:00Z"}

HTTP 201
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-31
Location: /internal/v1/approvals/approval_01

{"code":0,"message":"success","data":{"id":"approval_01","object_id":"object_ref_01","object_version":"object_version_01","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","action":"resource.read","status":"PENDING","expires_at":"2027-01-01T09:02:00Z","allowed_actions":[]}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.2 `POST /internal/v1/approvals/{approval_id}/consumptions`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/approvals/{approval_id}/consumptions`
- 调用方：获准业务所有者。**行为：** 原消费意图、稳定 ID、确切批准、当前权限及期限；同批准单次；不代表业务副作用成功。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Idempotency-Key` | 见原约定 | 是 | 按 §1 幂等约定。 |
| `Authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | `application/json` | 是 | 请求正文格式。 |

- 其他公共头见 §1。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | `id` | 是 | — |
| `consumption_id` | Body | `id` | 是 | — |
| `object_ref` | Body | `id` | 是 | — |
| `object_version` | Body | `id` | 是 | — |
| `action` | Body | `short` | 是 | — |
| `input_digest` | Body | `digest` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: Consumption`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/approvals/approval_id_01/consumptions
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-32
Content-Type: application/json
Idempotency-Key: demo-32

{"consumption_id":"consumption_id_01","object_ref":"object_ref_01","object_version":"object_version_01","action":"resource.read","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-32

{"code":0,"message":"success","data":{"approval_id":"approval_id_01","consumption_id":"consumption_id_01","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","consumer_ref":"consumer_ref_01","consumed_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/approvals/approval_id_01/consumptions
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-32
Content-Type: application/json
Idempotency-Key: demo-32

{"consumption_id":"consumption_id_01","object_ref":"object_ref_01","object_version":"object_version_01","action":"resource.read","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-32

{"code":0,"message":"success","data":{"approval_id":"approval_id_01","consumption_id":"consumption_id_01","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","consumer_ref":"consumer_ref_01","consumed_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 409，`{"code":409002,"message":"同键异参","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

**计量调额消费方约束：** 同一审批办理沿用稳定 `consumption_id`；

应答丢失按 §3.3 查证原消费，不换键重复消费。

审批成功消费只证明审批事实，不能证明计量配置已应用；

计量在自己的事务内裁决配置修订、即时余额及应用结果，并由计量私有查证返回结果。

不得把审批回执或查询失败转换为计量已应用或明确未应用。

稳定办理的绑定、异常恢复和回执组合见[计量 API §3.12.1](<../大树计量服务 API 接口详细设计-正式版-V1.0.md>)（M-06 业务已定，线规待会签）。

本条不增改审批字段或路由。

同一审批按可信租户、环境、领域动作和原审批唯一关联计量办理与消费标识；

变更办理人或 HTTP 键不得再次消费。

已确认消费而应用未决时，计量只查原办理并按原意图恢复；

基线变化、新建唯一键冲突或降额不满足约束时，计量持久记录未应用原因，变更条件须重新审批。

审批不代写余额，原办理快照不替代实时余额。

### 3.3 `GET /internal/v1/approvals/{approval_id}/consumptions/{consumption_id}`

**接口概要**

- 方法：`GET`
- 路径：`/internal/v1/approvals/{approval_id}/consumptions/{consumption_id}`
- 调用方：原消费领域服务。**行为：** 原消费查证，超时或不可见不推断未消费。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| — | — | — | 未在本接口单列；不据此推断可省略公共鉴权、公共 Header 或传输认证。 |

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | `id` | 是 | — |
| `consumption_id` | Path | `id` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: Consumption`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
GET /internal/v1/approvals/approval_id_01/consumptions/consumption_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-33

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-33

{"code":0,"message":"success","data":{"approval_id":"approval_id_01","consumption_id":"consumption_id_01","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","consumer_ref":"consumer_ref_01","consumed_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
GET /internal/v1/approvals/approval_id_01/consumptions/consumption_id_01
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-33

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-33

{"code":0,"message":"success","data":{"approval_id":"approval_id_01","consumption_id":"consumption_id_01","input_digest":"sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","consumer_ref":"consumer_ref_01","consumed_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

### 3.4 `POST /internal/v1/approvals/{approval_id}/eligibility-checks`

**接口概要**

- 方法：`POST`
- 路径：`/internal/v1/approvals/{approval_id}/eligibility-checks`
- 调用方：任务中心/审批调用方。**行为：** 只读 POST；原员工从身份委托取得，当前环节和组织/个人规则核验；拒绝不等于不可用。

**请求 Header**

| Header | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Authorization` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `X-Request-ID` | 见原约定 | 见原约定 | 见本接口下方原约定。 |
| `Content-Type` | 见原约定 | 见原约定 | 见本接口下方原约定。 |

- 适用约定：JSON、独立受众；只读 POST 不传幂等键。

**请求参数**

| 参数 | 位置 | 类型／格式 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| `approval_id` | Path | `id` | 是 | — |
| `action` | Body | `APPROVE&#124;RETURN` | 是 | — |

**响应约定**

成功 HTTP `200`，`data: Eligibility`（见类型，字段完整返回；集合字段无项时为 `[]`）。

**行为与补充说明**

错误按 §1 对应类别；

无权或所需权威不可确认不生成新业务事实。

**调用示例**

原接口固定报文。

```http
POST /internal/v1/approvals/approval_id_01/eligibility-checks
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-34
Content-Type: application/json

{"action":"APPROVE"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-34

{"code":0,"message":"success","data":{"approval_id":"approval_id_01","eligible":true,"policy_revision":"policy_revision_01","checked_at":"2027-01-01T09:00:00Z"}}
```

**补充示例**

**固定报文示例（虚构测试数据；不代表候选已联通）：**

```http
POST /internal/v1/approvals/approval_id_01/eligibility-checks
Authorization: Bearer <专用凭据>
X-Request-ID: req-demo-34
Content-Type: application/json

{"action":"APPROVE"}

HTTP 200
Content-Type: application/json
Cache-Control: no-store
X-Request-ID: req-demo-34

{"code":0,"message":"success","data":{"approval_id":"approval_id_01","eligible":true,"policy_revision":"policy_revision_01","checked_at":"2027-01-01T09:00:00Z"}}
```

拒绝样例：HTTP 503，`{"code":503002,"message":"授权依赖不可用","data":null}`；

未知业务写先查原回执，不能凭此错误判断副作用未发生。

## 3.5 直接送审及自动办理的审批协作候选

复用 §3.1 受理审批、§3.2 消费、§3.3 查证和 §3.4 资格核验，不新增审批决定接口。直接送审由权限域持久记录申请意图并按稳定申请引用、输入摘要及原键调用 §3.1；若受理回执丢失按原键恢复，未确认时不得从工作流另建审批。审批不可用不等于不需要审批。现行具名审批人决定、自批禁止、当前办理资格和材料锁定不变。

自动办理仅执行已批准内容，不代替审批人，也不能由 `APPROVED` 状态通知直接触发写入。通知或扫描只唤醒领域办理者，重新读取原审批及输入引用、当前资格、用途和有效期。消费主体绑定到获准领域服务身份，人工发起和自动触发均由同一权威域以同一 `consumption_id` 消费；审计分别留原申请人、审批人、实际办理主体及触发来源。审批权威须拒绝其他用途、其他消费者、已失效批准及摘要不匹配；原消费回放不重新决定或延长有效期。当前领域应用权限仍须另验。

调额原输入由计量域持久锁定以供获权审批材料读取；审批域仅掌握批准对象、版本、摘要、策略和原输入引用。原基线 `ApprovalInputs` 仅包含发布和资源授权，移交增量单独联签；调额专用读取由计量 API §3.12.2 候选定义，不直接修改共享 Schema。自动办理资格、服务身份受众及权限变更下的消费恢复仍待企业基础能力联审；不新增独立审批进程。

## 4. 领域专用规则

每次业务读写均重新校验当前权限与原对象/版本；可见性和修改资格分开，不跨域直接修改。

审批申请 201 返回 PENDING 且 Location 指向原 approval；消费必须原批准对象、版本、动作及摘要一致，并在单事务内保证仅一次成功。重复相同消费 ID 可查原回执，另一消费 ID 对已消费批准返回 409001。消费后业务所有者按原业务命令恢复，禁止重新审批掩盖未知结果。

## 5. 响应及嵌套对象定义

| 类型 | 字段（? 可省略，其他必填） |
|---|---|
| `Consumption` | `approval_id:id,consumption_id:id,input_digest:digest,consumer_ref:id,consumed_at:time` |
| `Eligibility` | `approval_id:id,eligible:bool,policy_revision:id,checked_at:time` |

### 现行公开 Schema 投影（不创造第二套字段）

#### `Approval`

审批域统一投影；按可信动作及对象类型分流，不按ID前缀。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_version` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `input_digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |
| `action` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `status` | `PENDING&#124;APPROVED&#124;RETURNED&#124;WITHDRAWN&#124;EXPIRED` | 是 | — |
| `expires_at` | `string(date-time)` | 是 | — |
| `allowed_actions` | `string[]` | 是 | maxItems=100 |

#### `ApprovalInputs`

独立只读的审批输入投影，按可信对象及动作分支。只在获准审阅完整锁定输入时返回；无权字段不得以伪造值替代；不得包含凭据、密钥、内部URL或可执行令牌。原Approval模型不变。

结构：`oneOf(PublicationApprovalInputs, ResourceAccessApprovalInputs)`。详细定义见引用模型。

```yaml
oneOf:
- $ref: '#/components/schemas/PublicationApprovalInputs'
- $ref: '#/components/schemas/ResourceAccessApprovalInputs'
description: 独立只读的审批输入投影，按可信对象及动作分支。只在获准审阅完整锁定输入时返回；无权字段不得以伪造值替代；不得包含凭据、密钥、内部URL或可执行令牌。原Approval模型不变。
```

#### `ApprovalList`

授权列表；无下一页为null，空items为[]。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `items` | `Approval[]` | 是 | maxItems=100 |
| `next_cursor` | `anyOf(string, null)` | 是 | — |

#### `Evidence`

权威来源证据引用，执行前独立读回；UI或模型自报不算证据。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `kind` | `COMMIT&#124;REVIEW&#124;TEST&#124;ACCEPTANCE&#124;ARTIFACT&#124;DEPLOYMENT&#124;INDEX` | 是 | — |
| `ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |

#### `Plan`

只读实时预览；input_digest覆盖确切输入、版本及摘要、目标、证据、环境泳道及代次；preview_digest绑定原预览、调用者范围及绝对截止。发布域共享短TTL权威记录可按preview_digest取回原预览，不形成待发布计划，也不在BFF留业务记录。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `input` | `PlanInput` | 是 | — |
| `input_digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |
| `expected_generation` | `integer` | 是 | minimum=0；maximum=9007199254740991 |
| `resource_digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |
| `binding_digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |
| `binding_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `environment_ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `lane_key` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `targets` | `Target[]` | 是 | maxItems=100 |
| `expires_at` | `string(date-time)` | 是 | — |
| `preview_digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |

#### `PlanInput`

发布输入；软件部署必须含不可变制品及当前评审、测试、验收证据；ENABLE必带当前block_id。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `action` | `PUBLISH&#124;ROLLBACK&#124;DISABLE&#124;ENABLE` | 是 | — |
| `resource_version_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `binding_version_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `artifact_ref` | `Ref` | 否 | — |
| `evidence_refs` | `Evidence[]` | 是 | maxItems=100 |
| `block_id` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `reason` | `string` | 是 | minLength=1；maxLength=4096 |

#### `PublicationApprovalInputs`

审批锁定的原发布输入，不读取当前候选替代；plan内含理由、版本及摘要、代次、目标、环境泳道、证据和原预览截止；scope由权威授权确认，input_digest须与Approval及plan一致。

工作流 `PUBLISH` 目标增量：保留发布域随同原不可变审批输入提交的 `release_target_ref`。审批域不签发、不改写引用，不用其他对象 ID 替代。按同一次审批输入读回的对象及字段权限过滤；只在审批已通过、未失效、未消费，且发布域确认该引用关联和计划当前有效、员工当前有目标发布权时，投影给控制面 §77A；依赖未知不披露。读取不消费审批，不从当前配置重建锁定输入。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `kind` | `PUBLICATION` | 是 | — |
| `approval_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_version` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `input_digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |
| `scope` | `Scope` | 是 | — |
| `resource_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `plan` | `Plan` | 是 | — |
| `release_target_ref` | `WorkflowReleaseTargetRef` | 否 | 仅工作流 `PUBLISH`；保留发布域签发原值，1–128 字符且仅 `[A-Za-z0-9_.:-]`。审批原输入须保留已签发值；授权读回按上文过滤，不符合披露条件则省略，不返回 `null`，不重新签发或改写。 |

#### `Ref`

不可变版本引用；由权威源校验，不能只按名称关联。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `version_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |

#### `ResourceAccessApprovalInputs`

授权申请的确切锁定输入，与Approval及当前审批ETag绑定；resource_version_id、tool_key仅在原申请不限定时为null，不能把null推导为通配；expires_at为申请授权截止，不是审批截止。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `kind` | `RESOURCE_ACCESS` | 是 | — |
| `approval_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `object_version` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `input_digest` | `string` | 是 | pattern=^sha256:[a-f0-9]{64}$ |
| `scope` | `Scope` | 是 | — |
| `subject_ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `subject_kind` | `EMPLOYEE&#124;ORGANIZATION` | 否 | — |
| `resource_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `resource_version_id` | `anyOf(string, null)` | 是 | — |
| `grant_action` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `tool_key` | `anyOf(string, null)` | 是 | — |
| `expires_at` | `string(date-time)` | 是 | — |
| `reason` | `string` | 是 | minLength=1；maxLength=4096 |

#### `Scope`

范围约束；缺省不得推导为通配，由权限策略拒绝或按明示范围核验。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `resource_id` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `project_ref` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `environment_ref` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `data_scope_ref` | `string` | 否 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |

#### `Target`

真实纳管目标；required决定激活时必须读回。

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `target_ref` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `connection_id` | `string` | 是 | minLength=1；maxLength=128；pattern=^[A-Za-z0-9_.:-]+$ |
| `required` | `boolean` | 是 | — |


## 6. 冻结与验收

逐操作以固定报文验证正常、缺字段、当前撤权、跨租户/环境、冲突、依赖故障与未知恢复；核验请求头、状态/Location、Schema、权限和拒绝。未完成正式动作/受众登记、源权威接线、数据库事务、独立 OpenAPI 机器校验及真实联调前禁止启用。本服务 `GET /internal/v1/diagnostic-links` 仅查自身获准事实，复用公共约定；不形成新的综合诊断代理。
