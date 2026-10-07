from agent.state import InvestigationState


def test_investigation_state():
    state = InvestigationState(
        incident="Internet connectivity is unavailable."
    )

    assert state.status == "investigating"
    assert state.iteration == 0
    assert state.can_continue() is True


def test_add_evidence():
    state = InvestigationState(
        incident="Cannot access the internet."
    )

    result = {
        "tool": "ping",
        "success": True,
    }

    state.add_evidence(result)

    assert len(state.evidence) == 1
    assert state.evidence[0]["tool"] == "ping"


def test_add_action():
    state = InvestigationState(
        incident="Cannot access the internet."
    )

    state.add_action(
        tool="ping",
        arguments={
            "target": "192.168.1.1",
        },
    )

    assert len(state.actions) == 1
    assert state.actions[0]["tool"] == "ping"


def test_iteration_limit():
    state = InvestigationState(
        incident="Network failure.",
        max_iterations=2,
    )

    state.next_iteration()
    state.next_iteration()

    assert state.iteration == 2
    assert state.can_continue() is False
