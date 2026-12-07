# base64 decoding allocates from the global bump heap only; a long-running consumer keeps every decoded payload

> **RESOLVED — bayan 1.11.2 (2026-12-07).** Both remedies landed, for both alphabets and both
> directions: `bayan_base64_decode_a` / `_encode_a` and the base64url pair, through an Allocator (an
> `_a` decode gives its buffer back on any refusal), and `_into` forms that write into a caller's
> buffer and allocate nothing, with `bayan_base64_encode_len` / `bayan_base64url_encode_len` to size
> one. Same answers and refusals as the originals (`tests/base64_alloc.tcyr`, 51 rows). See
> CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN** — bayan as folded into cyrius 6.7.18's stdlib (`lib/bayan.cyr`), 2026-11-14.
**Filed:** 2026-11-14, by **selah** (Rust → Cyrius port, M4: `selah_decode_image_data`; ledger L19 in
`selah/docs/development/selah-port-plan.md` §6).
**Affects:** `bayan_base64_decode` and `bayan_base64url_decode`; any server that decodes base64 per request.
**Severity:** Medium for selah: its MCP server receives screenshots as base64. A 4K PNG is several MB per call, and
every call's decode stays allocated for the life of the process.

## Summary

`bayan_base64_decode(encoded, len)` returns a `{data, len}` pair, and both the record and the data come from
`alloc()`, the stdlib bump allocator. A caller cannot free them, and cannot make the decoder use a scoped allocator:
there is no `_a` form taking an `Allocator`, which the stdlib's other heavy producers have (`str_builder_new_a`,
`vec_new_a`). The decoder itself is right. It is canonical-only, as RFC 4648 § 3.5 recommends and Rust's `base64`
STANDARD engine is. The allocation is the only problem.

## Proposed fix

- `bayan_base64_decode_a(a, encoded, len)` and `bayan_base64url_decode_a`, allocating through `alloc_via(a, …)`.
- Or a decode into a caller buffer, `bayan_base64_decode_into(encoded, len, dst, cap)`, returning the length.
  The output size is known from the input (`len / 4 * 3`, less the padding).

Either lets selah decode straight into a freelist buffer or a per-call arena.

## Addendum (2026-11-14, selah M5): encoding has the same shape

`bayan_base64_encode(buf, len)` and `bayan_base64url_encode` allocate their output with `alloc()` too. selah's OCR
request carries an image of up to 1 MiB as base64 inside a JSON body, built per call; with `bayan_base64_encode` each
call would keep its encoding for the life of the process. selah encodes into its own builder for now
(`selah/src/daimon.cyr` `_sl_base64_into`). The same remedy fits: `bayan_base64_encode_a(a, buf, len)`, or an encode
into a caller buffer (the output length is `(len + 2) / 3 * 4`).

## Consumer-side workaround

selah copies the result onto its freelist, so its own API returns freeable bytes. bayan's copy still stays on the bump
heap until this lands.
