from typing import Any

from agent.rca import Hypothesis


class EvidenceMapper:
    """Maps diagnostic evidence to root-cause hypotheses."""

    def map_evidence(
        self,
        hypotheses: list[Hypothesis],
        evidence: list[dict[str, Any]],
    ) -> list[Hypothesis]:
        for hypothesis in hypotheses:
            hypothesis.supporting_evidence.clear()
            hypothesis.contradicting_evidence.clear()

            for result in evidence:
                self._evaluate(
                    hypothesis=hypothesis,
                    result=result,
                )

        return hypotheses

    def _evaluate(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
    ) -> None:
        tool = result.get("tool")
        success = result.get("success")
        name = hypothesis.name.lower()

        if "gateway" in name:
            self._evaluate_gateway(hypothesis, result, tool, success)

        elif "dns" in name:
            self._evaluate_dns(hypothesis, result, tool, success)

        elif "interface" in name:
            self._evaluate_interface(hypothesis, result, tool, success)

        elif "route" in name:
            self._evaluate_routes(hypothesis, result, tool, success)

        elif "service" in name or "port" in name:
            self._evaluate_service(hypothesis, result, tool, success)

    def _evaluate_gateway(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        tool: str | None,
        success: bool | None,
    ) -> None:
        if tool != "ping":
            return

        target = result.get("target")

        if success is False and self._looks_like_gateway(target):
            hypothesis.supporting_evidence.append(result)

        elif success is True and self._looks_like_gateway(target):
            hypothesis.contradicting_evidence.append(result)

    def _evaluate_dns(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        tool: str | None,
        success: bool | None,
    ) -> None:
        if tool != "dns_lookup":
            return

        if success is False:
            hypothesis.supporting_evidence.append(result)

        elif success is True:
            hypothesis.contradicting_evidence.append(result)

    def _evaluate_interface(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        tool: str | None,
        success: bool | None,
    ) -> None:
        if tool != "interfaces":
            return

        if success is False:
            hypothesis.supporting_evidence.append(result)

        elif success is True and self._interface_is_up(result):
            hypothesis.contradicting_evidence.append(result)

    def _evaluate_routes(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        tool: str | None,
        success: bool | None,
    ) -> None:
        if tool != "routes":
            return

        if success is False:
            hypothesis.supporting_evidence.append(result)

        elif success is True and self._has_default_route(result):
            hypothesis.contradicting_evidence.append(result)

    def _evaluate_service(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        tool: str | None,
        success: bool | None,
    ) -> None:
        if tool != "port_check":
            return

        if success is False:
            hypothesis.supporting_evidence.append(result)

        elif success is True:
            hypothesis.contradicting_evidence.append(result)

    @staticmethod
    def _looks_like_gateway(target: Any) -> bool:
        """
        Determine whether a ping target is likely to be a local gateway.

        The current diagnostic results do not explicitly label gateway
        targets, so local/private IPv4 addresses are treated as candidates.
        """
        if not isinstance(target, str):
            return False

        parts = target.split(".")

        if len(parts) != 4:
            return False

        try:
            octets = [int(part) for part in parts]
        except ValueError:
            return False

        if not all(0 <= value <= 255 for value in octets):
            return False

        return (
            octets[0] == 10
            or (
                octets[0] == 172
                and 16 <= octets[1] <= 31
            )
            or (
                octets[0] == 192
                and octets[1] == 168
            )
        )

    @staticmethod
    def _interface_is_up(result: dict[str, Any]) -> bool:
        data = result.get("data", {})

        if not isinstance(data, dict):
            return False

        interfaces = data.get("interfaces")

        if not isinstance(interfaces, list):
            return False

        for interface in interfaces:
            if not isinstance(interface, dict):
                continue

            state = str(interface.get("operstate", "")).upper()

            if state == "UP":
                return True

        return False

    @staticmethod
    def _has_default_route(result: dict[str, Any]) -> bool:
        data = result.get("data", {})

        if not isinstance(data, dict):
            return False

        routes = data.get("routes")

        if not isinstance(routes, list):
            return False

        for route in routes:
            if not isinstance(route, dict):
                continue

            destination = route.get("dst")

            if destination == "default":
                return True


