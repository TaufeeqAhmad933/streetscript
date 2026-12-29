"""Streetscript: learn to read street signs in a script you don't know.

  python app.py                      the lesson at http://localhost:8000, the listening test at /test
  python app.py sounds               make every sound the lessons need, once
  python app.py translate            put the app's own lines into every language a learner can read from, once
  python app.py check                one small live call to each Sarvam product, to see that all of them answer
  python app.py rerun kn translit    send saved test clips again in another Saaras mode
"""
import array, base64, difflib, gzip, hashlib, io, json, math, os, random, re, sys, threading, time, urllib.error, urllib.request, uuid, wave
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
import connector
from lessons import BASE, KNOWN, LANGS, UI, UNSEEN, bridge_word, lay_out, heard_in, key, lesson, readable, sounds, split, spoken, words_in
from script_rules import fold, friendly, heard, slips

ROOT = Path(__file__).parent
WORDS = json.loads((ROOT / "words.json").read_text(encoding="utf-8"))
URL = os.environ.get("SARVAM_URL", "https://api.sarvam.ai/speech-to-text")
MODES = ("verbatim", "translit", "transcribe", "codemix")
API = os.environ.get("SARVAM_API", "https://api.sarvam.ai")
TTS_URL = os.environ.get("SARVAM_TTS_URL", "https://api.sarvam.ai/text-to-speech")
HOST = os.environ.get("HOST", "127.0.0.1")
CALL_API = os.environ.get("SARVAM_CALL_API", "https://apps.sarvam.ai/api/app-runtime")
CALL_IDS = ("SARVAM_ORG_ID", "SARVAM_WORKSPACE_ID", "SARVAM_AGENT_ID")
CALL_NEEDS = (*CALL_IDS, "SARVAM_VOICE_KEY")  # Voice Agents has a key of its own. The usual one is refused
LOCAL = HOST in ("127.0.0.1", "localhost")
FILES = {"/": ("lesson.html", "text/html"), "/share.jpg": ("share.jpg", "image/jpeg"), "/fonts/ui.woff2": ("fonts/ui.woff2", "font/woff2"),
         "/voice-agents.js": ("voice-agents.js", "text/javascript"),
         "/logo.svg": ("logo.svg", "image/svg+xml"), "/icon.svg": ("icon.svg", "image/svg+xml"),
         **{f"/sample-{c}.jpg": (f"sample-{c}.jpg", "image/jpeg") for c in LANGS},
         **{f"/fonts/sign-{c}.woff2": (f"fonts/sign-{c}.woff2", "font/woff2") for c in ("te", "kn", "hi", "gu", "bn", "ml", "or", "ta", "pa")},
         **{f"/pic/{p.name}": (f"pic/{p.name}", "image/webp") for p in (ROOT / "static" / "pic").glob("*.webp")}}
OURS = {lang: {w[lang]: w["id"] for w in WORDS + UNSEEN} for lang in LANGS}  # signs whose English word needs no model
# action: (for everyone, for one visitor) per day.
LIMITS = {"listen": (500, 80), "photo": (120, 10), "sound": (400, 80), "say": (200, 15), "call": (40, 4)}  # keeps a public link from spending all the credits


def setting(name):
    """From the server's settings, or from .env on your own computer."""
    if os.environ.get(name):
        return os.environ[name].strip()
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip("\"'")
    return ""


def api_key():
    return setting("SARVAM_API_KEY") or sys.exit("Add your key first: copy .env.example to .env and paste it after SARVAM_API_KEY=")


def trials(lang):
    out = []
    for w in WORDS[:15]:  # the signs the published test was run with
        out.append({"id": w["id"] + "-right", "kind": "right", "sign": w[lang], "say": w["id"]})
        out.append({"id": w["id"] + "-wrong", "kind": "wrong", "sign": w[lang], "say": w["wrong"]})
    out += [{"id": f"silence-{i}", "kind": "silence", "sign": w[lang], "say": "(stay silent)"}
            for i, w in enumerate(WORDS[:2], 1)]
    random.Random(7).shuffle(out)
    return out


