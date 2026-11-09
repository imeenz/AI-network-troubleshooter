from agent.rca import Hypothesis


class HypothesisGenerator:
    """Generates initial root-cause hypotheses from an incident."""

    def generate(self, incident: str) -> list[Hypothesis]:
        text = incident.lower()
        hypotheses: list[Hypothesis] = []

        if any(
            word in text
            for word in [
                "internet",
                "connection",
                "offline",
                "network",
                "gateway",
                "default route",
                "routing",
                "route",
                "interface",
                "adapter",
            ]
        ):
            hypotheses.extend(
                [
                    Hypothesis(
                        name="Interface failure",
                        description=(
                            "The network interface may be down "
                            "or incorrectly configured."
                        ),
                    ),
                    Hypothesis(
                        name="Gateway failure",
                        description=(
                            "The configured default gateway "
                            "may be unreachable."
                        ),
                    ),
                    Hypothesis(
                        name="Upstream connectivity failure",
                        description=(
                            "Connectivity beyond the local gateway "
                            "may be unavailable."
                        ),
                    ),
                    Hypothesis(
                        name="DNS failure",
                        description=(
                            "DNS resolution may be unavailable "
                            "or incorrectly configured."
                        ),
                    ),
                    Hypothesis(
                        name="Routing failure",
                        description=(
                            "The routing configuration may prevent "
                            "network connectivity."
                        ),
                    ),
                ]
            )

        if any(
            word in text
            for word in ["dns", "domain", "resolve", "resolution"]
        ):
            hypotheses.append(
                Hypothesis(
                    name="DNS failure",
                    description=(
                        "DNS resolution may be unavailable "
                        "or incorrectly configured."
                    ),
                )
            )

        if any(
            word in text
            for word in ["port", "service", "connection refused"]
        ):
            hypotheses.append(
                Hypothesis(
                    name="Service or port failure",
                    description=(
                        "The target service may be unavailable "
                        "or its port may be inaccessible."
                    ),
                )
            )

        if not hypotheses:
            hypotheses.append(
                Hypothesis(
                    name="Unknown network failure",
                    description=(
                        "The available information is insufficient "
                        "to determine the root cause."
                    ),
                )
            )

        return self._deduplicate(hypotheses)

    @staticmethod
    def _deduplicate(
        hypotheses: list[Hypothesis],
    ) -> list[Hypothesis]:
        seen: set[str] = set()
        result: list[Hypothesis] = []

        for hypothesis in hypotheses:
            if hypothesis.name in seen:
                continue

            seen.add(hypothesis.name)
            result.append(hypothesis)

        return result
