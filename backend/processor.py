
import shutil
import subprocess
from pathlib import Path


APP_NAME = "CORENEWS PROCESSOR"
VERSION = "1.0.0"


QUALITY_PROFILES = {
    "high": {
        "libx264": "18",
        "libx265": "20"
    },
    "balanced": {
        "libx264": "21",
        "libx265": "23"
    },
    "maximum": {
        "libx264": "16",
        "libx265": "18"
    }
}


def check_ffmpeg():
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "FFmpeg is not installed or is not available in PATH."
        )


def build_video_filter(settings):
    filters = []

    resolution = settings.get("resolution", "source")
    frame_rate = settings.get("frame_rate", "source")
    interpolation = settings.get("interpolation", "off")

    # Resolution handling: preserve aspect ratio.
    if resolution != "source":
        allowed_resolutions = {
            "1080x1440": (1080, 1440),
            "1080x1920": (1080, 1920),
            "1080x1080": (1080, 1080)
        }

        if resolution not in allowed_resolutions:
            raise ValueError("Unsupported resolution.")

        width, height = allowed_resolutions[resolution]

        filters.append(
            f"scale={width}:{height}:"
            "force_original_aspect_ratio=decrease:"
            "force_divisible_by=2"
        )

        filters.append(
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2"
        )

        filters.append("setsar=1")

    # Frame-rate conversion or motion interpolation.
    if interpolation != "off":
        if interpolation not in ("30", "60"):
            raise ValueError("Unsupported interpolation setting.")

        filters.append(
            f"minterpolate=fps={interpolation}:"
            "mi_mode=mci:"
            "mc_mode=aob:"
            "me_mode=bidir:"
            "vsbmc=1"
        )

    elif frame_rate != "source":
        if frame_rate not in ("30", "60"):
            raise ValueError("Unsupported frame rate.")

        filters.append(f"fps={frame_rate}")

    return ",".join(filters) if filters else None


def process_video(input_path, output_path, settings):
    check_ffmpeg()

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.is_file():
        raise FileNotFoundError("Input video was not found.")

    if input_path.stat().st_size == 0:
        raise ValueError("Input video is empty.")

    codec = settings.get("codec", "libx264")
    quality = settings.get("quality", "high")
    audio = settings.get("audio", "preserve")

    if codec not in ("libx264", "libx265"):
        raise ValueError("Unsupported video codec.")

    if quality not in QUALITY_PROFILES:
        raise ValueError("Unsupported quality setting.")

    if audio not in ("preserve", "remove"):
        raise ValueError("Unsupported audio setting.")

    crf = QUALITY_PROFILES[quality][codec]

    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-i", str(input_path),
        "-map", "0:v:0"
    ]

    # Audio handling.
    if audio == "preserve":
        command += ["-map", "0:a?"]
    else:
        command += ["-an"]

    # Video filters.
    video_filter = build_video_filter(settings)

    if video_filter:
        command += ["-vf", video_filter]

    # Video encoding.
    command += [
        "-c:v", codec,
        "-preset", "medium",
        "-crf", crf,
        "-pix_fmt", "yuv420p"
    ]

    if codec == "libx265":
        command += ["-tag:v", "hvc1"]

    # Audio encoding.
    if audio == "preserve":
        command += [
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            "-ac", "2"
        ]

    command += [
        "-movflags", "+faststart",
        "-max_muxing_queue_size", "1024",
        str(output_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=1800
    )

    if result.returncode != 0:
        error = result.stderr[-3000:] if result.stderr else "Unknown FFmpeg error."
        raise RuntimeError(f"FFmpeg processing failed:\n{error}")

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError("FFmpeg did not produce a valid output file.")

    return {
        "status": "success",
        "output": str(output_path),
        "size_bytes": output_path.stat().st_size,
        "codec": codec,
        "quality": quality
    }
