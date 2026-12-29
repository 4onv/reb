"""Start `reb mcp` as a client would, over stdio, and list its tools. Usage: check_mcp.py path/to/reb"""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main(command: str) -> None:
    async with stdio_client(StdioServerParameters(command=command, args=["mcp"])) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            result = await session.call_tool("list_profiles", {})
            assert tools and result.content, "the server started but returned nothing"
            print(f"MCP server: {len(tools)} tools")


asyncio.run(asyncio.wait_for(main(sys.argv[1]), timeout=60))
