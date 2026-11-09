from agent.rca import Hypothesis
from agent.rca_engine import RCAEngine


def test_successful_external_ping_does_not_contradict_gateway_failure():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The configured default gateway may be unreachable.",
    )

    evidence = [
        {
            "tool": "routes",
            "success": True,
            "data": {
                "routes": [
                    {
                        "dst": "default",
                        "gateway": "192.168.13.2",
                        "dev": "eth0",
                    }
                ]
            },
        },
        {
            "tool": "ping",
            "success": False,
            "target": "192.168.13.2",
            "data": {
                "packets_sent": 4,
                "packets_received": 0,
                "packet_loss": 100.0,
            },
        },
        {
            "tool": "ping",
            "success": True,
            "target": "8.8.8.8",
        },
    ]

    result = RCAEngine().analyze(
        hypotheses=[hypothesis],
        evidence=evidence,
    )

    assert result.root_cause == "Gateway failure"
    assert result.confidence == 1.0

    assert len(
        result.hypotheses[0].supporting_evidence
    ) == 1

    assert len(
        result.hypotheses[0].contradicting_evidence
    ) == 0


def test_dns_success_contradicts_dns_failure():
    hypothesis = Hypothesis(
        name="DNS failure",
        description="DNS resolution may be unavailable.",
    )

    evidence = [
        {
            "tool": "dns_lookup",
            "success": True,
            "target": "example.com",
        },
    ]

    result = RCAEngine().analyze(
        hypotheses=[hypothesis],
        evidence=evidence,
    )

    assert result.hypotheses[0].confidence == 0.0
    assert len(
        result.hypotheses[0].contradicting_evidence
    ) == 1
