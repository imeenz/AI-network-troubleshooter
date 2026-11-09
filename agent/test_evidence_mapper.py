from agent.evidence_mapper import EvidenceMapper
from agent.rca import Hypothesis


def test_gateway_evidence_mapping():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The default gateway is unreachable.",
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
    ]

    result = EvidenceMapper().map_evidence(
        hypotheses=[hypothesis],
        evidence=evidence,
    )

    assert len(result[0].supporting_evidence) == 1
    assert len(result[0].contradicting_evidence) == 0


def test_dns_success_contradicts_dns_failure():
    hypothesis = Hypothesis(
        name="DNS failure",
        description="DNS resolution is unavailable.",
    )

    evidence = [
        {
            "tool": "dns_lookup",
            "success": True,
            "target": "example.com",
        }
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert len(hypothesis.supporting_evidence) == 0
    assert len(hypothesis.contradicting_evidence) == 1


def test_up_interface_with_ip_contradicts_interface_failure():
    hypothesis = Hypothesis(
        name="Interface failure",
        description="The network interface may be down or misconfigured.",
    )

    evidence = [
        {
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
        }
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert evidence[0] in hypothesis.contradicting_evidence
    assert evidence[0] not in hypothesis.supporting_evidence


def test_private_ip_without_route_is_not_assumed_gateway():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The configured default gateway may be unreachable.",
    )

    evidence = [
        {
            "tool": "ping",
            "success": False,
            "target": "192.168.13.2",
            "error": "Host unreachable",
            "data": {
                "packets_sent": 4,
                "packets_received": 0,
                "packet_loss": 100.0,
            },
        }
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert hypothesis.supporting_evidence == []
    assert hypothesis.contradicting_evidence == []


def test_single_failed_gateway_probe_is_inconclusive():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The gateway may be unreachable.",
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
                "packets_sent": 1,
                "packets_received": 0,
                "packet_loss": 100.0,
            },
        },
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert hypothesis.supporting_evidence == []
    assert hypothesis.contradicting_evidence == []


def test_partial_gateway_packet_loss_is_inconclusive():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The gateway may be unreachable.",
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
                "packets_received": 2,
                "packet_loss": 50.0,
            },
        },
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert hypothesis.supporting_evidence == []
    assert hypothesis.contradicting_evidence == []


def test_repeated_total_gateway_packet_loss_supports_failure():
    hypothesis = Hypothesis(
        name="Gateway failure",
        description="The gateway may be unreachable.",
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
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert len(hypothesis.supporting_evidence) == 1
    assert hypothesis.contradicting_evidence == []

def test_down_default_route_interface_supports_interface_failure():
    hypothesis = Hypothesis(
        name="Interface failure",
        description="The network interface may be down.",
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
            "tool": "interfaces",
            "success": True,
            "data": {
                "interfaces": [
                    {
                        "name": "eth0",
                        "state": "DOWN",
                        "addresses": [],
                    }
                ]
            },
        },
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert len(hypothesis.supporting_evidence) == 1
    assert hypothesis.contradicting_evidence == []


def test_unknown_interface_state_is_inconclusive():
    hypothesis = Hypothesis(
        name="Interface failure",
        description="The network interface may be down.",
    )

    evidence = [
        {
            "tool": "interfaces",
            "success": True,
            "data": {
                "interfaces": [
                    {
                        "name": "eth0",
                        "state": "UNKNOWN",
                        "addresses": [],
                    }
                ]
            },
        }
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert hypothesis.supporting_evidence == []
    assert hypothesis.contradicting_evidence == []
