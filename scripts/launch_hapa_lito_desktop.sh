#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${HAPA_LITO_PORT:-8759}"
HOST="${HAPA_LITO_HOST:-127.0.0.1}"
LOG_DIR="$ROOT/data"
LOG_FILE="$LOG_DIR/desktop-server-$PORT.log"
ERROR_LOG_FILE="$LOG_DIR/desktop-server-$PORT.err.log"
DERIVED_DATA="$ROOT/DerivedData"
APP_PATH="$DERIVED_DATA/Build/Products/Debug/HapaLiTo.app"
LITO_REPO="${HAPA_LITO_ML_LITO_PATH:-$HOME/Desktop/ml-lito}"
DOWNLOAD_DIR="${HAPA_LITO_DOWNLOAD_DIR:-$ROOT/artifacts/lito}"

mkdir -p "$LOG_DIR"

is_listening() {
  curl -fsS "http://$HOST:$PORT/health" >/dev/null 2>&1
}

ensure_xcode_project() {
  if [[ ! -d "$ROOT/HapaLiTo.xcodeproj" ]]; then
    if ! command -v xcodegen >/dev/null 2>&1; then
      echo "xcodegen is required. Install it with: brew install xcodegen" >&2
      exit 1
    fi
    (cd "$ROOT" && xcodegen generate)
  fi
}

build_app_if_needed() {
  ensure_xcode_project
  if [[ ! -d "$APP_PATH" || "${HAPA_LITO_REBUILD_APP:-0}" == "1" ]]; then
    DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}" \
      xcodebuild \
        -project "$ROOT/HapaLiTo.xcodeproj" \
        -scheme HapaLiToApp \
        -configuration Debug \
        -destination 'platform=macOS' \
        -derivedDataPath "$DERIVED_DATA" \
        CODE_SIGNING_ALLOWED=NO \
        build
  fi
}

start_backend_if_needed() {
  if is_listening; then
    echo ".hapaLiTo backend already online at http://$HOST:$PORT"
    return
  fi

  if [[ "${HAPA_LITO_BACKEND_FOREGROUND:-0}" == "1" ]]; then
    echo "Starting .hapaLiTo backend at http://$HOST:$PORT"
    exec "$ROOT/scripts/run_hapa_lito_backend_agent.sh"
  fi

  echo "Starting .hapaLiTo backend in Terminal"
  /usr/bin/osascript - \
    "$ROOT" \
    "$PORT" \
    "$HOST" \
    "$LITO_REPO" \
    "$DOWNLOAD_DIR" \
    "$ROOT/scripts/launch_hapa_lito_desktop.sh" <<'APPLESCRIPT'
on run argv
  set rootPath to item 1 of argv
  set portValue to item 2 of argv
  set hostValue to item 3 of argv
  set litoPath to item 4 of argv
  set downloadPath to item 5 of argv
  set launcherPath to item 6 of argv
  set commandText to "cd " & quoted form of rootPath & " && HAPA_LITO_BACKEND_FOREGROUND=1 HAPA_LITO_PORT=" & quoted form of portValue & " HAPA_LITO_HOST=" & quoted form of hostValue & " HAPA_LITO_ML_LITO_PATH=" & quoted form of litoPath & " HAPA_LITO_DOWNLOAD_DIR=" & quoted form of downloadPath & " " & quoted form of launcherPath
  tell application "Terminal"
    activate
    do script commandText
  end tell
end run
APPLESCRIPT

  deadline=$((SECONDS + ${HAPA_LITO_LAUNCH_TIMEOUT_SECONDS:-90}))
  until is_listening; do
    if (( SECONDS > deadline )); then
      echo "Backend did not become healthy. Log tail:" >&2
      tail -120 "$LOG_FILE" >&2 || true
      tail -120 "$ERROR_LOG_FILE" >&2 || true
      exit 1
    fi
    sleep 1
  done
}

if [[ "${HAPA_LITO_BACKEND_FOREGROUND:-0}" == "1" ]]; then
  start_backend_if_needed
fi

build_app_if_needed
start_backend_if_needed
open "$APP_PATH"
echo "Opened $APP_PATH"
echo "Backend: http://$HOST:$PORT"
