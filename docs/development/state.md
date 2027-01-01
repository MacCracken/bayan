# bayan — Current State

> Refreshed every release. CLAUDE.md is preferences/process/procedures
> (durable); this file is **state** (volatile).
> Last refreshed: 2027-01-01.

## Version

**1.11.12** — a patch, both issues that joshua's port filed on 2027-01-01. Every value of a parsed JSON tree keeps its place in
the text (`bayan_json_v_pos`, `_end`, `_obj_key_pos`; [ADR 0020](../adr/0020-every-parsed-json-value-keeps-its-place.md)). TOML and CYML are
written (`bayan_toml_v_build` in four forms, `bayan_toml_v_datetime_new`, `bayan_cyml_doc_build`, `_check`, `_set_header`,
`_set_entries`; [ADR 0021](../adr/0021-toml-and-cyml-are-written-in-one-shape.md)). 14 public functions added, none renamed or removed,
and no parser answers anything else. Pin **6.8.7 → 6.8.8**, a released cyrius, whose optimized build takes 0.42 to 0.63 of the
instructions of 1.11.11 on everything that reads or writes a text ([benchmarks](../benchmarks.md#11112-three-builds)). Floor: the bundles compile
without a warning on 6.7.9, and the whole suite passes on 6.7.24.

Before it, **1.11.11** — a patch, the roadmap's riscv64 slot whole: `bayan_u64_mulmod` and `bayan_u128_divmod` by a divisor below 2^64 divide
in hardware on riscv64, each in an asm block of its own, where they divided bit by bit. On an Orange Pi RV2 a mulmod is
63–73 ns (12.0–12.6 µs before) and a divmod 164–166 ns (11.9–13.0 µs). No answer changes. On every other target a program over
each bundle is 1.11.10's byte for byte. No name added, renamed or removed. Pin **6.8.6 → 6.8.7**, a released cyrius.

Before it, **1.11.10** — a patch, for the pin: **6.8.1 → 6.8.6**, a released cyrius. Every bundle is 1.11.9's but for its version line. CI has
a riscv64 job, and its check that a JSON-only program carries no Unicode tables can fail again: 6.8.6's default dead-code pass
had made it blind.

Before it, **1.11.9** — a patch, for cyrius 6.8.2's work on riscv64: the f64 table's readers fence on every target but x86_64 (on
riscv64 they had no fence), and `src/u128.cyr` says what divides on an architecture with no block of its own. No answer
changes, and a program over each bundle is 1.11.8's byte for byte on x86_64, aarch64, Windows, macOS and agnos. No name
added, renamed or removed. Pin **6.8.0 → 6.8.1**, a released cyrius.

Before it, **1.11.8** — a patch: the user's review of every folded stdlib before cyrius 6.8.1. ⚠ PDF extraction puts the font back
at `Q` (text bayan's own writer shows after a `bayan_pdf_grestore` was lost or misread). Six shapes of PDF and two of flat
TOML that took time or memory by the square of the input are linear, or refused by name (ADR 0018). The Form XObject answers
kept on a dictionary follow it when the program changes it; ⚠ markdown refuses a negative length. CI's footprint check
can fail again. No name added, renamed or removed. Pin **6.7.23 → 6.8.0**, a released cyrius.

Before it, **1.11.7** — a patch: markdown reads Unicode 18.0.0 and strict UTF-8, as the stdlib does from cyrius 6.7.23. ⚠ Answers
change on text that is not UTF-8, and for the letters 18.0.0 added; no name added, renamed or removed. Pin **6.7.21 →
6.7.23**, a released cyrius.

Before it, **1.11.6** — a patch, for cyrius 6.7.22's fold: PDF leaves the full bundle (the user's decision,
2026-12-18; [ADR 0019](../adr/0019-pdf-is-a-bundle-of-its-own-beside-the-full-bundle.md)). `dist/bayan.cyr`
no longer carries `src/pdf.cyr` or `src/pdf_flow.cyr` (1,348,416 → 749,169 bytes), and `dist/bayan-pdf.cyr` is the
only bundle that does; the two share no name, and a program includes both in either order. ⚠ A program that
calls `bayan_pdf_*` through the full bundle adds `bayan-pdf` or stops compiling. No name renamed or
removed, no function's behaviour changed. Pin unchanged at **6.7.21**.

Before it, **1.11.5** — a patch, for cyrius 6.7.21's fold: bayan no longer frees the buffer a vec or a string
builder outgrows, which cyrius 6.7.21's stdlib gives back itself — seven places (json's tree parser
and builder, the toml tree, yaml's line scanner, csv's records, the PDF writer and text extraction)
freed it a second time under an allocator that frees. Pin **6.7.20 → 6.7.21**, which the fix needs:
on 6.7.20's stdlib 1.11.5 keeps those buffers. ⚠ `bayan_json_v_arr_push_a` / `_obj_set_a` and
`bayan_pdf_obj_array_push_a` / `_dict_set_a` free the outgrown buffer through `a`, so through a
freeing `a` the container must be `a`'s. And (cyrius 6.7.21's a30) ⚠ the flat JSON parse refuses a
document it cannot read to its object's `}` — 0, "malformed member" / "unterminated object" /
"expected '{'" — where it answered the pairs before the defect; `bayan_json_parse_file_r` reports
each as `Err(JsonParseErr)`. No signature change.

Before it, **1.11.4** — a patch, for cyrius 6.7.20's fold: `bayan_toml_v_parse` no longer refuses a float of
more than 65,536 bytes whose exponent is past 999,999 ("float out of range", 1.11.3); cyrius 6.7.20's
`f64_parse_n` reads it exactly, so `x = 0.<999,700 zeros>1e1000000` is 1e299, as tomllib reads it.
Pin **6.7.18 → 6.7.20**, which the fix needs: on an older stdlib that float is misread, not refused.
No API change.

Before it, **1.11.3** — a patch: the one open issue (`JSON_OPT_KEEP_OUT_OF_RANGE`, from bhava) and the security
audit the roadmap kept for 1.12.0, brought forward by the user. Pin unchanged at **6.7.18**. 121
distinct findings, 18 high, none critical, every one fixed or answered
([report](../audit/2026-12-10-audit.md)), then 25 more from a review of the fixes. ⚠
**`bayan_u256_mulmod` was wrong wherever a product reached 2^256**, since 1.0.0; the module has oracle
vectors now. **The PDF reader charges every kind of work to the document**
([ADR 0018](../adr/0018-a-pdf-document-owns-its-caches-and-its-budgets.md)): kilobytes of file took
gigabytes, minutes or the stack in a dozen ways. ⚠ What a document caches comes from the document's
allocator, so a decoded stream is no longer the caller's `a`'s. ⚠ yaml refuses what YAML does not allow;
⚠ flat TOML reads inline tables that run over several lines; ⚠ the PDF writer refuses drawing operators
inside a text object and shows text after `Q` in the font that is in force. yaml, csv, cyml and the JSON
stream have allocator forms. Faster: JSON build 0.70× on a telemetry body, non-ASCII JSON strings 3 to
4×, PDF text extraction 0.64×, markdown 0.90×. 10 functions and 1 constant added. ⚠ TOML had a
conformance check, not the audit (Known gap 18). Floor 6.7.9, checked there.

Before it, **1.11.2** — a patch, every open issue repaired (eighteen filings from twelve consumers) and the pin
moved **6.7.16 → 6.7.18**. ⚠ **JSON reads numbers and strings as serde_json does** (the user's
decision, ADR 0015): 2^63 .. 2^64 − 1 is a new `JTAG_UINT` node (`JS_EV_UINT` in the stream), other
integers past i64 the nearest double, `-0` the float −0.0, `1e400` refused, and a raw control byte or
invalid UTF-8 in a string refused; a parsed number keeps its source span. Parse options keep duplicate
keys (`JSON_OPT_KEEP_DUPLICATES`, with count lookups) and raise the nesting cap (to 4,096); yaml keeps
its numbers. ⚠ `bayan_json_v_obj_set` returns −1 on a refused pair cell, the builders 0 on any
refusal, and ⚠ a PDF whose content recorded an error is not written (`bayan_pdf_set_allow_errors`).
**markdown carries its own Unicode tables** (ADR 0016), so bayan needs no stdlib `unicode` module: a
JSON-only program's writable segment 373,856 → 77,120 bytes. New: `bayan_tz_*` (sublib `bayan-tz`,
from darshini), embedded TrueType fonts, font sets, `bayan_pdf_wrap_fit` and a flow and table layer
(`src/pdf_flow.cyr`, ADR 0017), serde_json's and Rust's float text (`bayan_f64_to_json_serde` and
three more), and `_a` / `_into` forms of base64. Faster: JSON string parse 8.8×, string build 31×,
mulmod's reduced path and powmod's shift (abaco: 1.76–1.93×). 75 functions, 4 constants and 2 aliases
added. Floor 6.7.9, checked there.

Before it, **1.11.1** — a patch, the bayan findings of cyrius 6.7.18's security audit; pin unchanged at
**6.7.16**. CYRIUS-2026-0045: a failed PDF stream decode is memoised and every inflate attempt is
charged, so pages sharing a failing Flate stream no longer re-inflate it (1.9 GB from 25 KB); page
content handed out is charged to a 512 MiB per-document budget (`_PDF_MAX_CONTENT`). yaml mappings
and flat-toml dotted keys are linear again (`tests/parse_scaling.cyr`, a CI step). ⚠ Invalid input
that parsed now refuses, by name (the user's decisions at the audit): a duplicate JSON key in every
parser (`bayan_json_parse` returns 0), a malformed or out-of-range number in the streaming parser and
a leading zero in both, non-canonical base64 (new `bayan_base64_last_error()`). json's parsers read
through bounds-checked slices (cyrius 6.7.18 D1), so ⚠ bayan needs stdlib `slice`, and its
duplicate-key set and both toml key indexes hash with the per-process seed, so ⚠ stdlib `hashseed`
too (the flat toml sublib included). New harness
`tests/json_parsers.fcyr`. Floor 6.7.9.

Before it, **1.11.0** — a minor, the roadmap's 1.11.0 slot whole; pin unchanged at **6.7.16**.
**`bayan_toml_v_parse`**: TOML 1.0.0 into json's value tree (ADR 0013), strict: it accepts and
refuses what Python's `tomllib` does and builds the tree it builds, checked on 3,494 vectors
regenerated in CI and 384,384 more in a scratch differential (0 disagreements). A date or time is a
string holding its text, and `bayan_toml_v_datetime_kind` says which kind. Where the tree cannot
follow, bayan refuses: an integer past i64, nesting past 128, bytes that are not UTF-8. The flat
parser's two subset edges have answers in the tree. A key index keeps it O(n), gated by
`tests/toml_scaling.cyr`. New module `src/toml_tree.cyr`, new sublib `bayan-toml-tree` (dtoa, json,
toml_tree); `bayan-toml` stays flat. **The flat lookups name their key type** (ADR 0014): 16
`_by_cstr` / `_by_str` lookups; the 8 bare names and 5 aliases are deprecated forwarders with the
same answers (null keys now 0, not a fault). Floor 6.7.9, checked there.

Before it, **1.10.0** — a minor, the roadmap's 1.10.0 slot whole; pin **6.7.12 → 6.7.16**. **The public names
are typed** (ADR 0012): the 99 public constants are `const` and the 32 public predicates, with their
12 `_compat` aliases, return `: bool`. The roadmap's lists, by spelling, said 86 and 27; the 13
constants (`PTAG_*`, `U256_SIZE`, `JSON_PAIR_SIZE`, `JV_SIZE`) and 5 predicates (`_eq` ×4,
`bayan_pdf_winansi_ok`) they missed are typed too. No value and no answer changed. ⚠ `&NAME`,
assigning one and declaring one yourself stop compiling, and a second copy of the toml or bigint
module in one program is now refused, as json, pdf and markdown already were (architecture note
002). No integer use of a predicate's answer stops compiling on 6.7.16. A `static` CI step keeps the
next name typed. Floor 6.7.9, checked there.

Before it, **1.9.0** — a minor, the roadmap's 1.9.0 slot whole; pin unchanged at **6.7.12**.
**`bayan_markdown_*`**: CommonMark 0.31.2 to a node tree of its own (ADR 0010) and the tree to
HTML, with GFM's tables, task lists, strikethrough and autolinks, and `[[wiki links]]`, each behind
a flag (`MD_EXT_*`). Raw HTML is text and a `javascript:`-class URL is dropped from the HTML (ADR
0011); nesting is capped at 128; every refused allocation returns 0. 665 vectors from the
CommonMark and GFM specs and cmark's and cmark-gfm's tests (every spec example but the 72 that pass
raw HTML through), regenerated in CI; 94,584 documents agree with commonmark.js 0.31.2. ⚠ bayan now
needs the stdlib's `unicode` modules (the bundles' `# Requires` blocks carry them). Floor 6.7.9.

