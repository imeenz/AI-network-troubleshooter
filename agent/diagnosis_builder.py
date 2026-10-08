from agent.diagnosis import DiagnosisReport
from agent.rca import RootCauseAnalysis


class DiagnosisBuilder:
    """Builds a structured diagnosis report from RCA results."""

    def build(
        self,
        analysis: RootCauseAnalysis,
    ) -> DiagnosisReport:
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

        if best.contradicting_evidence:
            uncertainty.append(
                "Some evidence contradicts the leading hypothesis."
            )

        return DiagnosisReport(
            root_cause=analysis.root_cause,
            confidence=analysis.confidence,
            explanation=analysis.explanation,
            supporting_evidence=best.supporting_evidence,
            contradicting_evidence=best.contradicting_evidence,
            recommendations=analysis.recommendations,
            uncertainty=uncertainty,
        )
