import asyncio

from tools.network.interfaces import InterfaceTool


async def main():
    tool = InterfaceTool()

    result = await tool.execute()

    print(result)


if __name__ == "__main__":
    asyncio.run(main())

