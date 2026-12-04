# Measuring the Parallel and Work-Factor Limits of Agentic bcrypt Cracking

**Author:** _(your name)_
**Course:** CSC 3201 — Mastery Extension
**Date:** _(date)_

> **Attribution.** This project is a bcrypt extension of Eric Yocam's agentic AI
> scrypt-cracking proof of concept
> (<https://github.com/ericyoc/agentic_ai_scrypt_cracking_poc>). The multi-agent
> structure (coordinator, worker, and verifier agents driven by a small local
> language model, with the Model Context Protocol as the tool boundary) follows
> Yocam's design. The contributions of this extension are the port from scrypt to
> bcrypt, the replacement of the serial asyncio worker layer with true
> multiprocessing, and a set of real speed measurements that the original proof of
> concept does not report.
>
> **Educational use only.** Every hash cracked in this project is one I generated
> myself for the experiment. The code is only ever run against a self-created test
> hash.

## 1. Objective

The goal of this extension is not merely to recover a password. It is to answer a
measurable question: **when a multi-agent system cracks a bcrypt hash, what
actually determines how fast it goes?** Specifically, I measure how cracking
throughput responds to (a) the number of parallel workers and (b) the bcrypt cost
factor, and I use those measurements to state a concrete defensive conclusion
about password-hashing work factors.

## 2. Background

bcrypt is a deliberately slow, salted password-hashing function. Its cost factor
is an exponent: a cost of `c` performs `2^c` rounds of the underlying key
schedule, so increasing the cost by one *doubles* the work required for every
single password check — for the defender verifying a login and for an attacker
guessing. bcrypt is also *memory-hard* in a modest way: each hash maintains a
roughly 4 KB table of state, so many hashes computed at once compete for cache and
memory bandwidth. Both properties are central to the measurements below.

Yocam's proof of concept demonstrates the agentic cracking *structure* but reports
no throughput numbers. Because password cracking is fundamentally a
performance question — the entire defensive argument rests on how expensive each
guess is — I treat the measurement itself as the contribution.

## 3. System Architecture

The system is a pipeline of small, single-purpose Python modules:

- **`target.py`** generates the victim: a bcrypt hash of a chosen password at a
  chosen cost, formatted as a shadow-file line.
- **`candidates.py`** builds the guess list from the NLTK word corpus, splits it
  into shards (round-robin), and can plant the target password at a chosen index
  for controlled, repeatable experiments.
- **`cracker.py`** is the serial baseline: it checks a shard against the stored
  hash with `bcrypt.checkpw` and reports throughput in checks per second.
- **`parallel_cracker.py`** runs the crack across OS processes with Python's
  `multiprocessing`, with an early-stop event shared across workers.
- **`benchmark.py`**, **`run_sweep.py`**, and **`run_cost_sweep.py`** form the
  measurement harness (Section 4).
- **`llm.py`**, **`tools.py`**, and **`agents.py`** form the agentic layer.

### The agentic layer

Following Yocam, the agentic layer has three roles driven by a small local model
(`Qwen/Qwen2.5-0.5B-Instruct`, run on CPU):

1. A **coordinator agent** plans the attack and splits the guess list across the
   worker agents.
2. Several **worker agents** each take a shard and crack it.
3. A **verifier agent** independently confirms the recovered password against the
   stored hash.

The agents communicate with the cracking engine through an **MCP server**
(`tools.py`) that exposes three tools: `create_target`, `crack_shard`, and
`verify`. This is the "tool boundary" from Yocam's design — the agents never call
the cracking functions directly, only through MCP.

### The key difference from the original

Yocam's reference orchestrates its workers with `asyncio`. Because bcrypt
verification is CPU-bound and Python's Global Interpreter Lock serializes
CPU-bound work within a process, an asyncio design does **not** achieve true
parallel speedup — the workers interleave on one core. In this extension the
`crack_shard` MCP tool offloads each shard to a **separate process**, so the
worker agents genuinely run in parallel. The benchmark in Section 5 measures the
speedup this buys, which is the whole point of the change.

## 4. Method

**Metrics.** Naive wall-clock timing of a short crack is dominated by process
startup overhead, which grows with worker count and can make *more* workers look
slower. To separate real parallel compute from that overhead, each worker times
its own check loop. I report two throughputs:

- **compute throughput** = total checks ÷ mean per-worker loop time — the raw
  parallel compute, overhead-free.
- **wall-clock throughput** = total checks ÷ the pool's wall time — the
  real-world rate, including process startup.

The gap between them is the overhead, measured rather than estimated.

**Fair workload.** For the worker-count sweep, every worker is given an equal
fixed batch (200 checks each) so adding workers increases total work while
per-worker work stays constant; throughput, not wall time, is the comparison. Each
cell is run twice and the median is reported.

**Blind workers.** Worker processes receive only a shard of candidate words and
the stored hash — never the password or its location — so the measured time
reflects honest searching, not a shortcut.

**Environment.** AMD Ryzen AI 9 HX 370 (12 physical / 24 logical cores), Windows
11, Python 3.14. Libraries: bcrypt 5.0.0, nltk 3.10.4, torch 2.14.1 (CPU),
transformers 5.4.0, mcp 2.3.0.

## 5. Results

### 5.1 Worker-count scaling (cost 10)

![Throughput vs worker count](results/workers_scaling.png)

| workers | compute cps | speedup | wall cps |
|--------:|------------:|--------:|---------:|
| 1  | 24.3  | 1.0×  | 19.4  |
| 2  | 48.4  | 2.0×  | 38.3  |
| 4  | 95.6  | 3.9×  | 73.4  |
| 6  | 136.0 | 5.6×  | 99.7  |
| 8  | 171.3 | 7.1×  | 121.4 |
| 10 | 204.8 | 8.4×  | 138.2 |
| 12 | 235.8 | 9.7×  | 153.2 |
| 16 | 303.3 | 12.5× | 188.8 |
| 20 | 363.7 | 15.0× | 208.5 |
| 24 | 420.7 | 17.3× | 218.0 |

Two effects stand out. First, speedup is **sub-linear even within the physical
cores**: at 12 workers the compute throughput is 9.7× the single-worker rate, not
12×, because the parallel hashes contend for cache and memory bandwidth — bcrypt's
memory-hardness working as a defense. Second, and more important for an attacker,
the **wall-clock throughput flattens hard past 12 physical cores**: doubling the
workers from 12 to 24 raises real throughput only from 153 to 218 checks per
second (about 1.4×), while the measured process-startup overhead roughly doubles.
Adding workers beyond the physical core count buys very little, and pushing to full
oversubscription did nothing but saturate the machine.

### 5.2 Cost-factor scaling (8 workers)

![Throughput vs cost factor](results/cost_scaling.png)

| cost | compute cps | drop vs previous |
|-----:|------------:|-----------------:|
| 8  | 586.8 | —     |
| 10 | 157.1 | 3.7× |
| 12 | 37.0  | 4.2× |

Throughput falls by roughly **4× for every +2 in the cost factor**, exactly as
bcrypt's design predicts (each +1 doubles the work, so +2 quadruples it). From
cost 8 to cost 12 the attacker's throughput drops by **15.9×** — close to the
theoretical `2^4 = 16`.

### 5.3 Agentic demo

Running `agents.py` against a 401-word planted list at cost 10 with four worker
agents, the coordinator splits the list, the four workers crack their shards in
parallel through the MCP `crack_shard` tool, worker 0 recovers the planted
password, and the verifier confirms it — end to end in about ten seconds,
including model load. This exercises the full Yocam structure on top of the real
multiprocessing engine.

## 6. Discussion: The Defensive Takeaway

The two measurements point to the same conclusion from opposite directions.

- **Parallelism gives the attacker sharply diminishing returns.** Because bcrypt
  is memory-hard, throughput is bounded by physical cores and memory bandwidth,
  not by thread count. An attacker cannot simply "add cores" to win cheaply; past
  the physical core count the curve is nearly flat.
- **The cost factor gives the defender exponential leverage.** Each increment of
  the cost factor multiplies the attacker's per-guess cost, forever, while costing
  the defender only a one-time, linear increase in legitimate-login time.

The practical rule follows directly: **a defender should raise the bcrypt cost
factor to the highest value that keeps legitimate verification acceptable** (a
common target is roughly 250 ms per login), rather than hoping an attacker lacks
hardware. The attacker pays the same exponential price on every one of billions of
guesses; the defender pays it once per login. The measurements turn that
well-known advice into numbers: +2 cost ≈ 4× slower for the attacker, whereas
doubling the attacker's worker count past the core limit bought only ~1.4×.

## 7. Limitations and Future Work

- The benchmark runs on a single CPU machine; GPU or ASIC attackers would shift
  the absolute numbers (though bcrypt's memory-hardness also resists those).
- The local language model is small (0.5B) and drives orchestration and reporting,
  not the cracking itself; a larger model would not change the throughput results.
- A natural next step is to add guess-list size as a third swept variable and to
  compare the same harness against scrypt and argon2 under identical conditions.

## References

1. E. Yocam, *Agentic AI scrypt Cracking Proof of Concept.*
   <https://github.com/ericyoc/agentic_ai_scrypt_cracking_poc>
2. N. Provos and D. Mazières, "A Future-Adaptable Password Scheme," USENIX, 1999.
   (bcrypt.)
