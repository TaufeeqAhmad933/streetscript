"""Streetscript: learn to read street signs in a script you don't know.

  python app.py                      the lesson at http://localhost:8000, the listening test at /test
  python app.py sounds               make every sound the lessons need, once
  python app.py rerun kn translit    send saved test clips again in another Saaras mode
"""
import array, base64, difflib, io, json, math, os, random, re, sys, threading, time, urllib.error, urllib.request, uuid, wave
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from lessons import KNOWN, LANGS, bridge_word, describe_all, key, lesson, readable, sounds, split, words_in
from script_rules import fold, friendly, heard

ROOT = Path(__file__).parent
WORDS = json.loads((ROOT / "words.json").read_text(encoding="utf-8"))
URL = os.environ.get("SARVAM_URL", "https://api.sarvam.ai/speech-to-text")
MODES = ("verbatim", "translit", "transcribe", "codemix")
API = os.environ.get("SARVAM_API", "https://api.sarvam.ai")
TTS_URL = os.environ.get("SARVAM_TTS_URL", "https://api.sarvam.ai/text-to-speech")
HOST = os.environ.get("HOST", "127.0.0.1")
LOCAL = HOST in ("127.0.0.1", "localhost")
FILES = {"/": ("lesson.html", "text/html"), "/fonts/ui.woff2": ("fonts/ui.woff2", "font/woff2"),
         "/fonts/sign-te.woff2": ("fonts/sign-te.woff2", "font/woff2"),
         "/fonts/sign-hi.woff2": ("fonts/sign-hi.woff2", "font/woff2"), **{f"/sample-{c}.jpg": (f"sample-{c}.jpg", "image/jpeg") for c in LANGS},
         "/fonts/sign-kn.woff2": ("fonts/sign-kn.woff2", "font/woff2")}
# action: (for everyone, for one visitor) per day.
LIMITS = {"listen": (500, 80), "photo": (120, 10), "sound": (400, 80)}  # keeps a public link from spending all the credits


def api_key():
    if os.environ.get("SARVAM_API_KEY"):
        return os.environ["SARVAM_API_KEY"].strip()
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("SARVAM_API_KEY="):
                return line.split("=", 1)[1].strip().strip("\"'")
    sys.exit("Add your key first: copy .env.example to .env and paste it after SARVAM_API_KEY=")


def trials(lang):
    out = []
    for w in WORDS:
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
           "english: the English word, only if the sign is an English word written in this script. Otherwise empty.\n"
           f"twin: the {own} word that sounds almost the same and means the same, in {own} script. Names count. Otherwise empty.\n"
           "meaning: what it means in plain English, 4 words at most. For a name, say what it names. If unsure, empty.\n\n"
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


def bulbul(text, lang):
    out = call(TTS_URL, json.dumps({"text": text, "language_code": lang + "-IN", "model": "bulbul:v4-flash",
                                    "pace": 0.9, "speech_sample_rate": 24000}).encode(), "application/json")
    return base64.b64decode(out["audios"][0])


sound_lock = threading.Lock()


def sound(lang, text, visitor=None):
    """One stored clip. It is made the first time and never paid for again."""
    path = ROOT / "static" / "sounds" / lang / f"{key(text)}.wav"
    with sound_lock:
        if not path.exists():
            if visitor and text not in sounds(lang) and not allowed("sound", visitor):
                raise RuntimeError("Today's limit for new sounds is used up")
            data = bulbul(text, lang)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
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


def check_reading(lang, sign, also, wav, visitor):
    if not has_voice(wav):
        return {"status": "quiet"}
    if not allowed("listen", visitor):
        return {"status": "limit"}
    text, secs = saaras(wav, lang, "verbatim")
    if not fold(text):
        return {"status": "quiet"}
    known = next((w["also"] for w in WORDS if w[lang] == sign), [])
    return {"status": "right" if heard(text, [sign, *known, *also]) else "wrong", "sounds": friendly(text), "seconds": secs}


def read_photo(lang, known, jpg, visitor):
    """A photo becomes a set of small lessons, one for each word on the sign."""
    if not allowed("photo", visitor):
        return {"status": "limit"}
    text = document_ai(jpg, lang)
    words = words_in(text, lang)
    if not words:
        return {"status": "none"}
    try:
        meanings = sarvam_105b(words, text, lang, known)
    except Exception as e:  # the lesson still works without meanings
        print("Meanings failed:", e, flush=True)
        meanings = {}
    symbols, out = {}, []
    for w in words:
        english, twin, meaning = meanings.get(w, ("", "", ""))
        twin = twin if known != "en" and same_word(w, twin, known) else ""
        out.append({"sign": w, "parts": describe_all(w, symbols, known), "english": english, "meaning": meaning,
                    "familiar": bool(english or twin),  # the learner knows this word already, only the letters are new
                    "known": twin or (bridge_word(w, known) if english and known != "en" else english)})
    return {"status": "ok", "words": out, "symbols": symbols}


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


class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, kind="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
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
        if path in FILES:
            name, kind = FILES[path]
            return self.send(200, (ROOT / "static" / name).read_bytes(), kind)
        if path == "/lesson" and lang in LANGS:
            return self.send(200, lesson(lang, self.known(lang)))
        if path == "/sound" and lang in LANGS and readable(text, lang) and len(split(text)) <= 12:
            try:
                return self.send(200, sound(lang, text, self.visitor()), "audio/wav")
            except Exception as e:
                print("Sound failed:", e, flush=True)
                return self.send(502, {"error": "Sound is unavailable right now"})
        if path == "/test" and LOCAL:
            return self.send(200, (ROOT / "static/test.html").read_bytes(), "text/html")
        if path == "/state" and lang in LANGS and LOCAL:
            return self.send(200, {"trials": trials(lang), "results": load(lang, "verbatim"),
                                   "summary": summary(lang, "verbatim")})
        self.send(404, {"error": "Not found"})

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        lang, tid = self.args()
        path = urlparse(self.path).path
        if path == "/check":
            return self.check(lang)
        if path == "/photo":
            return self.photo(lang)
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
        return k if k in KNOWN and k != lang else "en"

    def visitor(self):
        return self.headers.get("X-Forwarded-For", self.client_address[0]).split(",")[0].strip()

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
            self.send(200, check_reading(lang, sign, [also] if re.fullmatch(r"[A-Za-z ]{2,30}", also) else [], wav, self.visitor()))
        except (ValueError, wave.Error, EOFError):
            self.send(400, {"error": "The recording could not be read"})
        except Exception as e:
            print("Check failed:", e, flush=True)
            self.send(502, {"error": "Listening is unavailable right now"})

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
    else:
        port = int(os.environ.get("PORT", 8000))
        print(f"Open http://localhost:{port}")
        ThreadingHTTPServer((HOST, port), Handler).serve_forever()
