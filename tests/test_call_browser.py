"""The practice call in a real Chrome, with the real Voice Agents SDK in static/voice-agents.js.

Only Sarvam is played by this file: the address of a call, and the other end of the line. So this shows that our side
behaves. It does not show that Sarvam accepts our agent or key. Only a real call can.

It needs Chrome and "pip install playwright". The app itself needs neither, so without them these tests are skipped.
"""
import array, base64, json, math, sys, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

KEY, IDS = "private-voice-key", {"SARVAM_ORG_ID": "org-1", "SARVAM_WORKSPACE_ID": "space-1", "SARVAM_AGENT_ID": "agent-1"}
WATCH = """
window.test = {mics: [], sockets: [], asked: 0, micRule: null};
const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
navigator.mediaDevices.getUserMedia = async want => {
  const n = ++test.asked; if (test.micRule) await test.micRule(n);
  const s = await real(want); test.mics.push(...s.getTracks()); return s };
document.addEventListener("DOMContentLoaded", () => { const Real = window.WebSocket;
  window.WebSocket = class extends Real { constructor(...a) { super(...a); test.sockets.push(this) } close(code, why) { return super.close(code || 1000, why || "") } } });
test.later = ms => { const now = Date.now; Date.now = () => now() + ms };
"""


class Sarvam(BaseHTTPRequestHandler):
    wait, code, seen = 0, 200, []
    def do_GET(self):
        self.seen.append((self.path, self.headers["X-API-Key"]))
        time.sleep(self.wait)
        self.send_response(self.code); self.end_headers()
        self.wfile.write(json.dumps({"url": "wss://apps.sarvam.ai/live?token=once", "reference_id": "r"}).encode())
    def log_message(self, *a):
        pass


def tone(seconds):
    return base64.b64encode(array.array("h", [int(9000 * math.sin(i / 6)) for i in range(int(16000 * seconds))]).tobytes()).decode()


class Line:
    """Sarvam's end of one call. on_start is what it does once the page has said hello."""
    def __init__(self, on_start):
        self.on_start, self.heard, self.route = on_start, [], None
    def open(self, route):
        self.route = route
        route.on_message(self.message)
    def message(self, text):
        m = json.loads(text)
        self.heard.append(m)
        if m["type"] == "client.action.interaction_start":
            self.on_start(self)
    def send(self, kind, **more):
        self.route.send(json.dumps({"type": "server." + kind, "origin": "server", "timestamp": 1, **more}))
    def join(self):
        self.send("action.interaction_connected", interaction_id="i")
    def says(self, text, role="bot"):
        self.send("event.transcription", role=role, content=text)
    def sound(self, seconds):
        self.send("media.audio_chunk", status="pending", audio_base64=tone(seconds), format="audio/wav", sample_rate=16000)
    def voice(self):
        return sum(m["type"] == "client.media.audio_chunk" for m in self.heard)


