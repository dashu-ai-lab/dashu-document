# 05 - Dify 历史产品调研与独立操作记录

> **历史技术参考，不是大树部署手册。** 本文保留 2026-12-18 的 Dify 调研及单独产品操作记录；架构图、接入示例和验收项均不适用于现行大树方案。联调、验收与生产统一走大树 Workflow Engine 的独立集成路线。见[大树工作流引擎技术方案](<../01-现行技术方案/大树工作流引擎技术方案-正式版-V1.0.md>)。

## 1. 系统架构图

```mermaid
flowchart TB
  subgraph U[接入]
    A[Dify 创作台]
    B[企业运行入口]
  end
  subgraph E[Dify 执行与管理]
    W[Web 与 API]
    F[Workflow / Agent 引擎]
    K[知识检索]
    P[Plugin Daemon 与工具]
    S[代码执行 Sandbox]
    W --> F
    F --> K
    F --> P
    F --> S
  end
  A --> W
  B --> W
  subgraph D[状态与异步任务]
    DB[PostgreSQL]
    R[Redis 与 Worker]
    V[向量库 / 文件存储]
  end
  W --> DB
  F --> R
  K --> V
  subgraph G[企业统一能力访问]
    I[可信节点身份适配器]
    M[模型与 MCP 网关]
    I --> M
  end
  B -. 运行委托登记 .-> I
  F --> I
  P --> I
  M --> X[模型服务与业务工具]
```

Dify 擅长明确步骤、可视化编排、知识检索和 API 发布；Harness 独立执行开放式任务。企业入口与可信节点身份适配器属于拟建能力，不能误认为 Dify 社区版默认实现个人委托。

## 2. 核心功能与版本选择

| 功能 | 典型使用 |
|---|---|
| Workflow | 标准 PRD 评审、数据处理、分类和审批前后自动化 |
| Chatflow | 多轮应用交互（可选，不重复建设公司通用聊天入口） |
| Agent | 目标驱动工具调用和动态步骤 |
| 知识库/RAG | 文档分段、索引、检索、引用；敏感数据额外授权 |
| 插件/MCP | 模型供应商、工具、扩展；Dify Plugin Daemon 保持原生格式 |
| API 与可观测 | 发布工作流、运行记录、错误、用量、调试 |

社区版许可证基于修改的 Apache 2.0，含多租户运营和品牌标识限制；企业版是单独产品与许可，能力包含 SSO 等企业功能，按实际版本核实。**项目采用哪种版本需法务和安全确认，不把社区版称为无限制开源 SaaS 许可。**

### 2.1 核心功能界面（官方截图）

> 下面均为官方项目文档或产品页面公开的真实界面/产品演示原图，不是企业部署实测截图。保留原图像素尺寸，菜单名称及布局以实际安装版本为准。每张图下列出使用场景和来源。

#### 图 2-1 · 工作流画布：输入、模型与输出节点

