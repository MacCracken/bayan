#!/usr/bin/env python3
"""Generate src/pdf.cyr's glyph-name table, `_PDF_AGL_0` and `_PDF_AGL_1` (1.11.3).

A PDF font's /Differences array spells characters by glyph name, and the names are
a convention with a history (`germandbls` is U+00DF), so the reader needs the
table. NAMES below is the checked-in list: the Latin repertoire of the Adobe Glyph
List (https://github.com/adobe-type-tools/agl-aglfn, glyphlist.txt), as
`name=HHHH`. Python ships no copy of the AGL to derive it from. Through 1.11.2 the
module held 300 of these 400 names: `eogonek`, `ecaron`, `gbreve`, `ohungarumlaut`
and 96 more were missing, so Polish, Czech, Turkish and Hungarian text came out as
other letters.

What the script does check: every name that is a base letter and an accent
(`Eogonek`) must name the character Unicode calls by that letter and accent
(LATIN CAPITAL LETTER E WITH OGONEK), and every letter Unicode has in Latin-1 and
Latin Extended-A must have a name here.

The records are `name=HHHH `, sorted by name in ASCII order for the reader's binary
search (_pdfu_agl), split at the middle into two string literals.

    python3 scripts/gen-pdf-glyphs.py out.cyr              write the table's lines
    python3 scripts/gen-pdf-glyphs.py --check src/pdf.cyr  exit 1 unless the module holds them
"""
import sys
import unicodedata

