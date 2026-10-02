import asyncio

from tools.network.ports import PortCheckTool


def test_ports_invalid_target():
    result = asyncio.run(
        PortCheckTool().execute(target="")
    )

    assert result["success"] is False
    assert result["error"] == "Invalid target."


def test_ports_invalid_specification():
    result = asyncio.run(
        PortCheckTool().execute(
            target="127.0.0.1",
            ports="abc",
        )
    )

    assert result["success"] is False
    assert result["error"] == "Invalid port specification."


def test_ports_success():
    result = asyncio.run(
        PortCheckTool().execute(
            target="127.0.0.1",
            ports="22,80,443",
        )
    )

    assert result["success"] is True
    assert isinstance(result["data"]["ports"], list)
    assert len(result["data"]["ports"]) == 3


def test_port_structure():
    result = asyncio.run(
        PortCheckTool().execute(
            target="127.0.0.1",
            ports="22,80,443",
        )
    )

    for port in result["data"]["ports"]:
        assert "port" in port
        assert "protocol" in port
        assert "state" in port
        assert "service" in port
