from agent.rca import Hypothesis
from agent.rca_engine import RCAEngine


def test_hypothesis_with_supporting_evidence():
    engine = RCAEngine()

    hypothesis = Hypothesis(
        name="Default gateway unreachable",
        description="The machine cannot reach its configured gateway.",
        supporting_evidence=[
            {"tool": "ping", "success": False},
            {"tool": "routes", "success": True},
        ],
    )

    confidence = engine.score_hypothesis(hypothesis)

    assert confidence == 1.0
    assert hypothesis.confidence == 1.0


def test_hypothesis_with_contradicting_evidence():
    engine = RCAEngine()

    hypothesis = Hypothesis(
        name="DNS failure",
        description="DNS resolution is unavailable.",
        supporting_evidence=[
            {"tool": "dns_lookup", "success": False},
        ],
        contradicting_evidence=[
            {"tool": "ping", "success": True},
        ],
    )

    confidence = engine.score_hypothesis(hypothesis)

    assert confidence == 0.5


def test_best_hypothesis_becomes_root_cause():
    engine = RCAEngine()

    hypotheses = [
        Hypothesis(
            name="DNS failure",
            description="DNS is failing.",
            supporting_evidence=[
                {"tool": "dns_lookup", "success": False},
            ],
        ),
        Hypothesis(
            name="Gateway failure",
            description="The gateway is unreachable.",
            supporting_evidence=[
                {"tool": "ping", "success": False},
                {"tool": "routes", "success": True},
            ],
        ),
    ]

    result = engine.analyze(hypotheses)

    assert result.root_cause == "Gateway failure"
    assert result.confidence == 1.0
    assert len(result.hypotheses) == 2
def test_analyze_maps_and_scores_evidence():
    engine = RCAEngine()

    hypotheses = [
        Hypothesis(
            name="DNS failure",
            description="DNS resolution is unavailable.",
        ),
        Hypothesis(
            name="Gateway failure",
            description="The default gateway is unreachable.",
        ),
    ]

    evidence = [
        {
            "tool": "ping",
            "success": False,
            "target": "192.168.13.2",
        },
        {
            "tool": "dns_lookup",
            "success": True,
            "target": "example.com",
        },
    ]

    result = engine.analyze(
        hypotheses=hypotheses,
        evidence=evidence,
    )

    assert result.root_cause == "Gateway failure"
    assert result.confidence == 1.0

def test_evidence_backed_hypothesis_ranks_ahead_of_no_evidence():
    unsupported = Hypothesis(
        name="DNS failure",
        description="DNS resolution may be unavailable.",
    )

    contradicted = Hypothesis(
        name="Gateway failure",
        description="The gateway may be unreachable.",
        contradicting_evidence=[
            {
                "tool": "ping",
                "success": True,
                "target": "192.168.13.2",
            }
        ],
    )

    result = RCAEngine().analyze([unsupported, contradicted])

    assert result.hypotheses[0].name == "Gateway failure"
    assert len(result.hypotheses[0].contradicting_evidence) == 1
    assert result.root_cause is None
    assert result.confidence == 0.0
