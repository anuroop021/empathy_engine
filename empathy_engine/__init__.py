"""Empathy Engine package."""

from .emotion import EmotionAnalysis, analyze_emotion
from .synthesizer import VoiceProfile, synthesize_to_file

__all__ = [
    "EmotionAnalysis",
    "VoiceProfile",
    "analyze_emotion",
    "synthesize_to_file",
]
