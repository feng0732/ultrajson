"""Memory benchmark for decoding many structurally-identical objects.

Generates a JSON array of N objects sharing the same key set, decodes it
with ujson, and reports resident memory (RSS), result size, key identity
sharing, decode timing and correctness/order checks.

Run with: python3 -I bench_scripts/mem_bench.py [n_objects] [n_batches]
"""
import gc
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ujson  # noqa: E402

KEYS = [
    "id", "name", "email", "city", "country",
    "score", "active", "role", "created_at", "tenant_id",
]


def rss_kb():
    with open("/proc/self/status") as fp:
        for line in fp:
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    raise RuntimeError("VmRSS not found")


def build_doc(n):
    parts = ["["]
    for i in range(n):
        parts.append("{")
        for j, k in enumerate(KEYS):
            parts.append('"%s":"v%d_%d"%s' % (k, j, i % 97, "," if j < len(KEYS) - 1 else ""))
        parts.append("}" if i == n - 1 else "},")
    parts.append("]")
    return "".join(parts)


def walk_stats(result):
    """Return (n_dicts, n_key_refs, distinct_key_ids, result_bytes)."""
    seen_ids = set()
    key_ids = set()
    n_dicts = 0
    total = 0
    stack = [result]
    visited = set()
    while stack:
        obj = stack.pop()
        oid = id(obj)
        if oid in visited:
            continue
        visited.add(oid)
        total += sys.getsizeof(obj)
        if isinstance(obj, dict):
            n_dicts += 1
            for k, v in obj.items():
                key_ids.add(id(k))
                if id(k) not in seen_ids:
                    seen_ids.add(id(k))
                    total += sys.getsizeof(k)
                stack.append(v)
        elif isinstance(obj, list):
            stack.extend(obj)
        elif isinstance(obj, str):
            pass
    return n_dicts, len(key_ids), total


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300_000
    batches = int(sys.argv[2]) if len(sys.argv) > 2 else 1

    doc = build_doc(n)
    doc_bytes = len(doc.encode("utf-8"))

    # Expected structure for correctness checks
    expected_first = {k: "v%d_%d" % (j, 0) for j, k in enumerate(KEYS)}
    expected_last = {k: "v%d_%d" % (j, (n - 1) % 97) for j, k in enumerate(KEYS)}

    gc.collect()
    base_rss = rss_kb()

    results = []
    times = []
    for b in range(batches):
        t0 = time.perf_counter()
        decoded = ujson.loads(doc)
        times.append(time.perf_counter() - t0)
        results.append(decoded)

    gc.collect()
    end_rss = rss_kb()

    decoded = results[0]

    # ---- correctness: content, key order, key identity ----
    assert decoded[0] == expected_first, "content mismatch (first)"
    assert decoded[-1] == expected_last, "content mismatch (last)"
    assert list(decoded[0].keys()) == KEYS, "key order mismatch"
    assert list(decoded[-1].keys()) == KEYS, "key order mismatch"

    n_dicts, distinct_keys, result_bytes = walk_stats(decoded)

    # identity check: every object's j-th key is the same Python object
    first_key_ids = [id(k) for k in decoded[0].keys()]
    identity_ok = all(
        [id(k) for k in decoded[i].keys()] == first_key_ids
        for i in range(0, n, max(1, n // 1000))
    )

    print(f"objects per document : {n_dicts:,}")
    print(f"key slots per doc    : {n_dicts * len(KEYS):,}")
    print(f"distinct key objects : {distinct_keys:,}")
    print(f"stable identity reuse: {identity_ok}")
    print(f"input document size  : {doc_bytes / 1e6:.1f} MB")
    print(f"result deep size     : {result_bytes / 1e6:.1f} MB")
    print(f"baseline RSS         : {base_rss / 1024:.1f} MB")
    print(f"RSS after {batches} batch(es)   : {end_rss / 1024:.1f} MB")
    print(f"RSS growth           : {(end_rss - base_rss) / 1024:.1f} MB")
    print(f"decode time (last)   : {times[-1] * 1000:.1f} ms")
    print(f"decode time (avg)    : {sum(times) / len(times) * 1000:.1f} ms")


if __name__ == "__main__":
    main()
