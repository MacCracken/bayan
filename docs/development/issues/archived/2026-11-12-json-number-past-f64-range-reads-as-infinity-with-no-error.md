# A JSON number past f64's range (`1e400`) reads as ±∞ with no error

> **RESOLVED — bayan 1.11.2 (2026-12-07).** Refused, "number out of
> range" at its offset, as serde_json refuses it; `-1e400` too, and a 401-digit integer. Underflow
> (`1e-400`) still reads as a zero of its sign. See CHANGELOG [1.11.2] and
> [ADR 0015](../../../adr/0015-json-numbers-and-strings-read-as-serde-json-reads-them.md).

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**. Verified 2026-11-12 against bayan 1.11.1, as bundled in the cyrius 6.7.18 stdlib.
**Placement:** unpinned.
**Discovered:** 2026-11-12, by bijli's Rust → Cyrius port (M1 part 4; `bijli/scripts/probes/p16_json.cyr`), while
replaying serde_json 1.0.154's readings of its documents.
**Severity:** Low. JSON can't spell an infinity, so a reader can test the node for one, but nothing tells it to.
**Affects:** bayan 1.11.1, the tree parser's number path (`_jp_parse_number_a` → `_jp_atof` → `f64_parse_n`, which
saturates the exponent and returns ±∞).

## Summary

`bayan_json_v_parse_buf_a` reads `1e400` as a `JTAG_FLOAT` holding +∞ (`-1e400`: −∞), and the parse succeeds.
serde_json refuses it (`number out of range`), as do readers that keep f64 semantics strictly; Python's `json` gives
`inf`. RFC 8259 §9 lets an implementation limit the range of numbers, so either policy is allowed, but the tree
gives the caller no sign that a number overflowed, and a consumer that serializes the value back writes `null`.

## Proposed fix

Either refuse it with a named error (`number out of range` and its offset), as serde_json does, or keep the value
and record the overflow (a flag on the node), so a strict reader can refuse it without re-scanning the text.

## Consumer-side workaround

bijli's readers (`bijli/src/json.cyr`) refuse a `JTAG_FLOAT` node whose bits are non-finite when a field reads it.
