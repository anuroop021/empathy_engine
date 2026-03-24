from __future__ import annotations

from dataclasses import dataclass
import math
import re


WORD_PATTERN = re.compile(r"[A-Za-z']+")

POSITIVE_WORDS = {
    "amazing",
    "awesome",
    "best",
    "brilliant",
    "celebrate",
    "delighted",
    "excellent",
    "excited",
    "fantastic",
    "glad",
    "great",
    "happy",
    "love",
    "nice",
    "perfect",
    "pleased",
    "success",
    "thrilled",
    "wonderful",
}

NEGATIVE_WORDS = {
    "angry",
    "annoyed",
    "awful",
    "bad",
    "broken",
    "disappointed",
    "frustrated",
    "furious",
    "hate",
    "issue",
    "problem",
    "terrible",
    "upset",
    "worst",
    "wrong",
}

CONCERN_WORDS = {
    "afraid",
    "anxious",
    "concern",
    "concerned",
    "confused",
    "careful",
    "difficult",
    "nervous",
    "risk",
    "sorry",
    "trouble",
    "uncertain",
    "unsure",
    "worry",
    "worried",
}

INQUISITIVE_WORDS = {
    "can",
    "could",
    "curious",
    "explain",
    "help",
    "how",
    "maybe",
    "perhaps",
    "should",
    "what",
    "when",
    "where",
    "why",
    "would",
}

INTENSIFIERS = {
    "absolutely",
    "extremely",
    "incredibly",
    "really",
    "so",
    "super",
    "totally",
    "very",
}


@dataclass(slots=True)
class EmotionAnalysis:
    label: str
    intensity: float
    confidence: float
    scores: dict[str, float]


def _tokenize(text: str) -> list[str]:
    return [match.group(0).lower() for match in WORD_PATTERN.finditer(text)]


def _normalized_count(words: list[str], lexicon: set[str]) -> float:
    if not words:
        return 0.0
    return sum(1 for word in words if word in lexicon) / len(words)


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def analyze_emotion(text: str) -> EmotionAnalysis:
    words = _tokenize(text)
    exclamations = text.count("!")
    questions = text.count("?")
    uppercase_tokens = sum(1 for token in re.findall(r"\b[A-Z]{2,}\b", text))
    intensifier_hits = sum(1 for word in words if word in INTENSIFIERS)

    positive_score = _normalized_count(words, POSITIVE_WORDS)
    negative_score = _normalized_count(words, NEGATIVE_WORDS)
    concern_score = _normalized_count(words, CONCERN_WORDS)
    inquisitive_score = _normalized_count(words, INQUISITIVE_WORDS)

    emphasis = exclamations * 0.08 + uppercase_tokens * 0.05 + intensifier_hits * 0.05
    uncertainty = questions * 0.08

    scores = {
        "happy": positive_score + emphasis,
        "frustrated": negative_score + emphasis * 0.6,
        "concerned": concern_score + uncertainty * 0.8,
        "inquisitive": inquisitive_score + uncertainty + (0.04 if text.strip().endswith("?") else 0.0),
        "neutral": 0.12,
    }

    best_label = max(scores, key=scores.get)
    sorted_scores = sorted(scores.values(), reverse=True)
    margin = sorted_scores[0] - sorted_scores[1]
    confidence = _clamp(0.45 + margin * 4.0, 0.45, 0.98)

    raw_intensity = (
        scores[best_label] * 3.2
        + exclamations * 0.07
        + questions * 0.03
        + uppercase_tokens * 0.04
        + intensifier_hits * 0.05
    )
    intensity = _clamp(0.2 + math.tanh(raw_intensity), 0.2, 1.0)

    if best_label == "neutral" and (positive_score > 0.02 or negative_score > 0.02):
        best_label = "happy" if positive_score >= negative_score else "frustrated"

    return EmotionAnalysis(
        label=best_label,
        intensity=round(intensity, 2),
        confidence=round(confidence, 2),
        scores={label: round(score, 3) for label, score in scores.items()},
    )
