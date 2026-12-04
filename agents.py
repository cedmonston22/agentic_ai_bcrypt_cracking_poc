import asyncio
import json
import time

import mcp

from candidates import load_candidates, make_shards, plant_target
from tools import server

DEMO_PASSWORD = "sunshine"
DEMO_COST = 10
DEMO_LIST_SIZE = 400
NUM_WORKERS = 4


def parsed(result):
    if result.structured_content is not None:
        return result.structured_content
    return json.loads(result.content[0].text)


def build_guess_list(size, password):
    base = load_candidates()[:size]
    return plant_target(base, password, size // 2)


async def worker_agent(client, worker_id, shard, stored_hash):
    result = parsed(await client.call_tool(
        "crack_shard", {"candidates": shard, "stored_hash": stored_hash}
    ))
    return worker_id, result["found"], result["checks"]


async def run():
    from llm import ask

    guesses = build_guess_list(DEMO_LIST_SIZE, DEMO_PASSWORD)

    async with mcp.Client(server) as client:
        plan = ask(
            f"You are the coordinator agent. You will split {len(guesses)} password "
            f"guesses across {NUM_WORKERS} worker agents to crack one bcrypt hash. "
            "State the plan in one short sentence."
        )
        print("[coordinator]", plan)

        target = parsed(await client.call_tool(
            "create_target", {"password": DEMO_PASSWORD, "cost": DEMO_COST}
        ))
        stored_hash = target["stored_hash"]
        print(f"[coordinator] target acquired (cost {DEMO_COST}): {stored_hash[:29]}...")

        shards = make_shards(guesses, NUM_WORKERS)
        print(f"[coordinator] dispatching {NUM_WORKERS} worker agents, "
              f"shard sizes {[len(s) for s in shards]}")

        start = time.perf_counter()
        results = await asyncio.gather(*[
            worker_agent(client, i, shards[i], stored_hash) for i in range(NUM_WORKERS)
        ])
        elapsed = time.perf_counter() - start

        found = None
        total_checks = 0
        for worker_id, hit, checks in results:
            total_checks += checks
            print(f"[worker {worker_id}] {'FOUND ' + repr(hit) if hit else 'no hit'} "
                  f"after {checks} checks")
            if hit:
                found = hit

        print(f"[coordinator] workers finished in {elapsed:.2f}s, {total_checks} total checks")

        if found:
            verdict = parsed(await client.call_tool(
                "verify", {"candidate": found, "stored_hash": stored_hash}
            ))
            summary = ask(
                f"You are the verifier agent. The worker agents recovered the candidate "
                f"'{found}' and bcrypt verification returned valid={verdict['valid']}. "
                "Confirm the crack in one short sentence."
            )
            print("[verifier]", summary)
        else:
            print("[verifier] no candidate recovered")


if __name__ == "__main__":
    asyncio.run(run())
