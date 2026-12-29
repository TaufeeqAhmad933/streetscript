"""What each letter really sounds like, and how close it is to the letter a reader already knows.

Two letters at the same place in two scripts are spelled alike. That does not prove that they sound alike.
So plan_signs gets its sound claims from here. Every pair is one of three things: exact, approximate or none.
Only Hindi, Telugu and Kannada have been compared letter by letter. For other readers nothing is called exact.
The sources are listed in docs/sounds.md.
"""
import unicodedata

from lessons import BASE, KNOWN, LANGS, NUKTA, RA, bridge, offset, same_sound, split, units
from script_rules import ANUSVARA, CONSONANTS, SIGNS, VIRAMA, VOWELS, friendly

EXACT, APPROXIMATE, NONE = "exact", "approximate", "none"
MEANINGS = {
    EXACT: "The same sound in the standard speech of both languages. Small differences of accent are ignored.",
    APPROXIMATE: "Close, but not the same, or it depends on the word or the speaker, or it has not been checked. match_reason says which.",
    NONE: "The reader's script has no letter for this. The letter in like is only the nearest one, and may be empty.",
}
GUIDANCE = ("Explain the signs with these fields only. Do not add other claims about sounds, spelling changes or word origins. "
            "If something is not covered here, say that Streetscript does not cover it.")

CURLED, TEETH, BREATH = "with the tip of the tongue curled back", "with the tongue touching the upper teeth", "with a puff of breath"
ROWS = {  # place in the block: ISO 15919, IPA, and how to say it
    0x15: ("k", "k", "k"), 0x16: ("kh", "kʰ", f"k {BREATH}"), 0x17: ("g", "ɡ", "g"), 0x18: ("gh", "ɡʱ", f"g {BREATH}"), 0x19: ("ṅ", "ŋ", "ng, as in sing"),
    0x1A: ("c", "tʃ", "ch"), 0x1B: ("ch", "tʃʰ", f"ch {BREATH}"), 0x1C: ("j", "dʒ", "j"), 0x1D: ("jh", "dʒʱ", f"j {BREATH}"), 0x1E: ("ñ", "ɲ", "ny, as in canyon"),
    0x1F: ("ṭ", "ʈ", f"t {CURLED}"), 0x20: ("ṭh", "ʈʰ", f"t {CURLED}, {BREATH}"), 0x21: ("ḍ", "ɖ", f"d {CURLED}"), 0x22: ("ḍh", "ɖʱ", f"d {CURLED}, {BREATH}"),
    0x23: ("ṇ", "ɳ", f"n {CURLED}"),
    0x24: ("t", "t̪", f"t {TEETH}"), 0x25: ("th", "t̪ʰ", f"t {TEETH}, {BREATH}. It is not the th of English thin"), 0x26: ("d", "d̪", f"d {TEETH}"),
    0x27: ("dh", "d̪ʱ", f"d {TEETH}, {BREATH}"), 0x28: ("n", "n", "n"), 0x29: ("ṉ", "n", "n"),
    0x2A: ("p", "p", "p"), 0x2B: ("ph", "pʰ", f"p {BREATH}. In many words, and for many speakers, f"), 0x2C: ("b", "b", "b"), 0x2D: ("bh", "bʱ", f"b {BREATH}"), 0x2E: ("m", "m", "m"),
    0x2F: ("y", "j", "y"), 0x30: ("r", "r", "r"), 0x31: ("ṟ", "r", "r"), 0x32: ("l", "l", "l"), 0x33: ("ḷ", "ɭ", f"l {CURLED}"), 0x34: ("ḻ", "ɻ", f"a sound between r and l, {CURLED}"),
    0x35: ("v", "ʋ", "a sound between v and w"), 0x36: ("ś", "ʃ", "sh"), 0x37: ("ṣ", "ʂ", f"sh {CURLED}"), 0x38: ("s", "s", "s"), 0x39: ("h", "h", "h"),
}
VOICE = {  # vowels, whether a letter of their own or a sign on another letter
    "a": ("a", "a", "a short a, like the u of cup"), "aa": ("ā", "aː", "a long a, as in father"), "i": ("i", "i", "a short i, as in sit"), "ii": ("ī", "iː", "a long ee, as in see"),
    "u": ("u", "u", "a short u, as in put"), "uu": ("ū", "uː", "a long oo, as in moon"), "ru": ("r̥", None, "ru or ri"),
    "e": ("e", "e", "a short e, as in bed"), "ee": ("ē", "eː", "a long e, held steady"), "ai": ("ai", "ai", "a and i run together, close to the i of bike"),
    "o": ("o", "o", "a short o"), "oo": ("ō", "oː", "a long o, held steady"), "au": ("au", "au", "a and u run together, close to the ow of cow"),
}
HINDI = {"ai": ("ai", "ɛː", "one long open e, not a and i run together"), "au": ("au", "ɔː", "one long open o, close to aw"), "ru": ("r̥", "ri", "ri"),
         "ball": ("ô", "ɔː", "the vowel of ball, in English words"), "lab": ("ê", "æ", "the vowel of bank, in English words")}
