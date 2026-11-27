"""
Multi-script transliterator for the Chakma language (ISO 639-3: ccp).

Supports bidirectional / tri-script conversion between:
  1. Original Chakma Unicode script (Changma / Ajha Path, U+11100–U+1114F)
  2. Bangla script (widely used phonetically for Chakma online)
  3. Romanized / Latin script (informal "Banglish"-style Chakma)

Key linguistic rule of Chakma Unicode (U+11100–U+1114F):
  - Bare consonants carry an inherent long 'ā' vowel (Bangla 'া').
  - U+11127 (𑄧, VOWEL SIGN A) turns that inherent 'ā' into short 'o/ɔ' (Bangla inherent 'অ').
  - U+11134 (𑄴, MAAYYAA) silences the inherent vowel (coda/dead consonant).
  - U+11133 (𑄳, VIRAMA) forms a consonant conjunct (Bangla '্').
"""

from __future__ import annotations

import re
import unicodedata

# --- Unicode ranges ---
CHAKMA_START, CHAKMA_END = 0x11100, 0x1114F
BANGLA_START, BANGLA_END = 0x0980, 0x09FF

# --- Chakma -> Bangla mappings ---
CHAKMA_CONSONANTS_TO_BN = {
    "\U00011107": "ক",   # KAA
    "\U00011108": "খ",   # KHAA
    "\U00011109": "গ",   # GAA
    "\U0001110A": "ঘ",   # GHAA
    "\U0001110B": "ঙ",   # NGAA
    "\U0001110C": "চ",   # CAA
    "\U0001110D": "ছ",   # CHAA
    "\U0001110E": "জ",   # JAA
    "\U0001110F": "ঝ",   # JHAA
    "\U00011110": "ঞ",   # NYAA
    "\U00011111": "ট",   # TTAA
    "\U00011112": "ঠ",   # TTHAA
    "\U00011113": "ড",   # DDAA
    "\U00011114": "ঢ",   # DDHAA
    "\U00011115": "ণ",   # NNAA
    "\U00011116": "ত",   # TAA
    "\U00011117": "থ",   # THAA
    "\U00011118": "দ",   # DAA
    "\U00011119": "ধ",   # DHAA
    "\U0001111A": "ন",   # NAA
    "\U0001111B": "প",   # PAA
    "\U0001111C": "ফ",   # PHAA
    "\U0001111D": "ব",   # BAA
    "\U0001111E": "ভ",   # BHAA
    "\U0001111F": "ম",   # MAA
    "\U00011120": "য়",   # YYAA (y)
    "\U00011121": "য়",   # YAA
    "\U00011122": "র",   # RAA
    "\U00011123": "ল",   # LAA
    "\U00011124": "ওয়",  # WAA
    "\U00011125": "স",   # SAA
    "\U00011126": "হ",   # HAA
    "\U00011144": "ল",   # LHAA
    "\U00011147": "ভ",   # VAA
}

CHAKMA_CONSONANTS_TO_ROMAN = {
    "\U00011107": "k",
    "\U00011108": "kh",
    "\U00011109": "g",
    "\U0001110A": "gh",
    "\U0001110B": "ng",
    "\U0001110C": "c",
    "\U0001110D": "ch",
    "\U0001110E": "j",
    "\U0001110F": "jh",
    "\U00011110": "n",
    "\U00011111": "t",
    "\U00011112": "th",
    "\U00011113": "d",
    "\U00011114": "dh",
    "\U00011115": "n",
    "\U00011116": "t",
    "\U00011117": "th",
    "\U00011118": "d",
    "\U00011119": "dh",
    "\U0001111A": "n",
    "\U0001111B": "p",
    "\U0001111C": "ph",
    "\U0001111D": "b",
    "\U0001111E": "bh",
    "\U0001111F": "m",
    "\U00011120": "y",
    "\U00011121": "y",
    "\U00011122": "r",
    "\U00011123": "l",
    "\U00011124": "w",
    "\U00011125": "s",
    "\U00011126": "h",
    "\U00011144": "l",
    "\U00011147": "v",
}

