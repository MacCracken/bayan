# A number past f64's range (`1e400`) refuses the whole JSON document, inside a member a serde reader skips as well

> **RESOLVED — bayan 1.11.3 (2026-12-10).** The opt-in asked for: `JSON_OPT_KEEP_OUT_OF_RANGE`,
> through `bayan_json_v_parse_opts(_a)` and `bayan_json_stream_parse_opts`. Under it a number past
> the largest double is `JTAG_FLOAT` ±∞ with its span, and the stream passes ±∞'s bits to
> `on_float`. The default still refuses, and the grammar, the duplicate rule, `-0` and the u64
> reading are the same under it. `bayan_json_v_build` writes such a node as `null`; the option's note
> says so. The repro has the option in its `OPTS` and exits 0. See CHANGELOG [1.11.3] and
> [ADR 0015](../../../adr/0015-json-numbers-and-strings-read-as-serde-json-reads-them.md).

**Status:** ✅ **RESOLVED** in bayan 1.11.3 (2026-12-10). Was 🟡 **OPEN**. Verified 2026-12-09 against bayan 1.11.2 (`02a72c5`, the tag), its `dist/bayan-json.cyr`
built with cyrius 6.7.18. The repro exits 1. This is a request, not a defect: the refusal is right as the default and
should stay.
**Placement:** unpinned.
**Discovered:** 2026-12-09, by bhava's Rust → Cyrius port (M0 part 3c), while reading its JSON rows
(`bhava/docs/adr/011-json-byte-compatible-with-2x.md`, Decision 5) against 1.11.2 ahead of its pin move. bhava pins
cyrius 6.7.18, which folds bayan 1.11.1.
**Reporter:** bhava 3.0 port (`bhava/docs/development/bhava-port-plan.md` §10).
**Severity:** Low. serde_json writes a non-finite float as `null` (serde_json 1.0.154, `src/ser.rs:169–174`), so only
a document written by hand or by another program holds such a number.
**Affects:** bayan 1.11.2, the tree and stream parsers (`bayan_json_v_parse_*`, `bayan_json_stream_parse*`).

## Summary

Since 1.11.2 (ADR 0015), a number whose magnitude rounds past the largest double refuses the document, "number out of
range", wherever it stands: `1e400`, `-1e400`, `1.5e309`, a 401-digit integer. serde_json refuses such a number only
where it reads it. A serde-derived struct skips a member it does not know through `deserialize_ignored_any`
(serde_json 1.0.154, `src/de.rs:1910`). Its `ignore_value` hands a number to `ignore_integer`, `ignore_decimal` and
`ignore_exponent` (`:1135–1138`, `:1217–1283`), which check the number's grammar digit by digit and never compute its
value. So `{"a":1,"extra":1e400}` reads into a struct whose one field is `a`, and bayan refuses it, with every 1.11.2
option on.

This is one more case of a family: what bayan refuses inside a member a serde reader skips. The archived 2026-11-09
issue lists the other three (a repeated key, nesting past 128, a lone surrogate escape), and 1.11.2 answers the first
two with options. This case is new in 1.11.2: 1.11.1 read the first three documents below, the member as ±∞. The
archived 2026-11-12 issue, which asked to refuse such a number "or keep the value and record the overflow (a flag on
the node)", and ADR 0015 weigh the number where a reader takes it; neither mentions a member the reader skips.

bhava 2.1.0's structs ignore unknown fields: none declares `deny_unknown_fields`
(`bhava/docs/adr/011-json-byte-compatible-with-2x.md`, Context). 3.0's readers read what serde's derive reads (ADR 011
Decision 3), and Decision 5 has them skip such a member as serde_json does, which 1.11.1 allows. At 1.11.2 the same
document is refused.

| Document | serde_json 1.0.154, into `struct { a: i64 }` (by its source) | bayan 1.11.1 | bayan 1.11.2 |
|---|---|---|---|
| `{"a":1,"extra":1e400}` | skips `extra`, reads `a` | parsed, `extra` +∞ | refused at 15 |
| `{"a":1,"extra":[-1e400]}` | skips `extra` | parsed | refused at 16 |
| `{"a":1,"extra":{"x":1.5e309}}` | skips `extra` | parsed | refused at 20 |
| `{"a":1,"extra":` 10⁴⁰⁰, 401 digits `}` | skips `extra` | refused, "integer is out of range for i64" | refused at 15 |

