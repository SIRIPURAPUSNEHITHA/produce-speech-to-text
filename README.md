# Procucev Speech-to-Text

A multilingual speech-to-text web application built for the Procucev AI Tech Hiring Assignment.

## Features

- 🎙️ Browser microphone recording
- 🤖 Open-source `faster-whisper` transcription
- 🌍 Multilingual / mixed-language transcription
- ⚡ Near-real-time transcript updates while recording
- 🗄️ PostgreSQL database
- 📊 Transcription history dashboard
- ✏️ Edit saved transcriptions
- 🗑️ Delete saved transcriptions
- 🔎 Search history
- 🐳 Docker Compose setup

## Stack

- Python + FastAPI
- faster-whisper
- PostgreSQL
- SQLAlchemy
- HTML/CSS/JavaScript
- WebSocket
- Docker

## Run with Docker

1. Install Docker Desktop.
2. Open a terminal in this folder.
3. Run:

```bash
docker compose up --build
```

4. Open:

http://localhost:8000

The first startup downloads the Whisper model and may take a while.

## Run without Docker

Create a PostgreSQL database named `speech_to_text`, then set:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/speech_to_text
WHISPER_MODEL=base
```

Install dependencies:

```bash
pip install -r backend/requirements.txt
```

Run:

```bash
uvicorn backend.main:app --reload
```

Open http://localhost:8000

## API

- `GET /api/health`
- `GET /api/transcriptions`
- `GET /api/transcriptions/{id}`
- `POST /api/transcriptions`
- `PUT /api/transcriptions/{id}`
- `DELETE /api/transcriptions/{id}`
- `WebSocket /ws/transcribe`

## Notes

The browser sends the accumulated recording to the backend periodically. The backend runs faster-whisper on the latest audio and returns the latest transcript. This provides a simple near-real-time implementation suitable for an assignment/demo.

For production, the transcription worker could be separated into a GPU-backed service and use a true streaming ASR pipeline.
