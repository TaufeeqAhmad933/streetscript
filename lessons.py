"""Build lessons: which symbols a sign needs, what each one sounds like, and what to teach first.

Everything here is fixed rules, so the app never shows a spelling or a sound a model made up.
"""
import json
import random
import re
import unicodedata
from pathlib import Path
from script_rules import ANUSVARA, BLOCKS, CHILLU, CONSONANTS, SIGNS, VIRAMA, VOWELS, friendly

WORDS = json.loads((Path(__file__).parent / "words.json").read_text(encoding="utf-8"))
UNSEEN = json.loads((Path(__file__).parent / "unseen.json").read_text(encoding="utf-8"))  # never taught, only used to check that the learner can really read
UI = json.loads((Path(__file__).parent / "static" / "ui.json").read_text(encoding="utf-8"))  # every line the app shows, in English
LANGS = {"te": "Telugu", "kn": "Kannada", "hi": "Hindi"}
BASE = {"hi": 0x0900, "mr": 0x0900, "bn": 0x0980, "gu": 0x0A80, "or": 0x0B00, "pa": 0x0A00, "ta": 0x0B80, "te": 0x0C00, "kn": 0x0C80, "ml": 0x0D00}
RA, NUKTA, ZWNJ = 0x30, 0x3C, "\u200c"
FIRST = ["tea", "auto", "bus"]

LIKE = {"k": "kite", "g": "go", "c": "chai", "j": "jam", "t": "tea", "d": "day", "n": "net", "p": "pen",
        "ph": "fan", "b": "bus", "m": "man", "y": "yes", "r": "run", "l": "lamp", "v": "van", "s": "sun",
        "h": "hat", "sh": "shop", "aa": "car", "a": "up", "i": "sit", "ii": "see", "u": "put", "uu": "moon",
        "e": "bed", "ee": "day", "ai": "bike", "o": "hotel", "oo": "go", "au": "cow", "z": "zoo"}
SOFT = {0x24: "tea, but softer", 0x26: "day, but softer"}  # said with the tongue on the teeth, unlike the t and d of English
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


# Scripts a learner may already read. Each one is a way in: every new symbol is tied to a letter from here.
KNOWN = {"en": "English", **LANGS, "mr": "Marathi", "gu": "Gujarati", "bn": "Bengali", "ml": "Malayalam", "or": "Odia", "ta": "Tamil", "pa": "Punjabi"}
LONG = {0x0E: 0x0F, 0x12: 0x13, 0x46: 0x47, 0x4A: 0x4B}  # short e and o, which only the southern scripts write
BALL = {0x11: 0x06, 0x49: 0x3E, 0x0D: 0x0E, 0x45: 0x46}  # the vowels of "ball" and "lab", which only three scripts write
STAND_IN = {0x35: 0x2C, 0x33: 0x32, 0x31: 0x30, 0x34: 0x33, 0x37: 0x36, 0x0B: 0x30,  # a neighbour for a letter that a script does not have
            0x16: 0x15, 0x17: 0x15, 0x18: 0x17, 0x1B: 0x1A, 0x1D: 0x1C, 0x20: 0x1F, 0x21: 0x1F, 0x22: 0x21,  # Tamil writes g with k, d with t and b with p
            0x25: 0x24, 0x26: 0x24, 0x27: 0x26, 0x2C: 0x2A, 0x2D: 0x2C}
TAMIL_N = {0x15: 0x19, 0x16: 0x19, 0x17: 0x19, 0x1A: 0x1E, 0x1C: 0x1E, 0x1F: 0x23, 0x21: 0x23, 0x24: 0x28, 0x26: 0x28, 0x2A: 0x2E, 0x2C: 0x2E}  # its n changes with the next letter
SPELLS_LESS = {"ta", "pa"}  # Tamil writes b and p alike, and Punjabi leaves out the silent mark, so their spelling does not give the whole sound
PLAIN = {0x01: ANUSVARA, 0x57: 0x4C, 0x5F: 0x2F, 0x5C: 0x21, 0x5D: 0x22}
DROPS_LAST_A = ("hi", "mr", "gu", "bn", "pa")


