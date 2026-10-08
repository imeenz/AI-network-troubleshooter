from agent.diagnosis import DiagnosisReport
from agent.diagnosis_builder import DiagnosisBuilder
from agent.rca import Hypothesis, RootCauseAnalysis


def test_diagnosis_report_to_dict():
    report = DiagnosisReport(
        root_cause="Gateway failure",
        confidence=0.9,
        explanation="The gateway is unreachable.",
        recommendations=["Check the gateway configuration."],
        uncertainty=[],
    )

    result = report.to_dict()

    assert result["root_cause"] == "Gateway failure"
    assert result["confidence"] == 0.9
    assert result["recommendations"] == [
        "Check the gateway configuration."
    ]


def test_diagnosis_builder_high_confidence():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The default gateway is unreachable.",
        confidence=0.9,
        supporting_evidence=[
            {
                "tool": "ping",
                "success": False,
                "target": "192.168.13.2",
            }
        ],
    )

    analysis = RootCauseAnalysis(
        hypotheses=[hypothesis],
        root_cause="Gateway failure",
        confidence=0.9,
        explanation="High-confidence root cause: "
        "The default gateway is unreachable.",
        recommendations=["Check gateway connectivity."],
    )

    report = DiagnosisBuilder().build(analysis)

    assert report.root_cause == "Gateway failure"
    assert report.confidence == 0.9
    assert len(report.supporting_evidence) == 1
    assert report.uncertainty == []


def test_diagnosis_builder_low_confidence():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The default gateway is unreachable.",
        confidence=0.3,
    )

    analysis = RootCauseAnalysis(
        hypotheses=[hypothesis],
        root_cause=None,
        confidence=0.3,
        explanation=(
            "The available evidence is insufficient to identify "
            "a reliable root cause."
        ),
    )

    report = DiagnosisBuilder().build(analysis)

    assert report.root_cause is None
    assert report.confidence == 0.3
    assert len(report.uncertainty) == 1