@unittest.skipUnless(sync_playwright, "Playwright is not installed")
class Call(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.play = sync_playwright().start()
        cls.addClassCleanup(cls.play.stop)
        flags = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--no-proxy-server"]
        for browser in ({"channel": "chrome"}, {}):
            try:
                cls.chrome = cls.play.chromium.launch(args=flags, **browser)
                break
            except Exception:
                cls.chrome = None
        if not cls.chrome:
            raise unittest.SkipTest("Chrome is not installed")
        cls.addClassCleanup(cls.chrome.close)
        cls.servers = [ThreadingHTTPServer(("127.0.0.1", 0), h) for h in (app.Handler, Sarvam)]
        for s in cls.servers:
            threading.Thread(target=s.serve_forever, daemon=True).start()
            cls.addClassCleanup(s.server_close); cls.addClassCleanup(s.shutdown)
        ours = mock.patch.object(app, "CALL_API", f"http://127.0.0.1:{cls.servers[1].server_port}")
        keys = mock.patch.dict(app.os.environ, {**IDS, "SARVAM_VOICE_KEY": KEY, "NO_PROXY": "*", "no_proxy": "*"})
        for m in (ours, keys):
            m.start(); cls.addClassCleanup(m.stop)
    def setUp(self):
        Sarvam.wait, Sarvam.code = 0, 200
        Sarvam.seen.clear()
    def ring(self, on_start=Line.join, mic=None, who=0):
        """A learner who has not read any sign yet and has picked someone to call."""
        room = self.chrome.new_context(viewport={"width": 390, "height": 844})
        self.addCleanup(room.close)
        p, line = room.new_page(), Line(on_start)
        p.add_init_script(WATCH)
        p.route_web_socket("wss://apps.sarvam.ai/**", line.open)
        p.goto(f"http://localhost:{self.servers[0].server_port}/")
        p.wait_for_selector("h1")
        p.evaluate("""async () => { await load("te", "ta"); checks[lang] = {before: {right: [], said: true, at: 1}}; save(); go(home, 0) }""")
        p.click(".three button >> nth=2")
        p.wait_for_selector(".people")
        p.click(f".people button >> nth={who}")
        p.wait_for_selector(".boards")
        if mic:
            p.evaluate("rule => { test.micRule = eval(rule) }", mic)
        return p, line
    def answer(self, *a, **k):
        p, line = self.ring(*a, **k)
        p.click(".go")
        return p, line
    def until(self, p, text, wait=4000):
        p.wait_for_function("k => document.body.innerText.includes(t(k))", arg=text, timeout=wait)
    def shows(self, p, text):
        return p.evaluate("k => document.body.innerText.includes(t(k))", text)
    def state(self, p):
        """(microphones that are on, lines that are not closed)"""
        return tuple(p.evaluate("[test.mics.filter(m => m.readyState == 'live').length, test.sockets.filter(w => w.readyState < 2).length]"))

    def test_a_whole_call(self):
        def start(line):
            line.join(); line.sound(.3); line.says("What does the sign say?"); line.says("Hotel", "user"); line.send("system.ping", event_id="e")
        p, line = self.ring(start)
        sent, said = [], []
        p.on("request", lambda r: sent.append((r.url, r.headers)))
        p.on("console", lambda m: said.append(m.text))
        p.click(".go")
        self.until(p, "call_on")
        p.wait_for_timeout(700)
        first = line.heard[0]
        given = first["agent_variables"]
        self.assertEqual(sorted(given), ["caller", "hint_1", "hint_2", "hint_3", "language", "sign_1", "sign_2", "sign_3"])
        self.assertTrue(all(given.values()))
        self.assertIn("shopkeeper", given["caller"])
        self.assertEqual((given["sign_2"], given["hint_2"]), ("Market", "maa-rke-t"))
        self.assertEqual((given["language"], first["initial_language_name"]), ("Tamil", "Tamil"))
        self.assertGreater(line.voice(), 10)
        self.assertIn("client.system.pong", [m["type"] for m in line.heard])
        self.assertEqual(p.evaluate("[...document.querySelectorAll('.talk p span')].map(x => x.textContent)"), ["What does the sign say?", "Hotel"])
        self.assertEqual(Sarvam.seen, [("/orgs/org-1/workspaces/space-1/apps/agent-1/url?interaction_type=call", KEY)])
        self.assertNotIn(KEY, str(sent) + str(said) + p.content())
        self.assertNotIn("token=once", str(said))  # the SDK as published prints the address of every call
        p.click(".go")
        self.until(p, "call_done")
        p.wait_for_timeout(300)
        self.assertEqual(self.state(p), (0, 0))

    def test_everyone_to_talk_to_asks_about_their_own_signs(self):
        met = set()
        for who in range(6):
            p, _ = self.ring(who=who)
            signs = p.evaluate("[...document.querySelectorAll('.boards .sign')].map(x => x.textContent)")
            self.assertEqual(len(set(signs)), 3)
            self.assertFalse(p.query_selector(".help .tile"))  # the letters are shown only when asked for
            p.click(".boards button >> nth=1")
            self.assertEqual(p.evaluate("[...document.querySelectorAll('.help .tile span')].map(x => x.textContent).join('')"), signs[1])
            met.add(p.evaluate("app.querySelector('h1').textContent") + signs[0])
        self.assertEqual(len(met), 6)
        self.assertEqual(Sarvam.seen, [])  # looking costs nothing
    def test_without_an_agent_the_call_says_so(self):
        with mock.patch.dict(app.os.environ, dict.fromkeys(IDS, "")):
            p, _ = self.answer()
            p.wait_for_function("document.body.innerText.includes('docs/voice-agent.md')", timeout=2000)
    def test_a_call_counts_no_sign_as_read_and_leads_to_a_lesson(self):
        p, _ = self.answer()
        self.until(p, "call_on")
        p.click(".go")
        self.until(p, "call_done")
        self.assertEqual(p.evaluate("Object.keys(mine()).length"), 0)
        p.click(".go")
        p.wait_for_selector(".change")
        self.assertIn(p.evaluate("round.id"), ["shop", "market", "bakery"])

    def test_leaving_before_the_address_arrives_starts_nothing(self):
        Sarvam.wait = 1
        p, line = self.answer()
        p.wait_for_timeout(400)
        p.click("header button >> nth=0")
        p.wait_for_timeout(1800)
        self.assertEqual(len(Sarvam.seen), 1)  # it was asked for before the learner left
        self.assertEqual((self.state(p), line.voice(), p.evaluate("test.asked")), ((0, 0), 0, 1))  # 1 is the question before the call
    def test_leaving_while_the_microphone_starts_turns_it_off_again(self):
        p, line = self.answer(mic="n => new Promise(r => setTimeout(r, n > 1 ? 900 : 0))")
        p.wait_for_function("test.asked == 2")
        p.click("header button >> nth=0")
        p.wait_for_timeout(1600)
        self.assertEqual((self.state(p), line.voice()), ((0, 0), 0))
    def test_leaving_before_the_caller_joins_hangs_up(self):
        p, line = self.answer(lambda line: None)
        p.wait_for_function("test.mics.length == 2")
        p.click("header button >> nth=0")
        p.wait_for_timeout(600)
        heard = line.voice()
        p.wait_for_timeout(500)
        self.assertEqual((self.state(p), line.voice()), ((0, 0), heard))

    def test_an_open_line_is_not_yet_a_call(self):
        p, line = self.answer(lambda line: None)
        p.wait_for_timeout(1200)
        self.assertEqual(p.evaluate("test.sockets[0].readyState"), 1)
        self.assertTrue(self.shows(p, "call_wait")); self.assertFalse(self.shows(p, "call_on"))
        p.evaluate("test.later(20000)")
        self.until(p, "call_fail")
        p.wait_for_timeout(300)
        self.assertEqual(self.state(p), (0, 0))
        self.assertFalse(self.shows(p, "call_done"))
    def test_a_line_that_closes_too_early_is_a_failed_call_and_can_be_tried_again(self):
        tries = []
        def start(line):
            tries.append(1)
            line.join() if len(tries) > 1 else line.route.close(code=1008, reason="no")
        p, _ = self.answer(start)
        self.until(p, "call_fail")
        self.assertFalse(self.shows(p, "call_done"))
        p.click(".go")
        self.until(p, "call_on")
        self.assertFalse(self.shows(p, "call_fail"))
        self.assertEqual(self.state(p), (1, 1))
    def test_a_refused_address_is_a_failed_call(self):
        Sarvam.code = 401
        with mock.patch("builtins.print"):
            p, _ = self.answer()
            self.until(p, "call_fail")
        self.assertEqual(self.state(p), (0, 0))
    def test_no_calls_left_says_so(self):
        with mock.patch.object(app, "allowed", return_value=False):
            p, _ = self.answer()
            self.until(p, "call_limit")

    def test_a_microphone_that_does_not_start_ends_the_call_and_says_so(self):
        p, line = self.answer(mic="async n => { if (n > 1) throw new DOMException('busy', 'NotReadableError') }")
        self.until(p, "call_mic")
        p.wait_for_timeout(300)
        self.assertFalse(self.shows(p, "call_on"))
        self.assertEqual((self.state(p), line.voice()), ((0, 0), 0))
    def test_a_microphone_that_never_answers_is_not_a_call(self):
        p, _ = self.answer(mic="n => n > 1 && new Promise(() => {})")
        p.wait_for_timeout(800)
        self.assertTrue(self.shows(p, "call_wait")); self.assertFalse(self.shows(p, "call_on"))
        p.evaluate("test.later(20000)")
        self.until(p, "call_mic")
        self.assertEqual(self.state(p), (0, 0))
    def test_a_refused_microphone_costs_nothing(self):
        p, _ = self.answer(mic="async () => { throw new DOMException('no', 'NotAllowedError') }")
        self.until(p, "call_mic")
        self.assertEqual(Sarvam.seen, [])

    def goodbye(self, line_closes):
        p, line = self.answer()
        self.until(p, "call_on")
        for _ in range(5):
            line.sound(.4)
        line.send("action.interaction_end")
        if line_closes:
            line.route.close(code=1000, reason="")
        return p, line, time.time()
    def test_the_goodbye_is_heard_to_its_end(self):
        for line_closes in (False, True):
            p, line, began = self.goodbye(line_closes)
            p.wait_for_timeout(1200)
            self.assertFalse(self.shows(p, "call_done"))
            self.assertEqual(self.state(p)[0], 0)  # the microphone is off as soon as the caller hangs up
            self.until(p, "call_done", 6000)
            self.assertGreater(time.time() - began, 1.9)  # two seconds were sent
            p.wait_for_timeout(300)
            self.assertEqual(self.state(p), (0, 0))
    def test_the_learner_can_still_cut_the_goodbye_short(self):
        p, _, began = self.goodbye(False)
        p.click(".go")
        self.until(p, "call_done")
        self.assertLess(time.time() - began, 1.5)

    def test_no_line_of_the_talk_replaces_another(self):
        lines = ["I can see the hotel now.", "I can see a bus too.", "I can see a bus too. What is next?", "Yes", "Yes"]
        p, line = self.answer()
        self.until(p, "call_on")
        for x in lines:
            line.says(x)
        line.says("Bus", "user"); line.says("Bus stop", "user")
        p.wait_for_function("document.querySelectorAll('.talk p').length > 6", timeout=3000)
        self.assertEqual(p.evaluate("[...document.querySelectorAll('.talk p')].map(x => x.className + x.lastChild.textContent)"), [*lines, "mineBus", "mineBus stop"])

    def page(self, lang, known, read=()):
        room = self.chrome.new_context(viewport={"width": 1366, "height": 768})
        self.addCleanup(room.close)
        p = room.new_page()
        p.goto(f"http://localhost:{self.servers[0].server_port}/")
        p.wait_for_selector("h1")
        p.evaluate("""async ([l, f, read]) => { await load(l, f); for (const i of read) mine()[i] = {aloud: true, first: true};
                      checks[lang] = {before: {right: [], said: true, at: 1}}; save(); go(home, 0) }""", [lang, known, list(read)])
        return p
    def cards(self, p):
        out = []
        while p.query_selector(".change"):
            out.append(p.evaluate("document.querySelector('.new').textContent"))
            p.click(".go")
            p.wait_for_timeout(150)
        return out
    def test_a_word_from_a_photo_is_taught_with_its_own_letters(self):
        """Reported on 28 December 2026: the ring was on स्टे of स्टेशनरी, and the card showed the क्ट of डॉक्टर."""
        for lang, word, known in (("hi", "स्टेशनरी", "en"), ("hi", "स्टेशनरी", "te"), ("te", "స్టేషనరీ", "en"), ("te", "స్టేషనరీ", "hi"), ("kn", "ಸ್ಟೇಷನರಿ", "ta")):
            symbols = {}
            words = [{"sign": w, **app.lay_out(w, symbols, known), "english": "stationery", "meaning": "", "familiar": True, "known": "x"} for w in ("మెట్రో" if lang == "te" else "ಮೆಟ್ರೋ" if lang == "kn" else "मेट्रो", word)]
            p = self.page(lang, known)
            answer = json.dumps({"status": "ok", "words": words, "symbols": symbols})
            p.route("**/photo?*", lambda r: r.fulfill(body=answer, content_type="application/json"))
            p.evaluate("go(photo)")
            p.click(".dado .alt >> nth=0")
            p.wait_for_selector(".found")
            p.evaluate("s => open(found.find(r => r.sign == s))", word)
            seen = self.cards(p)
            self.assertGreater(len(seen), 4)
            for card in seen:
                self.assertIn(card, word, (lang, known))
            self.assertIn(word[:3], seen)
    def test_letters_from_earlier_signs_are_named_and_can_be_seen_again(self):
        p = self.page("hi", "en", ("tea", "auto", "bus"))
        p.evaluate("open(L.rounds.find(r => r.id == 'lab'))")
        old = lambda: p.evaluate("[...document.querySelectorAll('.earlier button')].map(b => b.textContent)")
        self.assertEqual(old(), ["बfrom Bus"])
        self.assertEqual(self.cards(p), ["ल", "लै"])
        self.assertEqual(old(), ["बfrom Bus"])  # and once more when the sign is read
        p.click(".earlier button")
        p.wait_for_selector(".change")
        self.assertEqual(p.evaluate("document.querySelector('.new').textContent"), "ब")
        p.click(".go")
        p.wait_for_function("!document.querySelector('.change')")
        self.assertEqual(old(), ["बfrom Bus"])
        self.assertEqual(p.evaluate("Object.keys(mine()).length"), 3)
    def test_the_street_leads_to_a_call_and_to_who_made_this(self):
        p = self.page("te", "en")
        self.assertEqual(len(p.query_selector_all("#below .people button")), 6)
        self.assertFalse(p.query_selector("footer, .maker"))  # these belong to the first screen only
        p.click("header .back")
        p.wait_for_selector(".reads")
        self.assertEqual(p.evaluate("document.documentElement.lang + app.querySelector('h2').textContent"), "enWhat can you already read?")
        self.assertFalse(p.query_selector("#below .people"))
        self.assertEqual(p.evaluate("[...document.querySelectorAll('.links a')].map(a => a.href)"),
                         ["https://www.linkedin.com/in/taufeeqahmadshaik", "https://github.com/TaufeeqAhmad933", "https://taufeeqahmad933.github.io/My-Portfolio"])
        self.assertTrue(p.evaluate("[...document.querySelectorAll('#below a')].every(a => a.rel == 'noopener')"))
        p.click("header button")  # back to the street, with everything still there
        p.wait_for_selector("#below .people")
        p.click("#below .people button >> nth=2")
        p.wait_for_selector(".boards")
        self.assertEqual(p.evaluate("document.getElementById('below').childNodes.length"), 0)  # only under the first screen and the street
    def test_the_first_screen_shows_every_script_and_says_its_words(self):
        for still in (False, True):
            room = self.chrome.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce" if still else "no-preference")
            self.addCleanup(room.close)
            p, asked = room.new_page(), []
            p.on("request", lambda r: "/sound" in r.url and asked.append(r.url))
            p.goto(f"http://localhost:{self.servers[0].server_port}/")
            p.wait_for_selector(".shop3")
            told = "[...document.querySelectorAll('.shop3')].map(s => s.classList.contains('told') ? 1 : 0).join('')"
            self.assertEqual(p.evaluate("[...document.querySelectorAll('.shop3 b')].map(b => b.textContent)"), ["Hindi", "Kannada", "Telugu"])
            if still:
                p.wait_for_timeout(3300)
                self.assertEqual((p.evaluate(told), p.query_selector(".opening")), ("000", None))
            else:
                p.wait_for_function(told + " == '100'", timeout=5000)  # each sign turns by itself once
                p.wait_for_function(told + " == '010'", timeout=5000)
            self.assertEqual(asked, [])  # and in silence
            p.click(".s-school")
            p.wait_for_timeout(2500)
            self.assertEqual(p.evaluate(told), "001")  # a press stops the rest, and the sign stays turned
            self.assertIn("lang=te", asked[0])
            p.click(".s-school")
            self.assertEqual((p.evaluate(told), len(asked)), ("000", 1))
    def test_the_street_goes_back_to_the_first_screen_in_every_language(self):
        for known in app.KNOWN:
            p = self.page("te" if known != "te" else "hi", known, ("tea",))
            p.click("header .back")
            p.wait_for_selector(".maker")
            self.assertIn("Who made this", p.inner_text("#below"))
            p.click("header button")
            p.wait_for_selector(".street")
            self.assertEqual(p.evaluate("[from, Object.keys(mine()).length, !!document.querySelector('footer')]"), [known, 1, False])
    def test_no_call_lasts_more_than_two_minutes(self):
        p, _ = self.answer()
        self.until(p, "call_on")
        p.evaluate("test.later(121000)")
        self.until(p, "call_done")
        p.wait_for_timeout(300)
        self.assertEqual(self.state(p), (0, 0))


if __name__ == "__main__":
    unittest.main()
