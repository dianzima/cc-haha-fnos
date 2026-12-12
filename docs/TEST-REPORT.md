# CC-Haha fnOS 应用测试报告

- 测试日期：2026-12-12
- 测试设备：飞牛 fnOS NAS `<NAS-IP>`（hostname `<hostname>`，Debian 12，内核 6.18.18，x86_64，8 GB 内存，Docker 28.5.2）
- 应用包：`cc-haha-fnos.fpk`（32 MB，未签名调试包）
- 应用名：`cc-haha-fnos`；访问端口：`5288`；镜像：`cc-haha-server:fnos`（1.03 GB）
- 安装方式：`appcenter-cli install-fpk --env ... -v 1`，使用向导环境变量预置端口、令牌、访问地址

## 结论

安装、启动、卸载、重装均成功；H5 工作台、REST API、WebSocket、会话创建、工作区挂载、Browser Use 无头浏览器、桌面端配对串全部可用。
Agent 对话链路已打通，但本实例未配置模型凭据，模型调用按预期返回 `Not logged in · Please run /login`，填入 API Key / 完成 OAuth 后即可对话。

## 用例结果

| # | 用例 | 结果 | 证据 |
|---|---|---|---|
| 1 | fpk 安装 | 通过 | `Installation complete`，三个容器创建成功 |
| 2 | 重复安装 / 卸载 | 通过 | `appcenter-cli uninstall` 清理容器与目录；再次全新安装成功 |
| 3 | 容器编排 | 通过 | server/web/browser 均 `Up`，server 为 `healthy` |
| 4 | 健康检查 | 通过 | `GET /health` → `200 {"status":"ok","serverMode":"remote"}` |
| 5 | H5 首页 / 手机页 | 通过 | `/` 200（18 KB HTML），`/m/` 200 |
| 6 | H5 实际渲染 | 通过 | 无头 Chrome 打开 `/?token=...`，标题 `cc-haha`，侧栏/会话/输入框正常渲染，无资源加载错误 |
| 7 | H5 令牌自动登录 | 通过 | token 写入 localStorage（`cc-haha-h5-token`），页面进入工作台 |
| 8 | 鉴权 | 通过 | 无 token `401`；错误 token `401`；正确 token `200`（`authKind: h5-browser`） |
| 9 | 跨域/反代 | 通过 | 带 `Origin` 请求经 nginx 正常 200 |
| 10 | 主要 REST 接口 | 通过 | sessions/providers/agents/tasks/skills/mcp/workflows/teams/models/doctor/activity-stats/scheduled-tasks 均 200 |
| 11 | 创建会话 | 通过 | `POST /api/sessions` → 201，`workDir=/workspace` |
| 12 | WebSocket | 通过 | `/ws/<id>?token=` 连接、`connected`、`pong` 正常 |
| 13 | Agent 消息链路 | 部分通过（预期） | 收到 `status: thinking`、`init Model: claude-opus-5-5`，随后 `authentication_failed`（未配置凭据） |
| 14 | 工作区挂载/持久化 | 通过 | 写入 `/workspace` 成功，共享目录可见，卸载重装后文件保留 |
| 15 | Browser Use 浏览器 | 通过 | CDP `http://127.0.0.1:9222/json/version` 返回 Chrome/160；实际用其渲染了 H5 页面并截图 |
| 16 | 桌面端配对 | 通过 | `claude-haha server pair` 输出 `cchaha://connect?url=http://<NAS-IP>:5288...#pair=...` |
| 17 | 重启恢复 | 通过 | `docker restart` 后 8 秒内 `/health` 恢复 200 |
| 18 | 资源占用 | 通过 | server 126 MB / web 6 MB / browser 273 MB 内存 |
| 19 | 模型对话 | 未测试（缺少凭据） | 需 API Key、OAuth 或桌面端同步配置 |
| 20 | Computer Use | 不支持 | 无头 Linux 无桌面；`/api/status` 中 `computerUse:false` |
| 21 | IM 接入 | 未配置 | adapters 为空，接口与运行时存在 |
| 22 | Skills / MCP | 空列表 | 接口正常，未安装任何技能/MCP |

## 测试中发现并修复的问题

1. **应用名冲突**：NAS 已存在 `cc-haha`、`cc-haha-dev`，原包名 `cc-haha` 安装被忽略。改用唯一包名 `cc-haha-fnos`，未触碰已有应用和数据。
2. **H5 构建失败**：桌面端引用了被裁剪的 `docs/images/sponsors/*` 赞助商图片。已把该目录（3.2 MB）保留进构建上下文。
3. **CRLF 断行**：Windows 克隆的 shell 脚本为 CRLF，导致镜像内 entrypoint 报 `bash\r`、容器退出 127/2。已将所有脚本规范为 LF，并在 init 中加 `sed -i 's/\r$//'` 兜底。
4. **h5.env 挂载陷阱**：首次安装时文件尚未生成，文件级 bind mount 会被 Docker 建成目录。改为挂载 `${TRIM_PKGVAR}` 目录。
5. **Browser CDP 主机名校验**：Chrome 拒绝 `Host: cc-haha-browser`，Browser Use 无法连接。浏览器容器改为共享 server 的网络命名空间，CDP 走 `127.0.0.1:9222`。
6. **共享网络命名空间下的重建冲突**：升级/重装前先在 `install_init`/`upgrade_init` 执行 `docker compose down`，避免容器名与 netns 冲突。

## 已知限制

- 当前为 `--nosign` 调试包；上架需开发者证书签名。
- headless-shell 缺少中文字体，Browser Use 截图中的中文会显示方框（不影响用户浏览器）。
- 模型凭据未配置；Computer Use 在无头 NAS 上不可用。
- 首次安装需在设备上构建镜像（约 10–13 分钟，依赖网络与构建缓存）。

## 使用方式

```text
浏览器：http://<NAS-IP>:5288/?token=<H5_TOKEN>
手机：  http://<NAS-IP>:5288/
配对：  docker exec -it cc-haha-server claude-haha server pair --public-url http://<NAS-IP>:5288
日志：  docker logs -f cc-haha-server
```

模型配置：在安装向导填写 `ANTHROPIC_BASE_URL/AUTH_TOKEN/MODEL`，或从 cc-haha 桌面端「设置 → 服务端连接」配对后同步配置。
