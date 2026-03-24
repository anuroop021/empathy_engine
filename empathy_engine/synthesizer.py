from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import subprocess
from xml.sax.saxutils import escape

from .emotion import EmotionAnalysis, analyze_emotion


WINDOWS_POWERSHELL = r"C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe"


@dataclass(slots=True)
class VoiceProfile:
    emotion: str
    rate_pct: int
    pitch_pct: int
    volume_pct: int


def _scaled(base: int, ceiling: int, intensity: float) -> int:
    return round(base + (ceiling - base) * intensity)


def voice_profile_for(analysis: EmotionAnalysis) -> VoiceProfile:
    intensity = analysis.intensity
    emotion = analysis.label

    if emotion == "happy":
        return VoiceProfile(
            emotion=emotion,
            rate_pct=_scaled(6, 22, intensity),
            pitch_pct=_scaled(8, 24, intensity),
            volume_pct=_scaled(88, 100, intensity),
        )
    if emotion == "frustrated":
        return VoiceProfile(
            emotion=emotion,
            rate_pct=_scaled(-6, -18, intensity),
            pitch_pct=_scaled(-4, -12, intensity),
            volume_pct=_scaled(92, 100, intensity),
        )
    if emotion == "concerned":
        return VoiceProfile(
            emotion=emotion,
            rate_pct=_scaled(-4, -14, intensity),
            pitch_pct=_scaled(-2, -8, intensity),
            volume_pct=_scaled(72, 86, intensity),
        )
    if emotion == "inquisitive":
        return VoiceProfile(
            emotion=emotion,
            rate_pct=_scaled(0, 10, intensity),
            pitch_pct=_scaled(4, 14, intensity),
            volume_pct=_scaled(78, 90, intensity),
        )
    return VoiceProfile(
        emotion="neutral",
        rate_pct=0,
        pitch_pct=0,
        volume_pct=82,
    )


def _build_ssml(text: str, voice: VoiceProfile) -> str:
    escaped_text = escape(text)
    rate = f"{voice.rate_pct:+d}%"
    pitch = f"{voice.pitch_pct:+d}%"
    volume = f"{voice.volume_pct}%"
    return (
        '<speak version="1.0" '
        'xmlns="http://www.w3.org/2001/10/synthesis" '
        'xml:lang="en-US">'
        f'<prosody rate="{rate}" pitch="{pitch}" volume="{volume}">'
        f"{escaped_text}"
        "</prosody>"
        "</speak>"
    )


def synthesize_to_file(text: str, output_path: str | Path) -> tuple[EmotionAnalysis, VoiceProfile]:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    analysis = analyze_emotion(text)
    profile = voice_profile_for(analysis)
    ssml = _build_ssml(text, profile)

    script = (
        "$voice = New-Object -ComObject SAPI.SpVoice; "
        "$stream = New-Object -ComObject SAPI.SpFileStream; "
        "$stream.Open($env:EMPATHY_OUT_PATH, 3, $false); "
        "$voice.AudioOutputStream = $stream; "
        "$voice.Speak($env:EMPATHY_SSML, 9) | Out-Null; "
        "$stream.Close();"
    )
    environment = os.environ.copy()
    environment["EMPATHY_OUT_PATH"] = str(output.resolve())
    environment["EMPATHY_SSML"] = ssml

    command = [WINDOWS_POWERSHELL, "-NoProfile", "-Command", script]
    completed = subprocess.run(command, capture_output=True, text=True, env=environment)
    if completed.returncode != 0:
        stderr = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(f"Speech synthesis failed: {stderr}")

    return analysis, profile