DOTTED = {0x15: ("q", "q", "k made further back, or simply k"), 0x16: ("ḵh", "x", "a rough kh, or simply kh"), 0x17: ("ġ", "ɣ", "a rough g, or simply g"), 0x1C: ("z", "z", "z"),
          0x21: ("ṛ", "ɽ", "a quick flap of the curled tongue, between d and r"), 0x22: ("ṛh", "ɽʱ", f"a quick flap of the curled tongue, between d and r, {BREATH}"), 0x2B: ("f", "f", "f")}
OWN_DOT = {0x58: 0x15, 0x59: 0x16, 0x5A: 0x17, 0x5B: 0x1C, 0x5C: 0x21, 0x5D: 0x22, 0x5E: 0x2B}
LABIAL = range(0x2A, 0x2F)
# ం before a letter that is not a stop. For Telugu, these are the ones that our sources name: r l v ś ṣ s h. Nothing is claimed about
# the others, or about any of them in Kannada and Hindi.
TELUGU_M = {0x30, 0x32, 0x35, 0x36, 0x37, 0x38, 0x39}
NOT_STOPS = TELUGU_M | {0x2F, 0x31, 0x33, 0x34}
PUFFED = {0x16, 0x18, 0x1B, 0x1D, 0x20, 0x22, 0x25, 0x27, 0x2D}
DROPS_A = {"hi": "Hindi", "mr": "Marathi", "gu": "Gujarati", "pa": "Punjabi"}

# Hindi beside Telugu and Kannada: the pairs that are spelled alike and sound different. True in both directions.
SOUTH_HINDI = {
    0x23: "Same in careful speech. In everyday Hindi, ण is often said as a plain n.",
    0x2B: "Both can be p with a puff of breath or f, depending on the word and the speaker.",
    0x37: "The southern letter has the tongue curled back. In everyday Hindi, ष is usually the plain sh of श.",
    "ai": "In Telugu and Kannada a and i run together. Hindi ऐ is one long open e.",
    "au": "In Telugu and Kannada a and u run together. Hindi औ is one long open o.",
    "ru": "Hindi says ri. How this letter is said in Telugu and Kannada has not been checked.",
    "e": "Hindi has no letter for a short e. ए is the long one.", "o": "Hindi has no letter for a short o. ओ is the long one.",
}
TELUGU_CH = "In Telugu the sound depends on the word: {a} in some words, {b} in many native ones before a, u and o."
TELUGU_KANNADA = {"ai": "Spelled alike. We have no source that compares how the two languages say it.", "au": "Spelled alike. We have no source that compares how the two languages say it.",
                  0x37: "The Telugu letter has the tongue curled back. In Kannada, ಷ is commonly said as the plain sh of ಶ.",
                  "ru": "Spelled alike. How each language says it has not been checked."}
PLAIN_ENGLISH = {0x17, 0x2C, 0x2E, 0x28, 0x2F, 0x32, 0x36, 0x38, 0x39}  # g b m n y l sh s h


def _script(sym):
    base = next(b for _, b in map(offset, sym) if b is not None)
    return next(k for k, b in BASE.items() if b == base)


def _core(sym):
    """The letter or mark that a card is about: the last one, without its dot."""
    text = unicodedata.normalize("NFC", sym)
    off = [offset(c)[0] for c in text if offset(c)[0] not in (None, NUKTA)][-1]
    dotted = NUKTA in [offset(c)[0] for c in text] or off in OWN_DOT
    return OWN_DOT.get(off, off), dotted


def _vowel(off, lang):
    if lang == "hi" and off in (0x11, 0x49):
        return "ball"
    if lang == "hi" and off in (0x0D, 0x45):
        return "lab"
    return VOWELS.get(off) or SIGNS.get(off)


