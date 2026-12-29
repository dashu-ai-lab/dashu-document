# 03 - Higress 部署与使用手册

> 企业模型及 MCP 统一网关 · 一期首选　|　参考版本 v2.2.8　|　2026-12-18
> 本手册描述官方部署方式及企业接入范式，未经企业环境压测和联调。

## 1. 系统架构图

```mermaid
flowchart TB
  subgraph C[配置与控制面]
    M[资源管理发布模块]
    N[Nacos 与服务发现]
    P[在线权威：Identity／任务中心／计量]
    CT[Higress Controller]
    M --> CT
    N --> CT
  end
  subgraph F[调用入口]
    H[Harness]
    D[大树工作流引擎]
  end
  subgraph G[Higress Gateway 数据面]
    E[Envoy 流量处理]
    W[入口过滤与插件（不含业务裁决）]
    A[模型路由与限流]
    B[MCP 协议与工具路由（仅受管例外）]
    E --> W
    W --> A
    W --> B
  end
  CT -. 配置下发 .-> E
  P -. 在线裁决：私有 HTTPS／mTLS .-> K
  H --> E
  D --> E
  A --> K[Go 出站组件（§3.5 联评候选）]
  K --> L[模型推理服务]
  B --> T[受管远程 MCP Server]
  W --> O[指标与审计]
```

Higress 基于 Istio/Envoy。Controller 处理路由与配置，数据面执行转发、插件、协议和治理。

**设计侧归属与状态注记（higress，非部署批准）：** `Governance 发布适配器` 是历史术语，现行受控配置下发与回读归[资源管理发布模块](<../01-现行技术方案/大树资源管理服务技术方案-正式版-V1.0.md>)，历史 Governance 技术方案/API 只作迁移追溯。在线身份、任务与额度裁决并不由 Wasm 插件承担：Identity／任务中心／计量经私有 HTTPS 与 Go 适配器提供在线事实，Higress 只做入口过滤、路由、限流与证书校验（[总体方案 V3.5](<../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>) §5.1、[模型网关专项](<../01-现行技术方案/企业复用与网关扩展/大树模型网关适配服务技术方案 V1.0（评审稿）.md>) §1.1）。`Go 出站组件` 是同 Pod 伴随容器的 §3.5 待联评候选，默认关闭，不计入 12 核心部署单元、不登记独立域名、不构成第二员工网关。图中 MCP 路由只适用于明确要求任务委托的受管远程 MCP；普通业务 MCP 按总体方案 §5.4 直调批准端点，源系统作对象级最终裁决。

## 2. 核心功能

| 能力 | 实际应用 | 企业注意 |
|---|---|---|
| API Gateway | TLS、域名路由、服务发现、流控 | 管理端不对员工开放 |
| AI Gateway | 统一模型协议、路由、上游凭证、重试/Fallback | 模型能力不等价，流式开始后不透明切换 |
| MCP 网关 | 接入原生 MCP、支持 API 向 MCP 适配 | tools/list 与 tools/call 分开授权 |
| Wasm 插件 | JWT/Key Auth、限流、AI Proxy、日志 | 版本兼容、执行顺序及失败行为必须测试 |
| 可观测 | 访问日志、指标、追踪、Token 统计 | 企业账本统一预占与结算，不重复扣费 |

**设计侧适用标注（higress，非能力变更）：** 上表为官方通用能力与协议验证样例；`AI Gateway` 的重试/Fallback、`Wasm 插件` 的 JWT/Key Auth 与 AI Proxy、`MCP 网关` 的 API 转 MCP 不是企业受管路由默认启用项。受管入口以本文 §6 与[模型网关专项 §3.5.4](<../01-现行技术方案/企业复用与网关扩展/大树模型网关适配服务技术方案 V1.0（评审稿）.md>) 为唯一线规：不得启用直转厂商的 `ai-proxy`、镜像、重写、备用厂商路由或自动重试；在线裁决归 Identity／任务中心／计量；私有 `/internal/v1` 三字段信封与六位错误码、数据面锁版原生协议按[网关 API 分册](<../03-接口与协议/02-服务 API 分册/企业复用与网关扩展/大树模型网关适配服务 API 接口详细设计 V1.0（评审稿）.md>) §1/§5 分层。

### 2.1 核心功能界面（官方截图）

> 下面均为官方项目文档或产品页面公开的真实界面/产品演示原图，不是企业部署实测截图。保留原图像素尺寸，菜单名称及布局以实际安装版本为准。每张图下列出使用场景和来源。

