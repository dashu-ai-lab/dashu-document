# 02 - Nacos 3.x 部署与使用手册

> MCP 服务注册发现与 AI Registry · 一期首选　|　参考版本 3.3.1　|　2026-12-18
> 基于官方 3.x 文档；命令为隔离 PoC 示例，未在公司环境部署。大树 2026-12-23 调整后以 Nacos AI Registry 为优先技术管理后端，仍保留总体方案已选 `v3.2.1-2026.03.30` 镜像基线；本文 3.3.1 示例仅参考，不是升级批准或正式启动配置。须先核验固定版本 API、包与技术版本管理、授权隔离和独立部署。

## 1. 系统架构图

```mermaid
flowchart TB
  subgraph U[管理与消费]
    A[Nacos 控制台]
    H[Governance 资源与发布适配器]
    G[Higress 网关]
    C[受管服务客户端]
  end
  subgraph S[Nacos Server]
    R[服务注册与发现]
    M[AI Registry 与 MCP 元数据]
    F[配置管理与监听]
  end
  subgraph D[持久化与集群]
    N[至少三节点集群]
    DB[外置数据库]
  end
  A --> M
  H --> M
  G --> R
  G --> M
  C --> R
  C --> F
  R --> N
  M --> N
  F --> DB
  N --- DB
```

Nacos 管理服务地址、实例、配置和 AI 资源注册元数据。Higress 查询端点后向真实 MCP 服务转发调用；Nacos 自身不是 MCP 调用授权网关。上图为逻辑示意，并非所有状态均通过同一种数据库或一致性协议保存。

## 2. 功能与基本对象

| 对象 | 作用 | 示例 |
|---|---|---|
| Namespace | 环境/逻辑域隔离 | ai-poc、ai-prod |
| Group | 服务或配置的分组 | AI_PLATFORM |
| Service / Instance | 服务名及其运行端点 | order-query / 内网实例 |
| Data ID | 配置项标识 | AI 服务配置 |
| MCP Server | MCP 名称、版本、协议、端点、工具定义 | order-query-v1 |
| AI Registry | 3.x 持续演进的 Agent、Skill 等元数据能力 | 视锁定版本启用 |

Namespace 是逻辑隔离而非完整租户安全边界。3.3.x 与 2.x 的鉴权、API、控制台、AI Registry 数据结构存在差异。优先使用 3.x 版本对应文档。

### 2.1 核心功能界面（官方截图）

> 下面均为官方项目文档或产品页面公开的真实界面/产品演示原图，不是企业部署实测截图。保留原图像素尺寸，菜单名称及布局以实际安装版本为准。每张图下列出使用场景和来源。

#### 图 2-1 · AI 管理中心：资源列表