def accepted(trial, lang):
    w = next(w for w in WORDS if w[lang] == trial["sign"])
    return [w[lang], *w["also"]]


def call(url, body=None, kind=None, timeout=30):
    headers = {"api-subscription-key": api_key()}
    if kind:
        headers["Content-Type"] = kind
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Sarvam returned {e.code}: {e.read().decode(errors='replace')[:300]}")


def form(fields, name, data, kind):
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                    for k, v in fields.items())
    body += (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
             f"Content-Type: {kind}\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
    return body, "multipart/form-data; boundary=" + b


def saaras(wav, lang, mode):
    """The expected word is never sent, so Saaras cannot be nudged towards it."""
    t = time.time()
    out = call(URL, *form({"model": "saaras:v4", "mode": mode, "language_code": lang + "-IN"}, "clip.wav", wav, "audio/wav"))
    return out.get("transcript") or "", round(time.time() - t, 2)


def document_ai(jpg, lang, wait=60):
    """Read the text in a photo. The photo is passed on to Sarvam and never written to disk here."""
    job = call(API + "/doc-ai/v1/job/parse", *form({"language": lang + "-IN", "output_format": "json",
               "content_type": "mixed"}, "sign.jpg", jpg, "image/jpeg"))["job_id"]
    url, end = f"{API}/doc-ai/v1/job/{job}", time.time() + wait
    while (status := call(url + "/status")["status"]) not in ("completed", "partially_completed"):
        if status in ("failed", "rejected") or time.time() > end:
            raise RuntimeError(f"The photo could not be read: {status}")
        time.sleep(1)
    blocks = [b for d in call(url + "/results")["documents"] for p in d.get("pages") or [] for b in p.get("blocks") or []]
    return "\n".join(b.get("text") or "" for b in sorted(blocks, key=lambda b: b.get("reading_order") or 0))


def same_word(sign, twin, known):
    """Accept a twin word only if fixed rules agree that the two sound alike, so a wrong one is never shown."""
    return readable(twin, known) and difflib.SequenceMatcher(None, fold(sign), fold(twin)).ratio() >= 0.6


def sarvam_105b(words, text, lang, known):
    """What each word means, and which word the learner already knows is the same one in their own language."""
    item = {"type": "object", "properties": {k: {"type": "string"} for k in ("sign", "english", "twin", "meaning")},
            "required": ["sign", "english", "twin", "meaning"]}
    own = KNOWN[known if known != "en" else "hi"]
    ask = (f"These {LANGS[lang]} words were read from a photo of a street sign in India. For each word give:\n"
           "sign: the word exactly as written.\n"
           "english: the English word, if the sign is an English word written in this script, such as tea, bus or hotel. "
           f"Give it even when {own} uses the same word. Otherwise empty.\n"
           f"twin: the {own} word that sounds almost the same and means the same, in {own} script. Names count. Otherwise empty.\n"
           f"meaning: what it means in simple {KNOWN[known]}, 4 words at most. For a name, say what it names. If unsure, empty.\n\n"
           f"Words: {json.dumps(words, ensure_ascii=False)}\nWhole sign: {json.dumps(text[:600], ensure_ascii=False)}")
    out = call(API + "/v1/chat/completions", json.dumps({
        "model": "sarvam-105b-conversations", "temperature": 0.1, "max_tokens": 900,
        "messages": [{"role": "user", "content": ask}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "sign_words", "strict": True, "schema": {
            "type": "object", "properties": {"words": {"type": "array", "items": item}}, "required": ["words"]}}},
    }).encode(), "application/json")
    clean = lambda v: " ".join(str(v or "").split())[:40]
    return {w["sign"]: (clean(w["english"]), clean(w["twin"]), clean(w["meaning"]))
            for w in json.loads(out["choices"][0]["message"]["content"])["words"]}


