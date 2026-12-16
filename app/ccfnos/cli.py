"""Entry point for cmd/*_callback thin bash wrappers: python3 cli.py <install|upgrade|config>."""

import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ccfnos import commands

_COMMANDS = {
    "install": commands.install,
    "upgrade": commands.upgrade,
    "config": commands.config,
}


def main(argv=None, env=None, run=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in _COMMANDS:
        sys.stderr.write("usage: cli.py <install|upgrade|config>\n")
        return 2
    _COMMANDS[argv[0]](dict(os.environ) if env is None else env, run=run or commands.default_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
