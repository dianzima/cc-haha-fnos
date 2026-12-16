"""Render the nginx template: substitute __H5_TOKEN__ with the token (open mode)
or with an empty string (protected mode)."""

import shutil

PLACEHOLDER = "__H5_TOKEN__"


def render(template, token):
    return template.replace(PLACEHOLDER, token or "")


def render_file(template_path, dest_path, token):
    with open(template_path, encoding="utf-8") as f:
        template = f.read()
    # Open 'w' truncates in place: keeps the inode of the bind-mounted file.
    with open(dest_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(render(template, token))


def save_template(src_path, template_path):
    shutil.copyfile(src_path, template_path)


def render_if_template(path, token):
    """Render `path` in place when it still holds the placeholder (no .tpl yet)."""
    try:
        with open(path, encoding="utf-8") as f:
            current = f.read()
    except FileNotFoundError:
        return
    if PLACEHOLDER in current:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(render(current, token))
