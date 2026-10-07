import asyncio

from agent.llm_planner import LLMPlanner


class FakeLLM:
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        return """
        {
            "action_type": "tool",
            "tool": "interfaces",
            "arguments": {},
            "reason": "Inspect network interfaces first."
        }
        """


def test_llm_planner_returns_tool_decision():
    planner = LLMPlanner(FakeLLM())

    decision = asyncio.run(
        planner.plan(
            incident="Internet access is unavailable.",
            evidence=[],
            available_tools=[
                {
                    "name": "interfaces",
                    "description": "Inspect network interfaces.",
                }
            ],
        )
    )

    assert decision.action_type == "tool"
    assert decision.tool == "interfaces"
    assert decision.arguments == {}
    assert decision.reason == "Inspect network interfaces first."
