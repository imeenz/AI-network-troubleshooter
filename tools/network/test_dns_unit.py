import asyncio

from tools.network.dns import DNSLookupTool


def test_dns_invalid_domain():
    result = asyncio.run(
        DNSLookupTool().execute(target="")
    )

    assert result["success"] is False
    assert result["error"] == "Invalid domain."


def test_dns_invalid_record_type():
    result = asyncio.run(
        DNSLookupTool().execute(
            target="google.com",
            record_type="INVALID",
        )
    )

    assert result["success"] is False
    assert "Unsupported record type" in result["error"]


def test_dns_a_record():
    result = asyncio.run(
        DNSLookupTool().execute(
            target="google.com",
            record_type="A",
        )
    )

    assert result["success"] is True
    assert result["data"]["record_type"] == "A"
    assert len(result["data"]["records"]) > 0

def test_dns_mx_record():
    result = asyncio.run(
        DNSLookupTool().execute(
            target="google.com",
            record_type="MX",
        )
    )

    assert result["success"] is True
    assert result["data"]["record_type"] == "MX"
    assert len(result["data"]["records"]) > 0
