#!/bin/sh
# tz-parity.sh — bayan_tz_load against glibc's date(1) and tzcode's zdump(8) (1.11.2).
#
# The tz module copies glibc's rules on purpose (src/tz.cyr's header), so its oracle is glibc's
# localtime as GNU date reports it. For EVERY zone file on the host (right/ and posix/ are
# copies, and right/ counts leap seconds the module does not) it builds an instant list: random
# instants across 1901..2242, a few in 1800, 2500 and 3000 (past every file's last transition,
# so the footer's rule answers), and every transition zdump(8) reports in 1902..2240 with one
# second either side. Then two comparisons:
#   (1) bayan_tz_load(zone)'s offset at each instant against `date -d @EPOCH +%::z` under TZ=zone,
#       to the second (LMT offsets have seconds);
#   (2) its offset AND its isdst at each transition zdump reports against zdump's own gmtoff= and
#       isdst= (tzcode's localtime, a second implementation; date cannot print isdst).
# Then the TZ forms that are not zone names, against date: POSIX strings in every date form,
# ":name", an absolute path, empty, unset (/etc/localtime), a DST name with no dates (glibc's
# posixrules borrowing, compared before 2007 as darshini's script explains), a posixrules whose
# type has isdst 2, offsets past 24 hours. And what a prompt must survive: TZ naming a FIFO, a
# device or a directory is UTC, at once.
#
# Usage (from the repository root):
#   scripts/tz-parity.sh [random-count]      (default 300)
# Exits non-zero on any mismatch, and prints the counts compared.
set -eu
export LC_ALL=C
[ -f src/tz.cyr ] || { echo "tz-parity: run from the repository root" >&2; exit 1; }
N="${1:-300}"
DATE=
for d in date gnudate; do
    if command -v "$d" > /dev/null 2>&1 && "$d" --version 2> /dev/null | head -1 | grep -q 'GNU coreutils'; then
        DATE="$d"
        break
    fi
done
[ -n "$DATE" ] || { echo "tz-parity: needs GNU date (glibc's TZ rules; Ubuntu 26.04: gnu-coreutils)" >&2; exit 1; }
command -v zdump > /dev/null 2>&1 || { echo "tz-parity: needs zdump(8)" >&2; exit 1; }
ZI="${TZDIR:-/usr/share/zoneinfo}"
[ -f "$ZI/America/New_York" ] || { echo "tz-parity: needs zoneinfo at $ZI" >&2; exit 1; }
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT

# The probe: argv[1] is the TZ value ("-unset-" for none); stdin holds epochs, one a line;
# stdout gets "EPOCH +HH:MM:SS SECONDS ISDST" for each.
mkdir -p build
cat > build/tz-parity-probe.cyr <<'EOF'
include "lib/syscalls.cyr"
include "lib/string.cyr"
include "lib/alloc.cyr"
include "lib/io.cyr"
include "lib/fmt.cyr"
include "lib/args.cyr"
include "src/tz.cyr"

fn two(b, v): i64 {
    store8(b, 48 + (v / 10) % 10);
    store8(b + 1, 48 + v % 10);
    return 0;
}

fn main(): i64 {
    alloc_init();
    args_init();
    var spec = argv(1);
    if (streq(spec, "-unset-") == 1) { spec = 0; }
    var z = bayan_tz_load(spec);
    var cap = 33554432;
    var ib = alloc(cap);
    var got = 0;
    while (got < cap - 1) {
        var r = sys_read(0, ib + got, cap - 1 - got);
        if (r <= 0) { break; }
        got = got + r;
    }
    store8(ib + got, 0);
    var out = alloc(got * 4 + 4096);
    var o = 0;
    var i = 0;
    while (i < got) {
        var j = i;
        while (j < got && load8(ib + j) != 10) { j = j + 1; }
        if (j > i) {
            store8(ib + j, 0);
            var t = atoi(ib + i);
            var off = bayan_tz_zone_offset(z, t);
            var dst = bayan_tz_zone_isdst(z, t);
            o = o + fmt_int_buf(t, out + o);
            store8(out + o, 32);
            var a = off;
            store8(out + o + 1, 43);
            if (a < 0) { store8(out + o + 1, 45); a = 0 - a; }
            two(out + o + 2, a / 3600);
            store8(out + o + 4, 58);
            two(out + o + 5, (a % 3600) / 60);
            store8(out + o + 7, 58);
            two(out + o + 8, a % 60);
            store8(out + o + 10, 32);
            o = o + 11;
            o = o + fmt_int_buf(off, out + o);
            store8(out + o, 32);
            o = o + 1;
            o = o + fmt_int_buf(dst, out + o);
            store8(out + o, 10);
            o = o + 1;
        }
        i = j + 1;
    }
    sys_write(1, out, o);
    return 0;
}

