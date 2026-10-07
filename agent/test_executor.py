import asyncio

from agent.executor import AgentExecutor


def test_executor_runs_ping():
    executor = AgentExecutor()

    result = asyncio.run(
        executor.execute(
            tool="ping",
            arguments={
                "target": "127.0.0.1",
                "count": 1,
            },
        )
    )

    assert result["tool"] == "ping"
    assert result["success"] is True
    assert result["target"] == "127.0.0.1"


def test_executor_rejects_unknown_tool():
    executor = AgentExecutor()

    try:
        asyncio.run(
            executor.execute(
                tool="arbitrary_shell",
                arguments={},
            )
        )
    except ValueError as error:
        assert "Unknown diagnostic tool" in str(error)
    else:
        raise AssertionError(
            "Executor accepted an unknown tool."
        )
