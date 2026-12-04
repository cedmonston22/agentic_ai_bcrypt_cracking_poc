import asyncio
import json

import mcp

from tools import server


def parsed(result):
    if result.structured_content is not None:
        return result.structured_content
    return json.loads(result.content[0].text)


async def main():
    async with mcp.Client(server) as client:
        tools = await client.list_tools()
        print("tools:", [t.name for t in tools.tools])

        target = await client.call_tool("create_target", {"password": "sunshine", "cost": 8})
        stored_hash = parsed(target)["stored_hash"]
        print("target hash:", stored_hash[:29], "...")

        shard = ["apple", "orange", "sunshine", "banana", "grape"]
        result = await client.call_tool("crack_shard", {"candidates": shard, "stored_hash": stored_hash})
        print("crack_shard:", parsed(result))

        hit = parsed(result)["found"]
        verdict = await client.call_tool("verify", {"candidate": hit, "stored_hash": stored_hash})
        print("verify:", parsed(verdict))


if __name__ == "__main__":
    asyncio.run(main())