![工作流画布：输入、模型与输出节点](配图/rTH61Dy7zAZsFMzYDE9nWK.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/rTH61Dy7zAZsFMzYDE9nWK.jpg -->

官方邮件助理教程示例：左侧接收客户信息，中间大语言模型（LLM）节点进行推理，右侧输出结果。企业 PRD 评审流程可照此思路加入知识检索、校验和人工确认。

来源：[官方资料](https://docs.dify.ai/zh/learn/tutorials/workflow-101/lesson-03)。

#### 图 2-2 · 模型节点：提示词及变量配置

![模型节点：提示词及变量配置](配图/EyOnucuLt9hvsjStjSOL4b.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/EyOnucuLt9hvsjStjSOL4b.jpg -->

SYSTEM（系统提示词）定义任务要求，USER（用户消息）引用开始节点的客户名称和邮件变量。实际企业模型节点连接受控网关，不能在普通提示词或变量中传递身份凭据。

来源：[官方资料](https://docs.dify.ai/zh/learn/tutorials/workflow-101/lesson-03)。

#### 图 2-3 · 测试运行：输入参数与结果调试

![测试运行：输入参数与结果调试](配图/UOmcdKOaYYNReUIQe7Wgqc.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/UOmcdKOaYYNReUIQe7Wgqc.jpg -->

画布右上角进入 Test Run（测试运行），输入样例后点击 Start Run（开始运行），可查看结果、详情及追踪；确认通过后再发布。图中是官方教程而非公司项目实测。

来源：[官方资料](https://docs.dify.ai/zh/learn/tutorials/workflow-101/lesson-03)。

## 3. 部署准备

| 类别 | 要求 |
|---|---|
| 单机 PoC | Docker Engine、Compose 2.35+（按当前文档），官方基线至少 2 核 4 GiB；资源不足时按实际负载增配 |
| 数据组件 | PostgreSQL、Redis、向量库、文件存储及异步 Worker；默认 Compose 组合按 tag 核实 |
| 执行组件 | Plugin Daemon、Sandbox、SSRF 防护、模型/工具网络出口 |
| 生产 | 独立网络、TLS、外置持久化、备份、扩缩容、监控；企业版按其对应官方部署文档 |

## 4. 安装部署实操

### 4.1 社区版 Docker Compose

```bash
git clone --branch 1.21.0 --depth 1 https://github.com/langgenius/dify.git
cd dify/docker
cp .env.example .env
openssl rand -hex 32
```

在 `.env` 中按该版本模板更换 `SECRET_KEY`、数据库/Redis 等默认凭据和 Sandbox Token；当前版本的 `DIFY_AGENT_LOCAL_SANDBOX_AUTH_TOKEN` 按模板配置，若启用新 Agent 后端，核对 release notes 中 `DIFY_AGENT_API_TOKEN` 与 `AGENT_BACKEND_API_TOKEN` 的匹配要求。随机密钥由密钥管理设施生成并注入，绝不提交 Git。先检查 Compose 展开的服务配置、网络与端口，避免输出密钥到日志。

```bash
docker compose up -d
docker compose ps --all
docker compose logs --tail=100 api worker
```

按端口配置访问 `http://localhost/install` 初始化管理员。PoC 只在受控网络内可达，生产 Nginx/TLS、域名及反代头需单独配置。若服务名随版本变化，依据 `docker compose config --services`。

### 4.2 生产部署原则

社区版 Compose 不自动提供多节点 HA。生产先审查 PostgreSQL、Redis、对象存储/向量库、备份与迁移，再配置 API/Worker 扩容、持久容器及健康检查。企业版 3.14.0 使用其专属部署包、许可证及官方 Helm/Compose 指引，不能直接用社区版 tag 替代。升级按目标 release 的迁移说明预演；更换数据库或向量库不会自动迁移原数据。

## 5. 使用手册：搭建 PRD 结构化评审流程

1. 管理员登录创作台，配置模型供应商或受管模型适配插件，地址指向企业网关；不要填写供应商主密钥。
2. 创建 Workflow，开始节点定义 `requirement`（文字）和 `project_id`（项目引用）。
3. LLM 节点输出标准化 PRD：目标、范围、用户故事、约束、待澄清项、验收标准；检查结构化输出 Schema。
4. 可选知识检索或 MCP 节点：只访问已批准的知识/工具，按员工权限过滤。无可信身份绑定时该节点移出 Dify 或禁用个人权限。
5. 添加结果校验与结束节点，保留生成版本、引用及待人工确认项；不让模型自行批准规格。
6. 使用创作台预览若干正常、缺少字段、恶意输入和越权样例，确认后发布固定版本。
7. 通过企业任务入口调用已发布 Workflow，跟踪运行状态和人工评审。

### Service API 示例

以下为官方 Workflow API 调用形态。仅在受控服务端运行，测试应用应已发布且包含对应输入变量；API Key 放服务端密钥设施。

```bash
curl --fail-with-body "$DIFY_BASE_URL/v1/workflows/run" \
  -H "Authorization: Bearer $DIFY_APP_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"inputs":{"requirement":"生成请假流程需求评审","project_id":"poc-001"},"response_mode":"blocking","user":"poc-user-001"}'
```

`user` 只是应用提供的终端用户标识，不是授权凭据。正式入口先验证 SSO，登记任务与 `run_attempt_id`，再调用 Dify；长流程选择官方 streaming 方式，按 run ID 绑定查询与停止权限。

## 6. 企业身份与插件接入（最重要）

| 场景 | 实施边界 |
|---|---|
| 员工个人任务 | 入口登记真实员工、应用版本、允许资源与有效期；可信节点适配器获取短期受众限定委托 |
| 应用级定时流程 | 单独工作负载身份、资源白名单、预算；明确审计为应用，不代表员工 |
| 模型节点 | 默认应用固定白名单；个人级访问通过可信适配路径或外部推理步骤 |
| MCP/HTTP/插件 | 逐类验证安全的运行身份绑定；不能从 Prompt、普通变量、user 字段推导身份 |
| 插件安装 | Dify 原生 Plugin Daemon，审核版本/来源/依赖；与 Harness npm 包不得混装 |

不可信的个人委托失败时禁止自动回退应用权限。知识 ACL、工具对象权限和结果交付均重新判定。撤权后停止新的敏感调用并暂停或取消活跃任务。

## 7. 运维与排障

| 现象 | 排查 |
|---|---|
| 页面/API 启动失败 | Compose 状态、数据库连接、Redis、迁移日志 |
| 模型调用失败 | 网关地址、模型名、适配器、授权与额度 |
| 知识检索异常 | 索引 Worker、向量库、原始文档权限、模型版本 |
| 插件失败 | Plugin Daemon、包签名、网络出口、版本兼容 |
| Agent 503 | 检查版本要求的后端认证 Token 配对、服务健康 |
| 运行卡住 | Worker 队列、超时、外部业务回执；未知写操作进入对账 |

备份数据库、知识文件/向量索引、已发布 DSL、插件引用和密钥恢复流程。导出 DSL 时核对是否包含敏感配置，禁止公开传播。升级须验证 DSL、知识索引、插件及版本迁移兼容性。

## 8. 验收与官方资料

- [ ] 许可证和选用版本确认；部署、备份、恢复、升级测试通过。
- [ ] 真实员工发起的模型/MCP 调用具备可信身份；伪造 user/inputs/run ID 和串用凭据均拒绝。
- [ ] 正常及越权场景、撤权、额度、审批、CI 联动可审计。
- [ ] 不允许 AI 自批 PR、修改门禁或部署，失败可查证。

官方：[GitHub Releases](https://github.com/langgenius/dify/releases) ｜ [Compose 安装](https://docs.dify.ai/zh/self-host/deploy/quick-start/docker-compose) ｜ [Workflow API](https://docs.dify.ai/zh/api-reference/workflow-runs/run-workflow) ｜ [企业版版本](https://ee.dify.ai/releases/v3.14.0) ｜ [许可证](https://github.com/langgenius/dify/blob/main/LICENSE)
