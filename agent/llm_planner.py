
import json
from typing import Any, Protocol

from agent.decision import AgentDecision
from agent.prompts import (
    SYSTEM_PROMPT,
    FINAL_DIAGNOSIS_PROMPT,
    build_investigation_prompt,
    build_final_diagnosis_prompt,
)


class LLMClient(Protocol):
    """Interface for an LLM provider."""

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        ...


class LLMPlanner:
    """Uses an LLM to plan diagnostics and produce final diagnoses."""

    def __init__(self, client: LLMClient) -> None:
        self.client = client

    @staticmethod
    def _parse_response(response: str) -> dict[str, Any]:
        try:
            data = json.loads(response)
        except json.JSONDecodeError as error:
            raise ValueError("LLM returned invalid JSON") from error

        if not isinstance(data, dict):
            raise ValueError("LLM response must be a JSON object.")

        return data

    @staticmethod
    def _build_decision(data: dict[str, Any]) -> AgentDecision:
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

        recommendations = data.get("recommendations", [])

        if not isinstance(recommendations, list) or not all(
            isinstance(item, str) for item in recommendations
        ):
            raise ValueError("LLM recommendations must be a list of strings.")

        return AgentDecision(
            action_type=action_type,
            tool=data.get("tool"),
            arguments=data.get("arguments", {}),
            reason=data.get("reason"),
            diagnosis=data.get("diagnosis"),
            recommendations=recommendations,
        )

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

        return self._build_decision(self._parse_response(response))

    async def diagnose(
        self,
        incident: str,
        evidence: list[dict[str, Any]],
        actions: list[dict[str, Any]],
    ) -> AgentDecision:
        """Produce a final diagnosis without allowing another tool action."""

        prompt = build_final_diagnosis_prompt(
            incident=incident,
            evidence=evidence,
            actions=actions,
        )

        response = await self.client.generate(
            system_prompt=FINAL_DIAGNOSIS_PROMPT,
            user_prompt=prompt,
        )

        data = self._parse_response(response)

        if data.get("action_type") != "diagnosis":
            raise ValueError(
                "Final diagnosis response must have action_type='diagnosis'."
            )

        decision = self._build_decision(data)

        if not decision.diagnosis or not decision.diagnosis.strip():
            raise ValueError("Final diagnosis is empty.")

        return decision
