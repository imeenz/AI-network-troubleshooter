from typing import Any

from tools.registry import ToolRegistry


class AgentExecutor:
    """Executes approved diagnostic actions through the tool registry."""

    def __init__(self, registry: ToolRegistry | None = None) -> None:
        self.registry = registry or ToolRegistry()

    async def execute(
        self,
        tool: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a diagnostic tool selected by the agent."""

        return await self.registry.execute(
            tool,
            **arguments,
        )
