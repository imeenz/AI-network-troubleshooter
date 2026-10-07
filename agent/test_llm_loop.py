import asyncio
import json

from agent.llm_planner import LLMPlanner
from agent.loop import AgentLoop


class FakeLLM:
    """Fake LLM used to test the complete agent loop without API calls."""

    def __init__(self):
        self.calls = 0

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        self.calls += 1

        if self.calls == 1:
            return json.dumps(
                {
                    "action_type": "tool",
                    "tool": "interfaces",
                    "arguments": {},
                    "reason": "Inspect the network interfaces first.",
                }
            )

        return json.dumps(
            {
                "action_type": "diagnosis",
                "diagnosis": "The investigation completed after inspecting the network interfaces.",
                "recommendations": [
                    "Review the interface state and configuration."
                ],
            }
        )


def test_llm_agent_loop():
    async def run():
        fake_llm = FakeLLM()

        planner = LLMPlanner(
            client=fake_llm,
        )

        loop = AgentLoop(
            llm_planner=planner,
        )

        state = await loop.investigate(
            incident="Internet access is unavailable.",
        )

        assert state.status == "completed"
        assert state.iteration == 1

        assert len(state.actions) == 1
        assert len(state.evidence) == 1

        assert state.actions[0]["tool"] == "interfaces"
        assert state.evidence[0]["tool"] == "interfaces"

        assert state.final_diagnosis is not None
        assert len(state.recommendations) == 1

        assert fake_llm.calls == 2

    asyncio.run(run())
