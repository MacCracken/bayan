#!/usr/bin/env python3
"""Ask Python's tomllib what bayan_toml_v_build wrote (1.11.12).

This script makes random trees and spells each as a JSON or a TOML document. tests/toml_build_oracle.cyr reads
the documents and writes each one's tree as TOML. tomllib then has to read that text as the tree that the script
began with: the types, the bits of every float, the signs of zero and NaN, the dates, the order of every list, and
in each table the order of its values and the order of its tables. So two readers and one writer that are not
bayan's stand around it.

The TOML documents are spelled by a small writer of this script's own, with hexadecimal integers, quoted names and
comments in lists, so bayan reads more than its own style.

usage: toml-build-oracle.py <built tests/toml_build_oracle.cyr> [documents] [seed]
"""
import datetime
import json
import math
import random
import struct
import subprocess
import sys
import tomllib

NAMES = ["a", "b", "c", "d-1", "x_y", "", "a.b", "é", '"q"', "sp ace", "\t", "\x7f", "entries", "日本",
         "---", "=", "#", "\0", "\ufeff", "\u2028", "1979-05-27", "1_000", "inf", "true"]
WORDS = ["", "x", 'a"b', "c\\d", "\n", "\r\n", "\x00\x01", "\x7f", "é日本😀", "[[a]]", "---", "# no", "  lead",
         "inf", "1979-05-27", "\ufeff", "\u2028", "'''", '"""', "long " * 9]
INTS = [0, 1, -1, 2**63 - 1, -2**63]
FLOATS = [0.0, -0.0, 1.0, 1e21, 1e22, 0.1, 1e16, 1e15, 123456.5, 5e-324, 1e-7, 1e-5, 1.7976931348623157e308]
DATES = [
    datetime.date(1979, 5, 27),
    datetime.date(1, 1, 1),
    datetime.time(7, 32, 0, 500000),
    datetime.datetime(1979, 5, 27, 7, 32),
    datetime.datetime(1979, 5, 27, 7, 32, tzinfo=datetime.timezone.utc),
    datetime.datetime(1979, 5, 27, 7, 32, 1, 999999, tzinfo=datetime.timezone(datetime.timedelta(hours=-7))),
]


class Trees:
    """Random trees, and the script's own spelling of one as TOML."""

    def __init__(self, seed):
        self.r = random.Random(seed)

    def scalar(self, for_json):
        r = self.r
        kind = r.randrange(8)
        if kind == 0:
            return r.choice(INTS + [r.randrange(-10**6, 10**6)])
        if kind == 1:
            if r.random() < 0.5:
                return struct.unpack("<d", struct.pack("<Q", r.getrandbits(64)))[0]
            return r.choice(FLOATS)
        if kind == 2:
            return r.random() < 0.5
        if kind == 3 and not for_json:
            return r.choice(DATES)
        return "".join(r.choice(WORDS) for _ in range(r.randrange(3)))

    def value(self, depth, for_json):
        r = self.r
        k = r.random()
        if depth >= 6 or k < 0.55:
            return self.scalar(for_json)
        if k < 0.75:
            return self.table(depth + 1, for_json)
        if k < 0.9:
            return [self.table(depth + 1, for_json) for _ in range(r.randrange(4))]
        return [self.value(depth + 1, for_json) for _ in range(r.randrange(4))]

    def table(self, depth, for_json):
        r = self.r
        return {r.choice(NAMES): self.value(depth, for_json) for _ in range(r.randrange(5))}

    def name(self, k):
        bare = k != "" and all(c.isascii() and (c.isalnum() or c in "-_") for c in k)
        return k if bare and self.r.random() < 0.7 else quoted(k)

    def toml(self, v, in_table):
        """v on one line, but that a comment may end a list. An inline table takes no line end in TOML 1.0."""
        r = self.r
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, int):
            return r.choice([str(v), "+" + str(v), hex(v)]) if v >= 0 else str(v)
        if isinstance(v, float):
            if math.isnan(v):
                return "-nan" if math.copysign(1, v) < 0 else "nan"
            if math.isinf(v):
                return "-inf" if v < 0 else "+inf"
            return repr(v)
        if isinstance(v, str):
            return quoted(v)
        if isinstance(v, datetime.datetime):
            return v.isoformat(sep=r.choice("T "))
        if isinstance(v, (datetime.date, datetime.time)):
            return v.isoformat()
        if isinstance(v, list):
            tail = "" if in_table else r.choice(["", " # a comment\n"])
            return "[" + ", ".join(self.toml(x, in_table) for x in v) + tail + "]"
        return "{" + ", ".join(self.name(k) + " = " + self.toml(x, True) for k, x in v.items()) + "}"


