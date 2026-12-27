import array, io, json, math, random, re, sys, tempfile, threading, time, unittest, urllib.error, urllib.request, wave
from http.server import ThreadingHTTPServer
from unittest import mock
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
from app import check_reading, has_voice, same_word
from lessons import BASE, KNOWN, LANGS, UI, UNSEEN, WORDS, bridge_word, describe_all, lesson, readable, split, spoken, words_in
from script_rules import fold, slips

def clip(level, seconds=1.0, noise=0):
    rng = random.Random(1)
    n = 16000
    pcm = array.array("h", [int(rng.gauss(0, noise)) for _ in range(n // 2)] +
                      [int(level * math.sin(i / 8) + rng.gauss(0, noise)) for i in range(int(n * seconds))])
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(n); w.writeframes(pcm.tobytes())
    return out.getvalue()

class Lessons(unittest.TestCase):
    def test_every_symbol_a_sign_needs_is_explained(self):
        for lang in LANGS:
            data = lesson(lang)
            for r in data["rounds"]:
                self.assertEqual("".join(r["parts"]), r["sign"])
                self.assertTrue(all(data["symbols"][p]["sound"] for p in r["parts"]))
    def test_starts_with_tea_and_covers_all_words(self):
        for lang in LANGS:
            rounds = lesson(lang)["rounds"]
            self.assertEqual([r["id"] for r in rounds[:3]], ["tea", "auto", "bus"])
            self.assertEqual(len(rounds[0]["parts"]), 2)
            self.assertEqual({r["id"] for r in rounds}, {w["id"] for w in WORDS})
    def test_choices_are_four_different_words_with_the_answer(self):
        for lang in LANGS:
            for r in lesson(lang)["rounds"]:
                self.assertEqual(len(set(r["choices"])), 4)
                self.assertIn(r["answer"], r["choices"])
    def test_every_symbol_is_taught_from_something_already_known(self):
        """The whole idea of Streetscript: known to unknown. No symbol may appear without that link."""
        for lang in LANGS:
            for known in KNOWN:
                if BASE.get(known) == BASE[lang]:
                    continue  # the same letters, so there is nothing new to read
                data = lesson(lang, known)
                for sym, d in data["symbols"].items():
                    self.assertTrue(d["known"] and d["knownNow"], (lang, known, sym))
                    self.assertNotEqual(d["knownNow"], d.get("now") or sym)
                    if known != "en":
                        self.assertTrue(readable(d["knownNow"], known), (lang, known, sym, d["knownNow"]))
                self.assertTrue(all(r["known"] for r in data["rounds"]))
    def test_bridged_words_keep_their_sound(self):
        self.assertEqual(bridge_word("టీ", "hi"), "टी")
        self.assertEqual(bridge_word("బస్", "hi"), "बस")
        self.assertEqual(bridge_word("ಮೆಟ್ರೋ", "te"), "మెట్రో")
        for w in WORDS:
            for a, b in (("te", "hi"), ("kn", "hi"), ("te", "kn"), ("kn", "te")):
                self.assertEqual(fold(bridge_word(w[a], b)), fold(w[a]), (w["id"], a, b))
    def test_close_sounds_are_not_called_the_same(self):
        close = lambda lang, known: {k[-1] for k, d in lesson(lang, known)["symbols"].items() if d["closest"]}
        self.assertEqual(close("te", "hi"), set("ెొై"))
        self.assertEqual(close("hi", "te"), set("ऑॉै"))
        self.assertEqual(close("te", "kn") | close("kn", "te") | close("te", "ml") | close("kn", "ml"), set())
    def test_answers_are_in_the_language_the_learner_reads(self):
        for lang in LANGS:
            for known in KNOWN:
                if known == "en" or BASE[known] == BASE[lang]:
                    continue
                data = lesson(lang, known)
                for r in data["rounds"] + data["unseen"]["signs"]:
                    self.assertEqual(len(set(r["choices"])), 4)
                    self.assertIn(r["answer"], r["choices"])
                    self.assertTrue(all(ord(c) >= 0x900 for w in r["choices"] for c in w), r["choices"])
                for d in data["symbols"].values():
                    self.assertNotIn("{", d["note"])
    def test_every_word_is_there_in_every_language(self):
        for w in WORDS + UNSEEN:
            for code, base in BASE.items():
                self.assertTrue(all(c in "\u200c\u200d" or base <= ord(c) < base + 0x80 for c in w[code]), (w["id"], code))
        self.assertEqual(len(WORDS), 25)
    def test_the_first_lessons_come_from_the_first_street(self):
        for lang in LANGS:
            self.assertEqual({r["id"] for r in lesson(lang)["rounds"][:15]}, {w["id"] for w in WORDS[:15]})
    def test_a_spoken_word_is_spelled_by_fixed_rules(self):
        self.assertEqual(spoken("तौफीक", "te", "hi"), [("తౌఫీక్", "तौफीक")])
        self.assertEqual(spoken("തൗഫീഖ്", "te", "ml"), [("తౌఫీఖ్", "തൗഫീഖ്")])
        self.assertEqual(spoken("রাহুল।", "kn", "bn"), [("ರಾಹುಲ್", "রাহুল")])
        self.assertEqual(spoken("ప్రియ", "te", "en"), [("ప్రియ", "Priya")])
        self.assertEqual(spoken("Taufeeq 24", "te", "hi"), [])
        self.assertEqual(len(spoken("एक दो तीन चार पाँच", "te", "hi")), 3)
    def test_unseen_signs_are_never_taught_but_can_be_read(self):
        for lang in LANGS:
            data = lesson(lang)
            taught = {r["sign"] for r in data["rounds"]}
            met = {p for r in data["rounds"][:data["unseen"]["after"]] for p in r["parts"]}
            self.assertLessEqual(data["unseen"]["after"], 7)
            for r in data["unseen"]["signs"]:
                self.assertNotIn(r["sign"], taught)
                self.assertLessEqual(set(r["parts"]), met, r["sign"])
                self.assertEqual(len(set(r["choices"])), 4)
    def test_twin_words_must_sound_alike(self):
        self.assertTrue(same_word("పుస్తకాలయం", "पुस्तकालय", "hi"))
        self.assertTrue(same_word("గణేష్", "गणेश", "hi"))
        self.assertFalse(same_word("పుస్తకాలయం", "किताबघर", "hi"))
        self.assertFalse(same_word("టీ", "tea", "hi"))
    def test_words_from_a_photo(self):
        text = "<h1>శ్రీ బాలాజీ మెడికల్స్</h1> Open 24 hours ౨౪ బస్\u200cస్టాప్ బస్"
        self.assertEqual(words_in(text, "te"), ["శ్రీ", "బాలాజీ", "మెడికల్స్", "బస్\u200cస్టాప్", "బస్"])
        self.assertEqual(words_in(text, "kn"), [])
        for w in words_in(text, "te"):
            into = {}
            self.assertTrue(all(into[p]["sound"] for p in describe_all(w, into)))
    def test_unknown_characters_are_never_guessed(self):
        self.assertFalse(readable("౨౪", "te"))
        self.assertFalse(readable("bus", "te"))
        self.assertFalse(readable("ీట", "te"))
    def test_silence_is_caught_before_saaras(self):
        self.assertFalse(has_voice(clip(0)))
        self.assertFalse(has_voice(clip(0, noise=60)))
        self.assertTrue(has_voice(clip(6000, 0.3, noise=60)))
        self.assertEqual(check_reading("te", "బస్", [], clip(0), "test")["status"], "quiet")

class Models(unittest.TestCase):
    """What the app does with an answer from Sarvam, tested with stand-in answers."""
    def test_prism_drops_what_it_does_not_agree_with(self):
        claims = {"టీ": ("tea", "", "a drink"), "బస్": ("boss", "", "")}
        says = {"answers": {"english_0": {"noul": 0.97}, "meaning_0": {"noul": 0.2}, "english_1": {"noul": 0.1}}}
        with mock.patch.object(app, "call", return_value=says):
            self.assertEqual(app.prism(["టీ", "బస్"], "te", claims, "en"), {"టీ": ("tea", "", ""), "బస్": ("", "", "")})
    def test_only_a_known_reason_is_shown(self):
        for said, reason in (("Blurry.", "blurry"), ("The photo is nice", ""), (None, "")):
            with mock.patch.object(app, "call", return_value={"choices": [{"message": {"content": said}}]}):
                self.assertEqual(app.gemma(b"x", "te"), reason)
        self.assertTrue(all("why_" + r in UI for r in app.REASONS))
    def test_a_translation_that_loses_a_blank_is_not_used(self):
        def fake(text, code):
            return "\n".join("X " + (t.replace("{n}", "") if "nobody taught you" in t else t) for t in text.split("\n"))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(app, "ROOT", Path(d)), mock.patch.object(app, "sarvam_translate", fake):
            (Path(d) / "static").mkdir()
            left = app.translate_ui("hi")
            self.assertIn("left_many", left)
            shown = app.ui("hi")
            self.assertEqual(shown["left_many"], UI["left_many"])
            self.assertEqual(shown["back"], "X Back")
            self.assertEqual(set(shown), set(UI))
            with mock.patch.object(app, "sarvam_translate", side_effect=lambda t, c: t) as again:
                app.translate_ui("hi")
                self.assertLess(sum(len(c.args[0]) for c in again.call_args_list), 400)  # finished lines are not sent again
    def test_saved_translations_are_complete_and_tidy(self):
        for code in KNOWN:
            path = Path(app.__file__).parent / "static" / "ui" / f"{code}.json"
            if code == "en" or not path.exists():
                continue
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual({k: v[0] for k, v in saved.items()}, UI, code)  # nothing falls back to English
            for k, (english, text) in saved.items():
                if english[-1] not in ".?!":
                    self.assertNotIn(text[-1], ".\u0964", (code, k))  # a button is not a sentence
            for sign_line, symbol_line in (("next_sign", "next_symbol"),):  # a sign and a symbol are two different things
                self.assertNotEqual(saved[sign_line][1], saved[symbol_line][1], code)
            self.assertEqual(len({saved["name_" + c][1] for c in KNOWN}), len(KNOWN), code)
    def test_saved_translations_keep_their_blanks(self):
        for path in (Path(app.__file__).parent / "static" / "ui").glob("*.json"):
            for k, (english, text) in json.loads(path.read_text(encoding="utf-8")).items():
                self.assertEqual(sorted(re.findall(r"\{\w+\}", english)), sorted(re.findall(r"\{\w+\}", text)), (path.name, k))

class Slips(unittest.TestCase):
    """Which letter was read wrong. A wrong answer here would teach the wrong thing, so silence is better than a guess."""
    def slip(self, sign, said):
        parts = split(sign)
        return [parts[i] for i in slips(parts, split(said))]
    def test_the_one_wrong_symbol_is_found(self):
        for sign, said, wrong in (("టీ", "బీ", "ట"), ("టీ", "టూ", "ీ"), ("బస్", "బార్", "స"), ("గేట్", "కేట్", "గ"), ("बस", "बार", "स"), ("ಕಾಫಿ", "ಕಾಪಿ", "ಫ")):
            self.assertEqual(self.slip(sign, said), [wrong], (sign, said))
    def test_nothing_is_blamed_when_it_is_not_clear(self):
        for sign, said in (("టీ", "బార్"), ("టీ", "టీవీ"), ("మెట్రో", "మీటర్"), ("బ్యాంక్", "బైక్"), ("టీ", ""), ("టీ", "టీ")):
            self.assertEqual(self.slip(sign, said), [], (sign, said))
    def test_a_wrong_reading_says_which_symbol(self):
        with mock.patch.object(app, "saaras", return_value=("బీ.", 0.3)):
            j = check_reading("te", "టీ", [], clip(6000), "test")
        self.assertEqual((j["status"], j["slips"]), ("wrong", [0]))

class Memory(unittest.TestCase):
    def test_every_challenge_symbol_can_be_practised_on_another_sign(self):
        for lang in LANGS:
            data = lesson(lang)
            early = {p for r in data["rounds"][:data["unseen"]["after"]] for p in r["parts"]}
            can = [r for r in data["rounds"] if set(r["parts"]) <= early]
            for r in data["unseen"]["signs"]:
                for p in r["parts"]:
                    self.assertTrue(any(p in c["parts"] for c in can), (lang, r["sign"], p))

class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close()
    def get(self, path, **headers):
        r = urllib.request.Request(f"http://127.0.0.1:{self.server.server_port}{path}", headers={k.replace("_", "-"): v for k, v in headers.items()})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r) as a:
                return a.status, a.headers, a.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, b""
    def test_an_unchanged_file_is_not_sent_again(self):
        for path in ("/", "/fonts/sign-te.woff2?v=1", "/lesson?lang=te&from=hi", "/share.jpg"):
            code, head, body = self.get(path)
            self.assertEqual(code, 200, path)
            self.assertTrue(body)
            self.assertEqual(self.get(path, If_None_Match=head["ETag"])[0], 304, path)
        self.assertIn("max-age", self.get("/fonts/ui.woff2")[1]["Cache-Control"])
        self.assertEqual(self.get("/")[1]["Cache-Control"], "no-cache")
    def test_a_faked_address_gets_no_extra_tries(self):
        seen = lambda **h: app.Handler.visitor(mock.Mock(headers=h, client_address=("10.0.0.1", 1)))
        self.assertEqual(seen(**{"CF-Connecting-IP": "1.1.1.1", "X-Forwarded-For": "9.9.9.9, 1.1.1.1"}), "1.1.1.1")
        self.assertEqual(seen(**{"X-Forwarded-For": "9.9.9.9, 1.1.1.1"}), "1.1.1.1")
        self.assertEqual(seen(), "10.0.0.1")
    def test_a_new_sound_never_holds_up_a_stored_one(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(app, "ROOT", Path(d)):
            slow, made = threading.Event(), []
            def bulbul(text, lang):
                made.append(text); slow.wait(5); return b"new"
            stored = Path(d) / "static/sounds/te" / (app.key("టీ") + ".wav")
            stored.parent.mkdir(parents=True); stored.write_bytes(b"old")
            with mock.patch.object(app, "bulbul", bulbul):
                both = [threading.Thread(target=app.sound, args=("te", "బస్")) for _ in range(2)]
                [t.start() for t in both]; time.sleep(0.1)
                self.assertEqual(app.sound("te", "టీ"), b"old")
                slow.set(); [t.join() for t in both]
                self.assertEqual(app.sound("te", "బస్"), b"new")
            self.assertEqual(made, ["బస్"])  # two people asked, one clip was paid for
    def test_our_own_words_keep_their_english_name(self):
        with mock.patch.object(app, "document_ai", return_value="టీ బస్"), mock.patch.object(app, "prism", side_effect=lambda w, l, m, k: m), \
             mock.patch.object(app, "sarvam_105b", return_value={"టీ": ("", "टी", "चाय का प्याला")}):
            self.assertEqual([w["english"] for w in app.read_photo("te", "en", b"", "test")["words"]], ["tea", "bus"])
    def test_the_photo_note_says_how_long_it_is_kept(self):
        for code in KNOWN:
            self.assertIn("45", app.ui(code)["ph_priv"], code)

if __name__ == "__main__":
    unittest.main()
