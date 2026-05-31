#!/usr/bin/env bash
# Idempotent setup for the moviepy-studio skill.
# Creates a shared venv and installs moviepy. Prints the venv python path.
set -euo pipefail

VENV="${MOVIEPY_SKILL_VENV:-$HOME/.local/share/moviepy-studio/venv}"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found." >&2
  exit 1
fi

if [ ! -x "$VENV/bin/python" ]; then
  echo "Creating venv at $VENV ..." >&2
  python3 -m venv "$VENV"
fi

"$VENV/bin/pip" install -q --upgrade pip >/dev/null 2>&1 || true
"$VENV/bin/pip" install -q "moviepy>=2.1,<3" >&2

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "WARN: ffmpeg not found in PATH. Install it: brew install ffmpeg (macOS) / apt install ffmpeg (Linux)" >&2
fi

"$VENV/bin/python" - <<'PY' >&2
import moviepy
print(f"moviepy {moviepy.__version__} ready", flush=True)
PY

# Final line of stdout = the python interpreter to use.
echo "$VENV/bin/python"
