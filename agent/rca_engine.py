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

    def score_hypothesis(self, hypothesis: Hypothesis) -> float:
        supporting = len(hypothesis.supporting_evidence)
        contradicting = len(hypothesis.contradicting_evidence)
        total = supporting + contradicting

        if total == 0:
            hypothesis.confidence = 0.0
            return 0.0

        hypothesis.confidence = round(supporting / total, 2)
        return hypothesis.confidence

    def analyze(
        self,
        hypotheses: list[Hypothesis],
        evidence: list[dict[str, Any]] | None = None,
    ) -> RootCauseAnalysis:
        if not hypotheses:
            return RootCauseAnalysis()

        # Remap evidence only when a separate evidence list is provided.
        # Otherwise, preserve evidence already attached to each hypothesis.
        if evidence is not None:
            self.evidence_mapper.map_evidence(
                hypotheses=hypotheses,
                evidence=evidence,
            )

        for hypothesis in hypotheses:
            self.score_hypothesis(hypothesis)

        # Prefer hypotheses with actual evidence over hypotheses with none.
        # Among evidence-backed hypotheses, retain the existing scoring logic.
        ranked = sorted(
            hypotheses,
            key=lambda item: (
                bool(
                    item.supporting_evidence
                    or item.contradicting_evidence
                ),
                item.confidence,
                len(item.supporting_evidence),
                -len(item.contradicting_evidence),
            ),
            reverse=True,
        )

        best = ranked[0]
        has_evidence = bool(
            best.supporting_evidence or best.contradicting_evidence
        )

        if not has_evidence:
            root_cause = None
            confidence = 0.0
            explanation = (
                "The available diagnostics do not provide enough "
                "relevant evidence to evaluate the proposed root causes."
            )
        elif best.supporting_evidence and best.confidence >= 0.75:
            root_cause = best.name
            confidence = best.confidence
            explanation = (
                f"Evidence supports the probable root cause: "
                f"{best.description}"
            )
        elif best.supporting_evidence:
            root_cause = None
            confidence = best.confidence
            explanation = (
                f"Evidence suggests a possible cause: {best.description} "
                "but confidence is below the 0.75 confirmation threshold."
         )

        else:
            root_cause = None
            confidence = 0.0
            explanation = (
                "The available evidence does not support a reliable "
                "root-cause determination."
            )

        return RootCauseAnalysis(
            hypotheses=ranked,
            root_cause=root_cause,
            confidence=confidence,
            explanation=explanation,
        )
