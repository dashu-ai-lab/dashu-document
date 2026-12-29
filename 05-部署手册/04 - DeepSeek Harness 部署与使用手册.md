# 04 - DeepSeek Harness 部署与使用手册

> 企业员工自主执行引擎 · 一期本地客户端 / 二期按需 SDK Worker　|　参考 dsh-v0.3.0-rc.4（开发者预览）　|　2026-12-18
> 尚非稳定 GA；接口可能破坏性变更。本手册是锁版本验证指南，不表示已完成企业部署。

## 1. 系统架构图

```mermaid
flowchart TB
  U[桌面端 / 本地 Web UI]
  subgraph H[Harness Host 运行时]
    P[插件容器与 Profile]
    A[Agent 运行循环]
    C[会话与上下文管理]
    T[工具执行与审批]
    P --- A
    A --- C
    A --- T
  end
  U --> H
  subgraph E[Harness 接入适配]
    I[SSO 与凭据代理]
    M[模型 Provider]
    S[Skill 与插件 Provider]
    G[MCP 与 Context Adapter]
  end
  P --> E
  M --> R[模型网关]
  S --> K[企业目录与制品库]
  G --> Q[MCP 与知识网关]
  T --> W[受控本地工作区]
  I --> Z[公司授权服务]
```

Harness 是模型之外的 Agent 运行时，负责会话、上下文、规划循环、工具调度与插件。模型负责推理；二期 SDK 是另一种启动与控制 Harness 的方式，不是把 Harness 当 LLM API。Harness 接入适配是大树客户端及运行时中的受管配置、资源和凭据适配代码，不是独立服务。

## 2. 核心功能

| 功能 | 说明 |
|---|---|
| Agent 循环 | 根据目标调用模型、工具并持续执行，直到给出结果或需审批 |
| 插件化 | Cordis 架构；模型、工具、技能、会话、界面等可扩展 |
| 本地工作区 | 读取项目、分析代码、修改文件、执行命令；须受限授权 |
| MCP | 扩展业务工具；企业网关负责真实身份与逐次授权 |
| Skill | 加载领域指引及受审核脚本；通过 Provider 扩展 |
| SDK | 正式后台目标使用锁定 Node.js SDK 启动无界面 Harness Runtime；Python SDK 仅保留独立评估示例，不是后台必需依赖 |

### 2.1 核心功能界面（官方截图）

> 下面均为官方项目文档或产品页面公开的真实界面/产品演示原图，不是企业部署实测截图。保留原图像素尺寸，菜单名称及布局以实际安装版本为准。每张图下列出使用场景和来源。

#### 图 2-1 · 插件管理：扩展本地智能体能力

