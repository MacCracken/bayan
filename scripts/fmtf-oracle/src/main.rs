// fmtf-oracle — serde_json 1.0.154's and Rust's `{}` text for f64 and f32 bit patterns, the oracle
// for bayan's bayan_f64_to_json_serde / _display and bayan_f32_to_json_serde / _display (1.11.2).
// Cargo.lock pins serde_json 1.0.154 and zmij 1.0.23. From the repository root:
//
//   cargo run --release --manifest-path scripts/fmtf-oracle/Cargo.toml -- curated64 > tests/fixtures/numeric/fmtf64.vec
//   cargo run --release --manifest-path scripts/fmtf-oracle/Cargo.toml -- curated32 > tests/fixtures/numeric/fmtf32.vec
//
// curated64 / curated32 write `<hexbits> <serde_json text> <Display text>`, the Display column `=`
// where it is serde_json's digits laid out positionally (derive_display; tests/fmtf.tcyr derives it
// the same way). The other modes stream `<64|32> <hexbits> <serde_json> <Display>` lines, full
// text, for a scratch differential: rand64 N SEED, rand32 N SEED, band32 LOHEX HIHEX (every f32
// pattern in the range), band64 LOHEX N (N consecutive f64 patterns), and `ties` counts the tie
// rows.
use std::io::{BufWriter, Write};

static mut COMPACT: bool = false;

// Rust's Display text derived from serde_json's: the same digits and decimal
// exponent laid out positionally with no ".0". None for "null".
fn derive_display(s: &str) -> Option<String> {
    if s == "null" { return None; }
    let (neg, body) = if let Some(b) = s.strip_prefix('-') { (true, b) } else { (false, s) };
    let (mant, exp): (&str, i64) = match body.find('e') {
        Some(i) => (&body[..i], body[i + 1..].parse().unwrap()),
        None => (body, 0),
    };
    let point = mant.find('.').unwrap_or(mant.len()) as i64;
    let all: String = mant.chars().filter(|c| c.is_ascii_digit()).collect();
    let lead = all.len() - all.trim_start_matches('0').len();
    let digits = all.trim_start_matches('0').trim_end_matches('0').to_string();
    let mut out = String::new();
    if neg { out.push('-'); }
    if digits.is_empty() { out.push('0'); return Some(out); }
    let k = point - lead as i64 + exp;
    let n = digits.len() as i64;
    if k <= 0 {
        out.push_str("0.");
        for _ in 0..(-k) { out.push('0'); }
        out.push_str(&digits);
    } else if k >= n {
        out.push_str(&digits);
        for _ in 0..(k - n) { out.push('0'); }
    } else {
        out.push_str(&digits[..k as usize]);
        out.push('.');
        out.push_str(&digits[k as usize..]);
    }
    Some(out)
}

fn disp_col(s: &str, d: String) -> String {
    if unsafe { COMPACT } {
        if let Some(dd) = derive_display(s) {
            if dd == d { return "=".to_string(); }
        }
    }
    d
}

fn line64(out: &mut impl Write, bits: u64) {
    let x = f64::from_bits(bits);
    let s = serde_json::to_string(&x).unwrap();
    let d = disp_col(&s, format!("{}", x));
    if unsafe { COMPACT } {
        writeln!(out, "{:016x} {} {}", bits, s, d).unwrap();
    } else {
        writeln!(out, "64 {:016x} {} {}", bits, s, d).unwrap();
    }
}

fn line32(out: &mut impl Write, bits: u32) {
    let x = f32::from_bits(bits);
    let s = serde_json::to_string(&x).unwrap();
    let d = disp_col(&s, format!("{}", x));
    if unsafe { COMPACT } {
        writeln!(out, "{:08x} {} {}", bits, s, d).unwrap();
    } else {
        writeln!(out, "32 {:08x} {} {}", bits, s, d).unwrap();
    }
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        // xorshift64*
        let mut x = self.0;
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        self.0 = x;
        x.wrapping_mul(0x2545F4914F6CDD1D)
    }
}

fn ties64() -> Vec<u64> {
    // m * 2^e for every 10-bit m across every exponent: where the two tie rules disagree.
    let mut v = Vec::new();
    for be in 1..2047u64 {
        for m in 0..1024u64 {
            let bits = (be << 52) | (m << 42);
            let x = f64::from_bits(bits);
            let s = serde_json::to_string(&x).unwrap();
            let disp = format!("{}", x);
            if digits_of(&s) != digits_of(&disp) {
                v.push(bits);
            }
        }
    }
    v
}

