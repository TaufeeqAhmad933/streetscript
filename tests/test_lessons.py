import array, io, json, math, random, re, sys, tempfile, threading, time, unittest, urllib.error, urllib.request, wave
from http.server import ThreadingHTTPServer
from unittest import mock
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app, connector
from app import check_reading, has_voice, same_word
from lessons import BASE, KNOWN, LANGS, UI, UNSEEN, WORDS, bridge_word, describe_all, lay_out, lesson, readable, split, spoken, words_in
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
    def test_tamil_and_punjabi_are_written_their_own_way(self):
        for sign, ta, pa in (("బస్", "பஸ்", "ਬਸ"), ("ఆటో", "ஆட்டோ", "ਆਟੋ"), ("హోటల్", "ஹோட்டல்", "ਹੋਟਲ"), ("టికెట్", "டிக்கெட்", "ਟਿਕੇਟ"),
                             ("స్టేషన్", "ஸ்டேஷன்", "ਸਟੇ\u0a36ਨ"), ("ఫోన్", "ஃபோன்", "ਫੋਨ"), ("మందుల", "மந்துல", "ਮੰਦੁਲ"), ("పుస్తకం", "புஸ்தக்கம்", "ਪੁਸਤਕੰ")):
            self.assertEqual((bridge_word(sign, "ta"), bridge_word(sign, "pa")), (ta, pa))
        self.assertEqual(bridge_word("गेट", "ta"), "கேட்")
        self.assertEqual(bridge_word("बस", "te"), "బస్")
    def test_close_sounds_are_not_called_the_same(self):
        close = lambda lang, known: {k[-1] for k, d in lesson(lang, known)["symbols"].items() if d["closest"]}
        self.assertEqual(close("te", "hi"), set("ెొై"))
        self.assertEqual(close("hi", "te"), set("ऑॉै"))
        self.assertEqual(close("te", "ta"), set("గబడ"))  # Tamil has one letter for each of these pairs
        self.assertEqual(close("te", "pa"), close("te", "hi"))
        self.assertEqual(close("te", "kn") | close("kn", "te") | close("te", "ml") | close("kn", "ml"), set())
    def test_tamil_and_punjabi_readers_get_whole_lessons(self):
        for known in ("ta", "pa"):
            for lang in LANGS:
                data = lesson(lang, known)
                self.assertEqual((data["lang"], data["from"], len(data["rounds"]), len(data["unseen"]["signs"])), (lang, known, 25, 6))
                for r in data["rounds"] + data["unseen"]["signs"]:
                    self.assertEqual("".join(r["parts"]), r["sign"])
                    self.assertTrue(readable(r["sign"], lang), (lang, r["sign"]))
                    self.assertTrue(all(p in data["symbols"] for p in r["parts"]), (lang, known, r["id"]))
                for sym, d in data["symbols"].items():
                    self.assertTrue(d["sound"] and d["knownSays"] and d["note"], (lang, known, sym))
                    self.assertTrue(readable(d["knownNow"], known), (lang, known, sym))
                    self.assertEqual({ord(c) & ~0x7F for c in d["known"] if c != "\u25cc"}, {BASE[known]}, (lang, known, sym))
    def test_a_script_that_is_not_taught_is_refused_clearly(self):
        """These are read by the learner, not taught. Before, lesson("ta") stopped at an unexplained KeyError: 41."""
        for lang in [k for k in KNOWN if k not in LANGS]:
            with self.assertRaisesRegex(ValueError, f"does not teach {KNOWN[lang]}"):
                lesson(lang)
    def test_a_sign_is_divided_the_way_it_is_read(self):
        """Reported on 28 December 2026: gate and hotel fell apart into loose symbols."""
        cut = lambda lang, known, wid: [(u["show"], u["known"]) for r in lesson(lang, known)["rounds"] if r["id"] == wid for u in r["units"]]
        self.assertEqual(cut("te", "en", "gate"), [("గే", "gey"), ("ట్", "t")])
        self.assertEqual(cut("te", "en", "hotel"), [("హో", "hoh"), ("ట", "ta"), ("ల్", "l")])
        self.assertEqual(cut("te", "hi", "hotel"), [("హో", "हो"), ("ట", "ट"), ("ల్", "ल")])
        self.assertEqual(cut("te", "ta", "station"), [("స్టే", "ஸ்டே"), ("ష", "ஷ"), ("న్", "ன்")])
        self.assertEqual(cut("te", "en", "metro"), [("మె", "me"), ("ట్రో", "troh")])
        self.assertEqual(cut("kn", "en", "hotel"), [("ಹೋ", "hoh"), ("ಟೆ", "te"), ("ಲ್", "l")])
        self.assertEqual(cut("hi", "en", "hotel"), [("हो", "hoh"), ("ट", "ta"), ("ल", "l")])
        for lang in LANGS:
            for known in KNOWN:
                if BASE.get(known) != BASE[lang]:
                    for r in lesson(lang, known)["rounds"]:
                        self.assertEqual("".join(u["show"] for u in r["units"]), "".join(r["parts"]))
                        self.assertEqual([i for u in r["units"] for i in u["at"]], list(range(len(r["parts"]))))
                        self.assertTrue(all(u["known"] and u["sound"] for u in r["units"]), (lang, known, r["id"]))
    def test_a_mark_is_shown_on_the_letter_it_has_on_this_sign(self):
        """The silent mark of గేట్ was shown on స, which is not on that sign."""
        card = lambda r, data, p: r["own"].get(p, data["symbols"][p])
        data = lesson("te")
        at = {r["id"]: r for r in data["rounds"]}
        self.assertEqual([card(at["gate"], data, p).get("now") for p in at["gate"]["parts"]], [None, "గే", None, "ట్"])
        self.assertEqual([card(at["hotel"], data, p).get("now") for p in at["hotel"]["parts"]], [None, "హో", None, None, "ల్"])
        for lang in LANGS:
            for known in KNOWN:
                if BASE.get(known) != BASE[lang]:
                    data = lesson(lang, known)
                    for r in data["rounds"]:
                        for p in r["parts"]:
                            self.assertIn(card(r, data, p).get("now") or p, r["sign"], (lang, known, r["id"], p))
        self.assertIn("ట్", lay_out("గేట్", {"్": {"now": "స్"}}, "hi")["own"]["్"]["now"])  # and so in a photo with several words
    def test_both_halves_of_a_card_say_the_same_for_an_english_reader(self):
        """Reported on 28 December 2026: the card for ऑटो had "oh" on one side and टो on the other."""
        for lang in LANGS:
            data = lesson(lang)
            for d in [*data["symbols"].values(), *(o for r in data["rounds"] for o in r["own"].values())]:
                if d.get("now") and d["sound"] != "silent":
                    self.assertEqual(d["knownNow"], d["nowSays"])
        auto = next(r for r in lesson("hi")["rounds"] if r["id"] == "auto")
        card = auto["own"].get("ो") or lesson("hi")["symbols"]["ो"]
        self.assertEqual((card["now"], card["knownNow"], card["knownSays"]), ("टो", "toh", "oh, as in go"))
    def test_a_dot_below_turns_j_into_z(self):
        pizza = next(r for r in lesson("hi")["rounds"] if r["id"] == "pizza")
        self.assertEqual([u["sound"] for u in pizza["units"]], ["pi", "zzaa"])
        card = pizza["own"].get("ज़") or lesson("hi")["symbols"]["ज़"]
        self.assertEqual((card["sound"], card["knownSays"]), ("z", "as in zoo"))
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
        self.assertEqual(spoken("ప్రియ", "te", "ta"), [("ప్రియ", "ப்ரிய")])  # written down in Telugu, because Tamil would hide a b or a p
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