def has(script, off):
    return bool(unicodedata.name(chr(BASE[script] + off), ""))


def bridge(text, known):
    """The same sounds in another script. A Hindi reader gets ट for the Telugu ట."""
    out = []
    text = unicodedata.normalize("NFC", text)
    for i, c in enumerate(text):
        off, base = offset(c)
        if off is None or off == NUKTA:
            continue
        extra = []
        if base == BASE["ml"] and off in CHILLU:
            off, extra = CHILLU[off], [VIRAMA]
        elif base == BASE["bn"] and off == 0x4E:
            off, extra = 0x24, [VIRAMA]
        off = PLAIN.get(off, off)
        if known not in ("hi", "mr", "gu"):
            off = BALL.get(off, off)
        if known not in ("te", "kn", "ml", "ta"):
            off = LONG.get(off, off)
        if known == "ml" and off == 0x4C:
            off = 0x57
        if known == "ta":
            if off == ANUSVARA:
                off, extra = TAMIL_N.get(offset(text[i + 1])[0] if i + 1 < len(text) else None, 0x29), [VIRAMA]
            elif off == 0x2B:
                off, extra = 0x03, [0x2A]  # Tamil writes f as two letters
            elif off == 0x36:
                off = 0x37
            elif i and off == 0x28 and [offset(x)[0] for x in text[i + 1:i + 3]] not in ([VIRAMA, 0x24], [VIRAMA, 0x26]):
                off = 0x29  # n has a second letter inside a word
            elif 0 < i < len(text) - 1 and off in (0x15, 0x1A, 0x1F, 0x24, 0x2A) and VIRAMA not in (offset(text[i - 1])[0], offset(text[i + 1])[0]):
                out += [chr(BASE["ta"] + off), chr(BASE["ta"] + VIRAMA)]  # one alone would be read as d or b here, so it is doubled
        if off == 0x43 and not has(known, off):
            out += [chr(BASE[known] + VIRAMA), chr(BASE[known] + RA)]
            off = 0x41
        while not has(known, off) and off in STAND_IN:
            off = STAND_IN[off]
        if off == 0x2F and (known == "or" or known == "bn" and out[-1:] != [chr(BASE["bn"] + VIRAMA)]):
            off = 0x5F  # Bengali and Odia keep a separate letter for the y sound
        out += [chr(BASE[known] + o) for o in (off, *extra)]
    out = "".join(out)
    return re.sub("(?<=[\u0a15-\u0a39\u0a3f\u0a41\u0a42])\u0a02", "\u0a70", out) if known == "pa" else out  # Punjabi has two marks for n


def bridge_word(sign, known):
    word = bridge(sign, known)
    if known not in DROPS_LAST_A and offset(sign[-1:] or " ")[1] == BASE["hi"] and offset(word[-1])[0] in {*CONSONANTS, 0x29}:
        word += chr(BASE[known] + VIRAMA)  # Hindi ends without an "a" and does not write that
    if known == "ta" and offset(sign[-1:] or " ") in ((ANUSVARA, BASE["te"]), (ANUSVARA, BASE["kn"])):
        word = word[:-2] + "\u0bae\u0bcd"  # at the end of a word this mark is an m
    if known == "pa":  # only h, r and v are joined below a letter
        word = re.sub("\u0a4d(?=[\u0a15-\u0a2f\u0a32-\u0a33\u0a36\u0a38])", "", word)
    if len(word) > 1 and offset(word[-1])[0] == VIRAMA:
        if known in DROPS_LAST_A:
            return word[:-1]
        if known == "ml":
            chillu = next((k for k, v in CHILLU.items() if v == offset(word[-2])[0] and v != 0x15), None)
            return word[:-2] + chr(BASE["ml"] + chillu) if chillu else word
    return word


