#!/bin/zsh

# macOS/Linux source-development entry point (Windows uses run.ps1). It
# intentionally uses a different authority root from the installed product so
# both can run on the same machine.
set -euo pipefail

PROJECT_DIR="${0:A:h}"
VENV_DIR="$PROJECT_DIR/.venv312"
PYTHON="$VENV_DIR/bin/python"
DEV_DATA_DIR="${SENTRIFACE_DEV_DATA_DIR:-$HOME/Library/Application Support/SentriFace-Dev}"
DEFAULT_DEV_DATA_DIR="$HOME/Library/Application Support/SentriFace-Dev"
PRODUCTION_DATA_DIR="$HOME/Library/Application Support/SentriFace"
LINUX_PRODUCTION_DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/sentriface"
MODE="${1:-dev}"

usage() {
  cat <<'EOF'
Usage: ./run.sh [dev|onnx|desktop|models|reset|help] [--profile civilian|defence] [options]

  dev     Start the synthetic, no-model source runtime (default).
  desktop Open the synthetic runtime in the opt-in desktop window (unreleased).
  onnx    Start the real ONNX source runtime using this development authority.
  models  Install operator-supplied models into this development authority.
  reset   Remove only this development authority after an explicit confirmation.

  --profile civilian|defence
          With dev, onnx or desktop, simulate that application profile in this
          unlicensed source runtime. Omit it to keep the existing behaviour.
          No licence is issued, activated or changed.

Set SENTRIFACE_DEV_DATA_DIR to use a different development authority. It must
not be the installed-product SentriFace data directory.
EOF
}

if [[ "$DEV_DATA_DIR:A" == "$PRODUCTION_DATA_DIR:A" || "$DEV_DATA_DIR:A" == "$LINUX_PRODUCTION_DATA_DIR:A" ]]; then
  print -u2 "Refusing to use the installed-product data directory for source development."
  exit 2
fi