def prism(words, lang, meanings, known):
    """Put every claim to a second model as a yes or no question, and keep only the ones it agrees with."""
    asks = {}
    for i, w in enumerate(words):
        english, _, meaning = meanings.get(w, ("", "", ""))
        if english:
            asks[f"english_{i}"] = f'Is the {LANGS[lang]} sign word "{w}", which sounds like "{friendly(w)}", the English word "{english}" written in {LANGS[lang]} letters?'
        if meaning:
            asks[f"meaning_{i}"] = f'Can the {LANGS[lang]} sign word "{w}" mean "{meaning}" ({KNOWN[known]}) on a street sign in India?'
    if not asks:
        return meanings
    out = call(API + "/v2/systemone", json.dumps({
        "model": "sarvam-prism", "state": {"language": LANGS[lang], "words_on_the_sign": words},
        "questions": {k: {"type": "noul", "instructions": q} for k, q in asks.items()}}).encode(), "application/json")["answers"]
    agreed = lambda k: k in asks and out[k]["noul"] >= 0.5
    return {w: (meanings[w][0] if agreed(f"english_{i}") else "", meanings[w][1], meanings[w][2] if agreed(f"meaning_{i}") else "")
            for i, w in enumerate(words) if w in meanings}


REASONS = ("dark", "blurry", "far", "tilted", "script", "no_sign", "fancy")


def gemma(jpg, lang):
    """When no word can be read, look at the photo once more and say why, so the next photo works."""
    ask = (f"This photo should show a street sign in {LANGS[lang]} script, but no {LANGS[lang]} word could be read from it. "
           "Pick the one reason that fits best and answer with that word only.\n"
           "dark: too dark. blurry: out of focus. far: the sign is too small. tilted: seen from a steep angle. "
           f"script: the writing is not {LANGS[lang]}. no_sign: there is no sign. fancy: the letters are drawn in an unusual way.")
    out = call(API + "/v2/chat/completions", json.dumps({
        "model": "gemma4", "temperature": 0, "max_tokens": 200, "messages": [{"role": "user", "content": [
            {"type": "text", "text": ask},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpg).decode()}}]}],
    }).encode(), "application/json")
    said = re.findall(r"[a-z_]+", (out["choices"][0]["message"]["content"] or "").lower())
    return next((w for w in reversed(said) if w in REASONS), "")


def dictate(wav, code):
    """Write down a word the learner says, in their own script and without the ums."""
    name = KNOWN[code]
    style = {"preset": "clean", "rules": f"Write every word in {name} script, names and English words too. Add nothing that was not said."}
    out = call(API + "/v2/dictate", *form({"language_code": code + "-IN", "mode": "transcribe", "style": json.dumps(style)},
                                         "word.wav", wav, "audio/wav"))
    return out.get("text") or out.get("transcript") or ""


def sarvam_translate(text, code):
    return call(API + "/translate", json.dumps({
        "input": text, "source_language_code": "en-IN", "target_language_code": {"or": "od"}.get(code, code) + "-IN",
        "model": "sarvam-translate:v1", "numerals_format": "international"}).encode(), "application/json")["translated_text"]


SLOT = re.compile(r"\{\w+\}")


def ui_path(code):
    return ROOT / "static" / "ui" / f"{code}.json"


def ui(code):
    """The app's own lines in one language. A line with no translation yet stays in English."""
    path = ui_path(code)
    done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {k: done[k][1] if k in done and done[k][0] == text else text for k, text in UI.items()}


