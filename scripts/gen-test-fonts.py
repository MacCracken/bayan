#!/usr/bin/env python3
"""Generate the TrueType test fonts bayan's PDF tests embed (1.11.2).

bayan_pdf_ttf_load reads a caller's TrueType (glyf) font and the writer embeds
a subset of it. The tests need fonts bayan owns: a system font cannot be
committed (size, licence) and fontTools is not a dependency. So this script
writes two small fonts from first principles, with nothing but the stdlib,
deterministically (no timestamps), and CI regenerates them and requires no
change.

  bayan-test-sans.ttf  unitsPerEm 2048. Printable ASCII (each glyph a box or a
                       bar whose width depends on the character), the symbols
                       a QA report holds (U+2713 check, U+2717 ballot x,
                       U+2192 arrow, U+2265 greater-equal, U+0394 Delta),
                       Cyrillic (U+041F U+0440 U+0438 U+0432 U+0435 U+0442
                       U+043C U+0415), U+2010 on the hyphen-minus glyph (one
                       glyph, two codepoints), two COMPOSITE glyphs whose components
                       no codepoint maps (U+00E9 e-acute = e + acute, U+0401
                       Io = Ie + dieresis), and one glyph past the BMP
                       (U+1F600), so the cmap needs format 12 beside format 4.
                       Hinting tables cvt / fpgm / prep (trivial, valid) so
                       the subsetter's verbatim copy is exercised. OS/2
                       fsType 0: installable.
  bayan-test-cjk.ttf   unitsPerEm 1000. Seven CJK and kana glyphs (U+65E5
                       U+672C U+8A9E U+306E U+30DA U+30FC U+30B8), full width,
                       and nothing else Latin: a run that mixes it with ASCII
                       has to fall back to another font. Its cmap is format 4
                       only, with one segment read through idRangeOffset /
                       glyphIdArray rather than idDelta.

Regenerate with:  python3 scripts/gen-test-fonts.py tests/fixtures/fonts
"""
import os
import struct
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def pad4(b):
    return b + b"\0" * ((4 - len(b) % 4) % 4)


