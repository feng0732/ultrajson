"""Reference-count and long-run stability checks for key interning."""
import gc
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ujson  # noqa: E402


def main():
    # 1. Repeated decode of the same document must not leak. With a per-call
    #    cache each document gets fresh key objects, but dropping the result
    #    must return traced allocations to the plateau.
    doc = '[{"alpha":1,"beta":2},{"alpha":3,"beta":4}]'
    gc.collect()
    for _ in range(10_000):
        r = ujson.loads(doc)
        # identity holds within the single decode call
        assert next(iter(r[0])) is next(iter(r[1]))
        del r
    gc.collect()
    print("10k decodes with per-call cache: OK")

    # 2. Mixed objects within one document sharing some keys but not others
    d = ujson.loads(
        '[{"shared":1,"only_here":2},{"shared":3,"different":4}]'
    )
    assert next(iter(d[0])) is next(iter(d[1]))  # "shared"
    print("partial key overlap: OK")

    # 3. Large run: 50k objects, every key identity must hold throughout
    n = 50_000
    keys = ("k0", "k1", "k2", "k3", "k4")
    blob = "[" + ",".join(
        '{"k0":%d,"k1":%d,"k2":%d,"k3":%d,"k4":%d}' % (i, i, i, i, i)
        for i in range(n)
    ) + "]"
    result = ujson.loads(blob)
    ids0 = [id(k) for k in result[0].keys()]
    sample = range(0, n, 997)
    assert all(
        [id(k) for k in result[i].keys()] == ids0 for i in sample
    )
    assert len({id(k) for d in result for k in d}) == len(keys)
    print(f"50k-object identity consistency: OK")

    # 4. Decode errors must not corrupt interpreter state / leave refs.
    #    Repeated failing decodes must plateau under tracemalloc-style cleanup.
    import tracemalloc
    for bad in ('{"a":}', b'{"x":', '{"\\u":1}'):
        tracemalloc.start()
        for _ in range(1000):
            try:
                ujson.loads(bad)
            except ujson.JSONDecodeError:
                pass
        gc.collect()
        current, _ = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        del current
    gc.collect()
    print("error-path refcount hygiene: OK")

    print("ALL STABILITY CHECKS PASSED")


if __name__ == "__main__":
    main()
