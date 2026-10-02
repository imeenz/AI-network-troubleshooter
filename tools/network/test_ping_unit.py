import asyncio

from tools.network.ping import PingTool


def test_ping_invalid_target():
    result = asyncio.run(
        PingTool().execute(target="")
    )

    assert result["success"] is False
    assert result["error"] == "Invalid target."


def test_ping_invalid_count():
    result = asyncio.run(
        PingTool().execute(
            target="127.0.0.1",
            count=0,
        )
    )

    assert result["success"] is False
    assert "Count must be between" in result["error"]


def test_ping_invalid_timeout():
    result = asyncio.run(
        PingTool().execute(
            target="127.0.0.1",
            timeout=0,
        )
    )

    assert result["success"] is False
    assert "Timeout must be between" in result["error"]


def test_ping_localhost():
    result = asyncio.run(
        PingTool().execute(
            target="127.0.0.1",
            count=1,
        )
    )

    assert result["success"] is True
    assert result["data"]["packets_sent"] == 1
    assert result["data"]["packets_received"] == 1
