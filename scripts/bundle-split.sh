#!/usr/bin/env bash
#
# bundle-split.sh — the full bundle carries no PDF, and bayan-pdf sits beside it (1.11.6, ADR 0019).
#
# Through 1.11.5 dist/bayan.cyr held src/pdf.cyr and src/pdf_flow.cyr and dist/bayan-pdf.cyr held
# them again, so a program could not include both: cyrius refuses a `const` declared twice
# (architecture note 002). From 1.11.6 bayan-pdf is the one bundle with the PDF modules, and a
# program that wants PDF and anything else of bayan's includes the two. Nothing else in the suite
# would notice if that stopped being true: every bundle still compiles alone (consumer-check.sh), a
# second `var` of the same value is silent, and a second `fn` is a warning only a program with both
# bundles prints. So this checks, on the committed dist/:
#
#   a. no bundle but bayan-pdf defines a name that starts bayan_pdf_, or any name the PDF modules
#      declare (their private _pdf* helpers included), and bayan-pdf defines every one of them;
#   b. bayan.cyr and bayan-pdf.cyr share no top-level name — functions, globals, consts, enums and
#      their members, structs — and neither's code names a function of the other, so each stands
#      without the other;
#   c. a program that includes both compiles without a warning and gives the right answers in BOTH
#      orders;
#   d. a program that includes bayan-pdf alone does too, from exactly the leaves its .deps sidecar
#      names: they are the only includes, and the bundle goes in without its own `# Requires` lines,
#      for the reason consumer-check.sh gives.
#
# The programs of c and d write a one-page PDF, parse it back and read its text; c's also parse JSON
# through a canonical name and through a _compat alias. Each exits 42 when every answer is right: a
# compile that failed leaves an empty file, which runs as an empty script and exits 0.
#
# Usage: scripts/bundle-split.sh [--aarch64|--riscv64] [workdir]     (default: build/.bundle-split)
#
# CI runs it in the `dist` job, and with --aarch64 and --riscv64, under qemu, in the jobs of those names.
set -euo pipefail
cd "$(dirname "$0")/.."

ARCH=""
RUNNER=""
if [ "${1:-}" = "--aarch64" ]; then ARCH="--aarch64"; RUNNER="qemu-aarch64"; shift; fi
if [ "${1:-}" = "--riscv64" ]; then ARCH="--riscv64"; RUNNER="qemu-riscv64"; shift; fi
OUT="${1:-build/.bundle-split}"
mkdir -p "$OUT"
rc=0

# --- a, b: what each bundle declares ------------------------------------------
python3 - <<'PY' || rc=1
import glob, re, sys

# A `# ` comment, a string, a char literal. A `#word` is an attribute or a directive and stays.
NOISE = re.compile(r'''(?P<c>\#(?![a-z@])[^\n]*)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])+' ''', re.S | re.X)
TOKEN = re.compile(r'[{}]|[A-Za-z_][A-Za-z0-9_]*')
KINDS = {"fn", "var", "const", "enum", "struct", "union"}


def code(text):
    return NOISE.sub(lambda m: "" if m.group("c") else " 0 ", text)


# {name: kind} for every declaration outside braces, and every member of an enum.
def names(text, where):
    src = code(text)
    out, depth, toks = {}, 0, list(TOKEN.finditer(src))
    for i, t in enumerate(toks):
        w = t.group()
        if w == "{":
            depth += 1
        elif w == "}":
            depth -= 1
            if depth < 0:
                sys.exit(f"FAIL    {where}: unbalanced braces; this script cannot read it")
        elif depth == 0 and w in KINDS and i + 1 < len(toks):
            name = toks[i + 1].group()
            out[name] = w
            if w == "enum":
                body = src[src.index("{", t.end()) + 1:]
                body = re.sub(r"\([^)]*\)", "", body[:body.index("}")])
                for part in re.split(r"[;,\n]", body):
                    m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)", part)
                    if m:
                        out[m.group(1)] = "enum member"
    if depth != 0:
        sys.exit(f"FAIL    {where}: unbalanced braces; this script cannot read it")
    return out


