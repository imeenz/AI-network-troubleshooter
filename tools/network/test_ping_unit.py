import asyncio

from tools.network.ping import PingTool


class FakePingProcess:
    def __init__(self, returncode, stdout, stderr=b""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr

    async def communicate(self):
        return self.stdout, self.stderr


def run_mocked_ping(
    monkeypatch,
    returncode,
    stdout,
    stderr=b"",
    count=4,
):
    process = FakePingProcess(returncode, stdout, stderr)

    async def fake_create_subprocess_exec(*args, **kwargs):
        return process

    monkeypatch.setattr(
        "tools.network.ping.asyncio.create_subprocess_exec",
        fake_create_subprocess_exec,
    )

    return asyncio.run(
        PingTool().execute(
            target="192.0.2.1",
            count=count,
            timeout=1,
        )
    )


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
    assert result["data"]["packet_loss"] == 0.0


def test_failed_ping_preserves_total_packet_loss(monkeypatch):
    output = (
        "PING 192.0.2.1 (192.0.2.1) 56(84) bytes of data.\n\n"
        "--- 192.0.2.1 ping statistics ---\n"
        "4 packets transmitted, 0 received, 100% packet loss, "
        "time 3000ms\n"
    )

    result = run_mocked_ping(
        monkeypatch,
        returncode=1,
        stdout=output.encode(),
    )

    assert result["success"] is False
    assert result["data"]["packets_sent"] == 4
    assert result["data"]["packets_received"] == 0
    assert result["data"]["packet_loss"] == 100.0


def test_failed_ping_preserves_partial_packet_loss(monkeypatch):
    output = (
        "PING 192.0.2.1 (192.0.2.1) 56(84) bytes of data.\n"
        "64 bytes from 192.0.2.1: icmp_seq=1 ttl=64 time=1.0 ms\n"
        "\n--- 192.0.2.1 ping statistics ---\n"
        "4 packets transmitted, 2 received, 50% packet loss, "
        "time 3000ms\n"
        "rtt min/avg/max/mdev = 1.0/1.0/1.0/0.0 ms\n"
    )

    result = run_mocked_ping(
        monkeypatch,
        returncode=1,
        stdout=output.encode(),
    )

    assert result["success"] is False
    assert result["data"]["packets_sent"] == 4
    assert result["data"]["packets_received"] == 2
    assert result["data"]["packet_loss"] == 50.0

    assert result["data"]["latency"]["avg_ms"] == 1.0


def test_unreachable_network_without_statistics(monkeypatch):
    result = run_mocked_ping(
        monkeypatch,
        returncode=2,
        stdout=b"",
        stderr=b"ping: connect: Network is unreachable\n",
        count=1,
    )

    assert result["success"] is False
    assert result["error"] == "ping: connect: Network is unreachable"
    assert result["data"]["raw_output"] == ""
    assert "packets_sent" not in result["data"]
