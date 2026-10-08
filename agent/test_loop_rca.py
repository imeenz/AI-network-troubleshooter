import asyncio

from agent.loop import AgentLoop


class FakePlanner:
    def plan(self, incident, evidence):
        if not evidence:
            return type(
                "Action",
                (),
                {
                    "tool": "interfaces",
                    "arguments": {},
                },
            )()

        return None


class FakeExecutor:
    async def execute(self, tool, arguments):
        return {
            "tool": "interfaces",
            "success": True,
            "target": None,
            "data": {
                "interfaces": [
                    {
                        "name": "eth0",
                        "operstate": "UP",
                    }
                ]
            },
            "error": None,
            "evidence": "Interface eth0 is up.",
            "duration_ms": 10.0,
        }

    @property
    def registry(self):
        return type(
            "Registry",
            (),
            {
                "list_tools": lambda self: [],
                "get_tool": lambda self, name: None,
            },
        )()


def test_loop_runs_rca_after_investigation():
    async def run():
        loop = AgentLoop(
            planner=FakePlanner(),
            executor=FakeExecutor(),
        )

        state = await loop.investigate(
            incident="Internet access is unavailable.",
            max_iterations=2,
        )

        assert state.diagnosis_report is not None
        assert state.rca is not None
        assert "confidence" in state.rca
        assert "hypotheses" in state.rca

    asyncio.run(run())
