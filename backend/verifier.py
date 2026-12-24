
from pathlib import Path

from analyzer import analyze_video


APP_NAME = "CORENEWS VIDEO VERIFIER"
VERSION = "1.0.0"


def verify_video(input_path, output_path, settings):
    """Compare the original and processed video."""

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.is_file():
        raise FileNotFoundError("Original video was not found.")

    if not output_path.is_file():
        raise FileNotFoundError("Processed video was not found.")

    original = analyze_video(input_path)
    output = analyze_video(output_path)

    original_video = original["video"]
    output_video = output["video"]

    original_audio = original["audio"]
    output_audio = output["audio"]

    checks = []

    def add_check(name, passed, expected, actual):
        checks.append({
            "name": name,
            "passed": bool(passed),
            "expected": expected,
            "actual": actual
        })

    # 1. File validity
    add_check(
        "Output file is not empty",
        output["file"]["size_bytes"] > 0,
        "Greater than 0 bytes",
        output["file"]["size_bytes"]
    )

    # 2. Video codec
    expected_codec = {
        "libx264": "h264",
        "libx265": "hevc"
    }.get(settings.get("codec", "libx264"))

    add_check(
        "Video codec",
        output_video["codec"] == expected_codec,
        expected_codec,
        output_video["codec"]
    )

    # 3. Resolution
    resolution = settings.get("resolution", "source")

    if resolution == "source":
        expected_resolution = original_video["resolution"]
    else:
        expected_resolution = resolution

    add_check(
        "Resolution",
        output_video["resolution"] == expected_resolution,
        expected_resolution,
        output_video["resolution"]
    )

    # 4. Frame rate
    interpolation = settings.get("interpolation", "off")
    frame_rate = settings.get("frame_rate", "source")

    if interpolation != "off":
        expected_fps = float(interpolation)
    elif frame_rate != "source":
        expected_fps = float(frame_rate)
    else:
        expected_fps = original_video["fps"]

    actual_fps = output_video["fps"]

    if expected_fps is None or actual_fps is None:
        fps_passed = False
    else:
        fps_passed = abs(actual_fps - expected_fps) <= 1.0

    add_check(
        "Frame rate",
        fps_passed,
        expected_fps,
        actual_fps
    )

    # 5. Pixel format
    add_check(
        "Pixel format",
        output_video["pixel_format"] == "yuv420p",
        "yuv420p",
        output_video["pixel_format"]
    )

    # 6. Audio
    audio_setting = settings.get("audio", "preserve")

    if audio_setting == "remove":
        audio_passed = not output_audio["present"]
        expected_audio = "No audio"
    else:
        audio_passed = (
            output_audio["present"] == original_audio["present"]
        )
        expected_audio = (
            "Audio preserved"
            if original_audio["present"]
            else "No audio in original"
        )

    add_check(
        "Audio",
        audio_passed,
        expected_audio,
        output_audio["codec"] if output_audio["present"] else "No audio"
    )

    # Final result
    passed_count = sum(check["passed"] for check in checks)
    total_count = len(checks)
    all_passed = passed_count == total_count

    return {
        "status": "passed" if all_passed else "failed",
        "passed_checks": passed_count,
        "total_checks": total_count,
        "checks": checks,
        "original": original,
        "output": output
    }


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(
        description="Verify a CoreNews processed video."
    )

    parser.add_argument("original", help="Original video path")
    parser.add_argument("output", help="Processed video path")
    parser.add_argument("--resolution", default="source")
    parser.add_argument("--frame-rate", default="source")
    parser.add_argument("--codec", default="libx264")
    parser.add_argument("--interpolation", default="off")
    parser.add_argument("--audio", default="preserve")

    args = parser.parse_args()

    settings = {
        "resolution": args.resolution,
        "frame_rate": args.frame_rate,
        "codec": args.codec,
        "interpolation": args.interpolation,
        "audio": args.audio
    }

    try:
        report = verify_video(
            args.original,
            args.output,
            settings
        )

        print(json.dumps(report, indent=4))

        if report["status"] != "passed":
            raise SystemExit(1)

    except Exception as error:
        print(f"VERIFICATION ERROR: {error}")
        raise SystemExit(1)
