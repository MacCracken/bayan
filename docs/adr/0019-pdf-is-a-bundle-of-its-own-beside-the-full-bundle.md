# 0019 — PDF is a bundle of its own, beside the full bundle and not in it

**Status**: Accepted
**Date**: 2026-12-18 (bayan 1.11.6), the user's decision, for cyrius 6.7.22. Supersedes
[ADR 0007](0007-per-format-sublibs-beside-the-full-bundle.md) on one point: the full bundle no longer
carries every format.

## Context

cyrius folds `dist/bayan.cyr` as `lib/bayan.cyr`, and other stdlib files include that fold
([architecture note 002](../architecture/002-one-copy-of-each-module-per-program.md)), so its size is
paid by programs that never chose bayan. PDF was the largest part of it. Measured on bayan 1.11.5 with
cyrius 6.7.21 (x86_64, `--no-deps`, no dead-code pass; the program includes the bundle and calls
nothing):

| | The full bundle's source | A program that only includes it |
|---|---|---|
| with `pdf.cyr` and `pdf_flow.cyr` (1.11.5) | 1,348,416 B | 714,976 B |
| without them | 749,169 B | 475,552 B |

So 44% of the source went into every build that includes bayan, for a format most of them never touch.
A dead-code pass (`CYRIUS_DCE=1`) drops the unused functions from the binary, not from what the
compiler reads.

The way out ADR 0007 gave, a sublib in place of the full bundle, does not work for PDF plus something
else. `bayan-pdf` and the full bundle both declared the PDF modules' `const`s, and cyrius refuses a
`const` declared twice, so a program had to choose one of the two.

The PDF modules are the ones that can leave. They name nothing of any other bayan module, by design
(ADRs [0001](0001-flate-via-hooks-not-a-sankoch-dependency.md) and
[0002](0002-pdf-objects-do-not-reuse-the-json-value-tree.md)), no other module names them, and they
have no legacy aliases.

## Decision

**`src/pdf.cyr` and `src/pdf_flow.cyr` leave `[lib]`. `[lib.pdf]` stays exactly those two modules, and
`dist/bayan-pdf.cyr` is the only bundle that carries them.** The user decided it on 2026-12-18: the
heaviness in bayan comes from PDF being in the full bundle, so PDF is dropped from there and becomes a
secondary dependency, and bayan and bayan-pdf do not overlap and co-exist. Asked to confirm: "Split it".

- A program that wants both includes both, in either order. They share no top-level name, and neither
  names a function of the other.
- cyrius vendors the two side by side, as `lib/bayan.cyr` and `lib/bayan-pdf.cyr`.
- No public name is renamed or removed, and no function behaves differently.
- The other sublibs are as ADR 0007 left them: the full bundle holds their modules, and one of them
  beside it is still refused, or silently wins (note 002).
- The contract is checked, not assumed. `scripts/bundle-split.sh` reads both bundles' declarations and
  builds and runs a program with both in each order, and one with `bayan-pdf` alone from the leaves its
  sidecar names. CI runs it on x86_64 and on aarch64.

## Consequences

- **Positive** — a program that includes bayan for anything but PDF compiles 599,247 bytes less source,
  and without a dead-code pass its binary is 239,424 bytes smaller.
- **Positive** — PDF and the rest of bayan can be in one program from two released bundles. With both,
  the program above is 714,976 bytes in either order, what the full bundle alone cost before.
- **Negative** — it breaks callers in a patch release: a program that calls `bayan_pdf_*` through the
  full bundle stops compiling until it adds `bayan-pdf`. The compiler names the missing function, so it
  cannot go unnoticed, and the repair is one include.
- **Negative** — "the full bundle" now means every module but PDF. Its name does not say so; the README,
  `cyrius.cyml` and this record do.
- **Neutral** — a later module that other modules neither name nor are named by could leave the same
  way. This decision is about PDF's size, and moves nothing else.

## Alternatives considered

- **Keep PDF in the full bundle** (ADR 0007). Every program that includes bayan, or a stdlib file that
  includes bayan, keeps compiling it.
- **Gate the PDF modules behind a `#define` in the full bundle.** ADR 0016 rejected this shape for
  markdown: an include the manifest prepends cannot see the define in time. It would also leave
  `bayan-pdf` unable to sit beside the full bundle.
- **Have the full bundle include `bayan-pdf`.** One name for callers, and the same source compiled.