def write_in(word, lang, known):
    """A word from the learner's own language, written in the script being learned."""
    word = unicodedata.normalize("NFC", word)
    if known in DROPS_LAST_A and (offset(word[-1])[0] in CONSONANTS or offset(word[-1])[0] in (0x5F, 0x5C, 0x5D)):
        word += chr(BASE[known] + VIRAMA)  # बस is said "bas", so other scripts need the silent mark
    return bridge_word(word, lang)


def same_sound(sym, known):
    """False when the two scripts only come close, such as the o of coffee in Hindi and the aa of Telugu."""
    for c in unicodedata.normalize("NFC", sym):
        off, base = offset(c)
        if off is None or off == NUKTA:
            continue
        if off in (0x36, 0x37) or known == "ta" and off in (0x2B, ANUSVARA):
            continue
        twin = bridge(c, known)
        if len(twin) != 1:  # Tamil and Punjabi need more than one letter to write ృ
            return False
        if PLAIN.get(o := offset(twin)[0], o) != off:
            return False
        if off in (0x10, 0x48) and (base == BASE["hi"]) != (known in ("hi", "pa")):  # ai is "ae" in Hindi and Punjabi
            return False
    return True


def example(sym, known):
    """A word the learner knows that has the vowel their own script cannot write exactly."""
    off, base = offset(sym[-1])
    wid = {0x0E: "metro", 0x46: "metro", 0x12: "mobile", 0x4A: "mobile", 0x11: "doctor", 0x49: "doctor",
           0x10: "mobile", 0x48: "mobile"}.get(off)
    if off in (0x10, 0x48) and base == BASE["hi"]:
        wid = "bank"
    return next((w[known] for w in WORDS if w["id"] == wid), None)


def link(d, sym, known):
    """Tie a new symbol to one the learner can already read. Every symbol must have this link."""
    d["from"] = known
    if known == "en":
        d["known"], d["knownNow"] = d["sound"], d["sound"]
        d["knownSays"] = f"as in {d['like']}" if d["like"] else ""
        if d.get("now") and d["sound"] != "silent":  # the card shows टो, so its twin is "toh" and not only the "oh" of the mark
            d["knownNow"], d["knownSays"] = d["nowSays"], f"{d['sound']}, {d['knownSays']}".rstrip(", ")
        return d
    now = bridge(d.get("now") or sym, known)
    mark = bool(d.get("now"))
    lang = next(k for k in LANGS if BASE[k] == offset(sym[0])[1])
    d["closest"] = not same_sound(sym, known)
    d["known"] = ("\u25cc" if mark else "") + bridge(sym, known)
    d["knownNow"], d["knownSays"] = now, d.get("nowSays") or friendly(sym)
    if d["closest"]:
        says, word = friendly(now), example(sym, known)
        d["knownSays"] = says.replace("ae", "ai") if known == "mr" else says
        tip = ("tip_closest", {"now": now, "from": known, "word": word}) if word else ("tip_near", {"now": now, "from": known})
    elif mark:
        tip = ("tip_mark", {"a": bridge(d["was"], known), "b": now, "c": d["was"], "d": d["now"]})
    elif known in ("bn", "or") and len(sym) == 1 and offset(sym)[0] in CONSONANTS:
        d["knownSays"] = friendly(sym)[:-1] + "o"  # these two carry an "o" where the others carry an "a"
        tip = ("tip_vowel", {"lang": lang, "now": now, "from": known, "a": chr(BASE[known] + 0x05), "b": chr(BASE[known] + 0x06)})
    else:
        tip = ("tip_letter", {"lang": lang, "now": now, "from": known})
    d["tip"] = tip  # put into words by the app, in the language the learner reads
    d["note"] = re.sub(r"\{(\w+)\}", lambda m: KNOWN.get(tip[1][m[1]], tip[1][m[1]]), UI[tip[0]])
    return d


def readable(sign, lang):
    """True if fixed rules cover every character, so nothing has to be guessed."""
    ya = {0x5F} if lang in ("bn", "or") else {0x03, 0x29} if lang == "ta" else {0x70} if lang == "pa" else set()
    known = set(CONSONANTS) | set(VOWELS) | set(SIGNS) | {VIRAMA, ANUSVARA, NUKTA} | ya
    if not sign or not all(c == ZWNJ or (offset(c)[1] == BASE[lang] and offset(c)[0] in known) for c in sign):
        return False
    return offset(sign[0])[0] in {*CONSONANTS, *VOWELS, *ya}


