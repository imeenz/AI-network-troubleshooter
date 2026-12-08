
import logging

from agent.diagnosis_builder import DiagnosisBuilder
from agent.executor import AgentExecutor
from agent.planner import Planner
from agent.rca_service import RCAService
from agent.state import InvestigationState
from agent.validator import DecisionValidator

logger = logging.getLogger(__name__)


class AgentLoop:
    def __init__(
        self,
        planner=None,
        executor=None,
        llm_planner=None,
        validator=None,
        rca_service=None,
        diagnosis_builder=None,
    ):
        self.planner = planner or Planner()
        self.executor = executor or AgentExecutor()
        self.llm_planner = llm_planner
        self.validator = validator or DecisionValidator(
            self.executor.registry
        )

        self.rca_service = rca_service or RCAService()
        self.diagnosis_builder = (
            diagnosis_builder or DiagnosisBuilder()
        )

    async def investigate(
        self,
        incident: str,
        max_iterations: int = 10,
    ):
        state = InvestigationState(
            incident=incident,
            max_iterations=max_iterations,
        )

        while state.can_continue():
            if self.llm_planner is not None:
                available_tools = (
                    self.executor.registry.list_tools()
                )

                decision = await self.llm_planner.plan(
                    incident=state.incident,
                    evidence=state.evidence,
                    available_tools=available_tools,
                )

                decision = self.validator.validate(
                    decision=decision,
                    evidence=state.evidence,
                    incident=state.incident,
                    actions=state.actions,
                )

                if decision.action_type == "diagnosis":
                    state.final_diagnosis = decision.diagnosis
                    state.recommendations = (
                        decision.recommendations or []
                    )
                    state.status = "completed"
                    break

                tool = decision.tool
                arguments = decision.arguments or {}

                if not tool:
                    raise ValueError(
                        "LLM decision is missing a tool."
                    )

            else:
                action = self.planner.plan(
                    incident=state.incident,
                    evidence=state.evidence,
                )

                if action is None:
                    state.status = "completed"
                    break

                tool = action.tool
                arguments = action.arguments

            state.add_action(
                tool=tool,
                arguments=arguments,
            )

            result = await self.executor.execute(
                tool=tool,
                arguments=arguments,
            )

            state.add_evidence(result)
            state.next_iteration()

        # If the action limit was reached, give the LLM one
        # final opportunity to diagnose the collected evidence.
        if state.status == "investigating":
            state.status = "max_iterations_reached"

        if (
            state.status == "max_iterations_reached"
            and self.llm_planner is not None
        ):
            finalizer = getattr(
                self.llm_planner,
                "diagnose",
                None,
            )

            if callable(finalizer):
                try:
                    final_decision = await finalizer(
                        incident=state.incident,
                        evidence=state.evidence,
                        actions=state.actions,
                    )

                    final_decision = self.validator.validate(
                        decision=final_decision,
                        evidence=state.evidence,
                        incident=state.incident,
                        actions=state.actions,
                    )

                    if final_decision.action_type != "diagnosis":
                        raise ValueError(
                            "Final assessment must be a diagnosis."
                        )

                    state.final_diagnosis = (
                        final_decision.diagnosis
                    )
                    state.recommendations = (
                        final_decision.recommendations or []
                    )
                    state.status = "completed"

                except Exception:
                    logger.exception(
                        "Final AI diagnosis failed."
                    )

        self._run_rca(state)

        return state

    def _run_rca(
        self,
        state: InvestigationState,
    ) -> None:
        analysis = self.rca_service.analyze(
            incident=state.incident,
            evidence=state.evidence,
        )

        report = self.diagnosis_builder.build(
            analysis,
        )

        state.rca = {
            "root_cause": analysis.root_cause,
            "confidence": analysis.confidence,
            "explanation": analysis.explanation,
            "hypotheses": [
                {
                    "name": hypothesis.name,
                    "description": hypothesis.description,
                    "confidence": hypothesis.confidence,
                    "supporting_evidence": (
                        hypothesis.supporting_evidence
                    ),
                    "contradicting_evidence": (
                        hypothesis.contradicting_evidence
                    ),
                }
                for hypothesis in analysis.hypotheses
            ],
        }

        # Preserve recommendations from both RCA and the LLM.
        recommendations = (
            (report.recommendations or [])
            + (state.recommendations or [])
        )

        report.recommendations = list(
            dict.fromkeys(
                item.strip()
                for item in recommendations
                if isinstance(item, str) and item.strip()
            )
        )

        state.diagnosis_report = report.to_dict()