- **1.11.2's column** holds for the tree with the defaults, for the tree under `JSON_OPT_KEEP_DUPLICATES` and a
  `max_depth` of 4,096, and for the stream under the same options with a handler that binds no event. The flat parser
  returns both pairs of each document (`extra` as its text). `1e-400`, `18446744073709551616` and
  `1.7976931348623157e308` in the same member parse in each. The answers are the same on aarch64 (qemu).
- **1.11.1's column** is cyrius 6.7.18's `lib/bayan.cyr` through `bayan_json_v_parse_ctx`. bhava's probe P4 pins its
  ±∞ for `1e400` and `-1e400` read alone (P4-01.10–.11, `bhava/docs/development/port-parity.md` §14.11).

## Where

`src/json.cyr`, 1.11.2:
- **the refusal:** `_jp_read_number`, `:1987–1990` (`yaml == 0 && _jp_f64_finite(fbits) == 0`). The tree (`:2004`)
  and the stream (`_js_parse_number`, `:2720`) both call it;
- **the options:** `JSON_OPT_KEEP_DUPLICATES` (`:1435`) is the one public bit. `bayan_json_v_parse_opts_a` (`:2302`)
  and `bayan_json_stream_parse_opts` (`:2896`) mask a caller's flags to it. The private `_JP_OPT_YAML_NUMBERS`
  (`:1438`) skips the same test, so yaml keeps ±∞.

## Reproduction

`repros/2026-12-09-json-number-past-f64-range-refuses-a-member-serde-skips.cyr`, from the bayan root, against the
release's `dist/bayan-json.cyr`:

```sh
cyrius build docs/development/issues/archived/repros/2026-12-09-json-number-past-f64-range-refuses-a-member-serde-skips.cyr \
  build/json-number-skip
./build/json-number-skip; echo "exit=$?"
```

Actual (cyrius 6.7.18, bayan 1.11.2), the first document and the first control:

```text
{"a":1,"extra":1e400}
  tree, defaults: refused, number out of range at 15
  tree, options:  refused, number out of range at 15
  stream, options: refused, number out of range at 15
  flat:            2 pairs
...
controls, in the same member:
{"a":1,"extra":1e-400}
  tree, defaults: parsed
  tree, options:  parsed, a = 1
  stream, options: parsed
  flat:            2 pairs
...
exit=1
```

The other three documents are refused the same way, at 16, 20 and 15. The repro exits 0 once an option, added to its
`OPTS`, lets the first document parse with `a` read as 1.

## Proposed fix

An opt-in, as `JSON_OPT_KEEP_DUPLICATES` is for a repeated key. The default stays the refusal.
- **A flag** (say `JSON_OPT_KEEP_OUT_OF_RANGE`), through `bayan_json_v_parse_opts(_a)` and
  `bayan_json_stream_parse_opts`. Under it, a number past the largest double is `JTAG_FLOAT` ±∞ with its span
  (`bayan_json_v_num_pos` / `_len`), and the stream passes ±∞'s bits to `on_float`.
- **No second mark.** JSON cannot spell an infinity, so a non-finite number from a parse is an overflowed token, and
  its span says where it stands. A reader that takes the field refuses it ("number out of range" at its
  `bayan_json_v_num_pos`), as serde does. A reader that skips the member never looks at it.
- **Small.** One more condition at `:1987`, and the two entry points' mask. The yaml bit cannot serve, since it also
  keeps 1.11.1's integer and `-0` answers.
- **Not what ADR 0015 declined.** Its skip parse needed the caller's field list inside the parser. This needs one bit
  and leaves the fields to the caller, as the duplicate-key option does. Nor is it 1.11.1's answer kept as a second
  default: the default refuses, and the option makes an overflow the caller's to judge, as the duplicate-key option
  does for a repeated key.
- **Writing back.** `bayan_json_v_build` writes such a node as `null`, as it writes any non-finite float
  (`bayan_f64_to_json`). The option's note should say so.

## Consumer-side workaround

- **Accept the refusal** as a documented divergence. bhava's ADR 011 (Consequences) records that its move to 1.11.2
  adds one.
- **Rewrite the text first.** A pre-pass finds each number token outside strings, parses it, and overwrites one past
  the largest double with a zero of the same length (`1e400` → `0e400`; a 401-digit integer → `0e` and 399 digits), so
  no offset moves. It keeps the offsets it rewrote, and the reader refuses "number out of range" when a field it reads
  has one of them as its span. Measured on 1.11.2: `0e400`, `[-0e400]`, `{"x":0.0e309}` and the 401-byte `0e…` parse
  in the same member, and `0e400` reads as +0 with its span (offset 15, length 5). It costs a second parse of every
  number in the document.
