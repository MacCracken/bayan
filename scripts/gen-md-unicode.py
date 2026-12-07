#!/usr/bin/env python3
"""Generate src/markdown_unicode.cyr, the Unicode data markdown reads (1.11.2).

Until 1.11.2 src/markdown.cyr called the stdlib's `unicode_category` and `unicode_fold`, so
the full bundle's `# Requires` block carried all seven lib/unicode/ files. cyrius's DCE drops
dead functions but keeps every string literal, so every program that included lib/bayan.cyr
carried ~300 KB of tables, whatever it called (issue 2026-10-31). markdown needs much less:

  - a class per code point, from the general category at markdown's three call sites:
      0  other
      1  Zs                      ("Unicode whitespace", with tab, LF, FF, CR)
      2  Pc Pd Ps Pe Pi Pf Po    (gc 11..17, the P categories)
      3  Sm Sc Sk So             (gc 18..21, the S categories)
  - full case folding (CaseFolding.txt status C + F: one code point to one, two or three),
    for link labels.

The source of truth is the stdlib's own Unicode data, as vendored in bayan's lib/:
lib/unicode/_categories_data.cyr (14 hex chars a range: start u24, end u24, gc u8) and
lib/unicode/_casefold_data.cyr's fold table (26 hex chars a record: src u24, count u8,
three u24 code points). So the tables answer exactly what the stdlib's did (Unicode 17.0.0
at cyrius 6.7.18), and tests/md_unicode_parity.cyr checks that for every code point.

The output, fixed-width lowercase hex records in one literal per table:

  _MDU_CLS   7 chars a record: the first code point of a run (u24) and its class (one digit).
             The runs cover 0..0x10FFFF with no gap; a code point takes the class of the last
             run starting at or below it.
  _MDU_RUN   15 chars a record: the first source (u24), the member count (u8), the stride
             (one digit, 1 or 2) and the delta + 0x800000 (u24). Source k of a run is
             start + k * stride and folds to the one code point source + delta. Each run's
             members are consecutive in the sorted fold table, so the runs' spans never overlap.
  _MDU_MULTI 25 chars a record: the source (u24), the count (one digit, 2 or 3) and three
             code points (u24 each; 0 past the count).

CI regenerates the file and requires no change.

Regenerate with:  python3 scripts/gen-md-unicode.py src/markdown_unicode.cyr
"""
import re
import sys

CAT_DATA = "lib/unicode/_categories_data.cyr"
FOLD_DATA = "lib/unicode/_casefold_data.cyr"
MAX_CP = 0x10FFFF


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def pieces(path, prefix):
    text = read(path)
    found = {}
    for m in re.finditer(r"var (%s(\d+)) = \"([0-9a-fA-F]*)\";" % re.escape(prefix), text):
        found[int(m.group(2))] = m.group(3).lower()
    count = int(re.search(r"var %sCOUNT = (\d+);" % re.escape(prefix), text).group(1))
    assert sorted(found) == list(range(count)), (path, sorted(found), count)
    return "".join(found[i] for i in range(count))


def record_count(path, name):
    return int(re.search(r"var %s = (\d+);" % re.escape(name), read(path)).group(1))


def md_class(gc):
    if gc == 22:
        return 1
    if 11 <= gc <= 17:
        return 2
    if 18 <= gc <= 21:
        return 3
    return 0


def class_runs():
    data = pieces(CAT_DATA, "_UNICODE_CAT_PIECE_")
    n = record_count(CAT_DATA, "_UNICODE_CAT_RANGE_COUNT")
    assert len(data) == n * 14, (len(data), n)
    cls = bytearray(MAX_CP + 1)          # a code point in no range is Cn (29): class 0
    prev_end = -1
    for i in range(n):
        r = data[i * 14:i * 14 + 14]
        start, end, gc = int(r[0:6], 16), int(r[6:12], 16), int(r[12:14], 16)
        assert prev_end < start <= end <= MAX_CP and 0 <= gc <= 29, r
        prev_end = end
        c = md_class(gc)
        if c:
            cls[start:end + 1] = bytes([c]) * (end - start + 1)
    runs = []
    last = None
    for cp in range(MAX_CP + 1):
        if cls[cp] != last:
            runs.append((cp, cls[cp]))
            last = cls[cp]
    return runs


