# 07 - Verdaccio 部署与使用手册（可选）

> 私有 npm Registry · 公司已有制品库不能满足 npm 分发时启用　|　参考 7.x（7.2.0）　|　2026-12-18
> 本手册不要求一期同时部署 GitLab Package Registry 与 Verdaccio；优先复用现有组件。尚未执行部署实测。

## 1. 系统架构图

```mermaid
flowchart TB
  subgraph C[包的生产与消费]
    A[CI 与研发发布]
    B[受管 Harness 插件管理]
    U[npm / pnpm 客户端]
  end
  subgraph V[Verdaccio Registry]
    H[HTTP API 与 Web UI]
    I[Auth 插件]
    P[Package Rules]
    S[Storage 插件]
    L[Uplink 代理]
    H --> I
    I --> P
    P --> S
    P --> L
  end
  A --> H
  B --> H
  U --> H
  S --> D[持久卷或批准的外部存储]
  L --> N[批准的公共 npm 源]
  E[企业目录与签名发布] -. 摘要与版本映射 .-> B
```

Verdaccio 是轻量 npm 注册仓库，默认提供本地存储、认证、包规则及代理缓存。它不是模型网关，不是通用 OCI/Maven/PyPI 制品平台，也不自动提供企业 SSO 或完整高可用。

## 2. 核心功能及边界

| 功能 | 价值 |
|---|---|
| 私有 npm 包 | 企业插件和依赖的版本化发布、下载 |
| Uplink | 对批准的公共源代理与缓存，降低重复下载 |
| Packages ACL | 按包名/Scope 设置 access、publish、unpublish 与 proxy |
| Auth / Storage 扩展 | 认证、存储插件接入组织基础设施 |
| Web UI | 浏览包、版本和元数据 |

7.x 需 Node.js 24+，YAML 配置与 Bearer Token；相比 6.x 有破坏性变化。生产版本以安全补丁和认证/存储插件兼容性确定，不能直接跨主版本升级。

## 3. 部署准备

使用 Linux + Docker/Helm，准备内网域名、TLS 反代、持久数据卷、受控认证；如果从源码或 npm 安装需满足对应 Node.js 版本。示例端口 4873，仅本机访问；生产通过内网 TLS 入口开放。配置、存储、认证数据库和密钥均纳入备份。

## 4. 安装部署实操

### 4.1 Docker 快速体验

```bash
docker pull verdaccio/verdaccio:7.2.0
docker volume create verdaccio-poc-storage
docker run -d --name verdaccio-poc \
  -p 127.0.0.1:4873:4873 \
  -v verdaccio-poc-storage:/verdaccio/storage \
  verdaccio/verdaccio:7.2.0
docker logs --tail=100 verdaccio-poc
```

先核查官方 release 和镜像 tag（tag 命名以实际镜像页为准），访问 `http://127.0.0.1:4873`。该命令仅验证启动；生产必须挂载受管 config、认证数据与持久存储，修改默认 ACL。若 bind mount，按镜像文档核对 UID/GID 和写权限，不使用全员可写目录。

### 4.2 受控配置示例

以下是 `config.yaml` 关键片段，不是覆盖全部官方默认配置的生产成品。由管理员合并到锁定版本的默认配置中，确保认证文件位于持久卷且权限正确。先离线创建批准的用户/对接认证插件，再关闭自行注册。

```yaml
storage: /verdaccio/storage
listen: 0.0.0.0:4873
auth:
  htpasswd:
    file: /verdaccio/storage/htpasswd
    max_users: -1
uplinks:
  npmjs:
    url: https://registry.npmjs.org/
packages:
  '@dashu-ai/*':
    access: $authenticated
    publish: release-ci
    unpublish: release-admin
  '**':
    access: $authenticated
    proxy: npmjs
```

`release-ci` 和 `release-admin` 只是示例用户/组名，必须实际建立并验证命中规则。私有 `@dashu-ai/*` 不配置公共代理，降低依赖混淆风险。生产公共依赖宜通过审核的镜像源和固定 lockfile；禁止无鉴权发布和任意撤包。默认 htpasswd 只能做简单认证，企业身份插件、账号生命周期、最小下载权限仍需验证。

