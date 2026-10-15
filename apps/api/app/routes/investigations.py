from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from agent.llm_planner import LLMPlanner
from agent.loop import AgentLoop
from agent.openai_client import OpenAIClient


router = APIRouter(
    prefix="/investigations",
    tags=["investigations"],
)


class InvestigationRequest(BaseModel):
    incident: str
    max_iterations: int = 5


class InvestigationResponse(BaseModel):
    status: str
    iterations: int
    actions: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    diagnosis: str | None
    recommendations: list[str]
    rca: dict[str, Any] | None
    diagnosis_report: dict[str, Any] | None


@router.post("", response_model=InvestigationResponse)
async def investigate(request: InvestigationRequest):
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
        rca=state.rca,
        diagnosis_report=state.diagnosis_report,
    )
