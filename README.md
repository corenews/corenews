
# CoreNews Upload Method

CoreNews is a video processing platform built with Python, FastAPI and FFmpeg.

Its goal is to prepare videos with configurable encoding, resolution and frame-rate settings while checking the resulting file.

## Features

- MP4 and MOV uploads
- H.264 and H.265 encoding
- Configurable video resolution
- Frame-rate conversion
- Optional motion-compensated interpolation
- Audio preservation or removal
- Video analysis with FFprobe
- Output verification

## Project Structure

```text
corenews/
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── backend/
│   ├── app.py
│   ├── processor.py
│   ├── analyzer.py
│   └── verifier.py
├── requirements.txt
└── README.md
```

## Backend Requirements

- Python 3.10+
- FFmpeg
- FFprobe
- Dependencies listed in requirements.txt

## Installation

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Install FFmpeg and FFprobe separately using your hosting provider's supported installation method.

## Start the Backend

From the repository's root directory:

```bash
cd backend
uvicorn app:app --host 0.0.0.0 --port 8000
```

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | API information |
| `/api/health` | GET | Health check |
| `/api/analyze` | POST | Analyze a video |
| `/api/process` | POST | Process a video |

Interactive API documentation:

`/docs`

## Project Status

Backend modules created. Frontend and backend integration and deployment are still in progress.

## Disclaimer

CoreNews prepares video files for upload. It does not bypass platform compression or guarantee a particular platform encoding result.