def key(text):
    return "-".join(f"{ord(c):04x}" for c in text)


def describe(sym, before=None):
    """Marks cannot stand alone, so they are taught as a change to the letter before them."""
    core = [c for c in sym if offset(c)[0] != NUKTA]
    off, base = offset(core[-1])
    hindi = base == 0x0900
    letters = {**CONSONANTS, 0x1C: "z"} if off == 0x1C and core[-1] != sym[-1] else CONSONANTS  # with its dot below, j is z
    d = {"id": sym, "show": sym, "speak": None, "note": ""}
    if len(core) == 3:
        s = CONSONANTS[off]
        w = WRITE.get(s, s)
        where = "becomes a small hook above it" if hindi else "becomes a small hook after it"
        d.update(speak=core[2], sound="r" + w, like=None,
                 note=f"{core[0]} and {core[2]} together. You see the {w} first, and the r {where}.")
    elif len(core) == 1 and off in CONSONANTS:
        s = letters[off]
        w = WRITE.get(s, s)
        d.update(speak=sym, sound=w, like=SOFT.get(off) or LIKE.get(s))
        d["note"] = f"With nothing added, it says \u201c{w}a\u201d."
        if hindi:
            d["note"] = f"It says \u201c{w}a\u201d, or just \u201c{w}\u201d at the end of a word."
        if off in SOFT:
            d["note"] = f"Touch your teeth with your tongue to say this {w}. " + d["note"]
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
            s = letters[off]
            w = WRITE.get(s, s)
            d.update(sound=w, like=SOFT.get(off) or LIKE.get(s), note=f"The first letter loses its \u201ca\u201d and joins the \u201c{w}\u201d."
                     if hindi else f"A small \u201c{w}\u201d is joined underneath.")
    return d


def describe_all(sign, into, known="en"):
    letter, parts = None, split(sign)
    for s in parts:
        if s not in into:
            into[s] = link(describe(s, letter), s, known)
        letter = letter + s if letter and unicodedata.category(s[0]).startswith("M") else s  # with all its marks so far, as on the sign
    return parts


def units(sign, known="en"):
    """The sign the way a reader sees it: every letter together with its marks. గేట్ is గే and ట్, not four loose symbols."""
    out = []
    for i, p in enumerate(split(sign)):
        if out and unicodedata.category(p[0]).startswith("M"):
            out[-1]["show"] += p; out[-1]["at"].append(i)
        else:
            out.append({"show": p, "at": [i]})
    for u in out:
        show, last = u["show"], u is out[-1]
        off, base = offset(show[-1])
        u["sound"] = friendly(show)
        if base == BASE["hi"] and last and len(out) > 1 and off in {*CONSONANTS, NUKTA}:
            u["sound"] = re.sub("a$", "", u["sound"])  # Hindi does not say the "a" of the last letter
        u["known"] = u["sound"] if known == "en" else (bridge_word if last or known == "pa" else bridge)(show, known)
        if known == "ta" and u is not out[0]:
            u["known"] = re.sub("\u0ba8(?!\u0bcd[\u0ba4\u0ba8])", "\u0ba9", u["known"])  # its n has a second letter inside a word
        u["speak"] = None if off == VIRAMA else show  # no voice can say a letter without its vowel well
    return out


def lay_out(sign, symbols, known="en"):
    """Everything the page needs for one sign. symbols keeps the first card of each symbol. own has the cards that differ here:
    in గేట్ the silent mark is shown on ట, which is on the sign, and not on the స of బస్, where it was first met."""
    own = {}
    parts = describe_all(sign, own, known)
    for p, d in own.items():
        symbols.setdefault(p, d)
    return {"parts": parts, "units": units(sign, known), "own": {p: d for p, d in own.items() if d != symbols[p]}}


