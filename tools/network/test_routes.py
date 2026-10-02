import asyncio

from tools.network.routes import RouteTableTool


async def main():
    tool = RouteTableTool()

    result = await tool.execute()

    print(result)


if __name__ == "__main__":
    asyncio.run(main())
