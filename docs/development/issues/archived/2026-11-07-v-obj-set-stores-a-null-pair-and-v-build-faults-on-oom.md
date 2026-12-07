# Allocation failure in the back-compat JSON value builder: `bayan_json_v_obj_set` stores a null pair, and `bayan_json_v_build` faults or exits

> **RESOLVED — bayan 1.11.2 (2026-12-07).** All three fixed as suggested.
> `bayan_json_v_obj_set` returns -1 and stores nothing when the pair cell is refused;
> `bayan_json_v_build` and `_build_pretty` are their `_a` forms on the default allocator, so every
> refusal is 0; and the walker refuses a null pair, for a tree built before the fix. The other
> eight unchecked `str_builder_new()` results were fixed too: `bayan_json_build`, the json, toml and
> cyml file readers and cyml's `${...}` expansion each return their failure value. Repro 1's four
> cases and repro 2 (under `ulimit -v`) return 0 with no fault and no exit; `tests/json_serde.tcyr`
> refuses each allocation point of each alone. See CHANGELOG [1.11.2].

**Status:** ✅ **RESOLVED** in bayan 1.11.2 (2026-12-07). Was 🟡 **OPEN**
**Placement:** unpinned.
**Discovered:** 2026-11-07, from garjan 2.6.3's audit (`docs/audit/2026-11-07-audit-3.md` §3), whose fault-injection sweep refused each allocation in turn across 9,238 cases. Each case was re-verified here.
**Severity:** Medium. A refused allocation is reported as success and the next build segfaults, or the build itself segfaults or exits. The `_a` forms are correct. Reachable without a hook, under an address-space limit.
**Affects:** bayan 1.11.1 (tag `1.11.1`, `965298d`, also `main`), as bundled in the cyrius 6.7.18 stdlib.

## Summary

Three defects in the back-compat (non-`_a`) value-tree API, found by garjan 2.6.3's fault-injection sweep. The sweep refuses each allocation in turn, one process per case. The `_a` forms behave correctly in every case below. The bugs are only in the wrappers.

1. **`bayan_json_v_obj_set` stores a null pair.** When the 16-byte pair cell is refused, it pushes 0 into the object's pairs vec and returns 0, which means success. The object now holds a null member. The next `bayan_json_v_build` of that object segfaults on it.
2. **`bayan_json_v_build` and `bayan_json_v_build_pretty` do not check `str_builder_new()`.** When it is refused, the walker's first append dereferences the null builder and segfaults.
3. **When a builder grow is refused, both exit(1).** The comment on `_jb_walk` calls that branch "effectively unreachable" on the global bump. It is reachable: `alloc` returns 0 when it cannot map a new chunk (cyrius 6.7.18 `lib/alloc.cyr:324-326`). Repro 2 below reaches it with no injection, under `ulimit -v`.


## Where