def quoted(s):
    out = ""
    for ch in s:
        c = ord(ch)
        if ch in '"\\':
            out += "\\" + ch
        elif c < 32 or c == 127:
            out += "\\u%04x" % c
        else:
            out += ch
    return '"' + out + '"'


def finite(v):
    """JSON has no word for an infinity or a NaN."""
    if isinstance(v, float):
        return math.isfinite(v)
    if isinstance(v, dict):
        return all(finite(x) for x in v.values())
    if isinstance(v, list):
        return all(finite(x) for x in v)
    return True


def same(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float):
        if math.isnan(a) or math.isnan(b):
            return math.isnan(a) and math.isnan(b) and math.copysign(1, a) == math.copysign(1, b)
        return struct.pack("<d", a) == struct.pack("<d", b)
    if isinstance(a, (datetime.datetime, datetime.time)):
        return a == b and a.tzinfo == b.tzinfo
    return a == b


def is_below(v):
    """A table, or a list of tables with at least one: what a header opens."""
    return isinstance(v, dict) or (isinstance(v, list) and v != [] and all(isinstance(x, dict) for x in v))


def order(v, on_line=False):
    """The names of every table: its values in their order, then its tables in theirs. On a value's line a table
    is an inline table, whose names keep one order."""
    if isinstance(v, dict):
        if on_line:
            return [(k, order(x, True)) for k, x in v.items()]
        return ([(k, order(x, True)) for k, x in v.items() if not is_below(x)],
                [(k, order(x)) for k, x in v.items() if is_below(x)])
    if isinstance(v, list):
        return [order(x, on_line) for x in v]
    return None


def main():
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    trees = Trees(seed)
    docs = []
    while len(docs) < count:
        if trees.r.random() < 0.5:
            t = trees.table(0, True)
            if finite(t):
                docs.append((b"j", json.dumps(t, ensure_ascii=trees.r.random() < 0.5).encode(), t))
        else:
            t = trees.table(0, False)
            text = "".join(trees.name(k) + " = " + trees.toml(v, False) + "\n" for k, v in t.items())
            docs.append((b"t", text.encode(), t))

    run = subprocess.run([sys.argv[1]], input=b"".join(k + struct.pack("<I", len(d)) + d for k, d, _ in docs),
                         stdout=subprocess.PIPE, check=False)
    if run.returncode != 0:
        print(f"toml build oracle: {sys.argv[1]} exited {run.returncode}")
        return 1
    bad = 0
    at = 0
    for _, doc, tree in docs:
        n, m = struct.unpack_from("<II", run.stdout, at)
        at += 8
        if n == 0xFFFFFFFF:
            why, wrote = "refused: " + run.stdout[at:at + m].decode(), b""
            at += m
        else:
            why, wrote = "", run.stdout[at:at + n]
            at += n
            try:
                got = tomllib.loads(wrote.decode())
                if not same(tree, got):
                    why = "another tree"
                elif order(tree) != order(got):
                    why = "another order"
            except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
                why = f"tomllib refuses it: {e}"
        if why:
            bad += 1
            if bad <= 10:
                print(f"{why}\n  document {doc!r}\n  written  {wrote!r}")
    if at != len(run.stdout):
        print(f"toml build oracle: {len(run.stdout) - at} bytes more than the documents have")
        bad += 1
    print(f"toml build oracle: {len(docs)} documents, seed {seed}, Python {sys.version.split()[0]}; {bad} wrong")
    return bad != 0


if __name__ == "__main__":
    sys.exit(main())