fn ties32() -> Vec<u32> {
    let mut v = Vec::new();
    for be in 1..255u32 {
        for m in 0..1024u32 {
            let bits = (be << 23) | (m << 13);
            let x = f32::from_bits(bits);
            let s = serde_json::to_string(&x).unwrap();
            let disp = format!("{}", x);
            if digits_of(&s) != digits_of(&disp) {
                v.push(bits);
            }
        }
    }
    v
}

// The significant digits of a printed number, leading/trailing zeros stripped.
fn digits_of(t: &str) -> String {
    let mant: &str = match t.find(|c| c == 'e' || c == 'E') {
        Some(i) => &t[..i],
        None => t,
    };
    let d: String = mant.chars().filter(|c| c.is_ascii_digit()).collect();
    d.trim_start_matches('0').trim_end_matches('0').to_string()
}

fn curated64(out: &mut impl Write) {
    let mut set: Vec<u64> = Vec::new();
    // zeros, non-finite
    for b in [0u64, 0x8000000000000000, 0x7FF0000000000000, 0xFFF0000000000000,
              0x7FF8000000000000, 0xFFF8000000000000, 0x7FF0000000000001, 0x7FFFFFFFFFFFFFFF] {
        set.push(b);
    }
    // every power of two, both signs
    for e in 0..2098i64 {
        let bits: u64 = if e < 52 { 1u64 << e } else { ((e - 51) as u64) << 52 };
        set.push(bits);
        set.push(bits | 0x8000000000000000);
    }
    // powers of ten and their ±1-ulp neighbours, both signs
    for k in -325i32..=309 {
        let x: f64 = format!("1e{}", k).parse().unwrap();
        let b = x.to_bits();
        if b == 0 || b >= 0x7FF0000000000000 { continue; }
        for d in [b - 1, b, b + 1] {
            if d == 0 || d >= 0x7FF0000000000000 { continue; }
            set.push(d);
            set.push(d | 0x8000000000000000);
        }
    }
    // form thresholds: around 1e-5, 1e-6, 1e-7, 1e15, 1e16, 1e17, 1e21, 1e22, ±8 ulps
    for t in ["1e-5", "1e-6", "1e-7", "9.999999999999999e-6", "1e15", "1e16", "1e17",
              "9999999999999998", "1e21", "1e22", "123456789012345680", "0.00001", "0.000015"] {
        let x: f64 = t.parse().unwrap();
        let b = x.to_bits() as i64;
        for d in -8i64..=8 {
            set.push((b + d) as u64);
        }
    }
    // subnormals and the normal seam
    for b in [1u64, 2, 3, 0xF, 0x10, 0xFFFFF, 0x8000000000000, 0xFFFFFFFFFFFFE, 0xFFFFFFFFFFFFF,
              0x10000000000000, 0x10000000000001, 0x1FFFFFFFFFFFFF, 0x7FEFFFFFFFFFFFFF,
              0x7FEFFFFFFFFFFFFE, 0x7FE0000000000000, 0x3FF0000000000001, 0x3FEFFFFFFFFFFFFF] {
        set.push(b);
        set.push(b | 0x8000000000000000);
    }
    // integers 0..1000, and around 2^53
    for i in 0..=1000u64 {
        set.push((i as f64).to_bits());
    }
    for d in -4i64..=4 {
        set.push(((9007199254740992i64 + d) as f64).to_bits());
    }
    // the issue's six rows
    for b in [0x25E0000000000000u64, 0x3E60000000000000, 0x3EB0C6F7A0B5ED8D, 0x3EB92A737110E454,
              0x4350000000000000, 0x4440000000000000] {
        set.push(b);
    }
    // ties (the two rules differ)
    for b in ties64() {
        set.push(b);
        set.push(b | 0x8000000000000000);
    }
    // seeded random finite bit patterns
    let mut r = Rng(0x9E3779B97F4A7C15);
    let mut n = 0;
    while n < 2500 {
        let b = r.next();
        if (b & 0x7FF0000000000000) == 0x7FF0000000000000 { continue; }
        set.push(b);
        n += 1;
    }
    // seeded short decimals: 1..6 significant digits, exponent -320..300
    let mut n2 = 0;
    while n2 < 2500 {
        let nd = 1 + (r.next() % 6) as u32;
        let mut m = r.next() % 10u64.pow(nd);
        if m == 0 { m = 1; }
        let e = (r.next() % 621) as i64 - 320;
        let x: f64 = format!("{}e{}", m, e).parse().unwrap();
        let b = x.to_bits();
        if b == 0 || b >= 0x7FF0000000000000 { continue; }
        set.push(b);
        n2 += 1;
    }
    let mut seen = std::collections::HashSet::new();
    for b in set { if seen.insert(b) { line64(out, b); } }
}

