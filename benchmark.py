"""Produce paired timing measurements. Only Python's standard library is required."""
import csv
import gc
import tracemalloc
import platform
import random
import statistics
from pathlib import Path
from time import perf_counter_ns

from flood import region, replay, solve

ROOT = Path(__file__).resolve().parent
METHODS = ("brute", "bt", "fast", "bnb", "memo", "strong")
SEED, CASES, REPEATS = 211, 7, 5
SIZES = range(2, 7)


def boards():
    rng = random.Random(SEED)
    for n in SIZES:
        seen = set()
        while len(seen) < CASES:
            grid = tuple("".join(rng.choice("BGR") for _ in range(n)) for _ in range(n))
            if len(set("".join(grid))) == 3 and grid not in seen:
                seen.add(grid)
                yield n, len(seen), grid


def run():
    records = []
    runtime = f"{platform.python_implementation()} {platform.python_version()} {platform.system()} {platform.machine()}"
    for n, case, board in boards():
        # Warm up and validate outside the timed section.
        checks = {k: solve(board, k) for k in METHODS}
        target = len(checks["brute"].path)
        samples = {k: [] for k in METHODS}
        batches = {}
        for k, result in checks.items():
            if len(result.path) != target or region(replay(board, result.path))[1]:
                raise AssertionError((board, k, result.path))
            batches[k] = max(1, min(100, 500 // result.nodes))
        for i in range(REPEATS):
            j = (i + case) % len(METHODS)
            for k in METHODS[j:] + METHODS[:j]:
                batch = batches[k]
                start = perf_counter_ns()
                for _ in range(batch):
                    solve(board, k, trace=False)
                samples[k].append((perf_counter_ns() - start) / batch / 1e6)
        for k, result in checks.items():
            row = dict(side=n, cells=n*n, case=case, grid="/".join(board), method=k,
                       path=result.path, minimum=target, generated=result.nodes,
                       expanded=result.expanded, cuts=result.cuts, peak=result.peak,
                       batch=batches[k], runtime=runtime)
            row.update({f"ms_{i+1}": round(x, 7) for i, x in enumerate(samples[k])})
            row["median_ms"] = round(statistics.median(samples[k]), 7)
            row.update(min_ms=round(min(samples[k]), 7), max_ms=round(max(samples[k]), 7),
                       stdev_ms=round(statistics.stdev(samples[k]), 7))
            # One additional invocation, outside all timing windows.
            gc.collect()
            tracemalloc.start()
            try:
                solve(board, k, trace=False)
                row["peak_kib"] = round(tracemalloc.get_traced_memory()[1] / 1024, 3)
            finally:
                tracemalloc.stop()
            records.append(row)
    with (ROOT / "measurements.csv").open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(records)
    print(runtime, len(records), "board-method pairs")


def summary():
    with (ROOT / "measurements.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    series = {}
    for k in METHODS:
        series[k] = {}
        for n in SIZES:
            block = [r for r in rows if r["method"] == k and int(r["side"]) == n]
            assert len(block) == CASES
            series[k][n] = (statistics.median(float(r["median_ms"]) for r in block),
                            statistics.median(int(r["generated"]) for r in block),
                            statistics.median(float(r["peak_kib"]) for r in block))
    return series


if __name__ == "__main__":
    run()
    for method, results in summary().items():
        print(method, results)
