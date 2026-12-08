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
            self._evaluate_interface(hypothesis, result, all_evidence)
        elif "traceroute response filtering" in name:
            self._evaluate_traceroute_filtering(
                hypothesis, result, all_evidence
            )
        elif "routing" in name or "route" in name:
            self._evaluate_routes(hypothesis, result)
            self._evaluate_traceroute(hypothesis, result)
        elif "service" in name or "port" in name:
            if tool == "port_check":
                if result.get("success") is False:
                    hypothesis.supporting_evidence.append(result)
                elif result.get("success") is True:
                    hypothesis.contradicting_evidence.append(result)

    @staticmethod
    def _has_repeated_total_packet_loss(
        result: dict[str, Any],
    ) -> bool:
        data = result.get("data", {})

        if not isinstance(data, dict):
            return False

        sent = data.get("packets_sent")
        received = data.get("packets_received")

        if (
            isinstance(sent, bool)
            or isinstance(received, bool)
            or not isinstance(sent, int)
            or not isinstance(received, int)
        ):
            return False

        if sent < 3 or received < 0 or received > sent:
            return False

        return received == 0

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
            if self._has_repeated_total_packet_loss(result):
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
            if self._has_repeated_total_packet_loss(result):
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

        return target in gateways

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
        all_evidence: list[dict[str, Any]],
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

        # Prefer the interface used by the configured default route.
        default_devices: set[str] = set()

        for item in all_evidence:
            if item.get("tool") != "routes":
                continue

            route_data = item.get("data", {})
            if not isinstance(route_data, dict):
                continue

            routes = route_data.get("routes", [])
            if not isinstance(routes, list):
                continue

            for route in routes:
                if (
                    isinstance(route, dict)
                    and route.get("dst") == "default"
                    and isinstance(route.get("dev"), str)
                ):
                    default_devices.add(route["dev"])

        relevant_interfaces = []

        for interface in interfaces:
            if not isinstance(interface, dict):
                continue

            name = str(interface.get("name", "")).lower()

            if name == "lo" or name.startswith("lo:"):
                continue

            if default_devices and name not in default_devices:
                continue

            state = str(
                interface.get("state", interface.get("operstate", ""))
            ).upper()

            addresses = interface.get("addresses", [])

            relevant_interfaces.append(
                {
                    "state": state,
                    "has_address": self._has_non_loopback_address(addresses),
                }
            )

        if not relevant_interfaces:
            return

        # An active, addressed interface contradicts general interface failure.
        usable_interface_found = any(
            item["state"] == "UP" and item["has_address"]
            for item in relevant_interfaces
        )

        if usable_interface_found:
            hypothesis.contradicting_evidence.append(result)
            return

        # Only treat the interface as failed when all relevant interfaces
        # are explicitly reported DOWN. UNKNOWN or missing state is inconclusive.
        all_interfaces_down = all(
            item["state"] == "DOWN"
            for item in relevant_interfaces
        )

        if all_interfaces_down:
            hypothesis.supporting_evidence.append(result)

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
    def _evaluate_traceroute(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
    ) -> None:
        """Use only destination-reaching traceroute evidence.

        Intermediate hop timeouts are inconclusive because routers
        may forward traffic without replying to traceroute probes.
        """
        if result.get("tool") != "traceroute":
            return

        if result.get("success") is not True:
            return

        target = result.get("target")
        data = result.get("data", {})

        if not isinstance(target, str) or not isinstance(data, dict):
            return

        hops = data.get("hops")

        if not isinstance(hops, list):
            return

        destination_reached = any(
            isinstance(hop, dict)
            and hop.get("responded") is True
            and hop.get("address") == target
            for hop in hops
        )

        if destination_reached:
            hypothesis.contradicting_evidence.append(result)
    def _evaluate_traceroute_filtering(
        self,
        hypothesis: Hypothesis,
        result: dict[str, Any],
        all_evidence: list[dict[str, Any]],
    ) -> None:
        """Identify traceroute-specific response filtering patterns."""

        if result.get("tool") != "traceroute":
            return

        if result.get("success") is not True:
            return

        target = result.get("target")
        data = result.get("data", {})

        if not isinstance(target, str) or not isinstance(data, dict):
            return

        hops = data.get("hops")

        if not isinstance(hops, list):
            return

        responding_hops = [
            hop for hop in hops
            if isinstance(hop, dict) and hop.get("responded") is True
        ]

        destination_reached = any(
            hop.get("address") == target
            for hop in responding_hops
        )

        if destination_reached:
            hypothesis.contradicting_evidence.append(result)
            return

        later_timeout = any(
            isinstance(hop, dict) and hop.get("responded") is False
            for hop in hops
        )

        if not responding_hops or not later_timeout:
            return

        successful_ping = any(
            item.get("tool") == "ping"
            and item.get("success") is True
            and item.get("target") == target
            for item in all_evidence
        )

        if successful_ping:
            hypothesis.supporting_evidence.append(result)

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
