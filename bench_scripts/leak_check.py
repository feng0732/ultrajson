"""Verify interned keys do not accumulate across repeated loads() calls.

Each decode result is dropped before the next, so only one document is live
at a time. RSS must stay flat across batches apart from allocator noise.
"""
import gc
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ujson  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mem_bench import build_doc, rss_kb  # noqa: E402


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300_000
    doc = build_doc(n)

    # warm up intern table / allocator
    ujson.loads(doc)
    gc.collect()
    start = rss_kb()

    prev = start
    for i in range(6):
        result = ujson.loads(doc)
        n_keys = len({id(k) for d in result for k in d})
        del result
        gc.collect()
        cur = rss_kb()
        print(f"batch {i + 1}: RSS={cur / 1024:7.1f} MB  delta-vs-prev="
              f"{(cur - prev) / 1024:+6.1f} MB  distinct keys in doc={n_keys}")
        prev = cur

    total = rss_kb() - start
    print(f"total drift after 6 single-live batches: {total / 1024:+.1f} MB")


if __name__ == "__main__":
    main()