### 4.3 Kubernetes/Helm

```bash
helm repo add verdaccio https://charts.verdaccio.org
helm repo update
helm search repo verdaccio/verdaccio --versions
```

选定兼容 Chart 版本后，通过受管 values 配置锁定镜像、持久卷、认证、TLS 和内网 Service，再执行 `helm upgrade --install`。不得直接把多个默认本地存储副本视作 HA；多实例需共享存储插件、一致认证与并发测试。单实例＋持久卷的故障恢复能力也要实测。

## 5. 使用手册：发布和分发一个 npm 插件

### 5.1 认证及 scope 配置

以已创建的试点用户进行本地认证（默认 htpasswd 与 npm 客户端适配时可用 legacy 登录流程；7.x 使用 token）：

```bash
npm login --registry=http://127.0.0.1:4873/ --auth-type=legacy
npm whoami --registry=http://127.0.0.1:4873/
```

正式环境 `.npmrc` 应仅对企业 scope 定向，并以环境变量提供 Bearer Token：

```ini
@dashu-ai:registry=https://npm.example.internal/
//npm.example.internal/:_authToken=${NPM_TOKEN}
```

示例域名换成实际 TLS 域名，不将真实 Token 写进仓库。CI 发布账号与客户端只读账号隔离。

### 5.2 发布和读取

在经审核、具有正确 package.json 与 Harness 插件 Manifest 的项目中：

```bash
npm ci
npm test
npm pack --dry-run
npm publish --registry="$PRIVATE_NPM_REGISTRY"
```

生产前置签名、依赖审查、SBOM、受保护版本和审批。测试下载：

```bash
npm view @dashu-ai/approved-plugin versions --json --registry="$PRIVATE_NPM_REGISTRY"
npm pack @dashu-ai/approved-plugin@1.0.0 --registry="$PRIVATE_NPM_REGISTRY"
```

包名和版本为示例。Plugin Manager 验证不可变摘要、签名和兼容性后再安装；不能仅凭 `npm pack` 成功确认插件安全。

## 6. 企业集成与权限

- Governance 保存逻辑插件 ID、批准版本及 npm 制品引用；Verdaccio 不维护第二份企业资源市场。
- 企业授权分发服务把人员/团队权限映射为受限下载；默认 `$authenticated` 规则不足以表达公司全部细粒度授权，必须结合网关/认证插件做验证。
- npm ACL、运行时 MCP/模型使用权限、Skill 内容访问权限分别处理；撤权后阻止新下载及受管启动，但本地已下载副本不保证追回。
- 7.x 升级前检查 Node、YAML、Bearer Token、旧 secret 与插件兼容性；在备份副本预演。

## 7. 运维与故障定位

| 现象 | 优先检查 |
|---|---|
| 401/403 | Token、`.npmrc` 域名、ACL、认证插件和组映射 |
| 404 | scope、版本、包是否已发布、Uplink 规则 |
| 容器无法写入 | 持久卷所有权、UID/GID、磁盘空间 |
| 代理失败 | DNS、TLS、镜像源、外网控制策略 |
| 多实例版本异常 | 存储插件一致性、并发和缓存；暂停发布并对账 |

监控存储容量、下载延迟、发布失败、外部代理请求与异常账号。备份整个必要状态，在隔离实例恢复、验证 tarball 摘要和认证。

## 8. 验收与官方资料

- [ ] 仅发布账号可发布，分发只读账号无写权限，未授权包不可下载。
- [ ] 私有 scope 不转发到公共源，包摘要与企业目录相符。
- [ ] 版本封禁、凭据撤销、恢复及升级回滚通过；多实例场景另外验证。
- [ ] 与已存在的私有 npm 仓库职责不重复。

官方：[源码与 Releases](https://github.com/verdaccio/verdaccio/releases) ｜ [安装](https://verdaccio.org/docs/installation/) ｜ [Docker](https://verdaccio.org/docs/docker/) ｜ [配置](https://verdaccio.org/docs/configuration/) ｜ [插件](https://www.verdaccio.org/dev/dev-plugins/) ｜ [6→7 迁移](https://verdaccio.org/blog/2026/09/27/verdaccio-6-to-7-migration/)
