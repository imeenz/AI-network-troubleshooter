
import ipaddress
import re
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import RemediationRequest
from agent.remediation.executor import DatabaseRemediationExecutor
from app.security import require_remediation_api_key

router = APIRouter(
    prefix="/remediation",
    tags=["Remediation"],
    dependencies=[Depends(require_remediation_api_key)],
)
ALLOWED_ACTIONS = {"dns_lookup", "flush_dns_cache"}

VALID_HOSTNAME_LABEL = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$"
)


class RemediationProposal(BaseModel):
    action: str = Field(min_length=1, max_length=100)
    target: str = Field(min_length=1, max_length=255)
    reason: str = Field(min_length=1, max_length=1000)


def validate_proposal(action: str, target: str) -> None:
    if action not in ALLOWED_ACTIONS:
        raise HTTPException(
            status_code=422,
            detail="Action is not allowlisted.",
        )

    if action != "dns_lookup":
        return

    hostname = target.strip().rstrip(".")

    if not hostname or len(hostname) > 253:
        raise HTTPException(
            status_code=422,
            detail="Invalid DNS hostname.",
        )

    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        raise HTTPException(
            status_code=422,
            detail="DNS target must be a hostname, not an IP address.",
        )

    if any(
        not VALID_HOSTNAME_LABEL.fullmatch(label)
        for label in hostname.split(".")
    ):
        raise HTTPException(
            status_code=422,
            detail="Invalid DNS hostname.",
        )


def serialize_request(request: RemediationRequest) -> dict:
    return {
        "request_id": request.request_id,
        "action": request.action,
        "target": request.target,
        "reason": request.reason,
        "status": request.status,
        "created_at": (
            request.created_at.isoformat()
            if request.created_at
            else None
        ),
    }


@router.post("/proposals", status_code=201)
async def create_proposal(
    payload: RemediationProposal,
    db: AsyncSession = Depends(get_db),
):
    action = payload.action.strip()
    target = payload.target.strip()
    reason = payload.reason.strip()

    validate_proposal(action, target)

    if not reason:
        raise HTTPException(
            status_code=422,
            detail="Reason must not be empty.",
        )

    request = RemediationRequest(
        request_id=str(uuid4()),
        action=action,
        target=target,
        reason=reason,
        status="pending",
    )

    db.add(request)
    await db.commit()
    await db.refresh(request)

    return serialize_request(request)


async def update_status(
    request_id: str,
    status: str,
    db: AsyncSession,
):
    result = await db.execute(
        select(RemediationRequest)
        .where(RemediationRequest.request_id == request_id)
        .with_for_update()
    )
    request = result.scalar_one_or_none()

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="Unknown remediation request.",
        )

    if request.status != "pending":
        raise HTTPException(
            status_code=409,
            detail=f"Request is already {request.status}.",
        )

    request.status = status
    await db.commit()
    await db.refresh(request)

    response = serialize_request(request)
    response["message"] = (
        "Approval recorded. No network changes were executed."
        if status == "approved"
        else "Remediation request rejected."
    )
    return response


@router.post("/proposals/{request_id}/approve")
async def approve_proposal(
    request_id: str,
    db: AsyncSession = Depends(get_db),
):
    return await update_status(request_id, "approved", db)


@router.post("/proposals/{request_id}/reject")
async def reject_proposal(
    request_id: str,
    db: AsyncSession = Depends(get_db),
):
    return await update_status(request_id, "rejected", db)


@router.get("/proposals/{request_id}")
async def get_proposal(
    request_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(RemediationRequest).where(
            RemediationRequest.request_id == request_id
        )
    )
    request = result.scalar_one_or_none()

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="Unknown remediation request.",
        )

    return serialize_request(request)


@router.post("/proposals/{request_id}/execute")
async def execute_proposal(
    request_id: str,
    db: AsyncSession = Depends(get_db),
):
    executor = DatabaseRemediationExecutor()

    try:
        return await executor.execute(db, request_id)
    except PermissionError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        status_code = (
            404
            if str(exc) == "Unknown remediation request."
            else 400
        )
        raise HTTPException(
            status_code=status_code,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=502,
            detail="DNS diagnostic failed. Approval remains available.",
        ) from exc
