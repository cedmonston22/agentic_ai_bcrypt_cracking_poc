import asyncio
from concurrent.futures import ProcessPoolExecutor

import bcrypt
from mcp.server.mcpserver import MCPServer

from cracker import crack_shard as _crack_shard

server = MCPServer(name="bcrypt-cracking-tools")

_pool = None


def _get_pool():
    global _pool
    if _pool is None:
        _pool = ProcessPoolExecutor()
    return _pool


@server.tool()
def create_target(password: str, cost: int) -> dict:
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=cost))
    return {"stored_hash": hashed.decode()}


@server.tool()
async def crack_shard(candidates: list[str], stored_hash: str) -> dict:
    loop = asyncio.get_event_loop()
    found, checks = await loop.run_in_executor(
        _get_pool(), _crack_shard, candidates, stored_hash.encode()
    )
    return {"found": found, "checks": checks}


@server.tool()
def verify(candidate: str, stored_hash: str) -> dict:
    valid = bcrypt.checkpw(candidate.encode(), stored_hash.encode())
    return {"valid": valid}


if __name__ == "__main__":
    server.run(transport="stdio")
