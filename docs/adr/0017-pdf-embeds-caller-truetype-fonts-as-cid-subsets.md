# 0017 — The PDF writer embeds the caller's TrueType fonts as CID subsets, and refuses what it cannot show

**Status**: Accepted
**Date**: 2026-12-07 (bayan 1.11.2); amended 2026-12-10 (bayan 1.11.3): codepoints that share a glyph
share its outline, through a `/CIDToGIDMap` stream, and a subset's size is bounded

## Context

The writer had the 14 standard fonts: WinAnsi text, about 218 characters between them. agnostic's
QA reports hold text from a model and from the system under test: `✓ ✗ → ≥ Δ`, `日本語`, `Привет`.
Each one refused its run, correctly, and the caller had nowhere else to go
(`docs/development/issues/2026-11-05-pdf-writer-gaps-for-a-qa-report.md`, gap 3). Four things had
to be decided: which font programs bayan reads, where they come from, how they are embedded so the
text still extracts, and what happens to a character no font has.

## Decision

**bayan reads a TrueType (`glyf`) font from bytes the caller supplies, and embeds the subset of its
glyphs a document showed as a CIDFontType2 behind an Identity-H Type0 font, with a `/ToUnicode`
CMap. A font set falls back per codepoint; a codepoint no font in the run has is refused, by name,
unless the document has a substitute.**

- **Caller-supplied, borrowed bytes.** bayan ships no font: a font's size and its licence are the
  consumer's to choose. The loaded font borrows the bytes, as `bayan_pdf_parse_buf` borrows a
  document. The OS/2 `fsType` is honoured: restricted-licence, no-subsetting and bitmap-only fonts
  are refused at load, by name.
- **TrueType only.** CFF-flavoured OpenType (`OTTO`) and collections (`ttcf`) are refused by name.
  A CFF subsetter is a second font engine; the TrueType one covers the fonts a report needs.
- **Subset glyphs are renumbered in order of first use** (.notdef stays 0), with every component of
  a composite numbered after it, at the moment the run is shown. The CID in the content stream IS
  that number, and `/CIDToGIDMap /Identity` maps it to itself, so there is one numbering, not two,
  in every document that shows no glyph for two codepoints.
  The program is built when the file is: glyf / loca (long) / hmtx / head / hhea / maxp rewritten,
  cvt / fpgm / prep copied, a format-3 post, no cmap, every checksum recomputed.
- **One subset number per codepoint shown, one outline per glyph** (amended in 1.11.3). A glyph a
  font maps from two codepoints gets a number for each, so each `/ToUnicode` line names the codepoint
  actually shown and extraction is exact. The outline is stored once: such a document numbers its
  program's glyphs apart from its CIDs, and a `/CIDToGIDMap` stream, two bytes a CID, says which
  outline each draws. In 1.11.2 the outline was stored once per codepoint. The font is untrusted,
  and one that maps every letter to a 100 KB glyph made a 9.4 MB file of 94 characters.
- **A subset is at most twice its font and 1 MiB** (1.11.3), or the document is refused by name.
  With each outline stored once, only a font whose tables overlap can pass that.
- **Widths are the `/W` integers.** A glyph's width is its advance in 1/1000 em, rounded — what
  `/W` states and the viewer places by — and every measurement (`bayan_pdf_measure`, the wraps, the
  flow layer) uses the same integer, so what is measured is what is drawn.
- **A font set is the fallback.** A handle that lists up to 16 faces, standard-14 or TrueType; each
  codepoint is shown in the first that has it, and the run switches faces mid-line with a `Tf`.
- **Refuse, or substitute by choice.** A codepoint none of the run's fonts has refuses the run with
  a document error naming it, and from 1.11.2 a document with an error is not written unless the
  caller allows it (gap 1). `bayan_pdf_set_substitute(doc, cp)` shows `cp` instead and counts it.
- **Not handled:** right-to-left text and scripts that need shaping. A glyph is what the cmap gives
  for one codepoint, in logical order, unshaped.

The font is untrusted input: every offset, length and count is checked against the bytes before it
is read, composite walks are capped in depth (8) and in visits (4,096), and
`tests/pdf_font.fcyr` loads, shows and writes mutated fonts flush against a PROT_NONE page. From
1.11.3 a glyph's outline is checked once for the life of the font and not for every character shown,
and U+0000 has no glyph whatever a cmap says, as it has none in the standard-14 fonts.

## Consequences

- **Positive** — a report shows `✓ login → 日本語` on one line, and the text extracts exactly:
  bayan's reader, `scripts/pdfcheck.py` and MuPDF read back every codepoint the twelve Liberation
  fonts map (about 24,500), each subset passing an independent structural check and FreeType.
- **Positive** — a font that is not shown costs nothing; a subset holds only what was shown.
- **Negative** — bayan now owns a TrueType reader and subsetter (about 900 lines of `src/pdf.cyr`)
  and its attack surface.
- **Negative** — no shaping: Arabic, Hebrew and Indic text is drawn in logical order, unjoined.
- **Neutral** — a document's subset is built when it is written, so writing twice gives the same
  bytes, but a font's subset tag changes with what the document showed.
- **Neutral** — (1.11.3) a document that shows one glyph for two codepoints has one more object and
  two numberings to keep in step, and `_pdft_share_a` is the one place that makes them.

## Alternatives considered

- **Store a shared glyph's second number as a composite of the first** (1.11.3). No second
  numbering, but it adds a level to a glyph that may be a composite at the depth limit already.
  `/CIDToGIDMap` is what the format has for several CIDs that draw one glyph.
- **Embed the whole font.** No subsetter, but a CJK font is megabytes in every report, and the
  `fsType` no-subsetting case is the only one that would need it; it is refused instead.
- **Keep the font's own glyph numbers (CIDToGIDMap Identity over the original font).** No
  renumbering, but loca and hmtx stay as long as the font, and a two-codepoint glyph could not
  extract both ways.
- **CFF / OpenType support.** Deferred: a second font engine for fonts a consumer can replace with
  a TrueType face.
- **Substitute by default.** `?` changes what a check result says; refusing is the house rule, and
  the substitute is the caller's choice of a mark that cannot be taken for the text.
