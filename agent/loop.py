from agent.executor import AgentExecutor
from agent.llm_planner import LLMPlanner
from agent.planner import Planner
from agent.state import InvestigationState
from agent.validator import DecisionValidator


class AgentLoop:
    """Main investigation loop for the troubleshooting agent."""

    def __init__(
        self,
        planner: Planner | None = None,
        executor: AgentExecutor | None = None,
        llm_planner: LLMPlanner | None = None,
        validator: DecisionValidator | None = None,
    ) -> None:
        self.planner = planner or Planner()
        self.executor = executor or AgentExecutor()
        self.llm_planner = llm_planner
        self.validator = validator or DecisionValidator(
            self.executor.registry
        )

    async def investigate(
        self,
        incident: str,
        max_iterations: int = 10,
    ) -> InvestigationState:

        state = InvestigationState(
            incident=incident,
            max_iterations=max_iterations,
        )

        while state.can_continue():

            if self.llm_planner is not None:
                available_tools = self.executor.registry.list_tools()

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

        if state.status == "investigating":
            state.status = "max_iterations_reached"

        return state
