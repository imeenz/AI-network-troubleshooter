from agent.rca_service import RCAService


def test_complete_rca_pipeline():
    service = RCAService()

    evidence = [
        {
            "tool": "interfaces",
            "success": True,
        },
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
    ]

    result = service.analyze(
        incident="Internet access is unavailable.",
        evidence=evidence,
    )

    assert result.root_cause is not None
    assert result.confidence >= 0.0
    assert len(result.hypotheses) >= 1
