from agent.planner import Planner


def test_planner_starts_with_interfaces():
    planner = Planner()

    action = planner.plan(
        incident="Internet access is unavailable.",
        evidence=[],
    )

    assert action is not None
    assert action.tool == "interfaces"
    assert action.arguments == {}


def test_planner_checks_routes_after_interfaces():
    planner = Planner()

    evidence = [
        {
            "tool": "interfaces",
            "success": True,
            "data": {
                "interfaces": [],
            },
        }
    ]

    action = planner.plan(
        incident="Internet access is unavailable.",
        evidence=evidence,
    )

    assert action is not None
    assert action.tool == "routes"


def test_planner_stops_after_basic_checks():
    planner = Planner()

    evidence = [
        {
            "tool": "interfaces",
            "success": True,
        },
        {
            "tool": "routes",
            "success": True,
        },
    ]

    action = planner.plan(
        incident="Internet access is unavailable.",
        evidence=evidence,
    )

    assert action is None
