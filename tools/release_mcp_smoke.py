"""Verify that a reviewed DocFlags CLI or bundle negotiates MCP over stdio."""

import argparse
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from build_mcpb import TOOLS


async def smoke(command, args, label):
    async with asyncio.timeout(30):
        async with stdio_client(StdioServerParameters(command=command, args=args)) as streams:
            async with ClientSession(*streams) as session:
                await session.initialize()
                names = {tool.name for tool in (await session.list_tools()).tools}
                if names != set(TOOLS):
                    raise ValueError(f"Unexpected {label} MCP tool inventory: {sorted(names)}")
                print(f"{label} MCP stdio: {len(names)} expected tools")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrypoint")
    parser.add_argument("--script", action="store_true", help="Run the extracted bundle's reviewed Python entry point")
    options = parser.parse_args()
    if options.script:
        asyncio.run(smoke(sys.executable, ["-E", "-s", options.entrypoint], "Extracted bundle"))
    else:
        asyncio.run(smoke(options.entrypoint, ["--mcp"], "Installed"))
