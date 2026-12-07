# The PDF writer cannot yet carry a QA report: refused text vanishes from a file that reports success, a long token runs off the page, and there are no embedded fonts or a flow and table layer

> **RESOLVED — bayan 1.11.2 (2026-12-07).** All five gaps closed.
> 1. `bayan_pdf_to_bytes(_a)` and `bayan_pdf_write_file` refuse a document whose content recorded an
>    error, naming it; `bayan_pdf_set_allow_errors(doc, 1)` writes it anyway.
> 2. `bayan_pdf_wrap_fit(_a)` breaks a word wider than the column at the measured width on a
>    codepoint boundary and ends a line at LF, CR LF and CR; `bayan_pdf_wrap` is unchanged.
> 3. `bayan_pdf_ttf_load(_a)` reads a TrueType (glyf) font from the caller's bytes, and the writer
>    embeds the glyphs used as a CIDFontType2 subset (Identity-H, `/W`, `/ToUnicode`); font sets
>    (`bayan_pdf_fontset_*`, up to 16 faces) fall back glyph by glyph, and `bayan_pdf_measure`,
>    `_text_width`, `_wrap` and `_char_width` measure with them. CFF and collections are refused by
>    name; right-to-left text and shaping are out
>    ([ADR 0017](../../../adr/0017-pdf-embeds-caller-truetype-fonts-as-cid-subsets.md)).
> 4. `bayan_pdf_set_substitute(doc, cp)` and `bayan_pdf_winansi_sub(src, byte, stats)` let the
>    caller choose the mark, and `bayan_pdf_substitute_count` counts it.
> 5. `src/pdf_flow.cyr`: `bayan_pdf_flow_*` (paragraph, heading, rule, space, page break, a
>    `{page} of {pages}` footer) and `bayan_pdf_table_*` (widths, cells wrapped by measure, rows
>    that move or split across pages, the header repeated); `docs/examples/pdf_report.cyr` uses it.
>
> Every codepoint the twelve Liberation fonts map (about 24,500) round-tripped through MuPDF 1.29
> exactly, each subset passed an independent TrueType structure check and loaded in FreeType
> (scratch oracle); 300,000 mutated fonts found 0 faults (6,000 in CI). The repro still exits 1 by
> design: its gap-2 row measures `bayan_pdf_wrap`, whose answers stay as they were for its callers;
> through `bayan_pdf_wrap_fit` the URL takes two lines that each fit (`tests/pdf_writer.tcyr`, gap 2).
> See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**
**Placement:** unpinned. agnostic's M8 (its 0.5.x line) wants all of it. bayan reaches agnostic through the cyrius stdlib snapshot.
**Discovered:** 2026-11-05, probing `bayan_pdf_*` for agnostic's reports.
**Severity:** Medium. Gap 1 loses text silently, the shape `bayan_pdf_write_file`'s own comment says this module's contract forbids. The rest is missing function.
**Affects:** bayan 1.11.1, in `dist/bayan.cyr` and in cyrius 6.7.18's `lib/bayan.cyr`, which is byte-identical.

## Summary

agnostic's reports gain a PDF form in 1.0, on bayan. A report's body is free text from a model and from the system under test, so it holds any Unicode, long URLs and tables.

bayan already does what stopped the earlier attempt on mneme: accented text and a ruled table came out right, rendered through PyMuPDF and read back as text. Five gaps remain, in the order agnostic would want them.

## Reproduction

`repros/2026-11-05-pdf-writer-gaps-for-a-qa-report.cyr` exits with the number of wrong rows: 2 today.

```
cyrius build --no-deps docs/development/issues/repros/2026-11-05-pdf-writer-gaps-for-a-qa-report.cyr /tmp/pdf_gaps
/tmp/pdf_gaps; echo "exit=$?"
```

## The gaps

### 1. Refused text vanishes and the write reports success

`bayan_pdf_text_at` answers -1 for a codepoint WinAnsi cannot encode and records a doc error, as it should. `bayan_pdf_write_file` then answers 0, and the file holds every other line. In the repro, `checkout ✗ failed` is missing and `the next line` is there. A caller has to know to read `bayan_pdf_doc_error_count` first, and a check it forgets produces a valid file with a line missing.

**Ask:** `bayan_pdf_write_file` and `bayan_pdf_to_bytes` refuse a document that recorded an error, with that error, unless the caller says otherwise. The same goes for a newline in `bayan_pdf_text_at`, which takes the same path.

### 2. A word wider than the column runs off the page

`bayan_pdf_wrap` splits on byte 0x20 only and emits a wider word alone on its own line, so the loop terminates. That is documented. A report holds such words routinely: URLs, hashes, stack frames, base64. The 157-byte URL in the repro measures about 821 pt in a 451 pt column, on a 595 pt page, so the end is simply not on the page.

**Ask:** a mode that breaks such a word at a measured width, on a character boundary, so every line fits. It should also split on `\n`, because a caller holding multi-line text must otherwise split it first or hit gap 1.

### 3. No embedded fonts, so text outside WinAnsi cannot appear

The writer has the 14 standard fonts. These all fail, and correctly for those fonts:

| Text | Why a report holds it |
|---|---|
| `✓`, `✗`, `→`, `≥`, `Δ` | Models write them |
| `日本語`, `Привет` | The system under test's own pages |

**Ask:**

- Load a TrueType or OpenType (`glyf`) font from bytes the caller supplies. bayan ships none, because a font's size and licence are the consumer's to choose.
- Embed a subset of the glyphs used, as a CIDFontType2 with Identity-H and a `ToUnicode` map, so text still extracts.
- `bayan_pdf_text_width` and `bayan_pdf_wrap` measure with that font.
- A fallback list, so a run moves to the next font for a glyph the first lacks. One font covering Latin, symbols and CJK is rarely practical.

Right-to-left text and scripts that need shaping can stay out of the first step, as long as a missing glyph fails loudly.

### 4. Substitution leaves nothing a reader can see

`PDF_WINANSI_SUBSTITUTE` emits `?`, so `✓ login → 日本語` becomes `? login ? ???`. `?` is an ordinary character, and on a check result it changes what the report says. The stats block tells the caller, not the reader.

**Ask:** let the caller choose the replacement byte, so a mark that cannot be mistaken for the text can be used. It matters until gap 3 lands, and afterwards for a glyph no font has.

### 5. No flow or table layer

`docs/examples/pdf_report.cyr` says the writer deliberately ships no pagination API, and each consumer writes its own flow layer. It is still so at 1.11.1, and a table is further: `bayan_pdf_rect` and `bayan_pdf_text_at` draw one, and nothing lays one out.

**Ask:** a flow layer (cursor, paragraph, heading, rule, page break, a running footer with page numbers) and a table on top of it (column widths, cells wrapped by measure, rows that break across pages, a header repeated on each page). mneme would use the same one.

## What agnostic does meanwhile

It is scheduled on agnostic's 0.5.x line, so nothing is blocked today. If these have not landed by then, agnostic reads `bayan_pdf_doc_error_count` before writing, breaks long tokens itself, writes its own flow and table layer, and uses `PDF_WINANSI_SUBSTITUTE` with the count stated on the report's first page.