fn curated32(out: &mut impl Write) {
    let mut set: Vec<u32> = Vec::new();
    for b in [0u32, 0x80000000, 0x7F800000, 0xFF800000, 0x7FC00000, 0xFFC00000, 0x7F800001, 0x7FFFFFFF] {
        set.push(b);
    }
    for e in 0..277i32 {
        let bits: u32 = if e < 23 { 1u32 << e } else { ((e - 22) as u32) << 23 };
        set.push(bits);
        set.push(bits | 0x80000000);
    }
    for k in -46i32..=39 {
        let x: f32 = format!("1e{}", k).parse().unwrap();
        let b = x.to_bits();
        if b == 0 || b >= 0x7F800000 { continue; }
        for d in [b - 1, b, b + 1] {
            if d == 0 || d >= 0x7F800000 { continue; }
            set.push(d);
            set.push(d | 0x80000000);
        }
    }
    for t in ["1e-5", "1e-6", "1e-7", "1e12", "1e13", "1e15", "1e16", "1e17", "16777216", "0.1",
              "0.2", "0.3", "3.4028235e38", "1.1754944e-38"] {
        let x: f32 = t.parse().unwrap();
        let b = x.to_bits() as i64;
        for d in -8i64..=8 {
            let v = b + d;
            if v <= 0 || v >= 0x7F800000 { continue; }
            set.push(v as u32);
        }
    }
    for b in [1u32, 2, 3, 0xF, 0x7FFFFF, 0x400000, 0x800000, 0x800001, 0xFFFFFF, 0x7F7FFFFF,
              0x7F7FFFFE, 0x3F800001, 0x3F7FFFFF] {
        set.push(b);
        set.push(b | 0x80000000);
    }
    for i in 0..=1000u32 {
        set.push((i as f32).to_bits());
    }
    for d in -4i64..=4 {
        set.push(((16777216i64 + d) as f32).to_bits());
    }
    for b in ties32() {
        set.push(b);
        set.push(b | 0x80000000);
    }
    let mut r = Rng(0xD1B54A32D192ED03);
    let mut n = 0;
    while n < 4000 {
        let b = r.next() as u32;
        if (b & 0x7F800000) == 0x7F800000 { continue; }
        set.push(b);
        n += 1;
    }
    let mut n2 = 0;
    while n2 < 4000 {
        let nd = 1 + (r.next() % 6) as u32;
        let mut m = r.next() % 10u64.pow(nd);
        if m == 0 { m = 1; }
        let e = (r.next() % 85) as i64 - 45;
        let x: f32 = format!("{}e{}", m, e).parse().unwrap();
        let b = x.to_bits();
        if b == 0 || b >= 0x7F800000 { continue; }
        set.push(b);
        n2 += 1;
    }
    let mut seen = std::collections::HashSet::new();
    for b in set { if seen.insert(b) { line32(out, b); } }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let stdout = std::io::stdout();
    let mut out = BufWriter::with_capacity(1 << 20, stdout.lock());
    match args[1].as_str() {
        "curated64" => { unsafe { COMPACT = true; } curated64(&mut out) }
        "curated32" => { unsafe { COMPACT = true; } curated32(&mut out) }
        "rand64" => {
            let n: u64 = args[2].parse().unwrap();
            let mut r = Rng(args[3].parse().unwrap());
            for _ in 0..n { line64(&mut out, r.next()); }
        }
        "rand32" => {
            let n: u64 = args[2].parse().unwrap();
            let mut r = Rng(args[3].parse().unwrap());
            for _ in 0..n { line32(&mut out, r.next() as u32); }
        }
        "band32" => {
            let lo = u32::from_str_radix(&args[2], 16).unwrap();
            let hi = u32::from_str_radix(&args[3], 16).unwrap();
            let mut b = lo;
            loop {
                line32(&mut out, b);
                if b == hi { break; }
                b += 1;
            }
        }
        "band64" => {
            let lo = u64::from_str_radix(&args[2], 16).unwrap();
            let n: u64 = args[3].parse().unwrap();
            for i in 0..n { line64(&mut out, lo + i); }
        }
        "ties" => {
            let t = ties64();
            let t32 = ties32();
            eprintln!("ties64 {} ties32 {}", t.len(), t32.len());
        }
        _ => panic!("mode"),
    }
}
