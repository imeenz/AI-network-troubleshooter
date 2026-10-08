from agent.rca import Hypothesis
from agent.recommendations import RecommendationEngine


def test_gateway_recommendations():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The default gateway is unreachable.",
    )

    recommendations = RecommendationEngine().generate(
        hypothesis
    )

    assert len(recommendations) >= 2

    assert any(
        "gateway" in recommendation.lower()
        for recommendation in recommendations
    )


def test_dns_recommendations():
    hypothesis = Hypothesis(
        name="DNS failure",
        description="DNS resolution is unavailable.",
    )

    recommendations = RecommendationEngine().generate(
        hypothesis
    )

    assert len(recommendations) >= 2

    assert any(
        "dns" in recommendation.lower()
        for recommendation in recommendations
    )


def test_unknown_hypothesis_has_fallback():
    hypothesis = Hypothesis(
        name="Something unusual",
        description="Unknown problem.",
    )

    recommendations = RecommendationEngine().generate(
        hypothesis
    )

    assert len(recommendations) >= 1
