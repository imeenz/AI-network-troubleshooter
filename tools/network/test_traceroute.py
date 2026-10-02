import asyncio

from tools.network.traceroute import TracerouteTool


async def main():
    tool = TracerouteTool()

    result = await tool.execute(
        target="google.com",
        max_hops=8,
    )

    print(result)


if __name__ == "__main__":
    asyncio.run(main())
