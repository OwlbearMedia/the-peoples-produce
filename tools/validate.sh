#!/usr/bin/env bash
# Validates every ESPHome node config (esphome/*.yaml) and example
# (esphome/examples/*.yaml) with throwaway secrets, so it runs anywhere without the
# real secrets.yaml or any hardware.
#
#   tools/validate.sh            schema and config validation
#   tools/validate.sh --compile  also build the firmware (checks C++ lambdas)
#
# A node with commented-out blocks between "# BEGIN PLANNED" and "# END PLANNED"
# markers is also validated as <node>.planned.yaml with those blocks enabled, so
# hardware that isn't built yet can't silently break.
#
# Requires uv (https://docs.astral.sh/uv/). ESPHOME_VERSION overrides the pinned version.
set -euo pipefail

ESPHOME_VERSION="${ESPHOME_VERSION:-2026.9.1}"
command="config"
[[ "${1:-}" == "--compile" ]] && command="compile"

root="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> crop profiles up to date"
uv run --quiet "$root/tools/gen_crop_profiles.py" --check

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

# Copy only tracked config, never the real secrets or old build output.
cp -R "$root/esphome/packages" "$root/esphome/examples" "$work/"
cp "$root"/esphome/*.yaml "$work/"
for dir in "$work" "$work/examples"; do
  rm -f "$dir/secrets.yaml"
  cat > "$dir/secrets.yaml" <<EOF
wifi_ssid: "validate"
wifi_password: "validate-password"
fallback_ap_password: "validate-password"
api_encryption_key: "$(openssl rand -base64 32)"
EOF
done

for node in "$work"/*.yaml "$work"/examples/*.yaml; do
  [[ "$(basename "$node")" == "secrets.yaml" ]] && continue
  grep -q "# BEGIN PLANNED" "$node" || continue
  # Inside the markers, strip the first "# " from each line to uncomment it.
  awk '/# BEGIN PLANNED/ { planned = 1; next }
       /# END PLANNED/   { planned = 0; next }
       planned           { sub(/# /, "") }
                         { print }' "$node" > "${node%.yaml}.planned.yaml"
done

status=0
for node in "$work"/*.yaml "$work"/examples/*.yaml; do
  [[ "$(basename "$node")" == "secrets.yaml" ]] && continue
  name="${node#"$work"/}"
  log="$work/$(echo "$name" | tr / _).log"
  echo "==> esphome $command $name"
  if ! uvx --from "esphome==$ESPHOME_VERSION" esphome "$command" "$node" > "$log" 2>&1; then
    cat "$log"
    echo "FAILED: $name"
    status=1
  else
    grep -E "^(WARNING|ERROR)" "$log" || true
    echo "ok: $name"
  fi
done
exit $status