# Vowel signs on consonants
CHAKMA_VOWEL_SIGNS_TO_BN = {
    "\U00011127": "",     # A-kar (short o / Bangla inherent অ)
    "\U00011128": "ি",    # I
    "\U00011129": "ী",    # II
    "\U0001112A": "ু",    # U
    "\U0001112B": "ূ",    # UU
    "\U0001112C": "ে",    # E
    "\U0001112D": "ৈ",    # AI
    "\U0001112E": "ো",    # O
    "\U0001112F": "ৌ",    # AU
    "\U00011130": "োই",   # OI
    "\U00011131": "ো",    # O MARK
    "\U00011132": "ু",    # AU MARK
    "\U00011145": "া",    # AA
    "\U00011146": "েই",   # EI
}

CHAKMA_VOWEL_SIGNS_TO_ROMAN = {
    "\U00011127": "o",
    "\U00011128": "i",
    "\U00011129": "i",
    "\U0001112A": "u",
    "\U0001112B": "u",
    "\U0001112C": "e",
    "\U0001112D": "oi",
    "\U0001112E": "o",
    "\U0001112F": "ou",
    "\U00011130": "oi",
    "\U00011131": "o",
    "\U00011132": "u",
    "\U00011145": "a",
    "\U00011146": "ei",
}

# Vowel carrier 𑄃 (U+11103) + vowel sign -> independent Bangla vowel / Roman vowel
CARRIER_VOWEL_TO_BN = {
    None: "আ",
    "\U00011127": "অ",
    "\U00011128": "ই",
    "\U00011129": "ঈ",
    "\U0001112A": "উ",
    "\U0001112B": "ঊ",
    "\U0001112C": "এ",
    "\U0001112D": "ঐ",
    "\U0001112E": "ও",
    "\U0001112F": "ঔ",
    "\U00011130": "ওই",
    "\U00011131": "ও",
    "\U00011132": "উ",
    "\U00011145": "আ",
    "\U00011146": "এই",
}

CARRIER_VOWEL_TO_ROMAN = {
    None: "a",
    "\U00011127": "o",
    "\U00011128": "i",
    "\U00011129": "i",
    "\U0001112A": "u",
    "\U0001112B": "u",
    "\U0001112C": "e",
    "\U0001112D": "oi",
    "\U0001112E": "o",
    "\U0001112F": "ou",
    "\U00011130": "oi",
    "\U00011131": "o",
    "\U00011132": "u",
    "\U00011145": "a",
    "\U00011146": "ei",
}

CHAKMA_INDEP_VOWELS_TO_BN = {
    "\U00011104": "ই",
    "\U00011105": "উ",
    "\U00011106": "এ",
}

CHAKMA_INDEP_VOWELS_TO_ROMAN = {
    "\U00011104": "i",
    "\U00011105": "u",
    "\U00011106": "e",
}

CHAKMA_SIGNS_TO_BN = {
    "\U00011100": "ঁ",   # CANDRABINDU
    "\U00011101": "ং",   # ANUSVARA
    "\U00011102": "ঃ",   # VISARGA
    "\U00011140": "।",   # SECTION MARK
    "\U00011141": "।",   # DANDA
    "\U00011142": "॥",   # DOUBLE DANDA
    "\U00011143": "?",   # QUESTION MARK
}

CHAKMA_SIGNS_TO_ROMAN = {
    "\U00011100": "n",
    "\U00011101": "ng",
    "\U00011102": "h",
    "\U00011140": ".",
    "\U00011141": ".",
    "\U00011142": ".",
    "\U00011143": "?",
}

CHAKMA_DIGITS_TO_BN = {chr(0x11136 + i): chr(0x09E6 + i) for i in range(10)}
CHAKMA_DIGITS_TO_ROMAN = {chr(0x11136 + i): str(i) for i in range(10)}

CHAKMA_VIRAMA = "\U00011133"
CHAKMA_MAAYYAA = "\U00011134"
CHAKMA_CARRIER = "\U00011103"


