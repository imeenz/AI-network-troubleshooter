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
                self._evaluate(hypothesis, result, evidence)

        return hypotheses

    def _evaluate(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        all_evidence: list[dict[str, Any]],
    ) -> None:
        name = hypothesis.name.lower()
        tool = result.get("tool")
        success = result.get("success")

        if "upstream connectivity" in name:
            self._evaluate_upstream(hypothesis, result, all_evidence)

        elif "gateway" in name:
            self._evaluate_gateway(hypothesis, result)

        elif "dns" in name:
            self._evaluate_dns(hypothesis, result)

        elif "interface" in name:
            self._evaluate_interface(hypothesis, result)

        elif "routing" in name or "route" in name:
            self._evaluate_routes(hypothesis, result)

        elif "service" in name or "port" in name:
            if tool == "port_check":
                if success is False:
                    hypothesis.supporting_evidence.append(result)
                elif success is True:
                    hypothesis.contradicting_evidence.append(result)

    def _evaluate_gateway(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
    ) -> None:
        if result.get("tool") != "ping":
            return

        target = result.get("target")

        if not self._looks_like_gateway(target):
            return

        if result.get("success") is False:
            hypothesis.supporting_evidence.append(result)
        elif result.get("success") is True:
            hypothesis.contradicting_evidence.append(result)

    def _evaluate_upstream(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        all_evidence: list[dict[str, Any]],
    ) -> None:
        if result.get("tool") != "ping":
            return

        target = result.get("target")

        if not self._is_external_ip(target):
            return

        gateway_tested = any(
            item.get("tool") == "ping"
            and self._looks_like_gateway(item.get("target"))
            and item.get("success") is True
            for item in all_evidence
        )

        if not gateway_tested:
            return

        if result.get("success") is False:
            hypothesis.supporting_evidence.append(result)
        elif result.get("success") is True:
            hypothesis.contradicting_evidence.append(result)

    def _evaluate_dns(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
    ) -> None:
        if result.get("tool") != "dns_lookup":
            return

        if result.get("success") is False:
            hypothesis.supporting_evidence.append(result)
        elif result.get("success") is True:
            hypothesis.contradicting_evidence.append(result)

    def _evaluate_interface(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
    ) -> None:
        if result.get("tool") != "interfaces":
            return

        if result.get("success") is False:
            hypothesis.supporting_evidence.append(result)
        elif (
            result.get("success") is True
            and self._interface_is_up(result)
        ):
            hypothesis.contradicting_evidence.append(result)

    def _evaluate_routes(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
    ) -> None:
        if result.get("tool") != "routes":
            return

        if result.get("success") is False:
            hypothesis.supporting_evidence.append(result)
        elif (
            result.get("success") is True
            and self._has_default_route(result)
        ):
            hypothesis.contradicting_evidence.append(result)

    @staticmethod
    def _looks_like_gateway(target: Any) -> bool:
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
    def _is_external_ip(target: Any) -> bool:
        if not isinstance(target, str):
            return False

        try:
            import ipaddress

            address = ipaddress.ip_address(target)
            return address.is_global
        except ValueError:
            return False

    @staticmethod
    def _interface_is_up(result: dict[str, Any]) -> bool:
        data = result.get("data", {})
        interfaces = data.get("interfaces", [])

        if not isinstance(interfaces, list):
            return False

        return any(
            isinstance(interface, dict)
            and str(interface.get("operstate", "")).upper() == "UP"
            for interface in interfaces
        )

    @staticmethod
    def _has_default_route(result: dict[str, Any]) -> bool:
        data = result.get("data", {})
        routes = data.get("routes", [])

        if not isinstance(routes, list):
            return False

        return any(
            isinstance(route, dict) and route.get("dst") == "default"
            for route in routes
        )
