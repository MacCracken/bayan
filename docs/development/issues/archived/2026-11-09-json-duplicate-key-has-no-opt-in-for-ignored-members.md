# Every duplicate key refuses a JSON document, with no opt-in for a caller that checks its own fields (as serde does)

> **RESOLVED — bayan 1.11.2 (2026-12-07).** The proposed opt-in landed:
> `JSON_OPT_KEEP_DUPLICATES`, through `bayan_json_v_parse_opts(_a)` and `bayan_json_stream_parse_opts`.
> Every pair stays in document order, the lookups answer the first, and
> `bayan_json_v_obj_count_by_cstr` / `_by_str` count a key's pairs, so a caller refuses a duplicate of
> a field it reads and ignores the rest. The default is unchanged, so the repro, which parses with
> it, still exits 1 by design; with the option its cases 2 and 3 parse. Nesting past 128 in an
> unread member is answered by the same calls' `max_depth`
> (2026-11-15-json-nesting-cap-of-128-refuses-what-serde-skips.md). A lone surrogate escape in an
> unread member stays refused: no option skips a member's contents. See CHANGELOG [1.11.2] and
> [ADR 0015](../../../adr/0015-json-numbers-and-strings-read-as-serde-json-reads-them.md).

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**. Verified 2026-11-09 against bayan 1.11.1 (`965298d`), as bundled in the cyrius 6.7.18 stdlib.
The repro exits 1. This is a request, not a defect: the strict default is deliberate (1.11.1) and should stay.
**Placement:** unpinned.
**Discovered:** 2026-11-09, by impetus's Rust → Cyrius port (M1b part 2), while replaying serde_json's own documents
through impetus's serde-compatible codecs (impetus ADR 0010).
**Severity:** Low. The documents refused are unusual, the strictness is safe, and a consumer can choose to accept the
difference.
**Affects:** bayan 1.11.1 (tag `1.11.1`, also `main`): the tree, streaming and flat JSON parsers.

## Summary

Since 1.11.1, every bayan JSON parser refuses a document with any duplicate object key, at any depth. That was the
user's decision at the 6.7.18 audit, so that `{"role":"user","role":"admin"}` can't be read one way by a validator and
another way by a last-wins reader downstream. It is the right default.

A serde-derived Rust reader draws the line elsewhere:
- **It refuses a duplicate of a field the struct knows** ("duplicate field `value`"), which is the same smuggling
  case.
- **It skips any member the struct doesn't know, whole**, duplicates inside included.
- **serde_json's untyped `Value` keeps the last value.**

A Cyrius program that wants to read exactly what a serde-derived Rust program reads therefore refuses documents the
Rust side accepts. There is no way to ask bayan for that behaviour. impetus's codecs aim at document compatibility
with serde_json (impetus ADR 0010), and 3 of its golden rows wait on this.

## Where

`src/json.cyr`, 1.11.1:
- the key-set design note: `:110-125`;
- the tree parser's refusal: `:1803-1804`;
- the streaming parser: `:2323-2333`;
- the flat parser: `:555-563`.

## Reproduction

[`repros/2026-11-09-json-duplicate-key-has-no-opt-in-for-ignored-members.cyr`](repros/2026-11-09-json-duplicate-key-has-no-opt-in-for-ignored-members.cyr).
Copy it into a scratch project as `repro.cyr`, beside the `cyrius.cyml` from
[`2026-11-09-json-integer-above-i64-max-refuses-the-document.md`](2026-11-09-json-integer-above-i64-max-refuses-the-document.md),
then build and run it the same way.

Actual (cyrius 6.7.18, bayan 1.11.1):

```text
{"value":1,"value":2}  -> refused: duplicate key
{"value":1,"extra":{"x":1,"x":2}}  -> refused: duplicate key
{"value":1,"x":1,"x":2}  -> refused: duplicate key
exit=1
```

serde_json 1.0.154, deserializing into a derived `struct Torque { value: f64 }` (impetus 1.4.0), and into `Value`:

```text
{"value":1,"value":2}               Torque -> Err("duplicate field `value`")   (the same refusal: right)
{"value":1,"extra":{"x":1,"x":2}}   Torque -> Ok(value = 1)                     Value -> {"extra":{"x":2},"value":1}
{"value":1,"x":1,"x":2}             Torque -> Ok(value = 1)                     Value -> last wins
```

