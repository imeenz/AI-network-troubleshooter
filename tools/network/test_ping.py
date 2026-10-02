import asyncio

from tools.network.ping import PingTool


async def main():
    tool = PingTool()

    result = await tool.execute(
        target="8.8.8.8",
        count=2,
    )

    print(result)


if __name__ == "__main__":
    asyncio.run(main())
