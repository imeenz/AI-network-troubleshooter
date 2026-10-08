from dataclasses import dataclass, field
from typing import Any


@dataclass
class InvestigationState:
    incident: str
    evidence: list[dict[str, Any]] = field(default_factory=list)
    actions: list[dict[str, Any]] = field(default_factory=list)
    current_hypotheses: list[str] = field(default_factory=list)
    status: str = "investigating"
    iteration: int = 0
    max_iterations: int = 10

    final_diagnosis: str | None = None
    recommendations: list[str] = field(default_factory=list)

    rca: dict[str, Any] | None = None
    diagnosis_report: dict[str, Any] | None = None

    def add_evidence(self, result: dict[str, Any]) -> None:
        self.evidence.append(result)

    def add_action(
        self,
        tool: str,
        arguments: dict[str, Any],
    ) -> None:
        self.actions.append(
            {
                "tool": tool,
                "arguments": arguments,
            }
        )

    def next_iteration(self) -> None:
        self.iteration += 1

    def can_continue(self) -> bool:
        return (
            self.status == "investigating"
            and self.iteration < self.max_iterations
        )
