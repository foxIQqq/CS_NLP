# Лабораторная работа по курсу «Киберфизические системы»

## Чернаткин Алексей Сергеевич

## М8О-401Б-22

## SMS Spam LLM Proof-of-Concept

Проект демонстрирует применимость LLM для классификации SMS как `spam` или `ham` в рамках телеком-задачи по снижению спама и повышению удержания пользователей.

## Что входит в решение

- Docker-контейнер на базе `ubuntu:24.04` с Python 3
- Ollama внутри контейнера
- Модель `qwen2.5:0.5b-instruct`
- FastAPI-сервис, который проксирует запросы к Ollama
- Проброс портов `11434` и `8000`
- Скрипты для проверки сервера Ollama и FastAPI с хоста
- Bash-скрипт полного запуска и проверки системы

## Структура проекта

```text
.
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
├── init_system.sh
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── ollama_client.py
│   └── settings.py
└── scripts/
    ├── test_fastapi.py
    └── test_ollama.py
```

## Что нужно установить на Ubuntu 24.04

1. Docker Engine.
2. Docker Compose plugin.
3. Python 3 на хосте нужен для запуска `scripts/test_*.py`, если запускать их отдельно.

Проверка установки Docker:

```bash
docker --version
docker compose version
```


## Документация функций

Все функции в Python-файлах проекта снабжены docstring в исходном коде. Для быстрого просмотра:

- `app/main.py`
  - `healthcheck()` — health-check FastAPI-сервиса.
  - `classify_sms()` — основной эндпоинт классификации SMS.
- `app/ollama_client.py`
  - `build_sms_classification_messages()` — формирует промпт для Ollama.
  - `call_ollama_chat()` — отправляет HTTP-запрос в Ollama.
  - `extract_first_json_object()` — извлекает JSON из ответа модели.
- `app/settings.py`
  - `Settings` — конфигурация сервиса через переменные окружения.
- `scripts/test_ollama.py`
  - `build_payload()` — строит payload для `/api/chat`.
  - `extract_answer()` — достает структурированный ответ модели.
  - `call_ollama()` — делает запрос к Ollama.
- `scripts/test_fastapi.py`
  - `call_fastapi()` — делает запрос в FastAPI-прокси.
- `init_system.sh`
  - `info()` — выводит информационное сообщение.
  - `ok()` — выводит сообщение об успешном шаге.
  - `wait_for_http()` — ожидает доступность HTTP-endpoint.
  - `check_model_presence()` — проверяет наличие модели в Ollama.
  - `run_check()` — запускает отдельную проверку и выводит ее статус.
  - `main()` — выполняет полный запуск и smoke-тест системы.
- `entrypoint.sh`
  - `cleanup()` — останавливает фоновые процессы Ollama и FastAPI при завершении контейнера.

## Как запустить проект

Есть два варианта.

### Вариант 1. Один скрипт для полного старта и проверки

Это рекомендуемый путь для первого запуска и для повторного старта.

```bash
chmod +x init_system.sh
./init_system.sh
```

Скрипт выполнит:
- сборку образа;
- запуск контейнеров;
- ожидание готовности Ollama;
- ожидание готовности FastAPI;
- проверку наличия модели;
- несколько запросов напрямую в Ollama;
- несколько запросов через FastAPI;
- вывод заметного сообщения об общем статусе системы.

### Вариант 2. Последовательные шаги вручную

Этот вариант полезен, если нужно отдельно увидеть каждый этап.

#### 1. Перейди в папку проекта

```bash
cd ~/projects/sms-llm-poc
```

#### 2. Сделай `entrypoint.sh` исполняемым

```bash
chmod +x entrypoint.sh
```

#### 3. Собери и запусти контейнер

```bash
docker compose up -d --build
```

Первый запуск может занять заметное время, потому что контейнер:
- скачает базовый образ Ubuntu 24.04;
- установит Python 3 и утилиты;
- установит Ollama;
- поднимет сервер Ollama;
- скачает модель `qwen2.5:0.5b-instruct`.

#### 4. Проверь, что контейнер работает

```bash
docker compose ps
docker logs -f sms-llm
```

В логах нужно увидеть, что Ollama стартовал, модель подтянулась, а затем поднялся FastAPI.

### Как считается путь в `init_system.sh`

Скрипт лежит в корне проекта, поэтому внутри него используется:

```bash
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
```

## Проверка сервера Ollama через терминал хоста

Порт Ollama проброшен на `11434`.

### Вариант A. Через curl

```bash
curl http://127.0.0.1:11434/api/chat \
  -d '{
    "model": "qwen2.5:0.5b-instruct",
    "messages": [
      {"role": "system", "content": "Return JSON only with keys label, confidence, reason."},
      {"role": "user", "content": "SMS: URGENT! You have won a free iPhone. Click now."}
    ],
    "stream": false,
    "options": {"temperature": 0.0}
  }'
```

### Вариант B. Через скрипт

```bash
python3 scripts/test_ollama.py
```

Скрипт отправляет несколько запросов прямо на `http://127.0.0.1:11434/api/chat` и печатает структурированные ответы для разных SMS-примеров.

## Проверка FastAPI-сервиса

Порт FastAPI проброшен на `8000`.

### Health-check

```bash
curl http://127.0.0.1:8000/health
```

Ожидаемый ответ:

```json
{"status":"ok"}
```

### Классификация SMS

```bash
curl -X POST http://127.0.0.1:8000/classify \
  -H 'Content-Type: application/json' \
  -d '{"text":"Your account is suspended. Verify your details at this link now."}'
```

Или через скрипт:

```bash
python3 scripts/test_fastapi.py
```

Скрипт отправляет несколько SMS-примеров через FastAPI и показывает полный ответ от сервиса.

## Как пользоваться системой

Система рассчитана на PoC-демонстрацию.

- Отправляй текст SMS на `POST /classify`.
- В ответе получишь:
  - `model`
  - `label`
  - `confidence`
  - `reason`
  - `raw_output`
- Значение `label` будет одним из двух вариантов: `spam` или `ham`.

Пример полезен для демонстрации того, как LLM можно использовать как семантический фильтр спама: модель не только реагирует на ключевые слова, но и объясняет решение на естественном языке.

## Почему выбрана модель `qwen2.5:0.5b-instruct`

Для PoC нужна легкая модель, которая быстро стартует и умеет следовать инструкциям. В Ollama библиотеке есть `qwen2.5:0.5b-instruct`, а семейство Qwen2.5 хорошо подходит для кратких instruction-based задач.

## Вывод по проделанной работе

Собран рабочий proof-of-concept LLM-сервиса для распознавания SMS-спама. Решение включает контейнеризацию, локальный запуск Ollama, HTTP-доступ к модели, FastAPI-прокси и скрипты проверки. Такой прототип показывает, что LLM можно интегрировать в телеком-сценарий как гибкий слой семантической классификации SMS-сообщений.

## Остановка

```bash
docker compose down
```

Чтобы удалить и скачанные модели:

```bash
docker volume rm sms_ollama_poc_ollama_data
```
