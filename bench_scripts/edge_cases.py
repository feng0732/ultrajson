import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ujson

# 1. bytes and bytearray inputs
for factory in (lambda s: s.encode("utf-8"), lambda s: bytearray(s.encode("utf-8"))):
    doc = factory('[{"a":1,"b":2},{"a":3,"b":4}]')
    r = ujson.loads(doc)
    assert r == [{"a": 1, "b": 2}, {"a": 3, "b": 4}]
    assert list(r[0]) == ["a", "b"]
    assert [id(k) for k in r[0]] == [id(k) for k in r[1]]
print("bytes/bytearray: OK")

# 2. unicode escape key and literal key share identity
r = ujson.loads('[{"\\u0061":1},{"a":2}]')
assert r[0] == {"a": 1} and r[1] == {"a": 2}
assert next(iter(r[0])) is next(iter(r[1])), "escaped/literal keys not shared"
print("unicode-escape key identity: OK")

# 3. surrogate keys (surrogatepass)
r = ujson.loads('["\\ud800"]')
assert r == ["\ud800"]
r2 = ujson.loads('{"\\ud800": 1, "\\ud800": 2}')
assert r2 == {"\ud800": 2}
print("surrogate keys: OK")

# 4. nested objects share keys at all levels
r = ujson.loads(
    '{"outer": {"inner": {"deep": 1}}, '
    '"sibling": {"inner": {"deep": 2}}}'
)
assert next(iter(r["outer"]["inner"])) is next(iter(r["sibling"]["inner"]))
print("nested key sharing: OK")

# 5. non-string key still produces JSONDecodeError
for bad in (b'{{"a":"b"}:"c"}', '{"a":{"b":"c"}:"d"}'):
    try:
        ujson.loads(bad)
        raise AssertionError("expected JSONDecodeError for %r" % bad)
    except ujson.JSONDecodeError:
        pass
print("unhashable key error path: OK")

# 6. string values are NOT interned (only object keys are)
r = ujson.loads('["hello", "hello", {"k": "hello"}]')
assert r[0] == r[1] == "hello"
assert r[0] is not r[1], "string values must not be force-shared"
print("string values untouched: OK")

# 7. non-ascii keys
r = ujson.loads('[{"é":1,"中文":2},{"é":3,"中文":4}]')
assert r[0] == {"é": 1, "中文": 2}
assert r[1] == {"é": 3, "中文": 4}
assert [id(k) for k in r[0]] == [id(k) for k in r[1]]
print("non-ascii keys: OK")

# 8. empty object / empty array / scalars unaffected
assert ujson.loads("{}") == {}
assert ujson.loads("[]") == []
assert ujson.loads('{"a":{}}') == {"a": {}}
print("empty containers: OK")

# 9. many distinct keys still work and stay equal
keys = ["key_%d" % i for i in range(500)]
doc = "{" + ",".join('"%s":%d' % (k, i) for i, k in enumerate(keys)) + "}"
r = ujson.loads(doc)
assert list(r.keys()) == keys
assert r == {k: i for i, k in enumerate(keys)}
print("many distinct keys: OK")

print("ALL EDGE CASES PASSED")