def _row(sym):
    lang, (off, dotted) = _script(sym), _core(sym)
    if off in ROWS:
        return DOTTED[off] if dotted and off in DOTTED else ROWS[off]
    v = _vowel(off, lang)
    return HINDI[v] if lang == "hi" and v in HINDI else VOICE.get(v)


def kind(sym):
    off, _ = _core(sym)
    if off == VIRAMA:
        return "vowel remover"
    if off in (ANUSVARA, 0x01):
        return "nasal mark"
    if off in ROWS:
        return "joined consonant" if VIRAMA in [offset(c)[0] for c in sym] else "consonant"
    return "vowel sign" if off in SIGNS else "vowel letter"


def _irregular(sym, before):
    """The pair j + ny, which is not said letter by letter."""
    return before and _core(sym)[0] == 0x1E and kind(sym) == "joined consonant" and _core(before)[0] == 0x1C


def nasal(lang, after):
    """How ం is said, from the letter that follows it: m, n, "vowel" (said through the nose), or "unconfirmed". after is None at the end of a word."""
    if after is None:
        return "vowel" if lang == "hi" else "m"
    if after in LABIAL or lang == "te" and after in TELUGU_M:
        return "m"
    return "unconfirmed" if after in NOT_STOPS else "n"


def match(sym, known, before=None, after=None):
    """How close the sound is to the reader's own letter, and why. after: the next letter of the word, or None at its end."""
    lang, what, (off, dotted) = _script(sym), kind(sym), _core(sym)
    name, reader = LANGS[lang], KNOWN[known]
    pair = {lang, known}
    if what == "vowel remover":
        if known == "en":
            return NONE, "English has no mark like this."
        return (EXACT, "It does the same job in both scripts.") if pair <= {"hi", "te", "kn"} else (APPROXIMATE, f"{reader} has a mark or a habit like this, but it has not been compared in detail.")
    if known == "en":
        if dotted or off not in PLAIN_ENGLISH or _irregular(sym, before):
            return APPROXIMATE, "English letters only come close. Follow the pronunciation."
        return EXACT, "The same sound as in English."
    if what == "nasal mark":
        if after in NOT_STOPS and off == ANUSVARA and pair <= {"hi", "te", "kn"}:
            return APPROXIMATE, " ".join(["In Telugu it is an m before this letter." if nasal("te", after) == "m" and "te" in pair else "",
                                          *(f"How {KNOWN[x]} says it here has not been confirmed." for x in sorted(pair) if nasal(x, after) == "unconfirmed")]).strip()
        if off == 0x01 or after is None and "hi" in pair:
            return APPROXIMATE, ("At the end of a word, the southern mark is an m. In Hindi the vowel itself goes through the nose." if "hi" in pair
                                 else "It is not said the same way in every place.")
        if pair <= {"hi", "te", "kn"}:
            return EXACT, "The nasal sound that fits the next letter, in both languages." if after is not None else "An m at the end of a word, in both languages."
    if _irregular(sym, before):
        return APPROXIMATE, "This pair is not said letter by letter, and each language says it in its own way."
    if off in (0x33, 0x34) and known in ("hi", "bn"):
        return NONE, f"Standard {reader} has no letter for this sound. The nearest is a plain l."
    if off == 0x31 and known == "hi":
        return NONE, "Hindi has no second r. The nearest is र."
    if dotted:
        return APPROXIMATE, f"{reader} has no separate letter for the {name} letter with a dot."
    if not pair <= {"hi", "te", "kn"}:
        return APPROXIMATE, (f"This is only the nearest {reader} letter." if not same_sound(sym, known) else
                             f"It is the matching letter in {reader}, but the two sounds have not been compared in detail.")
    key = off if off in ROWS else _vowel(off, lang)
    if off in (0x1A, 0x1C) and "te" in pair:
        return APPROXIMATE, TELUGU_CH.format(**({"a": "ch", "b": "ts"} if off == 0x1A else {"a": "j", "b": "dz"}))
    table = SOUTH_HINDI if "hi" in pair else TELUGU_KANNADA
    if key in table:
        return APPROXIMATE, table[key]
    if key in ("ball", "lab") or not same_sound(sym, known):
        return APPROXIMATE, f"{reader} has no letter for exactly this vowel."
    return EXACT, f"The same sound in {name} and {reader}."


