import asyncio

from tools.network.dns import DNSLookupTool


async def main():
    tool = DNSLookupTool()

    result = await tool.execute(
        target="google.com",
        record_type="A",
    )

    print(result)


if __name__ == "__main__":
    asyncio.run(main())
