"""Callback orchestration for the fnOS package: install / upgrade / config.

All docker interaction goes through the injected `run(args) -> (rc, out, err)`
so every flow is testable without docker or a NAS.
"""

import datetime
import json
import os
import re
import subprocess

from . import netinfo, nginx_render, notes, qr, settings, tokens

APPDEST_FALLBACK = "/var/apps/cc-haha-fnos/target"


def default_run(args):
    try:
        p = subprocess.run(args, capture_output=True, text=True, errors="replace")
    except OSError as e:  # binary missing: behave like a failed command
        return 127, "", str(e)
    return p.returncode, p.stdout, p.stderr


def _sanitize_public_url(value):
    """Keep only [A-Za-z0-9._:/?=&%-], like the old `tr -cd 'A-Za-z0-9._:/?=&%-'`."""
    return re.sub(r"[^A-Za-z0-9._:/?=&%-]", "", value or "")


def _letters(value):
    return re.sub(r"[^a-z]", "", value or "")


def _mode(value, default):
    """Lowercase letters of the form value, or of default when empty (bash `${v:-d} | tr -cd a-z`)."""
    return _letters(value if value else default)


def _resolve_token(wizard_value, env_file, settings_path, make_token):
    token = tokens.sanitize(wizard_value)
    if not token:
        token = tokens.read_env_token(env_file)
    if not token and settings_path:
        token = settings.read_token(settings_path)
    if not token:
        token = make_token()
    return token


def _docker_dir(env):
    return os.path.join(env.get("TRIM_APPDEST") or APPDEST_FALLBACK, "docker")


def _inspect_mount(run, container, dest):
    rc, out, _ = run([
        "docker", "inspect", container, "--format",
        '{{range .Mounts}}{{if eq .Destination "%s"}}{{.Source}}{{end}}{{end}}' % dest,
    ])
    if rc != 0:
        return ""
    for line in out.splitlines():
        if line.strip():
            return line.strip()
    return ""


def _inspect_port(run):
    rc, out, _ = run(["docker", "port", "cc-haha-web", "8080/tcp"])
    if rc != 0:
        return ""
    for line in out.splitlines():
        if ":" in line:
            return line.rsplit(":", 1)[1].strip()
    return ""


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _write_android_qr(workspace, iface_ips, port, token):
    """One QR PNG per detected address (payload: the Android app's LAN connect URL)."""
    out_dir = os.path.join(workspace, notes.ANDROID_QR_DIRNAME)
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):
        if re.match(r"^\d\d-.*\.png$", name):
            os.remove(os.path.join(out_dir, name))
    entries = []
    for idx, (iface, ip, label) in enumerate(iface_ips, 1):
        url = "http://%s:%s/?h5Token=%s" % (ip, port, token)
        filename = "%02d-%s-%s.png" % (idx, label.replace("/", "-"), ip)
        with open(os.path.join(out_dir, filename), "wb") as f:
            f.write(qr.to_png(qr.encode(url)))
        entries.append((filename, url, iface, label))
    _write(os.path.join(out_dir, "连接方式说明.txt"),
           notes.android_connect_note("http://<NAS-IP>:%s/" % port, entries))


def _render_nginx_from_package_template(docker_dir, token, run):
    """Copy the shipped template (nginx.conf) to nginx.conf.tpl, render it in
    place, and restart nginx. No-op when the docker dir is absent."""
    nginx = os.path.join(docker_dir, "nginx.conf")
    if not os.path.isfile(nginx):
        return
    tpl = os.path.join(docker_dir, "nginx.conf.tpl")
    nginx_render.save_template(nginx, tpl)
    nginx_render.render_file(tpl, nginx, token)
    run(["docker", "restart", "cc-haha-web"])


def install(env, run=default_run, make_token=tokens.generate_token):
    pkgvar = env.get("TRIM_PKGVAR") or ""
    if not pkgvar:
        raise RuntimeError("TRIM_PKGVAR is required")
    os.makedirs(pkgvar, exist_ok=True)
    env_file = os.path.join(pkgvar, "h5.env")

    token = _resolve_token(env.get("wizard_h5_token"), env_file, None, make_token)
    public_url = _sanitize_public_url(env.get("wizard_public_url"))

    lines = ["H5_TOKEN=" + token, "H5_PUBLIC_URL=" + public_url]
    for wiz, key in (
        ("wizard_anthropic_base_url", "ANTHROPIC_BASE_URL"),
        ("wizard_anthropic_auth_token", "ANTHROPIC_AUTH_TOKEN"),
        ("wizard_anthropic_model", "ANTHROPIC_MODEL"),
    ):
        if env.get(wiz):
            lines.append(key + "=" + env[wiz])
    _write(env_file, "\n".join(lines) + "\n")
    os.chmod(env_file, 0o600)

    _render_nginx_from_package_template(_docker_dir(env), token, run)

    port = env.get("wizard_service_port") or "5288"
    addrs = ""
    if _mode(env.get("wizard_access_mode"), "h5") == "auto":
        addrs = netinfo.detect_addrs(run, port)

    shares = env.get("TRIM_DATA_SHARE_PATHS") or ""
    workspace = shares.split(":", 1)[0]
    if workspace and os.path.isdir(workspace):
        base = public_url or "http://<NAS-IP>:%s" % port
        if not public_url and addrs:
            base = addrs.splitlines()[0].split(" ")[0].rstrip("/")
        _write(os.path.join(workspace, "CC-HAHA-访问信息.txt"),
               notes.install_note(token, base, addrs))