def pronounce(sym, before=None, after=None):
    """How a letter or mark is said, whoever reads it."""
    lang, what, (off, _) = _script(sym), kind(sym), _core(sym)
    if what == "vowel remover":
        return f"It has no sound. It takes away the built-in a: {before} is {say(before)}, {before + sym} is only {say(before + sym)}."
    if what == "nasal mark":
        said = "vowel" if off == 0x01 else nasal(lang, after)
        return {"vowel": "The vowel before it goes through the nose.", "n": "Say n, shaped by the next letter.",
                "m": "Say m, because it ends the word." if after is None else "Say m, because of the next letter.",
                "unconfirmed": f"A nasal sound. How {LANGS[lang]} says it before this letter has not been confirmed. The n in sounds_like only marks its place."}[said]
    if _irregular(sym, before):
        return "Together these two letters are said gy in Hindi." if lang == "hi" else f"In {LANGS[lang]} this pair is not said letter by letter. Ask a speaker, or press Hear it in Streetscript."
    iso, ipa, how = _row(sym)
    if lang == "te" and off in (0x1A, 0x1C):
        how += ", or ts in many native words" if off == 0x1A else ", or dz in many native words"
    if lang in ("te", "kn") and off in PUFFED:
        how += ". In everyday speech many people leave the puff of breath out"
    return f"Say {how}." + (f" IPA [{ipa}]." if ipa else "")


def spelling(sym, before=None):
    """How it is written and joined, with nothing about sound that pronounce has not said."""
    lang, what = _script(sym), kind(sym)
    if what == "consonant":
        return f"A full letter with a built-in a: on its own it is {say(sym)}."
    if what == "vowel letter":
        return "A vowel in its full form, used when no consonant carries it, as at the start of a word."
    if what == "vowel sign":
        return f"A sign added to a consonant. It takes the place of the built-in a: {before} + {_show(sym)} = {before + sym}."
    if what == "nasal mark":
        return f"A mark added after the letter: {before} + {_show(sym)} = {before + sym}." if lang != "hi" else f"A mark written above the letter: {before} + {_show(sym)} = {before + sym}."
    if what == "vowel remover":
        return f"A mark added to a consonant: {before} + {_show(sym)} = {before + sym}." + (" Hindi usually leaves it out at the end of a word." if lang == "hi" else "")
    if len(sym) >= 3 and offset(sym[0])[0] == RA:
        return f"Two consonants with no a between them. The {sym[0]} is said first, but it is written {'as a hook above' if lang == 'hi' else 'after'} the letter that follows it."
    where = "in a joined form" if lang == "hi" else "in a smaller form, joined to the first letter"
    return f"Two consonants with no a between them. The second is written {where}, and said after it: {before} + {_plain(sym)} = {before + sym}."


def _show(sym):
    return "\u25cc" + sym if unicodedata.category(sym[0]).startswith("M") else sym


def _plain(sym):
    return "".join(c for c in sym if offset(c)[0] != VIRAMA)


def say(word):
    """A word the way an English reader would sound it out. The nasal mark, and two Hindi letters, follow the language."""
    word = unicodedata.normalize("NFC", word)
    lang = _script(word)
    if lang == "hi":
        word = word.replace("\u091c\u094d\u091e", "\u0917\u094d\u092f").replace("\u090b", "\u0930\u093f").replace("\u0943", "\u094d\u0930\u093f")  # gy, and ri
    chars = [offset(c)[0] for c in word]
    m = chr(BASE[lang] + 0x2E) + chr(BASE[lang] + VIRAMA)
    is_m = lambda i: nasal(lang, chars[i + 1] if i + 1 < len(chars) else None) == "m"
    return friendly("".join(m if off == ANUSVARA and is_m(i) else c for i, (c, off) in enumerate(zip(word, chars))))


def iso(word):
    """ISO 15919, the library standard. It keeps apart what plain English letters cannot, such as ట ṭ and త t."""
    out, lang = "", _script(word)
    parts = split(unicodedata.normalize("NFC", word))
    for i, p in enumerate(parts):
        what, off = kind(p), _core(p)[0]
        if what == "vowel remover":
            out = out[:-1]
        elif what == "nasal mark":
            out += "ṁ" if off == ANUSVARA else "m̐"
        elif what == "vowel sign":
            out = out[:-1] + _row(p)[0]
        elif what == "vowel letter":
            out += _row(p)[0]
        elif len([c for c in p if offset(c)[0] in ROWS]) == 2:
            out += "r" + _row(p)[0] + "a"
        else:
            out = (out[:-1] if what == "joined consonant" else out) + _row(p)[0] + "a"
    return out


