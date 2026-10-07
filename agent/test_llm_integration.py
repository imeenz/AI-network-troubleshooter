import asyncio
import json

from agent.llm_planner import LLMPlanner
from agent.openai_client import OpenAIClient


def test_real_llm_planner():
    async def run():
        planner = LLMPlanner(
            client=OpenAIClient(),
        )

        decision = await planner.plan(
            incident="Internet access is unavailable.",
            evidence=[],
            available_tools=[
                {
                    "name": "interfaces",
                    "description": "Inspect network interfaces.",
                    "input_schema": {
                        "type": "object",
                        "properties": {},
                    },
                },
                {
                    "name": "routes",
                    "description": "Inspect routing table.",
                    "input_schema": {
                        "type": "object",
                        "properties": {},
                    },
                },
            ],
        )

        print(json.dumps(
            {
                "action_type": decision.action_type,
                "tool": decision.tool,
                "arguments": decision.arguments,
                "reason": decision.reason,
                "diagnosis": decision.diagnosis,
                "recommendations": decision.recommendations,
            },
            indent=2,
        ))

        assert decision.action_type in {"tool", "diagnosis"}

        if decision.action_type == "tool":
            assert decision.tool in {"interfaces", "routes"}

    asyncio.run(run())
