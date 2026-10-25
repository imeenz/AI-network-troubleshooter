from agent.loop import AgentLoop
from agent.rca import Hypothesis, RootCauseAnalysis
from agent.state import InvestigationState


class FakeRCAService:
    def analyze(self, *, incident, evidence):
        return RootCauseAnalysis(
            hypotheses=[
                Hypothesis(
                    name="DNS failure",
                    description="DNS resolution may be unavailable.",
                )
            ],
            root_cause=None,
            confidence=0.0,
            explanation="There is not enough evidence to confirm a cause.",
            recommendations=[],
        )


def test_llm_recommendations_are_preserved_in_structured_report():
    recommendations = [
        "Provide the failing hostname or URL.",
        "Check the configured DNS resolver.",
    ]

    loop = AgentLoop(rca_service=FakeRCAService())
    state = InvestigationState(
        incident="Internet access is unavailable.",
        recommendations=recommendations,
    )

    loop._run_rca(state)

    assert state.diagnosis_report is not None
    assert state.diagnosis_report["recommendations"] == recommendations
