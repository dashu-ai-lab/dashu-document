# 01 - HiMarket 历史选型及独立产品操作记录

> **历史资料，已退出大树目标架构（2026-12-23）。** 以下原部署说明、市场产品映射与操作流程仅保留独立产品调研证据，不是大树当前部署/联调/验收指引。现行资源治理归 Governance，大树客户端消费统一目录；Nacos AI Registry、Higress 及私有制品库独立部署或复用。不得依照本文安装市场组件作为大树前置。

> 企业 AI 资源市场 · 一期首选组件　|　参考版本 v0.8.3　|　2026-12-18
> 本手册面向平台架构师、资源运营人员和开发者。命令为官方部署路径及企业建议，尚未在公司环境联调。

## 1. 系统架构图

```mermaid
flowchart TB
  subgraph U[使用入口]
    A[管理员后台]
    P[员工与开发者门户]
  end
  subgraph C[HiMarket 控制面]
    S[平台后端服务]
    D[产品目录与版本]
    E[订阅审批与凭证]
    M[用量与运营分析]
    S --- D
    S --- E
    S --- M
  end
  subgraph B[基础组件]
    G[Higress AI 网关]
    N[Nacos 注册与发现]
    DB[MySQL 与 Redis]
  end
  A --> S
  P --> S
  S --> G
  S --> N
  S --> DB
  subgraph R[实际 AI 能力]
    L[模型服务]
    T[MCP 服务]
    K[Skill 与 Agent]
  end
  G --> L
  G --> T
  N --- K
```

读图：HiMarket 是管理与消费入口，不应作为每次推理的转发代理。Higress 是实际调用数据面；Nacos 管理注册信息；MySQL 等存储平台业务状态。Skill 内容与可执行制品应按实际版本的存储和发布机制对接私有仓库。

## 2. 核心功能与项目定位

| 功能 | 使用价值 | 企业边界 |
|---|---|---|
| AI 资源市场 | 模型、MCP（模型上下文协议）工具、智能体（Agent）、技能（Skill）、工作节点（Worker）等统一产品展示 | 资源包含可见性、调用、安装等不同授权 |
| 产品生命周期 | 登记、版本、发布、退役、灰度 | 生产固定版本与摘要；依赖需审查 |
| 开发者门户 | 浏览资源、申请订阅、读取接入说明 | 对接企业统一单点登录（SSO，即使用公司账号登录）和组织权限体系，按员工、团队及部门权限展示、申请和授权使用资源 |
| 审批及凭证 | 注册、订阅、自动或人工审批 | 订阅不替代企业逐次权限校验 |
| 观测与计量 | 调用统计、词元（Token，模型处理文本的计量单位）、异常分析 | 不等同于企业原子预算账本；观测后端依版本核查 |