var r = main();
syscall(SYS_EXIT, r);
EOF
cyrius build build/tz-parity-probe.cyr build/tz-parity-probe > "$T/build.log" 2>&1 || {
    cat "$T/build.log"; echo "tz-parity: the probe did not build" >&2; exit 1; }
P="$PWD/build/tz-parity-probe"

# Random instants, deterministic seed, -2^31 .. 2^33, and the fixed ones.
awk -v n="$N" 'BEGIN { srand(1701); for (i = 0; i < n; i++)
    printf "%d\n", int(-2147483648 + rand() * (8589934592 + 2147483648)) }' > "$T/rand"
printf '%s\n' 0 1 -1 86399 86400 -86400 -2147483648 2147483647 8589934591 1700000000 \
    -5364662400 -5333040000 16725225600 16740950400 32503680000 32519318400 >> "$T/rand"

fail=0
zones=0
n_date=0
n_zd=0
# $1 = label, $2 = TZ value or "-unset-", $3 = instants file, [$4 = only instants below this]
vs_date() {
    sort -un "$3" > "$T/e"
    if [ -n "${4:-}" ]; then awk -v m="$4" '$1 < m' "$T/e" > "$T/e2" && mv "$T/e2" "$T/e"; fi
    sed 's/^/@/' "$T/e" > "$T/at"
    if [ "$2" = "-unset-" ]; then
        env -u TZ "$DATE" -f "$T/at" '+%::z' > "$T/dz"
        env -u TZ "$P" -unset- < "$T/e" | awk '{ print $1, $2 }' > "$T/got"
    else
        TZ="$2" "$DATE" -f "$T/at" '+%::z' > "$T/dz"
        "$P" "$2" < "$T/e" | awk '{ print $1, $2 }' > "$T/got"
    fi
    # date writes the tzdb's "-00" (no local time in use, offset 0) as -00:00:00 (RFC 3339's
    # unknown-offset spelling); the offset is 0.
    sed 's/^-00:00:00$/+00:00:00/' "$T/dz" | paste -d' ' "$T/e" - > "$T/want"
    k=$(wc -l < "$T/want")
    n_date=$((n_date + k))
    if ! cmp -s "$T/want" "$T/got"; then
        echo "tz-parity: FAIL $1 against date (- date, + bayan):"
        diff "$T/want" "$T/got" | head -8
        fail=1
        return 1
    fi
    return 0
}

find "$ZI" -type f ! -path "$ZI/right/*" ! -path "$ZI/posix/*" ! -name posixrules ! -name localtime \
    | sort > "$T/files"
while read -r f; do
    head -c 4 "$f" 2> /dev/null | grep -q '^TZif' || continue
    z="${f#"$ZI"/}"
    zones=$((zones + 1))
    cp "$T/rand" "$T/inst"
    # zdump's transitions: "ZONE  Sun Mar 10 06:59:59 2024 UT = ... isdst=0 gmtoff=-18000".
    zdump -v -c 1902,2240 "$z" 2> /dev/null \
        | awk '$7 == "UT" && $6 ~ /^[0-9]+$/ && $6 >= 1902 && $6 <= 2240 && /isdst=/ {
              d = ""; g = ""
              for (i = 8; i <= NF; i++) { if ($i ~ /^isdst=/) d = substr($i, 7); if ($i ~ /^gmtoff=/) g = substr($i, 8) }
              print $3, $4, $6, $5, "UTC"; print g, d > "/dev/stderr" }' \
        > "$T/zd_when" 2> "$T/zd_what" || true
    if [ -s "$T/zd_when" ]; then
        "$DATE" -u -f "$T/zd_when" '+%s' > "$T/zd_e"
        awk '{ print $1 - 1; print $1; print $1 + 1 }' "$T/zd_e" >> "$T/inst"
        # (2): offset and isdst at each instant zdump names, against zdump.
        paste -d' ' "$T/zd_e" "$T/zd_what" > "$T/zwant"
        "$P" "$z" < "$T/zd_e" | awk '{ print $1, $3, $4 }' > "$T/zgot"
        n_zd=$((n_zd + $(wc -l < "$T/zwant")))
        if ! cmp -s "$T/zwant" "$T/zgot"; then
            echo "tz-parity: FAIL $z against zdump (- zdump, + bayan; epoch gmtoff isdst):"
            diff "$T/zwant" "$T/zgot" | head -8
            fail=1
        fi
    fi
    vs_date "$z" "$z" "$T/inst" || true
