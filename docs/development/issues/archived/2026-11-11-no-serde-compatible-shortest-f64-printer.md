# `bayan_f64_to_json` isn't serde_json's (or Rust's) f64 text: not always the closest shortest digits, other exponent thresholds

> **RESOLVED — bayan 1.11.2 (2026-12-07).** Four printers landed in `src/dtoa.cyr`:
> `bayan_f64_to_json_serde`, `bayan_f64_to_display`, `bayan_f32_to_json_serde` and
> `bayan_f32_to_display` (Burger & Dybvig on a fixed 328-byte bignum, no allocation and no table,
> seeded from impetus's `fmtf.cyr` and bodh's `fmtf32.cyr` under private `_dsf_` names). They agree
> with a real serde_json 1.0.154 and Rust 1.100 oracle (`scripts/fmtf-oracle`) on 25,837 committed
> vectors and about 37 million values in a scratch differential: 0 differences. The repro calls
> `bayan_f64_to_json`, which stays Grisu2 for its callers, so it still exits 1; its six rows pass
> through the new name in `tests/fmtf.tcyr`. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**. Verified 2026-11-11 against bayan 1.11.1 (`965298d`), as bundled in the cyrius 6.7.18 stdlib.
The repro exits 1. This is a stdlib-surface request with a verified implementation to seed it.
**Placement:** unpinned.
**Discovered:** impetus's port (its ADR 0010, port plan §8 "S2", not filed) and ushma's (M0 probe 11,
`ushma/docs/development/port-parity.md` §3). Filed by ushma on 2026-11-11.
**Reporter:** ushma 2.0.0 port (`ushma/docs/development/ushma-port-plan.md` §8; ushma ADR 0005)
**Severity:** Low–Medium. bayan's text round-trips, so no value is lost. But a port that must write the same JSON
bytes as the Rust program it replaces can't use bayan's printer. Each one carries a private copy of a shortest-digit
printer instead: impetus's `src/fmtf.cyr`, which ushma vendors at M1.
**Affects:** bayan 1.11.1, `bayan_f64_to_json` (Grisu2, the miloyip/rapidjson port), and with it `#derive(Serialize)`'s
f64 fields.

## Summary

serde_json 1.0.154 (zmij) and Rust's `Display` both print the **shortest** digits that read back to the same double,
and the **closest** of those. They differ only on an exact tie: zmij rounds to even, Rust's core rounds up. serde_json
writes positionally while the decimal exponent is in −5..=15, with `.0` on an integer, and otherwise as `d.ddde±x`.

`bayan_f64_to_json` is Grisu2. It always round-trips, but it isn't always shortest or closest, and its format
thresholds differ. ushma's probe compared it on 160,378 doubles: every f64 in ushma's 131 serde documents, every power
of two, the powers of ten and their neighbours, the form thresholds, 100,000 random bit patterns and 50,000 short
decimals. It differs from serde_json's text on **6,276**, with 1,402 of them carrying more digits. impetus's
`fmtf.cyr` (Burger & Dybvig on a small bignum, no tables) matched serde_json's text and Rust's Display on all 160,378.

## Reproduction

`repros/2026-11-11-no-serde-compatible-shortest-f64-printer.cyr` prints six doubles against serde_json's text:

```
serde_json 2.9545531576914354e-126   bayan 2.9545531576914355e-126   (2^-417: not the closest)
serde_json 2.9802322387695312e-8     bayan 2.9802322387695313e-8     (2^-25: an exact tie, rounded up)
serde_json 1e-6                      bayan 0.000001
serde_json 1.5e-6                    bayan 0.0000015
serde_json 1.8014398509481984e+16    bayan 18014398509481984.0
serde_json 5.902958103587057e+20     bayan 590295810358705700000.0
```

It exits 1.

## Root cause

Grisu2 without a fallback stops at "round-trips", not "shortest and closest". The positional range is a format choice.

## Proposed fix

Add the two Rust forms alongside the existing printer, which stays for current callers:
- `bayan_f64_to_json_serde(bits, buf)`: serde_json's text, with ties to even;
- `bayan_f64_to_display(bits, buf)`: Rust's `{}`, with ties up, always positional, no `.0`, and `NaN` / `inf` /
  `-inf`.