def detect_script(text: str) -> str:
    """Detect whether input is 'chakma', 'bangla', 'latin', or 'mixed'."""
    ck = bn = la = 0
    for ch in text:
        cp = ord(ch)
        if CHAKMA_START <= cp <= CHAKMA_END:
            ck += 1
        elif BANGLA_START <= cp <= BANGLA_END:
            bn += 1
        elif ("a" <= ch.lower() <= "z"):
            la += 1
    total = ck + bn + la
    if total == 0:
        return "latin"
    if ck >= bn and ck >= la and ck / total >= 0.6:
        return "chakma"
    if bn >= ck and bn >= la and bn / total >= 0.6:
        return "bangla"
    if la >= ck and la >= bn and la / total >= 0.6:
        return "latin"
    return "mixed"


def chakma_to_bangla(text: str) -> str:
    """Convert original Chakma Unicode text (U+11100–U+1114F) into readable Bangla script."""
    text = unicodedata.normalize("NFC", text).replace("\u200b", "")
    # Collapse double E-kar (𑄬𑄬) often typed in Chakma text into single E-kar
    text = text.replace("\U0001112C\U0001112C", "\U0001112C")
    out: list[str] = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]

        # Independent vowel carrier 𑄃
        if ch == CHAKMA_CARRIER:
            nxt = text[i + 1] if i + 1 < n else None
            if nxt in CARRIER_VOWEL_TO_BN:
                out.append(CARRIER_VOWEL_TO_BN[nxt])
                i += 2
                continue
            out.append(CARRIER_VOWEL_TO_BN[None])
            i += 1
            continue

        # Consonant
        if ch in CHAKMA_CONSONANTS_TO_BN:
            base = CHAKMA_CONSONANTS_TO_BN[ch]
            nxt = text[i + 1] if i + 1 < n else None

            if nxt == CHAKMA_VIRAMA:
                # True conjunct: emit base + hasanta (্)
                out.append(base + "্")
                i += 2
                continue
            if nxt == CHAKMA_MAAYYAA:
                # Maayyaa (dead consonant): if followed by a vowel sign (rare typo/encoding), consume it
                nxt2 = text[i + 2] if i + 2 < n else None
                if nxt2 in CHAKMA_VOWEL_SIGNS_TO_BN:
                    out.append(base + CHAKMA_VOWEL_SIGNS_TO_BN[nxt2])
                    i += 3
                    continue
                # In Bangla spelling of Chakma, dead consonants are written cleanly without trailing '্'
                out.append(base)
                i += 2
                continue
            if nxt in CHAKMA_VOWEL_SIGNS_TO_BN:
                out.append(base + CHAKMA_VOWEL_SIGNS_TO_BN[nxt])
                i += 2
                continue
            # Bare Chakma consonant carries inherent 'ā' ('া')
            out.append(base + "া")
            i += 1
            continue

        if ch in CHAKMA_INDEP_VOWELS_TO_BN:
            out.append(CHAKMA_INDEP_VOWELS_TO_BN[ch])
        elif ch in CHAKMA_SIGNS_TO_BN:
            out.append(CHAKMA_SIGNS_TO_BN[ch])
        elif ch in CHAKMA_DIGITS_TO_BN:
            out.append(CHAKMA_DIGITS_TO_BN[ch])
        elif ch in CHAKMA_VOWEL_SIGNS_TO_BN:
            out.append(CHAKMA_VOWEL_SIGNS_TO_BN[ch])
        elif ch in (CHAKMA_VIRAMA, CHAKMA_MAAYYAA):
            pass
        else:
            out.append(ch)
        i += 1

    return "".join(out)