def upgrade(env, run=default_run, make_token=tokens.generate_token):
    pkgvar = env.get("TRIM_PKGVAR") or ""
    if not pkgvar:
        raise RuntimeError("TRIM_PKGVAR is required")
    os.makedirs(pkgvar, exist_ok=True)

    settings_path = None
    if env.get("TRIM_PKGHOME"):
        settings_path = os.path.join(env["TRIM_PKGHOME"], "claude", "cc-haha", "settings.json")
    token = _resolve_token("", os.path.join(pkgvar, "h5.env"), settings_path, make_token)

    _render_nginx_from_package_template(_docker_dir(env), token, run)


def config(env, run=default_run, make_token=tokens.generate_token, now=None):
    mode = _mode(env.get("wizard_token_mode"), "off")

    # TRIM_* may be missing when run manually; fall back to live containers.
    pkgvar = env.get("TRIM_PKGVAR") or _inspect_mount(run, "cc-haha-server", "/run/fnos")
    if env.get("TRIM_PKGHOME"):
        claude_dir = os.path.join(env["TRIM_PKGHOME"], "claude")
    else:
        claude_dir = _inspect_mount(run, "cc-haha-server", "/home/cchaha/.claude")
    shares = env.get("TRIM_DATA_SHARE_PATHS") or _inspect_mount(run, "cc-haha-server", "/workspace")
    port = env.get("TRIM_SERVICE_PORT") or _inspect_port(run)
    if not pkgvar:
        raise RuntimeError("cannot resolve PKGVAR")
    if not claude_dir:
        raise RuntimeError("cannot resolve CLAUDE_DIR")
    if not port:
        raise RuntimeError("cannot resolve SERVICE_PORT")

    env_file = os.path.join(pkgvar, "h5.env")
    settings_path = os.path.join(claude_dir, "cc-haha", "settings.json")
    workspace = shares.split(":", 1)[0] if shares else ""
    os.makedirs(pkgvar, exist_ok=True)
    os.makedirs(os.path.dirname(settings_path), exist_ok=True)

    token = _resolve_token(env.get("wizard_h5_token"), env_file, settings_path, make_token)

    tokens.update_env_token(env_file, token)
    os.chmod(env_file, 0o600)

    try:
        settings.set_token(settings_path, token)
    except Exception:  # match the old `python3 ... || true`
        pass

    docker_dir = _docker_dir(env)
    nginx = os.path.join(docker_dir, "nginx.conf")
    tpl = os.path.join(docker_dir, "nginx.conf.tpl")
    inject = "" if mode == "on" else token
    if os.path.isfile(tpl):
        nginx_render.render_file(tpl, nginx, inject)
    else:
        nginx_render.render_if_template(nginx, inject)

    has_workspace = workspace and os.path.isdir(workspace)
    if has_workspace:
        text = notes.config_note_protected(port, token) if mode == "on" else notes.config_note_open(port)
        _write(os.path.join(workspace, "CC-HAHA-访问信息.txt"), text)

        if _mode(env.get("wizard_pair_mode"), "off") == "on":
            lan_ip = netinfo.detect_lan_ip(run) or "<NAS-IP>"
            base_url = "http://%s:%s" % (lan_ip, port)
            rc, out, _ = run([
                "docker", "exec", "cc-haha-server", "claude-haha", "server", "pair",
                "--public-url", base_url, "--json", "--no-qr",
            ])
            uri = ""
            if rc == 0:
                try:
                    uri = json.loads(out).get("connectUri", "")
                except ValueError:
                    uri = ""
            stamp = now or datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            pair_txt = notes.pair_note(uri, stamp) if uri else notes.pair_fail_note()
            _write(os.path.join(workspace, "CC-HAHA-桌面端配对.txt"), pair_txt)

    if has_workspace and _mode(env.get("wizard_qr_mode"), "off") == "on":
        _write_android_qr(workspace, netinfo.list_addrs(run), port, token)

    run(["docker", "restart", "cc-haha-web"])
    run(["docker", "restart", "cc-haha-server"])
