import os
import subprocess
import tempfile
from pathlib import Path

from faster_whisper import WhisperModel


# ============================================================
# CONFIGURATION
# ============================================================

MODEL_NAME = os.getenv("WHISPER_MODEL", "small")

_model = None


# ============================================================
# LOAD WHISPER MODEL ONCE
# ============================================================

def get_model():

    global _model

    if _model is None:

        print("=" * 60)
        print(f"Loading Whisper model: {MODEL_NAME}")
        print("=" * 60)

        _model = WhisperModel(
            MODEL_NAME,
            device="cpu",
            compute_type="int8",
        )

        print("Whisper model loaded successfully.")
        print("=" * 60)

    return _model


# ============================================================
# CONVERT WEBM -> WAV
# ============================================================

def convert_to_wav(input_path: Path, output_path: Path):

    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-sample_fmt",
        "s16",
        str(output_path),
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    if result.returncode != 0:

        error = result.stderr.decode(
            "utf-8",
            errors="ignore",
        )

        raise RuntimeError(
            f"FFmpeg conversion failed:\n{error}"
        )


# ============================================================
# GET AUDIO DURATION
# ============================================================

def get_duration(audio_path: Path):

    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    if result.returncode != 0:
        return 0.0

    try:
        return float(
            result.stdout.decode().strip()
        )
    except Exception:
        return 0.0


# ============================================================
# SPLIT AUDIO INTO SMALL CHUNKS
# ============================================================

def split_audio(
    wav_path: Path,
    output_directory: Path,
    chunk_seconds: int = 4,
):

    output_pattern = (
        output_directory / "chunk_%03d.wav"
    )

    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(wav_path),
        "-f",
        "segment",
        "-segment_time",
        str(chunk_seconds),
        "-reset_timestamps",
        "1",
        "-ac",
        "1",
        "-ar",
        "16000",
        str(output_pattern),
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    if result.returncode != 0:

        error = result.stderr.decode(
            "utf-8",
            errors="ignore",
        )

        raise RuntimeError(
            f"FFmpeg chunking failed:\n{error}"
        )

    chunks = sorted(
        output_directory.glob(
            "chunk_*.wav"
        )
    )

    return chunks


# ============================================================
# TRANSCRIBE ONE CHUNK
# ============================================================

def transcribe_chunk(
    model,
    chunk_path: Path,
    language: str = "auto",
):

    # --------------------------------------------------------
    # AUTO MODE
    # --------------------------------------------------------
    #
    # None means Whisper detects the language itself.
    #
    # IMPORTANT:
    #
    # task="transcribe"
    #
    # means:
    #
    #     SPEECH -> SAME LANGUAGE TEXT
    #
    # NOT:
    #
    #     SPEECH -> ENGLISH TRANSLATION
    #
    # --------------------------------------------------------

    if language in (
        "",
        None,
        "auto",
        "Auto Detect",
        "multilingual",
    ):

        selected_language = None

    else:

        selected_language = language


    segments, info = model.transcribe(

        str(chunk_path),

        # NEVER TRANSLATE
        task="transcribe",

        # Detect each chunk independently.
        language=selected_language,

        # Better accuracy.
        beam_size=5,

        best_of=5,

        # Prevent previous chunks from forcing
        # the current chunk into the same language.
        condition_on_previous_text=False,

        # Detect speech more reliably.
        vad_filter=True,

        temperature=0.0,

    )


    text_parts = []

    for segment in segments:

        text = segment.text.strip()

        if text:

            text_parts.append(text)


    text = " ".join(
        text_parts
    ).strip()


    detected_language = (
        info.language
        if info.language
        else selected_language
        if selected_language
        else "auto"
    )


    return text, detected_language


# ============================================================
# MAIN TRANSCRIPTION FUNCTION
# ============================================================

def transcribe_audio(
    audio_bytes: bytes,
    language: str = "auto",
):

    input_path = None
    wav_path = None

    try:

        # ----------------------------------------------------
        # TEMPORARY WORK DIRECTORY
        # ----------------------------------------------------

        work_directory = Path(
            tempfile.mkdtemp(
                prefix="speechflow_"
            )
        )


        # ----------------------------------------------------
        # SAVE ORIGINAL WEBM
        # ----------------------------------------------------

        input_path = (
            work_directory /
            "recording.webm"
        )


        with open(
            input_path,
            "wb",
        ) as file:

            file.write(audio_bytes)


        # ----------------------------------------------------
        # CONVERT WEBM -> WAV
        # ----------------------------------------------------

        wav_path = (
            work_directory /
            "recording.wav"
        )


        convert_to_wav(
            input_path,
            wav_path,
        )


        # ----------------------------------------------------
        # GET DURATION
        # ----------------------------------------------------

        duration = get_duration(
            wav_path
        )


        # ----------------------------------------------------
        # LOAD MODEL
        # ----------------------------------------------------

        model = get_model()


        # ----------------------------------------------------
        # SPLIT INTO CHUNKS
        # ----------------------------------------------------
        #
        # Each chunk is detected independently.
        #
        # Example:
        #
        # chunk 1 -> English
        # chunk 2 -> Hindi
        # chunk 3 -> English
        #
        # This is much better for code-switching.
        #
        # ----------------------------------------------------

        chunks_directory = (
            work_directory /
            "chunks"
        )

        chunks_directory.mkdir(
            exist_ok=True
        )


        chunks = split_audio(
            wav_path,
            chunks_directory,
            chunk_seconds=4,
        )


        # ----------------------------------------------------
        # TRANSCRIBE EVERY CHUNK
        # ----------------------------------------------------

        transcript_parts = []

        detected_languages = []


        for index, chunk in enumerate(
            chunks
        ):

            print(
                f"Transcribing chunk "
                f"{index + 1}/{len(chunks)}"
            )


            try:

                text, detected = (
                    transcribe_chunk(
                        model,
                        chunk,
                        language,
                    )
                )


                if text:

                    transcript_parts.append(
                        text
                    )


                if detected:

                    detected_languages.append(
                        detected
                    )


                print(
                    f"Chunk {index + 1}: "
                    f"[{detected}] {text}"
                )


            except Exception as chunk_error:

                print(
                    f"Chunk {index + 1} failed: "
                    f"{chunk_error}"
                )


        # ----------------------------------------------------
        # COMBINE CHUNKS
        # ----------------------------------------------------

        final_text = " ".join(
            transcript_parts
        ).strip()


        # ----------------------------------------------------
        # DETERMINE DISPLAY LANGUAGE
        # ----------------------------------------------------

        unique_languages = []

        for lang in detected_languages:

            if (
                lang
                and lang not in unique_languages
            ):

                unique_languages.append(
                    lang
                )


        if len(unique_languages) > 1:

            display_language = (
                "multilingual"
            )

        elif unique_languages:

            display_language = (
                unique_languages[0]
            )

        else:

            display_language = (
                language
                if language
                else "auto"
            )


        # ----------------------------------------------------
        # RETURN RESULT
        # ----------------------------------------------------

        return {

            "text": final_text,

            "language": display_language,

            "languages": unique_languages,

            "duration": duration,
        }


    finally:

        # ----------------------------------------------------
        # CLEAN TEMP FILES
        # ----------------------------------------------------

        if input_path:

            try:
                input_path.unlink(
                    missing_ok=True
                )
            except Exception:
                pass


        if wav_path:

            try:
                wav_path.unlink(
                    missing_ok=True
                )
            except Exception:
                pass