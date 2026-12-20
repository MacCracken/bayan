# bayan — Roadmap

> The open work, in release order. State lives in [`state.md`](state.md); what shipped, and why,
> lives in [`CHANGELOG.md`](../../CHANGELOG.md). An item is deleted from this file in the release
> that ships it, and its CHANGELOG entry is the record.
>
> The slots are a sequence, not a promise: one can move, split or merge when a filing or a cyrius
> pin changes what comes first. A 1.6.x patch changes no public signature and no answer to valid
> input. A minor names, up front, the change a consumer has to make.
>
> Cleaned 2026-10-15 (1.6.0): every finished section was removed (the pin moves to 6.6.6, 6.7.5,
> 6.7.9 and 6.7.11, the 6.6.13 / 6.6.16 follow-ups, YAML, PDF, M0 and the scaffold's empty M1 / M2).
> The 6.6.6 by-value `Str` analysis, the one part with no other home, is now
> [architecture note 001](../architecture/001-str-parameters-are-handles.md).
> 1.6.1 (2026-10-15) shipped its slot whole and removed it; its two kept cyml delimiter answers
> joined 1.7.0.
> 1.6.2 (2026-10-15) shipped its slot whole and removed it. So did 1.7.0, whose cyml line rule also
> covers the end of a region and a last line with no newline; it added 1.7.1 and a 1.8.0 item.
> 1.7.1 (2026-10-15) and 1.8.0 (2026-10-15) each shipped their slot whole and removed it.
> 1.9.0 (2026-10-15) shipped its slot whole (`bayan_markdown_*`) and removed it; its `MD_*` names
> joined 1.10.0's `const` list.
> 1.10.0 (2026-10-22) shipped its slot whole and removed it, with the pin move to 6.7.16. Typed by
> what they are rather than by spelling, the names were 99 constants and 32 predicates, not 86 and
> 27 (ADR 0012). No name collided with another fold in 6.7.16's `lib/`.
> 1.11.0 (2026-10-22) shipped its slot whole and removed it: TOML into the tree, strict by tomllib's
> answers (ADR 0013), and the flat lookups' typed names (ADR 0014).
> 1.11.1 (2026-10-23) and 1.11.2 (2026-12-07) had no slot. 1.11.1 was cyrius 6.7.18's audit; 1.11.2
> moved the pin to 6.7.18 and repaired the eighteen issues filed after it, every one, so nothing
> joined a slot from them. Their CHANGELOG entry names what each left for later.
> 1.11.3 (2026-12-10) is the audit 1.12.0 asked for, brought forward by the user: every module but
> the flat and tree TOML parsers had it ([report](../audit/2026-12-10-audit.md)), and what it left is
> below.
> 1.11.4 (2026-12-13) had no slot: cyrius 6.7.20's fold, which removed 1.11.3's long-float TOML
> refusal once 6.7.20's `f64_parse_n` could read the float, and moved the pin to 6.7.20.
> 1.11.5 (2026-12-14) had no slot: cyrius 6.7.21's fold, which stopped freeing the buffers a vec or
> a builder outgrows once 6.7.21's stdlib frees them itself, and moved the pin to 6.7.21.
> 1.11.6 (2026-12-18) had no slot: the user's decision to take PDF out of the full bundle (ADR 0019),
> for cyrius 6.7.22's fold.
> 1.11.7 (2026-12-19) had no slot: cyrius 6.7.23 moved its tables to Unicode 18.0.0 and its decoder to strict
> UTF-8, and markdown's copies of both followed.

## 1.12.0 — the frozen surface

These are the open half of the criteria the scaffold set for a stable surface. The met half: a
reference-coverage floor of 100 in CI, the benchmarks, the fuzz harnesses, and a complete CHANGELOG.

- **The security audit, finished.** 1.11.3's ([2026-12-10](../audit/2026-12-10-audit.md)) read every
  parser of untrusted input but TOML's two, whose auditor stopped before it reported. They got a
  conformance and refusal check instead (2.5 million documents against `tomllib`). What is left is the
  reading the others had: cost on hostile input, memory under mutation, limits.
- **What that audit left open**, each with the reason in its report:
  - PDF: extract text drawn through a Form XObject. Scan the form's stream with its own `/Resources`
    (else the page's), with a depth cap, a cycle check and its bytes charged to `_PDF_MAX_CONTENT`; then
    drop 1.11.3's warning for the forms that were read.
  - PDF: `bayan_pdf_free`, so that a reader on an allocator that frees can give one document back.
  - PDF: a `bayan_pdf_wrap_fit` that takes the document's substitute, so a caller who wraps text itself
    measures what will be drawn (the flow layer does).
  - `_a` forms of the flat TOML parser, of the json, toml and cyml file readers, and of
    `bayan_json_build`. yaml, csv, cyml and the JSON stream got theirs at 1.11.3.
- **Every exported symbol documented and tested.** Then the public API is called frozen, and later
  changes follow the deprecate-then-remove path.
- (Not bayan's work, but part of the criterion: one downstream consumer green on the frozen
  surface.)

## Gated on cyrius — no slot until the gate opens

- **The SAX callbacks and the Flate hooks → traits**, once cyrius ships checked `dyn`. Today both
  are hand-rolled fn-pointer dispatch, and [ADR 0001](../adr/0001-flate-via-hooks-not-a-sankoch-dependency.md)
  explains why Flate is a hook.

## Out of scope

This list keeps work from being added by accident.

- **PDF encryption.** Detected and rejected with a specific message. Even "empty user password"
  documents need the full standard security handler (MD5/RC4/SHA-256/AES-CBC), which is `sigil`'s
  domain. Pulling it in would recreate the module-ordering hazard in the cyrius fold that the Flate
  hooks were designed to avoid.
- **PDF rendering.** bayan writes and reads PDF structure and text. Rasterising a page is a
  different problem and belongs with the image/graphics stack.
- **`LZWDecode` and the image codecs** (`DCTDecode`, `JPXDecode`, `CCITTFaxDecode`,
  `JBIG2Decode`). Rejected by name rather than silently passed through, because returning
  still-encoded bytes as "text" is the silent-wrong-answer shape this library refuses.
- **Full YAML 1.2.** The subset is documented, and everything outside it is rejected loudly.
