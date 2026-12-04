#!/bin/bash
# Fail-loud local setup for Legaldoomscrolling Write.
# Exits non-zero if Python, Ollama, base model pull, or lds-write create fails.
set -euo pipefail

echo "=== Legaldoomscrolling Write Setup ==="

if ! command -v python3 &>/dev/null; then
  echo "ERROR: Python 3 is required. Install it first: https://www.python.org/downloads/" >&2
  exit 1
fi

if ! command -v ollama &>/dev/null; then
  echo "ERROR: Ollama is required. Install from https://ollama.com/download then re-run." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "Checking Ollama daemon..."
if ! ollama list >/dev/null 2>&1; then
  echo "ERROR: Cannot reach Ollama. Start it with: ollama serve" >&2
  exit 1
fi

MODELFILE="$SCRIPT_DIR/Modelfile"
if [[ ! -f "$MODELFILE" ]]; then
  echo "ERROR: Modelfile not found at $MODELFILE" >&2
  exit 1
fi

# Planned product baseline is qwen3.5:9b Q4_K_M. Do not silently fall back to
# qwen3.5:9b-mlx (nvfp4, ~8.9 GB). Select another tag only via IRAC_BASE_MODEL.
BASE_MODEL="${IRAC_BASE_MODEL:-qwen3.5:9b}"
echo "Selected base model: $BASE_MODEL"

if ! ollama list 2>/dev/null | awk 'NR>1 {print $1}' | grep -qE "^${BASE_MODEL}(:|$)"; then
  echo "ERROR: base model '$BASE_MODEL' is not installed." >&2
  echo "Installed models:" >&2
  ollama list >&2
  echo "Pull the planned baseline: ollama pull qwen3.5:9b" >&2
  echo "Or deliberately select an installed tag:" >&2
  echo "  IRAC_BASE_MODEL=qwen3.5:9b-mlx bash setup.sh" >&2
  exit 1
fi

MODELFILE_SHA="$(
  if command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$MODELFILE" | awk '{print $1}'
  else
    sha256sum "$MODELFILE" | awk '{print $1}'
  fi
)"
echo "Modelfile sha256: $MODELFILE_SHA"

echo "Building local lds-write from $BASE_MODEL..."
TMP="$(mktemp)"
sed "s/^FROM .*/FROM ${BASE_MODEL}/" "$MODELFILE" > "$TMP"
ollama create lds-write -f "$TMP"
rm -f "$TMP"

# `grep -q` in a pipe can SIGPIPE `ollama list`; with `pipefail` that looks
# like a missing model even when create succeeded.
if ! ollama show lds-write >/dev/null 2>&1; then
  echo "ERROR: lds-write model was not created. Check Ollama and Modelfile." >&2
  exit 1
fi

echo "Installed custom model (show):"
ollama show lds-write >/dev/null
echo "Model lds-write is ready."

echo "Installing Python dependencies..."
if [[ ! -d ".venv" ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -r requirements.txt

mkdir -p evals/artifacts
echo "$MODELFILE_SHA" > evals/artifacts/last-setup-modelfile.sha256
echo "$BASE_MODEL" > evals/artifacts/last-setup-base-model.txt
python3 evals/model_identity.py --write evals/artifacts/last-setup-model-identity.json --model lds-write

echo ""
echo "Setup complete."
echo "  Base model: $BASE_MODEL"
echo "  Modelfile sha256: $MODELFILE_SHA"
echo "  Identity: evals/artifacts/last-setup-model-identity.json"
echo "Smoke (optional, needs model hot):"
echo "  source .venv/bin/activate"
echo "  python scripts/smoke_generate.py"
echo "Run the local engine with:"
echo "  source .venv/bin/activate"
echo "  python launch.py"
echo ""
echo "Or start the MCP server with:"
echo "  python mcp_server.py"
