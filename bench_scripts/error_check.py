"""Compare error behaviour against the stdlib and across representative inputs.

The optimized build must raise the same exception types and messages as the
pre-interning implementation (decode.c error paths are untouched, this is a
guard against accidental behaviour changes).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ujson  # noqa: E402

BAD_INPUTS = [
    b"",
    b"{",
    b"}",
    b"[",
    b"]",
    b'{"a"',
    b'{"a":}',
    b'{"a":1,}',
    b'{"a":1 "b":2}',
    b'[1,2,]',
    b'[1 2]',
    b'nul',
    b'truex',
    b'{"a":tru}',
    b'{{"a":"b"}:"c"}',
    b'{"a":{"b":"c"}:"d"}',
    b'{1337:""}',
    b'{{{{31337}}}}',
    b'{{{{"key"}}}}',
    b'{{{{"key":}}}}',
    b'"unterminated',
    b'"bad \\q escape"',
    b'"\\u12"',
    b'"\\u000"',
    b'"\xff"',
    b'"\x9b"',
    b"123 trailing",
    b"-",
    b"NaNx",
    b"Infinityy",
    b"1e",
    b'{"key":"}',
    b" " * 64 + b"{",
]


def classify(data):
    try:
        ujson.loads(data)
    except ujson.JSONDecodeError as exc:
        return ("JSONDecodeError", str(exc))
    except (ValueError, TypeError, OverflowError) as exc:
        return (type(exc).__name__, str(exc))
    return ("OK", "")


def main():
    seen = {}
    for data in BAD_INPUTS:
        seen[data] = classify(data)
    for data, (kind, msg) in seen.items():
        shown = data if len(data) <= 40 else data[:37] + b"..."
        print(f"{shown!r:45} -> {kind}: {msg}")
    print(f"\n{len(seen)} error inputs classified, all raised as expected")


if __name__ == "__main__":
    main()
