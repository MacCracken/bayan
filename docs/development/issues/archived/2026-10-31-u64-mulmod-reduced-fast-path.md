# `bayan_u64_mulmod` divides twice to reduce operands that are already reduced, and `bayan_u64_powmod` pays it on every step: ask for a reduced-operand fast path

> **RESOLVED — bayan 1.11.2 (2026-12-07).** Fix A landed in `bayan_u64_mulmod` as proposed, and so did an
> aarch64 counterpart: each udiv/msub reduction is skipped (`cmp`, `b.lo`) for an operand already
> below m. Both encodings were checked with GNU as 2.47 and objdump. Called directly, the function
> times as fix A does (6.6 ns a call, 0.79× fix B, on a host at load 15–29). The repro's per-call
> row still reads 1.35× fix B on this host and so it exits 1: that row times bayan through a wrapper
> call (`_api_mulmod_reduced`) the fix rows do not pay; its powmod rows read bayan 0.75× fix B. Fix B
> (`bayan_u64_mulmod_reduced`) was not added: its precondition is the SIGFPE 1.5.2 removed. New
> `tests/u128_fastpath.tcyr` holds both arms (21,573 mulmod triples, 4,573 powmods, under qemu too).
> A mutation pass showed either of the two tests alone keeps `div` safe (one operand below m bounds
> the quotient), as the aarch64 comment already said of its reductions; removing both is SIGFPE on
> x86 and a wrong answer on aarch64. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**
**Placement:** unpinned.
**Discovered:** 2026-10-31, from abaco (its 2.4.3 record: Miller–Rabin slowed when bayan 1.5.2's SIGFPE guards landed). Re-measured here.
**Severity:** Low. Performance only, below the guide's "> 2×" Medium line. Every result is correct.
**Affects:** bayan 1.5.2 through 1.11.1 on x86_64, measured on 1.11.1 with cyrius 6.7.18. On aarch64 the 1.5.10 asm block reduces with two `udiv`/`msub` the same way; it was checked for correctness only, under qemu.

## Summary

Since 1.5.2, the x86 arm of `bayan_u64_mulmod` (`src/u128.cyr:757–775`) does three things before its `mul`/`div`:

- three sign tests;
- two signed `%` (hardware divisions), even when `a, b < m` already holds;
- the 1.5.2 fix those serve: it stopped SIGFPE on unreduced operands, which was right.

Reduced callers pay for it on every call: Miller–Rabin, Pollard rho, RSA, and `bayan_u64_powmod`'s own loop. In that loop both operands are always reduced: the base is reduced up front, `result` starts at 1 < m, and every product is a remainder.

## Reproduction

`repros/2026-10-31-u64-mulmod-reduced-fast-path.cyr` has two candidates:

- **fix A:** `bayan_u64_mulmod` with one asm block in front. It tests `a < m` and `b < m` unsigned (`cmp`/`jae`), and when both hold it does the `mul`/`div`. Otherwise 1.11.1's guards run unchanged, so it is right for every input and keeps the API.
- **fix B:** `bayan_u64_mulmod_reduced(a, b, m)`, requiring `a, b < m` unsigned. x86 is 1.5.1's unguarded block. aarch64 is the 1.5.10 block without its two reductions, which its own comment calls redundant for reduced operands.

The correctness rows compare against `_u64_mulmod_wide` and a left-to-right powmod: 23,718 triples per mulmod row (fix A on unreduced operands too) and 71,154 powmod cases. They catch a bad block: storing the quotient instead of the remainder gives 10,425–21,847 mismatches. The speed rows run on reduced operands, median of 11 interleaved rounds. **The exit code is the number of wrong rows**, and a speed row is wrong above 1.30× fix B.

```
CYRIUS_DCE=1 cyrius build docs/development/issues/repros/2026-10-31-u64-mulmod-reduced-fast-path.cyr /tmp/mulmod_red
taskset -c 3 /tmp/mulmod_red; echo "exit=$?"     # -> 2 on 1.11.1
```

On 1.11.1, cyrius 6.7.18, x86_64 (AMD Ryzen 7 5800H):

```
  WRONG mulmod(x, b, m), m = 0x2E4F7A1C9B3D5E87
        bayan_u64_mulmod (1.11.1)  12.3 ns/call  1.476x fix B
        fix A (unsigned test, asm) 6.6 ns/call  0.796x fix B
        fix B (no guard)           8.3 ns/call  1.000x fix B
        guard: if (x >= m) x %= m  7.4 ns/call  0.882x fix B
  WRONG powmod(x, 1000000006, 1000000007)
        bayan_u64_powmod (1.11.1)  504.7 ns/call  1.558x fix B
        powmod on fix A            357.7 ns/call  1.104x fix B
        powmod on fix B            323.9 ns/call  1.000x fix B
        powmod on the guard        429.6 ns/call  1.326x fix B
information: powmod(x, m-1, m) 62-bit m  1.627x / fix A 1.054x
             is_prime shape 2^53-111     1.766x / fix A 1.079x
             is_prime shape 999999999989 1.553x / fix A 1.059x
```

How to read the rows:

- The per-call mulmod rows depend on code layout: fix A read faster than fix B in this build. On a busier host the 1.11.1 mulmod row read 2.3×. The powmod and is_prime rows are the steady ones.
- **"the guard"** is the pure-Cyrius version, `if (x >= m) { x = x % m; }` after the sign tests. It recovers little in powmod, because each Cyrius guard statement costs about 1.5–2 ns. So did a sign-flipped unsigned compare (`(a ^ 2^63) < (m ^ 2^63)`), measured at 1.29× fix B in a probe. That is why fix A does the test in the asm block.
- **Both fixed states exit 0:** fix A put into `bayan_u64_mulmod`, and fix B added as `bayan_u64_mulmod_reduced` with powmod's loop calling it (build with `-D BAYAN_MULMOD_REDUCED`).
- **aarch64 under qemu 11.1.3:** every correctness row passes, fix B's trimmed block included. The speed rows there are qemu's cost model, not a measurement.

## What a consumer sees

abaco HEAD's `src/ntheory.cyr` with cyrius 6.7.18, in ns per call: medians of 5 interleaved process runs, each a median of 11 rounds. The "fix A" column is fix A in `bayan_u64_mulmod`. The last column adds the shift fix from `2026-10-31-u64-powmod-shift-call-per-bit.md`.

| call | 1.11.1 | fix A | speed-up | fix A + shift fix | speed-up |
|---|---|---|---|---|---|
| `is_prime(104729)` | 2,992 | 2,342 | 1.28× | 1,695 | 1.77× |
| `is_prime(999999999989)` | 7,754 | 5,385 | 1.44× | 4,296 | 1.81× |
| `next_prime(1000000)` | 3,740 | 2,864 | 1.31× | 2,131 | 1.76× |
| `is_prime(2^53 − 111)` | 13,303 | 8,429 | 1.58× | 6,888 | 1.93× |
| `mod_pow(x, 1e9+6, 1e9+7)` | 455 | 325 | 1.40× | 244 | 1.87× |

abaco calls `bayan_u64_powmod` almost everywhere, and `bayan_u64_mulmod` only for exponents ≥ 2^63. So it gains through powmod's loop, whichever fix lands.

## Proposed fix (tested)

**Recommended: fix A.** No new name, no precondition, and every caller gains, powmod's loop included. At the top of `bayan_u64_mulmod`, with `done` declared right after `result` so it is local index 4 (`[rbp-40]`):

```
    var result = 0;
    var done = 0;
    #ifdef CYRIUS_ARCH_X86
    asm {
        0x48; 0x8B; 0x4D; 0xE8;   # mov  rcx, [rbp-24]   ; m
        0x48; 0x39; 0x4D; 0xF8;   # cmp  [rbp-8], rcx    ; a - m
        0x73; 0x1D;               # jae  end             ; a >= m (unsigned)
        0x48; 0x39; 0x4D; 0xF0;   # cmp  [rbp-16], rcx   ; b - m
        0x73; 0x17;               # jae  end
        0x48; 0x8B; 0x45; 0xF8;   # mov  rax, [rbp-8]
        0x48; 0xF7; 0x65; 0xF0;   # mul  qword [rbp-16]
        0x48; 0xF7; 0xF1;         # div  rcx
        0x48; 0x89; 0x55; 0xE0;   # mov  [rbp-32], rdx   ; result
        0x48; 0xC7; 0x45; 0xD8; 0x01; 0x00; 0x00; 0x00;   # mov qword [rbp-40], 1
    }                             # end:
    if (done == 1) { return result; }
    #endif
    ... 1.11.1 unchanged from `if (m == 0)` on
```

- **Why the divide is safe:** `a, b < m` gives `a·b < m·2^64`, so the quotient fits in 64 bits and `div` cannot fault, for every m including m ≥ 2^63. With m = 0 both `jae` are taken.
- **Encoding:** assembled with GNU as 2.47 and read back with objdump; both branches land on `end`.
- **Tested** in a copy of bayan HEAD pinned to 6.7.18: `cyrius test` passes all 6 files (2,134 asserts in `bayan.tcyr`), as the pristine copy does. A further 203,718 mixed reduced/unreduced triples matched `_u64_mulmod_wide` with 0 mismatches.
- **Not built:** an aarch64 equivalent (`cmp`/`b.hs` around each `udiv`/`msub` pair).

**Also, if wanted: fix B, the public `bayan_u64_mulmod_reduced`**, the reduced-operand entry abaco asked for. It is the fastest: powmod on it is 1.05–1.10× faster again than on fix A. But a caller that breaks the precondition gets a wrong answer, or on x86 a SIGFPE: the failure 1.5.2 removed. If it lands, powmod's loop can call it, since its operands are provably reduced. The tested body is `_fixb_mulmod_reduced` in the repro. That copy also passes `cyrius test` (6 files, 2,134 asserts).

## Earlier filings

None in `issues/` or `archived/`. `archived/2026-09-30-u64-mulmod-aarch64-always-wide.md` built the aarch64 block that fix B trims. 1.5.2's CHANGELOG entry is the SIGFPE fix this keeps.
