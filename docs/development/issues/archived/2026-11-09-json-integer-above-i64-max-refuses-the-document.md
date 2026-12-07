# A JSON integer above `i64::MAX` refuses the whole document, so u64 values that serde_json writes can't be read back

> **RESOLVED — bayan 1.11.2 (2026-12-07).** Both halves landed, by default (the
> user's decision; [ADR 0015](../../../adr/0015-json-numbers-and-strings-read-as-serde-json-reads-them.md)).
> 2^63 .. 2^64 − 1 is a new `JTAG_UINT`, read by `bayan_json_v_uint` (`JS_EV_UINT` in the stream);
> any other integer past i64 is a correctly rounded `JTAG_FLOAT` whose source text the node keeps
> (`bayan_json_v_num_pos` / `_len`). The repro's five documents parse (tags 2, 7, 7, 3, 3) and it
> exits 0. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**. Verified 2026-11-09 against bayan 1.11.1 (`965298d`), as bundled in the cyrius 6.7.18 stdlib.
The repro exits 1.
**Placement:** unpinned.
**Discovered:** 2026-11-09, by impetus's Rust → Cyrius port (M1b part 2), while replaying serde_json's own documents
through impetus's serde-compatible codecs (impetus ADR 0010).
**Severity:** Medium. A hard parse failure on valid JSON that other common readers accept, with no workaround inside
bayan: the tree parser and the streaming parser both refuse.
**Affects:** bayan 1.11.1 (tag `1.11.1`, also `main`); every JSON entry point that reads a number.

## Summary

Since 1.5.1, an integer that doesn't fit an i64 is a parse error, "integer is out of range for i64". It used to
wrap. Refusing it was the right fix for silent wrapping: a plausible wrong answer is worse than an error.

But it also refuses integers that other JSON readers read correctly:
- **2^63 … 2^64 − 1.** serde_json reads these as u64, and Go's `encoding/json` reads them into a `uint64`. A Rust
  crate that serializes a `u64` writes them. Examples are handles, hashes and nanosecond timestamps.
- **Beyond u64, or below i64::MIN.** serde_json reads these as the nearest f64, as JavaScript does.

One such number anywhere in a document refuses the whole document.

impetus hit it on its body, collider and joint handles. A handle is `generation << 32 | index`, a `u64`. Once a slot
has been reused 2^31 times, serde_json writes e.g. `{"handle":18446744073709551615,...}`, and the port can't read it.
3 of impetus's golden rows wait on this.

## Where

`src/json.cyr`, 1.11.1:
- the tree parser, `_jp_parse_number_a`: `:1597-1600`;
- the streaming parser: `:2263-2267`;
- the range test, `_jp_int_fits`: `:1619`.

```cyrius
    if (_jp_int_fits(buf + start, load64(&nb + 8) - start) == 0) {
        _jp_set_err(ps, "integer is out of range for i64", start);
        return 0;
    }
```

## Reproduction

[`repros/2026-11-09-json-integer-above-i64-max-refuses-the-document.cyr`](repros/2026-11-09-json-integer-above-i64-max-refuses-the-document.cyr).
Copy it into a scratch project as `repro.cyr`, beside this `cyrius.cyml`:

```toml
[package]
name = "bayan_repro"
version = "0.1.0"
language = "cyrius"
cyrius = "6.7.18"

[build]
entry = "repro.cyr"
output = "build/repro"

[deps]
stdlib = ["syscalls", "string", "alloc", "str", "fmt", "vec", "io", "args", "math", "bayan"]
```

```sh
cyrius deps && cyrius build repro.cyr build/repro && ./build/repro; echo "exit=$?"
```

Actual (cyrius 6.7.18, bayan 1.11.1):

```text
[9223372036854775807]  -> ok, tag 2 (int) 9223372036854775807
[9223372036854775808]  -> refused: integer is out of range for i64
[18446744073709551615]  -> refused: integer is out of range for i64
[100000000000000000000]  -> refused: integer is out of range for i64
[-9223372036854775809]  -> refused: integer is out of range for i64
exit=1
```

serde_json 1.0.154 on the same five documents (`serde_json::Value`, then `as_u64` / `as_i64` / `as_f64`):

```text
[9223372036854775807]: u64=Some(9223372036854775807) i64=Some(9223372036854775807) f64=Some(9.223372036854776e18)
[9223372036854775808]: u64=Some(9223372036854775808) i64=None f64=Some(9.223372036854776e18)
[18446744073709551615]: u64=Some(18446744073709551615) i64=None f64=Some(1.8446744073709552e19)
[100000000000000000000]: u64=None i64=None f64=Some(1e20)
[-9223372036854775809]: u64=None i64=None f64=Some(-9.223372036854776e18)
```

## Proposed fix

Keep the 1.5.1 principle (never a silently wrong value), and represent what can be represented.

1. **u64, for 2^63 ≤ n ≤ 2^64 − 1**, with no sign change and no rounding. Either:
   - **(a)** a new `JTAG_UINT`, with `bayan_json_v_uint(v)` returning the word as an unsigned value; or
   - **(b)** `JTAG_INT` with an "unsigned" flag in the cell, and a `bayan_json_v_is_u64(v)` predicate. Then
     `bayan_json_v_int` keeps returning the i64-range values it does today, and returns the bits for the rest.

   Either way, the existing INT callers see no change below 2^63. The streaming parser would need a `JS_EV_UINT`
   event, or the flag on `JS_EV_INT`.
2. **Beyond u64, or below i64::MIN**: either keep refusing (documented, and still never wrong), or read the number
   as a `JTAG_FLOAT` holding its correctly rounded value, as serde_json and JavaScript do. Since `_jp_atof` is
   already correctly rounded, the f64 is the nearest double, not an approximation of one. If that reads as too
   lenient for the default, a parse option would do.

impetus only needs (1). (2) closes the remaining gap with serde_json.

## Consumer-side workaround

None inside bayan: both parsers refuse before any callback or tree node exists. impetus marks the affected golden
rows pending (`tests/parity_2d.tcyr`, `_par_bayan_gap`) and documents the limit (impetus `src/json.cyr`, port plan §8
S3). Its writers already print the full unsigned value, so only reading is affected.

## Also measured: ushma (2026-11-11, bayan 1.11.1)

ushma's port hit both halves of the proposed fix (`ushma/docs/development/port-parity.md` §3, probe 11):
- **(1) u64.** serde_json reads `usize` fields at 2^63 and at u64::MAX (`18446744073709551615`): ThermalNetwork's
  `num_nodes` and a grid's dimensions. bayan refuses both documents (4).
- **(2) beyond i64, for an f64 field.** serde_json reads the integer `9223372036854775808` in an f64 field as
  9.223372036854776e+18, its correctly rounded value. bayan refuses each document (20).

The second half matters to every Rust port with f64 fields: serde accepts any JSON integer for an f64. (2)'s
`JTAG_FLOAT` with the correctly rounded value is exactly what an f64 reader needs; `_jp_atof` already gives it. ushma
maps both as divergences until this lands (its ADR 0005 amendment).

## Also hit by bijli (2026-11-12, bayan 1.11.1)

bijli has only f64 fields so far, so its readers (`bijli/src/json.cyr`) rewrite each integer token outside i64 as a
float (`.0` appended) before the parse: the tree's correctly rounded `_jp_atof` value is what serde's `f64` field
needs, and no row diverges. A u64 field past i64::MAX would still need (2).

## Also hit by soorat (2026-11-15, bayan 1.11.1)

soorat's glTF loader (Rust 1.2.0 → Cyrius 2.0.0, `soorat/src/gltf.cyr`, ledger L23) reads glTF JSON with bayan's tree.
gltf-json (serde) skips `extras` whole, so `"extras": {"big": 18446744073709551615}` loads in Rust 1.2.0 and is refused
here. The fixture is `soorat/tests/golden/gltf/huge_int.glb`; its two golden rows are named under soorat's ADR 0002 #14.

## Also hit by pramana (2026-11-15, bayan 1.11.1)

pramana's port replayed 1,495 documents serde_json 1.0.154 wrote for nine of its types through bayan's tree (`pramana/docs/development/port-parity.md` §6.3, probe P7).
108 differ from serde_json because of an integer at or above 2⁶³ (or below −2⁶³): in a u64 field, in an f64 field, or
in a member the type doesn't read. The u64 field is the one that matters. 13 of the 35 base states of pramana's
`SimpleRng` (a u64 xorshift state) are above 2⁶³, so a saved RNG state could not be restored about a third of the
time. Binomial's `n` and the histogram's counts are u64s too.

pramana's stand-in is a text pre-pass before `bayan_json_v_parse_*` (ledger L11, `src/json.cyr`, 86 lines in the
probe):
- an integer in 2⁶³ … 2⁶⁴ − 1 becomes the negative integer with the same bits, which a u64 reader takes back;
- a larger one becomes a float, which an f64 field reads correctly rounded and a u64 field refuses.