def syllables(word, known):
    """The word cut the way it is read, each piece beside the reader's own letters."""
    whole, out, parts = units(word, known), [], split(word)
    for n, u in enumerate(whole):
        after = whole[n + 1]["show"][0] if n + 1 < len(whole) else ""
        if after and _core(parts[u["at"][-1]])[0] == ANUSVARA:  # how it is said depends on the next letter
            said = say(u["show"] + after)[:-len(say(after))]
        else:
            said = u["sound"] if not after and _script(word) == "hi" and kind(parts[-1]) in ("consonant", "joined consonant") and u["show"][-1] != "\u091e" else say(u["show"])
        out.append({"written": u["show"], "like": near(u["show"], known), "says": said})
    return out


def near(text, known):
    """The reader's nearest letters. Unicode has ळ and ऱ for Marathi. Standard Hindi does not use them, so a Hindi reader gets ल and र."""
    if known == "en":
        return ""
    out = bridge(text, known)
    return out.replace("ळ", "ल").replace("ऴ", "ल").replace("ऱ", "र") if known == "hi" else out


def built_in_a(lang, known):
    """What happens to the a that is not written."""
    if lang == "hi":
        return "Every Hindi consonant carries a built-in a that is not written. Hindi drops it at the end of a word, and often in the middle."
    text = f"Every {LANGS[lang]} consonant carries a built-in a that is not written. {LANGS[lang]} says it, at the end of a word too, unless \u25cc{chr(BASE[lang] + VIRAMA)} or a vowel sign is there."
    return text + (f" {DROPS_A[known]} readers must not drop it, as they do in their own language." if known in DROPS_A else "")


def notes(word, known):
    """What a reader could get wrong in this word."""
    lang, parts, out = _script(word), split(word), []
    last, what = parts[-1], kind(parts[-1])
    if lang != "hi":
        if what in ("consonant", "joined consonant"):
            out.append(f"The last letter keeps its a, so the word ends in \u201c{syllables(word, known)[-1]['says']}\u201d." + (f" {DROPS_A[known]} would usually drop it." if known in DROPS_A and what == "consonant" else ""))
        elif what == "vowel remover":
            out.append("The word ends in the consonant, with no a after it.")
        elif what == "nasal mark":
            out.append("The last mark is said as m.")
    elif what == "consonant":
        out.append("Hindi does not say the a of the last letter.")
    for i, p in enumerate(parts[:-1]):
        if _core(p)[0] == ANUSVARA and (after := offset(parts[i + 1][0])[0]) in NOT_STOPS:
            mark, nxt = _show(p), parts[i + 1][0]
            out.append(f"{mark} is said as m before {nxt}." if nasal(lang, after) == "m" else
                       f"How {LANGS[lang]} says {mark} before {nxt} has not been confirmed. The n in sounds_like only marks its place.")
    if any(_irregular(p, parts[i - 1] if i else None) for i, p in enumerate(parts)):
        out.append("One pair of letters here is not said letter by letter, so sounds_like is only a guide.")
    return out


def known_letters(word):
    """False for text with a character that no script has, or a dot on nothing. A camera can produce both."""
    return all(unicodedata.category(c) != "Cn" for c in word) and all(p != chr(offset(p[0])[1] + NUKTA) for p in split(word))


def explain(word, known, about):
    """One entry for each letter or mark of the word, in order. about: the cards that the lessons make for the same letters."""
    out, letter, parts = {}, None, split(word)
    for i, p in enumerate(parts):
        host = letter if unicodedata.category(p[0]).startswith("M") else None
        after = offset(parts[i + 1][0])[0] if i + 1 < len(parts) else None
        letter = letter + p if host else p
        if p in out:
            continue
        what, card = kind(p), about[p]
        level, why = match(p, known, host, after)
        nasal_m = what == "nasal mark" and say(host + p + (parts[i + 1][0] if after is not None else "")).startswith(say(host) + "m")
        like = near(host + p if host else p, known) if known != "en" else say(host + p) if host and what != "vowel remover" else card["knownNow"]
        said = pronounce(p, host, after)
        if known == "en":
            tip = said if what == "nasal mark" or _irregular(p, host) else card["note"]
        else:
            tip = card["note"]
            if level == NONE or _core(p)[1] or like != card["knownNow"]:
                tip = f"{like} is only the nearest you know from {KNOWN[known]}."
            if level != EXACT:
                tip += " " + why
        out[p] = {"letter": card["show"], "like": like, "sounds": "m" if nasal_m else card["sound"], "tip": tip,
                  "kind": what, "match": level, "match_reason": why, "pronunciation": said, "orthography": spelling(p, host)}
    return out
