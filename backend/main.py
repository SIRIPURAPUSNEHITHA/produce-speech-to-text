import asyncio
import base64
from pathlib import Path

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Transcription
from .schemas import (
    TranscriptionCreate,
    TranscriptionOut,
    TranscriptionUpdate,
)

from .whisper_service import transcribe_audio


# ============================================================
# APP
# ============================================================

app = FastAPI(
    title="Procucev Speech-to-Text API",
    version="1.0.0",
)


# ============================================================
# DATABASE
# ============================================================

Base.metadata.create_all(
    bind=engine
)


# ============================================================
# FRONTEND
# ============================================================

FRONTEND_DIR = (
    Path(__file__).resolve().parent.parent
    / "frontend"
)


app.mount(
    "/assets",
    StaticFiles(
        directory=FRONTEND_DIR / "assets"
    ),
    name="assets",
)


# ============================================================
# HOME
# ============================================================

@app.get(
    "/",
    include_in_schema=False,
)
def home():

    return FileResponse(
        FRONTEND_DIR / "index.html"
    )


# ============================================================
# HEALTH
# ============================================================

@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "service": "speech-to-text",
    }


# ============================================================
# LIST TRANSCRIPTIONS
# ============================================================

@app.get(
    "/api/transcriptions",
    response_model=list[TranscriptionOut],
)
def list_transcriptions(
    db: Session = Depends(get_db),
):

    return list(
        db.scalars(
            select(Transcription)
            .order_by(
                desc(
                    Transcription.created_at
                )
            )
        ).all()
    )


# ============================================================
# GET TRANSCRIPTION
# ============================================================

@app.get(
    "/api/transcriptions/{item_id}",
    response_model=TranscriptionOut,
)
def get_transcription(
    item_id: int,
    db: Session = Depends(get_db),
):

    item = db.get(
        Transcription,
        item_id,
    )

    if not item:

        raise HTTPException(
            status_code=404,
            detail="Transcription not found",
        )

    return item


# ============================================================
# CREATE
# ============================================================

@app.post(
    "/api/transcriptions",
    response_model=TranscriptionOut,
    status_code=201,
)
def create_transcription(
    payload: TranscriptionCreate,
    db: Session = Depends(get_db),
):

    item = Transcription(
        text=payload.text,
        language=payload.language,
        duration=payload.duration,
    )

    db.add(item)

    db.commit()

    db.refresh(item)

    return item


# ============================================================
# UPDATE
# ============================================================

@app.put(
    "/api/transcriptions/{item_id}",
    response_model=TranscriptionOut,
)
def update_transcription(
    item_id: int,
    payload: TranscriptionUpdate,
    db: Session = Depends(get_db),
):

    item = db.get(
        Transcription,
        item_id,
    )

    if not item:

        raise HTTPException(
            status_code=404,
            detail="Transcription not found",
        )

    item.text = payload.text

    if payload.language:

        item.language = (
            payload.language
        )

    db.commit()

    db.refresh(item)

    return item


# ============================================================
# DELETE
# ============================================================

@app.delete(
    "/api/transcriptions/{item_id}"
)
def delete_transcription(
    item_id: int,
    db: Session = Depends(get_db),
):

    item = db.get(
        Transcription,
        item_id,
    )

    if not item:

        raise HTTPException(
            status_code=404,
            detail="Transcription not found",
        )

    db.delete(item)

    db.commit()

    return {
        "message": "Transcription deleted"
    }


# ============================================================
# WEBSOCKET
# ============================================================

@app.websocket(
    "/ws/transcribe"
)
async def websocket_transcribe(
    websocket: WebSocket,
):

    await websocket.accept()

    print(
        "SpeechFlow WebSocket connected."
    )

    try:

        while True:

            message = (
                await websocket.receive_json()
            )


            action = message.get(
                "action"
            )


            # =================================================
            # AUDIO
            # =================================================

            if action == "audio":

                encoded = message.get(
                    "data",
                    "",
                )


                if not encoded:

                    continue


                try:

                    audio_bytes = (
                        base64.b64decode(
                            encoded
                        )
                    )

                except Exception:

                    await websocket.send_json({

                        "type": "error",

                        "message":
                            "Invalid audio data."

                    })

                    continue


                language = (
                    message.get(
                        "language",
                        "auto",
                    )
                )


                # ------------------------------------------------
                # TRANSCRIBE IN BACKGROUND
                # ------------------------------------------------

                result = await asyncio.to_thread(

                    transcribe_audio,

                    audio_bytes,

                    language,

                )


                # ------------------------------------------------
                # SEND RESULT
                # ------------------------------------------------

                await websocket.send_json({

                    "type":
                        "transcript",

                    "text":
                        result["text"],

                    "language":
                        result["language"],

                    "languages":
                        result.get(
                            "languages",
                            [],
                        ),

                    "duration":
                        result["duration"],

                })


            # =================================================
            # PING
            # =================================================

            elif action == "ping":

                await websocket.send_json({

                    "type":
                        "pong"

                })


    except WebSocketDisconnect:

        print(
            "SpeechFlow WebSocket disconnected."
        )


    except Exception as error:

        print(
            "WebSocket error:",
            error,
        )

        try:

            await websocket.send_json({

                "type":
                    "error",

                "message":
                    str(error),

            })

        except Exception:

            pass