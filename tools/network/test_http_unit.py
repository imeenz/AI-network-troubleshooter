import asyncio

from tools.network.http import HTTPCheckTool


def test_http_invalid_url():
    result = asyncio.run(
        HTTPCheckTool().execute(
            target=""
        )
    )

    assert result["success"] is False
    assert result["error"] == "Invalid URL."


def test_http_invalid_scheme():
    result = asyncio.run(
        HTTPCheckTool().execute(
            target="ftp://example.com"
        )
    )

    assert result["success"] is False
    assert "http://" in result["error"]


def test_http_invalid_timeout():
    result = asyncio.run(
        HTTPCheckTool().execute(
            target="https://google.com",
            timeout=0,
        )
    )

    assert result["success"] is False
    assert "Timeout must be between" in result["error"]


def test_http_success():
    result = asyncio.run(
        HTTPCheckTool().execute(
            target="https://google.com",
        )
    )

    assert result["success"] is True
    assert 200 <= result["data"]["status_code"] < 400
    assert result["data"]["response_time_ms"] >= 0
    assert result["data"]["final_url"].startswith("https://")
