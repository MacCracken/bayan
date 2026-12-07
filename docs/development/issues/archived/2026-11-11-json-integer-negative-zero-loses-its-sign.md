# A JSON `-0` reads as the integer 0, so a reader that wants an f64 gets +0.0 where serde_json reads −0.0

> **RESOLVED — bayan 1.11.2 (2026-12-07).** The first option landed: `-0` is
> `JTAG_FLOAT` −0.0, serde_json's F64(−0.0), and an integer reader that checks the tag refuses it, as
> serde does for an i64 or u64 field. The repro exits 0. See CHANGELOG [1.11.2] and
> [ADR 0015](../../../adr/0015-json-numbers-and-strings-read-as-serde-json-reads-them.md).

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**. Verified 2026-11-11 against bayan 1.11.1 (`965298d`), as bundled in the cyrius 6.7.18 stdlib.
The repro exits 1.
**Placement:** unpinned.
**Discovered:** 2026-11-11, by pravash's Rust → Cyrius port (M1 part 4), while replaying serde_json's decode of
hand-written documents through pravash's serde-compatible codecs (`pravash/src/json.cyr`, its port plan D4).
**Severity:** Low. A rare spelling (serde_json itself writes −0.0 as `-0.0`), but the result is a silent sign flip,
not an error.
**Affects:** bayan 1.11.1; the tree parser (`bayan_json_v_parse_buf_a` and friends).

## Summary

The JSON number `-0` has no fraction or exponent, so bayan's tree stores it as `JTAG_INT` with value 0, and an
integer has no signed zero. `bayan_json_v_float` of that node is then +0.0. `-0.0` is a `JTAG_FLOAT` and keeps its
sign.

Other readers keep the sign when the target is a float. serde_json, deserializing `-0` into an `f64`, gives −0.0, and
so do JavaScript's `JSON.parse` and Python's `json` (`float` of the token). A Cyrius reader built on the tree can't
tell `-0` from `0`, so it gives +0.0 for a document that a Rust program reads as −0.0.

pravash's golden corpus (`pravash/tests/golden/json.tsv`) has the case as a row its harness leaves pending:
- the row is `FluidMaterial::from_json_bayan_neg_zero`, `{"density":1000.0,"viscosity":-0,...}`;
- serde_json gives viscosity `0x8000000000000000`;
- the port, through the tree, gives `0x0`.

## Reproduction

`docs/development/issues/repros/2026-11-11-json-integer-negative-zero-loses-its-sign.cyr`:

```sh
cyrius build docs/development/issues/repros/2026-11-11-json-integer-negative-zero-loses-its-sign.cyr /tmp/negz
/tmp/negz; echo "exit=$?"
```

```text
-0   : tag 2, as an f64 0x0
-0.0 : tag 3, as an f64 0x8000000000000000
exit=1
```

## Ask

Keep the sign where it can matter. Either of these would do:
- **Parse `-0` as `JTAG_FLOAT` −0.0.** The integer reading stays available through `bayan_json_v_int`, which gives 0
  for both. This is the smallest change.
- **Keep `JTAG_INT` and record the sign** (a flag on the node), so `bayan_json_v_float` returns −0.0 for `-0`.

This is the same family as the open
[`2026-11-09-json-integer-above-i64-max-refuses-the-document.md`](2026-11-09-json-integer-above-i64-max-refuses-the-document.md):
an integer token that a float reader needs read as serde_json reads it. A fix for both could share the
"integer token, float target" path.

## Also measured: ushma (2026-11-11, bayan 1.11.1)

ushma's port hit the same case (`ushma/docs/development/port-parity.md` §3, probe 11). It replayed serde_json
1.0.154's verdicts on documents for its 20 struct types that have an f64 field, each with that field written as `-0`.
serde_json read all 20 as −0.0, and bayan's tree gave +0.0 every time. It was the only number spelling where the two
disagreed on the value: `-0.0`, `1E2`, `1e+2`, `1e-400`, long and integer forms all matched. ushma maps the 20 rows as
an open divergence until the sign is kept (its ADR 0005 amendment). Either of the two fixes above would close them.

## Also hit by bijli (2026-11-12, bayan 1.11.1)

bijli's readers (`bijli/src/json.cyr`, its M1 part 4) work around it without a divergence: a read-only pass over the
text before the parse appends `.0` to each integer token `-0` (outside strings), which the tree then reads as the
float −0.0. The same pass covers `2026-11-09-json-integer-above-i64-max-refuses-the-document.md`. Probe:
`bijli/scripts/probes/p16_json.cyr`.

## Also hit by pramana (2026-11-15, bayan 1.11.1)

In pramana's replay of 1,495 serde_json documents (`pramana/docs/development/port-parity.md` §6.3, probe P7), 13 differ because of `-0`:
- an f64 field reads +0.0 where serde_json reads −0.0;
- a u64 field reads 0 where serde_json refuses the float −0.0.

pramana's pre-pass (ledger L11) rewrites a negative integer token as a float (`-0` → `-0.0`, `-1` → `-1.0`) before the
parse. An f64 field then keeps the sign and a u64 field refuses, both as serde_json does, and the 13 agree.
