import asyncio
import json

from agent.llm_planner import LLMPlanner
from agent.loop import AgentLoop
from agent.openai_client import OpenAIClient


async def main():
    planner = LLMPlanner(
        client=OpenAIClient()
    )

    loop = AgentLoop(
        llm_planner=planner
    )

    state = await loop.investigate(
        incident="Internet access is unavailable on this machine.",
        max_iterations=5,
    )

    print("\n" + "=" * 70)
    print("AI NETWORK TROUBLESHOOTING RESULT")
    print("=" * 70)

    print("\nSTATUS:")
    print(state.status)

    print("\nITERATIONS:")
    print(state.iteration)

    print("\nACTIONS:")
    print(
        json.dumps(
            state.actions,
            indent=2,
        )
    )

    print("\nEVIDENCE:")
    print(
        json.dumps(
            state.evidence,
            indent=2,
        )
    )

    print("\nLLM DIAGNOSIS:")
    print(state.final_diagnosis)

    print("\nLLM RECOMMENDATIONS:")
    print(
        json.dumps(
            state.recommendations,
            indent=2,
        )
    )

    print("\n" + "-" * 70)
    print("RCA RESULT")
    print("-" * 70)

    print(
        json.dumps(
            state.rca,
            indent=2,
        )
    )

    print("\n" + "-" * 70)
    print("STRUCTURED DIAGNOSIS REPORT")
    print("-" * 70)

    print(
        json.dumps(
            state.diagnosis_report,
            indent=2,
        )
    )

    print("\n" + "=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
