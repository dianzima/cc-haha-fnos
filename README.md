# cc-haha-fnos

把 [cc-haha](https://github.com/NanmiCoder/cc-haha)（Claude Code 工作台）打包为**飞牛 fnOS** 应用的工程。

服务端、Agent、MCP、Skills、定时任务、Browser Use 全部跑在 NAS 上；浏览器 / 手机直接使用 H5 工作台，也可以用 cc-haha 桌面端通过「服务端连接」远程接入。

> **许可证提示**：上游 cc-haha 采用 [cc-haha Community Source License 1.0](LICENSE)，属于**源码可用（source-available）许可，不是 OSI 认可的开源许可证**。本仓库是它的 fnOS 打包工程，同样遵循该许可：可个人非商业使用、企业内部自用，二次分发须保留来源署名；商业分发/付费服务需先取得上游书面授权。详见 `LICENSE`、`NOTICE`。

## 架构

```
fnOS 应用 cc-haha-fnos（Docker Compose）
├─ cc-haha-server   上游无界面服务端（INSTALL_H5=1，内置 Bun + Node 22 + Claude CLI）
├─ cc-haha-web      nginx 反代：统一 Web/API/WebSocket，剥离 Origin/代理头
└─ cc-haha-browser  headless Chromium（Browser Use），通过固定内网 IP 暴露 CDP
```

- 安装时自动生成 H5 访问令牌（写入工作区 `CC-HAHA-访问信息.txt`），用户无需填写：nginx 对未带凭据的请求自动附带该令牌，桌面入口 `/enter` 自动跳转登录；在飞牛应用中心 → CC-Haha → 设置 →「令牌保护」选「开启」后改为必须带令牌访问（cc-haha 的 H5 令牌设置是 desktop-only，H5 页面里改不了）。向导可选「自动检测本机网络地址」列出局域网/Tailscale 等全部地址。
- 安全提示：默认免令牌访问（nginx 自动附带安装生成的令牌 / `/enter` 免认证跳转），仅适合局域网使用；不要把服务端口直接映射到公网；公网能访问到该端口前（端口映射、公网反代、FN Connect 转发等），务必先在「飞牛应用中心 → CC-Haha → 设置 → 令牌保护」选择「开启」并保存（或加反代鉴权）。
- 应用入口仅管理员可见；项目文件挂在共享目录 `cc-haha-fnos/workspace`。
- 连接方式：H5 浏览器访问为默认方式（浏览器/手机直接打开 `http://<NAS-IP>:<端口>/`）。飞牛应用中心 → CC-Haha → 设置 →「安卓端连接」选「生成」并保存后，自动探测 NAS 全部可用地址（局域网 / Tailscale / EasyTier），为每个地址生成安卓版 cc-haha 扫码连接二维码 PNG + `连接方式说明.txt`（写入共享目录 `CC-HAHA-安卓端连接/`），二维码内容为 `http://<地址>:<端口>/?h5Token=<当前 H5 访问令牌>`（含令牌，勿外传；换令牌后重新保存刷新）。
- H5 浏览器端已解锁管理设置（手机连接、MCP、技能、插件、Agents、记忆、IM 接入），由 `patches/` 对上游固定 commit 打补丁实现；浏览器操控（无 Chromium 组件）、操作电脑（无图形桌面）、语音输入（HTTP 下无麦克风权限）保留锁定并说明原因。安全提示：H5 管理权限放开后，公网能访问到端口前务必先开启令牌保护。
- 支持向导预置 Anthropic 兼容接口（`ANTHROPIC_BASE_URL/AUTH_TOKEN/MODEL`）。

## 构建

服务端镜像由 GitHub Actions 预构建并推送到 GHCR：`ghcr.io/dianzima/cc-haha-fnos:1.0.0`，同时推送到阿里云 ACR 公开仓库：`crpi-jrkr7tzb94ueq9tg.cn-hangzhou.personal.cr.aliyuncs.com/dianzima/cc-haha-fnos:1.0.0`。fnOS 安装包默认引用阿里云 ACR 地址（国内可达更稳），不再在 NAS 上编译。

```bash
# 本地只打包 fpk（需要 fnpack 与图标；prepare.sh 会生成图标）
bash scripts/prepare.sh        # 仅生成图标时也可运行
fnpack build --nosign
```

封装层代码在 `app/ccfnos/`（Python 3 标准库）：`cmd/{install,upgrade,config}_callback` 只是 `exec python3 ${TRIM_APPDEST}/ccfnos/cli.py <cmd>` 的薄壳。单测：`python -m unittest discover -s tests -t .`（开发机离线可跑）。出包前用 `bash scripts/sync-local.sh` 把仓库树同步到 `../cc-haha-fnos/`（保留该目录的 `app/docker/repo`、`sigx`、fpk）。

镜像构建 workflow：`.github/workflows/build-image.yml`（手动触发或推送 `v*` 标签）。上游版本固定为 `NanmiCoder/cc-haha@da8fac8f36d1174343f177bdd45a9189cbd45ca4`。

## 安装到 fnOS

1. 应用中心 → 手动安装 → 选择生成的 `cc-haha-fnos.fpk`。
2. 向导确认 Web 端口与「访问方式」（默认 H5 / 自动检测本机网络地址），可选填外部地址与模型 API；访问令牌自动生成，无需填写。
3. 首次启动在 NAS 上构建镜像（国内镜像已加速，内存建议 ≥4 GB，耗时约 10–13 分钟）。
4. 打开桌面图标进入 H5；手机访问同一地址即可。

```text
浏览器：http://<NAS-IP>:<端口>/?token=<令牌>
手机：  http://<NAS-IP>:<端口>/
配对：  docker exec -it cc-haha-server claude-haha server pair --public-url http://<NAS-IP>:<端口>
```

## 能力与限制

保留：多会话、全局搜索、子 Agent、Agent Teams、Workflow、MCP、Skills、定时任务、用量统计、IM 接入、H5/手机访问、桌面端远程连接。

限制：Computer Use 需要真实桌面（无头 NAS 不支持）；Browser Use 未包含在默认安装中；桌面端原生窗口/终端/宠物不在 H5 中；OAuth 登录需桌面端完成，纯浏览器请用 API Key；手机 App 的「手机连接」网关默认未启用（手机建议直接用浏览器 H5）。

测试记录见 [docs/TEST-REPORT.md](docs/TEST-REPORT.md)。

## 致谢

- [NanmiCoder/cc-haha](https://github.com/NanmiCoder/cc-haha) — Copyright (c) 2026 cc-haha
- 打包与部署脚本由 [dianzima](https://github.com/dianzima) 维护，遵循同一上游许可。
