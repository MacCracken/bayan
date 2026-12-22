#!/usr/bin/env bash
#
# consumer-check.sh — compile a throwaway consumer against every dist bundle.
#
# bayan's product is `dist/*.cyr`, not `build/bayan`. `cyrius distlib --check`
# proves the bundles are regenerable from `src/`; this proves the other half of
# the contract — that a DOWNSTREAM repo can actually use one, supplying only
# the stdlib leaves that bundle's `.deps` sidecar declares and nothing more.
#
# The distinction matters because `distlib` strips includes. A bundle that
# quietly depends on a module outside its sidecar still builds inside bayan
# (bayan's own `lib/` holds the whole snapshot, and `cyrius build`
# auto-prepends everything in `[deps].stdlib`) while failing in a consumer
# that vendored only the declared leaves. Hence `--no-deps`: the consumer's
# explicit includes are the ONLY stdlib in scope, which is the consumer's
# real situation.
#
# Usage: scripts/consumer-check.sh [workdir]     (default: build/.consumer-check)
#
set -euo pipefail

OUT="${1:-build/.consumer-check}"
mkdir -p "$OUT"

# Canonical single-pass include order. cyrius is a single-pass compiler, so a
# module may only reference symbols defined earlier — the sidecar says WHICH
# leaves are needed, this list fixes the ORDER they go in.
ORDER="syscalls string alloc io vec str fmt math tagged result fnptr assert bench"

# --- Known-incomplete sidecars ------------------------------------------------
# EMPTY as of 1.5.5, and that is the point of the list: it is not a permanent
# exemption, it is a bug ledger that fails when a bug goes away.
#
# `cyrius distlib` used to generate each sidecar from the leaves BAYAN's own
# code touches, without closing over the stdlib's own unincluded dependencies.
# `lib/str.cyr` calls memcpy/memeq (string) and fmt_int/fmt_int_buf (fmt) with
# no include lines of its own, `lib/result.cyr` calls both fmt entry points, and
# `lib/io.cyr` calls memcpy — so any bundle whose sidecar named str/result/io
# but not string/fmt under-declared. `bayan-toml` and `bayan-cyml` were both
# missing `fmt`.
#
# The cyrius 6.6.0 generator closes the set: `cyrius distlib --all` now reports
# "sidecar: re-added N leaf(s) the inference missed (compile-verified)" for both
# profiles and each writes `fmt`. Verified at the 6.6.0 bump — both went FIXED
# here, which is the signal this script exists to raise, so the exemption is
# removed rather than carried.
# See docs/development/issues/archived/2026-08-19-distlib-sublib-deps-sidecar-not-transitive.md
EXPECTED_FAIL=""

# --- The harness's own warning floor ---------------------------------------
# This script includes lib/syscalls.cyr unconditionally (its consumer body
# exits through SYS_EXIT), so a consumer with ZERO declared leaves is the
# scaffold alone. Whatever that emits has nothing to do with any bundle and is
# subtracted below.
#
# Under the cyrius 6.6.9 pin that floor is EMPTY (bayan 1.5.8). Through 6.6.8,
# syscalls.cyr's sigset/epoll/timer helpers called `alloc` while only its cx
# arm included lib/alloc.cyr, so this scaffold emitted exactly
# `warning: undefined function 'alloc'` and that one warning was expected here.
# cyrius 6.6.9 made the include unconditional (its CHANGELOG [6.6.9]), the
# scaffold now builds clean, and the assertion below failed on the pin bump —
# as it should. Nothing is subtracted now: every warning a bundle build prints
# is that bundle's.
#
# Only warnings the SCAFFOLD produces are subtracted, never ones a declared
# leaf produces: a leaf's unresolved call is precisely the under-declaration
# this gate exists to catch (see EXPECTED_FAIL above), so subtracting a
# per-bundle baseline would define the bug out of existence.
#
# The floor is asserted, not assumed. If it ever stops being exactly this —
# today, no warning at all — the script fails rather than widening the
# exemption silently, the same reason EXPECTED_FAIL fails when a known-bad
# bundle starts passing.
HARNESS_EXPECT=""
hbase="$OUT/_harness.cyr"
{
    echo 'include "lib/syscalls.cyr"'
    echo
    echo 'fn main(): i64 { return 0; }'
    echo 'var r = main();'
    echo 'syscall(SYS_EXIT, r);'
} > "$hbase"
hout=$(cyrius build --no-deps "$hbase" "$OUT/_harness.bin" 2>&1 || true)
echo "$hout" | grep -o 'warning:.*' | sort -u > "$OUT/harness.warn" || true
if [ "$(cat "$OUT/harness.warn")" != "$HARNESS_EXPECT" ]; then
    echo "FAIL    the consumer scaffold's own warning floor changed."
    echo "        expected exactly: $HARNESS_EXPECT"
    echo "        got:"
    sed 's/^/          /' "$OUT/harness.warn"
    echo "        Update HARNESS_EXPECT only after confirming the new warning is"
    echo "        the scaffold's and not a bundle's."
    exit 1
