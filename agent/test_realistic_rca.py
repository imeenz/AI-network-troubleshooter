import asyncio

from agent.loop import AgentLoop


class FakePlanner:
    def __init__(self):
        self.called = False

    def plan(self, incident, evidence):
        if not self.called:
            self.called = True

            return type(
                "Action",
                (),
                {
                    "tool": "ping",
                    "arguments": {
                        "target": "192.168.13.2",
                    },
                },
            )()

        return None


class FakeRegistry:
    def list_tools(self):
        return []

    def get_tool(self, name):
        return None


class FakeExecutor:
    def __init__(self):
        self.registry = FakeRegistry()

    async def execute(self, tool, arguments):
        return {
            "tool": "ping",
            "success": False,
            "target": "192.168.13.2",
            "data": {
                "packet_loss": 100,
            },
            "error": "Destination Host Unreachable",
            "evidence": (
                "100% packet loss to 192.168.13.2"
            ),
            "duration_ms": 25.0,
        }


def test_realistic_gateway_failure_rca():
    async def run():
        loop = AgentLoop(
            planner=FakePlanner(),
            executor=FakeExecutor(),
        )

        state = await loop.investigate(
            incident="Internet access is unavailable.",
            max_iterations=3,
        )

        assert state.status == "completed"

        assert state.rca is not None
        assert state.diagnosis_report is not None

        assert state.rca["root_cause"] == "Gateway failure"
        assert state.rca["confidence"] == 1.0

        assert (
            state.diagnosis_report["root_cause"]
            == "Gateway failure"
        )

        assert (
            state.diagnosis_report["confidence"]
            == 1.0
        )

        assert len(
            state.diagnosis_report[
                "supporting_evidence"
            ]
        ) == 1

        assert (
            state.diagnosis_report[
                "supporting_evidence"
            ][0]["target"]
            == "192.168.13.2"
        )

        assert len(
            state.diagnosis_report["recommendations"]
        ) >= 2

        assert any(
            "gateway" in recommendation.lower()
            for recommendation in state.diagnosis_report[
                "recommendations"
            ]
        )

    asyncio.run(run())