Case 1 should stay refused. Cases 2 and 3 are what a serde-compatible reader needs to accept.

## Proposed fix

An **opt-in parse option**, keeping today's refusal as the default for every existing entry point. For example, a
flag word on the parser state (`bayan_json_parse_state_set_flags(ps, BAYAN_JSON_KEEP_DUPLICATE_KEYS)`), honoured by
`bayan_json_v_parse_ctx_a` and the streaming parser. With it:
- **The tree keeps every pair, in document order.** An object is already a pair vector.
- **A counting lookup,** `bayan_json_v_obj_count_by_cstr(obj, key)`, lets the caller refuse a duplicate of a field it
  knows, as serde does, and skip the rest.
- **What `obj_get` returns under the option is the open question.** The first pair would match pre-1.11.1 bayan; the
  last would match serde_json's `Value`. Either works if documented, because a caller that opts in is taking
  responsibility for duplicates.

A narrower alternative: an option that tolerates duplicates only below the top level, or only inside members the
caller declares ignored. That needs a field list from the caller, and is more surface than the flag above.

## Consumer-side workaround

None inside bayan; every parser refuses before the caller sees the object. impetus has two choices:
- **wait:** keep the affected golden rows pending (`tests/parity_2d.tcyr`, `_par_bayan_gap`), as it does now (port
  plan §8 S4);
- **accept:** treat the stricter refusal as a documented divergence from serde_json, by an impetus ADR.

## Also measured: ushma (2026-11-11, bayan 1.11.1)

ushma's port replayed serde_json 1.0.154's documents for its 24 struct types through `bayan_json_v_parse_buf`
(`ushma/docs/development/port-parity.md` §3, probe 11). serde_json read each of these, and bayan refused it:

| Document | serde_json | bayan | Documents |
|---|---|---|---|
| `"zz":1,"zz":2` as an unknown top-level member | read (ignored) | `duplicate key` | 23 |
| `"zz":{"a":1,"a":2}`: a duplicate inside an unknown member | read (ignored) | `duplicate key` | 23 |
| an unknown member nested 200 deep | read (ignored, no depth limit) | `nesting too deep` (128) | 23 |

A duplicate of a known field was refused by both, and so was one inside a payload variant
(`{"Convective":{"h":10.0,"h":11.0,…}}`): 24 + 1 documents.

The third row is the same shape of difference: bayan's cap applies inside members the caller ignores, where
serde_json's `IgnoredAny` skip has none. ushma would keep the depth cap regardless (it is a resource guard), and
accepts both rows as mapped divergences in its ADR 0005 amendment. The opt-in this issue proposes would cover the
first two.

## Also hit by bijli (2026-11-12, bayan 1.11.1)

bijli accepts the refusal as policy (its ADR 0002 row 12): a repeated key, a lone surrogate escape or nesting past
128 refuses the document wherever it is, where serde_json checks only what it deserializes. 54 of its golden rows
map that way; its oracle flags them by a scan of the text.

## Also hit by soorat (2026-11-15, bayan 1.11.1)

soorat's glTF loader (`soorat/src/gltf.cyr`, ledger L23): a duplicate key inside `extras` and a duplicated unknown key
on a primitive both load in Rust 1.2.0 (gltf-json skips them) and are refused here; a duplicated known key (`"count"`
twice) is refused by both. Fixtures `soorat/tests/golden/gltf/dup_key_extras.glb`, `dup_key_unknown.glb` and
`dup_key_known.glb`; the first two's rows are named under soorat's ADR 0002 #14.

## Also hit by pramana (2026-11-15, bayan 1.11.1)

In pramana's replay of 1,495 serde_json documents (`pramana/docs/development/port-parity.md` §6.3, probe P7), 35 are read by serde_json and refused by bayan, all inside a
member the type doesn't read:

| Document | Documents |
|---|---|
| a duplicate key in an unread member | 19 |
| nesting past 128 levels in an unread member (`2026-11-15-json-nesting-cap-of-128-refuses-what-serde-skips.md`) | 8 |
| a lone surrogate escape in an unread member | 8 |

serde_json never writes one of these for pramana's types, so pramana accepts the refusal (its ADR 007 row 16) and
maps the 35 rows to it. The opt-in proposed here would cover the first row. A skip parse of an ignored member, which
checks nothing inside it, would cover all three.
