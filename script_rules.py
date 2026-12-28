"""Turn Indian-script text into plain sounds with fixed rules, and compare two words.

Rules cannot invent a spelling, which a transliteration model can.
These Indian scripts share one Unicode layout, so one table covers them all.
"""
import difflib
import re

BLOCKS = (0x0900, 0x0980, 0x0A00, 0x0A80, 0x0B00, 0x0B80, 0x0C00, 0x0C80, 0x0D00)  # Devanagari, Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam
AE = lambda text: any(0x0900 <= ord(c) < 0x0980 or 0x0A00 <= ord(c) < 0x0A80 for c in text)  # Hindi and Punjabi: "ai" sounds as in "bank", and a last "a" is dropped

VOWELS = {0x05: "a", 0x06: "aa", 0x07: "i", 0x08: "ii", 0x09: "u", 0x0A: "uu", 0x0B: "ru",
          0x0E: "e", 0x0F: "ee", 0x10: "ai", 0x11: "o", 0x12: "o", 0x13: "oo", 0x14: "au"}
SIGNS = {0x3E: "aa", 0x3F: "i", 0x40: "ii", 0x41: "u", 0x42: "uu", 0x43: "ru", 0x45: "e",
         0x46: "e", 0x47: "ee", 0x48: "ai", 0x49: "o", 0x4A: "o", 0x4B: "oo", 0x4C: "au",
         0x57: "au"}  # the way Malayalam writes "au" today
CONSONANTS = {0x15: "k", 0x16: "kh", 0x17: "g", 0x18: "gh", 0x19: "n", 0x1A: "c", 0x1B: "ch",
              0x1C: "j", 0x1D: "jh", 0x1E: "n", 0x1F: "t", 0x20: "th", 0x21: "d", 0x22: "dh",
              0x23: "n", 0x24: "t", 0x25: "th", 0x26: "d", 0x27: "dh", 0x28: "n", 0x2A: "p",
              0x2B: "ph", 0x2C: "b", 0x2D: "bh", 0x2E: "m", 0x2F: "y", 0x30: "r", 0x31: "r",
              0x32: "l", 0x33: "l", 0x35: "v", 0x36: "sh", 0x37: "sh", 0x38: "s", 0x39: "h"}
VIRAMA, ANUSVARA = 0x4D, 0x02
# Letters only some scripts have: a second y and r, two Tamil letters, and the Malayalam letters that already have no vowel.
EXTRA = {0x5F: "y", 0x5C: "d", 0x5D: "dh", 0x29: "n", 0x34: "l"}
CHILLU = {0x7A: 0x23, 0x7B: 0x28, 0x7C: 0x30, 0x7D: 0x32, 0x7E: 0x33, 0x7F: 0x15}


def romanise(text):
    out, pending = [], False  # pending = a consonant still waiting for its vowel
    text = text.replace("\u0b83\u0baa", "\u0bab")  # Tamil writes f as two letters
    text = text.replace("\u0a70", "\u0a02").replace("\u0a71", "")  # Punjabi has a second n mark, and one that doubles the next letter
    for ch in text:
        base = next((b for b in BLOCKS if b <= ord(ch) < b + 0x80), None)
        off = ord(ch) - base if base is not None else None
        if off == 0x01:  # the moon dot, as in the Marathi word for bank
            off = ANUSVARA
        if off in SIGNS:
            out.append(SIGNS[off]); pending = False
        elif off == VIRAMA:
            pending = False
        elif ch in "\u200c\u200d" or off == 0x3C:  # joiners, and the dot below that turns j into z
            if off == 0x3C and out and out[-1] == "j":
                out[-1] = "z"
        else:
            if pending:
                out.append("a")
            pending = off in CONSONANTS or off in EXTRA
            if off in CONSONANTS or off in EXTRA:
                out.append(CONSONANTS.get(off) or EXTRA[off])
            elif base == 0x0D00 and off in CHILLU:
                out.append(CONSONANTS[CHILLU[off]])
            elif off in VOWELS:
                out.append(VOWELS[off])
            elif off == ANUSVARA:
                out.append("n")
            elif base is None:
                out.append(ch)
    if pending:
        out.append("a")
    return "".join(out)


def friendly(text):
    """The same sounds, spelled the way an English reader would say them."""
    say = {"ii": "ee", "uu": "oo", "ee": "ay", "oo": "oh", "ph": "f", "c": "ch"}
    s = romanise(text)
    if AE(text):
        s = s.replace("ai", "ae")
        s = re.sub(r"(?<=[aeiou])([^aeiou\s]+)a(?=\s|$)", r"\1", s)
    return re.sub(r"ii|uu|ee|oo|ph|ch|c", lambda m: say.get(m[0], m[0]), s).replace("gay", "gey")


def fold(text):
    """Ignore differences that are only spelling: vowel length, doubled letters, z for j, a final -u."""
    s = re.sub(r"[^a-z]", "", romanise(text).lower())
    if AE(text):
        s = re.sub(r"(?<=[^aeiou])a$", "", s)  # Hindi drops the last "a": बस is "bas"
    s = s.replace("ph", "f").replace("w", "v").replace("z", "j")
    s = re.sub(r"(.)\1+", r"\1", s)
    return re.sub(r"(?<=[^aeiou])u$", "", s)


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def frame(s):
    return re.sub(r"[aeiou]", "", s)


def heard(transcript, accepted):
    """True if the transcript is one of the accepted spellings of the sign.

    Short words must match exactly after folding. Five letters or more may differ by one vowel.
    """
    targets = {fold(a) for a in accepted}

    def ok(word):
        w = fold(word)
        return bool(w) and any(w == t or (len(t) >= 5 and distance(w, t) == 1 and frame(w) == frame(t))
                               for t in targets)

    parts = [p for p in re.split(r"[\s,.!?|\u0964]+", transcript) if fold(p)]
    return bool(parts) and (ok("".join(parts)) or all(ok(p) for p in parts))


def plain(sym):
    """What a symbol sounds like, without the differences that are only spelling."""
    out = ""
    for ch in sym:
        base = next((b for b in BLOCKS if b <= ord(ch) < b + 0x80), None)
        off = ord(ch) - base if base is not None else None
        if off == VIRAMA:
            out += "-"
        elif off == ANUSVARA:
            out += "n"
        else:
            out += CONSONANTS.get(off) or VOWELS.get(off) or ("+" + SIGNS[off] if off in SIGNS else "")
    return re.sub(r"([a-z])\1+", r"\1", out)


def slips(sign, said):
    """Which symbols of the sign were read as something else.

    Only a clear answer is given: one or two symbols, with at least one other read correctly. Otherwise nothing is blamed.
    """
    a, b = [plain(s) for s in sign], [plain(s) for s in said]
    wrong = set()
    for kind, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if kind in ("replace", "delete"):
            wrong |= set(range(i, j))
        elif kind == "insert":
            if any(x[:1].isalpha() for x in b[k:m]):
                return []  # a whole letter too many, as in "TV" for "tea". No symbol on the sign is to blame
            wrong.add(i - 1)  # a mark too many: the letter before it was read with something added
    return sorted(wrong) if b and len(wrong) <= 2 and len(wrong) < len(a) else []
