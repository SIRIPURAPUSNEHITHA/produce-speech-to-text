# Architecture

Browser microphone -> WebSocket -> FastAPI -> faster-whisper -> transcript -> browser

Saved transcript -> REST API -> PostgreSQL

The application intentionally keeps the frontend dependency-free so it can be served directly by FastAPI.