NAMES = """
A=0041 a=0061 Aacute=00C1 aacute=00E1 Abreve=0102 abreve=0103 Acircumflex=00C2 acircumflex=00E2
acute=00B4 Adieresis=00C4 adieresis=00E4 AE=00C6 ae=00E6 Agrave=00C0 agrave=00E0 Amacron=0100
amacron=0101 ampersand=0026 Aogonek=0104 aogonek=0105 apple=F8FF approxequal=2248 Aring=00C5
aring=00E5 asciicircum=005E asciitilde=007E asterisk=002A at=0040 Atilde=00C3 atilde=00E3 B=0042
b=0062 backslash=005C bar=007C braceleft=007B braceright=007D bracketleft=005B bracketright=005D
breve=02D8 brokenbar=00A6 bullet=2022 C=0043 c=0063 Cacute=0106 cacute=0107 caron=02C7 Ccaron=010C
ccaron=010D Ccedilla=00C7 ccedilla=00E7 Ccircumflex=0108 ccircumflex=0109 Cdot=010A cdot=010B
Cdotaccent=010A cdotaccent=010B cedilla=00B8 cent=00A2 circumflex=02C6 colon=003A comma=002C
copyright=00A9 currency=00A4 D=0044 d=0064 dagger=2020 daggerdbl=2021 Dcaron=010E dcaron=010F
Dcroat=0110 dcroat=0111 degree=00B0 Delta=2206 dieresis=00A8 divide=00F7 dmacron=0111 dollar=0024
dotaccent=02D9 dotlessi=0131 Dslash=0110 E=0045 e=0065 Eacute=00C9 eacute=00E9 Ebreve=0114
ebreve=0115 Ecaron=011A ecaron=011B Ecircumflex=00CA ecircumflex=00EA Edieresis=00CB edieresis=00EB
Edot=0116 edot=0117 Edotaccent=0116 edotaccent=0117 Egrave=00C8 egrave=00E8 eight=0038 ellipsis=2026
Emacron=0112 emacron=0113 emdash=2014 endash=2013 Eng=014A eng=014B Eogonek=0118 eogonek=0119
equal=003D Eth=00D0 eth=00F0 Euro=20AC exclam=0021 exclamdown=00A1 F=0046 f=0066 ff=FB00 ffi=FB03
ffl=FB04 fi=FB01 five=0035 fl=FB02 florin=0192 four=0034 fraction=2044 G=0047 g=0067 Gbreve=011E
gbreve=011F Gcedilla=0122 gcedilla=0123 Gcircumflex=011C gcircumflex=011D Gcommaaccent=0122
gcommaaccent=0123 Gdot=0120 gdot=0121 Gdotaccent=0120 gdotaccent=0121 germandbls=00DF grave=0060
greater=003E greaterequal=2265 guillemotleft=00AB guillemotright=00BB guilsinglleft=2039
guilsinglright=203A H=0048 h=0068 Hbar=0126 hbar=0127 Hcircumflex=0124 hcircumflex=0125
hungarumlaut=02DD hyphen=002D I=0049 i=0069 Iacute=00CD iacute=00ED Ibreve=012C ibreve=012D
Icircumflex=00CE icircumflex=00EE Idieresis=00CF idieresis=00EF Idot=0130 Idotaccent=0130
Igrave=00CC igrave=00EC IJ=0132 ij=0133 Imacron=012A imacron=012B infinity=221E integral=222B
Iogonek=012E iogonek=012F Itilde=0128 itilde=0129 J=004A j=006A Jcircumflex=0134 jcircumflex=0135
K=004B k=006B Kcedilla=0136 kcedilla=0137 Kcommaaccent=0136 kcommaaccent=0137 kgreenlandic=0138
L=004C l=006C Lacute=0139 lacute=013A Lcaron=013D lcaron=013E Lcedilla=013B lcedilla=013C
Lcommaaccent=013B lcommaaccent=013C Ldot=013F ldot=0140 Ldotaccent=013F ldotaccent=0140 less=003C
lessequal=2264 logicalnot=00AC longs=017F lozenge=25CA Lslash=0141 lslash=0142 M=004D m=006D
macron=00AF minus=2212 mu=00B5 multiply=00D7 N=004E n=006E Nacute=0143 nacute=0144 napostrophe=0149
nbspace=00A0 Ncaron=0147 ncaron=0148 Ncedilla=0145 ncedilla=0146 Ncommaaccent=0145 ncommaaccent=0146
nine=0039 notequal=2260 Ntilde=00D1 ntilde=00F1 numbersign=0023 O=004F o=006F Oacute=00D3
oacute=00F3 Obreve=014E obreve=014F Ocircumflex=00D4 ocircumflex=00F4 Odblacute=0150 odblacute=0151
Odieresis=00D6 odieresis=00F6 OE=0152 oe=0153 ogonek=02DB Ograve=00D2 ograve=00F2 Ohungarumlaut=0150
ohungarumlaut=0151 Omacron=014C omacron=014D Omega=2126 one=0031 onehalf=00BD onequarter=00BC
onesuperior=00B9 ordfeminine=00AA ordmasculine=00BA Oslash=00D8 oslash=00F8 Otilde=00D5 otilde=00F5
P=0050 p=0070 paragraph=00B6 parenleft=0028 parenright=0029 partialdiff=2202 percent=0025
period=002E periodcentered=00B7 perthousand=2030 pi=03C0 plus=002B plusminus=00B1 product=220F
Q=0051 q=0071 question=003F questiondown=00BF quotedbl=0022 quotedblbase=201E quotedblleft=201C
quotedblright=201D quoteleft=2018 quoteright=2019 quoterightn=0149 quotesinglbase=201A
quotesingle=0027 R=0052 r=0072 Racute=0154 racute=0155 radical=221A Rcaron=0158 rcaron=0159
Rcedilla=0156 rcedilla=0157 Rcommaaccent=0156 rcommaaccent=0157 registered=00AE ring=02DA S=0053
s=0073 Sacute=015A sacute=015B Scaron=0160 scaron=0161 Scedilla=015E scedilla=015F Scircumflex=015C
scircumflex=015D Scommaaccent=0218 scommaaccent=0219 section=00A7 semicolon=003B seven=0037
sfthyphen=00AD six=0036 slash=002F slong=017F space=0020 sterling=00A3 summation=2211 T=0054 t=0074
Tbar=0166 tbar=0167 Tcaron=0164 tcaron=0165 Tcedilla=0162 tcedilla=0163 Tcommaaccent=0162
tcommaaccent=0163 Thorn=00DE thorn=00FE three=0033 threequarters=00BE threesuperior=00B3 tilde=02DC
trademark=2122 two=0032 twosuperior=00B2 U=0055 u=0075 Uacute=00DA uacute=00FA Ubreve=016C
ubreve=016D Ucircumflex=00DB ucircumflex=00FB Udblacute=0170 udblacute=0171 Udieresis=00DC
udieresis=00FC Ugrave=00D9 ugrave=00F9 Uhungarumlaut=0170 uhungarumlaut=0171 Umacron=016A
umacron=016B underscore=005F Uogonek=0172 uogonek=0173 Uring=016E uring=016F Utilde=0168 utilde=0169
V=0056 v=0076 W=0057 w=0077 Wcircumflex=0174 wcircumflex=0175 X=0058 x=0078 Y=0059 y=0079
Yacute=00DD yacute=00FD Ycircumflex=0176 ycircumflex=0177 Ydieresis=0178 ydieresis=00FF yen=00A5
Z=005A z=007A Zacute=0179 zacute=017A Zcaron=017D zcaron=017E Zdot=017B zdot=017C Zdotaccent=017B
zdotaccent=017C zero=0030
"""

