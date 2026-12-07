# `scripts/pdfcheck.py --text` decodes show-text as Latin-1, so WinAnsi's `— “ ” ‘ ’ € … • ™` come out as invisible C1 controls

> **RESOLVED — bayan 1.11.2 (2026-12-07).** The proposed per-font decode landed in
> `scripts/pdfcheck.py`: each string is decoded through the font current at its `Tf` (its
> `/ToUnicode` CMap, else CP1252 with `errors="replace"` for `/WinAnsiEncoding`, else Latin-1, which
> the docstring calls an approximation), and `--text-only` prints the text alone. The test that
> would have caught it is in: `tests/pdf_fixture.cyr` writes every 0x80..0x9F character, and a CI
> step diffs `pdfcheck.py --text-only` against `bayan_pdf_extract_text` of the same file
> (identical; the 1.11.1 checker fails the diff). See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**. Verified 2026-11-12 against bayan 1.11.1 (`scripts/pdfcheck.py` at the working tree), with
the PDF written by bayan 1.11.1 as bundled in the cyrius 6.7.18 stdlib.
**Placement:** unpinned.
**Discovered:** 2026-11-12, by mneme 1.3.0's move of its PDF export onto `bayan_pdf_*`. Its encoding fixture
(`Café, naïve and “quoted” — 50 €`) read back exactly through `bayan_pdf_extract_text`, but `pdfcheck.py --text`
printed `Café, naïve and quoted  50 `, which looks like the writer dropped the dash, the quotes and the euro.
**Severity:** Low. This is a checking tool, not the library, and the PDF is correct. But `--text` is the documented
way to check your own output: `docs/examples/pdf_report.cyr`'s header and `tests/pdf_fixture.cyr` both say to run
it. On WinAnsi text it reports characters as missing that are present, so a consumer verifying an encoding fix is
told the fix failed.
**Affects:** `scripts/pdfcheck.py`, `Pdf.page_text`. Every show-text decode:
- the `Tj` arm: `out.append(v.decode("latin-1"))`;
- the `TJ` arm: `out.append(e.decode("latin-1"))`;
- the `'` / `"` arm: `out.append("\n" + v.decode("latin-1"))`.

## Summary

bayan's writer declares `/Encoding /WinAnsiEncoding` on every standard-14 font and transcodes show-text to CP1252,
so `—` is byte 0x97, `“` and `”` are 0x93 and 0x94, and `€` is 0x80. `page_text` ignores the font's `/Encoding` and
decodes every string as Latin-1. Latin-1 and CP1252 agree on 0x00–0x7F and 0xA0–0xFF, so `Résumé` and `½` come out
right. In 0x80–0x9F they disagree: Latin-1 maps those 32 bytes to the C1 control characters U+0080–U+009F. The
checker therefore prints invisible controls where the file holds:

`€ ‚ ƒ „ … † ‡ ˆ ‰ Š ‹ Œ Ž ‘ ’ “ ” • – — ˜ ™ š › œ ž Ÿ`

These are exactly the characters most prose uses outside ASCII: dashes, curly quotes, the ellipsis and the euro.

`bayan_pdf_extract_text` gets them right. `bayan_pdf_from_winansi` maps CP1252, and the five undefined codes (0x81
0x8D 0x8F 0x90 0x9D) become U+FFFD. So bayan's two readers disagree about bayan's own output.

## Reproduction

`repros/2026-11-12-pdfcheck-text-decodes-winansi-as-latin1.cyr` writes `/tmp/pdfcheck_winansi.pdf`: one line of the
0x80–0x9F characters and one Latin-1 line, both in Helvetica. It reads the file back with
`bayan_pdf_extract_text`, and its exit code counts wrong rows, 0 today, because the writer and bayan's reader are
right. The checker is the part the exit code cannot see:

```
cyrius build --no-deps docs/development/issues/repros/2026-11-12-pdfcheck-text-decodes-winansi-as-latin1.cyr /tmp/pdfcheck_winansi
/tmp/pdfcheck_winansi; echo "exit=$?"                          # exit=0
python3 scripts/pdfcheck.py /tmp/pdfcheck_winansi.pdf --text | cat -A
```

The file holds `dash \x97 quotes \x93x\x94`. The checker prints `dash M-BM-^W quotes M-BM-^SxM-BM-^T ...`, which is
U+0097, U+0093 and U+0094 encoded as UTF-8: C1 controls a terminal shows as nothing. The Latin-1 line
(`Résumé, naïve, ½, ©`) prints correctly.

## Proposed fix

Decode each string with the encoding of the font that is current when it is shown, as a viewer does:

1. Track the font name from the last `Tf` operand.
2. Resolve it through the page's `/Resources /Font` (inherited resources included) to its `/Encoding`.
3. Decode with `cp1252` for `/WinAnsiEncoding`, with `errors="replace"`. That gives U+FFFD for the five undefined
   codes, the same as `bayan_pdf_from_winansi`.
4. Keep `latin-1` for everything else: no `/Encoding` (StandardEncoding), `/MacRomanEncoding`, or a `/Differences`
   dict. That is an approximation, as today, and `page_text`'s docstring should say so.

**The one-line alternative**, `cp1252` everywhere, fixes every file bayan writes. It would mis-decode a PDF whose
font has no `/Encoding`, though, and such PDFs are exactly the pre-bayan files the checker is meant to diagnose.
mneme's PDFs up to 1.2.x are one example. So the per-font lookup is the right shape.

**A test that would have caught it:**
- have `tests/pdf_fixture.cyr` (or a new fixture) write the 0x80–0x9F line;
- add a CI step that compares `pdfcheck.py --text` against the expected UTF-8, so the checker is held to bayan's
  own reader.

## Consumer-side workaround

None needed in a consumer's code. To check WinAnsi text, use `bayan_pdf_extract_text`; mneme's
`tests/io_export_pdf.tcyr` does. You can also decode the content-stream bytes as CP1252 yourself. `pdfcheck.py`
without `--text` (the structural check) is unaffected.