def checksum(b):
    b = pad4(b)
    return sum(struct.unpack(">%dI" % (len(b) // 4), b)) & 0xFFFFFFFF


# --- glyph outlines ---------------------------------------------------------

def simple_glyph(contours):
    """contours: list of lists of (x, y) on-curve points. Coordinates as int16
    deltas, every flag 0x01 (on curve, no short vectors), no instructions."""
    pts = [p for c in contours for p in c]
    if not pts:
        return b""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    out = struct.pack(">hhhhh", len(contours), min(xs), min(ys), max(xs), max(ys))
    end = -1
    for c in contours:
        end += len(c)
        out += struct.pack(">H", end)
    out += struct.pack(">H", 0)                      # instructionLength
    out += bytes([1]) * len(pts)                     # flags: ON_CURVE
    px = 0
    for x in xs:
        out += struct.pack(">h", x - px)
        px = x
    py = 0
    for y in ys:
        out += struct.pack(">h", y - py)
        py = y
    return out


def composite_glyph(parts, bbox):
    """parts: list of (glyph index, dx, dy)."""
    out = struct.pack(">hhhhh", -1, *bbox)
    for i, (gi, dx, dy) in enumerate(parts):
        flags = 0x0001 | 0x0002                      # ARG_1_AND_2_ARE_WORDS | ARGS_ARE_XY_VALUES
        if i + 1 < len(parts):
            flags |= 0x0020                          # MORE_COMPONENTS
        out += struct.pack(">HHhh", flags, gi, dx, dy)
    return out


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ring(x0, y0, x1, y1, t):
    """A box with a box-shaped hole: the .notdef shape."""
    return [box(x0, y0, x1, y1), list(reversed(box(x0 + t, y0 + t, x1 - t, y1 - t)))]


# --- table builders ----------------------------------------------------------

def cmap_format4(pairs, via_array=()):
    """pairs: sorted (cp, gid) with cp <= 0xFFFF. Each run of consecutive codes
    with consecutive gids is an idDelta segment; a code in via_array gets a
    segment of its own read through idRangeOffset."""
    segs = []                                        # (start, end, [gids], use_array)
    for cp, g in pairs:
        arr = cp in via_array
        if segs and not arr and not segs[-1][3] and cp == segs[-1][1] + 1 and g == segs[-1][2][-1] + 1:
            segs[-1] = (segs[-1][0], cp, segs[-1][2] + [g], False)
        else:
            segs.append((cp, cp, [g], arr))
    segs.append((0xFFFF, 0xFFFF, [0], False))
    n = len(segs)
    ends = b"".join(struct.pack(">H", s[1]) for s in segs)
    starts = b"".join(struct.pack(">H", s[0]) for s in segs)
    deltas = b""
    ranges = b""
    glyph_array = b""
    for i, (s, e, gids, arr) in enumerate(segs):
        if arr:
            deltas += struct.pack(">h", 0)
            # idRangeOffset is measured from its own position in the array.
            off = (n - i) * 2 + len(glyph_array)
            ranges += struct.pack(">H", off)
            glyph_array += b"".join(struct.pack(">H", g) for g in gids)
        else:
            d = (gids[0] - s) & 0xFFFF if s != 0xFFFF else 1
            deltas += struct.pack(">H", d)
            ranges += struct.pack(">H", 0)
    seg2 = n * 2
    es = 0
    while 2 ** (es + 1) <= n:
        es += 1
    sr = 2 * 2 ** es
    body = (struct.pack(">HHHH", seg2, sr, es, seg2 - sr) + ends + b"\0\0" + starts
            + deltas + ranges + glyph_array)
    return struct.pack(">HHH", 4, 6 + len(body), 0) + body


def cmap_format12(pairs):
    groups = []
    for cp, g in pairs:
        if groups and cp == groups[-1][1] + 1 and g == groups[-1][2] + (cp - groups[-1][0]):
            groups[-1][1] = cp
        else:
            groups.append([cp, cp, g])
    body = b"".join(struct.pack(">III", *gr) for gr in groups)
    return struct.pack(">HHIII", 12, 0, 16 + len(body), 0, len(groups)) + body


def cmap_table(subtables):
    """subtables: list of (platform, encoding, bytes)."""
    head = struct.pack(">HH", 0, len(subtables))
    off = 4 + 8 * len(subtables)
    recs = b""
    data = b""
    for plat, enc, sub in subtables:
        recs += struct.pack(">HHI", plat, enc, off + len(data))
        data += sub
    return head + recs + data


def name_table(psname):
    u16 = psname.encode("utf-16-be")
    mac = psname.encode("latin-1")
    recs = [(1, 0, 0, 6, mac), (3, 1, 0x409, 6, u16)]
    strings = b""
    rec_bytes = b""
    for plat, enc, lang, nid, s in recs:
        rec_bytes += struct.pack(">HHHHHH", plat, enc, lang, nid, len(s), len(strings))
        strings += s
    return struct.pack(">HHH", 0, len(recs), 6 + 12 * len(recs)) + rec_bytes + strings


def os2_table(asc, desc, cap, avg):
    t = struct.pack(">HhHHH", 4, avg, 400, 5, 0)          # version, xAvgCharWidth, weight, width, fsType 0
    t += struct.pack(">hhhhhhhhhh", 0, 0, 0, 0, 0, 0, 0, 0, 50, 300)
    t += struct.pack(">h", 0)                                # sFamilyClass
    t += b"\0" * 10                                          # panose
    t += struct.pack(">IIII", 1, 0, 0, 0)                    # ulUnicodeRange
    t += b"BAYN"                                             # achVendID
    t += struct.pack(">HHH", 0x40, 0x20, 0xFFFF)             # fsSelection, first, last char
    t += struct.pack(">hhhHH", asc, desc, 0, asc, -desc)     # typo asc/desc/gap, win asc/desc
    t += struct.pack(">II", 1, 0)                            # ulCodePageRange
    t += struct.pack(">hhHHH", cap // 2, cap, 0, 32, 1)      # xHeight, capHeight, default, break, maxContext
    return t


def build_font(psname, upem, glyphs, cmap, hinting, asc, desc, cap):
    """glyphs: list of (bytes, advance). cmap: bytes of the cmap table."""
    loca = b""
    glyf = b""
    for data, _adv in glyphs:
        loca += struct.pack(">I", len(glyf))
        glyf += pad4(data)
    loca += struct.pack(">I", len(glyf))
    n = len(glyphs)
    hmtx = b"".join(struct.pack(">Hh", adv, 0) for _data, adv in glyphs)
    xs = []
    ys = []
    for data, _adv in glyphs:
        if len(data) >= 10:
            _nc, x0, y0, x1, y1 = struct.unpack(">hhhhh", data[:10])
            xs += [x0, x1]
            ys += [y0, y1]
    bbox = (min(xs), min(ys), max(xs), max(ys))
    head = struct.pack(">IIIIHH", 0x00010000, 0x00010000, 0, 0x5F0F3CF5, 0x000B, upem)
    head += b"\0" * 16                                       # created, modified: deterministic
    head += struct.pack(">hhhhHHhhh", *bbox, 0, 8, 2, 1, 0)  # macStyle, lowestRec, dir, locFmt 1, glyphFmt
    max_adv = max(adv for _d, adv in glyphs)
    hhea = struct.pack(">IhhhHhhhhhhhhhhhH", 0x00010000, asc, desc, 0, max_adv, 0, 0, max_adv, 1, 0, 0,
                       0, 0, 0, 0, 0, n)
    maxp = struct.pack(">IHHHHHHHHHHHHHH", 0x00010000, n, 64, 4, 64, 4, 2, 0, 0, 0, 0, 16, 8, 4, 1)
    post = struct.pack(">IIhhIIIII", 0x00030000, 0, -100, 50, 0, 0, 0, 0, 0)
    avg = sum(adv for _d, adv in glyphs) // n
    tables = {
        b"OS/2": os2_table(asc, desc, cap, avg),
        b"cmap": cmap,
        b"glyf": glyf,
        b"head": head,
        b"hhea": hhea,
        b"hmtx": hmtx,
        b"loca": loca,
        b"maxp": maxp,
        b"name": name_table(psname),
        b"post": post,
    }
    if hinting:
        tables[b"cvt "] = struct.pack(">hhhh", 0, asc, desc, cap)
        tables[b"fpgm"] = b"\xb0\x00\x21"                    # PUSHB[0] 0, POP
        tables[b"prep"] = b"\xb0\x00\x21"
    tags = sorted(tables)
    nt = len(tags)
    es = 0
    while 2 ** (es + 1) <= nt:
        es += 1
    sr = (2 ** es) * 16
    out = struct.pack(">IHHHH", 0x00010000, nt, sr, es, nt * 16 - sr)
    off = 12 + 16 * nt
    body = b""
    recs = b""
    for t in tags:
        d = tables[t]
        recs += struct.pack(">4sIII", t, checksum(d), off + len(body), len(d))
        body += pad4(d)
    font = bytearray(out + recs + body)
    adj = (0xB1B0AFBA - checksum(bytes(font))) & 0xFFFFFFFF
    hoff = off + body.index(pad4(head))
    font[hoff + 8:hoff + 12] = struct.pack(">I", adj)
    return bytes(font)


# --- the two fonts -----------------------------------------------------------

def sans():
    upem = 2048
    glyphs = [(simple_glyph(ring(100, 0, 1100, 1400, 120)), 1200)]      # 0 .notdef
    cmap = []

    def add(cp, data, adv):
        glyphs.append((data, adv))
        if cp is not None:
            cmap.append((cp, len(glyphs) - 1))
        return len(glyphs) - 1

    add(0x20, b"", 520)                                                  # space: no outline
    for cp in range(0x21, 0x7F):
        w = 600 + (cp * 37) % 700                                        # widths differ per char
        if chr(cp).islower():
            data = simple_glyph([box(80, 0, w - 80, 1000)])
        elif chr(cp).isupper() or chr(cp).isdigit():
            data = simple_glyph([box(80, 0, w - 80, 1400)])
        else:
            data = simple_glyph([box(w // 2 - 60, 0, w // 2 + 60, 1200)])
        add(cp, data, w)
    # U+2010 HYPHEN shares the hyphen-minus glyph: one glyph, two codepoints.
    cmap.append((0x2010, cmap[[c for c, _g in cmap].index(ord("-"))][1]))
    acute = add(None, simple_glyph([[(500, 1150), (700, 1450), (600, 1450), (420, 1150)]]), 0)
    dier = add(None, simple_glyph([box(380, 1550, 520, 1690), box(780, 1550, 920, 1690)]), 0)
    e = cmap[[c for c, _g in cmap].index(ord("e"))][1]
    add(0x00E9, composite_glyph([(e, 0, 0), (acute, 0, 0)], (80, 0, 1100, 1450)), glyphs[e][1])
    ie = add(0x0415, simple_glyph([box(100, 0, 260, 1400), box(100, 0, 1000, 160),
                                   box(100, 620, 900, 780), box(100, 1240, 1000, 1400)]), 1150)
    add(0x0401, composite_glyph([(ie, 0, 0), (dier, 0, 0)], (100, 0, 1000, 1690)), 1150)
    add(0x041F, simple_glyph([box(100, 0, 260, 1400), box(900, 0, 1060, 1400), box(100, 1240, 1060, 1400)]), 1200)
    for cp in (0x0440, 0x0438, 0x0432, 0x0435, 0x0442, 0x043C):
        w = 900 + (cp % 7) * 40
        add(cp, simple_glyph([box(90, 0, w - 90, 1000), box(90, 0, 200, 1000)]), w)
    add(0x0394, simple_glyph([[(100, 0), (1300, 0), (700, 1400)]]), 1400)                   # Delta
    add(0x2192, simple_glyph([[(100, 600), (1200, 600), (1200, 400), (1700, 700),
                               (1200, 1000), (1200, 800), (100, 800)]]), 1800)             # arrow
    add(0x2265, simple_glyph([box(150, 0, 1150, 120), [(150, 300), (1150, 700), (150, 1100)]]), 1300)
    add(0x2713, simple_glyph([[(100, 700), (300, 900), (600, 500), (1300, 1400),
                               (1500, 1200), (600, 100)]]), 1600)                           # check
    add(0x2717, simple_glyph([[(200, 100), (400, 100), (800, 600), (1200, 100), (1400, 100),
                               (950, 750), (1400, 1400), (1200, 1400), (800, 900), (400, 1400),
                               (200, 1400), (650, 750)]]), 1600)                            # ballot x
    add(0x1F600, simple_glyph(ring(100, 0, 1900, 1800, 200) + [box(600, 1100, 800, 1300),
                                                             box(1200, 1100, 1400, 1300)]), 2000)
    cmap.sort()
    bmp = [p for p in cmap if p[0] <= 0xFFFF]
    table = cmap_table([(3, 1, cmap_format4(bmp)), (3, 10, cmap_format12(cmap))])
    return build_font("BayanTestSans", upem, glyphs, table, True, 1800, -500, 1400)


def cjk():
    upem = 1000
    glyphs = [(simple_glyph(ring(50, -100, 950, 850, 60)), 1000), (b"", 500)]
    cps = [0x65E5, 0x672C, 0x8A9E, 0x306E, 0x30DA, 0x30FC, 0x30B8]
    cmap = [(0x20, 1)]
    for i, cp in enumerate(cps):
        k = i + 2
        glyphs.append((simple_glyph([box(80 + 10 * i, -80, 920 - 10 * i, 840),
                                     box(300, 200 + 20 * i, 700, 260 + 20 * i)]), 1000))
        cmap.append((cp, k))
    cmap.sort()
    # 0x8A9E's segment is read through idRangeOffset / glyphIdArray.
    table = cmap_table([(3, 1, cmap_format4(cmap, via_array={0x8A9E}))])
    return build_font("BayanTestCJK", upem, glyphs, table, False, 880, -120, 700)


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, data in (("bayan-test-sans.ttf", sans()), ("bayan-test-cjk.ttf", cjk())):
        with open(os.path.join(OUT, name), "wb") as f:
            f.write(data)
        print(f"{name}: {len(data)} bytes")


if __name__ == "__main__":
    main()
