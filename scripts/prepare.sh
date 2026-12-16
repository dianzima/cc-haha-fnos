#!/usr/bin/env bash
set -euo pipefail

# Populate app/docker/repo from upstream cc-haha and generate icons.
# Pinned upstream commit — bump deliberately after testing.
UPSTREAM_COMMIT="da8fac8f36d1174343f177bdd45a9189cbd45ca4"
UPSTREAM_REPO="https://github.com/NanmiCoder/cc-haha"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$ROOT/app/docker/repo"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "==> downloading $UPSTREAM_REPO @ $UPSTREAM_COMMIT"
curl -fsSL "$UPSTREAM_REPO/archive/$UPSTREAM_COMMIT.tar.gz" -o "$TMP/upstream.tgz"
tar -xzf "$TMP/upstream.tgz" -C "$TMP"
SRC="$TMP/cc-haha-$UPSTREAM_COMMIT"

echo "==> staging build context"
rm -rf "$REPO"
mkdir -p "$REPO"
for d in src desktop mobile adapters bin stubs; do
  cp -a "$SRC/$d" "$REPO/"
done
mkdir -p "$REPO/deploy/server"
cp "$SRC/deploy/server/Dockerfile" "$SRC/deploy/server/entrypoint.sh" "$REPO/deploy/server/"
cp "$SRC"/package.json "$SRC"/bun.lock "$SRC"/bunfig.toml \
   "$SRC"/preload.ts "$SRC"/tsconfig.json "$SRC"/LICENSE "$SRC"/NOTICE "$REPO/"

# Desktop H5 imports sponsor artwork from docs/
mkdir -p "$REPO/docs/images"
cp -a "$SRC/docs/images/sponsors" "$REPO/docs/images/"

chmod 0755 "$REPO"/bin/*

# Windows checkouts introduce CRLF; upstream shebang scripts must stay LF.
find "$REPO" -type f \( -name '*.sh' -o -path '*/bin/*' \) -exec sed -i 's/\r$//' {} +

# fnOS patches on top of the pinned upstream commit (H5 management unlock etc.).
echo "==> applying fnOS patches"
for p in "$ROOT"/patches/*.patch; do
  echo "    $(basename "$p")"
  (cd "$REPO" && git apply -p1 "$p")
done

echo "==> generating icons"
mkdir -p "$ROOT/app/ui/images"
openssl base64 -d -A -in "$ROOT/assets/icon_64.png.b64" -out "$ROOT/app/ui/images/icon_64.png"
openssl base64 -d -A -in "$ROOT/assets/icon_256.png.b64" -out "$ROOT/app/ui/images/icon_256.png"
cp "$ROOT/app/ui/images/icon_256.png" "$ROOT/ICON_256.PNG"
cp "$ROOT/app/ui/images/icon_64.png" "$ROOT/ICON.PNG"

echo "==> done. run: cd $(printf '%q' "$ROOT") && fnpack build --nosign"
