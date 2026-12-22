# 0018 — A PDF document owns what is cached on it, and carries its own budgets

**Status**: Accepted
**Date**: 2026-12-10 (bayan 1.11.3)

## Context

The 1.11.3 audit ([report](../audit/2026-12-10-audit.md)) found the same two mistakes many times over in
the PDF module.

**Caches with the wrong owner.** Most entry points have an `_a` form that takes an allocator, and the
obvious use is one arena, reset per page or per request. But `bayan_pdf_stream_data_a(a, doc, st)`
decoded through `a` and kept the bytes on the stream's cell, which lives as long as the document, and
`bayan_pdf_to_bytes_a(a, doc)` grew the document's object table through `a`. After the reset the next
page read, and the next write wrote, memory that belonged to someone else. Other caches had no owner at
all: the object-stream record and the table of decompression totals were module globals, so two threads
reading two documents could be handed each other's objects.

**Work with no budget.** Flate output (1.5.0) and page content (1.11.1) were limited per document.
Nothing else was, and a PDF lets a few bytes ask for a great deal of work in more ways than those two:
objects that name one another, object streams read in turn, a page tree that names one page many times,
font maps, text, malformed operands. Kilobytes of file took gigabytes of heap, or minutes.

Both are about what a *document* is responsible for, and each was patched locally before
(CYRIUS-2026-0045 was one such patch). So the rule is written down.

## Decision

1. **Anything cached on a document is allocated from the document's allocator**, never from the
   caller's `a`. `a` serves only what the call returns and its scratch. A caller that resets `a` after
   using the result has then done nothing wrong.
2. **No PDF state lives in a module global**, except the last-error mirror and the installed hooks, which
   are documented as such. A memo that concerns a document is a slot of the document's record.
3. **A failure is cached like a success.** An object, an object stream, a decoded stream or a font map
   that failed stays failed in that document, its reason recorded once.
4. **Every kind of work a file can ask for is charged to a budget of the document**, at the point where
   it is done, and is refused by name past the limit. The limits are named constants, each with a note
   on what it bounds and why that number, set far above real files:

   | Constant | Bounds |
   |---|---|
   | `_PDF_MAX_CELLS` | parsed objects: one cell a value, four an array or dictionary, one per 32 bytes scanned; from 1.11.8, one an element of a `/Contents` array each time a page joins it |
   | `_PDF_MAX_WALK` | repeated visits in the page tree, charged by the dictionary's size |
   | `_PDF_MAX_INFTOT` | what the filters read and write, every filter |
   | `_PDF_MAX_CONTENT` | page content handed out, and content read again after malformed tokens |
   | `_PDF_MAX_CMAP` | work on the fonts' CMaps |
   | `_PDF_MAX_TEXT` | extracted text |
   | `_PDF_MAX_REFS`, `_PDF_MAX_FILTERS`, `_PDF_MAX_TRAILER` | nesting of resolutions, filters on a stream, trailer keys |

   A charge whose refusal nobody reads bounds nothing (1.11.8): the walk that tells a Form XObject from an
   image charged its bytes and went on. Nor does one a refusal returns before: a number past an i64 was not
   charged for the zeros in front of it. And a budget counts what is parsed, while a file can name one long
   object from many places at six bytes a time: what is done at each *naming* is either charged (a
   `/Contents` element) or made small whatever the object's size (a glyph name, a shared `/Encoding` or
   `/DecodeParms`). `tests/pdf_scaling.cyr` checks the second kind by time, which is all that shows it.
5. **A document frees nothing by itself.** The reader's header says so: give it an arena, or another
   allocator you reset as a whole, and reset it after a refused parse too.

## Consequences

- **Positive** — the arena-per-page pattern is safe. Documents on different threads do not touch each
  other. The cost of a hostile file is bounded by constants that can be read in one place. The audit's
  amplification repros fall from gigabytes to tens of megabytes, or to a named refusal.
- **Negative** — a stream decoded through a per-page arena no longer lands in it: decoded bytes stay until
  the document's allocator is reset, and a caller that wanted them bounded per page must parse per page.
  A document past a limit that 1.11.2 read is refused; the limits are private constants, so a caller who
  meets one has to say so in an issue. The page walk costs 3 to 4% more.
- **Neutral** — freeing one document on an allocator that frees (a `bayan_pdf_free`) is still not
  possible. It is on the roadmap.

## Alternatives considered

- **Cache only when `a` is the document's allocator** — keeps the old ownership, and decodes a shared
  stream again for every page otherwise. Each decode is charged to the same budget, so an ordinary file
  whose pages share a large stream would run out of it.
- **Decode into `a` and copy into the document** — the same memory on the document, and the peak doubled.
- **One combined work counter** — simpler, but a refusal would not say what the file did too much of, and
  the units (bytes, cells, visits) do not add up to anything a reader could check.
- **A time limit** — not reproducible, and it refuses honest files on slow machines.
