import time
import bcrypt
from multiprocessing import Pool, Manager

from candidates import load_candidates, make_shards, plant_target
from target import make_target


def worker(shard, stored_hash, stop_event):
    checks = 0
    for candidate in shard:
        if stop_event.is_set():
            return None, checks
        checks += 1
        if bcrypt.checkpw(candidate.encode(), stored_hash):
            stop_event.set()
            return candidate, checks
    return None, checks


def parallel_crack(candidates, stored_hash, num_workers):
    shards = make_shards(candidates, num_workers)
    with Manager() as manager:
        stop_event = manager.Event()
        args = [(shard, stored_hash, stop_event) for shard in shards]
        start = time.perf_counter()
        with Pool(num_workers) as pool:
            results = pool.starmap(worker, args)
        elapsed = time.perf_counter() - start
    found = next((w for w, c in results if w is not None), None)
    total_checks = sum(c for _, c in results)
    return found, total_checks, elapsed


if __name__ == "__main__":
    password = "sunshine"
    cost = 10
    plant_index = 200

    candidates = plant_target(load_candidates(), password, plant_index)
    shadow_line, stored_hash = make_target(password, cost)

    print(f"target planted at index {plant_index}, cost {cost}")
    for num_workers in (1, 2, 4, 8, 12):
        found, total_checks, elapsed = parallel_crack(candidates, stored_hash, num_workers)
        rate = total_checks / elapsed if elapsed else 0
        print(f"{num_workers:2d} workers | found={found} | checks={total_checks:4d} | {elapsed:6.2f}s | {rate:7.1f} checks/sec")
