# `bayan_u64_powmod` shifts its exponent with a function call on every bit, about 1.27× slower than an inline shift since 1.5.10

> **RESOLVED — bayan 1.11.2 (2026-12-07).** The proposed line landed: `exp = (exp >> 1) & 0x7FFFFFFFFFFFFFFF;`.
> The repro exits 0 (1.012× and 1.007× fix A, where 1.11.1 read 1.273× and 1.278×), with the
> mulmod fast path also in. `tests/u128_fastpath.tcyr` checks 4,573 powmods, half with an exponent
> at or above 2^63, against a left-to-right reference. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**
**Placement:** unpinned.
**Discovered:** 2026-10-31, from abaco's bench trail (`is_prime` / `next_prime` slower after its pin moved past bayan 1.5.10); re-measured here.
**Severity:** Low. Performance only, below the guide's "> 2×" line for Medium (cyrius `docs/development/issues/README.md`). Every result is correct.
**Affects:** bayan 1.5.10 through 1.11.1, measured on 1.11.1. `src/u128.cyr` at HEAD is byte-identical to the u128 section of cyrius 6.7.18's `lib/bayan.cyr` (`:1282` there).

## Summary

`bayan_u64_powmod`'s loop (`src/u128.cyr:812`) runs `exp = _u128_lshr64(exp, 1);` on every exponent bit. At 1.5.9 it was `exp = exp >> 1;`. The call came with 1.5.10's fix for exponents ≥ 2^63 (CHANGELOG [1.5.10]). But the loop test fixed those: `while (exp > 0)` became `while (exp != 0)`. Cyrius `>>` is already logical on every backend (this file's own comment at `:166`), and the first shift of an exponent with bit 63 set clears that bit either way.

For n = 1, `_u128_lshr64` computes `(x >> 1) & 0x7FFFFFFFFFFFFFFF` behind a call. Inline, that is one AND.

## Reproduction

`repros/2026-10-31-u64-powmod-shift-call-per-bit.cyr` times `bayan_u64_powmod` against two copies that differ only in the shift line, interleaved, median of 11 rounds:

- **fix A:** `exp = (exp >> 1) & 0x7FFFFFFFFFFFFFFF;`
- **fix B:** `>>` while `exp >= 0`, the call only for `exp < 0`.

It also times the 1.5.9 loop, which is wrong for exp ≥ 2^63. The correctness rows check bayan and both fixes against a left-to-right reference that never shifts right: 21,344 cases (an edge grid plus 20,000 seeded triples, half with exponent ≥ 2^63, moduli of 1–64 bits). **The exit code is the number of wrong rows.** A speed row is wrong above 1.10× fix A.

```
CYRIUS_DCE=1 cyrius build docs/development/issues/repros/2026-10-31-u64-powmod-shift-call-per-bit.cyr /tmp/powmod_shift
taskset -c 3 /tmp/powmod_shift; echo "exit=$?"
```

On 1.11.1, built with cyrius 6.7.18, it exits 2:

```
  ok    bayan_u64_powmod (1.11.1)  21344 cases, mismatches 0
  ok    fix A (inline mask)        21344 cases, mismatches 0
  ok    fix B (branch on sign)     21344 cases, mismatches 0
  WRONG powmod(x, 1000000006, 1000000007)
        bayan_u64_powmod (1.11.1)  899.5 ns/call  1.273x fix A
        fix B (branch on sign)     723.9 ns/call  1.025x fix A
        1.5.9 loop (timing only)   672.8 ns/call  0.952x fix A
  WRONG powmod(x, m - 1, m), m = 0x2E4F7A1C9B3D5E87
        bayan_u64_powmod (1.11.1)  2059.0 ns/call  1.278x fix A
        is_prime shape, 2^53-111 x2000      ... 1.238x
        is_prime shape, 999999999989 x2000  ... 1.274x
```

Built from the bayan root on its 6.7.16 pin, it gives 1.287× and 1.281×. With fix A in `src/u128.cyr`, it reads 0.976× and 0.985× and exits 0.

- The 1.5.9 loop times within 0.95–0.98× of fix A, so the cost arrived with the call.
- The checker catches a bad fix. Run through it, the 1.5.9 loop gives 10,039 mismatches.
- The absolute ns are inflated by a loaded host (load average 10–20). Use the ratios.

Machine: AMD Ryzen 7 5800H, Linux 7.2.11, x86_64, pinned to one core.

## What a consumer sees

abaco HEAD's `src/ntheory.cyr` (its `mod_pow` calls `bayan_u64_powmod`), built with cyrius 6.7.18 against 6.7.18's `lib/bayan.cyr` and against the same file with fix A. Times are medians of 5 interleaved process runs, each a median of 11 rounds, in ns per call:

| call | 1.11.1 | fix A | speed-up |
|---|---|---|---|
| `is_prime(104729)` | 2,992 | 2,458 | 1.22× |
| `is_prime(999999999989)` | 7,754 | 6,117 | 1.27× |
| `next_prime(1000000)` | 3,740 | 3,027 | 1.24× |
| `is_prime(2^53 − 111)` | 13,303 | 10,278 | 1.29× |
| `mod_pow(x, 1e9+6, 1e9+7)` | 455 | 363 | 1.26× |
| `factor(1234567890)` | 3,570 | 3,508 | 1.02× (trial division; barely calls powmod) |

## Proposed fix (tested)

```diff
-        exp = _u128_lshr64(exp, 1);
+        exp = (exp >> 1) & 0x7FFFFFFFFFFFFFFF;   # _u128_lshr64(exp, 1), inline
```

The mask keeps the shift logical whatever a backend's `>>` does, which is the stance of `:166–171`. Fix B is equivalent and 1.02–1.03× slower. The comment above `bayan_u64_powmod` (`:796–797`) changes with it.

Tested in a copy of bayan HEAD pinned to 6.7.18 with this one-line change: `cyrius test` passes all 6 files (2,134 asserts in `bayan.tcyr`, 12 in `vectors.tcyr` including its powmod rows with exponents ≥ 2^63), as the pristine copy does. Not run on aarch64.

## Earlier filings

None in `issues/` or `archived/`. The 1.5.10 change came from `archived/2026-09-30-u64-mulmod-aarch64-always-wide.md`.
