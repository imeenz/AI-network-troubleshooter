
import ipaddress
from typing import Any

from agent.rca import Hypothesis


class EvidenceMapper:
    """Map diagnostic results to evidence for root-cause hypotheses."""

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

        if "upstream connectivity" in name:
            self._evaluate_upstream(hypothesis, result, all_evidence)
        elif "gateway" in name:
            self._evaluate_gateway(hypothesis, result, all_evidence)
        elif "dns" in name:
            self._evaluate_dns(hypothesis, result)
        elif "interface" in name:
            self._evaluate_interface(hypothesis, result)
        elif "routing" in name or "route" in name:
            self._evaluate_routes(hypothesis, result)
        elif "service" in name or "port" in name:
            if tool == "port_check":
                if result.get("success") is False:
                    hypothesis.supporting_evidence.append(result)
                elif result.get("success") is True:
                    hypothesis.contradicting_evidence.append(result)

    def _evaluate_gateway(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        all_evidence: list[dict[str, Any]],
    ) -> None:
        if result.get("tool") != "ping":
            return

        if not self._is_gateway_target(result.get("target"), all_evidence):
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

        if not self._is_external_ip(result.get("target")):
            return

        gateway_reachable = any(
            item.get("tool") == "ping"
            and self._is_gateway_target(item.get("target"), all_evidence)
            and item.get("success") is True
            for item in all_evidence
        )

        if not gateway_reachable:
            return

        if result.get("success") is False:
            hypothesis.supporting_evidence.append(result)
        elif result.get("success") is True:
            hypothesis.contradicting_evidence.append(result)

    @staticmethod
    def _is_gateway_target(
        target: Any,
        evidence: list[dict[str, Any]],
    ) -> bool:
        if not isinstance(target, str):
            return False

        gateways: set[str] = set()

        for result in evidence:
            if result.get("tool") != "routes":
                continue

            data = result.get("data", {})
            if not isinstance(data, dict):
                continue

            routes = data.get("routes", [])
            if not isinstance(routes, list):
                continue

            for route in routes:
                if (
                    isinstance(route, dict)
                    and route.get("dst") == "default"
                    and isinstance(route.get("gateway"), str)
                ):
                    gateways.add(route["gateway"])

        if gateways:
            return target in gateways

        return EvidenceMapper._looks_like_private_ipv4(target)

    @staticmethod
    def _looks_like_private_ipv4(target: str) -> bool:
        try:
            address = ipaddress.ip_address(target)
        except ValueError:
            return False

        return (
            isinstance(address, ipaddress.IPv4Address)
            and address.is_private
        )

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
            return

        if result.get("success") is not True:
            return

        data = result.get("data", {})
        if not isinstance(data, dict):
            return

        interfaces = data.get("interfaces", [])
        if not isinstance(interfaces, list) or not interfaces:
            return

        # The interface tool may normalize Linux "operstate" to "state".
        # A working, addressed non-loopback interface contradicts a
        # general interface-failure hypothesis.
        usable_interface_found = False

        for interface in interfaces:
            if not isinstance(interface, dict):
                continue

            name = str(interface.get("name", "")).lower()
            if name == "lo" or name.startswith("lo:"):
                continue

            state = str(
                interface.get("state", interface.get("operstate", ""))
            ).upper()

            addresses = interface.get("addresses", [])
            has_address = self._has_non_loopback_address(addresses)

            if state == "UP" and has_address:
                usable_interface_found = True
                break

        if usable_interface_found:
            hypothesis.contradicting_evidence.append(result)
        # Missing, incomplete, or inconclusive interface data is not
        # evidence that the interface is broken.

    @staticmethod
    def _has_non_loopback_address(addresses: Any) -> bool:
        if not isinstance(addresses, list):
            return False

        for item in addresses:
            if isinstance(item, str):
                address_text = item
            elif isinstance(item, dict):
                address_text = str(
                    item.get("address", item.get("local", ""))
                )
            else:
                continue

            try:
                address = ipaddress.ip_interface(address_text).ip
            except ValueError:
                try:
                    address = ipaddress.ip_address(address_text)
                except ValueError:
                    continue

            if not address.is_loopback and not address.is_unspecified:
                return True

        return False

    def _evaluate_routes(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
    ) -> None:
        if result.get("tool") != "routes":
            return

        if result.get("success") is False:
            hypothesis.supporting_evidence.append(result)
            return

        if result.get("success") is not True:
            return

        if self._has_default_route(result):
            hypothesis.contradicting_evidence.append(result)
        else:
            hypothesis.supporting_evidence.append(result)

    @staticmethod
    def _is_external_ip(target: Any) -> bool:
        if not isinstance(target, str):
            return False

        try:
            return ipaddress.ip_address(target).is_global
        except ValueError:
            return False

    @staticmethod
    def _has_default_route(result: dict[str, Any]) -> bool:
        data = result.get("data", {})
        if not isinstance(data, dict):
            return False

        routes = data.get("routes", [])
        if not isinstance(routes, list):
            return False

        return any(
            isinstance(route, dict) and route.get("dst") == "default"
            for route in routes
        )

