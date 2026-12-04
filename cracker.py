import time
import bcrypt

from candidates import load_candidates, plant_target
from target import make_target


def crack_shard(shard, stored_hash):
    checks = 0
    for candidate in shard:
        checks += 1
        if bcrypt.checkpw(candidate.encode(), stored_hash):
            return candidate, checks
    return None, checks


if __name__ == "__main__":
    password = "sunshine"
    cost = 10
    plant_index = 200

    candidates = plant_target(load_candidates(), password, plant_index)
    shadow_line, stored_hash = make_target(password, cost)

    start = time.perf_counter()
    found, checks = crack_shard(candidates, stored_hash)
    elapsed = time.perf_counter() - start

    print("planted index:", plant_index)
    print("found:", found)
    print("checks to find:", checks)
    print(f"time: {elapsed:.2f} s")
    print(f"throughput: {checks / elapsed:.1f} checks/sec")
