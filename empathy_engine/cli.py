from __future__ import annotations

import argparse
from pathlib import Path
import textwrap
import time

from .synthesizer import synthesize_to_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate emotionally modulated speech from text."
    )
    parser.add_argument("--text", help="Text to analyze and synthesize.")
    parser.add_argument(
        "--output",
        default=None,
        help="Output WAV path. Defaults to outputs/empathy_<timestamp>.wav",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    text = args.text
    if not text:
        text = input("Enter text for the Empathy Engine: ").strip()

    if not text:
        raise SystemExit("No text provided.")

    default_output = Path("outputs") / f"empathy_{int(time.time())}.wav"
    output_path = Path(args.output) if args.output else default_output

    analysis, profile = synthesize_to_file(text, output_path)

    print(
        textwrap.dedent(
            f"""
            Empathy Engine Result
            ---------------------
            Emotion: {analysis.label}
            Intensity: {analysis.intensity}
            Confidence: {analysis.confidence}
            Rate: {profile.rate_pct:+d}%
            Pitch: {profile.pitch_pct:+d}%
            Volume: {profile.volume_pct}%
            Output: {output_path.resolve()}
            """
        ).strip()
    )


if __name__ == "__main__":
    main()
