"""Human-readable notes written to the workspace share."""

_DESKTOP_HINT = (
    "桌面端连接（管理 MCP / 技能 / 插件 / Agents / 记忆 / IM 等，H5 里这些只读）："
    "飞牛应用中心 → CC-Haha → 设置 → 「生成桌面端配对串」选「生成」并保存，"
    "配对串写入共享目录 CC-HAHA-桌面端配对.txt（5 分钟内有效），"
    "在 cc-haha 桌面端「设置 → 服务端连接」粘贴即可。"
)


def install_note(token, base, addrs):
    lines = [
        "CC-Haha 已安装。",
        "",
        "浏览器/手机直接打开（无需令牌）：%s/" % base,
        "桌面图标：自动登录。",
    ]
    if addrs:
        lines.append("检测到的本机访问地址（任选其一）：")
        lines.append(addrs)
        lines.append("")
    lines += [
        "",
        "访问令牌：%s" % token,
        "",
        "从 cc-haha 桌面端连接（可管理模型供应商 / MCP / 技能 / 插件 / Agents / 记忆 / IM 等，H5 里这些只读）：",
        "飞牛应用中心 → CC-Haha → 设置 → 「生成桌面端配对串」选「生成」并保存，",
        "配对串会写入本目录 CC-HAHA-桌面端配对.txt（5 分钟内有效），",
        "在桌面端「设置 → 服务端连接」粘贴即可。",
        "（命令行等价：docker exec -it cc-haha-server claude-haha server pair --public-url %s）" % base,
        "",
        "安卓 App 连接：飞牛应用中心 → CC-Haha → 设置 → 「安卓端连接」选「生成」并保存，",
        "按自动探测到的每个地址生成二维码 PNG，写入本目录 CC-HAHA-安卓端连接/，用安卓版 cc-haha 首页扫码即可。",
        "",
        "说明：",
        "- 项目文件位于本共享目录，容器内路径为 /workspace。",
        "- Computer Use 需要桌面环境，NAS 无头运行时不支持；Browser Use 可用。",
        "- 默认无需令牌，仅适合可信局域网或 Tailscale / EasyTier 等私密异地组网。",
        "- 公网开放该端口前（端口映射、公网反代、FN Connect 转发等），务必先在「飞牛应用中心 → CC-Haha → 设置 → 令牌保护」选择「开启」并保存。",
    ]
    return "\n".join(lines) + "\n"


def config_note_open(port):
    return (
        "CC-Haha 令牌保护已关闭（局域网内直接访问，无需令牌）。\n\n"
        "浏览器/手机直接打开：http://<NAS-IP>:%s/\n"
        "桌面图标：自动登录。\n" % port
    ) + "\n" + _DESKTOP_HINT + "\n"


def config_note_protected(port, token):
    return (
        "CC-Haha 已开启令牌保护。\n\n"
        "浏览器/手机访问：http://<NAS-IP>:%s/?token=%s\n"
        "（端口以实际安装端口为准）\n" % (port, token)
    ) + "\n" + _DESKTOP_HINT + "\n"


def pair_note(uri, now):
    return (
        "CC-Haha 桌面端「服务端连接」配对串（5 分钟内有效，只能用一次）\n"
        "生成时间：%s\n\n"
        "打开 cc-haha 桌面端（Windows / Mac）→ 设置 → 服务端连接 → 粘贴下面这一整行：\n\n"
        "%s\n\n"
        "配对成功后即可在桌面端管理：模型供应商、MCP、技能、插件、Agents、记忆、IM 接入、浏览器操控等（H5 里这些是锁定的，只能看不能改）。\n"
        "如果过期或已被使用：到「飞牛应用中心 → CC-Haha → 设置」把「生成桌面端配对串」重新选「生成」并保存，会刷新本文件。\n"
        % (now, uri)
    )


ANDROID_QR_DIRNAME = "CC-HAHA-安卓端连接"


def android_connect_note(default_url, entries):
    """entries: [(filename, url, iface, label)] — one per detected address."""
    lines = [
        "CC-Haha 连接方式（飞牛应用中心 → CC-Haha → 设置 → 「安卓端连接」生成）",
        "",
        "默认方式：H5 浏览器访问（推荐）",
        "  浏览器直接打开：%s" % default_url,
        "  （令牌保护开启时需要输入访问令牌，见应用设置「访问令牌」或 CC-HAHA-访问信息.txt）",
        "",
        "安卓 App（cc-haha 安卓版）连接：打开 App → 首页扫码，扫描本目录中的二维码 PNG：",
    ]
    for filename, url, iface, label in entries:
        where = "%s · %s" % (iface, label) if iface else label
        lines.append("  %s   %s   （%s）" % (filename, url, where))
    lines += [
        "",
        "说明：",
        "- 每个地址一个二维码，内容为 http://<地址>:<端口>/?h5Token=<当前 H5 访问令牌>；手机选与它网络互通的地址扫（同一局域网，或已连接 Tailscale / EasyTier 等组网）。",
        "- 二维码内嵌访问令牌，请勿外传；在「访问令牌」里更换令牌后，再保存一次本设置即可刷新二维码。",
        "- 安卓 App 也可以手动输入上面的地址与令牌。",
    ]
    return "\n".join(lines) + "\n"


def pair_fail_note():
    return "生成配对串失败：请确认 cc-haha-server 容器正在运行后，到「飞牛应用中心 → CC-Haha → 设置」重新保存一次。\n"
