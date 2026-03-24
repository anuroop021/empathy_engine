# The Empathy Engine

The Empathy Engine is a lightweight Python service that turns plain text into emotionally modulated speech. It detects the tone of the input, scales the emotional intensity, maps that result to voice controls, and produces a playable `.wav` file using the built-in Windows speech engine.

## Features

- Accepts free-form text through a CLI or a small browser-based demo
- Classifies text into `happy`, `frustrated`, `concerned`, `inquisitive`, or `neutral`
- Modulates three vocal parameters:
  - `rate`
  - `pitch`
  - `volume`
- Uses intensity scaling so stronger language causes stronger voice modulation
- Exports playable `.wav` audio files into the `outputs/` folder

## Why This Design

This implementation is designed to be easy to run on a Windows machine without API keys or paid services:

- Emotion detection uses a transparent rule-based analyzer built from sentiment, concern, and question-oriented lexicons.
- Vocal modulation uses Windows SAPI with SSML, which gives direct control over `pitch`, `rate`, and `volume`.
- The web demo uses only the Python standard library, so setup stays minimal.

## Project Structure

```text
.
├── empathy_engine/
│   ├── __init__.py
│   ├── cli.py
│   ├── emotion.py
│   ├── server.py
│   └── synthesizer.py
└── README.md
```

## Requirements

- Windows
- Python 3.10+
- Windows PowerShell available at:
  - `C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe`

No third-party Python dependencies are required.

## Setup

1. Clone the repository.
2. Open a terminal in the project folder.
3. Optionally create a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

## Run The CLI

Generate a WAV file directly from text:

```powershell
python -m empathy_engine.cli --text "We are thrilled to share the great news with you!"
```

You can also choose the output path:

```powershell
python -m empathy_engine.cli --text "I'm sorry this issue has been so frustrating." --output outputs\frustrated.wav
```

If you omit `--text`, the CLI will prompt you interactively.

## Run The Web Demo

Start the local demo server:

```powershell
python -m empathy_engine.server
```

Then open `http://127.0.0.1:8000` in your browser, paste text, and generate audio with an embedded player.

## Emotion-To-Voice Mapping

The engine first scores the text using emotion lexicons plus punctuation-based cues:

- Positive words and emphatic punctuation increase the `happy` score.
- Negative words plus emphasis increase the `frustrated` score.
- Worry-related words increase the `concerned` score.
- Question words and question marks increase the `inquisitive` score.
- If no strong signal is present, the text is treated as `neutral`.

The winning emotion is paired with an intensity score from `0.2` to `1.0`. That intensity scales the vocal profile:

| Emotion | Rate | Pitch | Volume | Intended delivery |
|---|---:|---:|---:|---|
| Happy | Faster | Higher | Slightly louder | Warm, upbeat, energetic |
| Frustrated | Slower | Lower | Louder | Controlled but firm |
| Concerned | Slower | Lower | Softer | Calm, patient, reassuring |
| Inquisitive | Slightly faster | Higher | Medium | Curious, engaging |
| Neutral | Baseline | Baseline | Medium | Balanced, steady |

## Example

Input:

```text
This is the best news ever! We are absolutely thrilled.
```

Typical output:

- Emotion: `happy`
- Intensity: high
- Voice profile: faster rate, higher pitch, louder volume
- Audio file: `outputs/empathy_<timestamp>.wav`

## Notes

- The audio engine relies on Windows SAPI, so this project is Windows-focused.
- The rule-based emotion detector is intentionally easy to inspect and explain. A future version could swap in VADER or a transformer classifier while keeping the same synthesis layer.
- Because this uses SSML, the project can be extended later with pauses, emphasis, or per-word emphasis controls.