![AI 管理中心：资源列表](配图/lW3UPKysZfOO22LdJyzvtK.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/lW3UPKysZfOO22LdJyzvtK.jpg -->

左侧是管理菜单，主体区域展示已登记的技能等 AI 资源，可按资源类型和命名空间查看。此图来自 Nacos 3.2 官方发布文章，用于认识界面，新版布局可能变化。

来源：[官方资料](https://nacos.io/blog/nacos-gvr7dx_awbbpb_zowvtwsxgfgq79mi/)。

#### 图 2-2 · MCP Server：服务注册配置

![MCP Server：服务注册配置](配图/AGYxVsxiNh4Ue5dyleoLqT.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/AGYxVsxiNh4Ue5dyleoLqT.jpg -->

示例配置远程 MCP 服务的协议和端点等信息。登记后仍须验证真实服务可达性和企业网关授权；截图来自官方 MCP Router 实践文章，属于早期 3.x 界面。

来源：[官方资料](https://nacos.io/blog/nacos-gvr7dx_awbbpb_lz0p682zcwkwinkl)。

## 3. 部署准备

| 端口 | 用途 | 开放范围 |
|---|---|---|
| 8080 | 3.x Console | 管理网 |
| 8848 | HTTP API | 授权服务网 |
| 9848 | 客户端 gRPC | 授权服务网，TCP 透传 |
| 9849 | 服务端 gRPC | 节点之间 |
| 7848 | JRaft | 节点之间 |

二进制包需要 Java 17+；官方 Docker 镜像内含运行环境。准备持久盘、内网 DNS、外置数据库、密钥、日志与监控。不得暴露公网；官方简单鉴权不替代强企业鉴权。

## 4. 安装部署实操

### 4.1 单机 PoC（Docker）

```bash
export NACOS_AUTH_TOKEN="$(openssl rand -base64 48 | tr -d '\n')"
export NACOS_AUTH_IDENTITY_KEY="$(openssl rand -hex 16)"
export NACOS_AUTH_IDENTITY_VALUE="$(openssl rand -hex 32)"
docker run -d --name nacos-poc \
  -e MODE=standalone \
  -e NACOS_AUTH_ENABLE=true \
  -e NACOS_AUTH_TOKEN \
  -e NACOS_AUTH_IDENTITY_KEY \
  -e NACOS_AUTH_IDENTITY_VALUE \
  -p 127.0.0.1:8080:8080 \
  -p 127.0.0.1:8848:8848 \
  -p 127.0.0.1:9848:9848 \
  -v nacos-poc-data:/home/nacos/data \
  nacos/nacos-server:v3.3.1

docker logs --tail=100 nacos-poc
```

访问 `http://127.0.0.1:8080`，按页面初始化管理员。上述环境变量仅用于实验，生产通过密钥设施注入；核对所用镜像实际数据目录与备份范围。独立部署或复用经过授权且版本一致的 Nacos 实例，不再依赖市场组件。

### 4.2 Linux 二进制与生产集群

从[官方下载页](https://nacos.io/download/nacos-server/)获取 3.3.1 包，核对校验值并解压。先用 `java -version` 确认 Java 17+。

```bash
# 在解压后的 nacos 目录执行，仅供单机验证
sh bin/startup.sh -m standalone
# 集群部署应按官方集群手册完成配置后启动
sh bin/startup.sh
```

至少三节点；按版本文档配置 `cluster.conf`、外置数据库、连接池与一致的集群身份参数。管理 Console 可独立部署并限制来源。负载均衡对 9848 使用 TCP 转发，禁止误配 HTTP 代理；节点互通端口不放行至员工网。检查集群节点健康、数据恢复、故障切换后才接入生产。

## 5. 使用手册：注册并发布一个 MCP 服务

| 步骤 | 操作 | 检查点 |
|---|---|---|
| 1 | 创建测试 Namespace 与分组 | 不混用生产空间 |
| 2 | 先部署真实只读 MCP Server | 验证内部端点、协议与 MCP 握手 |
| 3 | 在 Nacos 的 MCP/AI Registry 管理入口创建或导入服务 | 名称、版本、协议、服务地址与工具 Schema 正确 |
| 4 | 设置可发现的发布版本 | 测试消费者可查询元数据，敏感信息不写入公开描述 |
| 5 | 在 Higress 配置 Nacos 来源及 MCP 路由 | 指向正确 Namespace/Group，服务实例健康 |
| 6 | 在 Governance 关联技术版本并按批准范围生效 | 目录按人/团队过滤，不直接下发管理接口 |
| 7 | 通过网关调用 tools/list 和 tools/call | 真实业务返回，追踪 ID 完整 |
| 8 | 变更版本或停用服务 | 旧版本按策略退役；撤权不是简单删除注册项 |

### 配置管理与 API 使用

在配置管理创建 Namespace / Group / Data ID，选择配置类型并发布。应用通过对应版本 SDK 订阅变更；敏感密码使用密钥服务，不直接放在公共配置。

3.x API 使用 `/nacos/v3/...` 体系，认证、Client API 和 Admin API 路径分开。自动化调用应使用[3.x 官方 API 文档](https://nacos.io/docs/v3.0/manual/user/open-api/)与锁定版本 SDK，不复用 2.x 路径或把管理 access token 传给员工。

## 6. 企业集成边界

- Nacos 是技术注册信息权威，企业目录是资源 ID 和授权权威，两者建立稳定映射。
- 同一 MCP 版本绑定协议、工具 Schema 与真实端点；注册端点不可由普通员工任意修改。
- 员工只访问通过 Higress 的 MCP 入口，不能直接读取 Nacos 管理 API 或绕过网关。
- Nacos 的 AI Registry 功能随 3.x 版本演进；以已锁定 3.2.1 系列镜像直连实测 Skill 包上传、文件树/读取、版本、发布、下载和 Agent 技术定义/发现能力；不假定 3.3 功能已具备。不满足不可变性、权限或摘要读回时拒绝正式发布，必要时经评审采用私有制品库锁定包。客户端及运行引擎不持有管理凭据；Governance 仅持有资源版本引用和摘要，下载使用受管入口。

## 7. 运维与排障

| 现象 | 优先检查 |
|---|---|
| Console 无法访问 | 8080 端口、容器状态、管理员初始化 |
| 服务注册失败 | 8848/9848、鉴权参数、SDK 版本、Namespace |
| 集群节点不同步 | 7848/9849、节点配置、数据库、时钟与日志 |
| 网关找不到 MCP | 注册版本、协议、Namespace/Group、路由缓存 |
| 升级后旧 AI 数据异常 | 逐版本迁移说明、历史数据备份、兼容测试 |

生产每日备份外部数据库与必要状态、定期演练恢复；监视注册延时、实例健康、配置发布失败、集群选举及存储容量。

## 8. 验收与官方资料

- [ ] 注册与变更被授权网关识别，未授权员工不能访问管理接口。
- [ ] 停止一个实例后路由按健康状态处理；验证集群恢复和数据一致性。
- [ ] MCP 版本及 Schema 可追溯；变更和权限撤销分别生效。
- [ ] 迁移、升级、备份还原及网络隔离通过；不把服务发现当权限检查。

官方：[源码与 Releases](https://github.com/alibaba/nacos/releases) ｜ [Docker 快速开始](https://nacos.io/zh/quickstart/quick-start-docker/) ｜ [3.x 部署](https://nacos.io/docs/v3.2/manual/admin/deployment/deployment-overview/) ｜ [集群手册](https://nacos.io/docs/v3.0/manual/admin/deployment/deployment-cluster/)