fi

rc=0
for bundle in dist/bayan.cyr dist/bayan-*.cyr; do
    [ -e "$bundle" ] || continue
    name=$(basename "$bundle" .cyr)
    deps="dist/${name}.deps"
    src="$OUT/consume_${name}.cyr"

    # syscalls is unconditional — the consumer body below exits via SYS_EXIT.
    echo 'include "lib/syscalls.cyr"' > "$src"
    if [ -f "$deps" ]; then
        for m in $ORDER; do
            [ "$m" = syscalls ] && continue
            grep -qx "$m" "$deps" && echo "include \"lib/${m}.cyr\"" >> "$src"
        done
        # Any declared leaf this script has no canonical position for still
        # gets included — better a wrong-order compile error than a silent skip.
        # A family leaf names a directory, not a file: its files go in, in the
        # C-locale order distlib's own Requires block lists them. (`unicode`
        # was one, for markdown, from 1.9.0 to 1.11.1; no bundle names one now,
        # and the arm stays for the next.)
        while read -r m; do
            case "$m" in ''|'#'*) continue ;; esac
            echo " $ORDER " | grep -q " $m " && continue
            if [ ! -e "lib/${m}.cyr" ] && [ -d "lib/${m}" ]; then
                for f in $(ls lib/"${m}"/*.cyr | LC_ALL=C sort); do
                    echo "include \"${f}\"" >> "$src"
                done
            else
                echo "include \"lib/${m}.cyr\"" >> "$src"
            fi
        done < "$deps"
    fi
    # The deprecation probe below compiles against this include preamble and the bundle as shipped.
    cp "$src" "$OUT/pre_${name}.cyr"
    echo "include \"${bundle}\"" >> "$OUT/pre_${name}.cyr"
    # THE SIDECAR MUST SUFFICE ON ITS OWN, so the bundle goes in without its own `# Requires`
    # includes (1.11.3). From 1.5.12 every bundle opens with one include per leaf, and this build
    # sees bayan's whole lib/, so the bundle fetched whatever the sidecar left out: the gate was
    # green with every sidecar empty.
    sed '/^include "lib\//d' "$bundle" >> "$src"
    cat >> "$src" <<'BODY'

fn main(): i64 { return 0; }
var r = main();
syscall(SYS_EXIT, r);
BODY

    # grep -c exits 1 when the count is zero, which under `set -e` would abort
    # the sweep on a legitimately empty sidecar (bayan-u128 has one).
    leaves="no sidecar"
    if [ -f "$deps" ]; then
        n=$(grep -cve '^#' -e '^$' "$deps" || true)
        leaves="${n:-0} declared leaf(s)"
    fi

    ok=1
    problems=""
    if out=$(cyrius build --no-deps "$src" "$OUT/${name}.bin" 2>&1); then
        # Match `warning:` ANYWHERE, not at line start. cyrius prints the FIRST
        # warning concatenated onto the `compile <src> -> <out> [arch] ` prefix
        # line, so `^warning:` never saw it — a bundle whose only defect was ONE
        # undefined function was scored `ok`, and the `ok` verdicts this gate
        # printed meant no more than "no warnings after the first". Same family
        # as the `lint` and `cyrfmt` traps in docs/development/state.md: the
        # gate ran, and proved less than it said.
        echo "$out" | grep -o 'warning:.*' | sort -u > "$OUT/${name}.warn" || true
        problems=$(comm -13 "$OUT/harness.warn" "$OUT/${name}.warn" || true)
        [ -n "$problems" ] && ok=0
    else
        ok=0; problems=$(echo "$out" | tail -20)
    fi

    expected=0
    echo " $EXPECTED_FAIL " | grep -q " $name " && expected=1

    if [ "$ok" -eq 1 ] && [ "$expected" -eq 0 ]; then
        echo "ok      ${name} — clean from ${leaves}"
    elif [ "$ok" -eq 1 ] && [ "$expected" -eq 1 ]; then
        echo "FIXED   ${name} — now clean from ${leaves}."
        echo "        Drop it from EXPECTED_FAIL in this script and close the issue."
        rc=1
    elif [ "$expected" -eq 1 ]; then
        echo "known   ${name} — under-declared sidecar (${leaves}), see EXPECTED_FAIL:"
        echo "$problems" | sed 's/^/          /'
    else
        echo "FAIL    ${name} — does not compile from ${leaves}:"
        echo "$problems" | sed 's/^/          /'
        rc=1
    fi
done

if [ "$rc" -ne 0 ]; then
    echo
    echo "A bundle does not compile from the leaves its .deps sidecar declares."
    echo "Either the sidecar under-declares, or a module gained a dependency it"
    echo "should not have. Regenerate with 'cyrius distlib --all' and re-check."
fi

# --- Deprecations warn the CALLER, from every bundle that ships them -----------
# bayan 1.5.10 deprecated bayan_json_v_obj_get and its alias json_v_obj_get: the
# bare name does not say what the key is (see the banner above
# bayan_json_v_obj_get_by_cstr in src/json.cyr). A deprecation nobody is warned
# about is decorative, and two things could make it so with every other gate
# green: `cyrius distlib` dropping the `#deprecated(...)` line, or a toolchain
# that stops warning. bayan's own suite cannot see either — it reaches these
# names only through `&fn` so that it stays warning-free — so this compiles a
# DIRECT call of each name, against each bundle that ships it, and counts.
#
# Per row, the probe makes two calls and must get EXACTLY three warnings, all
# labelled as the probe's own (cyrius names the entry file `<source>`; anything
# else is a warning from inside the bundle or the stdlib):
#   - `fn(0, "k")`  -> one `'fn' is deprecated: <msg>` on that line;
#   - `fn(0, sk)`, `sk` a Str local -> the deprecation again, plus cyrius's
#     `passing Str-typed 'sk' ... expects a cstring`. That second warning is what
#     the deprecated names keep `key: cstring` for; drop the annotation and it goes.
# <msg> must be EXACTLY the row's DEPRECATED_MSG, at both calls. The advice is
# the point of the deprecation, and it is directional: it sends a C-string key to
# `_by_cstr` and a Str key to `_by_str`, so advice with the two swapped, or naming
# only one of them, would send callers to a silent wrong answer. Each `bayan_*`
# name in it must also be defined in the same bundle and not itself deprecated.
#
# DEPRECATED is exact in both directions: every bundle:fn row must be defined in
# that bundle and must warn as above, and each bundle's count of `#deprecated`
# attributes must equal its rows — so deprecating another fn fails this script
# until it is listed, and therefore probed. The count is taken over CODE ONLY
# (char literals, strings and comments stripped, line numbers kept) and matches
# `#deprecated` anywhere on a line, because that is where cyrius 6.6.12 honours it
# (all measured): on its own line, indented, with whitespace before the `(`, after
# another attribute (`#must_use #deprecated(..)`), and at the end of the previous
# fn's line (`fn a() { .. } #deprecated(..)`, which deprecates the NEXT fn). A
# line-start pattern missed the last two, and a deprecation spelt that way shipped
# unlisted and unprobed. (The probe calls `fn(0, <key>)`: a future row with
# another signature fails to compile here, loudly, until it gets a body.)
#
# 1.11.0 deprecated the flat lookups and five aliases of them (docs/adr/0014), each in every bundle
# that ships it: json's in bayan, bayan-json, bayan-yaml and bayan-toml-tree (which carry json.cyr),
# toml's in bayan and bayan-toml. bayan_json_get and bayan_json_get_int, and their aliases, never
# stated a key type and keep their untyped key, so their probe gets no `passing Str-typed` warning:
# DEPRECATED_UNTYPED lists them, and their want is two warnings, not three.
JSON_DEP="bayan_json_v_obj_get bayan_json_get bayan_json_get_int"
TOML_DEP="bayan_toml_get bayan_toml_get_pair bayan_toml_count bayan_toml_get_sections bayan_toml_get_inline bayan_toml_get_array"
ALIAS_DEP="json_v_obj_get json_get json_get_int toml_get toml_get_sections toml_get_array"
DEPRECATED=""
for f in $JSON_DEP $TOML_DEP $ALIAS_DEP; do DEPRECATED="$DEPRECATED bayan:$f"; done
for b in bayan-json bayan-yaml bayan-toml-tree; do
    for f in $JSON_DEP; do DEPRECATED="$DEPRECATED $b:$f"; done
done
for f in $TOML_DEP; do DEPRECATED="$DEPRECATED bayan-toml:$f"; done
declare -A DEPRECATED_MSG=(
    [bayan_json_v_obj_get]="use bayan_json_v_obj_get_by_cstr for a C-string/literal key, bayan_json_v_obj_get_by_str for a Str key"
    [json_v_obj_get]="use bayan_json_v_obj_get_by_cstr for a C-string/literal key, bayan_json_v_obj_get_by_str for a Str key"
)
for base in json_get json_get_int toml_get toml_get_pair toml_count toml_get_sections toml_get_inline toml_get_array; do
    DEPRECATED_MSG[bayan_${base}]="use bayan_${base}_by_cstr (C-string/literal key) or bayan_${base}_by_str (Str key)"
done
for base in json_get json_get_int toml_get toml_get_sections toml_get_array; do
    DEPRECATED_MSG[${base}]="use bayan_${base}_by_cstr (C-string/literal key) or bayan_${base}_by_str (Str key)"
done
DEPRECATED_UNTYPED=" bayan_json_get bayan_json_get_int json_get json_get_int "
DEP_ATTR='(^|[[:space:]])#deprecated([[:space:]]*\(|[[:space:]]|$)'
drc=0

# File $1 with char literals, then string literals, then `# ` comments blanked,
# one output line per input line. Char literals go FIRST: a `'"'` would otherwise
# pair with the next string's quote and erase the code between them. A `#word`
# (an attribute or directive) is not a comment and stays.
SQ="'"
STRIP_CHR="s/${SQ}(\\\\.|[^${SQ}\\\\])${SQ}/0/g"
code_only() {
    sed -E -e "$STRIP_CHR" -e 's/"([^"\\]|\\.)*"/""/g' \
        -e 's/(^|[[:space:]])#([^a-z].*)?$/\1/' "$1"
}

# 0 if bundle $1 defines fn $2 under a `#deprecated` attribute. Walks back from the
# definition over blank and attribute-only lines, and stops at the first line
# holding other code — after looking at it, since an attribute at the end of the
# previous fn's line still applies. Code-only text, so a mention in a comment or a
# string is not an attribute.
is_deprecated() {
    code_only "$1" | awk -v fn="$2" '
        { line[NR] = $0 }
        $0 ~ ("^[ \t]*fn[ \t]+" fn "[ \t]*[(]") { def[++nd] = NR }
        END {
            for (d = 1; d <= nd; d++) {
                for (k = def[d] - 1; k >= 1; k--) {
                    if (line[k] ~ /(^|[ \t])#deprecated([ \t]*[(]|[ \t]|$)/) { exit 0 }
                    if (line[k] !~ /^[ \t]*(#[a-z_]+([ \t]*[(][^)]*[)])?[ \t]*)*$/) { break }
                }
            }
            exit 1
        }'
}

for bundle in dist/bayan.cyr dist/bayan-*.cyr; do
    [ -e "$bundle" ] || continue
    name=$(basename "$bundle" .cyr)
    have=$(code_only "$bundle" | grep -oE "$DEP_ATTR" | grep -c . || true)
    want=0
    for row in $DEPRECATED; do
        [ "${row%%:*}" = "$name" ] && want=$((want + 1))
    done
    if [ "${have:-0}" -ne "$want" ]; then
        echo "FAIL    ${name} — carries ${have:-0} #deprecated attribute(s); DEPRECATED lists ${want}."
        echo "        List a new deprecation in DEPRECATED so it is probed, or restore the lost attribute."
        drc=1
    fi
done

# bayan never calls its own deprecated names. On 6.6.12 a call that cyrius parsed
# before the definition did not warn at all, so the probes below would have read
# "nowhere in the bundle" while the bundle called the name; from 6.6.16 every
# path warns, and such a call would put that warning in every build that
# includes the bundle. Either way it is refused here. Code only: char literals, then string literals, then
# `# ` comments are stripped (char literals FIRST: a `'"'` would otherwise pair
# with the next string's quote and erase the code between them), and a fn's own
# definition (`fn NAME(`) is not a reference. ANY other reference counts, not just
# `NAME(`: a call cyrfmt splits across lines (`NAME` then `(..)` on the next) and
# `&NAME` are references too, and bayan has no legitimate one.
for fn in $(for row in $DEPRECATED; do echo "${row#*:}"; done | sort -u); do
    calls=""
    for f in src/*.cyr dist/*.cyr; do
        [ -e "$f" ] || continue
        nums=$(code_only "$f" \
            | sed -E -e "s/(^|[^A-Za-z0-9_])fn[[:space:]]+${fn}[[:space:]]*\(/\1fn (/g" \
            | grep -nE "(^|[^A-Za-z0-9_])${fn}([^A-Za-z0-9_]|$)" | cut -d: -f1 || true)
        for n in $nums; do
            calls="${calls}          ${f}:${n}: $(sed -n "${n}s/^[[:space:]]*//p" "$f")"$'\n'
        done
    done
    if [ -n "$calls" ]; then
        echo "FAIL    ${fn} is deprecated, and bayan calls it (use the replacement its message names):"
        printf '%s' "$calls"
        drc=1
    else
        echo "ok      ${fn} — no call in src/ or dist/"
    fi
done

for row in $DEPRECATED; do
    name=${row%%:*}
    fn=${row#*:}
    bundle="dist/${name}.cyr"
    pre="$OUT/pre_${name}.cyr"
    probe="$OUT/deprecated_${name}_${fn}.cyr"
    want_msg=${DEPRECATED_MSG[$fn]-}
    if [ ! -e "$bundle" ] || [ ! -e "$pre" ]; then
        echo "FAIL    ${name} — DEPRECATED names it but there is no ${bundle}"
        drc=1; continue
    fi
    if ! grep -q "^fn ${fn}(" "$bundle"; then
        echo "FAIL    ${name} — DEPRECATED names ${fn}, which the bundle does not define"
        drc=1; continue
    fi
    if [ -z "$want_msg" ]; then
        echo "FAIL    ${name} — ${fn} has no DEPRECATED_MSG entry: write down the exact advice it must give"
        drc=1; continue
    fi
    cp "$pre" "$probe"
    base=$(wc -l < "$pre")
    la=$((base + 4))
    lb=$((base + 5))
    cat >> "$probe" <<PROBE

fn main(): i64 {
    var sk = str_from("k");
    var a = ${fn}(0, "k");
    var b = ${fn}(0, sk);
    return a + b;
}
var r = main();
syscall(SYS_EXIT, r);
PROBE
    if ! out=$(cyrius build --no-deps "$probe" "$OUT/deprecated_${name}_${fn}.bin" 2>&1); then
        echo "FAIL    ${name} — the ${fn} deprecation probe does not compile:"
        echo "$out" | tail -20 | sed 's/^/          /'
        drc=1; continue
    fi
    warns=$(echo "$out" | grep -o 'warning:.*' || true)
    nw=$(printf '%s\n' "$warns" | grep -c . || true)
    foreign=$(printf '%s\n' "$warns" | grep -v "^warning:\(<source>\|${probe}\):" | grep . || true)
    dep_a=$(printf '%s\n' "$warns" | grep -cE "^warning:[^:]*:${la}:[0-9]+: '${fn}' is deprecated: ." || true)
    dep_b=$(printf '%s\n' "$warns" | grep -cE "^warning:[^:]*:${lb}:[0-9]+: '${fn}' is deprecated: ." || true)
    strw=$(printf '%s\n' "$warns" \
        | grep -cE "^warning:[^:]*:${lb}:[0-9]+: passing Str-typed 'sk' to '${fn}' which expects a cstring" || true)
    msgs=$(printf '%s\n' "$warns" | sed -n "s/^warning:[^:]*:[0-9]*:[0-9]*: '${fn}' is deprecated: //p")
    nmsg=$(printf '%s\n' "$msgs" | grep -c . || true)
    nexact=$(printf '%s\n' "$msgs" | grep -cxF -- "$want_msg" || true)
    repl=$(printf '%s\n' "$msgs" | grep -oE 'bayan_[a-z0-9_]+' | sort -u || true)
    bad_repl=""
    for t in $repl; do
        if ! grep -q "^fn ${t}(" "$bundle"; then
            bad_repl="${bad_repl} ${t}(not in this bundle)"
        elif is_deprecated "$bundle" "$t"; then
            bad_repl="${bad_repl} ${t}(itself deprecated)"
        fi
    done
    want_nw=3
    want_strw=1
    case "$DEPRECATED_UNTYPED" in *" ${fn} "*) want_nw=2; want_strw=0 ;; esac
    if [ "$nw" -eq "$want_nw" ] && [ -z "$foreign" ] && [ "$dep_a" -eq 1 ] && [ "$dep_b" -eq 1 ] \
        && [ "$strw" -eq "$want_strw" ] && [ "$nmsg" -eq 2 ] && [ "$nexact" -eq 2 ] && [ -n "$repl" ] && [ -z "$bad_repl" ]; then
        echo "ok      ${name} — ${fn} warns at both call sites with its exact advice, and nowhere in the bundle"
    else
        echo "FAIL    ${name} — ${fn} deprecation: ${nw} warning(s), want ${want_nw} (deprecated at lines ${la}"
        echo "        and ${lb}: ${dep_a}+${dep_b}, want 1+1; Str-typed at ${lb}: ${strw}, want ${want_strw};"
        echo "        exact advice at ${nexact} of ${nmsg} deprecation(s), want 2 of 2);"
        echo "        replacements named: [$(echo $repl)]${bad_repl:+, unusable:${bad_repl}}"
        echo "        want advice: ${want_msg}"
        [ -n "$foreign" ] && echo "        warnings NOT from the caller (the bundle itself warns):"
        printf '%s\n' "$warns" | sed 's/^/          /'
        drc=1
    fi
done

# --- The replacement keeps the diagnostics the deprecated name had --------------
# Every `bayan_json_v_obj_get` call is told to move to `_by_cstr` (a C-string key)
# or `_by_str` (a Str key). `_by_cstr` carries `key: cstring`, which buys two
# diagnostics: a Str passed to it warns, and an integer-literal key is
# a compile error. Dropping the annotation leaves every other gate green, and every
# migrated call then loses both — so they are pinned here, on the name callers
# are sent to, against each bundle that ships it. The Str probe passes one as a named
# local, a call's result, a global and, in a tail call, a field (1.11.8: only the local
# was pinned; cyrius sees the others from 6.6.13), and must get EXACTLY those four
# `passing Str-typed` warnings: no deprecation (the replacement is
# not deprecated) and nothing from inside the bundle.
#
# 1.11.0 adds the typed flat lookups' _by_cstr names, pinned the same way in every bundle that
# ships them.
JSON_CSTR="bayan_json_v_obj_get_by_cstr bayan_json_get_by_cstr bayan_json_get_int_by_cstr"
TOML_CSTR="bayan_toml_get_by_cstr bayan_toml_get_pair_by_cstr bayan_toml_count_by_cstr bayan_toml_get_sections_by_cstr bayan_toml_get_inline_by_cstr bayan_toml_get_array_by_cstr"
TYPED_CSTR=""
for f in $JSON_CSTR $TOML_CSTR; do TYPED_CSTR="$TYPED_CSTR bayan:$f"; done
for b in bayan-json bayan-yaml bayan-toml-tree; do
    for f in $JSON_CSTR; do TYPED_CSTR="$TYPED_CSTR $b:$f"; done
done
for f in $TOML_CSTR; do TYPED_CSTR="$TYPED_CSTR bayan-toml:$f"; done
for row in $TYPED_CSTR; do
    name=${row%%:*}
    fn=${row#*:}
    bundle="dist/${name}.cyr"
    pre="$OUT/pre_${name}.cyr"
    if [ ! -e "$bundle" ] || [ ! -e "$pre" ] || ! grep -q "^fn ${fn}(" "$bundle"; then
        echo "FAIL    ${name} — TYPED_CSTR names ${fn}, which ${bundle} does not define"
        drc=1; continue
    fi
    probe="$OUT/typed_${name}_${fn}.cyr"
    cp "$pre" "$probe"
    lb=$(( $(wc -l < "$pre") + 8 ))
    cat >> "$probe" <<PROBE

struct CcKey { s: Str; }
var cc_g: Str = 0;
fn cc_tail(h: *CcKey): i64 { return ${fn}(0, h.s); }
fn main(): i64 {
    var sk = str_from("k");
    var a = ${fn}(0, "k");
    var b = ${fn}(0, sk);
    var c = ${fn}(0, str_from("k"));
    var d = ${fn}(0, cc_g);
    return a + b + c + d + cc_tail(0);
}
var r = main();
syscall(SYS_EXIT, r);
PROBE
    ok=1
    if ! out=$(cyrius build --no-deps "$probe" "$OUT/typed_${name}_${fn}.bin" 2>&1); then
        ok=0; warns=$(echo "$out" | tail -20)
    else
        warns=$(echo "$out" | grep -o 'warning:.*' || true)
        nw=$(printf '%s\n' "$warns" | grep -c . || true)
        [ "$nw" -eq 4 ] || ok=0
        for want in "$lb:sk" "$((lb + 1)):str_from(..)" "$((lb + 2)):cc_g" "$((lb - 4)):h.s"; do
            strw=$(printf '%s\n' "$warns" | grep -E "^warning:(<source>|${probe}):${want%%:*}:[0-9]+: " \
                | grep -cF "passing Str-typed '${want#*:}' to '${fn}' which expects a cstring" || true)
            [ "$strw" -eq 1 ] || ok=0
        done
    fi
    lit="$OUT/typed_lit_${name}_${fn}.cyr"
    cp "$pre" "$lit"
    cat >> "$lit" <<PROBE

fn main(): i64 {
    var c = ${fn}(0, 5);
    return c;
}
var r = main();
syscall(SYS_EXIT, r);
PROBE
    if lout=$(cyrius build --no-deps "$lit" "$OUT/typed_lit_${name}_${fn}.bin" 2>&1); then
        ok=0; litmsg="COMPILED (want a compile error)"
    elif ! echo "$lout" | grep -q "passing integer literal 5 to '${fn}' which expects a cstring"; then
        ok=0; litmsg="failed, but not on the cstring check: $(echo "$lout" | grep -m1 -o 'error:.*')"
    else
        litmsg="refused"
    fi
    if [ "$ok" -eq 1 ]; then
        echo "ok      ${name} — ${fn} warns on a Str local, call result, global and field (and only those), refuses an integer key"
    else
        echo "FAIL    ${name} — ${fn} lost a diagnostic of its \`key: cstring\`: want exactly four"
        echo "        'passing Str-typed' warnings, at lines $((lb - 4)) and ${lb} to $((lb + 2)), and an integer-literal key refused;"
        echo "        integer-literal key: ${litmsg}; Str probe warnings:"
        printf '%s\n' "${warns:-(none)}" | sed 's/^/          /'
        drc=1
    fi
done

if [ "$drc" -ne 0 ]; then
    echo
    echo "A deprecated bayan fn no longer warns its caller or gives its exact advice, bayan"
    echo "calls a deprecated fn, a bundle warns on its own, or the C-string lookup lost its"
    echo "diagnostics. See the DEPRECATED and TYPED_CSTR blocks in this script."
    rc=1
fi
exit "$rc"