def translate_ui(code):
    """Saved as [English, translation], so a fluent reader can check them side by side. Only new or changed lines are sent."""
    path = ui_path(code)
    done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    todo = [k for k, text in UI.items() if done.get(k, [None])[0] != text]
    good = lambda k, t: t and "\n" not in t and sorted(SLOT.findall(t)) == sorted(SLOT.findall(UI[k]))
    save = lambda: path.write_text(json.dumps({k: done[k] for k in UI if k in done}, ensure_ascii=False, indent=0), encoding="utf-8")
    path.parent.mkdir(exist_ok=True)
    batches, size = [[]], 0
    for k in todo:
        if size + len(UI[k]) > 900:
            batches.append([]); size = 0
        batches[-1].append(k); size += len(UI[k]) + 1
    for keys in filter(None, batches):
        lines = [t.strip() for t in sarvam_translate("\n".join(UI[k] for k in keys), code).strip().split("\n") if t.strip()]
        if len(lines) != len(keys):
            lines = [""] * len(keys)
        for k, t in zip(keys, lines):
            if not good(k, t):
                t = sarvam_translate(UI[k], code).strip()  # once more, alone
            if good(k, t):
                done[k] = [UI[k], t]
        save()
    return [k for k in UI if k not in done or done[k][0] != UI[k]]


def can_call():
    return all(map(setting, CALL_NEEDS))


class CallError(RuntimeError):
    """Why a call did not start. Its text goes to the server's log, so it never holds a key, an id, an address or Sarvam's own words."""


CALL_HINTS = {401: "Check SARVAM_VOICE_KEY. It starts with sk_samvaad_", 403: "This key may not use the agent. Check SARVAM_VOICE_KEY",
              404: "Check the three ids, and that the agent has a saved version", 429: "Sarvam's own limit is reached"}


def reason(e):
    """Sarvam's short name for the error, such as invalid_api_key. Its longer message can hold anything, so it is left out."""
    try:
        code = json.loads(e.read(10_000))["error"]["code"]
        return f" ({code})" if re.fullmatch(r"[a-z]+(_[a-z]+){1,6}", code) and len(code) <= 60 else ""
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def voice_agent():
    """A one-time address for one call with our Sarvam voice agent. The page talks to Sarvam with it, and never sees the key."""
    org, space, agent = (quote(setting(n), safe="") for n in CALL_IDS)
    ask = urllib.request.Request(f"{CALL_API}/orgs/{org}/workspaces/{space}/apps/{agent}/url?interaction_type=call",
                                 headers={"X-API-Key": setting("SARVAM_VOICE_KEY")})
    try:
        with urllib.request.urlopen(ask, timeout=15) as r:
            out = json.load(r)
    except urllib.error.HTTPError as e:
        raise CallError(f"Sarvam returned {e.code}{reason(e)}. {CALL_HINTS.get(e.code, 'Try again later')}") from None
    except (OSError, ValueError) as e:  # no answer, or not JSON
        raise CallError(f"Sarvam gave no usable answer ({type(getattr(e, 'reason', e)).__name__})") from None
    if not isinstance(out, dict) or not all(isinstance(out.get(k), str) and out[k] for k in ("url", "reference_id")):
        raise CallError("Sarvam's answer has no address in it. Does the agent have a saved version?")
    if not out["url"].startswith("wss://apps.sarvam.ai/"):  # the page opens this with the microphone on
        host = re.match(r"wss?://([a-z0-9.-]{1,80})(?=[:/?]|$)", out["url"])
        raise CallError(f"The address is at {host[1] if host else 'an unknown place'}, not at apps.sarvam.ai")
    return {"url": out["url"], "reference_id": out["reference_id"]}


def bulbul(text, lang):
    out = call(TTS_URL, json.dumps({"text": text, "language_code": lang + "-IN", "model": "bulbul:v4-flash",
                                    "pace": 0.9, "speech_sample_rate": 24000}).encode(), "application/json")
    return base64.b64decode(out["audios"][0])


sound_lock, making = threading.Lock(), {}


def sound(lang, text, visitor=None):
    """One stored clip. It is made the first time and never paid for again. Making one never holds up another."""
    path = ROOT / "static" / "sounds" / lang / f"{key(text)}.wav"
    if not path.exists():
        with sound_lock:
            mine = making.setdefault(path, threading.Lock())
        with mine:
            if not path.exists():
                if visitor and text not in sounds(lang) and not allowed("sound", visitor):
                    raise RuntimeError("Today's limit for new sounds is used up")
                data = bulbul(text, lang)
                path.parent.mkdir(parents=True, exist_ok=True)
                part = path.with_suffix(".part")
                part.write_bytes(data)
                part.replace(path)  # nobody can read half a clip
        making.pop(path, None)
    return path.read_bytes()


