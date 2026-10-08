from agent.rca import Hypothesis


class RecommendationEngine:
    """Generates deterministic recommendations from RCA hypotheses."""

    RECOMMENDATIONS = {
        "interface failure": [
            "Check whether the network interface is administratively up.",
            "Verify the interface IP address and subnet configuration.",
            "Check the physical or virtual link status.",
        ],
        "gateway failure": [
            "Verify that the configured default gateway is correct.",
            "Test connectivity to the default gateway.",
            "Inspect the local routing configuration.",
        ],
        "dns failure": [
            "Verify the configured DNS servers.",
            "Test DNS resolution against a known resolver.",
            "Inspect the system resolver configuration.",
        ],
        "routing failure": [
            "Inspect the routing table for a valid default route.",
            "Verify the gateway associated with the default route.",
            "Check for conflicting or incorrect routes.",
        ],
        "service or port failure": [
            "Verify that the target service is running.",
            "Check whether the target port is listening.",
            "Inspect firewall rules affecting the target service.",
        ],
        "unknown network failure": [
            "Collect additional network diagnostic evidence.",
            "Inspect interface, routing, DNS, and connectivity state.",
        ],
    }

    def generate(self, hypothesis: Hypothesis) -> list[str]:
        key = hypothesis.name.lower()

        return list(
            self.RECOMMENDATIONS.get(
                key,
                [
                    "Collect additional diagnostic evidence.",
                    "Review the available network configuration and logs.",
                ],
            )
        )
