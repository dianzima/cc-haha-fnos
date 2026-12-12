# 应用中心提交材料

## 基本信息

| 项 | 值 |
|---|---|
| 应用名（包名） | `cc-haha-fnos` |
| 显示名称 | CC-Haha |
| 版本 | 1.0.0 |
| 分类 | 开发工具 / AI 助手 |
| 平台 | x86_64（暂不提交 ARM） |
| 最低系统 | fnOS 1.2.1200 |
| 服务端口 | 安装时选择，默认 5288 |
| 内存建议 | ≥ 4 GB |
| 镜像 | `ghcr.nju.edu.cn/dianzima/cc-haha-fnos:1.0.0`（GHCR 公开镜像，国内镜像缓存） |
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
- 应用入口仅管理员可见；访问令牌由安装向导设置。
- 首次安装需拉取约 1 GB 服务端镜像，需要外网。
- 不含模型凭据，需用户自行配置 API Key。

## 审核测试步骤

1. 安装应用，向导设置端口（如 5288）和访问令牌（16–64 位）。
2. 打开桌面入口，或访问 `http://<NAS-IP>:<端口>/?token=<令牌>`，应进入 cc-haha H5 工作台。
3. 设置 → 配置模型供应商（Anthropic 兼容接口），新建会话发送消息，应得到模型回复。
4. 验证工作区：共享目录 `cc-haha-fnos/workspace` 中的文件应在会话中可见、可写。
5. 重启应用后，H5、工作区和 Browser Use 应恢复。
6. 卸载后重装：应用数据与共享目录按平台默认策略保留。

## 安全说明

- 入口仅管理员可见；H5 必须携带令牌，未携带返回 401。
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