def has_voice(wav):
    """Saaras can turn silence into a letter, so silence is caught here before it is sent."""
    with wave.open(io.BytesIO(wav)) as w:
        if (w.getnchannels(), w.getsampwidth()) != (1, 2):
            raise ValueError("The recording must be 16-bit mono")
        rate, pcm = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    if sys.byteorder == "big":
        pcm.byteswap()
    n = rate // 50  # 20 ms
    level = [math.sqrt(sum(v * v for v in pcm[i:i + n]) / n) / 32768 for i in range(0, len(pcm) - n + 1, n)]
    if not level:
        return False
    floor = min(sorted(level)[len(level) // 10], 0.03)
    return sum(v > max(0.01, 3 * floor) for v in level) >= 6


used, used_day, used_lock = Counter(), None, threading.Lock()


def allowed(action, visitor):
    global used_day
    if LOCAL:
        return True
    everyone, one = LIMITS[action]
    with used_lock:
        if used_day != (today := time.strftime("%Y-%m-%d")):
            used.clear(); used_day = today
        if used[action] >= everyone or used[action, visitor] >= one:
            return False
        used[action] += 1; used[action, visitor] += 1
        return True


def only(text, lang):
    return "".join(c for c in text if BASE[lang] <= ord(c) < BASE[lang] + 0x80)


def check_reading(lang, sign, also, wav, visitor, known="en"):
    if not has_voice(wav):
        return {"status": "quiet"}
    if not allowed("listen", visitor):
        return {"status": "limit"}
    text, secs = saaras(wav, lang, "verbatim")
    if not fold(text):
        return {"status": "quiet"}
    english = next((w["also"] for w in WORDS if w[lang] == sign), [])
    own = bridge_word("".join(c for c in text if c.isalpha() or ord(c) > 0x900), known) if known != "en" else OURS[lang].get(only(text, lang), "")
    if heard(text, [sign, *english, *also]):
        return {"status": "right", "sounds": own or friendly(text), "seconds": secs}
    return {"status": "wrong", "sounds": own or friendly(text), "slips": slips(split(sign), split(only(text, lang))), "seconds": secs}


def read_photo(lang, known, jpg, visitor):
    """A photo becomes a set of small lessons, one for each word on the sign."""
    if not allowed("photo", visitor):
        return {"status": "limit"}
    text = document_ai(jpg, lang)
    words = words_in(text, lang)
    if not words:
        try:
            why = gemma(jpg, lang)
        except Exception as e:
            print("Reason failed:", e, flush=True)
            why = ""
        return {"status": "none", "why": why}
    try:
        meanings = sarvam_105b(words, text, lang, known)
    except Exception as e:  # the lesson still works without meanings
        print("Meanings failed:", e, flush=True)
        meanings = {}
    try:
        meanings = prism(words, lang, meanings, known)
    except Exception as e:
        print("Second check failed:", e, flush=True)
    symbols, out = {}, []
    for w in words:
        english, twin, meaning = meanings.get(w, ("", "", ""))
        english = english or OURS[lang].get(w, "")
        twin = twin if known != "en" and same_word(w, twin, known) else ""
        out.append({"sign": w, **lay_out(w, symbols, known), "english": english, "meaning": meaning,
                    "familiar": bool(english or twin),  # the learner knows this word already, only the letters are new
                    "known": twin or (bridge_word(w, known) if english and known != "en" else english)})
    return {"status": "ok", "words": out, "symbols": symbols}


def say_word(lang, known, wav, visitor):
    """The learner's own name, or any word they say, becomes a lesson in the new script."""
    if not has_voice(wav):
        return {"status": "quiet"}
    if not allowed("say", visitor):
        return {"status": "limit"}
    words, symbols = spoken(dictate(wav, heard_in(lang, known)), lang, known), {}
    if not words:
        return {"status": "none"}
    return {"status": "ok", "words": [{"sign": s, "known": own, **lay_out(s, symbols, known)} for s, own in words],
            "symbols": symbols}


def results_path(lang, mode):
    return ROOT / "results" / f"{lang}-{mode}.json"


def load(lang, mode):
    p = results_path(lang, mode)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def judge(trial, lang, mode, wav):
    text, secs = saaras(wav, lang, mode)
    row = {**trial, "transcript": text, "accepted": heard(text, accepted(trial, lang)), "seconds": secs}
    done = load(lang, mode)
    done[trial["id"]] = row
    results_path(lang, mode).parent.mkdir(exist_ok=True)
    results_path(lang, mode).write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
    return row


def summary(lang, mode):
    rows = list(load(lang, mode).values())
    n = lambda kind, ok: sum(r["kind"] == kind and r["accepted"] == ok for r in rows)
    s = {"done": len(rows), "total": len(trials(lang)), "right_accepted": n("right", True),
         "wrong_caught": n("wrong", False), "silence_rejected": n("silence", False), "verdict": None}
    if s["done"] == s["total"]:
        s["verdict"] = "GO" if s["right_accepted"] >= 13 and s["wrong_caught"] >= 14 else "NOT YET"
    return s


def check_products():
    """Prints what each product really answered, so a broken call is found here and not by a learner."""
    pic = lambda code: (ROOT / "static" / f"sample-{code}.jpg").read_bytes()
    clip = {}
    def speak():
        clip["wav"] = bulbul("बस", "hi")
        return f"{len(clip['wav'])} bytes"
    jobs = {"Bulbul": speak,
            "Saaras": lambda: saaras(clip["wav"], "hi", "verbatim")[0],
            "Dictate": lambda: dictate(clip["wav"], "hi"),
            "Document AI": lambda: document_ai(pic("te"), "te"),
            "Sarvam 105B": lambda: sarvam_105b(["టీ"], "టీ", "te", "hi"),
            "Prism": lambda: "right claim, wrong claim: " + str([bool(prism(["టీ"], "te", {"టీ": (c, "", "")}, "en")["టీ"][0]) for c in ("tea", "umbrella")]),
            "Gemma 4": lambda: "a Hindi sign when Telugu was asked for: " + repr(gemma(pic("hi"), "te")),
            "Translate": lambda: sarvam_translate(UI["left_many"], "hi")}
    if can_call():
        jobs["Voice Agents"] = lambda: voice_agent() and "a one-time address, not shown here"
    else:
        print(f"SKIP  Voice Agents: not set up yet. It still needs {', '.join(n for n in CALL_NEEDS if not setting(n))}")
    bad = 0
    for product, job in jobs.items():
        try:
            answer = job()
            bad += not answer
            print(f"{'OK   ' if answer else 'EMPTY'} {product}: {answer!r}")
        except Exception as e:
            bad += 1
            print(f"FAIL  {product}: {e!r}")
    print(f"All {len(jobs)} products answered." if not bad else f"{bad} of {len(jobs)} need a look.")


MONTH = 30 * 86400  # fonts, pictures and sounds. Their addresses carry a version, so a corrected one is fetched at once


class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, kind="application/json", keep=0):
        """keep: how many seconds a browser may use its copy without asking. After that, an unchanged file is not sent again."""
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        if self.command == "GET" and code == 200:
            tag = f'"{hashlib.sha1(body).hexdigest()[:16]}"'
            same = tag in (self.headers.get("If-None-Match") or "").replace("W/", "")
            self.send_response(304 if same else 200)
            self.send_header("ETag", tag)
            self.send_header("Cache-Control", f"public, max-age={keep}" if keep else "no-cache")
            if same:
                return self.end_headers()
            if kind.startswith(("text", "application")) and "gzip" in (self.headers.get("Accept-Encoding") or ""):
                body = gzip.compress(body, 6)
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
        else:
            self.send_response(code)
        self.send_header("Content-Type", kind + ("; charset=utf-8" if kind.startswith(("text", "app")) else ""))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def args(self):
        q = parse_qs(urlparse(self.path).query)
        return q.get("lang", ["kn"])[0], q.get("id", [""])[0]

    def do_GET(self):
        path, (lang, tid) = urlparse(self.path).path, self.args()
        text = parse_qs(urlparse(self.path).query).get("text", [""])[0]
        if path == "/mcp":  # the connector has no stream to open, and the protocol asks for 405
            self.send_response(405)
            self.send_header("Allow", "POST")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        if path in FILES:
            name, kind = FILES[path]
            return self.send(200, (ROOT / "static" / name).read_bytes(), kind, 0 if path == "/" else MONTH)
        if path == "/ui":
            return self.send(200, ui(self.known("")))
        if path == "/lesson" and lang in LANGS:
            return self.send(200, lesson(lang, self.known(lang)) | {"calls": can_call() or ("setup" if LOCAL else False)})  # on your own computer the call can be seen before it is set up
        if path.startswith("/call/") and path.endswith("/url") and can_call():
            return self.call()
        if path == "/sound" and lang in LANGS and readable(text, lang) and len(split(text)) <= 12:
            try:
                return self.send(200, sound(lang, text, self.visitor()), "audio/wav", MONTH)
            except Exception as e:
                print("Sound failed:", e, flush=True)
                return self.send(502, {"error": "Sound is unavailable right now"})
        if path == "/test" and LOCAL:
            return self.send(200, (ROOT / "static/test.html").read_bytes(), "text/html")
        if path == "/state" and lang in LANGS and LOCAL:
            return self.send(200, {"trials": trials(lang), "results": load(lang, "verbatim"),
                                   "summary": summary(lang, "verbatim")})
        self.send(404, {"error": "Not found"})

    def call(self):
        if not self.headers.get("X-Streetscript"):  # another site's page cannot add this, so it cannot start calls here
            return self.send(403, {"error": "Calls start on the page"})
        if not allowed("call", self.visitor()):
            return self.send(429, {"error": "Today's calls are used up"})
        try:
            self.send(200, voice_agent())
        except Exception as e:
            print("Call failed:", e if isinstance(e, CallError) else type(e).__name__, flush=True)
            self.send(502, {"error": "The call did not connect"})

    def mcp(self):
        """The connector for Sarvam Cowork."""
        try:
            size = int(self.headers.get("Content-Length", 0))
            msg = json.loads(self.rfile.read(size)) if 0 < size < 100_000 else None
        except ValueError:
            return self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Not JSON"}})
        out = connector.answer(msg)
        self.send(200, out) if out else self.send(202, b"")

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        lang, tid = self.args()
        path = urlparse(self.path).path
        if path == "/mcp":
            return self.mcp()
        if path == "/check":
            return self.check(lang)
        if path == "/photo":
            return self.photo(lang)
        if path == "/say":
            return self.say(lang)
        if path != "/clip" or not LOCAL:
            return self.send(404, {"error": "Not found"})
        trial = next((t for t in trials(lang) if t["id"] == tid), None) if lang in LANGS else None
        size = int(self.headers.get("Content-Length", 0))
        if not trial or not 44 < size < 2_000_000:
            return self.send(400, {"error": "Unknown clip, or the recording is empty or too long"})
        wav = self.rfile.read(size)
        clip = ROOT / "clips" / lang / f"{tid}.wav"
        clip.parent.mkdir(parents=True, exist_ok=True)
        clip.write_bytes(wav)
        try:
            row = judge(trial, lang, "verbatim", wav)
        except Exception as e:
            return self.send(502, {"error": str(e)})
        self.send(200, {"row": row, "summary": summary(lang, "verbatim")})

    def known(self, lang):
        k = parse_qs(urlparse(self.path).query).get("from", ["en"])[0]
        return k if k in KNOWN and BASE.get(k) != BASE.get(lang, 0) else "en"

    def visitor(self):
        """Cloudflare, in front of Render, writes this address itself. A visitor can put anything in X-Forwarded-For."""
        return (self.headers.get("CF-Connecting-IP") or self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[-1]).strip()

    def body(self, most):
        size = int(self.headers.get("Content-Length", 0))
        return self.rfile.read(size) if 44 < size < most else None

    def check(self, lang):
        q = parse_qs(urlparse(self.path).query)
        sign, also = q.get("sign", [""])[0], q.get("also", [""])[0]
        wav = self.body(400_000)
        if lang not in LANGS or not readable(sign, lang) or len(split(sign)) > 12 or not wav:
            return self.send(400, {"error": "Unknown sign, or the recording is empty or too long"})
        try:
            self.send(200, check_reading(lang, sign, [also] if re.fullmatch(r"[A-Za-z ]{2,30}", also) else [], wav, self.visitor(), self.known(lang)))
        except (ValueError, wave.Error, EOFError):
            self.send(400, {"error": "The recording could not be read"})
        except Exception as e:
            print("Check failed:", e, flush=True)
            self.send(502, {"error": "Listening is unavailable right now"})

    def say(self, lang):
        wav = self.body(400_000)
        if lang not in LANGS or not wav:
            return self.send(400, {"error": "The recording is empty or too long"})
        try:
            self.send(200, say_word(lang, self.known(lang), wav, self.visitor()))
        except (ValueError, wave.Error, EOFError):
            self.send(400, {"error": "The recording could not be read"})
        except Exception as e:
            print("Dictate failed:", e, flush=True)
            self.send(502, {"error": "Your word could not be written down right now"})

    def photo(self, lang):
        jpg = self.body(4_000_000)
        if lang not in LANGS or not jpg or jpg[:3] != b"\xff\xd8\xff":
            return self.send(400, {"error": "Send one JPEG photo under 4 MB"})
        try:
            self.send(200, read_photo(lang, self.known(lang), jpg, self.visitor()))
        except Exception as e:
            print("Photo failed:", e, flush=True)
            self.send(502, {"error": "The photo could not be read right now"})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    api_key()
    if sys.argv[1:2] == ["rerun"]:
        lang, mode = (sys.argv[2:4] + ["kn", "translit"][len(sys.argv[2:4]):])
        if lang not in LANGS or mode not in MODES:
            sys.exit(f"Use: python app.py rerun {'|'.join(LANGS)} {'|'.join(MODES)}")
        for t in trials(lang):
            clip = ROOT / "clips" / lang / f"{t['id']}.wav"
            if clip.exists():
                r = judge(t, lang, mode, clip.read_bytes())
                print(f"{t['kind']:8} say {t['say']:14} heard {r['transcript']!r:24} accepted={r['accepted']}")
        print(json.dumps(summary(lang, mode), indent=1))
    elif sys.argv[1:2] == ["sounds"]:
        for lang in LANGS:
            for text in sounds(lang):
                try:
                    print(lang, text, len(sound(lang, text)), "bytes")
                except Exception as e:
                    sys.exit(f"Stopped at {text}: {e}")
        print("Done. Listen to a few, then commit static/sounds.")
    elif sys.argv[1:2] == ["check"]:
        check_products()
    elif sys.argv[1:2] == ["translate"]:
        for code in [c for c in KNOWN if c != "en"]:
            try:
                left = translate_ui(code)
            except Exception as e:
                sys.exit(f"Stopped at {KNOWN[code]}: {e}\nWhat was done is saved. Run the same command again to carry on.")
            print(f"{KNOWN[code]:10} {len(UI) - len(left)} of {len(UI)} lines" + (f", still in English: {', '.join(left)}" if left else ""))
        print("Done. Ask a fluent reader to check static/ui, then commit it.")
    else:
        port = int(os.environ.get("PORT", 8000))
        print(f"Open http://localhost:{port}")
        ThreadingHTTPServer((HOST, port), Handler).serve_forever()
