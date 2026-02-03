import logging
import shutil
import tempfile
from urllib.parse import urlparse
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, UploadFile, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import requests

from app.core import SpeakerDetector


APP_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = APP_DIR / "templates"
STATIC_DIR = APP_DIR / "static"

app = FastAPI(title="InnoFrance Speaker Detect", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

logger = logging.getLogger("speaker_detect")
logging.basicConfig(level=logging.INFO)

_detector: Optional[SpeakerDetector] = None


def _get_detector() -> SpeakerDetector:
    global _detector
    if _detector is None:
        _detector = SpeakerDetector()
    return _detector


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/health")
async def health():
    return {"ok": True}


@app.post("/api/detect")
async def detect_speaker(
    file: UploadFile = File(None),
    audio_url: str = Form(None),
):
    if not file and not audio_url:
        raise HTTPException(status_code=400, detail="Provide file or audio_url")

    tmp_dir = Path(tempfile.mkdtemp(prefix="speaker-detect-"))
    temp_path: Optional[Path] = None

    try:
        if audio_url:
            temp_path = _download_audio(audio_url, tmp_dir)
        elif file:
            suffix = Path(file.filename or "audio.wav").suffix or ".wav"
            temp_path = tmp_dir / f"upload{suffix}"
            with open(temp_path, "wb") as out:
                shutil.copyfileobj(file.file, out)
        else:
            raise HTTPException(status_code=400, detail="Provide file or audio_url")

        detector = _get_detector()
        result = detector.detect(str(temp_path))
        return {"success": True, "result": result.speakers, "raw_output": result.raw_output}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("speaker_detect_failed", exc_info=exc)
        return JSONResponse(status_code=500, content={"success": False, "error": str(exc)})
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _download_audio(audio_url: str, target_dir: Path) -> Path:
    parsed = urlparse(audio_url)
    if parsed.scheme not in {"http", "https"}:
        raise HTTPException(status_code=400, detail="Invalid audio_url")
    suffix = Path(parsed.path).suffix.lower()
    if suffix not in {".wav", ".mp3"}:
        raise HTTPException(status_code=400, detail="Only .wav or .mp3 URLs are supported")
    target = target_dir / f"download{suffix}"
    try:
        with requests.get(audio_url, stream=True, timeout=30) as response:
            response.raise_for_status()
            with open(target, "wb") as out:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        out.write(chunk)
    except requests.RequestException as exc:
        raise HTTPException(status_code=400, detail=f"Failed to download audio: {exc}") from exc
    return target
