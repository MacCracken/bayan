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
> 1.11.8 (2026-12-22) had no slot: the user's review of every folded stdlib before cyrius 6.8.1. It read both TOML
> parsers for cost on hostile input, which closes half of the audit item below, and moved the pin to 6.8.0.
> 1.11.9 (2026-12-23) had no slot: cyrius 6.8.2's work on riscv64. It gave the f64 table's readers their fence there, said what
> divides in `src/u128.cyr`, and moved the pin to 6.8.1. What it left for riscv64 is the next section.

## riscv64 — at the first cyrius pin that can build bayan for it

cyrius 6.8.1 has a riscv64 backend, but its archive has no riscv64 compiler, and the backend cannot compile bayan's 128-bit and
float code yet. cyrius 6.8.2 is to bring both. With 1.11.9, a trial build of that backend passes the 20 test files and the 10
fuzz harnesses under qemu, and the test files on an Orange Pi RV2.

- **A riscv64 job in CI**: the aarch64 job's steps, cross-built and run under qemu. Done when it is green and `release.yml`
  waits for it. Its division-cost step (`tests/mulmod_speed.cyr`) comes with the next item: it is red there until then.
- **A hardware division for riscv64.** `bayan_u128_divmod` by a divisor below 2^64 and `bayan_u64_mulmod` divide bit by bit
  there. The answers are right, and a call costs 473 to 513 times a plain `(a * b) % m` on that board (613 to 686 under qemu), as
  aarch64's did through 1.5.9 and 1.6.1. riscv64 has `divu`, `remu` and `mulhu`; RV64GC has no instruction that counts leading
  zeros, which aarch64's block starts with, so the block is that one (Knuth's Algorithm D in two 32-bit digits) with the shift
  found another way. Done when `tests/mulmod_speed.cyr` is under its limit of 50 on riscv64, the u128 vectors and
  `tests/u128_fastpath.tcyr` pass there, and `scripts/check-arch-arms.py` wants an asm block on riscv64.

## 1.12.0 — the frozen surface

These are the open half of the criteria the scaffold set for a stable surface. The met half: a
reference-coverage floor of 100 in CI, the benchmarks, the fuzz harnesses, and a complete CHANGELOG.

- **The security audit, finished.** 1.11.3's ([2026-12-10](../audit/2026-12-10-audit.md)) read every
  parser of untrusted input but TOML's two, whose auditor stopped before it reported. They got a
  conformance and refusal check instead (2.5 million documents against `tomllib`), and at 1.11.8 the
  reading for cost on hostile input, which found two defects in the flat parser and none in the tree.
  What is left:
  - memory under mutation, for the flat parser: `tests/toml.fcyr` puts the tree parser's input against a
    PROT_NONE page and does not call the flat one (a scratch harness that did read 3 million inputs at 1.11.8
    with no fault; it is not in the tree);
  - a limit for the flat parser. Tables that are all different, under one long header, each hold their whole
    name, so 128 KB of valid TOML takes 421 MB. **The user's decision**: may `bayan_toml_parse` answer 0 past a
    budget of joined name bytes (64 MiB, say), as ADR 0018 has the PDF reader do?
- **What that audit left open**, each with the reason in its report:
  - PDF: extract text drawn through a Form XObject. Scan the form's stream with its own `/Resources`
    (else the page's), with a depth cap, a cycle check and its bytes charged to `_PDF_MAX_CONTENT`; then
    drop 1.11.3's warning for the forms that were read.
  - PDF: `bayan_pdf_free`, so that a reader on an allocator that frees can give one document back.
  - PDF: a `bayan_pdf_wrap_fit` that takes the document's substitute, so a caller who wraps text itself
    measures what will be drawn (the flow layer does).
  - `_a` forms of the flat TOML parser, of the json, toml and cyml file readers, and of
    `bayan_json_build`. yaml, csv, cyml and the JSON stream got theirs at 1.11.3.
- **The SAX callbacks and the Flate hooks as traits, or not. The user's decision**, and it is due before the
  surface is frozen, since a trait handler is new public API. Both are hand-rolled fn-pointer dispatch, and
  [ADR 0001](../adr/0001-flate-via-hooks-not-a-sankoch-dependency.md) explains why Flate is a hook. It waited for a
  checked `dyn`, which cyrius has shipped since 6.7.8 (tried on 6.8.0 with a handler trait called twice through a
  `dyn` parameter: no warning, the right answer).
- **Every exported symbol documented and tested.** Then the public API is called frozen, and later
  changes follow the deprecate-then-remove path.
- (Not bayan's work, but part of the criterion: one downstream consumer green on the frozen
  surface.)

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