def chakma_to_roman(text: str) -> str:
    """Convert original Chakma Unicode text into readable Romanized Chakma."""
    text = unicodedata.normalize("NFC", text).replace("\u200b", "")
    text = text.replace("\U0001112C\U0001112C", "\U0001112C")
    out: list[str] = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]

        if ch == CHAKMA_CARRIER:
            nxt = text[i + 1] if i + 1 < n else None
            if nxt in CARRIER_VOWEL_TO_ROMAN:
                out.append(CARRIER_VOWEL_TO_ROMAN[nxt])
                i += 2
                continue
            out.append(CARRIER_VOWEL_TO_ROMAN[None])
            i += 1
            continue

        if ch in CHAKMA_CONSONANTS_TO_ROMAN:
            base = CHAKMA_CONSONANTS_TO_ROMAN[ch]
            nxt = text[i + 1] if i + 1 < n else None

            if nxt == CHAKMA_VIRAMA:
                out.append(base)
                i += 2
                continue
            if nxt == CHAKMA_MAAYYAA:
                nxt2 = text[i + 2] if i + 2 < n else None
                if nxt2 in CHAKMA_VOWEL_SIGNS_TO_ROMAN:
                    out.append(base + CHAKMA_VOWEL_SIGNS_TO_ROMAN[nxt2])
                    i += 3
                    continue
                out.append(base)
                i += 2
                continue
            if nxt in CHAKMA_VOWEL_SIGNS_TO_ROMAN:
                out.append(base + CHAKMA_VOWEL_SIGNS_TO_ROMAN[nxt])
                i += 2
                continue
            # Bare consonant carries inherent 'a' (ā)
            out.append(base + "a")
            i += 1
            continue

        if ch in CHAKMA_INDEP_VOWELS_TO_ROMAN:
            out.append(CHAKMA_INDEP_VOWELS_TO_ROMAN[ch])
        elif ch in CHAKMA_SIGNS_TO_ROMAN:
            out.append(CHAKMA_SIGNS_TO_ROMAN[ch])
        elif ch in CHAKMA_DIGITS_TO_ROMAN:
            out.append(CHAKMA_DIGITS_TO_ROMAN[ch])
        elif ch in CHAKMA_VOWEL_SIGNS_TO_ROMAN:
            out.append(CHAKMA_VOWEL_SIGNS_TO_ROMAN[ch])
        elif ch == "।":
            out.append(".")
        elif ch in (CHAKMA_VIRAMA, CHAKMA_MAAYYAA):
            pass
        else:
            out.append(ch)
        i += 1

    res = "".join(out)
    res = re.sub(r"\s+([.,?!])", r"\1", res)
    return res


# --- Bangla -> Chakma & Bangla -> Roman ---
BN_CONSONANTS_TO_CHAKMA = {
    "ক": "\U00011107", "খ": "\U00011108", "গ": "\U00011109", "ঘ": "\U0001110A", "ঙ": "\U0001110B",
    "চ": "\U0001110C", "ছ": "\U0001110D", "জ": "\U0001110E", "ঝ": "\U0001110F", "ঞ": "\U00011110",
    "ট": "\U00011111", "ঠ": "\U00011112", "ড": "\U00011113", "ঢ": "\U00011114", "ণ": "\U00011115",
    "ত": "\U00011116", "থ": "\U00011117", "দ": "\U00011118", "ধ": "\U00011119", "ন": "\U0001111A",
    "প": "\U0001111B", "ফ": "\U0001111C", "ব": "\U0001111D", "ভ": "\U0001111E", "ম": "\U0001111F",
    "য": "\U00011120", "র": "\U00011122", "ল": "\U00011123", "শ": "\U00011125", "ষ": "\U00011125",
    "স": "\U00011125", "হ": "\U00011126", "ড়": "\U00011113", "ঢ়": "\U00011114", "য়": "\U00011121",
    "ৎ": "\U00011116\U00011134",
}

BN_CONSONANTS_TO_ROMAN = {
    "ক": "k", "খ": "kh", "গ": "g", "ঘ": "gh", "ঙ": "ng",
    "চ": "c", "ছ": "ch", "জ": "j", "ঝ": "jh", "ঞ": "n",
    "ট": "t", "ঠ": "th", "ড": "d", "ঢ": "dh", "ণ": "n",
    "ত": "t", "থ": "th", "দ": "d", "ধ": "dh", "ন": "n",
    "প": "p", "ফ": "ph", "ব": "b", "ভ": "bh", "ম": "m",
    "য": "j", "র": "r", "ল": "l", "শ": "s", "ষ": "s",
    "স": "s", "হ": "h", "ড়": "r", "ঢ়": "rh", "য়": "y", "ৎ": "t",
}

BN_VOWEL_SIGNS_TO_CHAKMA = {
    "া": "",            # Chakma bare consonant already has inherent 'ā'
    "ি": "\U00011128",
    "ী": "\U00011129",
    "ু": "\U0001112A",
    "ূ": "\U0001112B",
    "ে": "\U0001112C",
    "ৈ": "\U0001112D",
    "ো": "\U0001112E",
    "ৌ": "\U0001112F",
}

