import asyncio

from tools.registry import ToolRegistry


def test_registry_contains_expected_tools():
    registry = ToolRegistry()

    tools = registry.list_tools()

    names = {
        tool["name"]
        for tool in tools
    }

    expected = {
        "ping",
        "dns_lookup",
        "traceroute",
        "interfaces",
        "routes",
        "port_check",
        "http_check",
    }

    assert names == expected


def test_registry_returns_tool():
    registry = ToolRegistry()

    tool = registry.get_tool("ping")

    assert tool.name == "ping"


def test_registry_rejects_unknown_tool():
    registry = ToolRegistry()

    try:
        registry.get_tool("something_dangerous")
    except ValueError as error:
        assert "Unknown diagnostic tool" in str(error)
    else:
        raise AssertionError("Unknown tool was accepted")


def test_registry_executes_tool():
    registry = ToolRegistry()

    result = asyncio.run(
        registry.execute(
            "ping",
            target="127.0.0.1",
            count=1,
        )
    )

    assert result["success"] is True
    assert result["tool"] == "ping"
def test_tool_schema():
    registry = ToolRegistry()

    tools = registry.list_tools()

    ping = next(
        tool
        for tool in tools
        if tool["name"] == "ping"
    )

    assert "input_schema" in ping
    assert ping["input_schema"]["type"] == "object"
    assert "target" in ping["input_schema"]["properties"]
