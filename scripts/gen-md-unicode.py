#!/usr/bin/env python3
"""Generate src/markdown_unicode.cyr, the Unicode data markdown reads (1.11.2).

Until 1.11.2 src/markdown.cyr called the stdlib's `unicode_category` and `unicode_fold`, so
the full bundle's `# Requires` block carried all seven lib/unicode/ files. A build keeps every
string literal of an included file, and before cyrius 6.7.21 one with CYRIUS_DCE=1 did too, so
every program that included lib/bayan.cyr carried ~300 KB of tables, whatever it called (issue
2026-10-31). markdown needs much less:

  - a class per code point, from the general category at markdown's three call sites:
      0  other
      1  Zs                      ("Unicode whitespace", with tab, LF, FF, CR)
      2  Pc Pd Ps Pe Pi Pf Po    (gc 11..17, the P categories)
      3  Sm Sc Sk So             (gc 18..21, the S categories)
  - full case folding (CaseFolding.txt status C + F: one code point to one, two or three),
    for link labels.

The source of truth is the stdlib's own Unicode data, as vendored in bayan's lib/:
lib/unicode/_categories_data.cyr (8 hex chars a range: start u24, gc u8; the ranges cover
every code point, so one ends where the next starts) and lib/unicode/_casefold_data.cyr's
fold table (26 hex chars a record: src u24, count u8, three u24 code points). Each table is
one literal `_UNICODE_<T>` with its record count in `_UNICODE_<T>_COUNT`; its `_PAGES` index
is the stdlib's search's and is not read here. That is the layout of cyrius 6.7.23; an older
pin's files (14 chars a range, in pieces) are refused by name. The tables answer exactly what
the stdlib's do, whose Unicode version the output names, and tests/md_unicode_parity.cyr
checks that for every code point.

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


def table(path, name, width):
    """The records of table `name`, `width` hex chars each, as one string and their count."""
    text = read(path)
    lit = re.search(r'^var %s = "([0-9a-f]*)";' % re.escape(name), text, re.M)
    cnt = re.search(r"^var %s_COUNT = (\d+);" % re.escape(name), text, re.M)
    if lit is None or cnt is None:
        sys.exit("%s: no table %s with a %s_COUNT: not the layout of cyrius 6.7.23" % (path, name, name))
    data, n = lit.group(1), int(cnt.group(1))
    assert len(data) == n * width, (path, name, len(data), n, width)
    return data, n


def unicode_version():
    """The version both data files name, which must be one."""
    found = {re.search(r"^# Unicode (\d+\.\d+\.\d+)", read(p), re.M).group(1) for p in (CAT_DATA, FOLD_DATA)}
    assert len(found) == 1, found
    return found.pop()


def md_class(gc):
    if gc == 22:
        return 1
    if 11 <= gc <= 17:
        return 2
    if 18 <= gc <= 21:
        return 3
    return 0


def class_runs():
    data, n = table(CAT_DATA, "_UNICODE_CAT", 8)
    cls = bytearray(MAX_CP + 1)
    starts = [int(data[i * 8:i * 8 + 6], 16) for i in range(n)]
    assert starts[0] == 0 and starts[-1] <= MAX_CP
    for i in range(n):
        start, gc = starts[i], int(data[i * 8 + 6:i * 8 + 8], 16)
        end = starts[i + 1] - 1 if i + 1 < n else MAX_CP
        assert start <= end and 0 <= gc <= 29, (start, end, gc)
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
    data, n = table(FOLD_DATA, "_UNICODE_FOLD", 26)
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
        "# GENERATED by scripts/gen-md-unicode.py from the stdlib's Unicode %s tables as vendored" % (
            unicode_version()),
        "# in lib/unicode/ (_categories_data.cyr, _casefold_data.cyr). Do not edit by hand; CI",
        "# regenerates it and requires no change, and tests/md_unicode_parity.cyr checks every code",
        "# point against lib/unicode. The record layouts are in the generator's docstring.",
        "#",
        "# Why bayan carries these and does not include lib/unicode: a build keeps every string literal",
        "# of an included file (one with CYRIUS_DCE=1 too, before cyrius 6.7.21), so the seven",
        "# lib/unicode files put ~300 KB of tables into every program that included bayan, whatever it",
        "# called (1.9.0 to 1.11.1). markdown needs a",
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
        "# One step over UTF-8 text: the code point at src[off] into cp_out (an i64 slot) and the bytes it",
        "# takes, 1..4; or U+FFFD and 0 - n, when the n bytes there (1..3) are not UTF-8. Strict as the",
        "# stdlib's unicode_decode_utf8 is (cyrius 6.7.23): no overlong form, no surrogate, nothing past",
        "# U+10FFFF, and a character cut short is one bad sequence with the bytes that could have begun it.",
        "# The sign says whether it was UTF-8: a real U+FFFD takes 3 bytes, and so can a bad sequence. Until",
        "# 1.11.7 an overlong form, a surrogate or a value past U+10FFFF decoded to its value, as in the stdlib.",
        "# tests/md_unicode_parity.cyr holds the two to each other.",
        "fn _mdu_utf8_step(src, off, src_len, cp_out): i64 {",
        "    store64(cp_out, 65533);",
        "    if (off >= src_len) { return 0 - 1; }",
        "    var p = src + off;",
        "    var left = src_len - off;",
        "    var b0 = load8(p);",
        "    if (b0 < 128) { store64(cp_out, b0); return 1; }",
        "    if (b0 < 194 || b0 > 244) { return 0 - 1; }         # a continuation byte, C0 / C1, past F4",
        "    if (left < 2) { return 0 - 1; }",
        "    var b1 = load8(p + 1);",
        "    if ((b1 & 192) != 128) { return 0 - 1; }",
        "    if (b0 < 224) {",
        "        store64(cp_out, ((b0 & 31) << 6) | (b1 & 63));",
        "        return 2;",
        "    }",
        "    if (b0 == 224 && b1 < 160) { return 0 - 1; }        # overlong",
        "    if (b0 == 237 && b1 >= 160) { return 0 - 1; }       # a surrogate",
        "    if (b0 == 240 && b1 < 144) { return 0 - 1; }        # overlong",
        "    if (b0 == 244 && b1 >= 144) { return 0 - 1; }       # past U+10FFFF",
        "    if (left < 3) { return 0 - 2; }",
        "    var b2 = load8(p + 2);",
        "    if ((b2 & 192) != 128) { return 0 - 2; }",
        "    if (b0 < 240) {",
        "        store64(cp_out, ((b0 & 15) << 12) | ((b1 & 63) << 6) | (b2 & 63));",
        "        return 3;",
        "    }",
        "    if (left < 4) { return 0 - 3; }",
        "    var b3 = load8(p + 3);",
        "    if ((b3 & 192) != 128) { return 0 - 3; }",
        "    store64(cp_out, ((b0 & 7) << 18) | ((b1 & 63) << 12) | ((b2 & 63) << 6) | (b3 & 63));",
        "    return 4;",
        "}",
        "",
        "# _mdu_utf8_step for a caller that reads a bad sequence as U+FFFD and steps over it: the bytes used.",
        "fn _mdu_decode_utf8(src, off, src_len, cp_out): i64 {",
        "    var n = _mdu_utf8_step(src, off, src_len, cp_out);",
        "    if (n < 0) { return 0 - n; }",
        "    return n;",
        "}",
        "",
    ]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("wrote %s (%d class runs, %d fold runs, %d multi-code-point folds, %d literal bytes)" % (
        out, len(cruns), len(fruns), len(multi), len(cls_lit) + len(run_lit) + len(multi_lit)))


if __name__ == "__main__":
    main()
