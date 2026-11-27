# VideoAutoFlow

Веб-приложение для автоматической обработки сырых видео под социальные сети (Reels, Shorts, TikTok) с модульным подключением локальных и облачных нейросетей и экспортом готового таймлайна в монтажные программы.

## Возможности

- **Гибкий пайплайн обработки**: загружаете сырой файл и выбираете нужные шаги:
  - Автоматическая вырезка пауз и тишины (FFmpeg `silencedetect`).
  - Транскрибация речи с точными таймкодами слов (STT).
  - Поиск лучших моментов / хуков и генерация заголовков через LLM.
  - Перекадрирование в вертикальный формат 9:16.
  - Генерация субтитров (`.srt` / `.ass`) и при необходимости вшивание в видео.
- **Любые нейросети (облачные и локальные)**:
  - **STT (речь в текст)**: локальный `faster-whisper` (CPU/CUDA) или облачный OpenAI Whisper API.
  - **LLM (анализ, нарезка, хуки)**: локальная `Ollama` (Qwen, Llama, Mistral), `OpenAI`, `Google Gemini`, либо любой `OpenAI-compatible` endpoint (OpenRouter, Groq, DeepSeek, LM Studio, vLLM).
- **Выгрузка в монтажные программы (NLE)**:
  - **Adobe Premiere Pro** — FCP7 XML (`premiere.xml`)
  - **DaVinci Resolve / Final Cut Pro** — FCPXML 1.9 (`timeline.fcpxml`)
  - **CapCut Desktop** — проект `draft_content.json`
  - **Готовый рендер** — `.mp4` + файлы субтитров `.srt`

## Структура репозитория

```text
video-autoflow/
├── backend/
│   ├── app/
│   │   ├── api/            # REST API эндпоинты (загрузка, запуск задач, скачивание)
│   │   ├── core/           # Конфигурация и внутренние модели таймлайна
│   │   ├── exporters/      # Экспортеры: Premiere XML, FCPXML, CapCut, SRT
│   │   ├── providers/      # Адаптеры нейросетей (STT и LLM: локальные и API)
│   │   ├── services/       # Работа с FFmpeg и оркестратор пайплайна
│   │   └── workers/        # Celery-воркер для фоновой обработки видео
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/               # React + TypeScript + Vite + Tailwind CSS
├── storage/                # Загруженные исходники и результаты обработки
├── docker-compose.yml
└── .env.example
```

## Быстрый запуск (Docker)

1. Клонируйте репозиторий и создайте `.env`:
   ```bash
   cp .env.example .env
   ```
2. Заполните нужные API-ключи в `.env` (или оставьте настройки для локальных `faster-whisper` + `Ollama`).
3. Запустите стек:
   ```bash
   docker compose up --build -d
   ```
   Если нужна встроенная локальная Ollama в Docker:
   ```bash
   docker compose --profile local-ai up --build -d
   docker exec -it video-autoflow-ollama-1 ollama pull qwen2.5:7b
   ```
4. Откройте интерфейс: `http://localhost:5173`  
   Документация API (Swagger): `http://localhost:8000/docs`

## Как добавить новую нейросеть

1. Создайте класс в `backend/app/providers/llm.py` (наследник `BaseLLMProvider`) или `backend/app/providers/stt.py` (наследник `BaseSTTProvider`).
2. Зарегистрируйте его в фабрике `backend/app/providers/registry.py`.
3. Добавьте идентификатор провайдера в список на фронтенде (`frontend/src/App.tsx`).

## Как добавить новую монтажную программу

1. Создайте файл в `backend/app/exporters/` с классом-наследником `BaseExporter`.
2. Реализуйте метод `export(timeline: Timeline, output_path: Path) -> Path`.
3. Подключите экспортер в `backend/app/exporters/registry.py`.
