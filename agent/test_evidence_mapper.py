from agent.evidence_mapper import EvidenceMapper
from agent.rca import Hypothesis


def test_gateway_evidence_mapping():
    mapper = EvidenceMapper()

    hypotheses = [
        Hypothesis(
            name="Gateway failure",
            description="The default gateway is unreachable.",
        )
    ]

    evidence = [
        {
            "tool": "ping",
            "success": False,
            "target": "192.168.13.2",
        }
    ]

    result = mapper.map_evidence(
        hypotheses=hypotheses,
        evidence=evidence,
    )

    assert len(result[0].supporting_evidence) == 1
    assert len(result[0].contradicting_evidence) == 0


def test_dns_success_contradicts_dns_failure():
    mapper = EvidenceMapper()

    hypotheses = [
        Hypothesis(
            name="DNS failure",
            description="DNS resolution is unavailable.",
        )
    ]

    evidence = [
        {
            "tool": "dns_lookup",
            "success": True,
            "target": "example.com",
        }
    ]

    result = mapper.map_evidence(
        hypotheses=hypotheses,
        evidence=evidence,
    )

    assert len(result[0].supporting_evidence) == 0
    assert len(result[0].contradicting_evidence) == 1
def test_up_interface_with_ip_contradicts_interface_failure():
    from agent.evidence_mapper import EvidenceMapper
    from agent.rca import Hypothesis

    hypothesis = Hypothesis(
        name="Interface failure",
        description="The network interface may be down or misconfigured.",
    )
    evidence = [{
        "tool": "interfaces",
        "success": True,
        "data": {
            "interfaces": [
                {
                    "name": "eth0",
                    "state": "UP",
                    "addresses": ["192.168.13.10/24"],
                },
                {
                    "name": "docker0",
                    "state": "DOWN",
                    "addresses": [],
                },
            ]
        },
    }]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert evidence[0] in hypothesis.contradicting_evidence
    assert evidence[0] not in hypothesis.supporting_evidence
