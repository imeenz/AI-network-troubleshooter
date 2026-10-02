import asyncio

from tools.network.interfaces import InterfaceTool


def test_interfaces_success():
    result = asyncio.run(
        InterfaceTool().execute()
    )

    assert result["success"] is True
    assert isinstance(result["data"]["interfaces"], list)
    assert len(result["data"]["interfaces"]) > 0


def test_interface_structure():
    result = asyncio.run(
        InterfaceTool().execute()
    )

    for interface in result["data"]["interfaces"]:
        assert "name" in interface
        assert "state" in interface
        assert "mtu" in interface
        assert "addresses" in interface

        assert isinstance(interface["addresses"], list)


def test_loopback_exists():
    result = asyncio.run(
        InterfaceTool().execute()
    )

    names = [
        interface["name"]
        for interface in result["data"]["interfaces"]
    ]

    assert "lo" in names
