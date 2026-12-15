# 应用中心提交材料

## 基本信息

| 项 | 值 |
|---|---|
| 应用名（包名） | `cc-haha-fnos` |
| 显示名称 | CC-Haha |
| 版本 | 1.0.2 |
| 分类 | 开发工具 / AI 助手 |
| 平台 | x86_64（暂不提交 ARM） |
| 最低系统 | fnOS 1.2.1200 |
| 服务端口 | 安装时选择，默认 5288 |
| 内存建议 | ≥ 4 GB |
| 镜像 | `crpi-jrkr7tzb94ueq9tg.cn-hangzhou.personal.cr.aliyuncs.com/dianzima/cc-haha-fnos:1.0.0`（阿里云 ACR 公开镜像，国内直连；GHCR 备份 `ghcr.io/dianzima/cc-haha-fnos:1.0.0`） |
| 源码 | https://github.com/dianzima/cc-haha-fnos |
| 上游 | https://github.com/NanmiCoder/cc-haha |

## 简介

把 cc-haha（Claude Code 工作台）搬到飞牛 NAS：多会话、子 Agent、Agent Teams、Workflow 编排、MCP、技能、定时任务与 IM 接入，浏览器/手机直接用 H5，也可用 cc-haha 桌面端远程连接。

## 功能列表

- 多会话工作台与全局搜索
- 子 Agent、Agent Teams、动态 Workflow
- MCP / Skills / 插件管理
- 定时任务、用量统计、模型请求追踪
- H5 / 手机浏览器访问；桌面端远程配对
- 模型 Provider：Anthropic 兼容 API（向导填写）或桌面端同步

## 已知限制（需在商店描述中注明）

- Computer Use 需要真实桌面，NAS 无头环境不支持。
- Browser Use 未随默认安装启用（避免额外 600 MB 浏览器镜像）。
- 手机 App 的「手机连接」网关未启用，手机请使用浏览器 H5。
- H5 里 MCP、技能、插件、Agents、记忆、IM 接入、浏览器操控等设置为只读（上游设计）；需用 cc-haha 桌面端「服务端连接」连到 NAS 修改：在飞牛应用中心 → CC-Haha → 设置 →「生成桌面端配对串」选「生成」并保存，把共享目录 `CC-HAHA-桌面端配对.txt` 中的 `cchaha://connect?...` 整行粘贴到桌面端「设置 → 服务端连接」（5 分钟内有效）。
- 应用入口仅管理员可见；默认免令牌（nginx 自动附带安装时生成的随机令牌，仅限可信局域网），可在 fnOS 应用设置中开启令牌保护。
- 首次安装需拉取约 1 GB 服务端镜像，需要外网。
- 不含模型凭据，需用户自行配置 API Key。

## 审核测试步骤

1. 安装应用，向导确认端口（如 5288）与访问方式（默认 H5）。访问令牌自动生成，无需填写。
2. 点击桌面图标应自动登录进入 cc-haha H5 工作台（入口经 `/enter` 带令牌跳转）；手机/浏览器直接访问 `http://<NAS-IP>:<端口>/` 即可进入，无需填写令牌（令牌见工作区 `CC-HAHA-访问信息.txt`）。
   （可选）进入飞牛应用中心 → CC-Haha → 设置 →「令牌保护」选「开启」并保存，等待容器重启后不带令牌访问应返回 401；访问 `/?token=<新令牌>` 应恢复 200。
3. 设置 → 配置模型供应商（Anthropic 兼容接口），新建会话发送消息，应得到模型回复。
4. 验证工作区：共享目录 `cc-haha-fnos/workspace` 中的文件应在会话中可见、可写。
5. 重启应用后，H5、工作区和 Browser Use 应恢复。
6. 卸载后重装：应用数据与共享目录按平台默认策略保留。

## 安全说明

- 入口仅管理员可见；默认由 nginx 为无凭据请求自动附带安装时生成的随机令牌（用户无需填写，免令牌访问仅适合可信局域网）。公网能访问到该端口前（端口映射、公网反代、FN Connect 转发等），务必先在「飞牛应用中心 → CC-Haha → 设置 → 令牌保护」选择「开启」并保存（或加反代鉴权 / 改用 fnOS 统一网关）；开启后客户端必须携带有效令牌，否则返回 401。
- 容器以非 root 的 `cchaha` 用户运行（PUID/PGID 映射到应用用户）。
- 不内置任何模型凭据、密钥或第三方账号。

## 许可与署名

本应用基于 cc-haha（Copyright (c) 2026 cc-haha），遵循 **cc-haha Community Source License 1.0**（源码可用，非 OSI 开源许可）。分发保留上游 LICENSE 与 NOTICE。上架前请确认上游对应用中心分发的书面许可；商业分发需上游授权。

## 截图

- `screenshots/01-desktop.png` — 桌面 H5 工作台
- `screenshots/02-mobile.png` — 手机浏览器界面

## 签名与提交（待办）

```bash
openssl req -new -newkey rsa:2048 -nodes -keyout developer.key -out developer.csr \
  -subj "/CN=fnOS Development/O=fnOS/OU=P1"
# 开发者中心上传 developer.csr，下载 developer.crt
fnpack cert import -key ./developer.key -crt ./developer.crt
fnpack build            # 生成签名包
```

签名包与上述材料准备好后，在开发者中心创建应用、上传 `.fpk`、填写审核说明并提交。
