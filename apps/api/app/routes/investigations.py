
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent.llm_planner import LLMPlanner
from agent.loop import AgentLoop
from agent.openai_client import OpenAIClient

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/investigations",
    tags=["investigations"],
)


class InvestigationRequest(BaseModel):
    incident: str = Field(min_length=1, max_length=2000)
    max_iterations: int = Field(default=5, ge=1, le=10)


class InvestigationResponse(BaseModel):
    status: str
    iterations: int
    actions: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    diagnosis: str | None
    recommendations: list[str]
    rca: dict[str, Any] | None = None
    diagnosis_report: dict[str, Any] | None = None


@router.post("", response_model=InvestigationResponse)
async def investigate(request: InvestigationRequest):
    try:
        planner = LLMPlanner(client=OpenAIClient())
        loop = AgentLoop(llm_planner=planner)

        state = await loop.investigate(
            incident=request.incident,
            max_iterations=request.max_iterations,
        )

        return InvestigationResponse(
            status=state.status,
            iterations=state.iteration,
            actions=state.actions,
            evidence=state.evidence,
            diagnosis=state.final_diagnosis,
            recommendations=state.recommendations,
            rca=getattr(state, "rca", None),
            diagnosis_report=getattr(state, "diagnosis_report", None),
        )

    except ValueError as error:
        logger.warning("Investigation rejected: %s", error)
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except Exception as error:
        logger.exception("Investigation failed unexpectedly")
        raise HTTPException(
            status_code=500,
            detail="Investigation failed unexpectedly. Check the API logs.",
        ) from error

