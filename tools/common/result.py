from typing import Any


class DiagnosticResult:
    """Standard result returned by diagnostic tools."""

    def __init__(
        self,
        *,
        tool: str,
        success: bool,
        target: str | None = None,
        data: dict[str, Any] | None = None,
        error: str | None = None,
        evidence: str | None = None,
        duration_ms: float | None = None,
    ) -> None:
        self.tool = tool
        self.success = success
        self.target = target
        self.data = data or {}
        self.error = error
        self.evidence = evidence
        self.duration_ms = duration_ms

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": self.tool,
            "success": self.success,
            "target": self.target,
            "data": self.data,
            "error": self.error,
            "evidence": self.evidence,
            "duration_ms": self.duration_ms,
        }
