#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_CMD=(docker compose)
OLLAMA_URL="http://127.0.0.1:11434"
FASTAPI_URL="http://127.0.0.1:8000"
MODEL_NAME="${MODEL_NAME:-qwen2.5:0.5b-instruct}"
export MODEL_NAME

info() {
  printf '\n[INFO] %s\n' "$1"
}

ok() {
  printf '[OK] %s\n' "$1"
}

wait_for_http() {
  local url="$1"
  local label="$2"
  local timeout_seconds="${3:-180}"
  local elapsed=0

  info "Ожидаю доступность ${label}: ${url}"
  until curl -fsS "$url" >/dev/null 2>&1; do
    sleep 1
    elapsed=$((elapsed + 1))
    if (( elapsed >= timeout_seconds )); then
      printf '[ERROR] %s не поднялся за %s секунд\n' "$label" "$timeout_seconds" >&2
      return 1
    fi
  done
  ok "${label} доступен"
}

check_model_presence() {
  local timeout_seconds="${1:-600}"
  local elapsed=0

  info "Проверяю наличие модели в Ollama: ${MODEL_NAME}"
  while (( elapsed < timeout_seconds )); do
    local payload
    payload="$(curl -fsS "${OLLAMA_URL}/api/tags" 2>/dev/null || true)"

    if [[ -n "${payload}" ]] && MODEL_JSON="${payload}" python3 - "${MODEL_NAME}" <<'PY'
import json
import os
import sys

model_name = sys.argv[1]
payload = json.loads(os.environ["MODEL_JSON"])
models = [m.get("name") for m in payload.get("models", [])]
print("models:", ", ".join(models))
raise SystemExit(0 if model_name in models else 1)
PY
    then
      ok "Модель ${MODEL_NAME} доступна"
      return 0
    fi

    sleep 2
    elapsed=$((elapsed + 2))
    printf '[INFO] Модель %s ещё загружается или недоступна, повторяю проверку...\n' "$MODEL_NAME"
  done

  printf '[ERROR] Модель %s не появилась в Ollama за %s секунд\n' "$MODEL_NAME" "$timeout_seconds" >&2
  return 1
}

run_check() {
  local title="$1"
  shift
  info "$title"
  "$@"
  ok "$title"
}

main() {
  cd "$PROJECT_DIR"

  info "Собираю и запускаю контейнеры"
  "${COMPOSE_CMD[@]}" up -d --build
  ok "docker compose up -d --build завершился"

  wait_for_http "${OLLAMA_URL}/api/tags" "Ollama API"
  wait_for_http "${FASTAPI_URL}/health" "FastAPI health-check"
  check_model_presence

  run_check "Тестирую прямой доступ к Ollama на нескольких SMS" python3 scripts/test_ollama.py
  run_check "Тестирую FastAPI-прокси на нескольких SMS" python3 scripts/test_fastapi.py

  printf '\n[OK] Вся система работает: Ollama отвечает по HTTP, FastAPI проксирует запросы, модель классифицирует несколько SMS-сообщений.\n'
}

main "$@"
