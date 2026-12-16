"""H5 access token helpers and h5.env read/update (env-file format)."""

import secrets
import string

ALPHABET = string.ascii_letters + string.digits


def sanitize(value):
    """Keep only [A-Za-z0-9_-], like `tr -cd 'A-Za-z0-9_-'`."""
    return "".join(c for c in (value or "") if c.isascii() and (c.isalnum() or c in "_-"))


def generate_token(length=32):
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def read_env_value(text, key):
    prefix = key + "="
    for line in text.splitlines():
        if line.startswith(prefix):
            return sanitize(line[len(prefix):])
    return ""


def read_env_token(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return read_env_value(f.read(), "H5_TOKEN")
    except OSError:
        return ""


def update_env_token(path, token):
    """Replace the H5_TOKEN line (all occurrences, like sed s///) or append it."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        lines = []
    replaced = False
    out = []
    for line in lines:
        if line.startswith("H5_TOKEN="):
            out.append("H5_TOKEN=" + token)
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append("H5_TOKEN=" + token)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