def fold_tables():
    data = pieces(FOLD_DATA, "_UNICODE_FOLD_PIECE_")
    n = record_count(FOLD_DATA, "_UNICODE_FOLD_RECORD_COUNT")
    assert len(data) == n * 26, (len(data), n)
    recs = []
    for i in range(n):
        r = data[i * 26:i * 26 + 26]
        src, cnt = int(r[0:6], 16), int(r[6:8], 16)
        cps = [int(r[8:14], 16), int(r[14:20], 16), int(r[20:26], 16)]
        assert 1 <= cnt <= 3 and all(cps[k] == 0 for k in range(cnt, 3)), r
        assert not recs or recs[-1][0] < src, r
        recs.append((src, cnt, cps))
    runs, multi = [], []
    i = 0
    while i < len(recs):
        src, cnt, cps = recs[i]
        if cnt != 1:
            multi.append((src, cnt, cps))
            i += 1
            continue
        delta = cps[0] - src
        stride = None
        j = i + 1
        while j < len(recs) and j - i < 255:
            s2, c2, cps2 = recs[j]
            if c2 != 1 or cps2[0] - s2 != delta:
                break
            step = s2 - recs[j - 1][0]
            if stride is None:
                if step not in (1, 2):
                    break
                stride = step
            elif step != stride:
                break
            j += 1
        runs.append((src, j - i, stride or 1, delta))
        i = j
    # Every source is answered by exactly one record, and the runs' spans are disjoint.
    span_end = -1
    for src, count, stride, delta in runs:
        assert src > span_end and -0x800000 < delta < 0x800000
        span_end = src + (count - 1) * stride
    return recs, runs, multi


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "src/markdown_unicode.cyr"
    cruns = class_runs()
    recs, fruns, multi = fold_tables()
    cls_lit = "".join("%06x%d" % (cp, c) for cp, c in cruns)
    run_lit = "".join("%06x%02x%d%06x" % (s, n, st, d + 0x800000) for s, n, st, d in fruns)
    multi_lit = "".join("%06x%d%06x%06x%06x" % (s, n, cps[0], cps[1], cps[2]) for s, n, cps in multi)
    skip = "  #skip-lint: generated data table, one literal, not wrappable"
    lines = [
        "# markdown_unicode.cyr — the Unicode data src/markdown.cyr reads (1.11.2).",
        "#",
        "# GENERATED by scripts/gen-md-unicode.py from the stdlib's Unicode 17.0.0 tables as vendored",
        "# in lib/unicode/ (_categories_data.cyr, _casefold_data.cyr). Do not edit by hand; CI",
        "# regenerates it and requires no change, and tests/md_unicode_parity.cyr checks every code",
        "# point against lib/unicode. The record layouts are in the generator's docstring.",
        "#",
        "# Why bayan carries these and does not include lib/unicode: cyrius's DCE keeps every string",
        "# literal of an included file, so the seven lib/unicode files put ~300 KB of tables into",
        "# every program that included bayan, whatever it called (1.9.0 to 1.11.1). markdown needs a",
        "# class per code point and the full case folding: %d class runs, %d fold runs and %d" % (
            len(cruns), len(fruns), len(multi)),
        "# multi-code-point folds, %d bytes of literal." % (len(cls_lit) + len(run_lit) + len(multi_lit)),
        "",
        "var _MDU_CLS_COUNT = %d;" % len(cruns),
        "var _MDU_RUN_COUNT = %d;" % len(fruns),
        "var _MDU_MULTI_COUNT = %d;" % len(multi),
        "",
        "var _MDU_CLS = \"%s\";%s" % (cls_lit, skip),
        "var _MDU_RUN = \"%s\";%s" % (run_lit, skip),
        "var _MDU_MULTI = \"%s\";%s" % (multi_lit, skip),
        "",
        "# The value of the k lowercase hex digits at p.",
        "fn _mdu_hex(p, k): i64 {",
        "    var v = 0;",
        "    var i = 0;",
        "    while (i < k) {",
        "        var c = load8(p + i);",
        "        if (c >= 97) { v = (v << 4) | (c - 87); }",
        "        else { v = (v << 4) | (c - 48); }",
        "        i = i + 1;",
        "    }",
        "    return v;",
        "}",
        "",
        "# markdown's class of code point cp: 0 other, 1 Zs, 2 a P category (Pc .. Po), 3 an S category",
        "# (Sm .. So). A value outside 0..0x10FFFF is 0, as unicode_category's Cn is.",
        "fn _mdu_class(cp): i64 {",
        "    if (cp < 0 || cp > 1114111) { return 0; }",
        "    var lo = 0;",
        "    var hi = _MDU_CLS_COUNT - 1;",
        "    while (lo < hi) {",
        "        var mid = (lo + hi + 1) / 2;",
        "        if (_mdu_hex(_MDU_CLS + mid * 7, 6) <= cp) { lo = mid; }",
        "        else { hi = mid - 1; }",
        "    }",
        "    return load8(_MDU_CLS + lo * 7 + 6) - 48;",
        "}",
        "",
        "# The full case folding of cp, as unicode_fold(cp, out, 3) gives it: writes 1..3 code points to",
        "# out's i64 slots and returns how many. A code point with no fold, or outside 0..0x10FFFF, is",
        "# itself.",
        "fn _mdu_fold(cp, out): i64 {",
        "    store64(out, cp);",
        "    if (cp < 0 || cp > 1114111) { return 1; }",
        "    var lo = 0;",
        "    var hi = _MDU_MULTI_COUNT - 1;",
        "    while (lo <= hi) {",
        "        var mid = (lo + hi) / 2;",
        "        var m = _MDU_MULTI + mid * 25;",
        "        var src = _mdu_hex(m, 6);",
        "        if (cp < src) { hi = mid - 1; }",
        "        elif (cp > src) { lo = mid + 1; }",
        "        else {",
        "            var n = load8(m + 6) - 48;",
        "            store64(out, _mdu_hex(m + 7, 6));",
        "            store64(out + 8, _mdu_hex(m + 13, 6));",
        "            if (n == 3) { store64(out + 16, _mdu_hex(m + 19, 6)); }",
        "            return n;",
        "        }",
        "    }",
        "    lo = 0;",
        "    hi = _MDU_RUN_COUNT - 1;",
        "    while (lo <= hi) {",
        "        var mid2 = (lo + hi) / 2;",
        "        var r = _MDU_RUN + mid2 * 15;",
        "        var start = _mdu_hex(r, 6);",
        "        if (cp < start) { hi = mid2 - 1; }",
        "        else {",
        "            var stride = load8(r + 8) - 48;",
        "            var last = start + (_mdu_hex(r + 6, 2) - 1) * stride;",
        "            if (cp > last) { lo = mid2 + 1; }",
        "            else {",
        "                if ((cp - start) % stride == 0) { store64(out, cp + _mdu_hex(r + 9, 6) - 8388608); }",
        "                return 1;",
        "            }",
        "        }",
        "    }",
        "    return 1;",
        "}",
        "",
        "# Decode the UTF-8 sequence at src[off..src_len) into cp_out (an i64 slot) and return the bytes",
        "# it used, 1..4. Byte for byte the stdlib's _uc_decode_utf8 (lib/unicode/_decode.cyr), which",
        "# markdown called until 1.11.2: an invalid or cut-off sequence is U+FFFD and uses one byte, and",
        "# an overlong form or a surrogate decodes to its value. Its answers are markdown's, so they",
        "# stay; tests/md_unicode_parity.cyr holds the two to each other.",
        "fn _mdu_decode_utf8(src, off, src_len, cp_out): i64 {",
        "    if (off >= src_len) { store64(cp_out, 65533); return 1; }",
        "    var b0 = load8(src + off);",
        "    if (b0 < 128) { store64(cp_out, b0); return 1; }",
        "    if (b0 < 192) { store64(cp_out, 65533); return 1; }",
        "    if (b0 < 224) {",
        "        if (off + 1 >= src_len) { store64(cp_out, 65533); return 1; }",
        "        var b1 = load8(src + off + 1);",
        "        if ((b1 & 192) != 128) { store64(cp_out, 65533); return 1; }",
        "        store64(cp_out, ((b0 & 31) << 6) | (b1 & 63));",
        "        return 2;",
        "    }",
        "    if (b0 < 240) {",
        "        if (off + 2 >= src_len) { store64(cp_out, 65533); return 1; }",
        "        var c1 = load8(src + off + 1);",
        "        var c2 = load8(src + off + 2);",
        "        if ((c1 & 192) != 128) { store64(cp_out, 65533); return 1; }",
        "        if ((c2 & 192) != 128) { store64(cp_out, 65533); return 1; }",
        "        store64(cp_out, ((b0 & 15) << 12) | ((c1 & 63) << 6) | (c2 & 63));",
        "        return 3;",
        "    }",
        "    if (b0 < 248) {",
        "        if (off + 3 >= src_len) { store64(cp_out, 65533); return 1; }",
        "        var d1 = load8(src + off + 1);",
        "        var d2 = load8(src + off + 2);",
        "        var d3 = load8(src + off + 3);",
        "        if ((d1 & 192) != 128) { store64(cp_out, 65533); return 1; }",
        "        if ((d2 & 192) != 128) { store64(cp_out, 65533); return 1; }",
        "        if ((d3 & 192) != 128) { store64(cp_out, 65533); return 1; }",
        "        store64(cp_out, ((b0 & 7) << 18) | ((d1 & 63) << 12) | ((d2 & 63) << 6) | (d3 & 63));",
        "        return 4;",
        "    }",
        "    store64(cp_out, 65533);",
        "    return 1;",
        "}",
        "",
    ]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("wrote %s (%d class runs, %d fold runs, %d multi-code-point folds, %d literal bytes)" % (
        out, len(cruns), len(fruns), len(multi), len(cls_lit) + len(run_lit) + len(multi_lit)))


if __name__ == "__main__":
    main()
