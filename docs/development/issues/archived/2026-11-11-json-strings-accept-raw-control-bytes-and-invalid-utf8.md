# JSON strings accept raw control bytes (U+0000–U+001F unescaped) and bytes that aren't UTF-8

> **RESOLVED — bayan 1.11.2 (2026-12-07).** Both are refused, with no
> opt-in: "control character in string" and "invalid UTF-8 in string" (RFC 3629: no overlong form,
> no surrogate, nothing past U+10FFFF), at the byte's offset, in the tree and the stream; the flat
> parser stops before the member. An escape still writes any code point. The repro exits 0.
> `tests/json_serde.tcyr` checks all 32 control bytes and every malformed shape, at every offset of a
> word-scanned run. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**. Verified 2026-11-11 against bayan 1.11.1 (`965298d`), as bundled in the cyrius 6.7.18 stdlib.
The repro exits 1.
**Placement:** unpinned.
**Discovered:** 2026-11-11, by ushma's Rust → Cyrius port (M0 probe 11, `ushma/docs/development/port-parity.md` §3),
while replaying serde_json 1.0.154's verdicts through bayan's tree parser.
**Reporter:** ushma 2.0.0 port (`ushma/docs/development/ushma-port-plan.md` §8; ushma ADR 0005 amendment)
**Severity:** Medium. bayan accepts documents that RFC 8259 calls invalid and that serde_json refuses. A raw control
byte can't be refused by the caller either: after decoding it is indistinguishable from its escape.
**Affects:** bayan 1.11.1, `_jp_parse_string_a` (`src/json.cyr:1396`). A byte that is neither `"` nor `\` is copied
as is (:1496), so the tree, streaming and flat parsers all take it.

## Summary

RFC 8259 §7: "All Unicode characters may be placed within the quotation marks, except for the characters that MUST be
escaped: quotation mark, reverse solidus, and the control characters (U+0000 through U+001F)." §8.1: JSON text
exchanged between systems "MUST be encoded using UTF-8".

bayan accepts both kinds of violation:
- **Raw control bytes.** A raw 0x01, or even a raw tab or newline, inside a string. serde_json refuses: "control
  character (\u0000-\u001F) found while parsing a string".
- **Invalid UTF-8.** A byte such as 0xFF inside a string. serde_json refuses it when reading a `String`: "invalid
  unicode code point".

ushma's probe replayed 10 documents of each kind, and bayan parsed all 20.

For a caller that must match serde, invalid UTF-8 can at least be caught after the parse, because a valid escape
never produces it. A raw control byte can't be: the decoded `"a\u0001b"` and a raw `a<0x01>b` are the same bytes.

## Reproduction

`repros/2026-11-11-json-strings-accept-raw-control-bytes-and-invalid-utf8.cyr` parses `{"s":"a?b"}` with a raw 0x01,
then a raw tab, then 0xFF in place of the `?`. All three parse, and it exits 1.

## Root cause

`_jp_parse_string_a` checks only for `"` and `\`. It applies no test for bytes below 0x20 and no UTF-8 validation.

## Proposed fix

- **Control bytes.** In the string loop, refuse any byte below 0x20 with "control character in string" and its
  offset. This is the RFC rule, and serde_json's.
- **UTF-8.** Validate the decoded bytes, or the raw bytes between escapes, as UTF-8, rejecting overlong forms and
  surrogates as RFC 3629 does.

Both are refusals of invalid JSON, so they need no opt-in. If compatibility with existing lenient readers matters,
the UTF-8 check can sit behind the same kind of option the duplicate-key request
(`2026-11-09-json-duplicate-key-has-no-opt-in-for-ignored-members.md`) proposes, with strict as the default.

## Consumer-side workaround

ushma's decoders validate decoded strings as UTF-8. Raw control bytes need a pre-scan of the text for any byte below
0x20 inside a string (ushma ADR 0005 amendment), which repeats work the parser has already done.

## Also hit by bijli (2026-11-12, bayan 1.11.1)

bijli's readers (`bijli/src/json.cyr`) refuse both in the same pre-pass that rewrites `-0` and integers past i64: a
raw byte below 0x20 or a byte sequence that is not well-formed UTF-8 (RFC 3629) inside a string, reported at its
offset unless the tree's own error comes earlier. Probe: `bijli/scripts/probes/p16_json.cyr`.

## Also hit by soorat (2026-11-15, bayan 1.11.1)

soorat's glTF loader (`soorat/src/gltf.cyr`, ledger L23): a string holding a raw U+0001, and one holding the bytes
FF FE, each in `extensionsUsed`. serde_json refuses both documents ("control character (\u0000-\u001F) found while
parsing a string", "invalid unicode code point"), so Rust 1.2.0's loaders return an error; bayan reads both, so
soorat's load them. Fixtures `soorat/tests/golden/gltf/raw_control.glb` and `bad_utf8.glb`; their rows are named under
soorat's ADR 0002 #14.

## Also hit by pramana (2026-11-15, bayan 1.11.1)

In pramana's replay of 1,495 serde_json documents (`pramana/docs/development/port-parity.md` §6.3, probe P7), 14 carry a raw control byte inside a string. serde_json
refuses each, anywhere in the document; bayan's tree reads them. pramana's pre-pass (ledger L11) refuses a raw
control byte inside a string before the parse, and the 14 agree.
