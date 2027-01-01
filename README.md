# bayan

> **Data-format, document and big-integer distfile for the AGNOS-lineage
> Cyrius ecosystem** — `json`, `yaml`, `toml`, `cyml`, `csv`, `base64`,
> `pdf`, `bigint` (u256) and `u128`. Carved out of the Cyrius stdlib so
> bare-metal / firmware consumers don't drag data-format code into kernel
> objects. Foldable into stdlib byte-identical per the sandhi pattern.

**bayan** (Arabic بيان — *statement, exposition, clear data*) is the home
for the data-domain modules that don't belong in the primitives-only
stdlib floor. Written in [Cyrius](https://github.com/MacCracken/cyrius).

## Status

The current version is [`VERSION`](VERSION); surface area, test counts, dependency gaps and in-flight
work live in [`docs/development/state.md`](docs/development/state.md), and what each release changed,
with a "what to re-check" box where an answer moved, in the [CHANGELOG](CHANGELOG.md). This file
carries no numbers, so it cannot go stale on them. bayan is folded into `cyrius/lib/bayan.cyr`, and from
cyrius 6.7.22 its PDF modules beside it, into `cyrius/lib/bayan-pdf.cyr`.

Re-pinning across several releases? Read the box of each one between: they name every answer to valid
input that changed (TOML strings decoded and sections reshaped at 1.5.3 and 1.5.4, csv and cyml at
1.7.0, JSON numbers and strings at 1.11.2, and others). ⚠ From 1.11.6 the full bundle carries no PDF: a
program that calls `bayan_pdf_*` includes [`bayan-pdf`](#bundles) too.

## Modules

| Module | Public prefix | Surface |
|--------|---------------|---------|
| `pdf`    | `bayan_pdf_*`    | **in `bayan-pdf` only** (1.11.6). PDF writer + reader: pages, standard-14 fonts with real AFM metrics, the caller's TrueType fonts embedded as subsets and font sets (1.11.2), text and graphics operators, metric word wrap, xref tables **and** 1.5 xref streams, object streams, text extraction |
| `pdf_flow` | `bayan_pdf_flow_*`, `bayan_pdf_table_*` | **in `bayan-pdf` only** (1.11.6). A flow layer (paragraphs, headings, rules, page breaks, a numbered footer) and tables that break across pages, over the PDF writer (1.11.2) |
| `json`   | `bayan_json_*`   | parser + tagged value tree + builder + streaming + JSON-pointer; numbers and strings read as serde_json reads them (1.11.2); every parsed value keeps its place in the text, for a message that says where (1.11.12) |
| `yaml`   | `bayan_yaml_*`   | pragmatic YAML subset into json's value tree, plus frontmatter split |
| `toml_tree` | `bayan_toml_v_*` | TOML 1.0.0 into json's value tree, strict: it accepts and refuses what Python's `tomllib` does (1.11.0); a tree written as TOML, and a date made by hand (1.11.12) |
| `toml`   | `bayan_toml_*`   | tables + key/value parse, quoted and dotted keys, inline tables, spec-correct string decoding (basic, literal, both multi-line forms), escape/unescape helpers, array-value access, per-value kind |
| `cyml`   | `bayan_cyml_*`   | Cyrius config (entries/docs, env expansion), read and written (1.11.12) |
| `csv`    | `bayan_csv_*`    | line parse / escape / write |
| `base64` | `bayan_base64_*` | standard + URL alphabet, encode/decode, through an allocator or into a caller's buffer (1.11.2) |
| `bigint` | `bayan_u256_*`   | 256-bit unsigned int (add/sub/mul/mod, modular arithmetic, hex) |
| `u128`   | `bayan_u128_*`   | 128-bit unsigned int (full arithmetic + bitwise + divmod) |
| `markdown` | `bayan_markdown_*` | CommonMark 0.31.2 to a node tree and HTML, with GFM's tables, task lists, strikethrough and autolinks, and wiki links, behind flags (1.9.0) |
| `dtoa`   | `bayan_f64_*`, `bayan_f32_*` | f64 ⇄ decimal: Grisu2 out, correctly rounded parse in (1.5.7; the stdlib's `f64_parse_n` behind bayan's lenient NaN / Inf front from 1.5.14), used by `json`; serde_json's and Rust's shortest f64 and f32 text (1.11.2) |
| `tz`     | `bayan_tz_*`     | TZif files and POSIX `TZ` strings into a zone, and the local zone as glibc chooses it (1.11.2, from darshini) |

### Bundles

| Bundle | Carries | Beside `bayan.cyr`? |
|---|---|---|
| `bayan.cyr`, the full bundle | every module above but `pdf` and `pdf_flow`, and the back-compat aliases | — |
| `bayan-pdf` | `pdf`, `pdf_flow`; the only bundle that does (1.11.6) | **yes**, in either order |
| `bayan-json` | `dtoa`, `json` | no |
| `bayan-yaml` | `dtoa`, `json`, `yaml` | no |
| `bayan-toml-tree` | `dtoa`, `json`, `toml_tree` | no |
| `bayan-markdown` | `markdown` and its generated tables | no |
| `bayan-toml`, `-cyml`, `-csv`, `-base64`, `-u128`, `-bigint`, `-tz` | that one module | no |

`cyrius distlib <name>` emits `dist/bayan-<name>.cyr` — the self-contained
closure of one format's entry points, with a `.deps` sidecar listing
the stdlib leaves it needs. Most are for a consumer that wants one parser *instead of* the full
bundle, which holds their modules already, so the two must not both go in one program
([why](docs/architecture/002-one-copy-of-each-module-per-program.md)).

`bayan-pdf` is the other kind: PDF was close to half of the full bundle, so from 1.11.6 it is a bundle
of its own that sits *beside* it ([ADR 0019](docs/adr/0019-pdf-is-a-bundle-of-its-own-beside-the-full-bundle.md)).
The two share no name, and CI builds and runs a program with both in each order
(`scripts/bundle-split.sh`).

### Back-compat aliases

For the migration window, `src/_compat.cyr` forwards every legacy
cyrius-stdlib name (`json_parse`, `u256_add`, `base64_encode`, …) to the
canonical `bayan_*` API. Downstream consumers keep building unchanged
until they re-pin and migrate; the aliases are deprecated and will be
removed once the ecosystem has moved over. `yaml` and `pdf` are new API
with no legacy names, so they have no aliases.

## Build

```sh
cyrius deps                              # resolve stdlib deps
cyrius build src/main.cyr build/bayan    # compile the smoke (exits 42)
cyrius test                              # run tests/*.tcyr
cyrius distlib --all                     # regenerate dist/ (the fold artifacts)
```

## Consuming

Every bundle opens with a compile-verified `# Requires` block that includes
the stdlib leaves its `.deps` sidecar names (cyrius ≥ 6.6.18 distlib), so
the bundle alone is enough. From 1.5.14 `bayan_f64_parse` delegates to the
stdlib's `f64_parse_n`, so a bundle needs cyrius ≥ 6.7.9 to compile. From 1.11.4 the TOML tree
parser reads a float of any length, so a float whose exponent is past 999,999 reads right only
on cyrius ≥ 6.7.20 (an older `f64_parse_n` cuts such an exponent short, and 1.11.3 refused it).
From 1.11.5 the buffer a vec or a string builder outgrows is given back by the stdlib, which does
that from cyrius 6.7.21: through an allocator that frees, an older cyrius keeps those buffers, and
bayan 1.11.4 on 6.7.21 frees them twice:

```cyrius
include "lib/bayan.cyr"
include "lib/bayan-pdf.cyr"    # only if the program calls bayan_pdf_*; either order
```

⚠ **A hand-written include list needs three leaves that came later**, each before `lib/bayan.cyr`,
and vendored (the `.deps` sidecars name them, so `cyrius deps` does that):

| Leaf | Since | Needed by | Why |
|---|---|---|---|
| `lib/math.cyr` | 1.5.14 | the full bundle; json, yaml, toml-tree | `bayan_f64_parse` delegates to the stdlib's `f64_parse_n` |
| `lib/slice.cyr` | 1.11.1 | the full bundle; json, yaml, toml-tree | json's parsers read the document through bounds-checked slices |
| `lib/hashseed.cyr` | 1.11.1 | the full bundle; json, yaml, toml-tree, toml | the key sets hash a peer's keys with the stdlib's per-process seed |

From 1.11.2 bayan needs **no** stdlib `unicode` module: markdown reads its own generated tables
(1.9.0 to 1.11.1 required all seven `lib/unicode` files, about 300 KB of literals in every program
that included bayan).

### An optimized build

bayan is compiled into the program that includes it, so the optimized build of the library is the program's own switch: from
cyrius 6.8.8, `cyrius build --release`, or `release = true` under `[build]` in the program's `cyrius.cyml`, on x86_64 Linux,
Intel macOS and agnos ([what it gains](docs/benchmarks.md#11112-three-builds)).

### PDF compression is opt-in

`bayan_pdf_*` (in `lib/bayan-pdf.cyr`) does **not** depend on `lib/sankoch.cyr`. bayan folds into
cyrius's stdlib, and a hard include of sankoch from a folded module would
create a module-ordering hazard there for a filter many consumers never
touch. So `FlateDecode` / `FlateEncode` is reached through hooks you
install:

```cyrius
include "lib/bayan-pdf.cyr"
include "lib/sankoch.cyr"
bayan_pdf_set_inflate(&zlib_decompress);
bayan_pdf_set_deflate(&zlib_compress);
```

Without them the writer emits valid uncompressed PDFs and the reader
reports a specific error on a compressed stream — never silent garbage.

If you parse untrusted PDFs, install a ratio-capped wrapper around
`zlib_decompress_with_ratio_cap` rather than the bare entry: the
four-argument hook signature cannot express sankoch's ratio limit, so
bayan's own defence is the destination cap it passes plus a per-document
total budget.

## Documentation

- [`docs/development/state.md`](docs/development/state.md) — live state snapshot
- [`docs/development/roadmap.md`](docs/development/roadmap.md) — open work, by release slot (1.x.x)
- [`docs/benchmarks.md`](docs/benchmarks.md) — captured by `cyrius bench`
- [`docs/adr/`](docs/adr/) — architecture decision records
- [`CHANGELOG.md`](CHANGELOG.md) — complete from 1.0.0

## License

GPL-3.0-only
