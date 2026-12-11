# 0015 — JSON numbers and strings read as serde_json reads them

**Status**: Accepted
**Date**: 2026-12-07 (bayan 1.11.2)

## Context

Between 2026-11-09 and 2026-12-02 eight Rust → Cyrius ports (impetus, ushma, bijli, soorat,
pramana, rasayan, bodh, pravash) replayed serde_json 1.0.154's own documents through bayan's value
tree, and filed every reading that differed. Their documents are what a Rust program writes and a
Cyrius port must read back. Five differences came from the tree's number and string rules:

- **An integer past i64 refused the whole document** ("integer is out of range for i64", from
  1.5.1, which ended a silent wrap). serde_json reads 2^63 .. 2^64 − 1 as a u64 (handles, hashes,
  a xorshift state, nanosecond times) and any larger integer, or one below i64's minimum, as the
  nearest f64. pramana could not restore a third of its saved RNG states.
- **`-0` was the integer 0.** serde_json reads it as F64(−0.0), so an f64 field keeps the sign and
  an i64 or u64 field refuses it.
- **`1e400` was +∞, with no sign that the text overflowed.** serde_json refuses it ("number out of
  range"); JSON cannot spell an infinity, and the tree serialised it back as `null`.
- **A string could hold a raw control byte or bytes that are not UTF-8.** RFC 8259 forbids both;
  serde_json refuses both. A raw control byte could not be refused by the caller afterwards: decoded,
  `"a\u0001b"` and a raw `a<0x01>b` are the same bytes.
- **A number node kept only its f64**, so a reader that must round the decimal once to f32 (serde's
  `float_roundtrip`), or keep a decimal's digits, had to find the token again by walking the tree and
  scanning the text.

Each port carried a text pre-pass to work around them, and four of them carried the same one
(pramana's, copied into bodh). The two other filings in the family, duplicate keys and nesting in a
member a serde reader skips, were already defaults the user chose at the 6.7.18 audit: they are
answered by options, below, and the defaults stand.

The decision was not obvious: 1.5.1's principle is "never a silently wrong value", and reading an
integer as a float rounds it. And it changes two answers to valid input (`-0`, `1e400`).

## Decision

**The JSON tree and the streaming parser read numbers and strings as serde_json reads them, by
default (the user's decision at 1.11.2).** yaml, which parses its plain scalars with the same
scanner, keeps 1.11.1's answers.

- **Numbers.** An integer in i64 is `JTAG_INT`, as before. One in 2^63 .. 2^64 − 1 is a new
  `JTAG_UINT` (7) whose word is the u64's bits (`bayan_json_v_uint`, `_is_uint`, `_uint_new(_a)`;
  the stream's new `JS_EV_UINT`). Any other integer is `JTAG_FLOAT`, the correctly rounded double.
  `-0` is `JTAG_FLOAT` −0.0. A number whose magnitude rounds past the largest double is refused,
  "number out of range". Underflow reads as a zero of its sign, as serde_json reads it.
- **A new tag, not a flag on `JTAG_INT`.** A caller that switches on the tag and knows only INT and
  FLOAT refuses a u64 field rather than reading its bits as a negative i64: the refusal is the old
  answer's shape, and the wrong value is not reachable by accident. `bayan_json_v_int` of a UINT is 0,
  as for any tag it does not read; `bayan_json_v_float` is its nearest double.
- **The rounding is not silent.** A past-u64 integer is tagged FLOAT, so an integer reader that
  checks the tag refuses it, and the node keeps its **source span**: the token's offset and length
  in the parsed buffer, in the number cell's reserved word (`bayan_json_v_num_pos` / `_len`). The
  exact digits are one read away, for that and for an f32 or decimal reader.
- **Strings.** A raw byte below 0x20 is refused ("control character in string") and so are bytes
  that are not well-formed UTF-8 (RFC 3629: no overlong form, no surrogate, nothing past U+10FFFF;
  "invalid UTF-8 in string"), in the tree, the stream and, as a stop, the flat parser. An escape
  still writes any code point.
- **Options, not defaults, for the two that were the user's audit decisions.** `JSON_OPT_KEEP_
  DUPLICATES` keeps a repeated key (the lookups answer the first; `bayan_json_v_obj_count_by_cstr` /
  `_by_str` let a caller refuse a duplicate of a field it reads, as serde does). A caller's nesting
  cap (`max_depth`, clamped to `JSON_MAX_DEPTH_CEILING`, 4,096) lets a document nested past 128 in a
  member the caller ignores parse. Both go through `bayan_json_v_parse_opts(_a)` and
  `bayan_json_stream_parse_opts`; the state stays 48 bytes (the options pack into its depth word).
- **A third option, added at 1.11.3: `JSON_OPT_KEEP_OUT_OF_RANGE`** (issue 2026-12-09, from bhava).
  serde_json refuses `1e400` only where a reader takes it: a member the reader skips is checked by
  its grammar and never computed, so the default here refuses documents a serde-derived reader reads.
  Under the option such a number is `JTAG_FLOAT` ±∞ with its span. It needs no second mark: JSON
  cannot spell an infinity, so a non-finite number from a parse is always an overflowed token, and
  the caller that takes the field refuses it. The default still refuses.

## Consequences

- **Positive** — a port reads every document serde_json reads, and refuses what it refuses, with no
  pre-pass; the eight ports' stand-ins can go. (One exception, found at 1.11.3: serde_json's limit of
  128 opens 127 containers and bayan's opens 128, so a document of exactly 128 levels parses here
  only. A `max_depth` of 127 gives serde_json's answer.) A u64 round-trips exactly. The tree's strings are
  always UTF-8 with no raw control byte, which every consumer that re-emits them relied on without
  a check.
- **Negative** — two answers to valid input changed: `-0` is a float (an integer reader that checked
  `is_int` now refuses it, as serde does) and `1e400` refuses the document. A document holding a raw
  control byte or invalid UTF-8 in a string, which parsed, is refused. A hand-built streaming handler
  must be 104 bytes, not 96 (the `on_uint` slot). Callers that switch on the tag meet a seventh value.
- **Neutral** — an integer past u64 is a float: correctly rounded, tagged, its text kept, but not an
  arbitrary-precision integer. serde_json's `arbitrary_precision` feature is not modelled; the span is
  the route to the digits.

## Alternatives considered

- **Keep 1.11.1's answers and put serde's behind an option** — offered, and declined by the user: one
  rule for every caller, rather than two trees that read the same document differently.
- **`JTAG_INT` with an "unsigned" flag** (the filing's option (b)) — keeps the tag count, but a
  caller that reads `bayan_json_v_int` without checking the flag gets the bits as a negative i64: the
  silent wrong value 1.5.1 removed, reintroduced for every old caller.
- **Keep refusing integers past u64** (the filing's alternative for (2)) — never rounds, but every
  serde_json f64 field written with an integer past i64 would still refuse its document (20 of
  ushma's rows), and the span already gives a reader that must not round the exact digits.
- **A raw-byte and UTF-8 check behind an option** — the filing allowed it; both are invalid JSON by
  RFC 8259, and a raw control byte is unrecoverable once decoded, so strict is the only default that
  lets a caller rely on the tree.
- **A skip parse for members a serde reader ignores** (the nesting filing's other route) — needs the
  caller's field list inside the parser; a caller-set cap covers the filed documents with one integer.
