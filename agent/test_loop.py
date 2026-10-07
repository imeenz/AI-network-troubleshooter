import asyncio

from agent.loop import AgentLoop


def test_agent_loop():
    loop = AgentLoop()

    state = asyncio.run(
        loop.investigate(
            incident="Internet access is unavailable.",
        )
    )

    assert state.status == "completed"
    assert state.iteration == 2

    assert len(state.actions) == 2
    assert len(state.evidence) == 2

    assert state.actions[0]["tool"] == "interfaces"
    assert state.actions[1]["tool"] == "routes"

    assert state.evidence[0]["tool"] == "interfaces"
    assert state.evidence[1]["tool"] == "routes"
