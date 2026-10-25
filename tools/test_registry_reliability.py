
import pytest

from tools.registry import ToolRegistry


@pytest.mark.asyncio
async def test_unknown_tool_raises_clear_error():
    registry = ToolRegistry()

    with pytest.raises(
        ValueError,
        match="Unknown diagnostic tool",
    ):
        await registry.execute("does_not_exist")


@pytest.mark.asyncio
async def test_missing_required_argument_is_reported():
    registry = ToolRegistry()

    with pytest.raises(TypeError):
        await registry.execute("ping")


@pytest.mark.asyncio
async def test_invalid_ping_target_returns_structured_failure():
    registry = ToolRegistry()

    result = await registry.execute(
        "ping",
        target="",
        count=1,
    )

    assert result["tool"] == "ping"
    assert result["success"] is False
    assert result["error"] == "Invalid target."
    assert "duration_ms" in result


@pytest.mark.asyncio
async def test_invalid_ping_count_returns_structured_failure():
    registry = ToolRegistry()

    result = await registry.execute(
        "ping",
        target="127.0.0.1",
        count=0,
    )

    assert result["tool"] == "ping"
    assert result["success"] is False
    assert result["error"] == "Count must be between 1 and 10."
