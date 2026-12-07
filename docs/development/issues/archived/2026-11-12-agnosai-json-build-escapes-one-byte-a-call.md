# `bayan_json_v_build` escapes a string with one builder call per byte

> **RESOLVED — bayan 1.11.2 (2026-12-07).** The proposed fix landed: the bytes before the
> next one that needs an escape go in one append, found a word at a time; punctuation and numbers go
> in by length, with no strlen; a string's room is taken once; and the result is copied a word at a
> time. A 4 KiB string of letters builds in 10.7 µs, where 1.11.1 took 331.8 µs on the same host
> (best of 11, under load; agnosai measured 147.7 µs on a quieter one): 31× faster. Every byte
> 0x00..0xFF mid-run comes out as the per-byte loop wrote it (`tests/json_serde.tcyr`). See
> CHANGELOG [1.11.2].

**Filed by**: agnosai (2.5.0, the crew log, its ADR 036)
**Date**: 2026-11-12
**Version**: bayan 1.11.1, as folded into cyrius 6.7.18
**Severity**: Low — every answer is right; serializing text is about ten times slower than it needs to be.

## What happens

`_jb_append_string_a` walks a string a byte at a time and appends each byte with its own
`str_builder_add_cstr_a` call, through a two-byte stack buffer, so a plain byte costs a `strlen`, a
grow check and a one-byte `memcpy`. Measured on cyrius 6.7.18, x86_64, a 4 KiB string of letters
(nothing to escape), 5,000 builds each, in an arena reset each time:

| Renderer | Per build | Per byte |
|---|---|---|
| `bayan_json_v_build_a` | 147.7 µs | 36 ns |
| a walker that appends each run of plain bytes in one call | 13.9 µs | 3.4 ns |

agnosai's crew log writes a task's answer, model prose of kilobytes, into a JSON line several times
over a crew's run, so this was most of what the log cost a crew. agnosai 2.5.0 renders its log lines
with its own walker (`_agnosai_crew_log_value_a` in `src/crew_log.cyr`), byte-identical to
`bayan_json_v_build` on every value kind and every byte 0x01–0xFF (its `tests/orch_crew_log.tcyr`
holds the two to each other), and will drop it once bayan's escape copies runs.

## What would fix it

In `_jb_append_string_a`, scan for the next byte that needs an escape (`"`, `\`, or below 0x20) and
append the plain run before it in one call, then the escape. agnosai's walker also tests eight bytes
at a time for that case before falling back to bytes:

```
# none of the eight bytes of w is '"', '\\' or below 0x20
fn plain8(w): i64 {
    var ones = 0x0101010101010101;
    var high = 0x8080808080808080;
    if (((w - ones * 32) & (w ^ (0 - 1)) & high) != 0) { return 0; }
    var q = w ^ (ones * 34);
    if (((q - ones) & (q ^ (0 - 1)) & high) != 0) { return 0; }
    var b = w ^ (ones * 92);
    if (((b - ones) & (b ^ (0 - 1)) & high) != 0) { return 0; }
    return 1;
}
```

A byte of 0x80 or more never reads as below 0x20, so UTF-8 passes through. The tests can name the
wrong byte of a word, never miss one, so a word they name is scanned a byte at a time. The same
per-byte shape is in `str_builder_add_json_str` in cyrius's `lib/str.cyr`, which is cyrius's to
take up.

The punctuation (`,` `:` `{` `}`) going through `str_builder_add_cstr_a` costs a `strlen` each too,
which matters for a tree of many short strings: agnosai's 2 KiB crew spec takes 44 µs even with runs
copied, most of it per call.
