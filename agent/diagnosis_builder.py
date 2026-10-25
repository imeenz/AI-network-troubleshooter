from typing import Any

from agent.diagnosis import DiagnosisReport
from agent.rca import Hypothesis, RootCauseAnalysis


class DiagnosisBuilder:
    """Build a structured diagnosis report from RCA results."""

    @staticmethod
    def _collect_evidence(
        hypotheses: list[Hypothesis],
        attribute: str,
    ) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []

        for hypothesis in hypotheses:
            evidence_items = getattr(hypothesis, attribute)

            for evidence in evidence_items:
                item = dict(evidence)
                item["hypothesis"] = hypothesis.name

                if item not in collected:
                    collected.append(item)

        return collected

    def build(self, analysis: RootCauseAnalysis) -> DiagnosisReport:
        if not analysis.hypotheses:
            return DiagnosisReport(
                explanation="No hypotheses were available for analysis.",
                uncertainty=[
                    "The investigation did not produce enough evidence "
                    "to generate a root-cause hypothesis."
                ],
            )

        best = analysis.hypotheses[0]
        uncertainty: list[str] = []

        if analysis.confidence < 0.5:
            uncertainty.append(
                "The available evidence is insufficient to identify "
                "a reliable root cause."
            )
        elif analysis.confidence < 0.75:
            uncertainty.append(
                "The root cause is probable, but additional diagnostic "
                "evidence may be required."
            )

        if any(
            hypothesis.contradicting_evidence
            for hypothesis in analysis.hypotheses
        ):
            uncertainty.append(
                "Some evidence contradicts one or more hypotheses."
            )

        return DiagnosisReport(
            root_cause=analysis.root_cause,
            confidence=analysis.confidence,
            explanation=analysis.explanation,
            supporting_evidence=self._collect_evidence(
                analysis.hypotheses,
                "supporting_evidence",
            ),
            contradicting_evidence=self._collect_evidence(
                analysis.hypotheses,
                "contradicting_evidence",
            ),
            recommendations=analysis.recommendations,
            uncertainty=uncertainty,
        )
