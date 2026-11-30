#!/usr/bin/env bash
# Starts local GPU Ollama (pre-warming qwen2.5:1.5b cleanly) and the Null Horizon AI server
# on 127.0.0.1:17420 for the NMS Proton Proxy DLL.

set -euo pipefail

MODEL="${NH_MODEL:-qwen2.5:1.5b}"
PORT="${NH_PORT:-17420}"
WORK_DIR="${HOME}/nms_mod_work"
mkdir -p "${WORK_DIR}/logs"

if ! pgrep -x ollama >/dev/null 2>&1; then
  OLLAMA_KEEP_ALIVE=-1 OLLAMA_CONTEXT_LENGTH=1024 nohup "${HOME}/.local/bin/ollama" serve > "${WORK_DIR}/logs/ollama.log" 2>&1 < /dev/null &
  sleep 2
fi

# Warm GPU CUDA kernels once with num_ctx=1024 & keep_alive=-1 so NMS + Ollama coexist in 8 GB VRAM cleanly
python3 - <<PY >/dev/null 2>&1 || true
import json, urllib.request
body = json.dumps({
    "model": "${MODEL}",
    "messages": [{"role": "user", "content": "ok"}],
    "stream": False,
    "keep_alive": -1,
    "options": {"num_ctx": 1024, "num_predict": 4},
}).encode()
req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=body, headers={"Content-Type": "application/json"})
urllib.request.urlopen(req, timeout=45).read()
PY

if ss -tln 2>/dev/null | grep -q ":${PORT} "; then
  echo "[NullHorizon] AI server already listening on 127.0.0.1:${PORT}"
  exit 0
fi

cd "${WORK_DIR}/project"
PYTHONPATH="${WORK_DIR}/project/src" exec python3 -m null_horizon.ai_server --host 127.0.0.1 --port "${PORT}" --model "${MODEL}"
