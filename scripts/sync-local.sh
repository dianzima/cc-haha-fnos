#!/usr/bin/env bash
set -euo pipefail

# Copy the source tree into the local packaging dir (default ../cc-haha-fnos)
# without touching app/docker/repo (built by prepare.sh), sigx/ or the fpk.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DST="${1:-$ROOT/../cc-haha-fnos}"

echo "==> syncing $ROOT -> $DST"
mkdir -p "$DST/app/docker" "$DST/app/ui" "$DST/config"
for d in cmd wizard config app/ccfnos; do
  rm -rf "$DST/$d"
  cp -a "$ROOT/$d" "$DST/$d"
done
find "$DST/cmd" "$DST/app" -name __pycache__ -type d -prune -exec rm -rf {} +
for f in manifest README.md NOTICE LICENSE app/LICENSE app/NOTICE app/ui/config \
         app/docker/docker-compose.yaml app/docker/init.sh app/docker/nginx.conf; do
  cp -f "$ROOT/$f" "$DST/$f"
done
echo "==> done. next: cd $DST && fnpack build"
