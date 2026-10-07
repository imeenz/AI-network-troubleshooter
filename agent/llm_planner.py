import json
from typing import Any, Protocol

from agent.decision import AgentDecision
from agent.prompts import SYSTEM_PROMPT, build_investigation_prompt


class LLMClient(Protocol):
    """Interface for an LLM provider."""

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        ...


class LLMPlanner:
    """Uses an LLM to determine the next troubleshooting action."""

    def __init__(self, client: LLMClient) -> None:
        self.client = client

    async def plan(
        self,
        incident: str,
        evidence: list[dict[str, Any]],
        available_tools: list[dict[str, Any]],
    ) -> AgentDecision:

        prompt = build_investigation_prompt(
            incident=incident,
            evidence=evidence,
            available_tools=available_tools,
        )

        response = await self.client.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=prompt,
        )

        try:
            data = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError("LLM returned invalid JSON") from error

        action_type = data.get("action_type")

        if action_type not in {"tool", "diagnosis"}:
            raise ValueError(
                f"Invalid action_type returned by LLM: {action_type}"
            )

        if action_type == "tool":
            if not data.get("tool"):
                raise ValueError("LLM tool decision is missing 'tool'.")

            if not isinstance(data.get("arguments", {}), dict):
                raise ValueError("LLM tool arguments must be an object.")

        return AgentDecision(
            action_type=action_type,
            tool=data.get("tool"),
            arguments=data.get("arguments", {}),
            reason=data.get("reason"),
            diagnosis=data.get("diagnosis"),
            recommendations=data.get("recommendations", []),
        )
