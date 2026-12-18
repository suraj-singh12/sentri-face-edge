#!/bin/zsh
set -euo pipefail
umask 077

checkout="${0:A:h}"
data="$checkout/data"
evaluation="$data/phase2"
data_dir="$evaluation/library"
model_cache="$evaluation/models"
marker="$evaluation/.sentriface-phase2"
port=8767
offline=()
prepare_only=0
reset=0

usage() {
  print "Usage: ./run-phase2.command [--offline] [--prepare] [--port PORT]"
  print "Stop SentriFace with Control-C. Use ./run-phase2.command --reset to remove its library."
}

while (( $# )); do
  case "$1" in
    --offline) offline=(--offline); export PIP_NO_INDEX=1 ;;
    --prepare) prepare_only=1 ;;
    --reset) reset=1 ;;
    --port)
      if (( $# < 2 )) || [[ "$2" != <1-65535> ]]; then
        usage >&2
        exit 2
      fi
      port="$2"
      shift ;;
    --help|-h) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
  shift
done

mac_product="$HOME/Library/Application Support/SentriFace"
linux_product="${XDG_DATA_HOME:-$HOME/.local/share}/sentriface"
for product in "${mac_product:A}" "${linux_product:A}"; do
  if [[ "$evaluation" == "$product" || "$evaluation" == "$product/"* || "$product" == "$evaluation/"* ]]; then
    print -u2 "Phase 2 requires a checkout outside the installed-product data directory."
    exit 2
  fi
done
for candidate_path in "$data" "$evaluation" "$data_dir" "$model_cache" "$marker"; do
  if [[ -L "$candidate_path" || ( -e "$candidate_path" && ! -O "$candidate_path" ) ]]; then
    print -u2 "Refusing an unsafe Phase 2 path: $candidate_path"
    exit 2
  fi
done
if [[ -e "$evaluation" && ! -f "$marker" ]]; then
  print -u2 "Phase 2 requires its own new or previously initialized evaluation directory: $evaluation"
  exit 2
fi
if (( reset )); then
  if [[ ! -f "$marker" || ! -x "$checkout/.venv312/bin/python" ]]; then
    print -u2 "No initialized Phase 2 development authority was found."
    exit 2
  fi
  print "This removes only: $data_dir"
  print -n "Type RESET-PHASE2 to continue: "
  read -r confirmation
  [[ "$confirmation" == "RESET-PHASE2" ]] || exit 0
  reset_options=(--phase2)
  if [[ "$OSTYPE" == linux* ]]; then
    reset_options+=(--linux-source)
  fi
  exec "$checkout/.venv312/bin/python" "$checkout/scripts/reset_macos_dev_authority.py" "$data_dir" "${reset_options[@]}"
fi
mkdir -p -- "$evaluation"
: > "$marker"

python=""
for candidate in "$checkout/.venv312/bin/python" python3.12 python3; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))'; then
    python="$candidate"
    break
  fi
done
if [[ -z "$python" ]]; then
  print -u2 "Python 3.12 is required for the checkout-local development environment."
  exit 2
fi

"$python" "$checkout/scripts/prepare_phase2_models.py" "$model_cache" "${offline[@]}"
export SENTRIFACE_DEV_DATA_DIR="$data_dir"
if (( prepare_only )); then
  exec "$checkout/run.sh" models --help
fi
print "Open http://127.0.0.1:$port for the normal SentriFace browser UI."
print "First launch: sign in, then activate YuNet + AuraFace through Model Setup."
print "Model files: $model_cache"
print "Required evaluation-only calibration: $checkout/models/phase2-evaluation-v1.json"
exec "$checkout/run.sh" onnx --port "$port"
