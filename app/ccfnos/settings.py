"""cc-haha settings.json: pin the plaintext H5 token in h5Access.token."""

import json
import re

_TOKEN_RE = re.compile(r'"token"\s*:\s*"([A-Za-z0-9_-]*)"')


def read_token(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return ""
    m = _TOKEN_RE.search(text)
    return m.group(1) if m else ""


def set_token(path, token):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    h5 = data.get("h5Access")
    if not isinstance(h5, dict):
        h5 = {}
    h5["enabled"] = True
    h5["token"] = token
    h5.setdefault("allowedOrigins", [])
    data["h5Access"] = h5
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
