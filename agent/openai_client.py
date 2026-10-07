import os

from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()


class OpenAIClient:
    """LLM client backed by the OpenAI API."""

    def __init__(self, model: str = "gpt-5.6-luna") -> None:
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        response = await self.client.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=user_prompt,
            text={
                "format": {
                    "type": "json_object",
                }
            },
        )

        return response.output_text
