from agent.diagnosis_builder import DiagnosisBuilder
from agent.hypotheses import HypothesisGenerator
from agent.rca_engine import RCAEngine


def test_healthy_ip_connectivity_does_not_confirm_network_outage():
    incident = "Internet access is unavailable on this machine."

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
                    }
                ]
            },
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
            "success": True,
            "target": "192.168.13.2",
            "data": {"packets_sent": 4, "packets_received": 4},
        },
        {
            "tool": "ping",
            "success": True,
            "target": "8.8.8.8",
            "data": {"packets_sent": 4, "packets_received": 4},
        },
    ]

    hypotheses = HypothesisGenerator().generate(incident)
    analysis = RCAEngine().analyze(hypotheses, evidence)
    report = DiagnosisBuilder().build(analysis)

    assert report.root_cause is None
    assert report.confidence == 0.0

    contradicted_hypotheses = {
        item["hypothesis"]
        for item in report.contradicting_evidence
    }

    assert "Interface failure" in contradicted_hypotheses
    assert "Gateway failure" in contradicted_hypotheses
    assert "Upstream connectivity failure" in contradicted_hypotheses
    assert "Routing failure" in contradicted_hypotheses


def test_dns_failure_with_healthy_ip_connectivity_identifies_dns():
    from agent.diagnosis_builder import DiagnosisBuilder
    from agent.hypotheses import HypothesisGenerator
    from agent.rca_engine import RCAEngine

    incident = (
        "Internet connection is unavailable because DNS resolution is failing."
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
                    }
                ]
            },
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
            "success": True,
            "target": "192.168.13.2",
            "data": {"packets_sent": 4, "packets_received": 4},
        },
        {
            "tool": "ping",
            "success": True,
            "target": "8.8.8.8",
            "data": {"packets_sent": 4, "packets_received": 4},
        },
        {
            "tool": "dns_lookup",
            "success": False,
            "target": "example.com",
            "error": "DNS lookup failed.",
        },
    ]

    hypotheses = HypothesisGenerator().generate(incident)
    analysis = RCAEngine().analyze(hypotheses, evidence)
    report = DiagnosisBuilder().build(analysis)

    assert analysis.root_cause == "DNS failure"
    assert any(
        item.get("tool") == "dns_lookup"
        for item in report.supporting_evidence
    )
    assert report.root_cause == "DNS failure"
    assert report.supporting_evidence


def test_unreachable_default_gateway_identifies_gateway_failure():
    incident = (
        "Internet access is unavailable because the default gateway "
        "is unreachable."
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
                    }
                ]
            },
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
            "error": "Destination Host Unreachable",
        },
    ]

    hypotheses = HypothesisGenerator().generate(incident)
    analysis = RCAEngine().analyze(hypotheses, evidence)
    report = DiagnosisBuilder().build(analysis)

    assert analysis.root_cause == "Gateway failure"
    assert any(
        item.get("target") == "192.168.13.2"
        for item in report.supporting_evidence
    )
    assert report.root_cause == "Gateway failure"


def test_reachable_gateway_but_failed_external_ip_identifies_upstream_failure():
    incident = "Internet connectivity is unavailable beyond the local gateway."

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
                    }
                ]
            },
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
            "success": True,
            "target": "192.168.13.2",
            "data": {"packets_sent": 4, "packets_received": 4},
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
            "error": "Destination Host Unreachable",
        },
    ]

    hypotheses = HypothesisGenerator().generate(incident)
    analysis = RCAEngine().analyze(hypotheses, evidence)
    report = DiagnosisBuilder().build(analysis)

    assert analysis.root_cause == "Upstream connectivity failure"
    assert any(
        item.get("target") == "8.8.8.8"
        and item.get("hypothesis") == "Upstream connectivity failure"
        for item in report.supporting_evidence
    )
    assert report.root_cause == "Upstream connectivity failure"


def test_missing_default_route_identifies_routing_failure():
    from agent.diagnosis_builder import DiagnosisBuilder
    from agent.hypotheses import HypothesisGenerator
    from agent.rca_engine import RCAEngine

    incident = (
        "Network connectivity is unavailable because the routing "
        "configuration has no default route."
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
                    }
                ]
            },
        },
        {
            "tool": "routes",
            "success": True,
            "data": {
                "routes": [
                    {
                        "dst": "192.168.13.0/24",
                        "dev": "eth0",
                        "flags": [],
                    }
                ],
                "default_routes": [],
            },
        },
    ]

    hypotheses = HypothesisGenerator().generate(incident)
    analysis = RCAEngine().analyze(hypotheses, evidence)
    report = DiagnosisBuilder().build(analysis)

    assert analysis.root_cause == "Routing failure"
    assert any(
        item.get("tool") == "routes"
        and item.get("hypothesis") == "Routing failure"
        for item in report.supporting_evidence
    )
    assert report.root_cause == "Routing failure"


def test_failed_interface_diagnostic_identifies_interface_failure():
    incident = (
        "Network connectivity is unavailable because the network "
        "interface has failed."
    )

    evidence = [
        {
            "tool": "interfaces",
            "success": False,
            "target": None,
            "error": "Unable to inspect network interfaces.",
        }
    ]

    hypotheses = HypothesisGenerator().generate(incident)
    analysis = RCAEngine().analyze(hypotheses, evidence)
    report = DiagnosisBuilder().build(analysis)

    assert analysis.root_cause == "Interface failure"
    assert any(
        item.get("tool") == "interfaces"
        and item.get("hypothesis") == "Interface failure"
        for item in report.supporting_evidence
    )
    assert report.root_cause == "Interface failure"
