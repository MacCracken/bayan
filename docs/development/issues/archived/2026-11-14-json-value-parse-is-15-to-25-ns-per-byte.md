# The JSON value parser costs 15–25 ns a byte: a 1 MiB string takes 15 ms, where serde_json takes 0.17 ms

> **RESOLVED — bayan 1.11.2 (2026-12-07).** The string fast path landed: a plain run (no
> `"`, `\`, control byte or byte from 0x80) is found eight bytes at a time and copied a word at a
> time, the word's last byte still read through the slice (cyrius 6.7.18 D1). The 1 MiB base64
> string parses in 3.8 ms where 1.11.1 took 33.6 ms on the same host (best of 15, under load; the
> filing measured 15 ms on a quieter one): 8.8×. The per-object cost moved less: a 191-byte,
> seven-member line 12.4 → 9.7 µs (0.78×). What remains there is a slice-checked read per byte
> (D1) and five or six allocations a member; neither was traded away here. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN** — bayan as folded into cyrius 6.7.18's stdlib (`lib/bayan.cyr`), measured 2026-11-14 on
x86_64.
**Filed:** 2026-11-14, by **selah** (Rust → Cyrius port, M5: the history file and the capture answer;
`selah/docs/benchmarks-rust-v-cyrius.md`).
**Affects:** `bayan_json_v_parse_buf` and `bayan_json_v_parse_buf_a`: every reader of JSON through the value tree.
**Severity:** Medium for selah. Reading its history (one JSON object a line) runs 10–25× slower than Rust's, and
the parse is about two thirds of that time. A screenshot arriving as base64 inside a JSON answer spends most of its
read in the string.

## Measurement

`bayan_json_v_parse_buf_a` into an `arena_allocator(8 MiB)`, reset after every parse (so allocation is a bump), three
runs each:

| Input | Time per parse | Per byte |
|---|---|---|
| one JSON string of 1,048,576 base64 characters (no escapes) | 15.0–15.3 ms | ~14 ns |
| one 191-byte object, seven members (a selah history line) | 4.71–4.78 µs | ~25 ns |

For comparison, Rust's serde_json 1.0.154 reads the whole 1 MiB answer
(`{"image_data":"<1 MiB>","width":…,"height":…,"format":"png"}`) into a struct in 0.168 ms, and a history line in
about 0.33 µs (selah's `oracle --bench`).

The program is the throwaway one in the reproduction below; it includes only the stdlib.

## Where the time likely goes (read, not profiled)

- The string scan visits each byte through the general escape and UTF-8 path. A run of plain ASCII (no `"`, no
  `\`, nothing below 0x20 or from 0x80) can be skipped a word at a time: a SWAR test of 8 bytes for those values,
  then one `memcpy` of the run. selah's own pre-pass over the same 1 MiB answer does this and takes 0.72 ms
  (three runs, 0.72–0.74 ms).
- The duplicate-key set and the per-value cells: a seven-member object pays for the key set and seven allocations
  through the allocator vtable.

## Proposed fix

- A fast path in the string parser for plain ASCII runs (the SWAR test above), copying the run in one `memcpy`.
- Measure the per-object cost separately (key set, cell allocation, number parsing) and trim what dominates.

## Reproduction

```cyrius
include "lib/syscalls.cyr"
include "lib/string.cyr"
include "lib/alloc.cyr"
include "lib/str.cyr"
include "lib/fmt.cyr"
include "lib/io.cyr"
include "lib/vec.cyr"
include "lib/hashmap.cyr"
include "lib/tagged.cyr"
include "lib/result.cyr"
include "lib/chrono.cyr"
include "lib/bayan.cyr"
fn main(): i64 {
    alloc_init();
    var sb = str_builder_new();
    str_builder_add_cstr(sb, "\"");
    var alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    var k = 0;
    while (k < 1048576) { str_builder_putc(sb, load8(alpha + ((k * 7) % 64))); k = k + 1; }
    str_builder_add_cstr(sb, "\"");
    var big = str_builder_build(sb);
    var a = arena_allocator(8388608);
    var t0 = clock_epoch_ns();
    var i = 0;
    while (i < 20) { bayan_json_v_parse_buf_a(a, str_data(big), str_len(big)); reset_via(a); i = i + 1; }
    var t1 = clock_epoch_ns();
    fmt_int((t1 - t0) / 20000);
    str_println(str_from(" us per 1 MiB string"));
    return 0;
}
var r = main();
sys_exit(r);
```
