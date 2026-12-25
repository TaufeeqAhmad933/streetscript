"""Build lessons: which symbols a sign needs, what each one sounds like, and what to teach first.

Everything here is fixed rules, so the app never shows a spelling or a sound a model made up.
"""
import json
import random
import re
import unicodedata
from pathlib import Path
from script_rules import ANUSVARA, BLOCKS, CONSONANTS, SIGNS, VIRAMA, VOWELS, friendly

WORDS = json.loads((Path(__file__).parent / "words.json").read_text(encoding="utf-8"))
LANGS = {"te": "Telugu", "kn": "Kannada", "hi": "Hindi"}
BASE = {"hi": 0x0900, "te": 0x0C00, "kn": 0x0C80}
RA, NUKTA, ZWNJ = 0x30, 0x3C, "\u200c"
FIRST = ["tea", "auto", "bus"]

LIKE = {"k": "kite", "g": "go", "c": "chai", "j": "jam", "t": "tea", "d": "day", "n": "net", "p": "pen",
        "ph": "fan", "b": "bus", "m": "man", "y": "yes", "r": "run", "l": "lamp", "v": "van", "s": "sun",
        "h": "hat", "sh": "shop", "aa": "car", "a": "up", "i": "sit", "ii": "see", "u": "put", "uu": "moon",
        "e": "bed", "ee": "day", "ai": "bike", "o": "hotel", "oo": "go", "au": "cow"}
WRITE = {"c": "ch", "ph": "f", "ii": "ee", "uu": "oo", "ee": "ay", "oo": "oh"}


def offset(ch):
    base = next((b for b in BLOCKS if b <= ord(ch) < b + 0x80), None)
    return (ord(ch) - base, base) if base is not None else (None, None)


def split(sign):
    """Letters, vowel signs, joined letters and the silencing mark, in reading order."""
    out, i, n = [], 0, len(sign)
    off = lambda k: offset(sign[k])[0] if k < n else None
    while i < n:
        if sign[i] == ZWNJ:
            i += 1
            continue
        base = offset(sign[i])[1]
        if off(i) == RA and off(i + 1) == VIRAMA and off(i + 2) in CONSONANTS and base in (0x0900, 0x0C80):
            step = 3  # Hindi and Kannada move this r to the far side of the next letter
        elif off(i) == VIRAMA and off(i + 1) in CONSONANTS:
            step = 2
        else:
            step = 1
        if off(i + step) == NUKTA:
            step += 1
        out.append(sign[i:i + step])
        i += step
    return out


def readable(sign, lang):
    """True if fixed rules cover every character, so nothing has to be guessed."""
    known = set(CONSONANTS) | set(VOWELS) | set(SIGNS) | {VIRAMA, ANUSVARA, NUKTA}
    if not sign or not all(c == ZWNJ or (offset(c)[1] == BASE[lang] and offset(c)[0] in known) for c in sign):
        return False
    return offset(sign[0])[0] in CONSONANTS or offset(sign[0])[0] in VOWELS


def key(text):
    return "-".join(f"{ord(c):04x}" for c in text)


