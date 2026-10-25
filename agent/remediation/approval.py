from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class RemediationRequest:
    request_id: str
    action: str
    target: str
    reason: str
    status: str
    created_at: str


class ApprovalManager:
    """Require explicit approval before remediation can execute."""

    def __init__(self) -> None:
        self._requests: dict[str, RemediationRequest] = {}

    def propose(
        self,
        action: str,
        target: str,
        reason: str,
    ) -> RemediationRequest:
        if not all(
            isinstance(value, str) and value.strip()
            for value in (action, target, reason)
        ):
            raise ValueError("Action, target, and reason are required.")

        request = RemediationRequest(
            request_id=str(uuid4()),
            action=action.strip(),
            target=target.strip(),
            reason=reason.strip(),
            status="pending",
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self._requests[request.request_id] = request
        return request

    def approve(self, request_id: str) -> RemediationRequest:
        request = self._get_request(request_id)

        if request.status != "pending":
            raise ValueError(
                f"Cannot approve a request with status '{request.status}'."
            )

        request.status = "approved"
        return request

    def reject(self, request_id: str) -> RemediationRequest:
        request = self._get_request(request_id)

        if request.status != "pending":
            raise ValueError(
                f"Cannot reject a request with status '{request.status}'."
            )

        request.status = "rejected"
        return request

    def get(self, request_id: str) -> RemediationRequest:
        return self._get_request(request_id)

    def _get_request(self, request_id: str) -> RemediationRequest:
        try:
            return self._requests[request_id]
        except KeyError as exc:
            raise ValueError("Unknown remediation request.") from exc