![插件管理：扩展本地智能体能力](配图/HcfURVpfCRg3tQRP08gI7h.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/HcfURVpfCRg3tQRP08gI7h.jpg -->

官方产品演示展示 Plugins（插件）管理界面：添加插件、启用团队协作、配置 Shell（命令执行）、Agent loop（智能体循环）、Subagent（子智能体）等。受管企业版本应限制安装来源和权限。

来源：[官方资料](https://www.deepseek.com/harness/en/)。

#### 图 2-2 · 执行轨迹：任务调试与工具调用

![执行轨迹：任务调试与工具调用](配图/XAeylldK5zCfsiB1Hn97Qh.jpg)

<!-- 原图来源：https://workbuddy-space-static.codebuddy.work/image/XAeylldK5zCfsiB1Hn97Qh.jpg -->

官方产品演示展示 Trajectory（执行轨迹）界面：从上方时间线定位执行步骤，查看工具调用、执行状态、结果和耗时，用于定位任务执行问题。企业审计还需脱敏、权限与统一追踪。

来源：[官方资料](https://www.deepseek.com/harness/en/)。

## 3. 部署准备

| 形态 | 推荐用途 |
|---|---|
| 官方桌面包 | 员工试点，按操作系统下载并校验 release 资产 |
| npm 本地 Web UI | 研发调试与 Profile/插件验证；仅回环地址 |
| 源码运行 | Bundle 开发与接口契约测试 |
| Node.js SDK | 后台沙箱目标锁定 `@deepseek-ai/dsh-sdk-client@0.3.0-rc.4` 与同版 Runtime；Python SDK 非必需 |

准备隔离账号或虚拟机、专用项目工作区、受控网络、批准模型与工具。0.3.0 RC 的 Node 版本要求较高，按 release notes 验证，建议使用满足要求的 Node 24 修补版本。禁止把实际用户主目录、生产密钥或共享部署凭据直接交给试点环境。

## 4. 安装部署实操

### 4.1 桌面端

从[官方 Releases](https://github.com/deepseek-ai/deepseek-harness/releases)选择预览 tag `dsh-v0.3.0-rc.4` 对应操作系统资产。校验来源和企业批准摘要，安装到隔离环境；完成本地启动、模型连接和最小文件访问测试。Windows/macOS/Linux 的资产和签名状态依 release 为准。

### 4.2 npm 本地运行

```bash
node --version
npm view @deepseek-ai/dsh versions --json
```

核对 npm 包与 GitHub release 的对应版本，将确认的包版本赋给 `DSH_NPM_VERSION`：

```bash
npx --yes "@deepseek-ai/dsh@$DSH_NPM_VERSION" web --no-open
```

默认本地入口通常为 `http://127.0.0.1:3080`，按进程输出确认。不要监听公网或复用开发者个人长期 Token 供多人使用。

### 4.3 二次开发

```bash
git clone --branch dsh-v0.3.0-rc.4 --depth 1 https://github.com/deepseek-ai/deepseek-harness.git
cd deepseek-harness
corepack enable
pnpm install --frozen-lockfile
pnpm run build
pnpm dsh web
```

按当前 tag 的 README、packageManager、构建依赖调整环境；生产构建由企业 CI 签名并可追溯。源码构建不等于企业插件已完成。

### 4A. 后台 Worker 沙箱部署目标（尚未完成装配）

以 [Harness Worker 技术方案](<../01-现行技术方案/Harness Worker 技术方案-正式版-V1.0.md>) §3.5 及桌面详细设计 §12.4 为准。以下为目标部署检查清单而非已可执行的生产安装命令；禁止根据未冻结的组件版本自行安装到生产节点。

| 部署方式 | 适配器 | 安全要求 |
|---|---|---|
| 本机开发（Mac/Windows/Linux） | Docker 独立容器，无需 K8S | 明确开发环境，不使用生产凭据；仍验证同一真实后台业务链、独立容器与工作区。 |
| Linux 单机生产 | Docker + gVisor OCI runtime | 锁定实际运行时、镜像和策略，通过生产隔离验收。 |
| 企业集群生产 | Kubernetes + gVisor RuntimeClass | 下文 K8S 检查项适用；同样以实际隔离证据放行。 |
| 员工桌面本机执行 | 经验证的 OS 原生沙箱或轻量 VM | 不要求 Docker/K8S；按本轮/LOCAL 领取隔离、重新授权工作区及工具，原生宿主保存凭据。 |

Docker 模式使用宿主可信管理入口及固定容器模板，不把 Docker socket 挂入运行容器；以容器 ID 和实际 OCI runtime 替代 Pod UID/RuntimeClass，采用等效非 root、只读根、资源限制、网络拦截和禁止自动重启配置。桌面机制按 OS 逐项验证文件、网络、子进程、资源与回收边界；普通进程不是替代方案。所有适配器无法满足获批安全级别时拒绝执行。

**后台锁版（总体 §11.3）**：Docker Engine `29.10.2`、Kubernetes `v1.37.4`、containerd `v2.4.3`（集群 CRI）、gVisor `release-20261225.0`。独立机器配置 docker/runsc，集群配置 kubernetes/gvisor（handler runsc），两者不互相依赖；本机开发 docker/runc 仅限开发环境。每实例只选一个适配器，可并存接入任务中心。先封存真实镜像及二进制摘要、核查安全公告和兼容性，后验容量与隔离，不使用 latest；不将已选版本标作已部署。

1. 按部署模式验证独立 Docker 主机或企业 Kubernetes 节点、容器运行时及 gVisor 兼容组合；配置实际 RuntimeClass 和专用执行命名空间，锁定版本及镜像摘要；实测不支持时拒绝派发，不回退普通容器。
2. 构建固定 Node.js、SDK、Runtime 和桥接的最小镜像；校验来源、依赖锁、漏洞及签名。默认不安装任意下载器或未获准工具。Go Worker 单独部署，配置最小 RBAC、强制准入及独占 journal。
3. 建立每次领取专属 Pod 模板：无自动重启、非 root、禁止提权及宿主挂载、禁用 ServiceAccount token、独立临时卷、只读制品；按轻重档配置 CPU、内存、临时存储、进程数和超时限制，验证实际运行时执行效果。
4. 配置默认拒绝网络及本次受控 stdio、模型转接和获准 MCP 通道；模型网关令牌及工作负载凭据在沙箱外。验证不绕网关、不访问其他 Pod、宿主、管理网或元数据服务，不允许脚本借用模型通道。
5. 用两个员工任务、重试和取消验证独立工作区、资源限制、实际 gVisor 生效、失败回收、失租及节点失联；保留原围栏、Pod UID 和证据，未知不自动重启或释放占位。通过真实 P0-BG 后再扩工具能力，脚本专项验收前继续禁用。

## 5. 使用手册：从代码理解到受控修改

| 步骤 | 操作 | 验证 |
|---|---|---|
| 1 | 打开本地 UI，设置模型 Provider 指向企业模型网关（需企业适配） | 无供应商主密钥泄露，模型列表按人过滤 |
| 2 | 选择隔离的 Git 工作区，开启新会话 | 当前目录明确，未授权路径不可读 |
| 3 | 提问「分析该项目关键模块及调用链，不修改文件」 | 回答引用实际文件，工具调用受记录 |
| 4 | 加载已审批 Skill、连接只读 MCP | 工具发现及逐次调用均授权 |
| 5 | 在测试分支提出小型修改，审核计划与 Diff | 只写允许范围，人工确认实际变更 |
| 6 | 本地运行测试，创建候选 PR | CI 独立验证；AI 不自批、不部署 |

### 插件和 Skill 管理

在对应版本插件管理界面或受管 Profile 配置企业允许的插件源，锁定版本及制品摘要。安装前验签、审计脚本与依赖。Skill Provider 设计参考 `ctx.skills.list/get`，由企业目录返回授权版本；此处不是已存在的企业 API。

### 二期 SDK 试验

按[官方 Python SDK 说明](https://github.com/deepseek-ai/deepseek-harness/blob/master/python/sdk/README.zh.md)核对包版本、Python/Node 运行依赖。示例使用官方公开接口，具体 provider/model 名称以已安装版本为准：

```python
from deepseek_harness import DeepSeekHarness

with DeepSeekHarness(
    dsh_home='/data/harness/task-001',
    cwd='/workspace/project',
    provider='deepseek-official',
    model='deepseek-v4-flash',
    profile='sdk',
) as harness:
    result = harness.run('只读分析项目架构', session_id='task-001')
    print(result.final_response)
```

正式 Worker 用企业网关 Provider、短期任务身份、每任务独立工作区。验证取消、审批、事件、并发、会话恢复；不能假定已消失的 Shell/浏览器进程或外部副作用可恢复。

## 6. 企业接入与安全

- 首期完成 Harness 接入适配：SSO/PKCE、短期凭据代理、模型、MCP、Skill、插件与遥测适配。
- 固定 Header 不能安全刷新时通过受管本地 MCP 代理；不能暴露通用凭据代理给其他进程。
- 不将用户长期凭据写入 Prompt、日志或普通配置。模型切换不保证上下文/能力无损互换。
- 官方安全说明明确沙箱和审批不能保证隔离；企业执行环境需独立验证文件、进程、网络和插件边界。
- 资源撤权检查发生于网关，本地已下载副本无法可靠追回；高敏内容不做离线分发。

## 7. 运维与故障定位

| 问题 | 检查 |
|---|---|
| 启动失败 | Node/平台资产版本、依赖、端口占用、Profile |
| 模型调用失败 | Provider 协议、网关凭据、模型授权、用量 |
| MCP 工具缺失 | 传输方式、地址、目录授权、本地代理刷新 |
| Skill/插件加载失败 | 版本、适配 API、摘要、受管清单、兼容性 |
| 任务中断 | 会话状态、工作区、外部操作回执；不盲目重放 |

受管客户端按小批灰度发布；保留兼容矩阵、上一批准版本和用户会话迁移/回滚策略。终端离线时标记等待或中断，不假称仍在后台执行。

## 8. 验收与官方资料

- [ ] 双团队目录、模型、MCP、Skill、插件权限与大树工作流引擎一致；撤权和伪造身份拒绝。
- [ ] 安装、升级、回滚、离线、审批、工作区越权、恶意插件测试通过。
- [ ] 本地研发修改经人工评审和可信 CI，不能触发共享环境部署。
- [ ] 二期 SDK 独立评估长任务收益、成本、隔离和恢复边界。

官方：[源码](https://github.com/deepseek-ai/deepseek-harness) ｜ [文档](https://deepseek-harness.github.io/deepseek-harness/) ｜ [Releases](https://github.com/deepseek-ai/deepseek-harness/releases) ｜ [安全说明](https://github.com/deepseek-ai/deepseek-harness/blob/master/SAFETY.zh.md) ｜ [Skill Provider](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/skills.md)
