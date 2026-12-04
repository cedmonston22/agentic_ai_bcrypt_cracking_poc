import csv
import os
import statistics

from benchmark import measure_throughput
from candidates import load_candidates
from target import make_target

CSV_PATH = os.path.join("results", "throughput.csv")
WORKERS = 8
COST_N = {8: 800, 10: 200, 12: 50}
REPEATS = 2

FIELDS = [
    "sweep", "cost", "workers", "per_worker_n", "repeat",
    "total_checks", "wall", "mean_compute", "overhead",
    "compute_cps", "wall_cps",
]


def main():
    candidates = load_candidates()
    with open(CSV_PATH, "a", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        print("=== cost sweep (8 workers) ===", flush=True)
        for cost in (8, 10, 12):
            _, stored_hash = make_target("sunshine", cost)
            cell = []
            for rep in range(1, REPEATS + 1):
                r = measure_throughput(candidates, stored_hash, WORKERS, COST_N[cost])
                writer.writerow({
                    "sweep": "cost",
                    "cost": cost,
                    "workers": WORKERS,
                    "per_worker_n": COST_N[cost],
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
            med = statistics.median(c["compute_cps"] for c in cell)
            print(f"cost {cost} | {WORKERS}w n={COST_N[cost]} | median compute {med:8.1f} cps", flush=True)
    print("cost sweep done", flush=True)


if __name__ == "__main__":
    main()
