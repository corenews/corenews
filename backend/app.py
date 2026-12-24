
"""
========================================
CORENEWS UPLOAD ENGINE
BACKEND API
VERSION 1.0
========================================
"""

import os
import shutil
import tempfile
import logging

from pathlib import Path
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from processor import process_video


# ========================================
# CONFIGURATION
# ========================================

APP_NAME = "CORENEWS UPLOAD ENGINE"
VERSION = "1.0.0"

MAX_FILE_SIZE = 500 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".mp4",
    ".mov"
}

TEMP_DIRECTORY = Path(tempfile.gettempdir()) / "corenews"

TEMP_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True
)


# ========================================
# LOGGING
# ========================================

logging.basicConfig(
    level=logging.INFO,
    format="[CORENEWS] %(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("corenews")


# ========================================
# FASTAPI APPLICATION
# ========================================

app = FastAPI(
    title=APP_NAME,
    description="CoreNews video processing API",
    version=VERSION
)


# ========================================
# CORS
# ========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


# ========================================
# HELPER FUNCTIONS
# ========================================

def remove_file(path: Path):

    try:
        if path.exists():
            path.unlink()

    except OSError as error:
        logger.error(
            "Could not remove temporary file: %s",
            error
        )


def validate_extension(filename: str):

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Use MP4 or MOV."
        )


async def save_upload(upload: UploadFile, destination: Path):

    total_size = 0

    try:

        with destination.open("wb") as output:

            while True:

                chunk = await upload.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:

                    raise HTTPException(
                        status_code=413,
                        detail="Maximum upload size is 500 MB."
                    )

                output.write(chunk)

    except Exception:

        remove_file(destination)
        raise

    finally:

        await upload.close()

    if total_size == 0:

        remove_file(destination)

        raise HTTPException(
            status_code=400,
            detail="Uploaded video is empty."
        )

    return total_size


# ========================================
# HEALTH CHECK
# ========================================

@app.get("/")
async def home():

    return {
        "application": APP_NAME,
        "version": VERSION,
        "status": "online"
    }


@app.get("/api/health")
async def health():

    return {
        "status": "online",
        "engine": APP_NAME,
        "version": VERSION,
        "processor": "FFmpeg",
        "supported_formats": [
            "MP4",
            "MOV"
        ]
    }


# ========================================
# VIDEO PROCESSING ENDPOINT
# ========================================

@app.post("/api/process")
async def process_endpoint(

    video: UploadFile = File(...),

    resolution: str = Form("1080x1440"),

    frame_rate: str = Form("60"),

    codec: str = Form("libx264"),

    quality: str = Form("high"),

    interpolation: str = Form("off"),

    audio: str = Form("preserve")

):

    input_path: Optional[Path] = None
    output_path: Optional[Path] = None

    try:

        # VALIDATE INPUT

        if not video.filename:

            raise HTTPException(
                status_code=400,
                detail="Missing filename."
            )

        validate_extension(video.filename)

        # VALIDATE SETTINGS

        allowed_resolutions = {
            "1080x1440",
            "1080x1920",
            "1080x1080",
            "source"
        }

        allowed_fps = {
            "30",
            "60",
            "source"
        }

        allowed_codecs = {
            "libx264",
            "libx265"
        }

        allowed_quality = {
            "high",
            "balanced",
            "maximum"
        }

        allowed_interpolation = {
            "off",
            "30",
            "60"
        }

        allowed_audio = {
            "preserve",
            "remove"
        }

        if resolution not in allowed_resolutions:
            raise HTTPException(400, "Invalid resolution.")

        if frame_rate not in allowed_fps:
            raise HTTPException(400, "Invalid frame rate.")

        if codec not in allowed_codecs:
            raise HTTPException(400, "Invalid codec.")

        if quality not in allowed_quality:
            raise HTTPException(400, "Invalid quality profile.")

        if interpolation not in allowed_interpolation:
            raise HTTPException(400, "Invalid interpolation setting.")

        if audio not in allowed_audio:
            raise HTTPException(400, "Invalid audio setting.")

        # CREATE TEMPORARY FILES

        input_path = Path(
            tempfile.mkstemp(
                suffix=Path(video.filename).suffix.lower(),
                dir=TEMP_DIRECTORY
            )[1]
        )

        output_path = Path(
            tempfile.mkstemp(
                suffix=".mp4",
                dir=TEMP_DIRECTORY
            )[1]
        )

        # CLOSE INITIAL FILE HANDLES

        # SAVE UPLOAD

        file_size = await save_upload(
            video,
            input_path
        )

        logger.info(
            "Received: %s (%s bytes)",
            Path(video.filename).name,
            file_size
        )

        # PROCESSING CONFIGURATION

        settings = {

            "resolution": resolution,

            "frame_rate": frame_rate,

            "codec": codec,

            "quality": quality,

            "interpolation": interpolation,

            "audio": audio

        }

        logger.info(
            "Starting video processing."
        )

        # RUN PROCESSOR

        await run_in_threadpool(
            process_video,
            str(input_path),
            str(output_path),
            settings
        )

        # VERIFY OUTPUT EXISTS

        if not output_path.exists() or output_path.stat().st_size == 0:

            raise RuntimeError(
                "Processing failed: output file is missing."
            )

        logger.info(
            "Processing completed successfully."
        )

        # RETURN PROCESSED VIDEO

        return FileResponse(

            path=str(output_path),

            media_type="video/mp4",

            filename="corenews_output.mp4",

            background=BackgroundTask(
                lambda: (
                    remove_file(input_path),
                    remove_file(output_path)
                )
            )

        )

    except HTTPException:
        raise

    except Exception as error:

        logger.exception(
            "Processing failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Video processing failed. Check backend logs."
        )

    finally:

        # CLEAN UP INPUT IF PROCESSING FAILED

        if input_path and input_path.exists():

            remove_file(input_path)

        # OUTPUT IS CLEANED UP BY BACKGROUND TASK
        # AFTER A SUCCESSFUL RESPONSE.


# ========================================
# STARTUP INFORMATION
# ========================================

@app.on_event("startup")
async def startup_event():

    logger.info(
        "========================================"
    )

    logger.info(
        "%s", APP_NAME
    )

    logger.info(
        "VERSION: %s", VERSION
    )

    logger.info(
        "API STATUS: ONLINE"
    )

    logger.info(
        "========================================"
    )
