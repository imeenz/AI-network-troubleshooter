from fastapi.testclient import TestClient

from app.main import app

from unittest.mock import AsyncMock, patch


client = TestClient(app)


def test_list_diagnostic_tools():
    response = client.get("/diagnostics/tools")

    assert response.status_code == 200

    tools = response.json()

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


def test_ping_diagnostic_api():
    response = client.post(
        "/diagnostics/ping",
        json={
            "target": "127.0.0.1",
            "count": 1,
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["tool"] == "ping"
    assert result["success"] is True
    assert result["target"] == "127.0.0.1"
    assert result["data"]["packets_sent"] == 1
    assert result["data"]["packets_received"] == 1


def test_unknown_tool():
    response = client.post(
        "/diagnostics/does_not_exist",
        json={},
    )

    assert response.status_code == 404
def test_ping_diagnostic_rejects_invalid_input():
    response = client.post(
        "/diagnostics/ping",
        json={
            "target": "",
            "count": 1,
        },
    )

    assert response.status_code == 200

    result = response.json()
    assert result["tool"] == "ping"
    assert result["success"] is False
    assert result["error"] == "Invalid target."


def test_diagnostic_execution_failure_returns_structured_result():
    with patch(
        "tools.network.ping.PingTool.execute",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Simulated diagnostic failure"),
    ):
        response = client.post(
            "/diagnostics/ping",
            json={
                "target": "127.0.0.1",
                "count": 1,
            },
        )

    assert response.status_code == 502
    assert response.json()["detail"] == "Diagnostic tool execution failed."
def test_ping_diagnostic_rejects_invalid_count():
    response = client.post(
        "/diagnostics/ping",
        json={
            "target": "127.0.0.1",
            "count": 0,
        },
    )

    assert response.status_code == 200

    result = response.json()
    assert result["tool"] == "ping"
    assert result["success"] is False
    assert result["error"] == "Count must be between 1 and 10."
