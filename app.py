"""Streetscript listening test: can Saaras tell a right reading of a sign from a wrong one?

  python app.py                      record clips at http://localhost:8000
  python app.py rerun kn translit    send the saved clips again in another Saaras mode
"""
import json, os, random, sys, time, urllib.error, urllib.request, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from script_rules import heard

ROOT = Path(__file__).parent
WORDS = json.loads((ROOT / "words.json").read_text(encoding="utf-8"))
URL = os.environ.get("SARVAM_URL", "https://api.sarvam.ai/speech-to-text")
MODES = ("verbatim", "translit", "transcribe", "codemix")
LANGS = ("kn", "te")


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


def saaras(wav, lang, mode):
    """The expected word is never sent, so Saaras cannot be nudged towards it."""
    b = uuid.uuid4().hex
    fields = {"model": "saaras:v4", "mode": mode, "language_code": lang + "-IN"}
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                    for k, v in fields.items())
    body += (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="clip.wav"\r\n'
             "Content-Type: audio/wav\r\n\r\n").encode() + wav + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(URL, body, {"api-subscription-key": api_key(),
                                 "Content-Type": "multipart/form-data; boundary=" + b})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r).get("transcript") or "", round(time.time() - t, 2)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Sarvam returned {e.code}: {e.read().decode(errors='replace')[:300]}")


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
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def args(self):
        q = parse_qs(urlparse(self.path).query)
        return q.get("lang", ["kn"])[0], q.get("id", [""])[0]

    def do_GET(self):
        path, (lang, _) = urlparse(self.path).path, self.args()
        if path == "/":
            return self.send(200, (ROOT / "static/index.html").read_bytes(), "text/html")
        if path == "/state" and lang in LANGS:
            return self.send(200, {"trials": trials(lang), "results": load(lang, "verbatim"),
                                   "summary": summary(lang, "verbatim")})
        self.send(404, {"error": "Not found"})

    def do_POST(self):
        lang, tid = self.args()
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
    else:
        port = int(os.environ.get("PORT", 8000))
        print(f"Open http://localhost:{port}")
        ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
