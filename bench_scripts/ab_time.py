"""A/B timing harness: runs time_bench scenarios and prints compact one-liners."""
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from time_bench import build_doc, time_it  # noqa: E402
import ujson  # noqa: E402


def main():
    big = build_doc(300_000)
    small = '{"id":1,"name":"x","email":"e","city":"c","country":"co",' \
            '"score":1.5,"active":true,"role":"r","created_at":"t","tenant_id":9}'
    ints = "[" + ",".join(str(i) for i in range(10_000)) + "]"

    t_big = time_it(lambda: ujson.loads(big), repeats=5)
    t_small = time_it(lambda: [ujson.loads(small) for _ in range(20_000)], repeats=5)
    t_ints = time_it(lambda: [ujson.loads(ints) for _ in range(200)], repeats=5)
    print(f"big={t_big:.1f} small={t_small:.1f} ints={t_ints:.1f}")


if __name__ == "__main__":
    main()