class Connector(unittest.TestCase):
    """What Sarvam Cowork gets when it asks for a plan."""
    ask = staticmethod(lambda method, **params: connector.answer({"jsonrpc": "2.0", "id": 7, "method": method, "params": params}))
    def test_it_says_what_it_can_do(self):
        self.assertEqual(self.ask("initialize", protocolVersion="2025-03-26")["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual([t["name"] for t in self.ask("tools/list")["result"]["tools"]], ["plan_signs"])
        self.assertIsNone(connector.answer({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertIn("error", self.ask("tools/call", name="other"))
        for bad in (None, [], {}, {"jsonrpc": "2.0", "id": 1}):
            self.assertIn("error", connector.answer(bad))
    def test_a_plan_teaches_every_letter_once_and_starts_easy(self):
        for reader in KNOWN.values():
            if reader == "Telugu":
                continue
            made = self.ask("tools/call", name="plan_signs", arguments={"signs": ["మెడికల్స్", "టీ", "Cafe"], "language": "Telugu", "reader": reader})["result"]["structuredContent"]
            self.assertEqual([s["sign"] for s in made["signs"]], ["టీ", "మెడికల్స్"])
            letters = [x["letter"] for s in made["signs"] for x in s["new_letters"]]
            self.assertEqual(len(letters), len(set(letters)))
            self.assertEqual(made["letters_in_all"], len(letters))
            self.assertEqual(made["not_readable"], ["Cafe"])
    def test_a_wrong_question_gets_a_reason(self):
        for given in ({}, {"signs": ["టీ"], "language": "French"}, {"signs": "టీ", "language": "Telugu"}, {"signs": ["टी"], "language": "Hindi", "reader": "Marathi"}):
            self.assertTrue(self.ask("tools/call", name="plan_signs", arguments=given)["result"]["isError"])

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
    def test_the_connector_takes_posts_and_offers_no_stream(self):
        code, head, body = self.get("/mcp", Accept="text/event-stream")
        self.assertEqual((code, head["Allow"], body), (405, "POST", b""))  # a 404 here makes some clients report a failed connection
        def post(msg):
            r = urllib.request.Request(f"http://127.0.0.1:{self.server.server_port}/mcp", json.dumps(msg).encode(), {"Content-Type": "application/json"})
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r) as a:
                return a.status, a.headers["Content-Type"], a.read()
        ask = lambda method, **params: {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        code, kind, body = post(ask("initialize", protocolVersion="2025-06-18"))
        self.assertEqual((code, kind), (200, "application/json; charset=utf-8"))
        self.assertEqual(json.loads(body)["result"]["serverInfo"]["name"], "streetscript")
        self.assertEqual(json.loads(post(ask("tools/list"))[2])["result"]["tools"][0]["name"], "plan_signs")
        made = json.loads(post(ask("tools/call", name="plan_signs", arguments={"signs": ["టీ", "మెడికల్స్", "బస్ స్టాప్"], "language": "Telugu", "reader": "Hindi"}))[2])["result"]
        self.assertEqual(made["structuredContent"]["letters_in_all"], 15)
        self.assertEqual(post({"jsonrpc": "2.0", "method": "notifications/initialized"})[::2], (202, b""))
        self.assertEqual(self.get("/mcp-other")[0], 404)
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
    def test_a_call_needs_our_agent_our_page_and_a_turn_left(self):
        url, mine = "/call/orgs/o/workspaces/w/apps/a/url", {"X_Streetscript": "1"}
        ids = dict.fromkeys(app.CALL_NEEDS, "x")
        with mock.patch.dict(app.os.environ, dict.fromkeys(app.CALL_NEEDS, "")):
            self.assertEqual(self.get(url, **mine)[0], 404)
            self.assertEqual(json.loads(self.get("/lesson?lang=te")[2])["calls"], "setup")  # on your own computer it can be seen
            with mock.patch.object(app, "LOCAL", False):
                self.assertFalse(json.loads(self.get("/lesson?lang=te")[2])["calls"])
        with mock.patch.dict(app.os.environ, ids), mock.patch.object(app, "voice_agent", return_value={"url": "wss://apps.sarvam.ai/x", "reference_id": "r"}) as made:
            self.assertEqual(self.get(url)[0], 403)
            self.assertEqual(self.get(url, **mine)[0], 200)
            with mock.patch.object(app, "allowed", return_value=False):
                self.assertEqual(self.get(url, **mine)[0], 429)
            self.assertEqual(made.call_count, 1)
    def failed_call(self, answer):
        """What the server's log and the page get when Sarvam gives this answer."""
        secret = {**dict(zip(app.CALL_IDS, ("org-77", "space-88", "agent-99"))), "SARVAM_VOICE_KEY": "sk_private_1"}
        with mock.patch.dict(app.os.environ, secret), mock.patch.object(app.urllib.request, "urlopen", side_effect=[answer]), mock.patch("builtins.print") as log:
            code, page = self.direct("/call/orgs/o/workspaces/w/apps/a/url")
        said = " ".join(str(a) for c in log.call_args_list for a in c.args)
        for private in ("org-77", "space-88", "agent-99", "sk_private_1", "token", "9876543210", "ravi@example.com"):
            self.assertNotIn(private, said + page)
        self.assertEqual((code, json.loads(page)), (502, {"error": "The call did not connect"}))
        return said
    def direct(self, path):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port)
        c.request("GET", path, headers={"X-Streetscript": "1"})
        r = c.getresponse()
        try:
            return r.status, r.read().decode()
        finally:
            c.close()
    def test_a_failed_call_says_why_in_the_log_and_nothing_private(self):
        refused = lambda code, body: urllib.error.HTTPError("https://apps.sarvam.ai/orgs/org-77?token=1", code, "No", {}, io.BytesIO(body))
        long = json.dumps({"error": {"code": "invalid_api_key", "message": "sk_private_1 of ravi@example.com, 9876543210, at org-77"}}).encode()
        self.assertEqual(self.failed_call(refused(401, long)), "Call failed: Sarvam returned 401 (invalid_api_key). Check SARVAM_VOICE_KEY. It starts with sk_samvaad_")
        self.assertIn("saved version", self.failed_call(refused(404, b"agent-99 of ravi@example.com")))
        for odd in (b'{"error": {"code": "sk_private_1"}}', b'{"error": {"code": "agent-99"}}', b'{"error": "token"}', b"[]", b"\xff"):
            self.assertEqual(self.failed_call(refused(500, odd)), "Call failed: Sarvam returned 500. Try again later")
        self.assertIn("TimeoutError", self.failed_call(urllib.error.URLError(TimeoutError("wss://apps.sarvam.ai/?token=1"))))
        self.assertIn("no address", self.failed_call(io.BytesIO(b'{"detail": "agent-99"}')))
        self.assertIn("no usable answer", self.failed_call(io.BytesIO(b"<html>token")))
    def test_an_address_that_is_not_at_sarvam_is_refused_and_only_its_host_is_logged(self):
        for url, host in (("wss://voice.sarvam.ai/live?token=1", "voice.sarvam.ai"), ("wss://apps.sarvam.ai.evil.example/token", "apps.sarvam.ai.evil.example"),
                          ("wss://token@evil.example/", "an unknown place"), ("https://apps.sarvam.ai/token", "an unknown place")):
            self.assertIn(f"The address is at {host}, not", self.failed_call(io.BytesIO(json.dumps({"url": url, "reference_id": "r"}).encode())))
    def test_the_check_command_does_not_print_the_address_of_a_call(self):
        ids = dict.fromkeys(app.CALL_NEEDS, "x")
        with mock.patch.dict(app.os.environ, ids), mock.patch.object(app, "voice_agent", return_value={"url": "wss://apps.sarvam.ai/private-1?token=2", "reference_id": "r"}), \
             mock.patch.object(app, "bulbul", side_effect=RuntimeError("off")), mock.patch.object(app, "call", side_effect=RuntimeError("off")), mock.patch("builtins.print") as out:
            app.check_products()
        said = " ".join(str(a) for c in out.call_args_list for a in c.args)
        self.assertIn("OK    Voice Agents", said)
        self.assertNotIn("private-1", said); self.assertNotIn("token", said)
    def test_a_misheard_sign_keeps_its_real_name(self):
        with mock.patch.object(app, "saaras", return_value=("గేమ్", 0.3)):
            self.assertEqual(check_reading("te", "గేట్", [], clip(6000), "test")["sounds"], "game")
    def test_our_own_words_keep_their_english_name(self):
        with mock.patch.object(app, "document_ai", return_value="టీ బస్"), mock.patch.object(app, "prism", side_effect=lambda w, l, m, k: m), \
             mock.patch.object(app, "sarvam_105b", return_value={"టీ": ("", "टी", "चाय का प्याला")}):
            self.assertEqual([w["english"] for w in app.read_photo("te", "en", b"", "test")["words"]], ["tea", "bus"])
    def test_the_photo_note_says_how_long_it_is_kept(self):
        for code in KNOWN:
            self.assertIn("45", app.ui(code)["ph_priv"], code)


class SoftLetters(unittest.TestCase):
    """త and ట are different letters, so an English reader must not get the same card for both."""

    def test_soft_and_hard_letters_have_their_own_cards(self):
        for lang, soft, hard in (("te", "తద", "టడ"), ("kn", "ತದ", "ಟಡ"), ("hi", "तद", "टड")):
            for a, b in zip(soft, hard):
                cards = {}
                for sign in (a, b):
                    describe_all(sign, cards, "en")
                with self.subTest(lang=lang, soft=a, hard=b):
                    self.assertIn("softer", cards[a]["knownSays"])
                    self.assertIn("teeth", cards[a]["note"])
                    self.assertNotIn("softer", cards[b]["knownSays"])
                    self.assertNotEqual(cards[a]["note"], cards[b]["note"])


if __name__ == "__main__":
    unittest.main()
