from typing import Any

from agent.hypotheses import HypothesisGenerator
from agent.rca import RootCauseAnalysis
from agent.rca_engine import RCAEngine
from agent.recommendations import RecommendationEngine


class RCAService:
    """Coordinates hypothesis generation, RCA, and recommendations."""

    def __init__(
        self,
        hypothesis_generator=None,
        engine=None,
        recommendation_engine=None,
    ):
        self.hypothesis_generator = (
            hypothesis_generator or HypothesisGenerator()
        )

        self.engine = engine or RCAEngine()

        self.recommendation_engine = (
            recommendation_engine or RecommendationEngine()
        )

    def analyze(
        self,
        incident: str,
        evidence: list[dict[str, Any]],
    ) -> RootCauseAnalysis:
        hypotheses = self.hypothesis_generator.generate(
            incident
        )

        analysis = self.engine.analyze(
            hypotheses=hypotheses,
            evidence=evidence,
        )

        if analysis.hypotheses:
            best = analysis.hypotheses[0]

            if analysis.root_cause is not None:
                analysis.recommendations = (
                    self.recommendation_engine.generate(best)
                )

        return analysis
