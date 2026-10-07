import pytest

from agent.decision import AgentDecision
from agent.validator import DecisionValidator


def test_valid_tool_decision():
    validator = DecisionValidator()

    decision = AgentDecision(
        action_type="tool",
        tool="interfaces",
        arguments={},
        reason="Inspect interfaces.",
    )

    result = validator.validate(
        decision=decision,
        evidence=[],
    )

    assert result.tool == "interfaces"


def test_unknown_tool_is_rejected():
    validator = DecisionValidator()

    decision = AgentDecision(
        action_type="tool",
        tool="fake_tool",
        arguments={},
    )

    with pytest.raises(ValueError):
        validator.validate(
            decision=decision,
            evidence=[],
        )


def test_missing_required_argument_is_rejected():
    validator = DecisionValidator()

    decision = AgentDecision(
        action_type="tool",
        tool="ping",
        arguments={},
    )

    with pytest.raises(ValueError):
        validator.validate(
            decision=decision,
            evidence=[],
        )


def test_valid_diagnosis():
    validator = DecisionValidator()

    decision = AgentDecision(
        action_type="diagnosis",
        diagnosis="The default route appears to be unavailable.",
        recommendations=["Check the default gateway."],
    )

    result = validator.validate(
        decision=decision,
        evidence=[],
    )

    assert result.action_type == "diagnosis"
def test_invented_target_is_rejected():
    validator = DecisionValidator()

    decision = AgentDecision(
        action_type="tool",
        tool="ping",
        arguments={
            "target": "192.168.99.99",
        },
    )

    with pytest.raises(ValueError, match="not grounded"):
        validator.validate(
            decision=decision,
            evidence=[],
            incident="Internet access is unavailable.",
        )


def test_safe_probe_target_is_allowed():
    validator = DecisionValidator()

    decision = AgentDecision(
        action_type="tool",
        tool="ping",
        arguments={
            "target": "8.8.8.8",
        },
    )

    result = validator.validate(
        decision=decision,
        evidence=[],
        incident="Internet access is unavailable.",
    )

    assert result.tool == "ping"
def test_repeated_tool_action_is_rejected():
    validator = DecisionValidator()

    decision = AgentDecision(
        action_type="tool",
        tool="interfaces",
        arguments={},
    )

    previous_actions = [
        {
            "tool": "interfaces",
            "arguments": {},
        }
    ]

    with pytest.raises(ValueError, match="already been executed"):
        validator.validate(
            decision=decision,
            evidence=[],
            incident="Internet access is unavailable.",
            actions=previous_actions,
        )
