import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS_DIR = "results"
CSV_PATH = os.path.join(RESULTS_DIR, "throughput.csv")
PHYSICAL_CORES = 12


def load():
    return pd.read_csv(CSV_PATH)


def plot_workers(df):
    w = df[df["sweep"] == "workers"]
    g = w.groupby("workers").median(numeric_only=True).reset_index()
    workers = g["workers"].to_numpy()
    compute = g["compute_cps"].to_numpy()
    wall = g["wall_cps"].to_numpy()
    ideal = compute[0] * workers

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(workers, ideal, "--", color="gray", label="ideal linear (N x 1 core)")
    ax.plot(workers, compute, "o-", color="#2563eb", label="compute throughput")
    ax.plot(workers, wall, "s-", color="#dc2626", label="wall-clock throughput")
    ax.axvline(PHYSICAL_CORES, color="black", linestyle=":", linewidth=1)
    ax.text(PHYSICAL_CORES + 0.3, compute.max() * 0.15, "12 physical cores",
            rotation=90, va="bottom", fontsize=9)
    ax.set_xlabel("worker processes")
    ax.set_ylabel("bcrypt checks / sec (cost 10)")
    ax.set_title("Parallel bcrypt throughput vs worker count")
    ax.legend()
    ax.grid(True, alpha=0.3)
    out = os.path.join(RESULTS_DIR, "workers_scaling.png")
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out


def plot_cost(df):
    c = df[df["sweep"] == "cost"]
    g = c.groupby("cost").median(numeric_only=True).reset_index()
    costs = g["cost"].to_numpy()
    compute = g["compute_cps"].to_numpy()

    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar([str(int(x)) for x in costs], compute, color="#7c3aed", width=0.6)
    ax.set_yscale("log")
    ax.set_xlabel("bcrypt cost factor")
    ax.set_ylabel("checks / sec (8 workers, log scale)")
    ax.set_title("Throughput collapses as work factor rises")
    for rect, val in zip(bars, compute):
        ax.text(rect.get_x() + rect.get_width() / 2, val, f"{val:.0f}",
                ha="center", va="bottom", fontsize=10)
    for i in range(1, len(compute)):
        ratio = compute[i - 1] / compute[i]
        ax.text(i - 0.5, (compute[i - 1] * compute[i]) ** 0.5, f"{ratio:.1f}x",
                ha="center", color="#dc2626", fontsize=11, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.3)
    out = os.path.join(RESULTS_DIR, "cost_scaling.png")
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out


if __name__ == "__main__":
    df = load()
    print("wrote:", plot_workers(df))
    print("wrote:", plot_cost(df))
