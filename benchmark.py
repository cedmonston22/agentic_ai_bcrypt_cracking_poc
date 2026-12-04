import time
import bcrypt
from multiprocessing import Pool

from candidates import load_candidates
from target import make_target


def throughput_worker(shard, stored_hash):
    start = time.perf_counter()
    checks = 0
    for candidate in shard:
        bcrypt.checkpw(candidate.encode(), stored_hash)
        checks += 1
    compute = time.perf_counter() - start
    return checks, compute


def build_batches(candidates, num_workers, per_worker_n):
    batches = []
    total = len(candidates)
    for i in range(num_workers):
        batch = [candidates[(i * per_worker_n + j) % total] for j in range(per_worker_n)]
        batches.append(batch)
    return batches


def measure_throughput(candidates, stored_hash, num_workers, per_worker_n):
    batches = build_batches(candidates, num_workers, per_worker_n)
    args = [(batch, stored_hash) for batch in batches]
    start = time.perf_counter()
    with Pool(num_workers) as pool:
        results = pool.starmap(throughput_worker, args)
    wall = time.perf_counter() - start
    total_checks = sum(c for c, _ in results)
    mean_compute = sum(t for _, t in results) / len(results)
    return {
        "workers": num_workers,
        "per_worker_n": per_worker_n,
        "total_checks": total_checks,
        "wall": wall,
        "mean_compute": mean_compute,
        "overhead": wall - mean_compute,
        "compute_cps": total_checks / mean_compute,
        "wall_cps": total_checks / wall,
    }


if __name__ == "__main__":
    cost = 10
    per_worker_n = 300
    candidates = load_candidates()
    _, stored_hash = make_target("sunshine", cost)

    print(f"cost {cost}, per-worker batch {per_worker_n}")
    header = f"{'workers':>7} | {'checks':>6} | {'wall':>6} | {'compute':>7} | {'overhd':>6} | {'compute cps':>11} | {'wall cps':>8}"
    print(header)
    print("-" * len(header))
    for n in (1, 12):
        r = measure_throughput(candidates, stored_hash, n, per_worker_n)
        print(f"{r['workers']:>7} | {r['total_checks']:>6} | {r['wall']:>5.1f}s | {r['mean_compute']:>6.1f}s | {r['overhead']:>5.1f}s | {r['compute_cps']:>11.1f} | {r['wall_cps']:>8.1f}")
