from typing import Any

from tools.common.base import DiagnosticTool
from tools.network.dns import DNSLookupTool
from tools.network.http import HTTPCheckTool
from tools.network.interfaces import InterfaceTool
from tools.network.ping import PingTool
from tools.network.ports import PortCheckTool
from tools.network.routes import RouteTableTool
from tools.network.traceroute import TracerouteTool


class ToolRegistry:
    """Central registry for approved diagnostic tools."""

    def __init__(self) -> None:
        self._tools: dict[str, DiagnosticTool] = {
            "ping": PingTool(),
            "dns_lookup": DNSLookupTool(),
            "traceroute": TracerouteTool(),
            "interfaces": InterfaceTool(),
            "routes": RouteTableTool(),
            "port_check": PortCheckTool(),
            "http_check": HTTPCheckTool(),
        }

    def list_tools(self) -> list[dict[str, Any]]:
        """Return metadata for all registered tools."""

        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.input_schema,
            }
            for tool in self._tools.values()
        ]
    def get_tool(self, name: str) -> DiagnosticTool:
        """Return a registered tool by name."""

        tool = self._tools.get(name)

        if tool is None:
            raise ValueError(f"Unknown diagnostic tool: {name}")

        return tool

    async def execute(
        self,
        name: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute a registered diagnostic tool."""

        tool = self.get_tool(name)

        return await tool.execute(**kwargs)
