import ipaddress
import re
from typing import Any

from agent.decision import AgentDecision
from tools.registry import ToolRegistry


SAFE_PROBE_TARGETS = {
    "8.8.8.8",
    "1.1.1.1",
}


class DecisionValidator:
    """Validates decisions produced by the troubleshooting agent."""

    def __init__(self, registry: ToolRegistry | None = None) -> None:
        self.registry = registry or ToolRegistry()

    def validate(
        self,
        decision: AgentDecision,
        evidence: list[dict[str, Any]],
        incident: str = "",
        actions: list[dict[str, Any]] | None = None,
    ) -> AgentDecision:

        if decision.action_type not in {"tool", "diagnosis"}:
            raise ValueError(
                f"Invalid action type: {decision.action_type}"
            )

        if decision.action_type == "diagnosis":
            if not decision.diagnosis:
                raise ValueError(
                    "Diagnosis decision is missing a diagnosis."
                )

            return decision

        if not decision.tool:
            raise ValueError(
                "Tool decision is missing a tool name."
            )

        tool = self.registry.get_tool(decision.tool)

        arguments = decision.arguments or {}

        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool arguments must be an object."
            )

        required = tool.input_schema.get("required", [])

        for field in required:
            if field not in arguments:
                raise ValueError(
                    f"Missing required argument: {field}"
                )

        self._validate_target(
            tool=decision.tool,
            arguments=arguments,
            evidence=evidence,
            incident=incident,
        )

        self._validate_not_repeated(
            tool=decision.tool,
            arguments=arguments,
            actions=actions or [],
        )

        return decision

    def _validate_target(
        self,
        tool: str,
        arguments: dict[str, Any],
        evidence: list[dict[str, Any]],
        incident: str,
    ) -> None:
        target = arguments.get("target")

        if target is None:
            return

        if not isinstance(target, str) or not target.strip():
            raise ValueError(
                "Diagnostic target must be a non-empty string."
            )

        target = target.strip()

        known_targets = self._collect_known_targets(
            incident=incident,
            evidence=evidence,
        )

        if target in SAFE_PROBE_TARGETS:
            return

        if target in known_targets:
            return

        raise ValueError(
            f"Diagnostic target '{target}' is not grounded "
            "in the incident or previous evidence."
        )

    def _validate_not_repeated(
        self,
        tool: str,
        arguments: dict[str, Any],
        actions: list[dict[str, Any]],
    ) -> None:
        for action in actions:
            if action.get("tool") != tool:
                continue

            if action.get("arguments") == arguments:
                raise ValueError(
                    f"Tool '{tool}' with the same arguments "
                    "has already been executed."
                )

    @staticmethod
    def _collect_known_targets(
        incident: str,
        evidence: list[dict[str, Any]],
    ) -> set[str]:
        targets: set[str] = set()

        targets.update(
            re.findall(
                r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
                incident,
            )
        )

        targets.update(
            re.findall(
                r"\b(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}\b",
                incident,
            )
        )

        for item in evidence:
            target = item.get("target")

            if isinstance(target, str):
                targets.add(target)

            data = item.get("data", {})

            if isinstance(data, dict):
                raw_output = data.get("raw_output")

                if isinstance(raw_output, str):
                    targets.update(
                        re.findall(
                            r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
                            raw_output,
                        )
                    )
                    targets.update(
                        re.findall(
                            r"\b(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}\b",
                            raw_output,
                        )
                    )

        return {
            target
            for target in targets
            if _is_valid_ip(target)
            or _looks_like_hostname(target)
        }


def _is_valid_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def _looks_like_hostname(value: str) -> bool:
    return "." in value and " " not in value