Before it, **1.8.0** — a minor, the roadmap's 1.8.0 slot whole; pin unchanged at **6.7.12**. **yaml decodes its
quoted scalars in the parser** (ADR 0009's reasoning): double quotes take YAML 1.2's escapes,
single quotes `''`, in values, keys and flow elements, and every quote scan agrees on where a
quoted region ends (`_yp_qend`). Until now bodies were verbatim, `"x\" # y"` lost ` # y"` to the
comment stripper, and `"say \"hi\""` and `'it''s'` were refused. Unknown, short and non-hex
escapes, code points past U+10FFFF and surrogates are refused. 3,429 vectors from PyYAML, regenerated
in CI. **cyml reads CRLF lines** (Known gap 17): CR LF ends a marker or `---` line, so a CRLF file
has its entries; the 1.7.0 line reference, extended to CR, agreed on 2,265,694 prefixes (x86_64,
aarch64). Floor 6.7.9.

Before it, **1.7.1** — a patch, the roadmap's 1.7.1 slot whole; pin unchanged at **6.7.12**. csv returns 0 on
every refused allocation (Known gap 16). Each function answered a refusal differently before:
`bayan_csv_parse_line` returned the fields it had so far (a short row), `bayan_csv_escape` stored
through address 0, `bayan_csv_write_line` handed a refused escape's 0 to `strlen`, and a refused vec
growth ended the process. Every allocation now goes through `default_alloc()`, and a sweep refuses
each allocation point alone (22 in a parse of 18 fields, 10 in a write). Thirteen mutants each fail
it. Public API: unchanged; no answer to any input changed. Floor 6.7.9.

Before it, **1.7.0** — a minor, the roadmap's 1.7.0 slot whole: four outputs that were silently wrong, each its
own CHANGELOG entry, and what a consumer should re-check is in that entry's header. **csv** reads
and writes what Python's `csv` module does: a trailing empty field, CRLF records, CR forcing quotes,
text after a closing quote kept in its field (4,835 oracle vectors, regenerated in CI).
**`bayan_json_build`** writes valid JSON with the parsed values: a flat pair records its kind
(`JSON_K_*`, `bayan_json_pair_kind`, `bayan_json_pair_new_kind(_a)`; the pair is 24 bytes), and a
22,000-document round trip through Python's `json` agreed with every one. **cyml** markers and `---`
delimiters are whole lines wherever they fall: adjacent markers are two entries, and a `---` after a
blank first line, right after or right before a marker, or as a last line with no newline is a
delimiter. A line-by-line reference agreed on 1,960,742 prefixes (x86_64 and aarch64). Pin stays
6.7.12, floor 6.7.9.

Before it, **1.6.2** — a patch, the roadmap's 1.6.2 slot whole; pin unchanged at **6.7.12**. On aarch64,
`bayan_u128_divmod` (and `_div`, `_mod`, `_diveq`, `_modeq`) by a divisor below 2^64 runs two-digit
Algorithm D over `udiv` in one asm block, the routine 1.5.10's mulmod block uses, now keeping the
quotient too. Until 1.6.2 it took 128 shift-subtract rounds: **644–707×** a plain 64-bit division under
qemu-aarch64 then, **7.3–7.9×** now (x86's two-`div` path: 6.5×). Answers unchanged: 298 new oracle
rows aimed at both digits' correction steps and `rhat == 2^32` exits, and a 1,000,000-division
differential against 1.6.1 on aarch64, 0 differences. `tests/mulmod_speed.cyr` gains divmod rows (red
on 1.6.1), and `scripts/check-arch-arms.py` a `FN:asm` mode CI runs on divmod. Public API: unchanged.
A divisor of 2^64 or more stays bit-serial on every target, and cx stays on the loop.

Before it, **1.6.1** — a patch, the roadmap's 1.6.1 slot whole; pin **6.7.11 → 6.7.12**. cyml's three `---`
searches hop line to line, as the marker scan has since 1.6.0 (the new private `_cyml_next_delim`):
a single-entry document with a 200-line header parses in **0.40×** 1.6.0's time and
`bayan_cyml_split` runs in 0.25×. A differential of 7,811,233 parses and splits against the 1.6.0
module found 0 differences (x86_64, and aarch64 under qemu). `bayan_cyml_parse` returns **0** on a
refused allocation (it faulted), and `bayan_cyml_parse_file_r` an `Err` (it faulted, exited or gave
`Ok(0)`), proved by an every-allocation-point refusal sweep. Also: the nine flag loops are `loop`,
the `u128` shift comment says what `>>` does, CI refuses every route to the vendored `lib/bayan.cyr`
(`scripts/vendored-fold-guard.sh`), and ADRs 0005–0009 record the carve, the aliases, the sublibs,
yaml-into-json's-tree and decode-in-the-parser. Two delimiter answers a fix would change are pinned
and moved to 1.7.0. Public API: unchanged. The floor stays **6.7.9** (checked there).

Before it, **1.6.0** opened the 1.6 line; pin **6.7.9 → 6.7.11**. `bayan_cyml_parse` takes **0.39×** 1.5.14's
time. From 1.5.1 its two passes (count the markers, then fill exactly) each tested every byte for an
`[[entries]]` marker, a call per byte, twice. bannermanor measured `font_load_file` ~45% slower from
bayan 1.5.2. The new private `_cyml_next_entries` walks to each newline and compares the marker only
there. A differential of 4,601,648 parses against the 1.5.14 parser found 0 differences (x86_64, and
aarch64 under qemu), and a `tests/bayan.tcyr` group pins the scan from every offset of 13 documents.
`tests/bayan.bcyr` gains a CYML row. Public API: unchanged. The floor stays **6.7.9** (checked
there). The roadmap now lists only open work, in release slots 1.6.1 to 1.12.0. The 6.6.6 by-value
`Str` analysis moved from the roadmap to `docs/architecture/001`, the first architecture note.

Before it, **1.5.14** — a patch; pin **6.7.5 → 6.7.9**. `bayan_f64_parse` delegates to the stdlib's
`f64_parse_n(s, n)` (public from cyrius 6.7.9; its core is the port of bayan's own parser that
cyrius 6.6.13 took) and keeps only its lenient front — any n/N start is NaN, any i/I start ±Inf —
on its side (B-4). The parser-only `_d_*` tiers and the exact-power table are gone: `src/dtoa.cyr`
933 → 463 lines, `dist/bayan.cyr` −18,745 bytes. Proved bit-identical to 1.5.13 by a differential
over 1,145,999 strings in four modes (span + digits after, NUL-terminated, span at a PROT_NONE
page, span cut mid-number) — 0 mismatches. ⚠ **bayan now needs stdlib `math`**: the bundles'
`# Requires` blocks and the json / yaml / base `.deps` sidecars carry it; a consumer with a
hand-written include list adds `lib/math.cyr` before `lib/bayan.cyr`. The sources and `dist/`
need cyrius ≥ 6.7.9. Parse cost rose (the stdlib core decodes its cached powers from hex text on
every call): tier 1 +30%, tier 2 +41%, tier 3 +6–9% (see [`benchmarks.md`](../benchmarks.md)).

Before it, **1.5.13** — a patch for the cyrius 6.7.5 stdlib wave (W2); pin **6.6.18 → 6.7.5**. Three TOML
refusal fixes, each with an every-allocation-point sweep: `bayan_toml_escape(_a)` returns 0 on a
refused buffer (was an empty default-allocator string, B-1); `bayan_toml_inline_parse_a` checks its
vecs, joined keys, pairs and pushes, and `_toml_join_parts_a` stays on its allocator (B-2);
`bayan_toml_parse` returns 0 on every default-allocator refusal instead of exiting or faulting (B-3).
`_D_DEC_CAP` / `_JP_STATE_SIZE` / `_PDF_STATE_SIZE` are `const` and size their 16 stack buffers, so
the sources need cyrius ≥ 6.7.2.

Before it, **1.5.12** — a patch for the cyrius 6.6.18 sibling regeneration wave; pin **6.6.12 → 6.6.18**, no
source change. `dist/` regenerated by the 6.6.18 distlib: each `.deps` sidecar is exactly the leaves
the compile-verify fixpoint proves (the base drops `tagged`, `assert`, `bench`: 13 → 10), and every
bundle opens with a compile-verified `# Requires` block, so `include "dist/bayan.cyr"` alone compiles
(pinned by `tests/bayan_raw_include.tcyr`). The deprecated json lookups' rows moved from
`tests/bayan.tcyr` to `tests/deprecated_lookup.cyr`, built with exact expected warnings by
`scripts/deprecated-lookup.sh` — 6.6.16 made `#deprecated` warn through `&fn`.

Before it, **1.5.11** — a patch cut for cyrius 6.6.13 (tag it BEFORE cyrius 6.6.13, which folds
`dist/bayan.cyr`); pin unchanged at 6.6.12. Three fixes:

- **`bayan_pdf_use_font` sets its font key from the NUL-terminated buffer**, kept on the PdfFont
  (now 40 bytes), instead of `str_data(name)` — cyrius 6.6.13 warns on a Str's data pointer passed
  to a `: cstring` parameter in every build that includes bayan or TLS. Output byte-identical.
- **A refused TOML string decode is a failure.** `_toml_unescape_span_a` (and the multi-line CRLF
  copy) returned an empty / raw default-allocator Str on a refusal, reported as a parsed value;
  they return 0, and `bayan_toml_parse` / `toml_parse`, `bayan_toml_inline_parse(_a)` and
  `bayan_toml_unescape(_a)` return 0 on it — `bayan_toml_parse_file_r` returns `Err(TomlIoErr)`.
- **The f64 tables' first use is race-free on aarch64**: a 0 → 1 → 2 claim and publish, the
  shape sigil 3.13.6 gave its initialisers.

Before it, **1.5.10** — a patch that closes all three open issues (archived with resolution banners) and
moves the pin to cyrius 6.6.12:

- **`bayan_json_parse` returns the right pairs.** A nested value is one value (its raw span,
  closer kinds matched); TAB/CR end a bare value; malformed input stops the parse at the first
  defect instead of pairing a key with another key's bytes; a refused allocation returns 0. This
  changes answers for VALID input too (nested values, trailing `\r`, nesting past 128), which is
  why the CHANGELOG leads with a banner.
- **aarch64 `bayan_u64_mulmod` is one asm block** (~600× → 1–2× a plain `(a*b)%m` under qemu).
  Fixing it found two more wrong answers in the same functions: mulmod returned 0 on cx, and
  powmod returned 1 for every exponent ≥ 2^63. CI runs aarch64 for the first time.
- **`bayan_json_v_obj_get` is deprecated** in favour of `_by_cstr` / `_by_str`, which state the key
  type by name ([ADR 0004](../adr/0004-json-lookup-states-its-key-type-by-name.md)). The remaining
  diagnostic gap is cyrius's, filed there as
  `docs/development/issues/2026-10-01-str-cstring-diagnostic-misses-call-results.md`.

**Two lessons worth keeping.**

- **Review found what the filings did not.** Both 2026-09-30 filings came with a tested patch. The
  adversarial review of each still found a live defect of the filed class that the patch left open
  (`{"a":"b":2}` gave a = `b`; `{"GBP":0.7:9}` gave GBP = 0.7), and fixing mulmod surfaced two
  wrong answers nobody had reported. A tested patch is evidence, not a verdict.
- **A target CI cannot build needs a structural gate.** The cx arm of mulmod was dead on both CI
  targets, and the release toolchain of the time had no `cycc_cx`, so no test could see it.
  `scripts/check-arch-arms.py` applies the conditionals as each target would instead — and it is
  red on 1.5.9 twice over (cx has no arm; aarch64 has no hardware arm).

Before it, **1.5.9** — a patch, from cyrius 6.6.12 bite B13: `bayan_base64_encode` returns 0 when its output
alloc is refused (it stored through 0 and died of SIGSEGV), `bayan_toml_array_parse_a` returns 0
on any allocator refusal instead of loading through a refused vec or handing back a short one, the
toolchain pin moves to 6.6.11, and the CI coverage floor goes back to 100 (6.6.11's `cyrius
coverage` excludes `main`; 501/501). Before it, **1.5.8** — a patch: toolchain pin 6.6.9, the stale `callptr` comment in `src/pdf.cyr`
corrected, and the issue archive/link moves (see CHANGELOG). Before it, **1.5.7** — **the f64 parser is correctly rounded for every input.** prakash
reported that ~2 in 10⁵ doubles did not survive `bayan_f64_to_json →
bayan_f64_from_json`
([2026-09-22](issues/archived/2026-09-22-prakash-f64-parse-double-rounding-at-midpoint.md)).
The DiyFp tier rounded its 64 approximate bits a second time and read
`low == halfway` as a real tie. Measured against Python, the parser also got
~1 in 10³ arbitrary decimals wrong, and three defect classes the report did not
cover turned up: the 20th+ digit discarded, `[2⁻¹⁰⁷⁵, 2⁻¹⁰⁷⁴)` flushed to 0,
and the exact overflow tie read as DBL_MAX. Now **0 wrong of 884,093**
oracle-checked inputs.

The shape of the fix is recorded in
[ADR-0003](../adr/0003-f64-parse-exact-fallback-not-eisel-lemire.md). Tier 2
answers only outside an explicit ±16 error window (derived bound < 5.01,
measured maximum 3.25). Everything else goes to an exact decimal tier (Go
strconv's `decimal`, on the caller's stack). **Fixing only `low == halfway`
would have left 936 wrong answers** in a 390,000-input near-midpoint sample.

**Two lessons worth keeping.**

- **The fixture was the right kind and the wrong size, so volume was not the
  fix.** `f64.vec` has a Python oracle and 328 lines, which gives it about a
  0.7% chance of holding one failure at a 2×10⁻⁵ rate. `f64parse.vec` has
  7,736 lines aimed at midpoints, and the old parser gets 355 of them wrong.
- **Measuring the report found more than the report.** Three of the four defect
  classes fixed here were not in it. They surfaced only because the parser was
  measured against an oracle across input classes (subnormal seam, > 19 digits,
  overflow seam), rather than only on the reported repro.

Toolchain **6.6.2 → 6.6.6** in the same release. The one lint failure was the
`pdf.cyr:6126` deferral the roadmap predicted. `tests/pdf_flate.tcyr` is green,
and it was green on the released 6.6.0 too: 1.5.5's RED came from a
pre-release snapshot (Known gaps #2).

Before that: **1.5.6** — toolchain 6.6.0 → 6.6.2, no source change. **1.5.5** —
migrated to the cyrius 6.6.0 `Result`/`Option`/`Either` value form: a payload
variant is a register pair, so a consumer receiving one of the three `_r`
loaders' Results must bind both halves. The dangerous shape was the
hand-rolled `load64(r + 8)` payload read, which still compiles and now
dereferences a plain value. All six were found by grep, not by the build.

Before that: **1.5.4** — **the seven structural TOML gaps, closed.** 1.5.3 fixed what a
value *decodes to*; 1.5.4 fixes where a pair *lands*: quoted keys, dotted keys
naming a table, inline tables, empty tables, duplicate keys, the value-kind
record, and trimmed header names. `cyml`'s last two fixed read caps went with
them, so there are no fixed read caps left in `src/`.

Four of those changes move data — the root table is always `sections[0]`, an
empty table is emitted, a dotted key names a table, and a duplicate resolves to
the LAST value — and the pair struct is 24 bytes rather than 16. The CHANGELOG
leads with a banner.

**The scoping is the part worth keeping.** 1.5.3 filed these seven as "wants its
own release" without asking, which was a scoping decision presented as a
technical one and wrong twice over: the report was a repair request, and the
call belonged to the maintainer. The four decisions here that move data or
change a struct were put to the maintainer before any of them was written.

Verification: 918 asserts (from 839), 1,494 oracle vectors (from 1,476, now
including 18 STRUCTURAL records that check where a pair landed rather than what
it decoded to), 466/466 reference coverage, and ten mutations — one per gap fix
— each confirmed to turn the suite red.

Before that: **1.5.3** — **the TOML parser was returning wrong values, and had
been since 1.0.0.** mneme reported it
([2026-08-22](issues/archived/2026-08-22-mneme-toml-basic-strings-not-unescaped.md)):
basic-string escapes were never decoded, so `"say \"hi\""` came back with its
backslashes. Measuring that properly turned up nine more defects of the same
shape, one of them worse than anything reported — **there was no `'...'` branch
at all**, so every single-line literal string bayan has ever parsed came back
wearing its quotes.

Three things about this release are worth keeping.

- **It had to be fixed in the parser, not in an accessor.** The report offered
  a `bayan_toml_unescape` a caller applies afterwards. That cannot work: by then
  the string kind is gone, and a basic string decodes where a literal string
  must not. The information only exists where the quote is.
- **The suite was green the whole time.** Every TOML assertion in it had been
  written by reading bayan's output and writing it down. `tests/fixtures/toml/
  strings.vec` — 1,476 vectors from Python's `tomllib` — is the durable fix, and
  it is the third module to need that lesson taught (after `bayan_u256_mul` at
  1.5.1 and `bayan_u64_mulmod` at 1.5.2).
- **The fix shipped a memory-safety bug of its own for a few hours.** The new
  escaped-quote rule in the array capture had no bound and read one byte past a
  document ending in `a = ["x\`. Tests green, vectors green; an adversarial
  review of the fix caught it. Ten mutations were then run against the finished
  work — two of them survived both test layers, and closing those gaps found
  that the hand-written test for the *reported* multi-line defect could not
  actually detect the bug it was written for.

**Two CI gates were also proved to be reporting less than they claimed.**
`scripts/consumer-check.sh` and `ci.yml`'s build/test steps matched
`grep '^warning:'`, and cyrius prints the first warning *concatenated onto the
compile line*. So warning #1 was invisible, and a build whose only diagnostic
was one warning passed. That had been hiding half of a real under-declaration
in the sublib sidecars for months. Same family as the `lint`-always-exits-0 and
`cyrfmt`-reads-only-argv[1] traps below: the gate ran, and proved less than it
said.

Before that: 1.5.2 closed the reference-coverage gap (51% → 100%) and found
`bayan_u64_mulmod` killing the process; 1.5.1 was the P-1 security sweep (20
confirmed defects, two heap overflows, a 125 GB memory blowup); 1.5.0 added
`bayan_pdf_*`; 1.4.2 was toolchain + CI; 1.4.1 armed the Str→cstring
diagnostic; 1.4.0 completed the `_a` JSON surface. Carved from cyrius stdlib at
1.0.0.

## Toolchain

- **1.11.12 moved the pin 6.8.7 → 6.8.8**, both released. `lib/` is the 6.8.8 slot's, file for file, which is the tag's (129 files,
  `deps --verify`: 129 verified; none is new), synced in an isolated home. The 1.11.11 sources needed no change, and `distlib
  --all` left `dist/` byte-identical, before the new code went in. None of what 6.8.8 changes for a program meets bayan: it has no
  `?`, no struct, no `#inline` function, no literal stored in a `Str`, and sets no `CYRIUS_IR`. **The optimized build** (`CYRIUS_RELEASE=1`) gives
  the plain build's answers in the suite, the fuzz harnesses (under poison too), the cost checks and the slice traps, and
  CI runs the first two in it. No workaround for an older compiler is left in `src/`. One thing stands there for an older
  stdlib: `src/pdf.cyr`'s `_pdfw_putc`, which `lib/str.cyr` has as `str_builder_putc_a` from 6.7.21. It goes when the floor is
  raised past 6.7.20.
- **1.11.11 moved the pin 6.8.6 → 6.8.7**, both released. `lib/` is the 6.8.7 slot's, file for file (129 files, `deps
  --verify`: 129 verified; none is new), synced in an isolated home. The 1.11.10 sources needed no change, and `distlib --all`
  left `dist/` byte-identical, before the division went in. None of what 6.8.7 changes for a program meets bayan: no test
  loses its `assert_summary()`, no function ends without the value its caller reads, and bayan declares no struct. The new
  code gives the same answers on 6.8.6, without a warning.
- **1.11.10 moved the pin 6.8.1 → 6.8.6**, both released. `lib/` is the 6.8.6 slot's, file for file, which is the tag's (129
  files, `deps --verify`: 129 verified; `sbi`, `thread_chan` and `utf16` are new), synced in an isolated home. The 1.11.9
  sources passed the suite, the fuzz harnesses and the coverage floor on it unchanged, and `distlib --all` left `dist/`
  byte-identical. One CI step went red: from 6.8.6 `cyrius build` runs the dead-code pass by default, so a step that
  judges what dead code carries says `CYRIUS_DCE=0`. **riscv64**: `cycc_riscv64` is in the x86_64 Linux archive, and every
  module compiles with it.
- **1.11.9 moved the pin 6.8.0 → 6.8.1**, both released. `lib/` is the 6.8.1 slot's, file for file (126 files, `deps
  --verify`: 126 verified; `lib/syscalls_riscv64_linux.cyr` is new), synced in an isolated home. The 1.11.8 sources passed
  the suite, the fuzz harnesses and the coverage floor on it unchanged, and `distlib --all` left `dist/` byte-identical, before
  any change went in. **On 6.7.15** a program over each bundle compiles without a warning and is 1.11.8's byte for byte
  (x86_64 and aarch64). **riscv64**: 6.8.1's archive has no compiler for it, and `cycc_riscv64` built from its tag refuses
  the full bundle and `bayan-u128` by name ("EW128_ACCI is not written") and anything that reaches the float code.
- **1.11.8 moved the pin 6.7.23 → 6.8.0**, both released. `lib/` is the 6.8.0 slot's, file for file (125 files, `deps
  --verify`: 125 verified; the slot's `SOURCE_COMMIT` is the tag's), synced in an isolated home. The 1.11.7 sources passed
  every `ci.yml` step on it unchanged, and `distlib --all` left `dist/` byte-identical, before any fix went in. **On 6.7.15**
  (the oldest slot this box holds) the bundles compile without a warning and the suite fails the seven files 1.11.7 fails
  there, with the same counts: the buffers 6.7.21's stdlib gives back, and the floats 6.7.20 reads.
- **1.11.7 moved the pin 6.7.21 → 6.7.23**, both released. `lib/` is the 6.7.23 slot's, file for file (124 files,
  `deps --verify`: 124 verified), synced in an isolated home. `distlib --all` lists `str` earlier in six
  sidecars, the same leaves. `tests/dtoa.fcyr` calls a private stdlib function that gained a parameter.
- **1.11.6 kept the pin** at 6.7.21, the released cyrius. The `lib/` snapshot and `cyrius.lock` are
  1.11.5's (`deps --verify`: 116 verified; `lib/` equals the 6.7.21 slot's, file for file).
  `distlib --all` regenerated `dist/`; no sidecar changed. cyrius 6.7.22 vendors `dist/bayan.cyr` and
  `dist/bayan-pdf.cyr` side by side.
- **1.11.5 moved the pin 6.7.20 → 6.7.21**, ahead of cyrius 6.7.21's tag, as 1.11.4 did for 6.7.20:
  cyrius 6.7.21 folds 1.11.5 from its release commit, so cyrius ships first and 1.11.5 is tagged
  after it. `lib/` and `dist/` come from the 6.7.21 tree as it stood in cyrius's release lane (its
  tools built from that tree, stamped 6.7.21, into an isolated home, never the live store):
  `cyrius lib sync --full --relock`, `deps`, `deps --verify` (116 verified), `lib/` byte-identical
  to that tree's `lib/`; `distlib --all` regenerated `dist/`. Every `ci.yml` job ran on that
  toolchain through cyrius's `sibci`. cyrius 6.7.21's other lanes change more of `lib/` (sigil
  3.14.7 among them) before its tag: re-sync and relock against the release, as 1.11.4's second
  commit did. **Floor**: the bundles still compile on 6.7.9; the buffers a growth outgrows are given
  back only on 6.7.21 (on 6.7.20 the new row fails 10 assertions, measured).
- **1.11.4 moved the pin 6.7.18 → 6.7.20**, ahead of cyrius 6.7.20's tag: cyrius 6.7.20 folds 1.11.4
  from its release commit, so cyrius ships first and 1.11.4 is tagged after it. `lib/` and `dist/` come
  from the 6.7.20 tree as it stood in cyrius's release lane (its tools built from that tree into an
  isolated home, never the live store): `cyrius lib sync --full --relock`, `deps`, `deps --verify`
  (114 verified), `lib/` byte-identical to that tree's `lib/`; `distlib --all` regenerated `dist/`.
  Every `ci.yml` job ran on that toolchain through cyrius's `sibci` (an isolated `git archive` copy).
  If cyrius 6.7.20's `lib/` moves before its tag, re-sync and relock against the release. **Floor**:
  the bundles still compile on 6.7.9; a TOML float whose exponent is past 999,999 reads right only on
  6.7.20 (6.7.19's stdlib misreads the eight new rows, measured).
- **1.11.3 kept the pin.** The `lib/` snapshot is 1.11.2's. `dist/` was regenerated by the 6.7.18
  **release**, installed through `install.sh` into an isolated home (SHA-256 and Ed25519 verified; its
  `cycc`, `cycc_aarch64`, CLI, `cyrfmt` and `cyrlint` are the local install's, byte for byte), and every
  `ci.yml` job ran on it, each in its own fresh tree. **Floor 6.7.9** re-checked on that release: build
  warning-free, smoke 42, all 20 test files, the u256 and u128 files built by its aarch64 compiler and
  run under qemu, and the shipped bundles compile there with `--no-deps`. Its own `distlib --check` calls
  two bundles stale, for the place of one `include` in their `# Requires` blocks; both orders compile.
- **Cyrius pin**: `6.7.18`, bumped at 1.11.2 from `6.7.16` (`cyrius.cyml [package].cyrius`):
  `cyrius lib sync --full --relock`, then `deps` and `deps --verify` (113 verified); 37 files changed,
  among them 6.7.18's fold of bayan 1.11.1 into `lib/bayan.cyr`, which nothing reaches. `lib/` is
  byte-identical to the 6.7.18 **release** (installed through `install.sh` into an isolated home,
  SHA-256 and Ed25519 signature verified; its `cycc`, `cycc_aarch64`, CLI, `cyrfmt` and `cyrlint` are
  identical to the local install, whose `SOURCE_COMMIT` says the tree matches the tag). The 1.11.1
  sources built warning-free and passed all 6 test files on 6.7.18 before any fix went in. Every
  `ci.yml` job ran in its own fresh tree on that release at 1.11.2 (the fmtf regeneration step, which
  needs cargo and the crates, ran on its own with the local cargo, offline). **Floor 6.7.9**
  re-checked at 1.11.2 on the 6.7.9 release in an isolated home: build warning-free, smoke 42, all 13
  test files, the u128 vectors and `tests/u128_fastpath.tcyr` built by 6.7.9's aarch64 compiler and
  run under qemu (0 wrong), and 6.7.9's `distlib --all --check` accepts the 6.7.18-generated bundles.
  Before it: `6.7.16`, bumped at 1.10.0 from `6.7.12`:
  `cyrius lib sync --full --relock`, then `deps` and `deps --verify` (113 verified); 34 files changed,
  and `lib/` is byte-identical to the 6.7.16 **release** (installed through `install.sh` into an
  isolated home, SHA-256 and Ed25519 signature verified; its compilers, CLI, `cyrfmt`, `cyrlint` and
  `cybs` are identical to the local install). The 1.9.0 sources passed every x86_64, static and dist
  gate on 6.7.16 unchanged. Every `ci.yml` job ran in its own fresh tree on that release at 1.10.0:
  all six green. A fresh home has no trusted `cyrsign`, so `install.sh` skips the signature check
  there ("signature check skipped"); put an existing `cyrsign` on `PATH` for the install and it
  verifies. **Floor 6.7.9** re-checked at 1.10.0 on the 6.7.9 release, the same way as at 1.6.2
  below. Before it: `6.7.12`, bumped at 1.6.1 from `6.7.11`;
  `lib/` re-vendored by `cyrius lib sync --full --relock`: 113 files, 0 differ against the 6.7.12
  snapshot (installed from the tag, `97abbfec`; its `SOURCE_COMMIT` records that the tree matches
  the tag), `cyrius.lock` 113 entries (`cyrius deps --verify`: 113 verified). **On 6.7.12, `cyrius
  deps` alone refuses to re-lock** while `lib/` holds files its resolve did not vendor, and names
  `lib sync --full`, so a bump now runs `lib sync --full --relock` first, then `deps` and
  `deps --verify`. **Minimum toolchain for the sources and `dist/`: 6.7.9** (`f64_parse_n`; 6.7.2 for
  `const` before it). Re-checked at 1.6.2 in a scratch copy pinned to 6.7.9 with its `lib/`: build
  and all 6 test files warning-free, smoke 42, the u128 vectors 0 wrong when 6.7.9's aarch64
  compiler builds the new divmod block, and 6.7.9's `distlib --all --check` accepts the
  6.7.12-generated bundles (at 1.6.1 the same, less the aarch64 vectors). Every `ci.yml` job also ran at 1.6.1 in its own fresh tree on the 6.7.12
  **release** (installed through `install.sh` into an isolated home; checksum and signature
  verified): all six green, and the release's `distlib` regenerates `dist/` byte-identical. At 1.6.0
  it moved `6.7.9` → `6.7.11` with `cyrius deps` then `lib sync
  --full --relock`, checked the same way. At 1.5.14 it moved `6.7.5` → `6.7.9` the same way. At 1.5.13 it moved `6.6.18` → `6.7.5` the same way. At 1.5.12 it moved
  `6.6.12` → `6.6.18` the same way. At 1.5.10 it moved `6.6.11` → `6.6.12`: `lib/` re-vendored by `cyrius deps` then `cyrius lib sync
  --full` (22 files changed); `diff -rq` against the **6.6.12 release tarball**'s
  `lib/` (sha256 checked against the release's `.sha256`): 111 files, 0 differ.
  Every gate was green on the unchanged 1.5.9 source under 6.6.12 before any fix
  went in; the bump itself needed no source change.
- **`cyrius.lock` exists from 1.5.10.** Since 6.6.9 `cyrius deps` writes a
  stdlib-only project's first lock, and the bump wrote one (111 entries). `deps`
  locks BEFORE `lib sync --full` refreshes the non-leaf files, so 14 entries were
  stale until `cyrius deps --relock`; order matters on every bump: `deps`, `lib
  sync --full`, `deps --relock`, `deps --verify`. CI verifies the committed lock
  before resolving and requires resolving to change nothing.
- **`bin/` differs from the release more than it used to.** At 6.6.12 the local
  `cyrius` wrapper and `cybs` differ from the tarball's, `ci.sh` is absent locally,
  and the local tree carries `cycc-native-aarch64`, `cycc_cx`, `cyrius-repl.sh` and
  `dlopen-helper.c`, which the release does not; `cycc` is identical. (At 6.6.6
  the wrapper was identical.) So every 1.5.10 gate and the `dist/` regeneration
  ran on the release toolchain in an isolated `CYRIUS_HOME` — the recipe under CI
  below. **The 6.6.12 release had no `cycc_cx`**, so cx could be compiled only with a
  local install, not in CI (shipped from 6.7.12, known gap 12).

  **Verify by comparing the trees, not by trusting the sync's exit code.** At
  1.4.0 a green `cyrius lib sync --full` still left five files behind.
- **Pin history**: 6.4.68 → 6.5.4 (1.4.0) → 6.5.16 (commit `97a3476`,
  2026-08-10, **undocumented**) → 6.5.28 (1.4.2) → 6.5.33 (1.5.0) → 6.5.36
  (1.5.3) → 6.6.0 (1.5.5) → 6.6.2 (1.5.6) → 6.6.6 (1.5.7) → 6.6.9 (1.5.8) → 6.6.11 (1.5.9)
  → 6.6.12 (1.5.10) → 6.6.18 (1.5.12) → 6.7.5 (1.5.13) → 6.7.9 (1.5.14) → 6.7.11 (1.6.0)
  → 6.7.12 (1.6.1) → 6.7.16 (1.10.0) → 6.7.18 (1.11.2) → 6.7.20 (1.11.4) → 6.7.21 (1.11.5)
  → 6.7.23 (1.11.7) → 6.8.0 (1.11.8) → 6.8.1 (1.11.9) → 6.8.6 (1.11.10)
  → 6.8.7 (1.11.11) → 6.8.8 (1.11.12).
- **Caveat on the local snapshot — still live.** `~/.cyrius/versions/<pin>/lib`
  on a machine that also develops cyrius can carry unreleased in-flight edits at
  the same version number: at 6.5.28 its `freelist.cyr` had been edited in place
  with `.29` work. Settle it against the **release tarball**, always.

## Source

Eight data/big-integer modules carved byte-identical from cyrius stdlib
(public functions prefixed `bayan_`), plus greenfield modules written
in-repo: `yaml` (1.2.0 — parses into json's value tree, so it must sit after
`json.cyr` in bundle order), `pdf` (1.5.0 — cross-dep-free, so its position
is convention rather than necessity), `pdf_flow` (1.11.2 — the flow and table layer, after
`pdf.cyr`), `markdown` (1.9.0 — its own tree; it needs only its generated entity table,
`markdown_entities.cyr`, and from 1.11.2 its generated Unicode tables, `markdown_unicode.cyr`,
before it), `toml_tree` (1.11.0 — strict TOML into json's value tree; after `json.cyr`, sharing
nothing with `toml.cyr`) and `tz` (1.11.2 — from darshini 1.8.3; references no other module).
Re-measured from the tree 2027-01-01 (1.11.12); `json`, `toml_tree` and `cyml` are the modules changed since 1.11.11:

| Module | Lines | Public fns | Canonical prefix |
|--------|-------|-----------|------------------|
| `src/pdf.cyr` | 13559 | 168 | `bayan_pdf_*` |
| `src/markdown.cyr` | 3460 | 27 | `bayan_markdown_*` |
| `src/json.cyr` | 3375 | 93 | `bayan_json_*` |
| `src/toml.cyr` | 1958 | 45 | `bayan_toml_*` |
| `src/toml_tree.cyr` | 1668 | 17 | `bayan_toml_v_*` |
| `src/dtoa.cyr` | 1146 | 7 | `bayan_f64_*` / `bayan_f32_*` |
| `src/yaml.cyr` | 1491 | 15 | `bayan_yaml_*` |
| `src/u128.cyr` | 1083 | 35 | `bayan_u128_*` / `bayan_u64_*` |
| `src/tz.cyr` | 944 | 14 | `bayan_tz_*` |
| `src/cyml.cyr` | 1007 | 24 | `bayan_cyml_*` |
| `src/pdf_flow.cyr` | 780 | 21 | `bayan_pdf_flow_*` / `bayan_pdf_table_*` |
| `src/bigint.cyr` | 480 | 20 | `bayan_u256_*` |
| `src/base64.cyr` | 414 | 15 | `bayan_base64_*` / `bayan_base64url_*` |
| `src/csv.cyr` | 270 | 6 | `bayan_csv_*` |
| `src/markdown_unicode.cyr` | 137 | 0 | generated (`scripts/gen-md-unicode.py`): markdown's class and fold tables |
| `src/markdown_entities.cyr` | 51 | 0 | generated (`scripts/gen-md-entities.py`): the 2,125 HTML5 entities |

1.11.12 grew `toml_tree` 1,278 → 1,668 lines and `cyml` 834 → 1,007 (the writers and the comment that says what they write) and
`json` 3,309 → 3,375 (the three calls for a place, and the span in the one exit of `_jp_parse_value_a`).

1.11.3 grew `pdf` 11,553 → 13,454 lines (the budgets, the object-stream table, the run leaves of a
CMap, the memos, the undo of a half-written operator), `yaml` 1,089 → 1,493 and `cyml` 716 → 833 (the
allocator threaded through, every request checked), `json` 3,059 → 3,298 and `pdf_flow` 586 → 780.

1.11.2 grew `pdf` 9,668 → 11,553 lines (the `_pdft_` TrueType reader and subsetter, the `_pdfr_`
font handles, the write gate), `json` 2,594 → 3,059 (the string scan, serde's numbers, the options,
the serializer's runs), `dtoa` 463 → 1,142 (the four serde / Display printers on their bignum) and
`base64` 236 → 358 (the `_a` and `_into` forms); `tz`, `pdf_flow` and `markdown_unicode` are new.

`toml` has gone 17 -> 21 -> **33** public functions across 1.5.3 and 1.5.4,
and roughly tripled in size. 1.5.3 added the escape decoder, the literal-string
parser and the rewritten multi-line scanner; 1.5.4 added the key-path scanner,
the extracted value dispatch, the inline-table accessor and the value-kind
record. A good deal of the growth is comment recording *why*, because most of
the defects both releases fixed were invisible to every test that existed.

`dtoa` grew 573 -> **889** lines at 1.5.7 with no new public function: the
exact decimal tier (`_d_dec_*`, `_d_exact`), the error-window rounding, and
the derivation of the window in the comment that sets it. It shrank 933 ->
**463** at 1.5.14, when that parser — by then the stdlib's own copy in
`lib/math.cyr` — became what `bayan_f64_parse` calls; what remains is Grisu2
(`bayan_f64_to_json`), its table, and the lenient parse front.

`u128` grew 692 -> **818** lines at 1.6.2 with no new public function: the aarch64 divmod
block and the proof in its comment, as 1.5.10's mulmod block did before it (567 -> 688). 1.11.11
adds riscv64's two blocks (866 -> **1083**), whose comments lean on those proofs.

`json` grew 1922 -> **2153** lines and 69 -> **71** public functions at 1.5.10:
the flat parser's four scanners and its header contract, `bayan_json_parse_a`,
and `bayan_json_v_obj_get_by_cstr` (the bare `bayan_json_v_obj_get` is now a
deprecated forwarder). `u128` grew 567 -> **688**: the aarch64 asm block and the
proof in its comment.

**Allocator-threaded surface: 98 public functions whose name ends in `_a`** at 1.11.12, counted from the
tree (`grep -c '^fn bayan_.*_a('`), the writers' four and the date's among them. 94 at 1.11.3: 10 more than 1.11.2's 84 (yaml 3, csv 3, cyml 2, json and tz 1
each). This file said 73 for 1.11.2, which was short. 56 at 1.9.0 — pdf 26, json 17, toml 7, markdown 3, cyml 2, yaml 1 (the 52
this file gave at 1.8.0 missed 1.7.0's `bayan_json_pair_new_kind_a`). (Measured. The "21" this file carried
from 1.4.0 predated pdf's entire `_a` surface and was stale for three releases;
that is the hazard of writing a count into a file nobody re-measures.) The JSON
value API is complete end to end — construct, mutate, parse and serialize. A consumer can run a whole parse → mutate → serialize cycle on an
arena and measure **0 bytes** of global-bump growth; the assertion that pins
this is mutation-verified.

- `src/_compat.cyr` — 155 back-compat aliases (legacy names → `bayan_*`; 1.11.2 added darshini's
  `tz_init` and `tz_offset`; yaml and the 1.5.3 toml escape helpers are new API, no aliases).
- `dist/bayan.cyr` — **17,737**-line bundle at 1.11.12, every module but `pdf.cyr` and `pdf_flow.cyr` (ADR 0019),
  regenerated by 6.8.8's distlib (17,108 at 1.11.11, 16,891 at 1.11.9 and 1.11.10, 16,883 at 1.11.8, 16,859 at 1.11.7, 16,855 at 1.11.6, 31,098 at 1.11.5 with them, 31,107 at 1.11.3, 27,814 at 1.11.2, 23,019 at
  1.11.1, 22,475 at 1.11.0, 21,104 at 1.10.0, 21,076 at 1.9.0, 17,664 at 1.8.0, 17,459 at 1.7.1, 17,446 at 1.7.0, 17,272 at 1.6.2, 17,146 at 1.6.1, 17,117 at 1.6.0, 17,098 at 1.5.14, 17,567 at 1.5.13),
  regenerated via `cyrius distlib --all` at 1.11.0 on the 6.7.16 pin (a second run is byte-identical). This is the artifact folded into
  `cyrius/lib/bayan.cyr`, with `dist/bayan-pdf.cyr` beside it as `cyrius/lib/bayan-pdf.cyr` from cyrius
  6.7.22. Measured on 6.7.21, x86_64, `--no-deps`, no dead-code pass: a program that only includes it is
  475,552 bytes (714,976 with 1.11.5's); with `bayan-pdf` too, in either order, 714,976.
- `dist/bayan-<format>.cyr` — per-format sublibs, each `cyrius distlib <name>`-
  generated and compile-verified self-contained, with a `.deps` stdlib-leaf
  sidecar. Canonical `bayan_*` names only. Every sidecar is complete:
  `scripts/consumer-check.sh` builds all 12 bundles from their declared leaves
  alone, and goes red when a needed one is deleted (checked at 1.5.7). Lines and
  leaf counts below are measured at 1.11.12 (6.8.8's distlib); the base bundle
  declares 13 (1.5.14 added `math`, 1.11.1 `slice` and `hashseed`; 1.11.2 dropped the `unicode`
  family 1.9.0 had added, so no bundle includes a `lib/unicode` file, and CI refuses one that does).

  | Sublib | Lines | Stdlib leaves |
  |---|---|---|
  | `bayan-pdf`    | 14360 | 8 (`pdf.cyr` and, from 1.11.2, `pdf_flow.cyr` — no `json.cyr`, no `dtoa.cyr`; `syscalls` joined at 1.11.3; the only bundle with either from 1.11.6) |
  | `bayan-toml-tree` | 6218 | 13 (1.11.0; carries `dtoa.cyr` and `json.cyr`, not `toml.cyr`) |
  | `bayan-yaml`   | 6041 | 13 (carries `json.cyr` — shared value tree / parser state) |
  | `bayan-json`   | 4547 | 13 |
  | `bayan-markdown` | 3669 | 5 (carries `markdown_entities.cyr` and `markdown_unicode.cyr`; no `unicode` from 1.11.2) |
  | `bayan-toml`   | 1976 | 8 |
  | `bayan-u128`   | 1094 | 1 |
  | `bayan-tz`     | 958 | 4 (1.11.2; syscalls, alloc, string, io) |
  | `bayan-cyml`   | 1023 | 6 |
  | `bayan-bigint` | 492 | 2 |
  | `bayan-base64` | 425 | 1 |
  | `bayan-csv`    | 283 | 3 |

  `bayan-toml` and `bayan-cyml` stopped listing `fmt` at 1.5.7, and that is
  correct: cyrius 6.6.6's `lib/io.cyr` includes `fmt.cyr` itself, so the `io`
  leaf brings it. The json/yaml/pdf sidecars dropped `tagged` at 1.5.6 for the
  same kind of reason.

## Tests

**1.11.12: 22 test files** (21 before), 4,589 assertions, and **11 fuzz harnesses** (10), all green on 6.8.8 on x86_64, plain and
in an optimized build, and on aarch64 and riscv64 under qemu. New:

- `tests/toml_build.tcyr` — **118**: the TOML writer's shape and each refusal by exact bytes, every byte below 128 at each place of the
  word that the scan reads, 128 and 129 levels of tables, lists, tables in lists and inline tables, a tree that holds itself,
  and each request refused alone. The expected texts are written by hand and checked with `tomllib`, not copied from the writer.
- `tests/write.fcyr` — 200,000 random trees (one in four with a planted defect) and 400,000 CYML documents, written, read back and
  written again. Each document that is refused is written all the same, and has to read as another one: no refusal is needless.
- `tests/toml_build_oracle.cyr` with `scripts/toml-build-oracle.py` — CI's oracle for the writer: 20,000 random trees a run, read
  by Python's `tomllib`.
- Grown: `json_serde` 200 → 282 (the place of a value and of a name), `yaml_cyml_base64` 201 → 269 (the CYML writer), a property in
  `json_parsers.fcyr` (the place of 720,000 values), and seven rows in `toml_scaling.cyr` for the writer.

73 mutants of the new code, each red in one of these. A review of the plan's prototype had found two defects that its own harness
did not see, a changed header that came back as an entry's and an entry without a body that got one; both have rows now.

**1.11.11: the same 21 test files** (4,321 assertions) and **10 fuzz harnesses**, all green on 6.8.7 on x86_64, and on aarch64 and
riscv64 under qemu. CI's riscv64 job runs `tests/mulmod_speed.cyr` too: 2.1–2.5× (mulmod) and 5.6–5.7× (divmod) the floor on an
Orange Pi RV2, about 2× and 8× under qemu, limit 50; 1.11.10 is over it in all 6 rows (411–450× and 475–545×).
`u128_fastpath` 7 → 10: divmod by a divisor of every width, 1 to 64 bits, against a bit-by-bit reference, with q and r
written over a and b. `u128.vec` has 786 rows more: every normalising shift (its divisors had 36 of the 64 widths, its moduli
28), and rows whose first digit is right only when the correction's comparison reads its low half. A mutation pass over the
153 encoded words (336 mutants) asked for the last ones; aarch64's mulmod had the same gap. The 31 that still survive change
no answer: the two tests kept for fidelity, one of mulmod's two reductions, its first back-edge, unsigned compares of numbers
below 2^63, and a shift search that stops one bit short, which costs a correction more and is exact all the same. Not in the tree: 321,220 divisions and 289,923 mulmods, all equal to Python's answers and to 1.11.10's, under qemu
and on the board.

**1.11.10: the same 21 test files** (4,318 assertions) and **10 fuzz harnesses**, all green on 6.8.6 on x86_64, and on aarch64 and
riscv64 under qemu, the last in a CI job of its own. No test file changed. `tests/mulmod_speed.cyr` is over its limit in all 6
rows on riscv64 (591–658× under qemu), so that job does not run it.

**1.11.9: the same 21 test files** (4,318 assertions) and **10 fuzz harnesses**, all green on 6.8.1 on x86_64 and on aarch64
under qemu. New: `check-arch-arms.py`'s `FN:fence` mode and its CI step. **riscv64, by hand** (no CI job can build it yet), with
a trial build of cyrius 6.8.2's riscv64 backend: the 20 `.tcyr` files and the 10 harnesses pass under qemu, and the 20 files on
an Orange Pi RV2; `tests/mulmod_speed.cyr` is over its limit in all 6 rows (473–513× there, 613–686× under qemu).

**1.11.8: the same 21 test files** (4,318 assertions) and **10 fuzz harnesses**, all green on 6.8.0 on x86_64 and on aarch64
under qemu, and new `tests/pdf_scaling.cyr`: PDF text extraction on files that name one long object many times (a glyph name, an
`/Encoding`, a `/DecodeParms`), by `tests/parse_scaling.cyr`'s method; 0.9–1.1 measured, 6.8–8.0 on 1.11.7, limit 3.0.
Grown: `pdf_text` 190 → 237, `pdf_reader` 172 → 184, `pdf_writer` 385 → 388, `toml_conformance` 87 → 99, `markdown` 90 → 94;
`parse_scaling` has two rows of quotes. The rest is budgets, checked by counts with the budget preset, not by time.

**1.11.7: the same 21 test files** (4,240 assertions) and **10 fuzz harnesses**, all green on 6.7.23. `markdown.tcyr`
gains 12 rows (90): strict UTF-8 in labels, emphasis and autolinks, and a letter of Unicode 18.0.0.

**1.11.6: the same 21 test files** and **10 fuzz harnesses**, with the same assertion counts, all green on
6.7.21 on x86_64 and on aarch64 under qemu. New: `scripts/bundle-split.sh` (CI's `dist` and `aarch64` jobs): what
the full bundle and `bayan-pdf` declare, and programs that include both in each order and `bayan-pdf`
alone. `tz`, `yaml_cyml_base64` and `deprecated_lookup` mirror the full bundle and so no longer include
`src/pdf.cyr`, which none of them used: `_compat.cyr` forwards no name to PDF.

**1.11.5: 21 test files** (20 before) and **10 fuzz harnesses**, all green on the 6.7.21 release lane's
toolchain on x86_64 and on aarch64 under qemu, the harnesses under `--poison=ab` too. New:
`tests/grow_frees_once.tcyr` — **55**: each growth of a vec or a builder (json, toml tree, yaml, csv,
the PDF writer and text) through an allocator that knows every block it granted and through
`poison_allocator()`: none freed twice (19 rows fail on 1.11.4 with 6.7.21), none kept (10 fail on
1.11.5 with 6.7.20). Tightened: `pdf_writer` 388 → 385 (the three `>= 0` rows the `== 0` ones
subsume) and `pdf_flow` 176 (a refusal keeps nothing, where one block was allowed); the csv, toml-tree
and `get_sections` refusal sweeps swap the realloc slot too. The flat parse's refusal of a member it
cannot read (a30): `bayan.tcyr` 2,137 → 2,178, `json_serde` 199 → 200, `json_hardening` 99 → 107
(89 + 10 + 9 fail with the refusals answering the pairs so far).

**1.11.3: 20 test files** (13 before) and **10 fuzz harnesses** (9), all green on 6.7.18 on x86_64 and on
aarch64 under qemu, the harnesses under `--poison=ab` too, and the test files on the 6.7.9 floor. Every
fix of the release was reverted alone and turned a row red, or is named in its track's notes as a change
of cost only. New:

- `tests/pdf_reader.tcyr` — **172**: files built byte by byte: the budgets, failures kept, nesting, null
  and undefined entries, revisions, refused allocations (each request of three documents).
- `tests/pdf_text.tcyr` — **190**: extraction, CMaps and their runs, glyph names, Form XObjects, operand
  scratch, the subsets' shared outlines, under an allocator that checks both ends of every block.
- `tests/json_hardening.tcyr` — **99**; `tests/yaml_cyml_base64.tcyr` — **201**; `tests/markdown.tcyr` —
  **78**; `tests/u256.tcyr` — **16** (479 oracle rows of eight operations).
- `tests/toml_conformance.tcyr` — **83**: 153,732 documents from small grammars against digests of
  `tomllib`'s answers, which `scripts/gen-toml-tree-vectors.py --sums` prints and CI compares.
- `tests/yaml_cyml.fcyr`: 30,000 documents through yaml, cyml, csv and base64, at a PROT_NONE page on
  both sides.
- Grown: `pdf_writer` 228 → 388, `pdf_flow` 99 → 176, `tz` 147 → 179, `json_serde` 175 → 199;
  `json_parsers.fcyr` also runs every document with the options on.

**1.11.2: 13 test files** (6 before) and **9 fuzz harnesses** (6), all green on 6.7.18 on x86_64 and
on aarch64 under qemu; the test files are green on x86_64 on the 6.7.9 floor too. New, each with its track's guards mutation-tested:

- `tests/json_serde.tcyr` — **175 asserts**: strings (all 32 control bytes and every malformed UTF-8
  shape, at every offset of a word-scanned run, tree / stream / flat), serde_json's numbers (u64,
  past-u64, −0, overflow, underflow, u64-to-double ties), the stream's events, source spans, yaml's
  unchanged numbers, `JSON_OPT_KEEP_DUPLICATES` and the counts, the caller's nesting cap and its
  ceiling, the builders and file readers under each refused allocation point (the default
  allocator swapped for a refusing one), and the serializer's runs against the per-byte loop.
- `tests/base64_alloc.tcyr` — **51**: the `_a` and `_into` forms against the originals, refusals
  alike, small buffers, nothing from the global heap, and a refused `_a` decode giving back.
- `tests/u128_fastpath.tcyr` — **7**: mulmod's fast path and guarded path (21,573 triples) and
  powmod (4,573) against a 128-bit reference; under qemu it holds the aarch64 arm.
- `tests/fmtf.tcyr` — **40**, over 25,837 vectors from serde_json 1.0.154 and Rust 1.100
  (`tests/fixtures/numeric/fmtf64.vec`, `fmtf32.vec`); `tests/fmtf.fcyr` (440,000 values, no
  oracle: read back, shortest, the tie rules); `tests/fmtf.bcyr`.
- `tests/tz.tcyr` — **147**; `tests/tz.fcyr` (120,000 hostile TZif files and TZ strings at a
  PROT_NONE page).
- `tests/pdf_writer.tcyr` — **228** (gaps 1–4: the write gate, wrap_fit, TrueType load and subset,
  font sets, the substitute); `tests/pdf_flow.tcyr` — **99** (every page read back, each line
  inside the margins); `tests/pdf_font.fcyr` (6,000 mutated fonts in CI).
- `tests/md_unicode_parity.cyr` — a CI program: markdown's tables against `lib/unicode` for every
  code point and 41,348,160 decoder inputs. `tests/bundle_footprint.cyr` — a CI program: a JSON-only
  program on the full bundle keeps its writable segment under 128 KiB.

- `tests/bayan.tcyr` — **2,137 asserts and 103 `#assert`s, green** @1.11.2 on x86_64 (2,134 and 99 @1.11.1, 1,987 @1.11.0, 1,889 @1.10.0, 1,781 @1.9.0, 1,656 @1.8.0, 1,611 @1.7.1, 1,601 @1.7.0, 1,553 @1.6.1 and 1.6.2, 1,514 @1.6.0, 1,489 @1.5.14, 1,476 @1.5.13, 1,460 @1.5.12, 1,472 @1.5.11 — 12 deprecated-lookup
  rows moved to `tests/deprecated_lookup.cyr` at 1.5.12 — 1,437 @1.5.10, 1,281 @1.5.9, 1,271 @1.5.8, 962 before the 1.5.8 alias rows). base64, u128, alias parity, the
  json value/streaming parsers and their depth caps, toml, yaml, the 1.3.0
  Str-entry dispatch regression, the 1.4.0 `_a` block, the 1.5.0 pdf block, the
  1.5.1 sweep guards, the 1.5.2 coverage additions.

  **1.11.0 adds** (+104, and moves 6 alias rows to `tests/deprecated_lookup.cyr`), five groups: the
  TOML tree (a manifest walked with json's accessors, every value form and date kind, reserved words
  cleared), its two subset-edge answers, 13 refusals by message and byte offset plus the ctx path,
  the depth cap lowered and the tree outliving its source, every one of a 40-key document's 150+
  allocations refused alone, and the 16 typed flat lookups. Part of a 28-mutant pass (26 caught, 2
  equivalent, one of them dead code since removed).

  **1.10.0 adds** (+108, and 99 compile-time), three typed-name groups: an `#assert` per public
  constant of its 1.9.0 value (an `#assert` is a const context, so a name back to `var` fails the
  build); `switch`es over `JTAG_*` and `MD_K_*` and a stack u256 sized by `U256_SIZE`; each of the 44
  bool functions passed to a `b: bool` parameter for a true and a false answer (the first true rows
  for `bayan_pdf_is_encrypted` and `bayan_pdf_stream_is_image`); and five integer uses of an answer.
  12 mutants, each caught.

  **1.9.0 adds** (+125), seven markdown groups: the tree and every accessor (on the right kind,
  the wrong one and 0); pinned HTML (escaping, percent-encoding, entities and near-miss names, the
  `language-` class, BOM, NUL, CR / CR LF, the first of five definitions winning, nested links, the
  two list-looseness defects the commonmark.js differential found); raw HTML as text and each
  dangerous URL; each GFM flag alone and together; wiki links; both sides of the 128 cap in blocks
  and in emphasis; and the refusal sweep, each of a parse's 222 allocations and a render's 5 refused
  alone. Part of a 29-mutant pass (28 caught, 1 equivalent).

  **1.6.1 added** (+39), two cyml groups. (1) The `---` searches (+29): a copy of 1.6.0's per-byte
  `_cyml_is_delim` is the reference, and from every offset of every prefix of 10 documents (and two
  fonts) `_cyml_next_delim` must return its first yes, or `len`: 26,461 offsets. Parse and split
  results are pinned with 1.6.0's values (the group passes on the 1.6.0 module), including the two
  kept answers roadmapped for 1.7.0 (Known gap 15). Six mutants each fail it. (2) Refusals (+10):
  toml's 1.5.13 lever, the default allocator's alloc slot swapped for one that refuses only the
  k-th request. Every k of three parses (1, 3 and 6 requests) returns 0, and every k of a 12-request
  `bayan_cyml_parse_file_r` load is an `Err`. Thirteen mutants each fail it.

  **1.6.0 added** (+25): the cyml marker scan. A copy of 1.5.14's per-byte `_cyml_is_entries` is the
  reference: from every offset of every document, `_cyml_next_entries` must return the copy's first
  yes, or `len`. That is 54,803 offsets: the issue repro's 12 documents plus adjacent markers after
  the first line, each at every prefix length, and two font-shaped documents of 95 and 300 entries.
  Their parse results are pinned with 1.5.14's values (the group passes on the 1.5.14 parser). Four
  mutants of the scan each fail it.

  **1.5.14 adds** (+13): the f64 parse front — `null`, a bare `n` / `i`, signed and spaced
  `NaN` / `In` / `Infinity` against the strict stdlib entry (`f64_parse_n` says 0 where bayan says
  NaN / ±Inf), spans that end before the letter, and three span rows (`2.57,` at n = 3, a tie inside
  the span and above it read whole). Every value is also what 1.5.13 returned (the differential).

  **1.5.13 adds** (+16): the TOML refusal rows — `escape_a` with its buffer or its Str refused
  and `escape` under `ALLOC_MAX = 128` (+4); `inline_parse_a` on a 17-pair fixture with each
  allocation point refused alone through an nth-refusing allocator, plus a check that every request
  goes through the allocator handed in (+6); `bayan_toml_parse` on a 24-section document with each
  default-allocator request refused alone through the swapped alloc slot (+6). Without the fixes the
  two sweeps die of SIGSEGV.

  **1.5.11 adds** (+35): the pdf font key on both paths (+7), and the TOML refused-decode rows
  (+28 — `unescape_a`, `inline_parse_a` with only the unescape refused for a value and a quoted
  key, `bayan_toml_parse` under `ALLOC_MAX = 128` for four string shapes, two quoted header names
  and a refused header-segment push plus a control, and `parse_file_r` with only the decode
  refused → `Err`; 11 rows fail on the 1.5.10 parser).

  **1.5.10 adds** (+156): the flat JSON parser's groups (+120 — the 2026-09-30
  issue's 16 documents against exact pair lists, nested spans and kind matching,
  the depth cap at 127/128 and with the cap lowered and raised, every byte through
  the scanners' five byte classes, what may follow a value, and each of a 17-member
  parse's 54 allocation points refused ALONE through a one-shot allocator); the
  typed JSON lookups (+29 — `_by_cstr`/`_by_str` agreement, the first of a repeated
  key, null keys, and the deprecated names pinned through `&fn` + `fncall2`, a shape
  that does not warn, so the suite needs no warning allowance); and u64 (+7 — an
  edge grid and random triples for mulmod, powmod with exponents ≥ 2^63). Each
  new rule was mutation-checked (59 flat-parser mutants; the asm block's
  correction steps, csel, `stur`, `umulh` and both `b.lo` exits; the deprecation
  gates); the survivors are documented equivalent instructions or orders.

  **1.5.7 adds the f64 parse group** (+43): the 27 vectors from the prakash
  issue, each checked as the literal string and through the emitter, plus
  pins for the three defect classes the measurement found and two through
  the JSON decoder. **37 of the 43 are red on the old parser**, and the other
  6 are boundary controls that bracket a defect from the side the old parser
  already got right.

  **1.5.4 adds seven more groups** — quoted keys, dotted keys, inline tables,
  empty tables, duplicates, value kinds, header names, plus one for cyml's
  removed read caps. **1.5.3 added seven toml groups** (up from 749 asserts at 1.5.2): basic-string
  escapes, single-line literal strings, multi-line conformance, array-element
  escape rules, the public escape/unescape helpers, and the value arms
  (comments, CRLF, keyless lines, document-swallowing). Plus a **truncation
  property test**: eight documents cut at every length, asserting no key, value
  or section name reaches past its source buffer — the guard for the
  memory-safety bug the fix itself introduced.

  **Mutation-verified, both releases.** Ten mutations at 1.5.3 and ten more at
  1.5.4, one per fix, each turns the suite red — including two run against the
  structural vectors specifically, to check the new records bite rather than
  merely run. At 1.5.3 two mutations did not fail at first: the delimiter-run
  rule and the escaped-quote rule in the multi-line scan **mask each other** on
  the reported input, so the test written for the filed repro passed with
  either one removed. A test that cannot fail is a test that has stopped being
  a test.
- `tests/vectors.tcyr` — **oracle-driven, expected values from Python** and, for markdown, from the
  upstream suites. **3,494 TOML tree vectors** (1.11.0, `tree.vec`: `tomllib`'s tree or refusal for
  hand-written documents per rule, 800 random documents over a small key alphabet, 800 mutations
  of them and the string vectors' documents; 2,114 parse, 1,380 are refused). **665 markdown vectors** (1.9.0: 580 CommonMark 0.31.2 spec examples, 23 GFM 0.29
  extension examples, 25 of cmark-gfm's extension tests, 22 of cmark's regression tests and 15 of
  cmark-gfm's, from `tests/fixtures/markdown/upstream/`, verbatim and SHA-256-pinned), the 597
  CommonMark rows without `[[` run again with wiki links on. **3,429 YAML vectors**
  (1.8.0: 1,991 values, 676 keys, 681 flow elements, 81 refused documents) from PyYAML. **4,835 CSV vectors**
  (1.7.0: 3,993 parse, 619 write, 223 escape) from Python's `csv` module, and:
  **13,843** u128 checks (12,651 before 1.6.2 added 298 divmod rows, four checks each: 86 aimed at
  each digit's one and two corrections, estimates of 2^32 or more and `rhat` exits, 32 constructed
  to exit at `rhat == 2^32` exactly, and 180 at the divisor and quotient boundaries; 12,334 before
  1.5.10 added 317 rows: 79 mulmod rows
  aimed at the Algorithm-D correction steps, 56 CONSTRUCTED to leave each
  correction loop at `rhat == 2^32` exactly, 32 powmod rows over 64-bit moduli
  and 150 with exponents ≥ 2^63), 656 f64 round-trip checks, **7,736 f64 parse vectors**
  (`f64parse.vec`, new at 1.5.7), and **1,494 TOML vectors** from `tomllib`
  (1,476 string + **18 structural**, the latter new at 1.5.4). A string vector
  can only see what a value decodes to; a structural one carries a table name
  and a key and checks WHERE the pair landed, which is what quoted keys, dotted
  keys and header trimming are all about.

  `f64parse.vec` is aimed, not sampled. Its lines are midpoints cut to 16–19
  digits, full-length exact ties ±1 past their last digit, inputs past the
  exact tier's 800-digit buffer, and the subnormal and overflow seams. The
  pre-1.5.7 parser gets 355 of them wrong, while `f64.vec`'s 328 shortest-repr
  strings stayed green on it throughout.

  Duplicate keys are deliberately absent: `tomllib` rejects the document
  outright, so there is no oracle answer and last-wins is bayan policy, pinned
  by hand where the reasoning sits next to the assertion. Kept in its own file so machine-generated checks do
  not swamp the hand-written assertion counts; **13 asserts**, green.
  Regenerate with `scripts/gen-numeric-vectors.py` and
  `scripts/gen-toml-vectors.py`; CI requires every regenerated file
  (`u128.vec`, `f64.vec`, `f64parse.vec`, `strings.vec`) to be byte-identical.
- `tests/dtoa_init.tcyr` — **new at 1.5.11**, **12 asserts**: the f64 tables' one-time build. The
  claim/publish protocol rows, then 8 threads held at a start word and released together into
  their FIRST parse and format, each answer equal to the answer after publication. Its own file
  because it must be the process's first use of the tables. From 1.5.14 only the format reads a
  bayan table (the parses go to the stdlib's `f64_parse_n`, whose tables are literals); the parse
  rows stay as cross-thread agreement rows. A race is a probability: it pins that
  the protocol completes and agrees with itself (300× green on a Pi; the 1.5.10 code did not show
  the race in 300 Pi runs either).
- `tests/pdf_flate.tcyr` — the compression path, isolated because it is the
  only test that pulls in `lib/sankoch.cyr`. **61 asserts, green** (19 before 1.11.1, which added
  the CYRIUS-2026-0045 rows, the page-content budget's, inflate's and deflate's attempt buffers
  going back under an allocator that frees, and an empty Flate stage's own buffer, on PDFs it
  builds in the test).
- `tests/mulmod_speed.cyr` — **new at 1.5.10**, run by its own CI step on
  x86_64 and under qemu-aarch64: per-call mulmod cost against a plain `(a*b)%m`
  call in the same process, failing above 50×. It sees a fall back to a bit-serial
  loop (~600×), not x86's ~13× hardware-divide wide path. Timing stays out of the
  deterministic suite. **1.6.2 adds three divmod rows** (31-, 62- and 64-bit
  divisors under a 128-bit dividend): 644–707× on aarch64 at 1.6.1, so the
  program exits 3 there; 7.3–7.9× at 1.6.2, and 6.5× on x86.
- `tests/pdf_fixture.cyr` — writes a representative document for CI to run
  through `scripts/pdfcheck.py`. The writer's real gate: the assertions cannot
  see a byte-accounting bug, and an independent strict parser can.
- `tests/bayan.fcyr` — a real fuzz harness. **671 inputs, 219 of which still
  parse, 269 page walks** — re-measured at 1.5.3 by instrumenting a copy and
  running it. The 576/183/245 this file carried since 1.5.0 was stale on all
  three counts; `cyrius fuzz` prints only `fuzz: ok`, so nothing in the tree
  reports these numbers and nothing would have caught the drift. Note honestly
  what it did NOT catch: the `/Length` overflow that segfaulted the reader
  survived it, because byte-flipping a corpus never produces a near-i64-max
  integer.
- `tests/dtoa.fcyr` — **new at 1.5.7**, the f64 parser at a volume no fixture
  holds. 2×10⁶ `to_json → parse` round-trips at the prakash report's seed
  (uniform finite doubles; |x| ≈ 1e-16..1e16), plus 200,000 random decimals
  where the tiered parser must agree with the exact tier alone. That checks
  every tier-2 answer against an independent algorithm without Python. The
  old parser fails 31 of the round-trips. ~8 s, most of it the emitter. From
  1.5.14 the exact tier it calls is `lib/math.cyr`'s `_f64p_exact` (the stdlib's
  copy of the former `_d_exact`; internal to cyrius, so a rename there stops this
  harness compiling, loudly).
- `tests/json.fcyr` — **new at 1.5.10**, the flat JSON parser: 40,000 valid,
  120,000 damaged and 40,000 random documents. Every key is followed by its own
  `:`, every value lies in the source, and the pair list equals an independent
  reader of the documented grammar (and, for valid documents, the generator's
  spans and the tree parser's members). Every document, and every prefix of eight
  edge documents, is also parsed flush against a PROT_NONE page, so a one-byte
  read past the end faults — six over-read mutants passed both suites without it.
  ~2.5 s.
- `tests/json_parsers.fcyr` — **new at 1.11.1**: the tree, streaming and flat JSON parsers over
  60,000 mutants of 14 seeds (truncations, byte edits, repeated and swapped spans, boundary numbers,
  a repeated first member, wraps 126–129 deep). The two descents agree, a tree round-trips, the flat
  parser returns an accepted object's members, and every answer is the same at a PROT_NONE page and
  inside a buffer whose bytes past the input would change it. `<binary> N` replays one iteration.
  ~2 s; green plain, `--poison`, `--poison=ab`, `--bounds`. `tests/json.fcyr` gained property (f) and
  a REPEATED corpus at 1.11.1 (duplicate keys refuse).
- `tests/parse_scaling.cyr` — **new at 1.11.1**, its own CI step on x86_64 and qemu-aarch64:
  yaml mapping keys, the json tree / flat / stream object keys and flat-toml dotted keys at two sizes
  8× apart, failing above 3.0 (yaml and flat toml measured 7.1–7.7 at 1.11.0, 1.0 now). 1.11.8 adds a run of
  quotes in a flat-toml array, parsed and split (7.6–8.1 on 1.11.7, 0.9 now).
- `tests/pdf_scaling.cyr` — **new at 1.11.8**, its own CI step on x86_64 and qemu-aarch64; see 1.11.8's entry
  at the head of this section.
- `tests/json_slice_trap.cyr` — **new at 1.11.1**, its own CI step: each mode reads past the input
  through one of json's readers and must trap (exit 134, "slice bounds violation").
- `tests/markdown.fcyr` — **new at 1.9.0**: 25,028 parses a run of generated, edited, edge
  (every prefix of 16), deep (120–135 levels) and pathological documents, each from a page whose
  next page is PROT_NONE; the HTML must be well formed (every `<` one of the renderer's tags,
  nesting), a second parse from another address must agree, and one in eight is reparsed with an
  allocation refused. 4 s on x86_64, 44 s under qemu-aarch64.
- `tests/toml.fcyr` — **new at 1.11.0**: 120,343 parses (18,597 accepted) of token soup, random
  statements and their damage, every prefix of 15 edge documents, and nesting at 120–135 levels by
  four routes, each against a PROT_NONE page; a second parse builds an equal tree, the tree is clean
  (flags cleared, no duplicate key, no level past 128), one in eight is reparsed with an allocation
  refused. ~1 s.
- `tests/toml_scaling.cyr` — **new at 1.11.0**, run by its own CI step on x86_64 and under
  qemu-aarch64: eight families (root keys, tables, array-of-tables elements, dotted keys, sub-table
  headers, array values, inline-table keys, string escapes) at two sizes 8× apart; 0.8–1.0 measured,
  limit 3.0. A constant hash in the key index fails it.
- `tests/markdown_scaling.cyr` — **new at 1.9.0**, run by its own CI step on x86_64 and under
  qemu-aarch64, as `tests/mulmod_speed.cyr` is: six of cmark's pathological families timed at two
  sizes, failing when the time ratio over the input ratio passes 3 (0.5–1.1 measured; the emphasis
  bound and the backtick memo removed, 5.8–7.9).
- `tests/bayan.bcyr` — real benchmarks, including one f64-parse row per tier
  (1.5.7), two cyml rows: a 95-entry font (1.6.0) and one entry with a 200-line
  header (1.6.1), which is nearly all `---` search, and three markdown rows (1.9.0:
  a 5.4 KB note with GFM, parse ~0.6 ms and render ~0.13 ms on x86_64, through an
  arena reset between documents), and two toml rows (1.11.0: a 3.1 KB Cargo-shaped manifest, ~100 µs
  through the tree parser, ~30 µs through the flat one). Results in [`benchmarks.md`](../benchmarks.md).
- `src/main.cyr` — full-bundle compile smoke (exits 42).

### Coverage

`cyrius coverage` — **662/662 fns (100%)** at 1.11.12, 15/15 files, gated at `--min 100`
(648 before its 14; re-measured at 1.11.3 on 6.7.18, which adds ten; 638 at 1.11.2; 560 at 1.11.0 on 6.7.16, which adds toml_tree's 11 and the 16 typed lookups; at 1.10.0 on 6.7.16, which adds no function; at 1.9.0 on 6.7.12, which adds markdown's 27; at 1.6.1 on 6.7.12, where the private delimiter helpers come and go uncounted; at 1.6.0 on 6.7.11, and at 1.5.14 on 6.7.9 — removing the private `_d_*` parser fns changes nothing here, the
counter counts public fns; at 1.5.10 on 6.6.12, whose counter matches whole references and
excludes `main`; 1.5.10 adds `bayan_json_parse_a` and
`bayan_json_v_obj_get_by_cstr`).

**It is reference coverage.** A function being called is not a function being
correct — and 1.5.3 is the sharpest available demonstration: `src/toml.cyr` sat
at 100% reference coverage through 1.5.2 while returning wrong values from ten
distinct defects. The oracle vectors and the mutation-verified regression
guards are what check answers.

## CI

`.github/workflows/ci.yml` is the gate; `release.yml` calls it via
`workflow_call` and needs all of it before publishing. Since 1.5.10 it is
**parallel jobs** (it was one 32-step job), seven since 1.11.10, each installing the pin through
`.github/actions/setup-cyrius` (which fails on pin drift):

| job | gates |
|---|---|
| `toolchain` | version consistency · `cyrius.lock` verifies · `cyrius deps` changes nothing · `lib/` == the pinned snapshot |
| `static` | format · lint · include audit · nothing reaches the vendored fold (1.6.1) · pdf naming hazards · no `*_by` base beside a typed lookup (every one from 1.11.0) · typed public names: constants `const`, predicates `: bool` (1.10.0) · mulmod and divmod arch arms (divmod 1.6.2; as riscv64 too from 1.11.9) · the f64 table's fence (1.11.9) |
| `x86_64` | build · smoke 42 · suite and fuzz, plain, in an optimized build (1.11.12) and under allocator poison (1.11.3) · bench · `coverage --min 100` · mulmod and divmod cost · markdown cost (1.9.0) · toml tree cost (1.11.0) · pdf text extraction cost (1.11.8) · markdown's Unicode tables against `lib/unicode` (1.11.2) |
| `aarch64` | cross-built, run under qemu: build + smoke · suite · all fuzz harnesses · bench · mulmod and divmod cost · markdown cost (1.9.0) · toml tree cost (1.11.0) · pdf text extraction cost (1.11.8) · the Unicode tables (1.11.2) · pdf output byte-identical to x86_64's · the full bundle and `bayan-pdf` side by side (1.11.6) |
| `riscv64` | 1.11.10: the `aarch64` job's steps, cross-built and run under qemu; with the mulmod and divmod cost from 1.11.11 |
| `oracles` | pdf writer through `pdfcheck.py` · pdfcheck's text against bayan's reader's (1.11.2) · the test fonts regenerate (1.11.2) · fixture polarity · font metrics (+ regeneration where groff exists) · the PDF glyph-name table (1.11.3) · numeric (u256 from 1.11.3), TOML, CSV (1.7.0), YAML (1.8.0), markdown (1.9.0), TOML tree (1.11.0) and fmtf (1.11.2, cargo) vectors regenerate · `tomllib` reads what the TOML writer writes (1.11.12) · the markdown entity (1.9.0) and Unicode (1.11.2) tables regenerate · tz against GNU date and zdump (1.11.2) |
| `dist` | `distlib --check` · regeneration changes nothing · consumer-check, each bundle from its sidecar alone (1.11.3), incl. the deprecation gate · the full bundle and `bayan-pdf` share no name and run side by side (1.11.6) · the raw include · no bundle includes `lib/unicode`, and a JSON-only program's writable segment stays under 128 KiB (1.11.2; built without the dead-code pass, and beside one that must fail, from 1.11.8; with `CYRIUS_DCE=0` for that from 1.11.10) |

Only `toolchain` runs `cyrius deps`; the other jobs build the committed `lib/`,
which `toolchain` proves resolving would not change. Every build/test/fuzz/bench
goes through `scripts/no-warnings.sh` (exit status AND any `warning:`). The
aarch64 track takes the longest (~3 min of qemu fuzzing) and runs beside the
rest. It cross-builds rather than using a native `ubuntu-24.04-arm` runner
because the aarch64-linux release tarball ships no `cyrius` CLI, `cyrfmt` or
`cyrlint` (6.6.12).

Properties worth remembering when editing it:

- **Regenerate `dist/` with the PINNED toolchain — the release tarball, not
  whatever `~/.cyrius` happens to hold.** Install the release into an isolated
  home:

  ```sh
  curl -sfLO https://github.com/MacCracken/cyrius/releases/download/<pin>/cyrius-<pin>-x86_64-linux.tar.gz
  tar xzf cyrius-<pin>-x86_64-linux.tar.gz
  H=/tmp/cy<pin>; mkdir -p "$H/versions/<pin>"
  cp -R cyrius-<pin>-x86_64-linux/bin cyrius-<pin>-x86_64-linux/lib "$H/versions/<pin>/"
  ln -sfn "$H/versions/<pin>/bin" "$H/bin"; ln -sfn "$H/versions/<pin>/lib" "$H/lib"
  CYRIUS_HOME=$H PATH="$H/bin:$PATH" cyrius distlib --all --check
  ```

- **Install via the upstream `scripts/install.sh`, never a hand-rolled tar.**
  `cyrius deps` requires the snapshot at `~/.cyrius/versions/<pin>/lib`.

- **Three gate traps, all the same shape: the gate ran and proved less than it
  said.**
  - `cyrius lint` always exits 0 — the CI step parses its `N warnings` /
    `N untracked deferrals` lines instead. `fmt --check` *does* exit 1.
  - The format step must stay a **per-file loop**. `cyrfmt` reads only
    `argv[1]` and silently ignores the rest, so `cyrius fmt src/*.cyr --check`
    checks the first file and exits 0.
  - **`grep '^warning:'` misses the first warning** — cyrius prints it
    concatenated onto the `compile <src> -> <out> [arch] ` prefix line. Fixed
    in 1.5.3 in `ci.yml`'s build and test steps and in
    `scripts/consumer-check.sh`; match `warning:` **anywhere**. Before the fix,
    a build whose only diagnostic was one warning passed, and the consumer gate
    had been reporting one missing symbol per bundle where there were two.

- **A local mirror must run `ci.yml` itself, one fresh tree per job.** 1.5.10
  added steps a hand-kept mirror did not, then split the jobs. Running every
  job's `run:` blocks in order, each job in its own copy of the tree, on the
  release toolchain, is what showed the split sound: no job relies on another's
  `cyrius deps` or `build/`. Planted defects (1.5.9's `u128.cyr`; a deprecated
  call in a fuzz harness; the aarch64 arm sent back to the bit-serial path) each
  turned red exactly the jobs that own them. A mirror that drifts is the same
  trap as a gate that proves less than it says.

- **`scripts/consumer-check.sh` must build with `--no-deps`**, or a consumer
  missing a declared leaf still compiles and the check passes vacuously. It also
  subtracts a **measured harness floor** — `lib/syscalls.cyr` alone emits
  `undefined function 'alloc'`, which belongs to the scaffold rather than to any
  bundle — and asserts that floor is exactly that one warning, so the exemption
  cannot widen. Only scaffold warnings are subtracted, never a declared leaf's:
  a leaf's unresolved call is precisely the under-declaration the gate exists to
  catch.

Every gate is in the job table above. Two are the deprecation gate inside
consumer-check (exact warnings and advice at a caller, none from a bundle, no
reference to a deprecated name in `src/` or `dist/`, `_by_cstr`'s own
diagnostics) and the arch-arm check, which is the only gate that sees the cx
arms, and the f64 table's fence.

The 1.5.0 gate lessons still hold and generalise:

- **The oracle gate runs the writer's output through an independent parser**
  (`scripts/pdfcheck.py`), not through bayan's own reader. A round trip through
  your own code proves consistency, not correctness. The toml vector gate is
  the same principle applied to a parser instead of a writer.
- **The fixture-polarity gate asserts the `bad-*` fixtures still FAIL.**
- **A gate must not depend on a package the property under test does not depend
  on.** The metric-table gate skips rather than fails where groff is absent.
  The toml vector gate obeys the same rule: `tomllib` is Python stdlib from
  3.11, so it installs nothing.
- **The naming-hazard gate** forbids a bare `_pdf_<word>` helper and the
  reserved `_int` / `_cstr` / `_ptr` / `_str` overload-slot suffixes.

## Known gaps

Each open gap below that is bayan's to close has a slot in [`roadmap.md`](roadmap.md), cited there
by number. Gap 12's cx track is not: what is left of it is the guest heap of cyrius's `cxvm`.

1. ~~**The TOML parser is a documented SUBSET, and seven structural gaps
   degrade silently.**~~ **Fixed in 1.5.4** — all seven.
   [2026-08-28](issues/archived/2026-08-28-toml-structural-subset-gaps.md) is resolved.

   What remains of the subset is narrower and stated in `src/toml.cyr`'s
   header: a dotted key whose QUOTED segment contains a literal dot
   (`a."b.c".d`) joins into a name indistinguishable from `a.b.c.d`, and a
   `[[array-of-tables]]` under a dotted parent is not merged with a same-named
   sibling. Both are edge cases with no known consumer, and both are recorded
   rather than assumed away. **Answered in the tree at 1.11.0** (`bayan_toml_v_parse`, ADR 0013):
   the quoted segment stays one key, and the arrays of tables are one array. In the flat API both
   stay documented.

2. ~~**`tests/pdf_flate.tcyr` is RED (16/19) on every cycc ≥ 6.5.57.**~~
   **Green (19/19) on the released 6.6.0 and every pin since**, re-measured on
   6.6.2 and 6.6.6 at 1.5.7. The diagnosis 1.5.5 recorded was right: 6.5.57's
   assignment-path aggregate copy wrote a `Str`'s two slots over a one-slot
   handle local, which smashed the page dictionary pointer at
   `src/pdf.cyr:8924`. The fix shipped in the **released** cyrius 6.6.0 (its
   CHANGELOG: "A SILENT MISCOMPILE THAT SHIPPED IN v6.5.57 AND WAS LIVE FOR
   SEVENTEEN RELEASES"). 1.5.5 recorded RED because it measured a pre-release
   6.6.0 snapshot, which is the local-snapshot caveat under Toolchain doing its job.

   It was never worked around in `src/`, so there was nothing to back out.

3. ~~**Two sublib `.deps` sidecars under-declare.**~~ **Fixed upstream in cyrius
   6.6.0**, verified at 1.5.5. `cyrius distlib --all` now closes the transitive
   set (`sidecar: re-added 1 leaf(s) the inference missed (compile-verified)`)
   and both `bayan-toml` and `bayan-cyml` declare `fmt`. `consumer-check.sh`
   reported both as `FIXED` — its known-bad list fails when a listed bundle
   starts passing, which is how this surfaced — so `EXPECTED_FAIL` is now empty
   and the issue is archived:
   [2026-08-19](issues/archived/2026-08-19-distlib-sublib-deps-sidecar-not-transitive.md).

   1.5.7 note: at cyrius 6.6.6 neither sidecar lists `fmt`, correctly, because
   `lib/io.cyr` now includes it. The consumer gate was re-checked to go red
   when a needed leaf is deleted, so this is not a gate gone quiet.

4. **`lib/bayan.cyr` is bayan's own fold vendored back into bayan's own
   `lib/`.** Nothing includes it, so it is inert — but it defines the same
   symbols as `src/`, the exact last-definition-wins hazard the ten dead
   pre-carve modules were removed for at 1.4.0. `lib sync --full` re-adds it on
   every bump, so deleting it is not durable; the durable fix is upstream (a
   `lib sync` self-exclusion) or a build-time guard.

   **Guarded from 1.6.1.** `scripts/vendored-fold-guard.sh`, a CI step in `static`, fails on every
   route to it: an include from `src/`, `tests/` or `scripts/`, `bayan` in `[deps]`, and a `bayan`
   leaf in a `dist/` sidecar (each planted at 1.6.1 and each red). The file itself stays, because
   `lib sync --full` puts it back. At 1.10.0 the 6.7.16 snapshot carries bayan **1.9.0**,
   byte-identical to its `dist/bayan.cyr`. From 1.10.0 an accidental include beside `src/` would
   no longer build at all: both copies declare the public `const`s, and cyrius refuses a `const`
   declared twice (architecture note 002). At 1.6.1 the 6.7.12 snapshot carried bayan **1.6.0**,
   byte-identical to its `dist/bayan.cyr`.

   At 1.6.0 the 6.7.11 snapshot carried bayan **1.5.14**, so an accidental include would have
   brought back the per-byte cyml scan.

   At 1.5.10 the 6.6.12 snapshot carries bayan **1.5.9**: the flat JSON parser
   that misassociates values, the aarch64 bit-serial mulmod, mulmod returning 0
   on cx and powmod returning 1 for exponents ≥ 2^63. An accidental include would
   bring all four back with no warning beyond the duplicate-definition ones.
5. ~~**The ADRs never written.**~~ **Written at 1.6.1**: 0005 the carve, 0006 the `_compat`
   aliases, 0007 the sublib split, 0008 yaml into json's tree, 0009 decode in the parser. Each names
   the release that decided and marks any alternative its record does not mention. The history:
   **`docs/` was still largely scaffold, but less so.** 1.5.0 added the first two
   ADRs and `docs/benchmarks.md`; 1.5.7 added ADR 0003 and 1.5.10 ADR 0004 (the
   `obj_get` deprecation, which also records the 1.4.1 non-rename). Still unrecorded: the carve itself, `_compat`
   aliases, the sublib split, yaml-into-json's-tree, and the 1.5.3 decision to decode in the parser rather than
   in an accessor — which is the best ADR candidate on the list, because the
   reasoning generalises to yaml and cyml.
6. ~~**`docs/development/roadmap.md` M1/M2 are still unfilled template stubs.**~~ **Resolved in
   1.6.0**: the roadmap was cleaned to open work only, in release slots, and the stubs are gone.
7. ~~**The two flat lookup APIs disagree about their key type.**~~ **Resolved in 1.11.0** (ADR 0014):
   each flat lookup comes as `_by_cstr` / `_by_str`, and the bare names and their aliases are
   deprecated forwarders; the toml bare names carry `key: cstring` too. The history:
   `bayan_json_get(pairs, key)` compares with `str_eq` and needs a **`Str`**;
   `bayan_toml_get(pairs, key)` compares with `str_eq_cstr` and needs a
   **cstring**. Passing the wrong one yields a silent "not found". 1.5.1
   corrected the wrong doc claim on `bayan_toml_get`; 1.5.3 found the identical
   wrong claim still standing on `bayan_toml_get_array`, and the same
   undocumented trap on `bayan_toml_get_sections`. Both are now stated.
   Reconciling the signatures is still a breaking change and wants its own
   release. Also: `bayan_toml_get`'s key carries no `: cstring` annotation, so
   even the named-Str-local diagnostic cannot fire on it (noted at 1.5.10, not
   changed — one change at a time).
8. ~~**The 1.4.1 Str→cstring diagnostic misses the inline form.**~~ **Resolved
   bayan-side in 1.5.10 by deprecation**
   ([2026-08-04](issues/archived/2026-08-04-agnosai-json-obj-get-takes-cstr-while-obj-set-takes-str.md),
   [ADR 0004](../adr/0004-json-lookup-states-its-key-type-by-name.md)): the bare
   name warns at every call site, whatever the argument; `_by_cstr` and `_by_str`
   state the key type. The diagnostic gap itself was cyrius's, filed 2026-10-01 and **fixed in cyrius
   6.6.13**; this file still called it open until 1.11.0. Re-measured on 6.7.16 at 1.11.0: a `Str`
   passed to a `: cstring` parameter warns as a named local, a call's result (`str_from(..)`), a
   global and a tail call. The history:
   `bayan_json_v_obj_get(o, str_from("k"))` — the spelling in the filed
   issue's own reproduction — compiles with zero warnings. The `: cstring`
   annotation fires only when the argument is a named `Str`-typed local. And the
   symptom has changed since filing: it no longer segfaults, it returns a silent
   0, which defers the fault to whatever the caller does with it. Annotated on
   2026-08-04. **Re-measured at 1.5.7 / cyrius 6.6.6: unchanged.** 6.6.6 reworked the
   `: cstring` gate (non-zero integer literals are now refused), and the inline
   form still compiles clean and returns 0.
9. ~~**`src/cyml.cyr` carries the project's two remaining fixed read caps.**~~
   **Both removed in 1.5.4**, and a third one found at 1.11.3 (below) — `bayan_cyml_parse_file_r` and
   `_cyml_read_file_trimmed` slurp into a growing `str_builder`, a mid-file read
   ERROR is no longer folded into clean EOF, and an empty file is a legal empty
   document rather than `Err`. **There are no fixed read caps left in `src/`**
   from 1.11.3: until then `${env:NAME}` read the first 8,191 bytes of the environment, in a buffer
   declared as `ebuf`, which the `grep` below does not match. (pdf's 64 MiB and tz's 64 KiB are limits
   that refuse.) That sentence has been wrong three times in this file, so here is how it was
   checked: `grep -rn '262144' src/` and `grep -n 'var buf\[' src/*.cyr`, both
   re-run at 1.5.4.

   ~~What remains in cyml: three unchecked allocations in `bayan_cyml_parse`
   fault under exhaustion rather than returning 0.~~ **Fixed in 1.6.1**: it
   returns 0 on every refusal, and `bayan_cyml_parse_file_r` returns an `Err`,
   both proved by an every-allocation-point sweep in `tests/bayan.tcyr`.

   *A 1.5.3 draft called the 256 KiB one "the last fixed cap in the project" —
   in the release whose CHANGELOG says each doc fix "was verified against the
   code it documents". It was not; an adversarial review found the 4 KiB one
   173 lines above it. Recorded because the failure is the exact one this file
   keeps warning about.*

10. ~~**`src/csv.cyr` is an RFC 4180 subset**~~ **Fixed in 1.7.0**: it reads and writes what
   Python's `csv` module does, checked by 4,835 vectors from that module. To 1.6.2 a trailing empty
   field was not emitted (`a,` parsed to one field), records were LF-terminated where the RFC says
   CRLF and the parser kept a line's terminator in its last field, CR did not trigger quoting, and
   the text after a closing quote began a new field (`"a"b,c` was a, b, c). Documented at 1.5.3.
11. ~~**aarch64 `bayan_u128_div` / `_mod` / `_divmod` are still bit-serial** for a
   64-bit divisor~~ **Fixed in 1.6.2**: two-digit Algorithm D over `udiv`, 644–707× →
   7.3–7.9× a plain division under qemu, gated by `tests/mulmod_speed.cyr`'s new rows. (It was
   the 2026-09-30 mulmod issue's "third route", not taken at 1.5.10, when no aarch64 mulmod path
   reached it any more.) What stays: a divisor of 2^64 or more is shift-subtract on every target,
   x86 included, and cx divides bit by bit. (riscv64 did too until 1.11.11: 411–450× a plain call
   on an Orange Pi RV2, and 5.6–5.7× now.) On x86, mulmod with a modulus ≥ 2^63
   takes the hardware-divide wide path at ~13× a plain call; the speed gate's 50× limit does not
   see that path.
12. **CI has no cx track**, and could have a partial one. The **6.7.12** release tarball, installed at
   1.6.1 through `install.sh` (checksum and Ed25519 signature verified), ships `bin/cycc_cx`, and
   so does 6.7.16's (installed the same way at 1.10.0). Measured at 1.11.8 with the local 6.8.0 slot:
   `cyrius build --target=cx` compiles the suite's files, and `cxvm < file` passes `base64_alloc` (51 of
   51) and `json_serde` (200 of 200); `toml_conformance` and `json_hardening` end in "cx heap exhausted"
   at 6.5 MB, and a row that needs `mprotect` gets ENOSYS. The rest were not run. Until 6.7.12 the release tarball shipped `cxvm` but no `cycc_cx`,
   so the cx arm of `bayan_u64_mulmod` is checked only structurally
   (`scripts/check-arch-arms.py`); the 1.5.10 cx measurements (1.5.9: 67/335
   mulmod and 209/302 powmod oracle rows wrong; 1.5.10: 0) used a local
   install's `cycc_cx`. (riscv64 has a job since 1.11.10.)
13. ~~**`src/u128.cyr`'s comment above `_u128_lshr64` says cyrius `>>` sign-extends.**~~
   **Fixed in 1.6.1**: re-measured logical on 6.7.12 (x86_64, aarch64, cx), and the comment says so
   and why the mask stays. The history:
   Measured LOGICAL on 6.6.12 (x86_64, aarch64 and cx: `-16 >> 2` is
   `0x3ffffffffffffffc`), so powmod's ≥ 2^63 defect was the signed loop test
   alone. The comment was left as it was in 1.5.10.
14. ~~**`bayan_json_build` quotes every value and escapes nothing.**~~ **Fixed in 1.7.0**: a
   flat pair records its value's kind, and the build writes each kind as it should be written;
   `bayan_json_build(bayan_json_parse(doc))` loads in Python with doc's values for 22,000 random
   documents (1.6.2: 12,624 were not JSON, 5,368 more had other values). Pre-existing, and more
   visible from 1.5.10, when a nested value came back whole.
15. ~~**cyml: a `---` at the start of the searched region is not a delimiter**~~ **Fixed in 1.7.0**,
   with the rest of the line rule: markers and delimiters are whole lines wherever they fall
   (adjacent markers, a `---` before the next marker or as the last line, a marker as the last
   line). The history (pinned at 1.6.1, roadmap 1.7.0): `"\n---\nbody\n"` has none: byte 0 is tested for the flush form only, so a
   leading blank line makes the whole text header. And `"[[entries]]\n---\nA\n"` gives an entry
   whose header is `---\nA`, with no body: an entry's search starts past the marker's newline. Both
   date from 1.0.0. Found while making the searches hop at 1.6.1; a fix changed output, so it waited.
16. ~~**csv does not check its allocations**~~ **Fixed in 1.7.1**: every function returns 0 on a
   refusal, proved by an every-allocation-point sweep. The history (found at 1.7.0): `bayan_csv_escape`
   stores through an unchecked `alloc`, `bayan_csv_parse_line` answers a refused copy with the
   fields it has so far (a short row), and `bayan_csv_write_line` passes a refused escape's 0 to
   `strlen`. The other modules return 0 on a refusal and prove it with a sweep.
17. ~~**cyml: a CR does not end a line**~~ **Fixed in 1.8.0**: CR LF ends a marker or `---` line, as
   does a CR just before the end of the input or region. The history (found at 1.7.0): `[[entries]]\r\n` and
   `---\r\n` are text, so a `.cyml` saved with CRLF line endings parses to no entries and one block
   of header text, with nothing reported.

## Scripts

- `scripts/consumer-check.sh` — compiles a throwaway consumer against every
  `dist/` bundle from exactly the leaves its `.deps` sidecar declares. Since
  1.5.10 it is also the deprecation gate (the DEPRECATED and TYPED_CSTR blocks; from 1.11.8 the second pins the
  warning for a call's result, a global and a field, not a named local alone).
  From 1.9.0 a family leaf (a directory, `unicode` until 1.11.2) brings its files, in the order
  distlib's `# Requires` block lists them; no sidecar names one from 1.11.2.
- `scripts/bundle-split.sh` — **new at 1.11.6** (ADR 0019). No bundle but `bayan-pdf` declares a PDF
  name; the full bundle and `bayan-pdf` share no top-level name and neither names a function of the
  other; a program with both compiles without a warning and answers right in each order, and so does one
  with `bayan-pdf` alone from its sidecar's leaves. `--aarch64` and, from 1.11.10, `--riscv64` run the programs under qemu. Each part
  was turned red on a mutated copy; its name extractor checks itself on a sample of every kind of
  declaration first.
- `scripts/gen-md-unicode.py` — **new at 1.11.2.** `src/markdown_unicode.cyr` from the stdlib's own
  `lib/unicode/_categories_data.cyr` and `_casefold_data.cyr` as vendored at the pin (Unicode
  18.0.0 from 1.11.7): the class runs, the fold runs and the multi-code-point folds markdown reads. Deterministic;
  CI regenerates it and requires no change.
- `scripts/fmtf-oracle/` — **new at 1.11.2.** A Rust program (Cargo.lock pins serde_json 1.0.154
  and zmij 1.0.23) that writes `tests/fixtures/numeric/fmtf64.vec` and `fmtf32.vec`: serde_json's
  and Rust's `{}` text for every curated f64 and f32. CI rebuilds it and requires the files unchanged.
- `scripts/tz-parity.sh` — **new at 1.11.2.** `bayan_tz_offset` / `_isdst` against GNU `date` and
  `zdump` for every zone the host has, across centuries and at every transition, and every TZ form.
- `scripts/gen-test-fonts.py` — **new at 1.11.2.** The PDF writer's two TrueType test fonts
  (`tests/fixtures/fonts/`), bayan's own, stdlib only; CI regenerates them identically.
- `scripts/toml-build-oracle.py` — **new at 1.11.12.** Random trees, spelled as JSON or as TOML by a small writer of its own, go
  through `tests/toml_build_oracle.cyr`, and `tomllib` has to read each text as the tree the script began with: types, float bits,
  the signs of zero and NaN, dates, and the order of lists, values and tables. `[documents] [seed]` for a longer run: 120,000 at 1.11.12,
  half of them through an optimized build, 0 wrong.
- `scripts/gen-toml-tree-vectors.py` — **new at 1.11.0.** `tests/fixtures/toml/tree.vec` from
  `tomllib`: hand-written documents per rule, random documents over a small key alphabet and byte
  mutations of them (fixed seeds), and the string vectors' documents. The expected tree is written
  in a canonical form (floats as bits, dates normalized as `tomllib` keeps them); `E` where `tomllib`
  refuses, or bayan cannot hold the answer (an integer past i64, nesting past 128, bytes that are
  not UTF-8). `--gen N --seed S --no-hand` runs a differential of any size.
- `scripts/gen-markdown-vectors.py` — **new at 1.9.0.** The markdown vectors from the upstream
  suites in `tests/fixtures/markdown/upstream/` (each pinned by SHA-256; licences in its README).
  Every exclusion carries its reason (raw HTML, footnotes, the GFM spec's 0.29 core) and is refused
  when the example does not bear it out. One transform: cmark-gfm's task-item `<input>` attribute
  order.
- `scripts/gen-md-entities.py` — **new at 1.9.0.** `src/markdown_entities.cyr` from Python's
  `html.entities.html5`, the names that end in `;`.
- `scripts/vendored-fold-guard.sh` — **new at 1.6.1.** Fails when bayan's own build can reach
  the vendored fold `lib/bayan.cyr`: an include from `src/`, `tests/` or `scripts/` (comment lines
  excepted), `bayan` in `[deps].stdlib` or a `[deps.bayan]` table, or a `bayan` leaf in a
  `dist/*.deps` sidecar. Each of the three was planted in a scratch tree and turned it red.
- `scripts/no-warnings.sh` — **new at 1.5.10.** Runs a command and fails on its
  exit status or on a `warning:` anywhere in its output (the 1.5.3 anchor fix).
  Every CI build, test, fuzz and bench goes through it, so the rule exists once.
- `scripts/check-arch-arms.py` — **new at 1.5.10.** Applies a function's
  `#ifdef` arms as x86, aarch64, riscv64 (1.11.9) and a target with no `CYRIUS_ARCH_*`
  macro (cx), and fails when one is left with no arm that sets `result`, or x86/aarch64/riscv64
  (1.11.11) with no asm block. Stdlib only. `FN:asm` (1.6.2) checks the asm blocks alone (one on
  x86, aarch64 and riscv64, none on cx), for bayan_u128_divmod, whose hardware arms sit in
  front of a loop every target compiles. `FN:fence` (1.11.9) checks that `atomic_fence();` is
  there on every target but x86, for dtoa's `_d_once_acquired`.
- `scripts/gen-numeric-vectors.py` — u128 + f64 vectors from Python, and at
  1.5.7 `f64parse.vec` (the aimed parse vectors). At 1.5.10 it also aims mulmod
  rows at the Algorithm-D correction steps, constructs rows that exit each
  correction loop at `rhat == 2^32`, and adds powmod rows over 64-bit moduli and
  with exponents ≥ 2^63. The latter uses its own
  `random.Random`, so adding it left the other two byte-identical. 1.6.2 appends divmod rows the
  same way (`div_aimed` and `div_rhat_exact`, each with its own `random.Random`,
  then the fixed `div_edges`), and splits the `divlu` model into `_divlu_core(u1, u0, m)`
  so that both callers aim with one model; every earlier line is unchanged.
- `scripts/gen-csv-vectors.py` — **new at 1.7.0.** CSV vectors from Python's `csv` module (parse,
  write and escape), each verified against the module before it is written. Lines Python would
  split into two records at a mid-line break are left out: bayan's parser takes one record, and
  `tests/bayan.tcyr` pins what it does with one.
- `scripts/gen-yaml-vectors.py` — **new at 1.8.0.** YAML quoted-scalar vectors from PyYAML (values,
  keys, flow elements, and documents PyYAML refuses), each checked against it before it is written.
  PyYAML is not stdlib: CI installs `python3-yaml` when the import fails, and fails if it still
  cannot import it. A surrogate escape is left out on purpose (PyYAML accepts one; it has no UTF-8
  form, so bayan refuses it, pinned in `tests/bayan.tcyr`).
- `scripts/gen-toml-vectors.py` — **new at 1.5.3.** TOML string vectors from
  `tomllib`. Every line is verified with the oracle before it is written: a
  document Python rejects aborts generation rather than becoming a vector that
  encodes a wrong belief.
- `scripts/pdfcheck.py`, `scripts/check-widths.py`, `scripts/gen-widths.py` —
  the pdf oracle and metric tables.

## Dependencies

Direct (declared in `cyrius.cyml [deps].stdlib`): string, fmt, alloc, io,
vec, str, syscalls, assert, bench, result, fnptr, tagged, atomic (1.5.11, for
`dtoa.cyr`'s one-time table build; `alloc.cyr` already includes it), math (1.5.14:
`bayan_f64_parse` delegates to its `f64_parse_n`; `lib/math.cyr` includes nothing), slice and
hashseed (1.11.1). From 1.9.0 to 1.11.1 it also named the five `unicode/*` modules markdown called;
from 1.11.2 markdown reads its own generated tables (ADR 0016), and no bundle requires any
`lib/unicode` file. From 1.5.12 (cyrius
6.6.18's distlib) every dist bundle opens with a compile-verified `# Requires` include block
naming exactly its sidecar's leaves, so a consumer includes the bundle alone; `assert`,
`bench` and `tagged` are bayan's own, not a consumer's (the base sidecar no longer lists them).

No sibling `[deps.NAME]` entries. Since 1.5.10 there is a `cyrius.lock` anyway:
cyrius ≥ 6.6.9 locks every vendored stdlib file of a stdlib-only project (111
entries then, 126 at 1.11.9, 129 from 1.11.10). CI verifies it before resolving.

18. **TOML has had half of the audit.** The 1.11.3 audit's TOML auditor stopped before it reported. Both
   parsers had a conformance check (2,523,223 documents against `tomllib`, no disagreement in the tree)
   and a sweep of refused allocations, which found and fixed ten defects. **1.11.8 read both for cost on
   hostile input**: two defects in the flat parser, fixed, none in the tree. Left: a guard-page fuzz of the
   flat parser in the tree, and a limit on the names it joins (distinct tables under one long header: 421 MB
   from 128 KB). Roadmap 1.12.0, first item.
19. **Text drawn through a PDF Form XObject is not extracted** (1.11.3: the page now says so). Roadmap.
20. **A PDF document cannot be given back on an allocator that frees.** The reader asks for an arena;
   `bayan_pdf_free` is on the roadmap.
21. **A YAML or TOML tree keeps no places** (1.11.12 gave them to JSON's), so `bayan_json_v_pos` answers -1 there. For TOML the
   roadmap has it, with its price. Nor does the JSON stream hand a place to its handlers.

## Consumers

- **cyrius** — folds `dist/bayan.cyr` → `lib/bayan.cyr`, and from 6.7.22 `dist/bayan-pdf.cyr` →
  `lib/bayan-pdf.cyr`. The 6.8.8 snapshot carries **1.11.11**, and 6.8.9 is to fold 1.11.12. Any consumer of `bayan_u256_mulmod` should recompute what it made
  with an earlier one. (At 1.10.0 no other file in 6.7.16's `lib/` declared any of the
  99 constant names, as the roadmap asked.)
- **prakash** (optics; filed the 1.5.7 issue). ⚠ **Action on re-pin:**
  `tests/hardening.tcyr` pins `1.621274542797433e-9` → `0x3E1BDA70DB50D1A0`,
  the WRONG +1 ULP value, so that the first `cyrius deps` vendoring 1.5.7
  turns it red, as designed. Delete that assertion and the `src/serialize.cyr`
  caveat that a float field is not guaranteed to round-trip bit-exactly.
- **joshua** (filed both issues of 1.11.12) reads places with `bayan_json_v_pos` and writes its scenes with `bayan_toml_v_build` and
  `bayan_cyml_doc_build`, from the cyrius that folds 1.11.12.
- **Any caller of `bayan_pdf_*`**, from 1.11.6: includes `bayan-pdf` as well as, or instead of, the
  full bundle.
- **mneme** — the named `bayan_pdf_*` consumer, and the filer of the 1.5.3
  issue. ⚠ **`_cfg_toml_unesc` in `src/core_config.cyr` must be removed on
  re-pin, or mneme will double-decode**; its `tests/core_config.tcyr` has
  assertions written to fail loudly at that moment. `_cfg_toml_esc` can go too
  — `bayan_toml_escape` replaces it. **1.5.4 adds a second thing to check**:
  mneme's config uses `[[vault]]` tables, and an empty one is now EMITTED
  rather than dropped, so any index-based walk over `bayan_toml_get_sections`
  results should be re-read. That change is in the safe direction — it stops a
  vault entry with no fields from shifting every later index — but it is a
  change. Separately, mneme still ships a hand-rolled
  PDF writer in `src/io_export_pdf.cyr` (**485** lines — it has grown since the
  443 this file recorded at 1.5.0) that 1.5.0 supersedes, and two bugs found in
  that file while reading it are mneme's to fix.
- **Any consumer of `bayan_toml_*`** should re-check for compensating code
  before re-pinning. The compensation is invisible from here, which is why the
  CHANGELOG entry leads with a banner.
- Downstream repos using json/toml/csv/base64/bigint/u128 migrate to
  `bayan_*` on re-pin (back-compat aliases bridge the window).

## Next

[`roadmap.md`](roadmap.md) holds the sequence. **1.12.0** comes next: what is left of the TOML
audit, what the 1.11.3 audit left open, and every exported symbol documented and tested, after which
the surface is frozen. Two of its items wait on the user: a limit on the flat TOML parser's joined names, and whether
the SAX and Flate callbacks become traits.