#### 图 2-1 · 模型供应商管理

![模型供应商管理](配图/jjltZxx22liU9cFtECrjkx.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/jjltZxx22liU9cFtECrjkx.jpg -->

管理员在模型供应商（LLM Provider）页面配置供应商、接入参数及服务端凭据。实际员工只应访问企业网关，不获得上游模型主密钥。

来源：[官方资料](https://higress.cn/en/docs/ai/quick-start)。

#### 图 2-2 · 模型路由配置

![模型路由配置](配图/w9KvCoe4UMUinNEGLdccr2.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/w9KvCoe4UMUinNEGLdccr2.jpg -->

通过 AI Route Config（AI 路由配置）管理模型请求的转发关系和相关策略；企业授权和预算限制需要在实际调用链验证。

来源：[官方资料](https://higress.cn/en/docs/ai/quick-start)。

#### 图 2-3 · AI 用量看板

![AI 用量看板](配图/cYBF4BZ5KRHZ1mDEo89Hmx.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/cYBF4BZ5KRHZ1mDEo89Hmx.jpg -->

看板显示每秒词元数、模型输入和输出词元、供应商与模型用量。截图显示官方示例 v2.0.2；新版本的布局和插件可能变化。

来源：[官方资料](https://higress.cn/en/docs/ai/quick-start)。

## 3. 部署准备与环境

PoC 推荐官方 all-in-one Docker；生产推荐 Kubernetes/Helm，明确 Controller、Gateway 副本、资源、LB、TLS、IngressClass、命名空间、Redis 等可选依赖、镜像与 Wasm 镜像来源。独立部署或复用企业获准的 Higress 实例，不依赖市场组件。

## 4. 安装部署实操

### 4.1 Docker 快速体验

```bash
docker volume create higress-poc-data
docker run -d --name higress-poc \
  -v higress-poc-data:/data \
  -p 127.0.0.1:8001:8001 \
  -p 127.0.0.1:8080:8080 \
  -p 127.0.0.1:8443:8443 \
  higress-registry.cn-hangzhou.cr.aliyuncs.com/higress/all-in-one:2.2.8

docker logs --tail=100 higress-poc
```

本示例只演示步骤，不在部署时现场选版本。按[总体方案 V3.5 §11.3](<../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>) 冻结基线与部署仓库核对 `v2.2.8` 发行路径、镜像 `标签@sha256:摘要`、目标平台及制品/校验记录；`latest`、浮动大版本、未核验 tag 或仅凭标签重拉一律禁止，缺失摘要或兼容证据时阻止正式环境部署。控制台通常为 8001，网关 HTTP 8080、HTTPS 8443（仅对应此 PoC 编排）；本机已核准编排使用回环 `28001/28082/28443`，见[本地部署手册 §75](<../deployment/本地部署手册.md>)，两套端口不能混读。访问 `http://127.0.0.1:8001` 初始化管理员。Docker 方案不作为未经验证的生产 HA 方案。

### 4.2 Kubernetes / Helm

```bash
helm repo add higress.io https://higress.io/helm-charts
helm repo update
helm search repo higress.io/higress --versions
```

`helm search` 只用于核对发行信息，不用于现场选版本。按 §11.3 冻结基线／部署仓库取已登记的 Chart 版本（Chart 与应用版本不一定相同）与评审过的 `values.yaml` 基线，赋给 `HIGRESS_CHART_VERSION`；确认目标架构、镜像摘要、证书与初始化证据后再执行：

```bash
helm upgrade --install higress higress.io/higress \
  --version "$HIGRESS_CHART_VERSION" \
  -n higress-system --create-namespace -f values.yaml
kubectl -n higress-system get pods,svc
helm -n higress-system status higress
```

通过实际 Service 配置管理控制台和接入域名。设置资源、探针、反亲和、网关副本与弹性扩缩容；按 Chart 支持项核对持久状态、监控、Redis 和镜像仓库。多网关使用隔离的 IngressClass/监听范围。变更前备份配置并测试回滚。

## 5. 使用手册：统一接入模型及 MCP

### 5.1 添加模型路由

1. 控制台接入批准的模型供应商或内部 OpenAI 兼容服务，配置上游地址、模型名与服务端凭证。
2. 创建推理路由，配置域名/路径；按需启用 `ai-proxy`、身份校验和 Token 限流插件仅属于官方通用能力与协议验证路径，不得与企业受管入口并存（§6、模型网关专项 §3.5.4）。
3. 由资源管理服务的发布模块按权限下发获批模型路由并回读实际配置（原「Governance 发布域」为历史术语）；企业控制面只返回有权使用的逻辑模型 ID。
4. 用实验凭证请求网关；下例为锁版 Higress 的 OpenAI 兼容协议验证入口，不是所有部署默认地址，也不代表企业受管路由已开放。

```bash
curl --fail-with-body "$AI_GATEWAY/v1/chat/completions" \
  -H "Authorization: Bearer $TEST_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"model":"enterprise-test-model","messages":[{"role":"user","content":"仅回复 OK"}],"max_tokens":16}'
```

确认实际路由目标、usage、追踪及授权结果；测试非法模型 ID、过期 Token、额度不足、流式中断和上游失败。**协议双门禁（设计侧）：** 上述非流式/SSE 合成上游联调只证明锁定 `v2.2.8` 的官方协议兼容；DSH/受管模型调用放行按[总体方案 §5.2.1](<../01-现行技术方案/大树总体技术方案-正式版-V3.5.md>) 首选 Higress 原生 Messages 及流式事件，现有 `/v1/chat/completions` 不能靠改路径兼容，若仅支持 Chat Completions 须先在网关侧完成并验收协议适配（工具调用与结果、多轮上下文、停止原因、错误、流式事件及用量），本机宿主代理不做隐式转换。非流式试点不代表 DSH 流式链路通过，[接口评审状态清单](<../03-接口与协议/04-索引与台账/接口评审状态清单.md>) §38 的「模型网关 SSE 放行待签认」不因本手册改判。**本地送审口径（D2=A、D3=A，非责任域签认）：** 以「Higress 受管路由原生支持 Messages 协议及流式事件」为目标 backend 唯一启用条件，按 `SSE-04` 启动六项协议覆盖取证；非流式 `model-gateway-adapter` 仅作隔离试点、不进入 P0-BG 放行。六项覆盖、`BG-S04`/`BG-S09`/`BG-S28`、实际 TLS/SSE 兼容性与实例来源绑定、逐 backend 开关登记，以及取消/撤权/失租前停止新出站、坏帧/重复 RESULT/EOF 无 RESULT 不确认本地终态等判据一条不降；未通过项对应 backend 不开放。`SSE-04` 仍为 `GATE_PENDING`，流式 backend 与 `REL-05` 不放行。

### 5.2 接入 MCP

**适用前提（设计侧）：** 本节只适用于明确要求任务委托的受管远程 MCP。普通业务 MCP 按总体方案 §3.1/§3.4.1/§5.4 由 Harness MCP 客户端核验已批准连接使用权后直调源服务，源系统作对象级最终裁决，不强制接入 Higress、不套用模型准入协议；固定端点不强制注册 Nacos，§11.3 亦不为固定 MCP 端点强制安装 Nacos。企业纳管 MCP 的登记、导入、发布、停用、删除与授权只经企业控制面，Higress/Nacos 管理界面不对人员开放纳管直写；`tools/list` 与 `tools/call` 分开授权，拒绝后不得切换普通连接绕过。

| 步骤 | 操作与检查 |
|---|---|
| 1 | 按需在 Nacos 注册已批准的 MCP Server，核对版本及协议；固定端点可直接接入，不为上架强制注册 |
| 2 | Higress 配置服务来源/路由，选择原生 MCP 代理或经审核 API 转 MCP |
| 3 | 配置 HTTPS、合法受众身份、MCP 工具调用策略和审计 |
| 4 | 用支持对应传输的 MCP 客户端进行 initialize、tools/list、只读 tools/call |
| 5 | 对授权与未授权员工分别测试；检查跨组织对象访问被源业务拒绝 |

Streamable HTTP 和 SSE 的连接方式不同，不能把简单 HTTP 200 当 MCP 握手成功。使用官方 MCP Inspector 或受控客户端验证实际协议流程。

## 6. 企业权限、额度与双端接入

- Harness Provider、本地受管代理、大树工作流可信节点统一访问网关；禁止直接持有模型供应商主密钥或绕过数据面。
- 发现按权限过滤，实际调用重新判定主体、资源、动作、任务及范围。Higress 原生插件不满足则开发审计过的企业策略插件/外部授权适配。
- 调用前原子预算预占、结束按真实 usage 结算、失败与缺失用量对账；Token 限流不等于总额度。
- 不原样转发上游 Token；为目标服务使用受众限定凭据。权限服务不可用时，高敏调用拒绝。
- **接入方式与状态：** 本节的原版直转用于协议验证。P0-BG 受管候选另见[模型网关专项 §3.5](<../01-现行技术方案/企业复用与网关扩展/大树模型网关适配服务技术方案 V1.0（评审稿）.md>)，推荐路由转至同实例私有 Go 出站程序，非必选 Wasm 插件。两条路径不能在同一受管入口并存。部署评审与实测未通过前不得开放受管路由。
- 单模型非流式候选出站组件：`../../dashu-ai-services/execution/model-gateway-adapter`。现阶段只有 Go 组件、独立 PostgreSQL 日志迁移及测试，不是可安装的 Higress 插件、没有监听端口，不能直接加入正式路由。现已接入真实 PostgreSQL 执行上限发布、续期、撤销及调用门禁，但尚须确定数据面排他的调用方式，接通真实 `RuntimeInspector`（含锁版分词及实际能力检查）、`Authority`、`CredentialSource`；阻断任何绕过该路径的直接供应商访问。
- 网关自有主库依次由管理员建立专用不可登录所有者并应用 `schema/001_dispatch_intents.sql`（相对于上述组件目录）；运行登录身份只获 `gateway_dispatch` schema `USAGE`，及 `prepare_intent(text,text,text,text,text,text)`、`mark_send_intent(text,text,text,text,text,text,text,timestamptz)`、`intent_state(text,text,text)` 三个函数 `EXECUTE`。管理员在 `gateway_dispatch.scopes` 配置允许的精确租户、环境、登录角色；禁止角色继承、底层表直接权限、创建 schema 对象或超级用户身份。
- 执行上限发布使用另一运行权威主库，按 Governance `schema/008_execution_bounds.sql`、`schema/009_execution_bounds_publication.sql` 迁移；管理员预置 `publication_heads` 中精确范围与专用发布登录身份，仅授予 `execution_caps` schema `USAGE` 与 `publication_state(text,text,text,text)`、`publish_bounds(text,text,text,text,bigint,timestamptz,jsonb)`、`revoke_bounds(text,text,text,text)` 的 `EXECUTE`，禁止两张表直接权限及角色继承。`NewPostgresBoundsPublisher` 检查运行角色和 WAL 持久化；`NewCapability` + `Run` 每 30 秒重新观察并续期，停止即本地失效和权威撤销。生产 `NewGateway` 必传同一受管路由的能力实例；不能仅按服务进程健康或静态配置将路由开放。真实运行观察、分词、计量和排他路径未全部接通前保持不发布。跨仓隔离集成测试可通过 `GATEWAY_TEST_BOUNDS_SCHEMA_DIR` 指定真实 Governance 迁移目录。
- 网关数据库 `fsync`、`full_page_writes` 必须启用，日志表必须持久化，准备和标记事务强制 `synchronous_commit=on`。生产主备还需验证同步复制、旧主隔离及发送意图不丢失；不允许从无法证明完整性的备份恢复后直接重开出站。独立 PostgreSQL 19.0 组件测试不等同目标 PostgreSQL 17.5、高可用或实际 Higress/供应商验收。

**设计侧口径注记（higress，非部署批准）：**

- **受管路由禁止项：** 官方 `ai-proxy` 直转厂商、自动重试/Fallback、镜像、重写与备用厂商路由不得在该路由启用；按模型网关专项 §3.5.3/§3.5.4 显式禁用重试、过滤客户端重试控制头并做故障注入，Envoy 默认排除 POST 重试不等于已关闭全部重试。唯一物理出站由 Go 组件（§3.5 联评候选）持有；`McpBridge` 只是 Higress 上游配置资源，不表示模型调用走 MCP 协议。
- **对账与错误分层：** 未知写与结果按原 `invocation_id`（必要时对应原操作 ID）查证，不重发、不换键；`X-Send-Grant: granted` 只认当前原直连响应。私有 `/internal/v1` 动作沿用三字段信封、六位错误码与公共响应头，数据面 `/v1/models`、`/v1/chat/completions`、`/mcp` 保持锁版原生协议，不互相套用；不新造错误号或状态枚举。
- **部署候选与证据等级：** 「同 Pod Go 伴随容器」是模型网关专项 §3.5 的待联评候选，默认关闭、不注册 `18443/18444`、不建跨副本 Service；总体方案 §5.2.1 取消的是 Harness 沙箱内转接 sidecar，作用域不同。PostgreSQL 15（隔离双实例试点）、19.0（组件测试）、17.5（目标版本）与总体方案 §11 的 `15+` 选型下限分属不同证据等级，组件测试与合成上游不替代目标高可用、同步复制或真实供应商验收；镜像/Chart 按 §11.3 冻结基线引用。**本地送审口径（D5=A、D5b=A，非责任域签认）：** `deployment/test_higress_model_route.py` 已核准的 `all-in-one@sha256:50713e…` 采纳为 PoC／本机隔离试点唯一引用口径（Mac ARM64 本机、合成上游、非生产）；§4.1 的 `all-in-one:2.2.8` 示例只演示步骤、不据此改写，该 `@sha256` 为无标签形式、不满足 §11.3 的 `标签@sha256:摘要`，不得外推为生产可复现部署基线。生产侧 `标签@sha256:摘要`、目标平台、Chart 版本、`values.yaml` 基线及校验/签名/许可证记录由运维／部署仓库按 §11.3 另行登记，本节只引用。四档证据等级固定为 15 隔离双实例试点／19.0 组件测试／17.5 目标版本／`15+` 选型下限；目标 17.5 的 `fsync`/`full_page_writes`/`synchronous_commit`、同步复制、旧主隔离与完整备份恢复仍列 `HG-G4` 独立待验用例，组件测试、夹具与合成上游不替代 `REL-05` 或上线门禁。`HG-G4` 仍为 `GATE_PENDING`，缺失摘要/目标平台/Chart 基线仍阻止正式环境部署，不升级版本、不静默换镜像、不改部署或数据库。
- **阶段边界：** 设计侧口径收敛、§3.5 联评签认、契约冻结与 `REL-05` 真实联验分开；评审稿与静态校验不等于责任域联签、路由启用、验收通过或生产放行。

## 7. 运维与故障处理

| 现象 | 排查路径 |
|---|---|
| 404 | 请求 Host、路径、路由匹配与 IngressClass |
| 401/403 | 凭据、受众、策略、插件顺序；不能通过关闭鉴权解决 |
| 502/503 | Nacos 实例、健康检查、DNS、TLS、上游连通 |
| 流式断开 | 超时、代理缓冲、连接限制、上游状态 |
| 计量异常 | usage 缺失、回退/重试（受管路由重试/Fallback 为禁止项，此处只作排查）、插件顺序、账本对账 |

观察网关延迟、错误率、连接数、流式中断、Token 用量、插件错误和控制面配置同步。业务写动作不盲目重试；带原 `invocation_id`（必要时对应原操作 ID）对账，不混用泛化 `operation_id`。本表只作运维排查路径：私有动作的逐状态错误码按网关 API 分册 §1，数据面错误沿用锁版原生协议。

## 8. 验收与官方资料

- [ ] 同一员工从 Harness 和大树工作流引擎 获取同一授权；直连上游受阻。
- [ ] 模型与工具的未授权、撤权、跨组织、预算超限均正确拒绝。
- [ ] 流式、协议转换、故障切换和插件升级有实测结果；追踪及账本可对账。
- [ ] 生产 Helm 部署、TLS、网络隔离、HA 和配置恢复通过。

本节清单保持未勾选。流式与协议转换证据按总体方案 §5.2.1 的 Messages 放行条件与接口评审状态清单 §38 单独签认；故障切换项只指官方部署能力排查，不构成受管路由启用备用厂商路由的依据。受管路由放行仍以[P0-BG/REL-05 验收方案](<../06-补充资料/01-专项与评审/大树P0-BG跨服务交接与故障恢复验收方案 V1.0（评审稿）.md>)与[全产品验收清单](<../06-补充资料/01-专项与评审/大树全产品测试验收清单 V1.0.md>) 的 `REL-05`/`BG-*` 真实证据为准，静态核验不勾选任何验收 Case。

官方：[项目](https://github.com/higress-group/higress) ｜ [版本](https://github.com/higress-group/higress/tags) ｜ [架构介绍](https://higress.ai/docs/latest/overview/what-is-higress/) ｜ [Docker](https://higress.ai/docs/latest/ops/deploy-by-docker/) ｜ [Helm](https://higress.ai/docs/latest/ops/deploy-by-helm/)
