
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent.remediation.approval import ApprovalManager
from agent.remediation.handlers import RemediationHandler
from app.models import RemediationRequest as DatabaseRemediationRequest


class RemediationExecutor:
    """Validate in-memory remediation approval without system changes."""

    ALLOWED_ACTIONS = {"flush_dns_cache", "dns_lookup"}

    def __init__(self, approval_manager: ApprovalManager) -> None:
        self.approval_manager = approval_manager

    def execute(self, request_id: str) -> dict[str, Any]:
        request = self.approval_manager.get(request_id)

        if request.status != "approved":
            raise PermissionError("Remediation requires explicit approval.")

        if request.action not in self.ALLOWED_ACTIONS:
            raise ValueError("Remediation action is not allowlisted.")

        request.status = "consumed"

        return {
            "status": "approved_not_executed",
            "action": request.action,
            "message": "Approval verified; no system changes were made.",
        }


class DatabaseRemediationExecutor:
    """Run approved DNS actions and consume approval only after success."""

    ALLOWED_ACTIONS = {"flush_dns_cache", "dns_lookup"}

    def __init__(self) -> None:
        self.handler = RemediationHandler()

    async def execute(
        self,
        db: AsyncSession,
        request_id: str,
    ) -> dict[str, Any]:
        try:
            result = await db.execute(
                select(DatabaseRemediationRequest)
                .where(
                    DatabaseRemediationRequest.request_id == request_id
                )
                .with_for_update()
            )
            request = result.scalar_one_or_none()

            if request is None:
                raise ValueError("Unknown remediation request.")

            if request.status != "approved":
                raise PermissionError(
                    "Remediation requires explicit approval."
                )

            if request.action not in self.ALLOWED_ACTIONS:
                raise ValueError("Remediation action is not allowlisted.")

            diagnostic = await self.handler.execute(
                action=request.action,
                target=request.target,
            )

            request.status = "consumed"
            await db.commit()

            return {
                "request_id": request.request_id,
                **diagnostic,
                "approval_status": "consumed",
            }

        except Exception:
            await db.rollback()
            raise
