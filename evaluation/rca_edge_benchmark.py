from agent.hypotheses import HypothesisGenerator
from agent.rca_engine import RCAEngine


CASES = [
    {
        "name": "Vague incident",
        "incident": "Something strange is happening.",
        "evidence": [],
        "expected": None,
    },
    {
        # One failed probe alone should not establish a gateway failure.
        "name": "Single failed gateway probe",
        "incident": "Internet access is unavailable.",
        "evidence": [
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
                "error": "Host unreachable",
            }
        ],
        "expected": None,
    },
    {
        "name": "Successful DNS lookup",
        "incident": "DNS resolution is failing.",
        "evidence": [
            {
                "tool": "dns_lookup",
                "success": True,
                "target": "example.com",
                "data": {"addresses": ["93.184.216.34"]},
            }
        ],
        "expected": None,
    },
    {
        "name": "Healthy interface",
        "incident": "The network adapter is down.",
        "evidence": [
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
            }
        ],
        "expected": None,
    },
    {
        "name": "Conflicting gateway probes",
        "incident": "The default gateway is unreachable.",
        "evidence": [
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
                "error": "Host unreachable",
            },
            {
                "tool": "ping",
                "success": True,
                "target": "192.168.13.2",
            },
        ],
        "expected": None,
    },
    {
        "name": "External failure without gateway test",
        "incident": "Internet access is unavailable.",
        "evidence": [
            {
                "tool": "ping",
                "success": False,
                "target": "8.8.8.8",
                "error": "Host unreachable",
            }
        ],
        "expected": None,
    },
]


def main():
    generator = HypothesisGenerator()
    engine = RCAEngine()

    correct = 0
    false_positives = 0
    missed_diagnoses = 0

    print("\nRCA EDGE-CASE EVALUATION")
    print("=" * 100)
    print(f"{'SCENARIO':<39} {'EXPECTED':<25} {'PREDICTED':<30} {'SCORE'}")
    print("-" * 100)

    for case in CASES:
        hypotheses = generator.generate(case["incident"])
        analysis = engine.analyze(
            hypotheses=hypotheses,
            evidence=case["evidence"],
        )

        expected = case["expected"]
        predicted = analysis.root_cause
        passed = predicted == expected

        correct += int(passed)

        if expected is None and predicted is not None:
            false_positives += 1

        if expected is not None and predicted is None:
            missed_diagnoses += 1

        print(
            f"{case['name']:<39} "
            f"{str(expected):<25} "
            f"{str(predicted):<30} "
            f"{analysis.confidence:.2f}"
        )

    total = len(CASES)

    print("=" * 100)
    print(f"Exact-match accuracy: {correct / total:.2%}")
    print(f"Correct scenarios: {correct}/{total}")
    print(f"False positives: {false_positives}")
    print(f"Missed diagnoses: {missed_diagnoses}")

    print("\nNote: These are controlled edge cases, not real-world accuracy estimates.")


if __name__ == "__main__":
    main()