case "$MODE" in
  help|-h|--help)
    usage
    exit 0
    ;;
  dev|onnx|desktop|models|reset)
    if (( $# > 0 )); then shift; fi
    ;;
  *)
    print -u2 "Unknown source-development mode: $MODE"
    usage >&2
    exit 2
    ;;
esac

# Development profile selection (#242). The backend repeats every check and
# refuses packaged or licensing-enforced runtimes.
DEVELOPMENT_PROFILE=""
typeset -a FORWARDED_ARGS=()
PROFILE_SEEN=0
while (( $# > 0 )); do
  case "$1" in
    --profile|--profile=*)
      if [[ "$MODE" != "dev" && "$MODE" != "onnx" && "$MODE" != "desktop" ]]; then
        print -u2 -r -- "--profile applies only to dev, onnx and desktop."
        exit 2
      fi
      if (( PROFILE_SEEN )); then
        print -u2 -r -- "Specify --profile only once."
        exit 2
      fi
      PROFILE_SEEN=1
      if [[ "$1" == "--profile" ]]; then
        if (( $# < 2 )); then
          print -u2 -r -- "--profile requires civilian or defence."
          exit 2
        fi
        DEVELOPMENT_PROFILE="${2:l}"
        shift 2
      else
        DEVELOPMENT_PROFILE="${${1#--profile=}:l}"
        shift
      fi
      if [[ "$DEVELOPMENT_PROFILE" != "civilian" && "$DEVELOPMENT_PROFILE" != "defence" ]]; then
        print -u2 -r -- "Unknown development profile: ${DEVELOPMENT_PROFILE:-<empty>}. Use civilian or defence."
        usage >&2
        exit 2
      fi
      ;;
    *)
      FORWARDED_ARGS+=("$1")
      shift
      ;;
  esac
done
set -- "${FORWARDED_ARGS[@]}"
typeset -a PROFILE_ARGS=()
if [[ -n "$DEVELOPMENT_PROFILE" ]]; then
  PROFILE_ARGS=(--development-profile "$DEVELOPMENT_PROFILE")
fi

if [[ "$MODE" == "reset" ]]; then
  if [[ "$DEV_DATA_DIR:A" != "$DEFAULT_DEV_DATA_DIR:A" ]]; then
    print -u2 "For safety, reset is available only for the default SentriFace-Dev data directory."
    print -u2 "Remove a custom SENTRIFACE_DEV_DATA_DIR only after independently verifying its path."
    exit 2
  fi
  if [[ "${1:-}" != "--yes" ]]; then
    print "This removes only: $DEV_DATA_DIR"
    print -n "Type RESET-DEV to continue: "
    read -r confirmation
    [[ "$confirmation" == "RESET-DEV" ]] || { print "Development reset cancelled."; exit 0; }
  fi
  RESET_PYTHON="$PYTHON"
  if [[ ! -x "$RESET_PYTHON" ]]; then
    RESET_PYTHON="$(command -v python3.12 || command -v python3 || true)"
  fi
  if [[ -z "$RESET_PYTHON" ]] || ! "$RESET_PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)' >/dev/null 2>&1; then
    print -u2 "SentriFace source development/reset currently requires Python 3.12."
    exit 2
  fi
  if [[ "$OSTYPE" == linux* ]]; then
    "$RESET_PYTHON" "$PROJECT_DIR/scripts/reset_macos_dev_authority.py" "$DEV_DATA_DIR" --linux-source
  else
    "$RESET_PYTHON" "$PROJECT_DIR/scripts/reset_macos_dev_authority.py" "$DEV_DATA_DIR"
  fi
  print "Removed SentriFace source-development data: $DEV_DATA_DIR"
  exit 0
fi

cd "$PROJECT_DIR"

if [[ -e "$VENV_DIR" && ! -x "$PYTHON" ]]; then
  print -u2 "The repository virtual environment is incomplete: $VENV_DIR"
  print -u2 "Remove that virtual environment and run ./run.sh again."
  exit 2
fi

if [[ ! -x "$PYTHON" ]]; then
  for candidate in python3.12 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)' >/dev/null 2>&1; then
        "$candidate" -m venv "$VENV_DIR"
        break
      fi
    fi
  done
fi

if [[ ! -x "$PYTHON" ]]; then
  print -u2 "SentriFace source development requires Python 3.12. Install one, then run ./run.sh again."
  exit 1
fi

if ! "$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)' >/dev/null 2>&1; then
  print -u2 "The repository virtual environment must use Python 3.12: $PYTHON"
  exit 2
fi

DEPENDENCY_FINGERPRINT="$(cat pyproject.toml requirements-release.lock | shasum -a 256 | awk '{print $1}')"
FINGERPRINT_FILE="$VENV_DIR/.sentriface-dependencies.sha256"
if [[ ! -f "$FINGERPRINT_FILE" ]] \
  || [[ "$(<"$FINGERPRINT_FILE")" != "$DEPENDENCY_FINGERPRINT" ]] \
  || ! "$PYTHON" -c 'import cv2, onnxruntime, pytest, sentriface, sqlcipher3' >/dev/null 2>&1; then
  print "Installing or updating repository development dependencies..."
  "$PYTHON" -m pip install -c requirements-release.lock -e ".[test]"
  print -r -- "$DEPENDENCY_FINGERPRINT" > "$FINGERPRINT_FILE"
fi

print "SentriFace source mode: $MODE"
if [[ -n "$DEVELOPMENT_PROFILE" ]]; then
  print "Development profile: $DEVELOPMENT_PROFILE (simulated; licensing is not enforced and no licence is issued or changed)"
elif [[ "$MODE" == "dev" || "$MODE" == "onnx" || "$MODE" == "desktop" ]]; then
  print "Development profile: not selected (existing unlicensed behaviour)"
fi
print "Source-development data: $DEV_DATA_DIR"
INSTALLED_DATA_DIR="$PRODUCTION_DATA_DIR"
if [[ "$OSTYPE" == linux* ]]; then
  INSTALLED_DATA_DIR="$LINUX_PRODUCTION_DATA_DIR"
fi
print "Installed-product data remains separate: $INSTALLED_DATA_DIR"

case "$MODE" in
  dev)
    exec "$PYTHON" -m sentriface.ui --runtime dev --data-dir "$DEV_DATA_DIR" "${PROFILE_ARGS[@]}" "$@"
    ;;
  onnx)
    exec "$PYTHON" -m sentriface.ui --runtime onnx --allow-unpackaged-source-onnx --data-dir "$DEV_DATA_DIR" "${PROFILE_ARGS[@]}" "$@"
    ;;
  desktop)
    exec "$PYTHON" "$PROJECT_DIR/scripts/desktop_dev.py" --data-dir "$DEV_DATA_DIR" "${PROFILE_ARGS[@]}" "$@"
    ;;
  models)
    exec "$PYTHON" -m sentriface.model_setup --models-dir "$DEV_DATA_DIR/models" "$@"
    ;;
esac
