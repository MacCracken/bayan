# 0021 — TOML and CYML are written in one shape, and what they cannot say is refused

**Status**: Accepted
**Date**: 2027-01-01 (bayan 1.11.12)

## Context

bayan read TOML (since 1.0.0, into the tree since 1.11.0) and CYML, and wrote neither. A game's editor loads a level and saves
it, so each program put the rest together by itself: names, tables and lists of tables, in an order in which they can be read
back. kiran had written its own, and joshua's port was about to, from Rust's `toml::to_string_pretty`.

A CYML file has the same need and another trap: a body that holds an `[[entries]]` line reads as two entries.

In TOML the order is the part that goes wrong. A header holds until the next header, so a value that is written behind a table
belongs to that table, and a file that looks right reads as another tree. And a tree can hold what TOML has no word for.

There is more than one right text for a tree. TOML allows dotted names, inline tables and four kinds of strings, and the tree
does not remember which of them a file used ([ADR 0013](0013-toml-parses-into-the-json-value-tree-strictly.md)).

## Decision

**`bayan_toml_v_build` writes any tree of json's cells as one TOML document of one fixed shape, which `bayan_toml_v_parse` reads
as the same tree. What TOML cannot say is refused, with a reason, and never changed.**

The shape:

- In a table the values come first, `key = value`, one line each; then its tables and its lists of tables, each under a header
  with its whole name. The values keep their order among themselves and the tables theirs.
- A table whose names are all tables gets no header. An empty one gets it, or it would be lost.
- A list that holds tables and nothing else, and at least one, is `[[name]]` sections. Any other list is one line, as the
  filing asked, and a table in it is inline.
- A name is bare where TOML allows it. A string is a basic string on one line. A float has the shortest digits that read back,
  as `bayan_f64_to_json_serde` writes them. A date is its own text.
- There are no options.

Refused, with the reason in `bayan_toml_v_last_error()` or the caller's state: a root that is no table, a null, an integer past
i64, a name that is there twice in one table, text that is not UTF-8, a date cell whose text is no date of its kind, and more
than 128 levels. Where the value came from a JSON text, the error's position is its place there
([ADR 0020](0020-every-parsed-json-value-keeps-its-place.md)).

**A program can make a date**: `bayan_toml_v_datetime_new(text)`. Without it a program could write a date only if it had read one.

**`bayan_cyml_doc_build` writes a CYML document, and `bayan_cyml_parse` reads the text as the same one.** The headers are text
there, as they are for the reader: `bayan-cyml` carries no TOML, so a program writes a header's tree first and hands the text
over.

- An entry gets an `[[entries]]` line, its header, a `---` line and its body. An entry without a body gets no `---` line, and
  comes back without one; an empty body is another thing.
- A file without a marker is handed out by the reader as one entry whose header is the document's, at the same address. That is
  how the writer knows it, and writes it without a marker. `bayan_cyml_doc_set_header` changes both on such a document. Without
  that, an editor that reads a file, gives it a new header and saves it would write the old header as an entry's.
- Refused is an `[[entries]]` line in any text, and a `---` line in an entry's header, because the file would read as another
  document. `bayan_cyml_doc_check` names the reason and the entry. It is a function and not an error slot, so that a program may
  hold two copies of the module ([architecture note 002](../architecture/002-one-copy-of-each-module-per-program.md)).
- White space at the ends of a text is written and not refused. The reader trims it, so it does not come back.

## Consequences

- **Positive** — a program reads, changes and saves a TOML file with the calls it has for JSON.
- **Positive** — the promise is checked against a reader that is not bayan's. CI writes 20,000 random trees and has Python's
  tomllib read them; `tests/write.fcyr` takes 200,000 more back through bayan's own.
- **Negative** — a program that reads a file and saves it loses its comments, its empty lines, how its numbers and strings were
  spelled, and which tables were inline or dotted. None of them is in the tree. An editor that has to keep them has to edit the
  text.
- **Negative** — a header repeats the whole name of its table, as TOML has it. 42 KB of JSON with one name of 32 KB above 1,000
  tables become 33 MB of TOML. The caller's allocator is the limit.
- **Negative** — the two formats meet in one name. A list of tables named `entries` is written by TOML as `[[entries]]`, which
  no CYML header can hold, so the CYML writer refuses it.
- **Neutral** — the text is not `to_string_pretty`'s: toml 0.8 writes a list of two or more values over several lines. Whoever
  compares files byte for byte with the ones a Rust program wrote sees a difference once.

## Alternatives considered

- **Write a null by leaving its name out**, as some writers do. The text then reads as another tree, in silence, and the program
  that saved it finds out at the next load.
- **Write the last of two values with one name.** The flat parser resolves a name that is there twice so. But the tree parser
  refuses it, and a tree can have one only when a program made it, which is then the program's mistake to hear of.
- **Options for the shape** (width, several lines, literal strings). Nobody has asked, and each one is a shape to test against
  the reader.
- **A writer for the flat parse** (`bayan_toml_parse`'s sections). A section's name is one dotted string there, so `a.b` the
  name and `a.b` the path look alike.
