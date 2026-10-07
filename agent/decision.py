from dataclasses import dataclass
from typing import Any


@dataclass
class AgentDecision:
    """Structured decision returned by the troubleshooting agent."""

    action_type: str
    tool: str | None = None
    arguments: dict[str, Any] | None = None
    reason: str | None = None
    diagnosis: str | None = None
    recommendations: list[str] | None = None
