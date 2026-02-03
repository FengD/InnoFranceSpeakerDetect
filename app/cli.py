"""
CLI tool for speaker detection using Kimi-Audio.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from app.core import SpeakerDetector


@click.command()
@click.argument("audio_path", type=click.Path(exists=True, path_type=Path))
@click.option("--output", "-o", "output_path", type=click.Path(path_type=Path), default=None)
@click.option("--model-path", default=None, help="Override Kimi-Audio model path.")
@click.option("--raw", "show_raw", is_flag=True, default=False, help="Print raw model output.")
def main(audio_path: Path, output_path: Path, model_path: str, show_raw: bool) -> None:
    """
    Detect speaker profile from a single-speaker audio clip.
    """
    try:
        detector = SpeakerDetector(model_path=model_path)
        result = detector.detect(str(audio_path))
        payload = result.speakers

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            click.echo(f"Saved: {output_path}", err=True)
        else:
            click.echo(json.dumps(payload, ensure_ascii=False, indent=2))

        if show_raw:
            click.echo("\nRaw model output:\n", err=True)
            click.echo(result.raw_output, err=True)

        sys.exit(0)
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