done < "$T/files"
echo "tz-parity: $zones zones: $n_date instants against date, $n_zd transitions against zdump"

# The TZ forms that are not zone names, against date.
form() {   # $1 = label, $2 = TZ value, [$3 = only instants below this]
    if vs_date "$1" "$2" "$T/rand" "${3:-}"; then echo "tz-parity: ok   $1"; fi
}
form ":America/New_York" ":America/New_York"
form "absolute path" "$ZI/Asia/Tokyo"
form "TZ empty (UTC)" ""
form "TZ unset (/etc/localtime)" "-unset-"
form "POSIX EST5EDT,M3.2.0,M11.1.0" "EST5EDT,M3.2.0,M11.1.0"
form "POSIX <+0330>-3:30" "<+0330>-3:30"
form "POSIX AEST-10AEDT,M10.1.0,M4.1.0/3 (southern)" "AEST-10AEDT,M10.1.0,M4.1.0/3"
form "POSIX IST-1GMT0,M10.5.0,M3.5.0/1 (negative DST)" "IST-1GMT0,M10.5.0,M3.5.0/1"
form "POSIX Jn / n forms" "AAA3BBB,J60/2,300/3"
form "POSIX permanent DST" "EST5EDT4,0/0,J365/25"
form "POSIX rule times past 24 h" "AAA3BBB,M3.2.0/-2,M11.1.0/26"
form "POSIX after a colon, no DST" ":EST5"
form "POSIX after a colon, half hour" ":IST-5:30"
form "POSIX after a colon, with rules" ":EST5EDT,M3.2.0,M11.1.0"
form "POSIX offset past 24 hours" "EST25"
form "POSIX offset far past 24 hours" "EST99"
form "POSIX offset with seconds" "AAA5:30:15"
form "POSIX quoted name too short" "<A>5"
form "POSIX DST without dates (posixrules, < 2007)" "XST8XDT" 1167609600
form "POSIX east, no dates (posixrules, < 2007)" "AAA-3BBB" 1167609600
# A type with isdst above 1 stands in for posixrules, in force between its two transitions,
# 2004 to 2012, so an instant reaches it: glibc refuses the file, and so does bayan.
mkdir "$T/hz"
{
    printf 'TZif\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000'
    printf '\000\000\000\000\000\000\000\000\000\000\000\000'
    printf '\000\000\000\002\000\000\000\002\000\000\000\004'
    printf '\100\000\000\000\120\000\000\000\001\000'
    printf '\377\377\271\260\000\000\377\377\307\300\005\000AAA\000'
} > "$T/hz/posixrules"
TZDIR="$T/hz"
export TZDIR
form "posixrules with a bad isdst" "XST8XDT"
unset TZDIR

# What a prompt must survive: each is UTC, and returns.
mkfifo "$T/fifo"
for tz in "$T/fifo" ":$T/fifo" /dev/zero :/dev/zero /dev/null "$T" /; do
    if printf '0\n1700000000\n' | timeout 5 "$P" "$tz" > "$T/got"; then
        if [ "$(awk '{ print $3 }' "$T/got" | sort -u)" = "0" ]; then
            echo "tz-parity: ok   TZ='$tz' is UTC"
        else
            echo "tz-parity: FAIL TZ='$tz' is not UTC"; fail=1
        fi
    else
        echo "tz-parity: FAIL TZ='$tz' hung or failed"; fail=1
    fi
done
[ "$fail" -eq 0 ] && echo "tz-parity: PASS"
exit "$fail"