def order(lang):
    """Start with three easy signs, then always take the sign that needs the fewest new symbols."""
    known, out = set(), []
    for group in (WORDS[:15], WORDS[15:]):  # the second street opens after the first
        left = {w["id"]: w for w in group}
        while left:
            wid = FIRST[len(out)] if len(out) < len(FIRST) else min(
                left, key=lambda i: (len(set(split(left[i][lang])) - known), len(left[i][lang])))
            w = left.pop(wid)
            out.append(w)
            known |= set(split(w[lang]))
    return out


def label(word):
    return word[0].upper() + word[1:]


def lesson(lang, known="en"):
    """Teach the script of lang to someone who reads known. Answers and choices are in the language the learner reads."""
    if lang not in LANGS:
        raise ValueError(f"Streetscript does not teach {KNOWN.get(lang, lang)}. It teaches {', '.join(LANGS.values())}. "
                         f"For a learner who already reads it, pass it second: lesson('te', '{lang}')")
    rounds, symbols, names = [], {}, {w["id"]: w for w in WORDS + UNSEEN}
    say = lambda wid: label(wid) if known == "en" else names[wid][known]
    for w in order(lang):
        rng = random.Random(lang + w["id"])
        others = sorted((x["id"] for x in WORDS if x["id"] != w["id"]), key=lambda o: o[0] != w["id"][0])[:5]
        if known == "en":
            choices = [label(w["id"]), label(w["wrong"]), *map(label, rng.sample(others, 2))]
        else:
            choices = [say(w["id"]), *map(say, rng.sample(others, 3))]
        rng.shuffle(choices)
        rounds.append({"id": w["id"], "sign": w[lang], "paint": w["paint"], "answer": say(w["id"]), "en": label(w["id"]),
                       "known": w[known] if known != "en" else w["id"], "familiar": True, "choices": choices, **lay_out(w[lang], symbols, known)})
    unseen = [{"id": w["id"], "sign": w[lang], "parts": split(w[lang]), "paint": w["paint"], "answer": say(w["id"]), "en": label(w["id"]),
               "choices": [say(w["id"]), *(w["others"] if known == "en" else map(say, w["near"]))]} for w in UNSEEN]
    return {"lang": lang, "from": known, "name": LANGS[lang], "rounds": rounds, "symbols": symbols, "first": 15,
            "unseen": {"after": unseen_after(lang), "signs": unseen}}


def heard_in(lang, known):
    """The script a spoken word is written down in: the learner's own, unless its spelling would lose part of the sound."""
    return lang if known == "en" or known in SPELLS_LESS else known


def spoken(text, lang, known, most=3):
    """Words the learner said in their own language, ready to be learned in the new script."""
    code = heard_in(lang, known)
    lo, out = BASE[code], []
    for w in re.findall(f"[{chr(lo)}-{chr(lo + 0x7F)}{ZWNJ}]+", unicodedata.normalize("NFC", text)):
        w = w.strip(ZWNJ + "\u0964\u0965")
        sign = write_in(w, lang, known) if w and code == known else w
        if readable(sign, lang) and 2 <= len(split(sign)) <= 12 and all(sign != s for s, _ in out):
            out.append((sign, w if code == known else label(friendly(sign)) if known == "en" else bridge_word(sign, known)))
    return out[:most]


def unseen_after(lang):
    """How many signs to learn before every symbol of the never-taught signs has been met."""
    need = {p for w in UNSEEN for p in split(w[lang])}
    for n, w in enumerate(order(lang), 1):
        need -= set(split(w[lang]))
        if not need:
            return n
    raise ValueError(f"No lesson teaches {need} in {LANGS[lang]}")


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
    here = [s["speak"] for r in data["rounds"] for s in [*r["own"].values(), *r["units"]] if s["speak"]]
    return list(dict.fromkeys([s["speak"] for s in data["symbols"].values() if s["speak"]] + here +
                              [r["sign"] for r in data["rounds"] + data["unseen"]["signs"]]))
