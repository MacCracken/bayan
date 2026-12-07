# A tree's number node keeps only its f64, so a reader can't round the document's decimal any other way

> **RESOLVED — bayan 1.11.2 (2026-12-07).** The span landed: a number cell the JSON parser
> makes keeps its token's offset (low 32 bits) and length (high 32) in its reserved word, read by
> `bayan_json_v_num_pos` / `_len`; a cell built by hand, or past 4 GiB, keeps none (-1 / 0). No f32
> accessor: it waits on cyrius's f32 parse (cyrius `2026-11-12-no-f32-decimal-parse`). The repro
> compares raw node words from two parses in which each number starts at offset 1, so they are
> identical and it still exits 1; `tests/json_serde.tcyr` reads pravash's two decimals apart through
> the accessors. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN** (feature request). Verified 2026-11-12 against bayan 1.11.1, as bundled in the cyrius 6.7.18
stdlib. The repro exits 1.
**Placement:** unpinned.
**Discovered:** 2026-11-12, by pravash's Rust → Cyrius port (M7 part a), reading serde's f32 fields
(`SphKernelParams`, `GridKernelParams`, `ShallowKernelParams`) as serde_json 1.0.154 reads them.
**Reporter:** pravash 2.0.0 port (conversion ledger L15; `pravash/docs/development/pravash-port-plan.md` §8). The
companion request at cyrius: `cyrius:docs/development/issues/2026-11-12-no-f32-decimal-parse.md`.
**Severity:** Low. It decides only decimals within half an f64 ulp of an f32 midpoint (or a reader that wants a
decimal type, or the digits themselves).
**Affects:** bayan 1.11.1, the tree parser's number path (`_jp_parse_number_a` stores `_jp_atof`'s f64 at +8 and
leaves the word at +16 zero).

## Summary

serde_json (`float_roundtrip`) reads an f32 field by rounding the document's decimal to f32 **once**. A bayan tree
holds the f64 nearest the decimal, and the f32 nearest that f64 is the same answer except when the f64 is exactly an
f32 midpoint. Then the decimal's side of the midpoint decides, and the node no longer says what it was:
`[1.0000000596046448]` and `[1.0000000596046447]` both store 1 + 2^-24, where serde_json reads `0x3F800001` and
`0x3F800000`. The same holds for a reader that wants exact decimals (money, a `Decimal` type) or wants to re-emit the
author's digits.

## Reproduction

[`repros/2026-11-12-json-tree-number-keeps-no-source-text.cyr`](repros/2026-11-12-json-tree-number-keeps-no-source-text.cyr):

```sh
cyrius build docs/development/issues/repros/2026-11-12-json-tree-number-keeps-no-source-text.cyr /tmp/r && /tmp/r; echo "exit=$?"
# the two float nodes are identical (tag, f64 bits, spare word): the decimals' text is gone
# exit=1
```

## Ask

Keep each number node's **source span**: the offset and length of its text in the parsed buffer (the word at +16 is
free on a number node; two 32-bit halves would hold both for a buffer under 4 GB). Add an accessor
`bayan_json_v_num_span(v)` returning (pointer, length) into the caller's buffer while it lives. An f32 accessor that
rounds the span once (`bayan_json_v_float32`, over cyrius's f32 parse once that exists) would serve pravash directly.

## Consumer-side workaround

pravash's `src/json.cyr` (ledger L15) recovers the text itself, only when a field's f64 is an f32 midpoint. It counts
the node's position among the tree's numbers in pre-order (objects and arrays keep document order), then scans the
buffer for that number token, skipping strings with their escapes. A 7-field document reads in 5.9 µs, and in 7.4 µs
when one field is a midpoint, against serde_json's 231 ns and 261 ns (pinned, one core). A span on the node would
replace the walk and the scan.

## Also needed: bodh (2026-12-02, bayan 1.11.1)

bodh's port reads three f32 fields as serde_json does with `float_roundtrip`: the decimal rounded once to binary32
(bodh ADR 0004, ledger L3b). Like pravash, it finds the f32 from the tree's f64. Where that f64 is exactly an f32
midpoint, the decimal's own digits decide. bodh keeps the rewritten document in its document state and finds a number
by its pre-order position (`_bdh_json_num_text`), which costs a walk of the tree and a scan of the text on every
midpoint read: 2.7 µs for `16777217.0000000000000000000001`, against 0.52 µs for `0.7`. 562 of bodh's golden f32
documents take that step. A number node that keeps its span would make it a direct read. A correctly rounded f32
parse in the stdlib would remove it (cyrius `2026-11-12-no-f32-decimal-parse`).
