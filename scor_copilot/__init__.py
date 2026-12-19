"""Logistics Shipment-Exception & SCOR AI Copilot.

Zero-dependency Python core engine for detecting shipment anomalies,
classifying carrier tracking notes via NLP heuristics, computing SCOR
supply-chain KPIs, and generating prioritized remediation playbooks.
"""

from .detector import ShipmentAnomalyDetector
from .models import (
    CopilotReport,
    ExceptionAlert,
    ExceptionCategory,
    MilestoneEvent,
    RemediationAction,
    SCORMetrics,
    Severity,
    ShipmentRecord,
)
from .nlp_classifier import TrackingNoteClassifier
from .recommender import RemediationCopilot
from .sample_data import get_sample_shipments
from .scor import SCORCalculator

__all__ = [
    "CopilotReport",
    "ExceptionAlert",
    "ExceptionCategory",
    "MilestoneEvent",
    "RemediationAction",
    "RemediationCopilot",
    "SCORCalculator",
    "SCORMetrics",
    "Severity",
    "ShipmentAnomalyDetector",
    "ShipmentRecord",
    "TrackingNoteClassifier",
    "get_sample_shipments",
]

__version__ = "0.1.0"