The quotes come from the bundle as vendored in garjan (`lib/bayan.cyr`, `# Version: 1.11.1`, byte-identical to cyrius 6.7.18's `lib/bayan.cyr`). The source file and line are in parentheses.

**`bayan_json_v_obj_set`**: `lib/bayan.cyr:5844-5849` (`src/json.cyr:1019`)

```cyrius
fn bayan_json_v_obj_set(obj, key, val): i64 {
    if (obj == 0) { return 0; }
    if (load64(obj) != JTAG_OBJ) { return 0; }
    vec_push(load64(obj + 8), _jv_pair_new(key, val));
    return 0;
}
```

`_jv_pair_new` returns 0 when refused (`:5800`, by way of `_jv_pair_new_a`). The walker then loads the pair's key from it, `lib/bayan.cyr:6918-6919`:

```cyrius
                var p = vec_get(pairs, pi);
                if (_jb_append_string_a(a, sb, load64(p)) != 0) { return 0 - 1; }
```

**`bayan_json_v_build` and `bayan_json_v_build_pretty`**: `lib/bayan.cyr:6965-6978` (`src/json.cyr:2140`, `:2148`)

```cyrius
fn bayan_json_v_build(v): i64 {
    var sb = str_builder_new();
    _jb_walk(sb, v, 0, 0);
    return str_builder_build(sb);
}
```

`bayan_json_v_build_pretty` has the same three lines. `_jb_walk`, at `lib/bayan.cyr:6942-6948`, turns any failure into an exit:

```cyrius
fn _jb_walk(sb, v, indent, level): i64 {
    if (_jb_walk_a(default_alloc(), sb, v, indent, level) != 0) {
        syscall(1, 2, "bayan: json build alloc failed\n", 31);
        _sb_die();
    }
```

These other `str_builder_new()` results in the bundle are unchecked too. I did not reproduce each one: `lib/bayan.cyr:3112`, `3148`, `4127`, `4230`, `4324`, `5497` (`bayan_json_build`), `5560` and `5594`.

## Reproduction

Both programs are also in this folder: [`repros/2026-11-07-v-obj-set-stores-a-null-pair-and-v-build-faults-on-oom.cyr`](repros/2026-11-07-v-obj-set-stores-a-null-pair-and-v-build-faults-on-oom.cyr) is `repro.cyr` and [`repros/2026-11-07-v-obj-set-stores-a-null-pair-and-v-build-faults-on-oom-real-heap.cyr`](repros/2026-11-07-v-obj-set-stores-a-null-pair-and-v-build-faults-on-oom-real-heap.cyr) is `real.cyr`. Copy them into a scratch project next to the `cyrius.cyml` shown below.

### 1. Refuse the Nth allocation (deterministic)

The compiler keeps the last definition of a function, and says so: `warning: duplicate fn 'alloc' (last definition wins; first defined in lib/alloc.cyr)`. The repro therefore defines its own `alloc`. It refuses the Nth request made after `fi_arm(N)` and serves every other request from a private zeroed mmap, as the stdlib does.

`cyrius.cyml`:

```toml
[package]
name = "bayan_oom_repro"
version = "0.1.0"
language = "cyrius"
cyrius = "6.7.18"

[build]
entry = "repro.cyr"
output = "build/repro"

[deps]
stdlib = ["syscalls", "string", "alloc", "str", "fmt", "vec", "io", "args", "math", "bayan"]
```

`repro.cyr`:

```cyrius
# bayan 1.11.1 (cyrius 6.7.18 stdlib): allocation failure in the value-tree builder.
#
# Replaces the stdlib `alloc` (the compiler keeps the last definition) with a
# bump allocator that refuses the Nth allocation made after fi_arm(N). Every
# other request is served from a private zeroed mmap, as the stdlib does.
#
# usage: repro CASE N
#   1 bayan_json_v_obj_set(obj, key, val), then (unarmed) bayan_json_v_build(obj)
#   2 bayan_json_v_build(tree)          tree serializes to more than 64 bytes
#   3 bayan_json_v_build_pretty(tree, 2)
#   4 bayan_json_v_build_a(default_alloc(), tree)    the allocator-threaded form, for contrast
# Prints what each call returns; a segfault is 139.

var FI_ARMED = 0;
var FI_COUNT = 0;
var FI_N = 0;
var FI_BASE = 0;
var FI_PTR = 0;
var FI_END = 0;

fn alloc(size): i64 {
    if (size <= 0) { return 0; }
    if (FI_ARMED == 1) {
        FI_COUNT = FI_COUNT + 1;
        if (FI_COUNT == FI_N) { return 0; }
    }
    if (FI_BASE == 0) {
        FI_BASE = syscall(9, 0, 0x4000000, 3, 0x22, 0 - 1, 0);   # 64 MiB, RW, private anon
        FI_PTR = FI_BASE;
        FI_END = FI_BASE + 0x4000000;
    }
    size = (size + 7) & (0 - 8);
    if (FI_PTR + size > FI_END) { return 0; }
    var p = FI_PTR;
    FI_PTR = p + size;
    return p;
}

fn fi_arm(n) { FI_COUNT = 0; FI_N = n; FI_ARMED = 1; return 0; }
fn fi_disarm() { FI_ARMED = 0; return FI_COUNT; }

fn say(label, v) {
    syscall(1, 1, label, strlen(label));
    fmt_int(v);
    syscall(1, 1, "\n", 1);
    return 0;
}

fn main() {
    args_init();
    var which = atoi(argv(1));
    var n = atoi(argv(2));
    # Built before arming: {"alpha":1,"bravo":2,...} -- about 90 bytes compact.
    var tree = bayan_json_v_obj_new();
    bayan_json_v_obj_set(tree, str_from("alpha_member"), bayan_json_v_int_new(1));
    bayan_json_v_obj_set(tree, str_from("bravo_member"), bayan_json_v_int_new(2));
    bayan_json_v_obj_set(tree, str_from("charlie_member"), bayan_json_v_int_new(3));
    bayan_json_v_obj_set(tree, str_from("delta_member"), bayan_json_v_int_new(4));
    bayan_json_v_obj_set(tree, str_from("echo_member"), bayan_json_v_int_new(5));
    var obj = bayan_json_v_obj_new();
    var key = str_from("k");
    var val = bayan_json_v_int_new(7);
    var r = 0;

    fi_arm(n);
    if (which == 1) {
        r = bayan_json_v_obj_set(obj, key, val);
        fi_disarm();
        say("obj_set returned ", r);
        say("obj_len now ", bayan_json_v_obj_len(obj));
        r = bayan_json_v_build(obj);
        say("build returned ", r);
        return 0;
    }
    if (which == 2) { r = bayan_json_v_build(tree); }
    if (which == 3) { r = bayan_json_v_build_pretty(tree, 2); }
    if (which == 4) { r = bayan_json_v_build_a(default_alloc(), tree); }
    fi_disarm();
    say("build returned ", r);
    return 0;
}
```

```sh
cyrius deps
CYRIUS_SYMS=syms.txt cyrius build repro.cyr build/repro
for c in 1 2 3 4; do for n in 0 1 2 3; do ./build/repro $c $n; echo "case $c N=$n exit=$?"; done; done
```

Observed results follow. Exit 139 is SIGSEGV. N=0 refuses nothing and is the control. The faulting function was resolved against the `CYRIUS_SYMS` file under gdb.

| Case | Call | Refused allocation | Exit | Result |
|---|---|---|---:|---|
| 1 | `bayan_json_v_obj_set(obj, key, val)`, then `bayan_json_v_build(obj)` with nothing refused | N=1, the pair | 139 | `obj_set returned 0`, `obj_len now 1`, then a fault in `_jb_walk_a` ← `_jb_walk` ← `bayan_json_v_build` |
| 2 | `bayan_json_v_build(tree)` | N=1, `str_builder_new` | 139 | faults in `_sb_grow_a` ← `str_builder_add_cstr_a` ← `_jb_walk_a` |
| 2 | | N=2, the first grow | 1 | `bayan: json build alloc failed`, process exits |
| 2 | | N=3, the final copy | 0 | returns 0 |
| 3 | `bayan_json_v_build_pretty(tree, 2)` | N=1 / N=2 / N=3 | 139 / 1 / 0 | same as case 2 |
| 4 | `bayan_json_v_build_a(default_alloc(), tree)` | N=1, 2, 3 | 0 | returns 0 every time, which is correct |

### 2. A really exhausted heap (no override)

`real.cyr`, in the same project:

```cyrius
# No fault injection: the real stdlib alloc, run under `ulimit -v`.
# Exhaust the heap, then serialize a value tree both ways.
fn main() {
    var tree = bayan_json_v_obj_new();
    bayan_json_v_obj_set(tree, str_from("k"), bayan_json_v_int_new(7));
    var p = 1;
    while (p != 0) { p = alloc(1048576); }
    p = 1;
    while (p != 0) { p = alloc(8); }
    syscall(1, 1, "heap exhausted\n", 15);
    var r = bayan_json_v_build_a(default_alloc(), tree);
    syscall(1, 1, "bayan_json_v_build_a returned ", 30);
    fmt_int(r);
    syscall(1, 1, "\nbayan_json_v_build: ", 21);
    r = bayan_json_v_build(tree);
    fmt_int(r);
    syscall(1, 1, " returned\n", 10);
    return 0;
}
```

```text
$ cyrius build real.cyr build/real
$ (ulimit -v 1048576; ./build/real; echo "exit=$?")
heap exhausted
bayan_json_v_build_a returned 0
bayan_json_v_build: exit=139
```

## Expected

- **`bayan_json_v_obj_set`** should never store a null pair. On a refused pair, I suggest it return -1 and leave the object unchanged, which is what `bayan_json_v_obj_set_a` already does. It can keep returning 0 for a bad object. Note that a caller that ignores the return would then lose the member silently, where today it crashes later. If you prefer the back-compat "abort on OOM" convention, aborting at that point, as `vec_push` does one line later, is the consistent alternative. Either is better than reporting success.
- **`bayan_json_v_build` and `bayan_json_v_build_pretty`** should return 0 on any refused allocation, as their `_a` forms do. They already return 0 when `str_builder_build` refuses the final copy (case 2, N=3), so callers must already handle 0. The earlier failures would just join that path.

## Suggested fix

I checked this by redefining the three functions over 1.11.1, using the same last-definition-wins mechanism, and rerunning repro 1. Case 1 N=1 now prints `obj_set returned -1`, `obj_len now 0` and builds the empty object. Cases 2 and 3 return 0 at every N, and nothing faults or exits.

```cyrius
# ---- proposed fix (overrides the 1.11.1 definitions; last definition wins) ----

# Back-compat contract kept: 0 on success or on a bad object. New: -1 when the
# pair cell cannot be allocated, and nothing is stored.
fn bayan_json_v_obj_set(obj, key, val): i64 {
    if (obj == 0) { return 0; }
    if (load64(obj) != JTAG_OBJ) { return 0; }
    var p = _jv_pair_new(key, val);
    if (p == 0) { return 0 - 1; }
    vec_push(load64(obj + 8), p);
    return 0;
}

# 0 on any refused allocation, as the final str_builder_build already returns.
fn bayan_json_v_build(v): i64 {
    return bayan_json_v_build_a(default_alloc(), v);
}

fn bayan_json_v_build_pretty(v, indent): i64 {
    return bayan_json_v_build_pretty_a(default_alloc(), v, indent);
}
```

Optionally, `_jb_walk_a` could refuse a null pair (`if (p == 0) { return 0 - 1; }` before `:6919`) to protect trees built before the fix.

## Context

These are items U3 (the bayan half) and U4 in garjan's 2.6.3 audit (`docs/audit/2026-11-07-audit-3.md` §3). garjan reaches both through `garjan_dsp_put` (`bayan_json_v_obj_set`) and `garjan_emit_with_dsp` (`bayan_json_v_build`). It checks every node before storing it and checks `bayan_json_v_build`'s result for 0.