BN_VOWEL_SIGNS_TO_ROMAN = {
    "া": "a", "ি": "i", "ী": "i", "ু": "u", "ূ": "u",
    "ে": "e", "ৈ": "oi", "ো": "o", "ৌ": "ou", "ৃ": "ri",
}

BN_INDEP_VOWELS_TO_CHAKMA = {
    "অ": "\U00011103\U00011127",
    "আ": "\U00011103",
    "ই": "\U00011103\U00011128",
    "ঈ": "\U00011103\U00011129",
    "উ": "\U00011103\U0001112A",
    "ঊ": "\U00011103\U0001112B",
    "এ": "\U00011103\U0001112C",
    "ঐ": "\U00011103\U0001112D",
    "ও": "\U00011103\U0001112E",
    "ঔ": "\U00011103\U0001112F",
}

BN_INDEP_VOWELS_TO_ROMAN = {
    "অ": "o", "আ": "a", "ই": "i", "ঈ": "i", "উ": "u",
    "ঊ": "u", "এ": "e", "ঐ": "oi", "ও": "o", "ঔ": "ou",
}

BN_SIGNS_TO_CHAKMA = {
    "ঁ": "\U00011100", "ং": "\U00011101", "ঃ": "\U00011102",
    "।": "\U00011141", "॥": "\U00011142",
}
BN_DIGITS_TO_CHAKMA = {chr(0x09E6 + i): chr(0x11136 + i) for i in range(10)}
BN_DIGITS_TO_ROMAN = {chr(0x09E6 + i): str(i) for i in range(10)}


def bangla_to_chakma(text: str) -> str:
    """Convert Bangla-script Chakma text into original Chakma Unicode script."""
    text = unicodedata.normalize("NFC", text)
    out: list[str] = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]
        if ch in BN_CONSONANTS_TO_CHAKMA:
            ck = BN_CONSONANTS_TO_CHAKMA[ch]
            if ch == "ৎ":
                out.append(ck)
                i += 1
                continue
            nxt = text[i + 1] if i + 1 < n else None
            if nxt == "্":
                # Conjunct if followed by another Bangla consonant, else maayyaa
                nxt2 = text[i + 2] if i + 2 < n else None
                if nxt2 in BN_CONSONANTS_TO_CHAKMA:
                    out.append(ck + CHAKMA_VIRAMA)
                else:
                    out.append(ck + CHAKMA_MAAYYAA)
                i += 2
                continue
            if nxt in BN_VOWEL_SIGNS_TO_CHAKMA:
                out.append(ck + BN_VOWEL_SIGNS_TO_CHAKMA[nxt])
                i += 2
                continue
            # Word-final bare consonant in Bangla is usually dead (maayyaa), medial is short 'o' (𑄧)
            is_word_end = (nxt is None) or (not (BANGLA_START <= ord(nxt) <= BANGLA_END)) or (nxt in "।॥")
            if is_word_end:
                out.append(ck + CHAKMA_MAAYYAA)
            else:
                out.append(ck + "\U00011127")
            i += 1
            continue

        if ch in BN_INDEP_VOWELS_TO_CHAKMA:
            out.append(BN_INDEP_VOWELS_TO_CHAKMA[ch])
        elif ch in BN_SIGNS_TO_CHAKMA:
            out.append(BN_SIGNS_TO_CHAKMA[ch])
        elif ch in BN_DIGITS_TO_CHAKMA:
            out.append(BN_DIGITS_TO_CHAKMA[ch])
        else:
            out.append(ch)
        i += 1

    return "".join(out)


