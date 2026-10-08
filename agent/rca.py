from dataclasses import dataclass, field
from typing import Any


@dataclass
class Hypothesis:
    """A possible root cause for an incident."""

    name: str
    description: str
    confidence: float = 0.0
    supporting_evidence: list[dict[str, Any]] = field(
        default_factory=list
    )
    contradicting_evidence: list[dict[str, Any]] = field(
        default_factory=list
    )


@dataclass
class RootCauseAnalysis:
    """Result of root-cause analysis."""

    hypotheses: list[Hypothesis] = field(default_factory=list)
    root_cause: str | None = None
    confidence: float = 0.0
    explanation: str | None = None
    recommendations: list[str] = field(default_factory=list)
