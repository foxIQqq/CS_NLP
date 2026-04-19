#!/usr/bin/env bash
set -euo pipefail

MODEL_NAME="${MODEL_NAME:-qwen2.5:0.5b-instruct}"
OLLAMA_HOST="${OLLAMA_HOST:-0.0.0.0:11434}"
FASTAPI_HOST="${FASTAPI_HOST:-0.0.0.0}"
FASTAPI_PORT="${FASTAPI_PORT:-8000}"

export OLLAMA_HOST

echo "[entrypoint] Starting Ollama server on ${OLLAMA_HOST}..."
ollama serve >/tmp/ollama.log 2>&1 &
OLLAMA_PID=$!

cleanup() {
  echo "[entrypoint] Shutting down..."
  if kill -0 "${FASTAPI_PID:-0}" 2>/dev/null; then
    kill "${FASTAPI_PID}" 2>/dev/null || true
  fi
  if kill -0 "${OLLAMA_PID:-0}" 2>/dev/null; then
    kill "${OLLAMA_PID}" 2>/dev/null || true
  fi
}
trap cleanup SIGINT SIGTERM

echo "[entrypoint] Waiting for Ollama API to become ready..."
for _ in $(seq 1 120); do
  if curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

if ! curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
  echo "[entrypoint] Ollama did not become ready in time."
  echo "[entrypoint] Last log lines:"
  tail -n 50 /tmp/ollama.log || true
  exit 1
fi

echo "[entrypoint] Ensuring model ${MODEL_NAME} is available..."
if ! ollama list | awk 'NR>1 {print $1}' | grep -qx "${MODEL_NAME}"; then
  ollama pull "${MODEL_NAME}"
fi

echo "[entrypoint] Starting FastAPI on ${FASTAPI_HOST}:${FASTAPI_PORT}..."
uvicorn app.main:app --host "${FASTAPI_HOST}" --port "${FASTAPI_PORT}" &
FASTAPI_PID=$!

wait -n "${OLLAMA_PID}" "${FASTAPI_PID}"
EXIT_CODE=$?
cleanup
exit "${EXIT_CODE}"
