import asyncio

from tools.network.http import HTTPCheckTool


async def main():
    tool = HTTPCheckTool()

    result = await tool.execute(
        target="https://google.com",
    )

    print(result)


if __name__ == "__main__":
    asyncio.run(main())