# AGL accent suffix -> the words Unicode uses after "WITH".
ACCENTS = {
    "acute": ["ACUTE"], "grave": ["GRAVE"], "circumflex": ["CIRCUMFLEX"],
    "dieresis": ["DIAERESIS"], "tilde": ["TILDE"], "ring": ["RING ABOVE"],
    "caron": ["CARON"], "breve": ["BREVE"], "macron": ["MACRON"], "ogonek": ["OGONEK"],
    "cedilla": ["CEDILLA"], "commaaccent": ["CEDILLA", "COMMA BELOW"],
    "hungarumlaut": ["DOUBLE ACUTE"], "dblacute": ["DOUBLE ACUTE"],
    "dotaccent": ["DOT ABOVE", "MIDDLE DOT"], "dot": ["DOT ABOVE", "MIDDLE DOT"],
    "croat": ["STROKE"], "slash": ["STROKE"], "bar": ["STROKE"],
}


def table():
    names = {}
    for rec in NAMES.split():
        name, hx = rec.split("=")
        assert name not in names, f"{name} is listed twice"
        assert name.isascii() and name.isalnum() and len(hx) == 4, rec
        names[name] = int(hx, 16)
    for name, cp in names.items():
        for acc, words in ACCENTS.items():
            base = name[:-len(acc)]
            if not name.endswith(acc) or len(base) != 1:
                continue
            case = "CAPITAL" if base.isupper() else "SMALL"
            want = [f"LATIN {case} LETTER {base.upper()} WITH {w}" for w in words]
            if name == "dmacron":       # AGL's second name for dcroat
                want = ["LATIN SMALL LETTER D WITH STROKE"]
            assert unicodedata.name(chr(cp)) in want, (name, hex(cp), unicodedata.name(chr(cp)))
    have = set(names.values())
    for cp in range(0xC0, 0x180):
        assert cp in have, f"U+{cp:04X} {unicodedata.name(chr(cp))} has no name here"
    return sorted(names.items())


def lines():
    recs = [f"{n}={cp:04X} " for n, cp in table()]
    half = len(recs) // 2
    out = []
    for i, part in enumerate(("".join(recs[:half]), "".join(recs[half:]))):
        assert len(part) < 4096
        out.append(f"const _PDF_AGL_N{i} = {len(part)};")
        out.append(f'var _PDF_AGL_{i} = "{part}";  #skip-lint: generated data table, one literal, not wrappable')
    return out


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--check":
        with open(sys.argv[2], encoding="utf-8") as fh:
            held = [ln.rstrip("\n") for ln in fh if ln.startswith(("const _PDF_AGL_", "var _PDF_AGL_"))]
        if held != lines():
            print(f"{sys.argv[2]}: the _PDF_AGL_ lines are not scripts/gen-pdf-glyphs.py's", file=sys.stderr)
            return 1
        print(f"{sys.argv[2]}: {len(table())} glyph names, as generated")
        return 0
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines()) + "\n")
    print(f"wrote {sys.argv[1]} ({len(table())} names)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
