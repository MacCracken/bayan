# 0016 — markdown carries its own Unicode tables, generated from the stdlib's

**Status**: Accepted
**Date**: 2026-12-07 (bayan 1.11.2)

> **Update 2026-12-19 (1.11.7)** — the pin moved to cyrius 6.7.23, and the parity program went red as it was meant to:
> the stdlib's data is Unicode 18.0.0 there and its decoder strict. Both are regenerated or rewritten here (813 class runs, 208
> delta runs, 105 multi-code-point folds, 11,436 bytes). The figures below are 1.11.2's.
>
> **Update 2026-12-22 (1.11.8)** — the cyrius-side fix the text below calls open shipped in cyrius 6.7.21: a build with
> `CYRIUS_DCE=1` drops the literals and globals that only dead code reads. The decision stands, because a build without it
> still keeps them all: on 6.8.0 a JSON-only program with two `lib/unicode` files added has 206,024 writable bytes, and
> 53,912 without. CI's footprint step built with `CYRIUS_DCE=1` and so had stopped being able to fail; it builds without
> now, and builds the program with the two files too, to see that one fail.
>
> **Update 2026-12-29 (1.11.10)** — from cyrius 6.8.6 `cyrius build` runs that pass by default, so CI's step says
> `CYRIUS_DCE=0` for both programs. The decision stands for a build without the pass, and for one on an older cyrius.

## Context

From 1.9.0 `src/markdown.cyr` called the stdlib's `unicode_category` (the general category around an
emphasis delimiter: CommonMark's Unicode whitespace and punctuation) and `unicode_fold` (full case
folding of a link label). So the full bundle's `# Requires` block named all seven `lib/unicode/`
files, and cyrius's DCE drops unreachable functions but keeps every string literal and global. Any
program that included `lib/bayan.cyr` carried about 300 KB of tables, whatever it called: abaco's
smoke binary, which calls powmod and the flat JSON parser, grew from 82,952 to 424,088 bytes when its
pin crossed cyrius 6.7.13 (issue 2026-10-31). bodh's scaffold, which calls nothing of bayan's, went
from 31,048 to 403,240.

The 1.9.0 advice, "use a sublib other than `bayan-markdown`", does not reach anyone who gets bayan
from the stdlib: the fold ships `lib/bayan.cyr` alone (ADR 0007), and the stdlib's own `sigil`,
`yantra`, `ws` and `ws_server` include it.

The filing offered three fixes: ship per-format sublibs in the fold (cyrius's fold, not bayan's to
change), gate markdown behind a `#define` in the full bundle, or include only the five unicode files
markdown uses (half the cost). A cyrius-side fix, DCE dropping literals only dead code reads, is filed
in cyrius and not proposed there.

## Decision

**markdown reads `src/markdown_unicode.cyr`, a module bayan generates from the stdlib's own Unicode
data, and bayan requires no `lib/unicode` module at all (the user's decision at 1.11.2).**

- **Generated, not written.** `scripts/gen-md-unicode.py` reads `lib/unicode/_categories_data.cyr`
  and `_casefold_data.cyr` as vendored at the pin (Unicode 17.0.0) and writes only what markdown asks:
  a class per code point (other, Zs, the P categories, the S categories) in 805 runs, and the full case
  folding in 199 delta runs and 104 multi-code-point folds. 11,220 bytes of literal, against about
  300 KB. CI regenerates it and requires no change.
- **Held to the stdlib, code point by code point.** `tests/md_unicode_parity.cyr` includes
  `lib/unicode` and compares the class and the fold for every code point 0..0x10FFFF (and 9 outside
  it), and the UTF-8 decoder markdown now carries against the stdlib's on 41,348,160 inputs. A pin
  move that changes the stdlib's tables turns it red until the table is regenerated.
- **markdown's surface is unchanged**: the same calls, the same answers (the 665 spec vectors, the fuzz
  harness and the scaling checks pass byte for byte), and nothing for a caller to define or include.

## Consequences

- **Positive** — a program that includes the full bundle and calls only JSON carries 76,896 writable
  bytes, not 373,856 (the filing's repro now exits 0), and the stdlib modules that include
  `lib/bayan.cyr` stop dragging the tables into their consumers. The lookups also got cheaper: a class
  in 0.20× `unicode_category`'s time, a fold in 0.67× `unicode_fold`'s.
- **Negative** — bayan holds a second copy of part of the stdlib's Unicode data, which is the shape
  bayan exists to remove elsewhere. The generator and the parity program are what keep it a copy and
  not a fork: it cannot drift without CI saying so.
- **Neutral** — a hand-written include list that still names `lib/unicode/categories.cyr` and
  `casefold.cyr` before bayan keeps compiling (bayan's names are `_mdu_*`); it just carries the tables
  again. The cyrius DCE filing stays open: it would fix the same cost for every module, not just this
  one.

## Alternatives considered

- **Gate markdown behind `BAYAN_MARKDOWN`** — the default bundle gets small, but every markdown caller
  that takes bayan from the stdlib must add a define (which an auto-prepended `[deps]` include cannot
  see in time) and the unicode includes: a breaking change through the fold, for a size problem.
- **Require only the five files markdown uses** — halves the cost and keeps ~150 KB in every program.
- **Ship per-format sublibs in the fold** — would make the 1.9.0 advice true, but it is cyrius's fold
  to change, and it leaves every consumer of the full bundle (and of `sigil`, `ws`, `yantra`) paying.
