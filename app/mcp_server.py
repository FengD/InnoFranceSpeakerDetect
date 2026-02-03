"""
MCP server for speaker detection.
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import requests

from mcp.server.fastmcp import FastMCP

from app.core import SpeakerDetector


def create_mcp(host: str, port: int) -> FastMCP:
    mcp = FastMCP("Speaker Detect", json_response=True, host=host, port=port)
    detector = SpeakerDetector()

    @mcp.tool()
    def detect_speaker(
        audio_path: str,
        output_path: Optional[str] = None,
        model_path: Optional[str] = None,
    ) -> dict:
        """
        Detect speaker profile from a single-speaker audio clip.

        Args:
            audio_path: Path to audio file (.wav or .mp3)
            output_path: Optional path to save detected JSON
            model_path: Optional model path override
        """
        try:
            path = Path(audio_path)
            if not path.exists():
                raise FileNotFoundError(f"Audio file not found: {audio_path}")
            if path.suffix.lower() not in {".wav", ".mp3"}:
                raise ValueError("Unsupported audio format, only .wav and .mp3 are supported")

            local_detector = detector if model_path is None else SpeakerDetector(model_path=model_path)
            result = local_detector.detect(str(path))

            if output_path:
                output_file = Path(output_path)
                output_file.parent.mkdir(parents=True, exist_ok=True)
                output_file.write_text(
                    json.dumps(result.speakers, ensure_ascii=False, indent=2), encoding="utf-8"
                )

            return {
                "success": True,
                "result": result.speakers,
                "raw_output": result.raw_output,
            }
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    @mcp.tool()
    def detect_speaker_from_url(
        audio_url: str,
        output_path: Optional[str] = None,
        model_path: Optional[str] = None,
    ) -> dict:
        """
        Download audio from URL and detect speaker profile.

        Args:
            audio_url: URL to audio file (.wav or .mp3)
            output_path: Optional path to save detected JSON
            model_path: Optional model path override
        """
        tmp_dir = Path(tempfile.mkdtemp(prefix="speaker-detect-"))
        try:
            audio_path = _download_audio(audio_url, tmp_dir)
            return detect_speaker(str(audio_path), output_path=output_path, model_path=model_path)
        except Exception as exc:
            return {"success": False, "error": str(exc)}
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    return mcp


def _download_audio(audio_url: str, target_dir: Path) -> Path:
    parsed = urlparse(audio_url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Invalid audio_url")
    suffix = Path(parsed.path).suffix.lower()
    if suffix not in {".wav", ".mp3"}:
        raise ValueError("Only .wav or .mp3 URLs are supported")
    target = target_dir / f"download{suffix}"
    with requests.get(audio_url, stream=True, timeout=30) as response:
        response.raise_for_status()
        with open(target, "wb") as out:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    out.write(chunk)
    return target


def _parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Speaker Detect MCP server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse"],
        default="stdio",
        help="MCP transport to use (default: stdio)",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Bind host for SSE transport (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Bind port for SSE transport (default: 8000)",
    )
    return parser.parse_args(argv)


def run_server(transport: str, host: str, port: int) -> None:
    mcp = create_mcp(host=host, port=port)
    if transport == "stdio":
        mcp.run()
        return
    if transport == "sse":
        mcp.run(transport="sse")
        return
    raise ValueError(f"Unsupported transport: {transport}")


def main(argv: Optional[list[str]] = None) -> None:
    args = _parse_args(argv)
    run_server(args.transport, args.host, args.port)


if __name__ == "__main__":
    main()
