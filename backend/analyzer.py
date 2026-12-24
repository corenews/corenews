
import json
import shutil
import subprocess
from pathlib import Path
from fractions import Fraction


APP_NAME = "CORENEWS VIDEO ANALYZER"
VERSION = "1.0.0"


def check_ffprobe():
    if not shutil.which("ffprobe"):
        raise RuntimeError(
            "FFprobe is not installed or is not available in PATH."
        )


def parse_fps(value):
    """Convert an FFprobe frame-rate value into a number."""
    if not value or value in ("0/0", "N/A"):
        return None

    try:
        return round(float(Fraction(value)), 3)
    except (ValueError, ZeroDivisionError):
        return None


def analyze_video(file_path):
    """Read technical video and audio information using FFprobe."""

    check_ffprobe()

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError("Video file was not found.")

    if file_path.stat().st_size == 0:
        raise ValueError("Video file is empty.")

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        (
            "format=duration,size,bit_rate,format_name:"
            "stream=index,codec_type,codec_name,profile,"
            "width,height,pix_fmt,r_frame_rate,avg_frame_rate,"
            "bit_rate,duration,sample_rate,channels,channel_layout"
        ),
        "-of", "json",
        str(file_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=60
    )

    if result.returncode != 0:
        raise RuntimeError(
            "FFprobe analysis failed: " + result.stderr[-2000:]
        )

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError("FFprobe returned invalid data.")

    streams = data.get("streams", [])
    format_data = data.get("format", {})

    video = next(
        (stream for stream in streams
         if stream.get("codec_type") == "video"),
        None
    )

    audio = next(
        (stream for stream in streams
         if stream.get("codec_type") == "audio"),
        None
    )

    if video is None:
        raise ValueError("No video stream was found.")

    width = video.get("width")
    height = video.get("height")

    fps = parse_fps(video.get("avg_frame_rate"))
    if fps is None:
        fps = parse_fps(video.get("r_frame_rate"))

    duration_value = (
        format_data.get("duration")
        or video.get("duration")
    )

    try:
        duration = round(float(duration_value), 3)
    except (TypeError, ValueError):
        duration = None

    file_size = file_path.stat().st_size

    return {
        "status": "success",
        "file": {
            "name": file_path.name,
            "size_bytes": file_size,
            "size_mb": round(file_size / (1024 * 1024), 2)
        },
        "video": {
            "codec": video.get("codec_name"),
            "profile": video.get("profile"),
            "width": width,
            "height": height,
            "resolution": (
                f"{width}x{height}"
                if width and height else None
            ),
            "aspect_ratio": (
                round(width / height, 4)
                if width and height else None
            ),
            "pixel_format": video.get("pix_fmt"),
            "fps": fps,
            "average_frame_rate": video.get("avg_frame_rate"),
            "nominal_frame_rate": video.get("r_frame_rate"),
            "bitrate": video.get("bit_rate")
        },
        "audio": {
            "present": audio is not None,
            "codec": audio.get("codec_name") if audio else None,
            "sample_rate": audio.get("sample_rate") if audio else None,
            "channels": audio.get("channels") if audio else None,
            "channel_layout": (
                audio.get("channel_layout") if audio else None
            )
        },
        "container": {
            "format": format_data.get("format_name"),
            "duration_seconds": duration,
            "bitrate": format_data.get("bit_rate")
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Analyze a video with CoreNews."
    )
    parser.add_argument("video", help="Path to the video file")
    args = parser.parse_args()

    try:
        report = analyze_video(args.video)
        print(json.dumps(report, indent=4))
    except Exception as error:
        print(f"ANALYSIS ERROR: {error}")
        raise SystemExit(1)