With it, all 108 agree with serde_json. The proposed fix's (1), a u64 node, and (2), a float beyond it, would
replace it.

## Also hit by rasayan (2026-11-16, bayan 1.11.1)

rasayan's M0 probe 11 (`rasayan/docs/development/port-parity.md` §3) wrote 1,234 serde_json 1.0.154 documents for nine
of its types and read each back through `bayan_json_v_parse_buf`. bayan reads 1,232 exactly: every f64 bit for bit,
every string and char, every null. It refuses the other 2, and only for this defect: a `PtmSite` whose `position`
(a `usize`) is 2⁶³ or `usize::MAX` (`9223372036854775807`, i64's own maximum, reads fine).

rasayan has five such `usize` fields in serde types: `PtmSite.position`, `DomainHit.start` / `.end` and
`AlignmentScore.identities` / `.length`. Real sequences never come near 2⁶³ (rasayan's MCP tools cap a sequence at
100,000 residues), so this is a refused document rather than lost data for rasayan, but a reader that must accept
every document serde_json writes needs the proposed fix's (1).

## Also hit by bodh (2026-12-02, bayan 1.11.1)

bodh's port (Rust 1.1.0 → Cyrius 2.0.0) reads serde_json documents through bayan's tree (bodh ADR 0004). It has two
`usize` fields in serde types, and BodhError and its f64 and f32 fields read negative zeros. The three gaps here are
all in bodh's path: an integer at or above 2⁶³ refuses the document, `-0` reads as +0 (serde_json reads −0.0), and a
raw control byte in a string is accepted (serde_json refuses it).

bodh carries pramana's pre-pass as its stand-in (ledger L7, `_bdh_json_lift` in `src/json.cyr`). bodh's golden corpus
reads 9,831 documents, each with serde_json's verdict from two independent Python models. All match on x86_64 ELF, PE
and aarch64 once the pre-pass runs. Among them are `18446744073709551615` as a usize, `-0` as an f64 and an f32, and
raw tabs in a BodhError message. A u64 node, a signed zero and strict strings in the tree would retire the pre-pass.
