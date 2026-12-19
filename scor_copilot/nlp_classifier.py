"""Pure-Python NLP heuristic classifier for carrier tracking notes and EDI remarks."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable

from .models import ExceptionCategory, NoteClassification

_TOKEN_RE = re.compile(r"[a-z0-9_/-]+")

# Weighted phrase and token lexicons mapped to supply-chain exception categories.
_CATEGORY_LEXICONS: dict[ExceptionCategory, dict[str, float]] = {
    ExceptionCategory.CUSTOMS_HOLD: {
        "customs": 2.4,
        "hold": 1.8,
        "inspection": 2.2,
        "x-ray": 2.4,
        "manifest": 1.4,
        "hs code": 2.5,
        "tariff": 2.0,
        "broker": 1.5,
        "clearance delayed": 2.8,
        "red channel": 2.9,
        "quarantine": 2.3,
    },
    ExceptionCategory.PORT_CONGESTION: {
        "congestion": 2.8,
        "berth": 2.3,
        "anchorage": 2.4,
        "queue": 1.9,
        "terminal": 1.5,
        "crane": 1.8,
        "backlog": 2.3,
        "yard density": 2.7,
        "vessel waiting": 2.6,
        "port strike": 3.0,
    },
    ExceptionCategory.TRANSSHIPMENT_DELAY: {
        "transshipment": 2.6,
        "missed connection": 2.9,
        "rolled": 2.1,
        "feeder": 2.0,
        "discharge": 1.3,
        "re-stowed": 2.4,
        "omitted port": 2.8,
        "blank sailing": 2.7,
    },
    ExceptionCategory.DETENTION_DEMURRAGE_RISK: {
        "demurrage": 3.0,
        "detention": 3.0,
        "free time": 2.4,
        "last free day": 3.0,
        "lfd": 2.8,
        "chassis": 1.9,
        "gate-out": 1.6,
        "storage charge": 2.6,
        "pickup delayed": 2.2,
    },
    ExceptionCategory.DOCUMENTATION_MISMATCH: {
        "bill of lading": 2.5,
        "b/l": 2.4,
        "discrepancy": 2.7,
        "invoice": 1.7,
        "packing list": 2.2,
        "missing certificate": 2.8,
        "telex release": 2.4,
        "amendment": 2.0,
        "mismatch": 2.5,
    },
    ExceptionCategory.TEMPERATURE_EXCURSION: {
        "reefer": 2.5,
        "temperature": 2.4,
        "excursion": 2.9,
        "cold chain": 2.8,
        "genset": 2.4,
        "thermal": 2.2,
        "spoilage": 2.8,
        "out of range": 2.7,
    },
    ExceptionCategory.CARRIER_CAPACITY_ROLL: {
        "rolled over": 2.8,
        "overbooked": 2.8,
        "shut out": 2.7,
        "space constraint": 2.6,
        "equipment shortage": 2.5,
        "cut and run": 2.8,
    },
}

_NEGATIVE_MODIFIERS = {
    "urgent": 0.15,
    "critical": 0.2,
    "severe": 0.2,
    "exceeded": 0.15,
    "blocked": 0.18,
    "escalated": 0.18,
    "overdue": 0.15,
    "penalty": 0.18,
}

_BENIGN_PHRASES = {
    "cleared",
    "released",
    "departed on schedule",
    "in transit normal",
    "delivered",
    "no exceptions",
    "gate in complete",
}


class TrackingNoteClassifier:
    """Lightweight NLP classifier for carrier remarks, EDI notes, and port advisories."""

    def __init__(self, min_score_threshold: float = 1.5) -> None:
        self.min_score_threshold = min_score_threshold

    def classify_text(self, text: str) -> NoteClassification:
        """Classify a single tracking note into an exception category."""
        normalized = " ".join(text.lower().strip().split())
        if not normalized:
            return NoteClassification(
                category=ExceptionCategory.ON_TRACK,
                confidence=0.9,
                matched_signals=[],
                sentiment_risk=0.0,
            )

        tokens = set(_TOKEN_RE.findall(normalized))
        scores: dict[ExceptionCategory, float] = {}
        signals: dict[ExceptionCategory, list[str]] = {}

        for category, lexicon in _CATEGORY_LEXICONS.items():
            total = 0.0
            hits: list[str] = []
            for phrase, weight in lexicon.items():
                if " " in phrase or "/" in phrase or "-" in phrase:
                    matched = phrase in normalized
                else:
                    matched = phrase in tokens or phrase in normalized
                if matched:
                    total += weight
                    hits.append(phrase)
            if total > 0:
                scores[category] = total
                signals[category] = hits

        benign_hits = sum(1 for phrase in _BENIGN_PHRASES if phrase in normalized)
        severity_boost = sum(
            bonus for word, bonus in _NEGATIVE_MODIFIERS.items() if word in tokens
        )

        if not scores:
            risk = 0.05 if benign_hits > 0 else 0.15
            return NoteClassification(
                category=ExceptionCategory.ON_TRACK,
                confidence=0.85 if benign_hits > 0 else 0.65,
                matched_signals=[],
                sentiment_risk=risk,
            )

        best_category = max(scores, key=lambda cat: scores[cat])
        best_score = scores[best_category]

        # Discount benign phrases like "customs cleared" if no disruption words exist
        if benign_hits > 0 and severity_boost == 0 and best_score < 3.0:
            best_score = max(0.0, best_score - 1.5 * benign_hits)

        if best_score < self.min_score_threshold:
            return NoteClassification(
                category=ExceptionCategory.ON_TRACK,
                confidence=0.72,
                matched_signals=signals.get(best_category, []),
                sentiment_risk=0.15,
            )

        # Logistic squashing for calibrated confidence in [0.55, 0.99]
        confidence = round(min(0.99, 0.50 + 0.49 * (1.0 - math.exp(-0.42 * best_score))), 3)
        sentiment_risk = round(min(1.0, 0.35 + 0.12 * best_score + severity_boost), 3)

        return NoteClassification(
            category=best_category,
            confidence=confidence,
            matched_signals=signals[best_category],
            sentiment_risk=sentiment_risk,
        )

    def classify_notes(self, notes: Iterable[str]) -> NoteClassification:
        """Aggregate multiple tracking notes for a shipment into the primary signal."""
        combined = " | ".join(note.strip() for note in notes if note and note.strip())
        return self.classify_text(combined)
