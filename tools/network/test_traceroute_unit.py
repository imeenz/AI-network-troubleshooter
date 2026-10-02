import asyncio

from tools.network.traceroute import TracerouteTool


def test_traceroute_invalid_target():
    result = asyncio.run(
        TracerouteTool().execute(target="")
    )

    assert result["success"] is False
    assert result["error"] == "Invalid target."


def test_traceroute_invalid_max_hops():
    result = asyncio.run(
        TracerouteTool().execute(
            target="google.com",
            max_hops=0,
        )
    )

    assert result["success"] is False
    assert "max_hops must be between" in result["error"]


def test_traceroute_valid_result():
    result = asyncio.run(
        TracerouteTool().execute(
            target="google.com",
            max_hops=3,
        )
    )

    assert result["success"] is True
    assert result["target"] == "google.com"
    assert isinstance(result["data"]["hops"], list)
    assert len(result["data"]["hops"]) > 0

def test_traceroute_hop_structure():
    result = asyncio.run(
        TracerouteTool().execute(
            target="google.com",
            max_hops=3,
        )
    )

    for hop in result["data"]["hops"]:
        assert "hop" in hop
        assert "responded" in hop
        assert isinstance(hop["responded"], bool)
