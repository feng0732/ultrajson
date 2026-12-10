"""Final acceptance check: resident memory of 300k decoded objects.

Measures retained Python allocations via tracemalloc (allocator-independent,
directly reflects the objects kept alive by the decoded result) and RSS via
/proc, then reports the optimized build's footprint relative to baseline.
"""
import gc
import os
import sys
import tracemalloc

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ujson  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mem_bench import KEYS, build_doc, rss_kb  # noqa: E402


def main():
    n = 300_000
    doc = build_doc(n)

    gc.collect()
    tracemalloc.start()
    base_traced, _ = tracemalloc.get_traced_memory()
    base_rss = rss_kb()

    result = ujson.loads(doc)

    cur_traced, peak = tracemalloc.get_traced_memory()
    end_rss = rss_kb()
    tracemalloc.stop()

    n_key_ids = len({id(k) for d in result for k in d})
    n_slots = n * len(KEYS)

    print(f"objects                 : {n:,}")
    print(f"key slots               : {n_slots:,}")
    print(f"distinct key objects    : {n_key_ids:,}")
    print(f"retained traced memory  : {(cur_traced - base_traced) / 1e6:.1f} MB")
    print(f"peak traced memory      : {peak / 1e6:.1f} MB")
    print(f"retained RSS growth     : {(end_rss - base_rss) / 1024:.1f} MB")

    # sanity: content and order
    assert list(result[0].keys()) == KEYS
    assert result[0] == {k: "v%d_0" % j for j, k in enumerate(KEYS)}
    print("content/order check     : OK")


if __name__ == "__main__":
    main()
