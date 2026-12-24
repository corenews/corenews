
import os
import shutil
import tempfile
import logging
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool

from processor import process_video
from analyzer import analyze_video
from verifier import verify_video


APP_NAME = "CORENEWS UPLOAD ENGINE"
VERSION = "1.1.0"

MAX_FILE_SIZE = 500 * 1024 * 1024
ALLOWED_EXTENSIONS = {".mp4", ".mov"}

TEMP_DIRECTORY = Path(tempfile.gettempdir()) / "corenews"
TEMP_DIRECTORY.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(APP_NAME)


app = FastAPI(
    title=APP_NAME,
    version=VERSION,
    description="CoreNews video processing API"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


def remove_file(path):
    try:
        if path and Path(path).exists():
            Path(path).unlink()
    except OSError:
        logger.warning("Could not remove temporary file: %s", path)


def cleanup_files(*paths):
    for path in paths:
        remove_file(path)


def create_temp_file(suffix):
    fd, filename = tempfile.mkstemp(
        suffix=suffix,
        dir=TEMP_DIRECTORY
    )
    os.close(fd)
    return Path(filename)


def validate_extension(filename):
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only MP4 and MOV files are supported."
        )

    return extension


async def save_upload(upload, destination):
    total_size = 0

    try:
        with destination.open("wb") as file:
            while True:
                chunk = await upload.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Video exceeds the 500 MB upload limit."
                    )

                file.write(chunk)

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


@app.get("/")
async def home():
    return {
        "app": APP_NAME,
        "version": VERSION,
        "status": "online"
    }


@app.get("/api/health")
async def health():
    return {
        "status": "healthy",
        "app": APP_NAME,
        "version": VERSION,
        "ffmpeg_available": shutil.which("ffmpeg") is not None,
        "ffprobe_available": shutil.which("ffprobe") is not None
    }


@app.post("/api/analyze")
async def analyze(video: UploadFile = File(...)):
    extension = validate_extension(video.filename or "")

    input_path = create_temp_file(extension)

    try:
        await save_upload(video, input_path)

        report = await run_in_threadpool(
            analyze_video,
            input_path
        )

        return report

    except HTTPException:
        raise

    except Exception as error:
        logger.exception("Video analysis failed")
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        remove_file(input_path)


@app.post("/api/process")
async def process(
    video: UploadFile = File(...),
    resolution: str = Form("source"),
    frame_rate: str = Form("source"),
    codec: str = Form("libx264"),
    quality: str = Form("high"),
    interpolation: str = Form("off"),
    audio: str = Form("preserve")
):
    extension = validate_extension(video.filename or "")

    settings = {
        "resolution": resolution,
        "frame_rate": frame_rate,
        "codec": codec,
        "quality": quality,
        "interpolation": interpolation,
        "audio": audio
    }

    input_path = create_temp_file(extension)
    output_path = create_temp_file(".mp4")

    try:
        await save_upload(video, input_path)

        # Inspect the original video.
        original_report = await run_in_threadpool(
            analyze_video,
            input_path
        )

        # Process the video.
        await run_in_threadpool(
            process_video,
            input_path,
            output_path,
            settings
        )

        # Verify the processed output.
        verification = await run_in_threadpool(
            verify_video,
            input_path,
            output_path,
            settings
        )

        if verification["status"] != "passed":
            raise RuntimeError(
                "Output verification failed."
            )

        logger.info(
            "Successfully processed %s",
            input_path.name
        )

        return FileResponse(
            path=str(output_path),
            media_type="video/mp4",
            filename="corenews_output.mp4",
            background=BackgroundTask(
                cleanup_files,
                input_path,
                output_path
            )
        )

    except HTTPException:
        cleanup_files(input_path, output_path)
        raise

    except Exception as error:
        cleanup_files(input_path, output_path)

        logger.exception("Video processing failed")

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