def describe(sym, before=None):
    """Marks cannot stand alone, so they are taught as a change to the letter before them."""
    core = [c for c in sym if offset(c)[0] != NUKTA]
    off, base = offset(core[-1])
    hindi = base == 0x0900
    d = {"id": sym, "show": sym, "speak": None, "note": ""}
    if len(core) == 3:
        s = CONSONANTS[off]
        w = WRITE.get(s, s)
        where = "becomes a small hook above it" if hindi else "becomes a small hook after it"
        d.update(speak=core[2], sound="r" + w, like=None,
                 note=f"{core[0]} and {core[2]} together. You see the {w} first, and the r {where}.")
    elif len(core) == 1 and off in CONSONANTS:
        s = CONSONANTS[off]
        w = WRITE.get(s, s)
        d.update(speak=sym, sound=w, like=LIKE.get(s))
        d["note"] = f"With nothing added, it says \u201c{w}a\u201d."
        if hindi:
            d["note"] = f"It says \u201c{w}a\u201d, or just \u201c{w}\u201d at the end of a word."
    elif off in VOWELS:
        s = VOWELS[off]
        d.update(speak=sym, sound=WRITE.get(s, s), like="ball" if off == 0x11 else LIKE.get(s),
                 note="This is how the vowel looks when no letter carries it.")
    else:
        was, now = before, before + sym
        d.update(speak=now, was=was, now=now, wasSays=friendly(was), nowSays=friendly(now), show="\u25cc" + sym)
        if off in SIGNS:
            s = SIGNS[off]
            w, like = WRITE.get(s, s), "ball" if off == 0x49 else LIKE.get(s)
            if hindi and s == "ai":
                w, like = "ae", "bank"
            d.update(sound=w, like=like, note=f"This mark changes the vowel to \u201c{w}\u201d" + (f", as in {like}." if like else "."))
        elif off == VIRAMA:
            d.update(speak=None, sound="silent", like=None, note="This mark removes the \u201ca\u201d, so only the first sound is left.")
        elif off == ANUSVARA:
            d.update(sound="n", like=None, note="This mark adds an \u201cn\u201d sound, as in bank.")
        else:
            s = CONSONANTS[off]
            w = WRITE.get(s, s)
            d.update(sound=w, like=LIKE.get(s), note=f"The first letter loses its \u201ca\u201d and joins the \u201c{w}\u201d."
                     if hindi else f"A small \u201c{w}\u201d is joined underneath.")
    return d


def describe_all(sign, into):
    letter, parts = None, split(sign)
    for s in parts:
        if s not in into:
            into[s] = describe(s, letter)
        last = [c for c in s if offset(c)[0] in CONSONANTS]
        if last:
            letter = s if len(s) <= 2 and offset(s[0])[0] in CONSONANTS else last[-1]
        elif offset(s[0])[0] in VOWELS:
            letter = s
    return parts


def order(lang):
    """Start with three easy signs, then always take the sign that needs the fewest new symbols."""
    left, known, out = {w["id"]: w for w in WORDS}, set(), []
    while left:
        wid = FIRST[len(out)] if len(out) < len(FIRST) else min(
            left, key=lambda i: (len(set(split(left[i][lang])) - known), len(left[i][lang])))
        w = left.pop(wid)
        out.append(w)
        known |= set(split(w[lang]))
    return out


def label(word):
    return word[0].upper() + word[1:]


def lesson(lang):
    rounds, symbols = [], {}
    for w in order(lang):
        parts = describe_all(w[lang], symbols)
        rng = random.Random(lang + w["id"])
        others = [x["id"] for x in WORDS if x["id"] != w["id"]]
        choices = [w["id"], w["wrong"], *rng.sample(sorted(others, key=lambda o: o[0] != w["id"][0])[:5], 2)]
        rng.shuffle(choices)
        rounds.append({"id": w["id"], "sign": w[lang], "paint": w["paint"], "answer": label(w["id"]),
                       "parts": parts, "choices": [label(c) for c in choices]})
    return {"lang": lang, "name": LANGS[lang], "rounds": rounds, "symbols": symbols}


def words_in(text, lang, most=8):
    """The words of one script in text read from a photo, without repeats."""
    lo = BASE[lang]
    text = unicodedata.normalize("NFC", re.sub(r"<[^>]+>", " ", text))
    found = re.findall(f"[{chr(lo)}-{chr(lo + 0x7F)}{ZWNJ}]+", text)
    out = []
    for w in (f.strip(ZWNJ) for f in found):
        if w not in out and readable(w, lang) and 2 <= len(split(w)) <= 12:
            out.append(w)
    return out[:most]


def sounds(lang):
    """Every clip the built-in lesson plays."""
    data = lesson(lang)
    return list(dict.fromkeys([s["speak"] for s in data["symbols"].values() if s["speak"]] +
                              [r["sign"] for r in data["rounds"]]))
