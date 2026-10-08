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
