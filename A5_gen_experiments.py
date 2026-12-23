from A3_var_ordering_algos import *
from A4_experiments import rule3, rule4
import time
import math
import random


# runs one algorithm and returns (size, builds, seconds)
def timed(algo, *args, **kwargs):
    t0 = time.perf_counter()
    order, size, builds = algo(*args, **kwargs)
    return size, builds, time.perf_counter() - t0


# one row per (rule, n): exhaustive (only when n is small), base sifting,
# neighbor sifting; all starting from the natural order 0, 1, ..., n-1
def compare_natural(rules, sizes, exhaustive_up_to=8):
    print(f"{'rule':8} {'n':>3} | {'start':>5} {'optimum':>7} | "
          f"{'base':>5} {'builds':>6} {'sec':>7} | "
          f"{'nbr':>5} {'builds':>6} {'sec':>7}")
    for name, rule in rules:
        for n in sizes:
            start = len(build_bdd(rule, n, list(range(n))).nodes)

            if n <= exhaustive_up_to:
                t0 = time.perf_counter()
                best, opt = exhaustive_search(rule, n)
                ex_sec = time.perf_counter() - t0
                opt_text = str(opt)
            else:
                opt_text = "-"

            b_size, b_builds, b_sec = timed(base_rudell_sifting, rule, n)

            # the probe is part of the neighbor method, so it is timed with it
            t0 = time.perf_counter()
            partners = find_interactions(rule, n)
            order, n_size, n_builds = neighbor_rudell_sifting(rule, n, partners)
            n_sec = time.perf_counter() - t0

            print(f"{name:8} {n:>3} | {start:>5} {opt_text:>7} | "
                  f"{b_size:>5} {b_builds:>6} {b_sec:>7.3f} | "
                  f"{n_size:>5} {n_builds:>6} {n_sec:>7.3f}")
            if n <= exhaustive_up_to:
                print(f"{'':12} exhaustive: {math.factorial(n)} builds, {ex_sec:.3f} sec")


# same comparison from scrambled starting orders, run to convergence;
# reports the mean and worst final size and the mean builds and seconds
def compare_random(rules, sizes, trials=30, seed=0):
    rnd = random.Random(seed)
    print(f"{'rule':8} {'n':>3} | {'base mean':>9} {'worst':>5} {'builds':>7} {'sec':>7} | "
          f"{'nbr mean':>9} {'worst':>5} {'builds':>7} {'sec':>7}")
    for name, rule in rules:
        for n in sizes:
            partners = find_interactions(rule, n)
            base, nbr = [], []
            for t in range(trials):
                start = list(range(n))
                rnd.shuffle(start)
                base.append(timed(base_rudell_sifting, rule, n, start, True))
                nbr.append(timed(neighbor_rudell_sifting, rule, n, partners, start, True))

            def mean(rows, k):
                return sum(r[k] for r in rows) / len(rows)

            print(f"{name:8} {n:>3} | "
                  f"{mean(base, 0):>9.1f} {max(r[0] for r in base):>5} {mean(base, 1):>7.0f} {mean(base, 2):>7.3f} | "
                  f"{mean(nbr, 0):>9.1f} {max(r[0] for r in nbr):>5} {mean(nbr, 1):>7.0f} {mean(nbr, 2):>7.3f}")


if __name__ == "__main__":
    rules = [("rule3", rule3), ("rule4", rule4)]

    print("From the natural order, one pass")
    compare_natural(rules, [6, 8, 10, 12])

    print()
    print("From 30 random orders, to convergence")
    compare_random(rules, [8, 12])