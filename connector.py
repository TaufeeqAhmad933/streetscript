"""A connector for Sarvam Cowork: it turns the boards a person really passes into a reading plan.

Cowork adds it by address (/mcp, the Model Context Protocol over HTTP). Someone can then ask it things like
"Here are the shops on my way to work. Make me a one-page sheet to learn them by Friday."

Cowork writes the sheet. The letters come from the same fixed rules as the lessons, so a model never invents one.
Nothing is stored, and no Sarvam credits are used.
"""
from lessons import KNOWN, LANGS, describe_all, words_in
from script_rules import friendly

VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
MOST = 40  # signs in one plan
CODES = {name.lower(): code for code, name in KNOWN.items()} | {code: code for code in KNOWN}
TOOL = {
    "name": "plan_signs",
    "title": "Plan which signs to learn first",
    "description": "Takes the words on street signs in Telugu, Kannada or Hindi and returns them in the easiest order to learn, "
                   "with every new letter tied to one the reader already knows. Use it to make a reading plan or a practice sheet from "
                   "signs on someone's real route. It explains how the letters are read, not what the words mean.",
    "inputSchema": {"type": "object", "required": ["signs", "language"], "properties": {
        "signs": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": MOST,
                  "description": "The text of each sign, in its own script, for example [\"టీ\", \"మెడికల్స్\"]"},
        "language": {"type": "string", "enum": list(LANGS.values()), "description": "The language of the signs"},
        "reader": {"type": "string", "enum": list(KNOWN.values()), "description": "What the learner can already read. English if left out"}}},
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}


def plan(signs, language, reader="English"):
    lang, known = CODES.get(str(language).lower()), CODES.get(str(reader).lower())
    if lang not in LANGS:
        raise ValueError("language must be Telugu, Kannada or Hindi")
    if not known or known == lang or (lang, known) == ("hi", "mr"):
        raise ValueError("reader must be a different script from the signs")
    if not isinstance(signs, list) or not signs or not all(isinstance(s, str) and len(s) <= 200 for s in signs):
        raise ValueError("signs must be a list of short texts")
    left, about = {}, {}
    for text in signs[:MOST]:
        for w in words_in(text, lang):
            left[w] = describe_all(w, about, known)
    skipped, met, out = [s for s in signs[:MOST] if not words_in(s, lang)], set(), []
    while left:  # always the sign that needs the fewest new letters
        w = min(left, key=lambda x: (len(set(left[x]) - met), len(left[x])))
        new = [p for p in dict.fromkeys(left.pop(w)) if p not in met]
        met |= set(new)
        out.append({"sign": w, "sounds_like": friendly(w), "new_letters": [
            {"letter": about[p]["show"], "like": about[p]["knownNow"], "sounds": about[p]["sound"], "tip": about[p]["note"]} for p in new]})
    return {"language": LANGS[lang], "reader": KNOWN[known], "letters_in_all": len(met), "signs": out, "not_readable": skipped}


def as_text(p):
    lines = [f"{len(p['signs'])} {p['language']} signs, {p['letters_in_all']} letters to learn, easiest first. The reader knows {p['reader']}."]
    for n, s in enumerate(p["signs"], 1):
        lines.append(f"\n{n}. {s['sign']}  (sounds like {s['sounds_like']})")
        lines += [f"   - {x['letter']}: like {x['like']}, \"{x['sounds']}\". {x['tip']}" for x in s["new_letters"]] or ["   - no new letters, so this one is practice"]
    if p["not_readable"]:
        lines.append(f"\nNo {p['language']} word was found in: " + "; ".join(p["not_readable"]))
    return "\n".join(lines)


def answer(msg):
    """One message of the protocol. None means that nothing has to be sent back."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Not a JSON-RPC 2.0 message"}}
    if "id" not in msg:
        return None
    method, params = msg["method"], msg.get("params") if isinstance(msg.get("params"), dict) else {}
    ok = lambda result: {"jsonrpc": "2.0", "id": msg["id"], "result": result}
    if method == "initialize":
        wanted = params.get("protocolVersion")
        return ok({"protocolVersion": wanted if wanted in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}},
                   "serverInfo": {"name": "streetscript", "title": "Streetscript", "version": "4.9.3"}})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": [TOOL]})
    if method == "tools/call" and params.get("name") == TOOL["name"]:
        given = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        try:
            made = plan(given.get("signs"), given.get("language"), given.get("reader") or "English")
        except ValueError as e:
            return ok({"content": [{"type": "text", "text": str(e)}], "isError": True})
        return ok({"content": [{"type": "text", "text": as_text(made)}], "structuredContent": made})
    return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601 if method != "tools/call" else -32602, "message": "Unknown method or tool"}}
