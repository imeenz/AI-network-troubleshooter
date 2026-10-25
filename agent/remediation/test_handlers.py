
import socket
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agent.remediation.handlers import RemediationHandler


@pytest.mark.asyncio
async def test_dns_lookup_returns_addresses():
    handler = RemediationHandler()

    fake_results = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.10", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.10", 0)),
        (
            socket.AF_INET6,
            socket.SOCK_STREAM,
            6,
            "",
            ("2001:db8::10", 0, 0, 0),
        ),
    ]

    fake_loop = MagicMock()
    fake_loop.getaddrinfo = AsyncMock(return_value=fake_results)

    with patch(
        "agent.remediation.handlers.asyncio.get_running_loop",
        return_value=fake_loop,
    ):
        result = await handler.execute("dns_lookup", "example.com")

    assert result["status"] == "completed"
    assert result["action"] == "dns_lookup"
    assert result["target"] == "example.com"
    assert result["addresses"] == ["192.0.2.10", "2001:db8::10"]


@pytest.mark.asyncio
async def test_rejects_unknown_action():
    handler = RemediationHandler()

    with pytest.raises(ValueError, match="not allowlisted"):
        await handler.execute("delete_files", "example.com")


@pytest.mark.asyncio
async def test_rejects_ip_address():
    handler = RemediationHandler()

    with pytest.raises(ValueError, match="hostname"):
        await handler.execute("dns_lookup", "192.0.2.1")


@pytest.mark.asyncio
async def test_rejects_invalid_hostname():
    handler = RemediationHandler()

    with pytest.raises(ValueError, match="invalid"):
        await handler.execute("dns_lookup", "-invalid.example")


@pytest.mark.asyncio
async def test_flush_dns_cache_fails_safely_without_utility():
    handler = RemediationHandler()

    with patch(
        "agent.remediation.handlers.shutil.which",
        return_value=None,
    ):
        with pytest.raises(
            RuntimeError,
            match="No supported DNS-cache flush utility",
        ):
            await handler.execute("flush_dns_cache", "localhost")