# An extractor that misses a kind of declaration would find no name in common and read green.
SAMPLE = '''# fn in_comment() {
#deprecated("fn in_string() {")
fn f_one(a: i64, b): bool { var local = '{'; const inner = "}"; return a; }
var g_one = "var in_string_too = 1; {";
var g_arr: i64[4];
const C_ONE = 7;  # const in_comment_too = 1;
enum E_ONE { M_ONE = 1; M_TWO(x, y); M_THREE }
struct S_ONE { field: i64; }
'''
WANT = {"f_one": "fn", "g_one": "var", "g_arr": "var", "C_ONE": "const", "E_ONE": "enum",
        "M_ONE": "enum member", "M_TWO": "enum member", "M_THREE": "enum member", "S_ONE": "struct"}
if names(SAMPLE, "the sample") != WANT:
    sys.exit(f"FAIL    the name extractor misreads its own sample: {names(SAMPLE, 'the sample')}")


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


FULL, PDF = "dist/bayan.cyr", "dist/bayan-pdf.cyr"
bundles = sorted(glob.glob("dist/bayan*.cyr"))
if FULL not in bundles or PDF not in bundles:
    sys.exit(f"FAIL    {FULL} or {PDF} is missing: run 'cyrius distlib --all'")
decl = {b: names(read(b), b) for b in bundles}
pdf_src = {}
for p in ("src/pdf.cyr", "src/pdf_flow.cyr"):
    pdf_src.update(names(read(p), p))
bad = 0


def fail(head, rows):
    global bad
    bad = 1
    print(f"FAIL    {head}")
    for r in rows[:20]:
        print(f"          {r}")
    if len(rows) > 20:
        print(f"          and {len(rows) - 20} more")


for b in bundles:
    if b == PDF:
        continue
    hit = [f"{decl[b][n]} {n}" for n in sorted(decl[b]) if n.startswith("bayan_pdf_") or n in pdf_src]
    if hit:
        fail(f"{b} declares {len(hit)} PDF name(s); only {PDF} may (cyrius.cyml, [lib.pdf])", hit)
gone = [f"{pdf_src[n]} {n}" for n in sorted(pdf_src) if n not in decl[PDF]]
if gone:
    fail(f"{PDF} lacks {len(gone)} name(s) the PDF modules declare", gone)
if not bad:
    pub = sum(1 for n in decl[PDF] if n.startswith("bayan_pdf_"))
    print(f"ok      only {PDF} carries the PDF modules: {pub} bayan_pdf_ names there,"
          f" none in the other {len(bundles) - 1} bundles")

both = sorted(set(decl[FULL]) & set(decl[PDF]))
if both:
    fail(f"{FULL} and {PDF} both declare {len(both)} name(s)",
         [f"{n} ({decl[FULL][n]} / {decl[PDF][n]})" for n in both])
for a, b in ((FULL, PDF), (PDF, FULL)):
    used = set(t.group() for t in TOKEN.finditer(code(read(a)))) - set(decl[a])
    reach = sorted(n for n in used if decl[b].get(n) == "fn")
    if reach:
        fail(f"{a} names {len(reach)} function(s) of {b}, so it needs that bundle beside it", reach)
if not bad:
    print(f"ok      {FULL} ({len(decl[FULL])} top-level names) and {PDF} ({len(decl[PDF])}) share none,"
          " and neither names a function of the other")
sys.exit(bad)
PY

