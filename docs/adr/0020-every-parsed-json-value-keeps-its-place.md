# 0020 — Every value the JSON parser makes keeps its place in the text

**Status**: Accepted
**Date**: 2027-01-01 (bayan 1.11.12)

## Context

A program reads a document into the tree and finds out afterwards that a field is of the wrong kind: `tick` is a string
and has to be a whole number. A good message says where. Until 1.11.12 bayan could say it for a number alone
(`bayan_json_v_num_pos`, 1.11.2), and for a text that is no JSON (`bayan_json_state_error_pos`). joshua's port filed it:
over a recording with thousands of frames, "`tick` has to be a whole number" finds nothing.

serde_json names the line and the column, and its column is not one rule: for a string, a number, `true`, `false` and
`null` it is where the value **ends**, for `[` and `{` it is the bracket. So a port that wants the same message needs the
end of a value as well as its beginning.

A cell of the tree is 24 bytes: a tag, a payload, and a word that was reserved. Two things used that word. A number that
the JSON parser made kept its offset and length there, and a string that the TOML parser made from a date kept its kind,
1 to 4 ([ADR 0013](0013-toml-parses-into-the-json-value-tree-strictly.md)), which
`bayan_toml_v_datetime_kind` returned as it stood, for any string.

## Decision

**Every cell the JSON parser makes holds the span of its text, always, in the form a number already had: the offset in the
low 32 bits, the length in the high 32.** `bayan_json_v_pos(v)` reads the beginning and `bayan_json_v_end(v)` the offset
just past the last byte, so `buf[pos, end)` is the value as it was written, its quotes or brackets included.

- **-1 where there is no place**: 0, a value built by hand or made by yaml or TOML, one that begins past 4 GiB or is as
  long as that. `bayan_json_v_num_pos` and `_num_len` are for a number's text and answer as before.
- **The word has one reader for each use, and the high half tells them apart.** A span's length is never 0, and a kind's
  high half always is. `bayan_toml_v_datetime_kind` answers 0 when the high half is not 0. Without that a JSON string
  would read as a date of some unknown kind.
- **No option.** A test for the option would run where the store runs, once for each value, and cost about as much.
- **An end and not a length.** `_len` beside `bayan_json_v_arr_len` and `_obj_len` reads as a count.
- A value that a program moves into another tree keeps the place it had in its own text.
- **The place of a pair's name is read back, not kept.** `bayan_json_v_obj_key_pos(v, i, buf, len)` walks from where the
  value begins, over the colon and the name, to its opening quote. A pair is 16 bytes, the name and the value, with no
  room for a third word, and a message about a name that is there twice is rare. So the caller hands over the text, and the call
  costs the length of the name.

## Consequences

- **Positive** — a program can say where a value of the wrong kind stands, and where the object stands that misses a field,
  by line and column if it counts the newlines in front.
- **Positive** — a cell stays 24 bytes, and a tree takes no more memory.
- **Negative** — the parser makes and stores one more word for each value but a number, 30 instructions in a plain build. On a
  telemetry body of 4.6 KB that is 0.9 % of the parse, 1.3 % in an optimized build. The worst case is a list of nothing but
  `true`, `[]`, `{}`, `""` and `null`: 3.6 % and 5.4 % ([benchmarks](../benchmarks.md#11112-three-builds)).
- **Negative** — the word is private, but a program that read it by hand sees spans there now.
- **Neutral** — yaml and TOML trees keep no places. For yaml that was decided at 1.11.2, for numbers. For TOML the roadmap
  has it, with what it costs.

## Alternatives considered

- **A pair of 24 bytes**, to keep the name's place too. Every object of every program would pay for it with memory.
- **Keep places behind a parse option**, as the filing allowed. It saves the store only for the programs that do not ask, and
  adds a test to all of them. A caller that learns too late that it needs a place would parse again.
- **A table of places beside the tree.** It leaves the cells alone, and costs a lookup by address, an allocation, and a
  second thing to hand around with the tree.
- **A cell of 32 bytes.** A third more memory for every tree, to keep apart two uses that the word can hold.
