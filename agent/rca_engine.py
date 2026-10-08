from typing import Any

from agent.evidence_mapper import EvidenceMapper
from agent.rca import Hypothesis, RootCauseAnalysis


class RCAEngine:
    """Analyzes hypotheses against diagnostic evidence."""

    def __init__(
        self,
        evidence_mapper: EvidenceMapper | None = None,
    ) -> None:
        self.evidence_mapper = evidence_mapper or EvidenceMapper()

    def score_hypothesis(
        self,
        hypothesis: Hypothesis,
    ) -> float:
        supporting = len(hypothesis.supporting_evidence)
        contradicting = len(hypothesis.contradicting_evidence)

        total = supporting + contradicting

        if total == 0:
            hypothesis.confidence = 0.0
            return 0.0

        score = supporting / total
        hypothesis.confidence = round(score, 2)

        return hypothesis.confidence

    def analyze(
        self,
        hypotheses: list[Hypothesis],
        evidence: list[dict[str, Any]] | None = None,
    ) -> RootCauseAnalysis:
        if not hypotheses:
            return RootCauseAnalysis()

        if evidence is not None:
            hypotheses = self.evidence_mapper.map_evidence(
                hypotheses=hypotheses,
                evidence=evidence,
            )

        for hypothesis in hypotheses:
            self.score_hypothesis(hypothesis)

        ranked = sorted(
            hypotheses,
            key=lambda item: (
                item.confidence,
                len(item.supporting_evidence),
                -len(item.contradicting_evidence),
            ),
            reverse=True,
        )

        best = ranked[0]

        if best.confidence >= 0.75:
            explanation = (
                f"High-confidence root cause: {best.description}"
            )
        elif best.confidence >= 0.5:
            explanation = (
                f"Probable root cause, but additional evidence "
                f"may be required: {best.description}"
            )
        else:
            explanation = (
                "The available evidence is insufficient to "
                "identify a reliable root cause."
            )

        return RootCauseAnalysis(
            hypotheses=ranked,
            root_cause=(
                best.name
                if best.confidence >= 0.5
                else None
            ),
            confidence=best.confidence,
            explanation=explanation,
        )
