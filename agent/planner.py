from dataclasses import dataclass
from typing import Any


@dataclass
class ToolAction:
    """A proposed diagnostic action."""

    tool: str
    arguments: dict[str, Any]
    reason: str


class Planner:
    """Determines the next diagnostic action."""

    def plan(
        self,
        incident: str,
        evidence: list[dict[str, Any]],
    ) -> ToolAction | None:
        """Return the next diagnostic action."""

        if not evidence:
            return ToolAction(
                tool="interfaces",
                arguments={},
                reason="Inspect network interfaces first.",
            )

        tool_names = {
            item.get("tool")
            for item in evidence
        }

        if "interfaces" not in tool_names:
            return ToolAction(
                tool="interfaces",
                arguments={},
                reason="Network interface state has not been checked.",
            )

        if "routes" not in tool_names:
            return ToolAction(
                tool="routes",
                arguments={},
                reason="Routing configuration has not been checked.",
            )

        return None
