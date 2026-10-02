import asyncio

from tools.network.ports import PortCheckTool


async def main():
    tool = PortCheckTool()

    result = await tool.execute(
        target="127.0.0.1",
        ports="22,80,443",
    )

    print(result)


if __name__ == "__main__":
    asyncio.run(main())
