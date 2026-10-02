import asyncio

from tools.network.routes import RouteTableTool


def test_routes_success():
    result = asyncio.run(
        RouteTableTool().execute()
    )

    assert result["success"] is True
    assert isinstance(result["data"]["routes"], list)
    assert isinstance(result["data"]["default_routes"], list)


def test_route_structure():
    result = asyncio.run(
        RouteTableTool().execute()
    )

    for route in result["data"]["routes"]:
        assert isinstance(route, dict)
        assert "dst" in route


def test_default_route_detection():
    result = asyncio.run(
        RouteTableTool().execute()
    )

    for route in result["data"]["default_routes"]:
        assert route["dst"] == "default"
