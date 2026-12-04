import csv
import os
import statistics

from benchmark import measure_throughput
from candidates import load_candidates
from target import make_target

RESULTS_DIR = "results"
CSV_PATH = os.path.join(RESULTS_DIR, "throughput.csv")

WORKER_GRID = [1, 2, 4, 6, 8, 10, 12, 16, 20, 24, 32]
WORKER_SWEEP_COST = 10
WORKER_SWEEP_N = 200

COST_GRID = [8, 10, 12]
COST_SWEEP_WORKERS = 12
COST_SWEEP_N = {8: 600, 10: 200, 12: 60}

REPEATS = 2

FIELDS = [
    "sweep", "cost", "workers", "per_worker_n", "repeat",
    "total_checks", "wall", "mean_compute", "overhead",
    "compute_cps", "wall_cps",
]


def run_cell(writer, fh, sweep, cost, workers, per_worker_n, candidates, stored_hash):
    cell = []
    for rep in range(1, REPEATS + 1):
        r = measure_throughput(candidates, stored_hash, workers, per_worker_n)
        writer.writerow({
            "sweep": sweep,
            "cost": cost,
            "workers": workers,
            "per_worker_n": per_worker_n,
            "repeat": rep,
            "total_checks": r["total_checks"],
            "wall": round(r["wall"], 3),
            "mean_compute": round(r["mean_compute"], 3),
            "overhead": round(r["overhead"], 3),
            "compute_cps": round(r["compute_cps"], 2),
            "wall_cps": round(r["wall_cps"], 2),
        })
        fh.flush()
        cell.append(r)
    med_compute = statistics.median(c["compute_cps"] for c in cell)
    med_wall = statistics.median(c["wall_cps"] for c in cell)
    print(f"[{sweep}] cost {cost} | {workers:2d}w n={per_worker_n} | "
          f"median compute {med_compute:8.1f} cps | median wall {med_wall:8.1f} cps", flush=True)


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    candidates = load_candidates()

    with open(CSV_PATH, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        fh.flush()

        print("=== worker-scaling sweep (cost 10) ===", flush=True)
        _, stored_hash = make_target("sunshine", WORKER_SWEEP_COST)
        for workers in WORKER_GRID:
            run_cell(writer, fh, "workers", WORKER_SWEEP_COST, workers, WORKER_SWEEP_N, candidates, stored_hash)

        print("=== cost sweep (12 workers) ===", flush=True)
        for cost in COST_GRID:
            _, stored_hash = make_target("sunshine", cost)
            run_cell(writer, fh, "cost", cost, COST_SWEEP_WORKERS, COST_SWEEP_N[cost], candidates, stored_hash)

    print(f"done -> {CSV_PATH}", flush=True)


if __name__ == "__main__":
    main()