# --- c, d: programs that include them -----------------------------------------
pdf_row() {
    cat <<'CYR'

# A one-page file laid out by pdf_flow.cyr, written, parsed back and read: 0 when the text survives.
fn pdf_row(): i64 {
    var doc = bayan_pdf_new();
    if (doc == 0) { return 1; }
    var flow = bayan_pdf_flow_new(doc, bayan_pdf_page_size_w(PDF_PAGE_A4), bayan_pdf_page_size_h(PDF_PAGE_A4));
    if (flow == 0) { return 1; }
    if (bayan_pdf_flow_paragraph(flow, str_from("one bundle each")) != 0) { return 2; }
    if (bayan_pdf_flow_finish(flow) != 0) { return 2; }
    var bytes = bayan_pdf_to_bytes(doc);
    if (bytes == 0) { return 3; }
    var back = bayan_pdf_parse_buf(str_data(bytes), str_len(bytes));
    if (back == 0) { return 4; }
    if (str_index_of_cstr(bayan_pdf_extract_text(back), "one bundle each") < 0) { return 5; }
    return 0;
}
CYR
}

json_row() {
    cat <<'CYR'

# {"n": 7} through the canonical parser and through its alias: 0 when each reads 7.
fn json_row(): i64 {
    var a = bayan_json_v_parse(str_from("{\"n\": 7}"));
    var b = json_v_parse(str_from("{\"n\": 7}"));
    if (a == 0 || b == 0) { return 11; }
    if (bayan_json_v_int(bayan_json_v_obj_get_by_cstr(a, "n")) != 7) { return 12; }
    if (json_v_int(bayan_json_v_obj_get_by_cstr(b, "n")) != 7) { return 13; }
    return 0;
}
CYR
}

# $1 the program's name, $2 what it shows, $3.. the rows main() runs.
check_program() {
    local name=$1 what=$2
    shift 2
    {
        echo
        echo 'fn main(): i64 {'
        echo '    alloc_init();'
        echo '    var bad = 0;'
        for row in "$@"; do echo "    bad = ${row}(); if (bad != 0) { return bad; }"; done
        echo '    return 42;'
        echo '}'
        echo 'var r = main();'
        echo 'syscall(SYS_EXIT, r);'
    } >> "$OUT/$name.cyr"
    # shellcheck disable=SC2086  # ARCH is one flag or nothing
    if ! out=$(./scripts/no-warnings.sh cyrius build --no-deps $ARCH "$OUT/$name.cyr" "$OUT/$name.bin" 2>&1); then
        echo "FAIL    ${what} — does not compile cleanly:"
        printf '%s\n' "$out" | tail -12 | sed 's/^/          /'
        rc=1
        return 0
    fi
    local got=0
    $RUNNER "$OUT/$name.bin" || got=$?
    if [ "$got" -ne 42 ]; then
        echo "FAIL    ${what} — exited ${got}, not 42 (the row that failed is in ${OUT}/${name}.cyr)"
        rc=1
        return 0
    fi
    echo "ok      ${what} — compiles without a warning and answers right${ARCH:+ (${ARCH#--})}"
}

full='include "dist/bayan.cyr"'
pdf='include "dist/bayan-pdf.cyr"'
{ echo "$full"; echo "$pdf"; pdf_row; json_row; } > "$OUT/full-then-pdf.cyr"
check_program full-then-pdf "bayan.cyr, then bayan-pdf.cyr" pdf_row json_row
{ echo "$pdf"; echo "$full"; pdf_row; json_row; } > "$OUT/pdf-then-full.cyr"
check_program pdf-then-full "bayan-pdf.cyr, then bayan.cyr" pdf_row json_row

leaves=$(grep -v -e '^#' -e '^$' dist/bayan-pdf.deps || true)
{
    for m in $leaves; do echo "include \"lib/${m}.cyr\""; done
    sed '/^include "lib\//d' dist/bayan-pdf.cyr
    pdf_row
} > "$OUT/pdf-alone.cyr"
check_program pdf-alone "bayan-pdf.cyr alone, from its $(echo $leaves | wc -w) declared leaves" pdf_row

if [ "$rc" -ne 0 ]; then
    echo
    echo "::error::the full bundle and bayan-pdf must not overlap and must work side by side (docs/adr/0019)"
fi
exit "$rc"
