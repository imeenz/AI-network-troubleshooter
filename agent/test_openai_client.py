import asyncio

from agent.openai_client import OpenAIClient


def test_openai_client():
    async def run():
        client = OpenAIClient()

        response = await client.generate(
           system_prompt="You are a network troubleshooting assistant.",
           user_prompt="""
        Return this JSON object:
        {
           "status": "success",
           "message": "LLM connection successful"
        }
        """,
        )
        print(response)

        assert response
        assert "success" in response
    asyncio.run(run())
