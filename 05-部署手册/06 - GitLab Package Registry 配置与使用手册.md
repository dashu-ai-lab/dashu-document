# 06 - GitLab Package Registry 配置与使用手册

> 企业现有 GitLab 制品库优先复用 · 条件选型　|　2026-12-18
> 不另装独立 GitLab 实例；现网未必使用 GitLab，若有等价且满足要求的制品库，按实际系统适配。本手册以 GitLab 自管理实例的 npm 包为例。

## 1. 系统架构图

```mermaid
flowchart TB
  subgraph U[制品生产与消费]
    D[开发者 / Git 仓库]
    C[CI 发布流水线]
    H[受管 Harness 插件管理器]
    D --> C
  end
  subgraph G[GitLab 实例]
    A[认证与项目权限]
    R[Package Registry API]
    M[包版本与元数据]
    A --> R
    R --> M
  end
  C --> A
  H --> A
  R --> S[本地文件或对象存储]
  M --> DB[GitLab 数据库]
  Q[企业目录与发布审批] -. 版本摘要与授权映射 .-> R
```

Package Registry 是 GitLab 内置功能，不需要单独部署一个 npm Registry 服务。企业市场记录业务资源和制品引用；GitLab 保存包、版本和流水线记录；真正调用 AI 资源仍须通过网关授权。

## 2. 核心功能

| 功能 | 用途 |
|---|---|
| 多格式包 | npm、Maven、PyPI、NuGet、Generic 等；按版本核对 GA/Beta |
| 项目/群组权限 | 控制包的发布和下载；不同格式支持的级别有差异 |
| CI_JOB_TOKEN | 在受控流水线内发布或拉取，需目标项目相应权限/allowlist |
| Deploy Token | 给受管客户端只读制品权限；轮换和撤销 |
| API 与 UI | 查看包版本、发布记录、删除/清理策略（按角色） |

不等同于 Skill 市场、企业审批或签名服务；npm 与 OCI 等制品格式不能混用。发布一般在项目级完成，拉取端点可按版本选择项目/群组/实例。

## 3. 启用与运维准备

首先确认现网 GitLab 版本、Packages 功能、项目可见性、存储和认证方式。不新增 GitLab 集群；更改全局配置前由现网管理员评估影响。

自管理 Omnibus 实例中，可按[官方管理指南](https://docs.gitlab.com/administration/packages/)核对 `/etc/gitlab/gitlab.rb`：

```ruby
gitlab_rails['packages_enabled'] = true
```

确认配置及变更窗口后由管理员执行：

```bash
sudo gitlab-ctl reconfigure
sudo gitlab-ctl status
```

Helm 部署通常使用 `global.appConfig.packages.enabled` 和对象存储配置，实际值以当前 Chart 为准。GitLab 包数据本地默认路径及对象存储由官方版本配置决定；将数据库、包对象、配置与恢复凭据纳入备份。不得为了试点自行更改公司全局设置。

## 4. 使用手册：发布 Harness 企业 npm 插件

### 4.1 建立项目与流水线

在现有 GitLab 创建专用私有插件项目（示例名 `ai-harness-plugins`），限制项目成员和受保护分支。npm 包使用组织 scope（示例 `@dashu-ai/approved-skill-plugin`），版本按语义化规则维护。包的实际入口、Manifest 与依赖遵循锁定 Harness 版本规范。

在待发布仓库 `.npmrc` 中使用变量，不写真实 Token：

```ini
@dashu-ai:registry=https://gitlab.example.internal/api/v4/projects/123/packages/npm/
//gitlab.example.internal/api/v4/projects/123/packages/npm/:_authToken=${NPM_TOKEN}
```

示例域名与项目 ID 必须替换为公司实际配置。CI 可在同项目通过 `CI_JOB_TOKEN` 发布，跨项目则需核对 Job Token allowlist、身份与权限。

### 4.2 发布流水线示例

```yaml
publish_npm:
  stage: deploy
  image: node:24
  rules:
    - if: '$CI_COMMIT_TAG'
  script:
    - npm ci
    - npm test
    - npm pack --dry-run
    - NPM_TOKEN="$CI_JOB_TOKEN" npm publish
```

上述是简化候选流水线，前置必须执行代码审查、签名/SBOM、版本及标签保护，并锁定 CI 镜像 digest。项目已配置正确 registry、package.json 和 `publishConfig` 时才发布。保护 tag，仅授权维护人创建；禁止同版本覆盖，发现异常应封禁并新增修复版本。

### 4.3 安装与版本读取

在受管客户端配置包范围的 Registry，使用企业分发服务签发/托管只读凭据。仅在隔离测试环境执行：

```bash
npm view @dashu-ai/approved-skill-plugin versions --json
npm pack @dashu-ai/approved-skill-plugin@1.0.0
```

上述包名与版本是示例，需要已实际发布的包；Harness 正式安装优先使用企业 Plugin Manager，不只是 `npm install`。安装前核对签名、tarball 摘要与锁定依赖，禁止随意执行包生命周期脚本。

## 5. 管理使用手册

| 日常操作 | 做法 |
|---|---|
| 查找包 | 项目中 Deploy/Packages and registries 下的 Package Registry，菜单名称依版本 |
| 发布新版本 | 审核 MR、可信 CI、保护 tag、发布后读取摘要并登记市场 |
| 下载授权 | 使用最小范围 `read_package_registry` 等适用权限；分发令牌不应有写权限 |
| 禁用异常包 | 企业目录封禁、阻止受管安装、撤销下载权限；依赖修复后发布新版本 |
| 公共源 | 检查并关闭不需要的包请求转发或限制 scope，防止依赖混淆 |

npm 在某些配置/版本下会向公共 registry 转发或重定向缺失的包；禁止将企业私有 scope 的缺失请求自动暴露给外部源。功能分级及转发设置按实际 GitLab 版本核实。

## 6. 企业集成

- Governance 登记插件逻辑资源：记录 GitLab project/package/version/digest 与兼容矩阵，不复制制品本体。
- 源码审核、制品签发、员工安装、运行权限分别管理；下载批准不代表调用企业工具获权。
- 私有包由受管 Plugin Manager 验签和安装；大树工作流插件按获批的包格式和独立隔离运行机制接入。
- 公司现有仓库足够时不部署 Verdaccio；不存在可用 npm 仓库才采用其独立手册。

## 7. 运维与故障处理

| 故障 | 检查 |
|---|---|
| 401 | Token 是否过期、scope、`.npmrc` URL 匹配 |
| 403 | 目标项目权限、Job Token allowlist、保护规则 |
| 404 | project ID、scope、版本、包可见性与转发配置 |
| 发布冲突 | 版本不可变、重复发布设置、CI 并发 |
| 下载摘要不一致 | 立即停止安装并比对 CI 签名与市场版本 |

监视对象存储容量、失败率、包下载/发布事件以及异常公共流量。测试备份恢复和凭据撤销。

## 8. 验收与官方资料

- [ ] 私有 npm 包经保护流水线签发，非授权者不能下载和发布。
- [ ] 企业目录引用与制品摘要一致，封禁阻止新安装。
- [ ] CI/客户端令牌隔离，私有 scope 不意外访问公共 registry。
- [ ] 恢复包、元数据及版本引用成功；实际 GitLab 版本功能可用。

官方：[Package Registry](https://docs.gitlab.com/user/packages/package_registry/) ｜ [npm 注册仓库](https://docs.gitlab.com/user/packages/npm_registry/) ｜ [管理员配置](https://docs.gitlab.com/administration/packages/) ｜ [支持矩阵](https://docs.gitlab.com/user/packages/package_registry/supported_functionality/)
