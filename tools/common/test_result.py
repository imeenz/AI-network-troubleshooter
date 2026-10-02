from tools.common.result import DiagnosticResult


def test_success_result():
    result = DiagnosticResult(
        tool="ping",
        success=True,
        target="127.0.0.1",
        data={
            "packets_received": 1,
        },
        evidence="Host responded successfully.",
        duration_ms=12.5,
    ).to_dict()

    assert result["tool"] == "ping"
    assert result["success"] is True
    assert result["target"] == "127.0.0.1"
    assert result["data"]["packets_received"] == 1
    assert result["evidence"] == "Host responded successfully."
    assert result["duration_ms"] == 12.5


def test_failure_result():
    result = DiagnosticResult(
        tool="ping",
        success=False,
        target="10.0.0.1",
        error="Host unreachable.",
    ).to_dict()

    assert result["success"] is False
    assert result["error"] == "Host unreachable."
