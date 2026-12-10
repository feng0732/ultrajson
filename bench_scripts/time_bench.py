"""Timing benchmark comparing decode scenarios (run before/after change).

Uses timeit-style repeated runs with warmup and reports median wall time.
"""
import gc
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ujson  # noqa: E402

KEYS = [
    "id", "name", "email", "city", "country",
    "score", "active", "role", "created_at", "tenant_id",
]


def build_doc(n):
    parts = ["["]
    for i in range(n):
        parts.append("{")
        for j, k in enumerate(KEYS):
            parts.append('"%s":"v%d_%d"%s' % (k, j, i % 97, "," if j < len(KEYS) - 1 else ""))
        parts.append("}" if i == n - 1 else "},")
    parts.append("]")
    return "".join(parts)


def time_it(fn, repeats, warmup=1):
    for _ in range(warmup):
        fn()
    gc.collect()
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - t0)
    return statistics.median(samples) * 1000.0


def main():
    big = build_doc(300_000)
    small = '{"id":1,"name":"x","email":"e","city":"c","country":"co",' \
            '"score":1.5,"active":true,"role":"r","created_at":"t","tenant_id":9}'
    ints = "[" + ",".join(str(i) for i in range(10_000)) + "]"

    # big document: one decode per repeat (memory dominated)
    t_big = time_it(lambda: ujson.loads(big), repeats=7)
    print(f"300k-object document : {t_big:8.1f} ms/load")

    # many small decodes: dict overhead dominated, 20k loads per repeat
    t_small = time_it(lambda: [ujson.loads(small) for _ in range(20_000)], repeats=5)
    print(f"20k small object loads: {t_small:8.1f} ms/batch")

    # no keys at all: ensure arrays of scalars don't regress
    t_ints = time_it(lambda: [ujson.loads(ints) for _ in range(200)], repeats=5)
    print(f"200 int-array loads  : {t_ints:8.1f} ms/batch")


if __name__ == "__main__":
    main()
