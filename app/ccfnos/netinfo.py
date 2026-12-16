"""Network address detection for the install note and desktop pairing URL.

Mirrors the old shell logic: `ip -4 -o addr show scope global` (with hostname -I
fallback) for access-mode "auto", and the first private IP for pairing.
"""

import re

_PRIVATE_RE = re.compile(r"^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)")
_VPN_IFACE = ("tailscale", "tun", "wg", "zt")
_EXCLUDED_IFACE = ("docker", "br-", "veth", "virbr")


def _excluded(iface):
    return iface == "lo" or iface.startswith(_EXCLUDED_IFACE)


def _label(iface, ip):
    if iface.startswith(_VPN_IFACE):
        label = "异地组网/VPN"
    elif iface.startswith("10."):
        label = ""
    else:
        label = "局域网"
    if _PRIVATE_RE.match(ip):
        return label or "局域网"
    return label or "其他"


def parse_ip_addrs(text):
    """Parse `ip -4 -o addr show scope global` -> [(iface, ip)] excluding docker/lo."""
    out = []
    for line in text.splitlines():
        parts = line.split()
        # e.g. "2: eth0    inet 192.168.3.247/24 brd 192.168.3.255 scope global eth0"
        if len(parts) < 4 or parts[2] != "inet":
            continue
        iface, cidr = parts[1], parts[3]
        if _excluded(iface):
            continue
        ip = cidr.split("/", 1)[0]
        if ip:
            out.append((iface, ip))
    return out


def format_addrs(iface_ips, port):
    lines = []
    for iface, ip in iface_ips:
        lines.append("http://%s:%s/  （%s · %s）" % (ip, port, iface, _label(iface, ip)))
    return "\n".join(lines)


def hostname_ips(text):
    """hostname -I fallback: skip loopback and docker bridge 172.17-31 ranges."""
    return [
        ip for ip in text.split()
        if not (ip.startswith("127.") or re.match(r"^172\.(1[7-9]|2\d|3[01])\.", ip))
    ]


def fallback_addrs(hostname_i_text, port):
    return "\n".join("http://%s:%s/" % (ip, port) for ip in hostname_ips(hostname_i_text))


def list_addrs(run):
    """[(iface, ip, label)] for every usable IPv4 address (docker/lo excluded)."""
    rc, out, _ = run(["ip", "-4", "-o", "addr", "show", "scope", "global"])
    items = [(iface, ip, _label(iface, ip)) for iface, ip in parse_ip_addrs(out)] if rc == 0 else []
    if not items:
        rc2, out2, _ = run(["hostname", "-I"])
        if rc2 == 0:
            items = [("", ip, _label("", ip)) for ip in hostname_ips(out2)]
    return items


def pick_lan_ip(iface_ips, hostname_i_text):
    for _, ip in iface_ips:
        if _PRIVATE_RE.match(ip):
            return ip
    return hostname_i_text.split()[0] if hostname_i_text.split() else ""


def detect_addrs(run, port):
    port = str(port or 5288)
    rc, out, _ = run(["ip", "-4", "-o", "addr", "show", "scope", "global"])
    text = format_addrs(parse_ip_addrs(out), port) if rc == 0 else ""
    if not text:
        rc2, out2, _ = run(["hostname", "-I"])
        if rc2 == 0:
            text = fallback_addrs(out2, port)
    return text


def detect_lan_ip(run):
    rc, out, _ = run(["ip", "-4", "-o", "addr", "show", "scope", "global"])
    rc2, out2, _ = run(["hostname", "-I"])
    return pick_lan_ip(parse_ip_addrs(out) if rc == 0 else [],
                       out2 if rc2 == 0 else "")
