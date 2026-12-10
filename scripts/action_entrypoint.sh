#!/usr/bin/env bash
set -euo pipefail

USERNAME="${INPUT_USER:-}"
THEME="${INPUT_THEME:-default}"
MODE="${INPUT_MODE:-daily}"
USER_OPTIONS="${INPUT_OPTIONS:-}"
OUTPUT_PATH="${INPUT_OUTPUT_PATH:-profile/streak.svg}"
TOKEN="${INPUT_TOKEN:-}"

USER_RE='^(?!.*--)[A-Za-z0-9]([A-Za-z0-9-]{0,37}[A-Za-z0-9])?$'
if ! printf '%s' "$USERNAME" | grep -qP "$USER_RE"; then
  echo "Invalid username: $USERNAME" >&2
  exit 1
fi

# build --options combining mode (if non-default) plus user options
OPTS=""
if [ -n "$MODE" ] && [ "$MODE" != "daily" ]; then
  OPTS="mode=${MODE}"
fi
if [ -n "$USER_OPTIONS" ]; then
  if [ -n "$OPTS" ]; then
    OPTS="${OPTS}&${USER_OPTIONS}"
  else
    OPTS="${USER_OPTIONS}"
  fi
fi

mkdir -p "$(dirname "$OUTPUT_PATH")"
cd "${GITHUB_WORKSPACE:-$PWD}"

cmd=(python3 -m commit_streak.cli --user "$USERNAME" --theme "$THEME" --output "$OUTPUT_PATH")
if [ -n "$OPTS" ]; then
  cmd+=(--options "$OPTS")
fi
if [ -n "$TOKEN" ]; then
  cmd+=(--token "$TOKEN")
fi

exec "${cmd[@]}"
