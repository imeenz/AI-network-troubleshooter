from agent.hypotheses import HypothesisGenerator
from agent.rca_engine import RCAEngine


def test_gateway_reachable_but_external_ping_fails():
    incident = "Internet access is unavailable."
    hypotheses = HypothesisGenerator().generate(incident)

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
            "success": True,
            "target": "192.168.13.2",
        },
        {
            "tool": "ping",
            "success": False,
            "target": "8.8.8.8",
            "data": {
                "packets_sent": 4,
                "packets_received": 0,
                "packet_loss": 100.0,
            },
        },
    ]

    result = RCAEngine().analyze(hypotheses, evidence)

    upstream = next(
        h for h in result.hypotheses
        if h.name == "Upstream connectivity failure"
    )

    assert len(upstream.supporting_evidence) == 1
    assert len(upstream.contradicting_evidence) == 0
    assert upstream.confidence == 1.0


def test_external_ping_succeeds():
    incident = "Internet access is unavailable."
    hypotheses = HypothesisGenerator().generate(incident)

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
            "success": True,
            "target": "192.168.13.2",
        },
        {
            "tool": "ping",
            "success": True,
            "target": "8.8.8.8",
        },
    ]

    result = RCAEngine().analyze(hypotheses, evidence)

    upstream = next(
        h for h in result.hypotheses
        if h.name == "Upstream connectivity failure"
    )

    assert len(upstream.supporting_evidence) == 0
    assert len(upstream.contradicting_evidence) == 1
    assert upstream.confidence == 0.0
