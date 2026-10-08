from dataclasses import dataclass, field
from typing import Any


@dataclass
class DiagnosisReport:
    """Structured final diagnosis for a network incident."""

    root_cause: str | None = None
    confidence: float = 0.0
    explanation: str | None = None

    supporting_evidence: list[dict[str, Any]] = field(default_factory=list)
    contradicting_evidence: list[dict[str, Any]] = field(default_factory=list)

    recommendations: list[str] = field(default_factory=list)
    uncertainty: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root_cause": self.root_cause,
            "confidence": self.confidence,
            "explanation": self.explanation,
            "supporting_evidence": self.supporting_evidence,
            "contradicting_evidence": self.contradicting_evidence,
            "recommendations": self.recommendations,
            "uncertainty": self.uncertainty,
        }
