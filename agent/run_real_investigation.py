import asyncio
import json

from agent.llm_planner import LLMPlanner
from agent.loop import AgentLoop
from agent.openai_client import OpenAIClient


async def main() -> None:
    planner = LLMPlanner(
        client=OpenAIClient(),
    )

    loop = AgentLoop(
        llm_planner=planner,
    )

    state = await loop.investigate(
        incident="Internet access is unavailable on this machine.",
        max_iterations=5,
    )

    print("\n=== INVESTIGATION RESULT ===\n")

    print(
        json.dumps(
            {
                "status": state.status,
                "iterations": state.iteration,
                "actions": state.actions,
                "evidence": state.evidence,
                "diagnosis": state.final_diagnosis,
                "recommendations": state.recommendations,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