在[主技术方案 V3.0](https://www.workbuddy.cn/space/d/Av3YnRles3185y5kfHHL6m)中，HiMarket 是首选市场底座，HiChat、HiCoding 等体验功能不作为一期新增员工入口。

### 2.1 核心功能界面（官方截图）

> 下面均为官方项目文档或产品页面公开的真实界面/产品演示原图，不是企业部署实测截图。保留原图像素尺寸，菜单名称及布局以实际安装版本为准。每张图下列出使用场景和来源。

#### 图 2-1 · 管理后台：产品配置与生命周期

![管理后台：产品配置与生命周期](配图/osAOa6o0tOAjyE5gpvGYGg.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/osAOa6o0tOAjyE5gpvGYGg.jpg -->

左侧是管理员功能入口，主体区域展示产品相关信息及配置。管理员在这里整合网关资源、管理产品和发布范围；员工不直接操作底层注册中心。

来源：[官方资料](https://github.com/higress-group/himarket/blob/a9af40c6/README.md)。

#### 图 2-2 · 开发者门户：MCP 产品详情

![开发者门户：MCP 产品详情](配图/8mherUi6AWEnZKbGlvlGrX.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/8mherUi6AWEnZKbGlvlGrX.jpg -->

员工从市场进入产品详情，可以了解服务用途、查看服务介绍及接入示例。资源申请、审批和真实调用权限在企业接入时仍需按身份核验。

来源：[官方资料](https://higress.cn/docs/himarket/himarket-introduction/)。

#### 图 2-3 · 运营分析：资源调用与计量

![运营分析：资源调用与计量](配图/45lsIUDtvR5aN1SO2A9PPK.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/45lsIUDtvR5aN1SO2A9PPK.jpg -->

管理人员查看调用趋势、用量及相关维度统计；这是运营观察入口，并不等同于具有事务一致性的个人或团队预算账本。

来源：[官方资料](https://higress.cn/docs/himarket/himarket-introduction/)。

## 3. 部署准备与拓扑

| 环境 | 推荐 | 注意事项 |
|---|---|---|
| 概念验证（PoC） | Docker Compose 全栈 | 单独隔离测试，不与正式网关抢端口 |
| 生产 | 官方 Helm 安装路径 | 复用经过兼容验证的 Nacos、Higress、数据库等；不重复建设 |
| 二次开发 | JDK 17、Node.js 18+、Maven 3.6+、MySQL 8+ | 以锁定版本 README 和构建文件为准 |

准备 Linux 主机、Docker/Compose 或 Kubernetes/Helm、可信镜像源、域名解析（DNS）、传输层安全协议（TLS）、数据库及备份、企业身份认证协议（OIDC，OpenID Connect）客户端。CPU/内存按组件实际用量压测；不要把测试容量当生产服务等级协议（SLA）。

## 4. 安装部署实操

**4.1 和 4.2 是两种独立的部署方式，二选一，不是连续执行的步骤。**

| 部署方式 | 实际部署目标 | 适用场景 |
|---|---|---|
| 4.1 Docker Compose（多容器编排） | 当前 Docker 客户端所连接的 Docker 引擎，通常为执行命令的单台主机 | 本地体验、概念验证 |
| 4.2 Kubernetes（K8s，容器编排集群）+ Helm（应用部署工具） | 当前 Kubernetes 配置所连接的目标集群 | 企业生产环境，推荐 |

### 4.1 Docker Compose 快速部署（不需要 K8s）

**第一步：确认部署目标及环境。** 在准备部署的机器上运行，确认 Docker 连接的是预期的测试主机。

```bash
docker context show       # 查看当前 Docker 连接目标，仅查询，不部署
docker info               # 检查 Docker 引擎是否可用，仅查询
docker compose version    # 检查多容器编排工具版本，仅查询
```

**第二步：下载安装。** 安装脚本拉取已构建的容器镜像，在目标 Docker 引擎中创建并启动服务容器，不会部署到 Kubernetes。

```bash
git clone --branch v0.8.3 --depth 1 https://github.com/higress-group/himarket.git  # 下载指定版本的项目源码及安装脚本
cd himarket/deploy/docker  # 进入 Docker Compose 部署目录，不启动服务
./install.sh              # 执行交互式安装，配置依赖、拉取镜像并启动容器
```

按安装引导核对部署组件、端口、镜像版本及管理员初始化方式，使用随机凭据。全栈模式通常包含 HiMarket 后端、管理后台、开发者门户、Nacos、Higress、MySQL、Redis 等；依赖复用及可选组件以锁定版本的安装引导为准。

**第三步：检查部署结果（以下均为只读检查，不重复安装）。**

```bash
docker compose ps                  # 查看各服务容器的运行状态、健康状态和端口映射
docker compose logs --tail=100     # 查看各服务最近 100 行日志，检查启动或运行错误
```

必须在实际 Compose 项目目录运行检查命令；若安装脚本使用非默认 Compose 文件或项目名，需按安装输出追加相同的 `-f`（指定配置文件）或 `-p`（指定项目名）参数。`ps` 检查状态，`logs` 检查日志，两者作用不同。

**第四步：访问页面。** 官方部署文档示例中，管理后台使用 5175 端口、开发者门户使用 5173 端口；实际地址与端口以本次安装输出为准。若部署在远程主机，使用其批准的内网地址或受控端口转发，而非本机 localhost。自动化部署先审阅 `.env.example` 与非交互选项，不把密码提交 Git。

### 4.2 Kubernetes + Helm 部署（企业生产推荐）

**第一步：确认目标集群（只读检查）。** 在具备授权访问的运维终端执行。不需要先完成 4.1。

```bash
kubectl config current-context  # 查看当前连接的 Kubernetes 集群上下文，避免部署错环境
kubectl cluster-info            # 检查目标集群连接信息
helm version                    # 检查 Helm 部署工具版本
```

**第二步：下载安装。** 如果已经下载了同一版本源码，从其根目录进入 `deploy/helm` 即可，无需重复下载。

```bash
git clone --branch v0.8.3 --depth 1 https://github.com/higress-group/himarket.git  # 尚未下载源码时执行
cd himarket/deploy/helm  # 进入 Kubernetes/Helm 部署目录
./install.sh            # 使用 Helm 和 kubectl 向当前目标集群安装服务，由集群调度并启动容器组（Pod）
```

安装前核对命名空间、镜像版本、入口路由（Ingress）、传输层安全协议（TLS）、持久卷、外置数据库和网关地址。集群可能需要调整存储类和负载均衡方式；以实际安装配置为准。

**第三步：检查部署结果（只读检查，不会再次部署）。**

```bash
helm list -A               # 列出当前集群所有命名空间的 Helm 发布记录，核对安装结果
kubectl get pods,svc -A    # 查看各命名空间的容器组和服务，检查运行状态及访问入口
```

生产排查时优先使用 `-n` 指定实际安装命名空间，避免读取无关业务资源。限制管理端到公司管理网络。完整栈由 HiMarket 编排时，不再按另两份手册重复安装同一个 Higress/Nacos 实例。

## 5. 使用手册：发布一个只读 MCP 产品

| 步骤 | 角色 | 操作与预期 |
|---|---|---|
| 1 | 平台管理员 | 初始化管理员，配置企业 OIDC，验证员工稳定标识映射 |
| 2 | 网关管理员 | 在实例管理接入已批准的 Higress；按锁定版能力关联 Nacos |
| 3 | 市场管理员 | 创建内部开发者门户（Portal），配置名称、访问范围、审批方式 |
| 4 | 资源负责人 | 在企业资源工作台登记 MCP 产品候选版本（拟建）；原生 HiMarket 产品创建由管理员或受控发布服务执行。从注册中心/网关选择服务并确认协议地址、工具结构定义（Schema） |
| 5 | 资源负责人 | 填写用途、示例、风险、支持联系人、版本，提交审核；批准后由受控发布服务关联网关路由并发布 |
| 6 | 员工 | 登录门户，浏览已授权产品、发起订阅，查看接入指引 |
| 7 | 平台管理员 | 在审批入口批准指定范围，在测试客户端发起 tools/list 与 tools/call，检查网关审计 |
| 8 | 平台管理员 | 撤销订阅并同步企业授权，验证旧凭据不再允许新的敏感调用 |

### Skill 和模型发布

模型：先在 Higress 接入上游模型，再在市场发布模型产品，填写能力、价格版本和数据边界。Skill：审核 SKILL.md、脚本、依赖及摘要，上传或引用版本并发布。部分版本发布 AIRegistry Skill 会设 PUBLIC 可见性；必须验证 Nacos 网络隔离与企业目录过滤，禁止因此暴露企业私有内容。

## 6. 企业接入与权限

- 公司身份提供方（IdP）是身份权威；单点登录（SSO）通过 OIDC 等协议确认员工身份，个人/部门/团队的调用和安装授权由统一控制面裁决。
- 本机 DeepSeek Harness 通过接入适配访问受管运行资源目录和内容接口；大树工作流可信节点走受管任务委托。市场凭证不进入 Prompt。
- 网关调用按资源、人员、应用、任务、版本记账；企业预算预占与结算独立实现。禁用市场产品同时关闭网关调用，不仅隐藏 UI。
- 针对缺失的插件产品类型采用扩展目录及制品引用，不复制 npm 仓库。

### 6.1 用户、消费者和订阅与企业办公平台统一接入

| HiMarket 概念 | 中文含义及企业映射 |
|---|---|
| Developer（开发者） | 门户登录用户，与公司员工 ID 建立关联；不同门户可能存在独立记录 |
| Consumer（消费者） | 调用 AI 产品的凭证主体；一个开发者可有多个消费者（例如开发、测试），不是员工人数 |
| Subscription（订阅） | 消费者被授予特定产品的访问关系；不能替代企业网关逐次鉴权 |

```mermaid
flowchart TB
  A[企业微信 / 飞书 / 钉钉 / 微信授权绑定]
  B[统一身份与企业办公适配层]
  C[企业员工与组织目录]
  D[HiMarket 开发者账户]
  E[消费者及产品订阅]
  F[企业网关授权与审计]
  A --> B
  B --> C
  C --> D
  D --> E
  E --> F
  C --- F
```

**实施步骤：** 先复用公司单点登录（SSO）与组织目录，统一适配办公平台账号绑定和通讯录同步；在 HiMarket 门户的安全配置接入企业身份认证协议（OIDC）提供方，以实际版本支持的身份声明建立员工映射，验证首次登录创建/关联开发者账户。HiMarket 原生订阅审批可以复用，审批通知及事件回调由企业办公适配层统一处理；真实授权和撤权由企业控制面裁决。Harness、大树工作流引擎同样复用此身份来源，不单独实现各厂商登录或通知接口。

HiMarket 开源版本未核实存在上述四个平台的专用原生连接器；组织同步、离职撤权、消息/审批以及群协作须通过企业现有能力或新增适配实现。微信个人版不作为组织目录来源。不同平台的建群、@、消息权限单独验证，不承诺同等功能。具体方案见[主技术方案第 4.1 节](https://www.workbuddy.cn/space/d/Av3YnRles3185y5kfHHL6m)。

### 6.2 员工自助发布与资源负责人授权（一期企业扩展）

**原生能力限制：** HiMarket v0.8.3 普通开发者只能浏览、订阅及管理调用凭证；`@AdminAuth`（管理员权限）保护产品创建、修改、发布、下架以及 Skill 上传与版本管理。资源负责人是企业拟建的资源级角色，而非原生 Developer 的权限。员工可以同时成为个人或团队资源的开发者及负责人，但不应获得平台全局管理员权限。

在企业门户新增「我的资源」「团队资源」入口，统一管理个人/团队归属、负责人、贡献者、审核人、资源开放范围及版本。员工提交候选产品；企业授权服务按具体资源和动作校验；审核批准后由隔离的受控发布服务调用 HiMarket 管理接口，记录实际操作人、产品 ID、目标版本、摘要与审批记录。原生后台仅授权必要运维人员访问，凭据不下发员工。团队负责人移交、离职撤权、下架和发布失败对账统一纳管。此项是一期必建缺口，不是已上线功能。

参考：[主方案第 3.4 节](https://www.workbuddy.cn/space/d/Av3YnRles3185y5kfHHL6m)、[HiMarket v0.8.3 使用手册](https://github.com/higress-group/himarket/blob/v0.8.3/USER_GUIDE_zh.md)、[产品管理源码](https://github.com/higress-group/himarket/blob/v0.8.3/himarket-server/src/main/java/com/alibaba/himarket/controller/ProductController.java)。

## 7. 运维与故障定位

| 现象 | 优先排查 |
|---|---|
| 门户正常但调用失败 | 产品关联路由、网关认证、MCP 协议及上游连通性 |
| OIDC 无法登录 | 回调地址（redirect URI）、签发方（issuer）、身份声明（claim）映射、时钟、TLS |
| 员工看见未授权产品 | 门户/目录过滤与 PUBLIC 范围，立即阻断敏感数据 |
| 用量统计不一致 | 网关采集、价格版本、迟到的用量数据（usage）、日志后端与账本 |
| 升级失败 | 锁定镜像、数据库迁移说明、配置差异、备份与回滚 |

备份数据库、门户配置、产品版本映射、OIDC 和网关配置；密钥用专用密钥服务保管。升级在隔离环境验证后灰度。

## 8. 验收清单与官方资料

- [ ] 两部门员工登录后目录和授权符合预期；拒绝直接访问隐藏产品。
- [ ] 模型/MCP/Skill 发布、订阅、撤权与版本切换通过；调试流量保持同一权限。
- [ ] 市场宕机不错误放行，实际网关策略可验证；故障恢复后账本对账。
- [ ] 验证版本许可、观测后端、高可用（HA）、升级与数据库恢复。

官方：[源码](https://github.com/higress-group/himarket) ｜ [Release](https://github.com/higress-group/himarket/releases/tag/v0.8.3) ｜ [介绍](https://higress.ai/docs/himarket/himarket-introduction) ｜ [部署](https://higress.ai/docs/himarket/himarket-deployment) ｜ [使用指南](https://higress.ai/docs/himarket/himarket-usage)
