from agent.hypotheses import HypothesisGenerator
from agent.rca_engine import RCAEngine


def healthy_network():
    return [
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
        },
        {
            "tool": "ping",
            "success": True,
            "target": "8.8.8.8",
        },
    ]


CASES = [
    (
        "Healthy connectivity",
        "Internet access is unavailable.",
        healthy_network(),
        None,
    ),
    (
        "DNS failure",
        "DNS resolution is failing.",
        healthy_network() + [
            {
                "tool": "dns_lookup",
                "success": False,
                "target": "example.com",
                "error": "DNS lookup failed.",
            }
        ],
        "DNS failure",
    ),
    (
        "Gateway failure",
        "The default gateway is unreachable.",
        [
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
        ],
        "Gateway failure",
    ),
    (
        "Upstream failure",
        "Internet connectivity is unavailable beyond the gateway.",
        [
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
        ],
        "Upstream connectivity failure",
    ),
    (
        "Missing default route",
        "The routing configuration has no default route.",
        [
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
                    ]
                },
            },
        ],
        "Routing failure",
    ),
    (
        "Interface failure",
        "The network interface has failed.",
        [
            {
                "tool": "interfaces",
                "success": False,
                "error": "Unable to inspect network interfaces.",
            }
        ],
        "Interface failure",
    ),
]


def main():
    engine = RCAEngine()
    generator = HypothesisGenerator()

    correct = 0
    false_positives = 0
    missed_diagnoses = 0

    print("\nRCA EVALUATION BENCHMARK")
    print("=" * 95)
    print(
        f"{'SCENARIO':<27}"
        f"{'EXPECTED':<34}"
        f"{'PREDICTED':<34}"
        f"{'SCORE':<8}"
    )
    print("-" * 95)

    results = []

    for name, incident, evidence, expected in CASES:
        hypotheses = generator.generate(incident)
        analysis = engine.analyze(hypotheses, evidence)

        predicted = analysis.root_cause
        passed = predicted == expected

        correct += int(passed)

        if expected is None and predicted is not None:
            false_positives += 1

        if expected is not None and predicted is None:
            missed_diagnoses += 1

        results.append((name, expected, predicted, analysis.confidence))

        print(
            f"{name:<27}"
            f"{str(expected):<34}"
            f"{str(predicted):<34}"
            f"{analysis.confidence:.2f}"
        )

    total = len(CASES)
    accuracy = correct / total

    print("=" * 95)
    print(f"Exact-match accuracy: {accuracy:.2%}")
    print(f"Correct scenarios: {correct}/{total}")
    print(f"False positives: {false_positives}")
    print(f"Missed diagnoses: {missed_diagnoses}")

    detected_expected = sum(expected is not None for _, expected, _, _ in results)
    detected_correct = sum(
        expected is not None and expected == predicted
        for _, expected, predicted, _ in results
    )

    print(f"Correct root-cause detections: {detected_correct}/{detected_expected}")
    print("\nConfidence is the current RCA score, not a calibrated probability.")
    print("This is an initial regression benchmark, not a real-world accuracy claim.")


if __name__ == "__main__":
    main()