def bangla_to_roman(text: str) -> str:
    """Convert Bangla script text into readable Romanized Chakma."""
    text = unicodedata.normalize("NFC", text)
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in BN_CONSONANTS_TO_ROMAN:
            base = BN_CONSONANTS_TO_ROMAN[ch]
            nxt = text[i + 1] if i + 1 < n else None
            if nxt == "্":
                out.append(base)
                i += 2
                continue
            if nxt in BN_VOWEL_SIGNS_TO_ROMAN:
                out.append(base + BN_VOWEL_SIGNS_TO_ROMAN[nxt])
                i += 2
                continue
            is_word_end = (nxt is None) or (not (BANGLA_START <= ord(nxt) <= BANGLA_END)) or (nxt in "।॥")
            out.append(base if is_word_end else base + "o")
            i += 1
            continue
        if ch in BN_INDEP_VOWELS_TO_ROMAN:
            out.append(BN_INDEP_VOWELS_TO_ROMAN[ch])
        elif ch in BN_DIGITS_TO_ROMAN:
            out.append(BN_DIGITS_TO_ROMAN[ch])
        elif ch == "ং":
            out.append("ng")
        elif ch == "ঁ":
            out.append("n")
        elif ch == "।":
            out.append(".")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


# Simple phonetic Roman -> Bangla converter for informal Romanized Chakma
_ROMAN_CONSONANTS = [
    ("kh", "খ"), ("gh", "ঘ"), ("ng", "ঙ"), ("ch", "ছ"), ("jh", "ঝ"),
    ("th", "থ"), ("dh", "ধ"), ("ph", "ফ"), ("bh", "ভ"), ("sh", "স"),
    ("k", "ক"), ("g", "গ"), ("c", "চ"), ("j", "জ"), ("t", "ত"),
    ("d", "দ"), ("n", "ন"), ("p", "প"), ("f", "ফ"), ("b", "ব"),
    ("v", "ভ"), ("m", "ম"), ("y", "য়"), ("r", "র"), ("l", "ল"),
    ("w", "ওয়"), ("s", "স"), ("z", "জ"), ("h", "হ"),
]
_ROMAN_VOWELS_INDEP = [
    ("oi", "ঐ"), ("ou", "ঔ"), ("aa", "আ"), ("ee", "ঈ"), ("oo", "উ"),
    ("a", "আ"), ("i", "ই"), ("u", "উ"), ("e", "এ"), ("o", "অ"),
]
_ROMAN_VOWELS_SIGN = [
    ("oi", "ৈ"), ("ou", "ৌ"), ("aa", "া"), ("ee", "ী"), ("oo", "ু"),
    ("a", "া"), ("i", "ি"), ("u", "ু"), ("e", "ে"), ("o", ""),
]


def roman_to_bangla(text: str) -> str:
    """Best-effort phonetic conversion from informal Romanized Chakma to Bangla script."""
    s = text.lower()
    out: list[str] = []
    i = 0
    n = len(s)

    while i < n:
        ch = s[i]
        if not ("a" <= ch <= "z"):
            out.append("।" if ch == "." else ch)
            i += 1
            continue

        # Try consonant first
        matched_c = None
        for pat, bn in _ROMAN_CONSONANTS:
            if s.startswith(pat, i):
                matched_c = (pat, bn)
                break

        if matched_c:
            pat, bn = matched_c
            i += len(pat)
            # Check following vowel sign
            matched_v = None
            for vpat, vsign in _ROMAN_VOWELS_SIGN:
                if s.startswith(vpat, i):
                    matched_v = (vpat, vsign)
                    break
            if matched_v:
                out.append(bn + matched_v[1])
                i += len(matched_v[0])
            else:
                out.append(bn)
            continue

        # Independent vowel
        matched_iv = None
        for vpat, bn in _ROMAN_VOWELS_INDEP:
            if s.startswith(vpat, i):
                matched_iv = (vpat, bn)
                break
        if matched_iv:
            out.append(matched_iv[1])
            i += len(matched_iv[0])
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def to_all_scripts(text: str) -> dict[str, str]:
    """Convert any Chakma text (Chakma Unicode, Bangla, or Romanized) into all 3 scripts."""
    script = detect_script(text)
    if script == "chakma":
        return {
            "detected_script": "chakma",
            "chakma": text,
            "bangla": chakma_to_bangla(text),
            "roman": chakma_to_roman(text),
        }
    if script == "bangla":
        return {
            "detected_script": "bangla",
            "chakma": bangla_to_chakma(text),
            "bangla": text,
            "roman": bangla_to_roman(text),
        }
    # Latin / mixed
    bn = roman_to_bangla(text)
    return {
        "detected_script": script,
        "chakma": bangla_to_chakma(bn),
        "bangla": bn,
        "roman": text,
    }
