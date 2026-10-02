from abc import ABC, abstractmethod
from typing import Any

from tools.common.result import DiagnosticResult


class DiagnosticTool(ABC):
    """Base interface for all network diagnostic tools."""

    name: str
    description: str

    input_schema: dict[str, Any] = {
        "type": "object",
        "properties": {},
    }

    def success_result(
        self,
        *,
        target: str | None = None,
        data: dict[str, Any] | None = None,
        evidence: str | None = None,
        duration_ms: float | None = None,
    ) -> dict[str, Any]:
        return DiagnosticResult(
            tool=self.name,
            success=True,
            target=target,
            data=data,
            evidence=evidence,
            duration_ms=duration_ms,
        ).to_dict()

    def failure_result(
        self,
        *,
        target: str | None = None,
        error: str,
        data: dict[str, Any] | None = None,
        evidence: str | None = None,
        duration_ms: float | None = None,
    ) -> dict[str, Any]:
        return DiagnosticResult(
            tool=self.name,
            success=False,
            target=target,
            data=data,
            error=error,
            evidence=evidence,
            duration_ms=duration_ms,
        ).to_dict()

    @abstractmethod
    async def execute(self, **kwargs: Any) -> dict[str, Any]:
        """Execute the diagnostic and return a structured result."""
        raise NotImplementedError