impetus's `src/fmtf.cyr` (ADR 0010, 400 lines, pinned by `tests/golden/fmtf.tsv` over every binade, the powers of ten
and a seeded sweep) implements both and can seed them, under bayan's names. `#derive(Serialize)` could then switch its
f64 fields to the serde form.

## Consumer-side workaround

Each port carries `fmtf.cyr`: impetus's, and ushma's vendored copy from M1, two copies already.

## Also needed: pramana (2026-11-15, bayan 1.11.1)

pramana writes serde_json's text byte for byte (its D5, amended after probe P7: `pramana/docs/development/port-parity.md`
§6.3). P7 compared the printers on 280,562 doubles: every f64 in its base values, the powers of two and ten with their
neighbours, the integers to 1,000, 100,000 random bit patterns and 50,000 short decimals, with both signs.

| Comparison | Differs on |
|---|---|
| impetus's `fmtf.cyr`, serde_json form, against serde_json's text | 0 |
| `fmtf.cyr`'s Display form against Rust's `{}` | 0 |
| bayan's Grisu2 against serde_json's text | 9,714 (694 of them longer than the shortest) |
| `bayan_f64_parse` of serde_json's text against the bits written | 0 |

On the 596 documents both sides read, `fmtf.cyr` writes serde_json's text on all 596, and Grisu2 on 566. That agrees
with ushma's probe 11 (6,276 of 160,378). pramana vendors `fmtf.cyr` as a third copy (ledger L10), with pravash's
Debug form beside the two above; `bayan_f64_to_json_serde` would replace its serde form.

## Also needed: rasayan (2026-11-16, bayan 1.11.1)

rasayan writes serde_json's text byte for byte (its ADR 0004). Its M0 probe 11 (`rasayan/docs/development/
port-parity.md` §3) compared the printers on 330,628 doubles — every f64 of 1,234 documents of nine rasayan types,
every power of two, the powers of ten with their neighbours, the integers to 1,000, 100,000 random bit patterns and
50,000 short decimals, both signs — on x86_64 ELF, PE and aarch64 (identical results):

| Comparison | Differs on |
|---|---|
| impetus's `fmtf.cyr`, serde_json form, against serde_json's text | 0 |
| `fmtf.cyr`'s Display form against Rust's `{}` | 0 |
| bayan's Grisu2 (`bayan_f64_to_json`) against serde_json's text | 18,350 (16,138 of them longer than serde_json's) |
| `bayan_f64_parse` of serde_json's text against the bits written | 0 (of the 330,518 finite) |

Written through `bayan_f64_to_json` instead, 603 of the 1,234 documents would differ from serde_json's; through
`fmtf.cyr`, none does. rasayan vendors `fmtf.cyr` as `src/fmtf.cyr` (the fourth copy, after impetus's, ushma's and
pramana's); a `bayan_f64_to_json_serde` would replace it.

## Also needed: bodh, and the f32 form (2026-12-02, cyrius 6.7.18)

bodh's JSON writes serde_json's text byte for byte (bodh ADR 0004), and three of its serialized fields are **f32**:
`ItemResponse { score: f32, confidence: f32 }` and `WorkingMemory::central_executive_load`. serde_json writes an f32
with **f32's** shortest round-trip digits: `0.1f32` is `0.1`, never the f64 widening's `0.10000000149011612`. The
printer the siblings vendor (impetus's `fmtf.cyr`, in pramana and rasayan) has an f64 form only: its
`im_shortest(bits, digits, tie_even)` takes a 53-bit significand.

bodh asks for an f32 entry point beside the f64 one this issue requests (`bayan_f32_to_json_serde`, say): the same
Burger–Dybvig search with a 24-bit significand and f32's exponent range, in serde_json's f32 layout. Until then bodh
carries its own as a stand-in (`src/fmtf32.cyr`), on the vendored core, checked against a Python model of
serde_json's f32 text on every f32 value its golden rows hold.
