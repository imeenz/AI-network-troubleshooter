from agent.evidence_mapper import EvidenceMapper
from agent.rca import Hypothesis


def make_routing_hypothesis():
    return Hypothesis(
        name="Routing failure",
        description="The routing configuration may prevent connectivity.",
    )


def test_intermediate_traceroute_timeouts_are_inconclusive():
    hypothesis = make_routing_hypothesis()

    evidence = [
        {
            "tool": "traceroute",
            "success": True,
            "target": "8.8.8.8",
            "data": {
                "hops": [
                    {
                        "hop": 1,
                        "responded": True,
                        "address": "192.168.13.2",
                    },
                    {"hop": 2, "responded": False},
                    {"hop": 3, "responded": False},
                ],
            },
        },
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert hypothesis.supporting_evidence == []
    assert hypothesis.contradicting_evidence == []


def test_traceroute_reaching_destination_contradicts_routing_failure():
    hypothesis = make_routing_hypothesis()

    evidence = [
        {
            "tool": "traceroute",
            "success": True,
            "target": "8.8.8.8",
            "data": {
                "hops": [
                    {
                        "hop": 1,
                        "responded": True,
                        "address": "192.168.13.2",
                    },
                    {
                        "hop": 2,
                        "responded": True,
                        "address": "8.8.8.8",
                    },
                ],
            },
        },
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert hypothesis.supporting_evidence == []
    assert len(hypothesis.contradicting_evidence) == 1


def test_failed_traceroute_is_inconclusive():
    hypothesis = make_routing_hypothesis()

    evidence = [
        {
            "tool": "traceroute",
            "success": False,
            "target": "8.8.8.8",
            "data": {"hops": []},
        },
    ]

    EvidenceMapper().map_evidence([hypothesis], evidence)

    assert hypothesis.supporting_evidence == []
    assert hypothesis.contradicting_evidence == []
def test_successful_ping_and_intermediate_timeouts_support_filtering():
    hypotheses = [
        make_routing_hypothesis(),
        Hypothesis(
            name="Traceroute response filtering",
            description="Traceroute probes may be filtered.",
        ),
    ]

    evidence = [
        {
            "tool": "ping",
            "success": True,
            "target": "8.8.8.8",
            "data": {
                "packets_sent": 4,
                "packets_received": 4,
            },
        },
        {
            "tool": "traceroute",
            "success": True,
            "target": "8.8.8.8",
            "data": {
                "hops": [
                    {
                        "hop": 1,
                        "responded": True,
                        "address": "192.168.13.2",
                    },
                    {"hop": 2, "responded": False},
                    {"hop": 3, "responded": False},
                ],
            },
        },
    ]

    EvidenceMapper().map_evidence(hypotheses, evidence)

    filtering = hypotheses[1]

    assert len(filtering.supporting_evidence) == 1
    assert filtering.contradicting_evidence == []
