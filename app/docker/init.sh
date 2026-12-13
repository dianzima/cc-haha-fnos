#!/bin/sh
set -e

# Seed H5 access settings on first start so the browser UI can be used on the NAS
# without a desktop client. Later changes made in the UI are preserved.
CONFIG_DIR="${CLAUDE_CONFIG_DIR:-/home/cchaha/.claude}"
SETTINGS="$CONFIG_DIR/cc-haha/settings.json"

if [ -f /run/fnos/h5.env ]; then
  set -a
  . /run/fnos/h5.env
  set +a
fi

# Pairing strings and QR codes should advertise the NAS URL, not the
# container-internal address.
if [ -n "${H5_PUBLIC_URL:-}" ]; then
  export CC_HAHA_PUBLIC_URL="$H5_PUBLIC_URL"
fi

if [ ! -f "$SETTINGS" ] && [ -n "${H5_TOKEN:-}" ]; then
  mkdir -p "$CONFIG_DIR/cc-haha"
  ESCAPED_URL=$(printf '%s' "${H5_PUBLIC_URL:-}" | sed 's/["\\]//g')
  cat > "$SETTINGS" <<EOF
{
  "h5Access": {
    "enabled": true,
    "token": "${H5_TOKEN}",
    "allowedOrigins": [],
    "publicBaseUrl": "${ESCAPED_URL}"
  }
}
EOF
  chmod 600 "$SETTINGS"
fi

# Upstream tarball may lose exec bits on bin/ scripts; restore them.
chmod +x /app/bin/claude-haha /app/bin/cc-haha 2>/dev/null || true

# Guard against CRLF line endings that break the upstream bash entrypoint.
sed -i 's/\r$//' /usr/local/bin/cc-haha-entrypoint.sh 2>/dev/null || true
exec /bin/bash /usr/local/bin/cc-haha-entrypoint.sh "$@"
