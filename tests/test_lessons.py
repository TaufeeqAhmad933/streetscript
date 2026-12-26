import array, io, json, math, random, re, sys, tempfile, unittest, wave
from unittest import mock
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
from app import check_reading, has_voice, same_word
from lessons import BASE, KNOWN, LANGS, UI, UNSEEN, WORDS, bridge_word, describe_all, lesson, readable, spoken, words_in
from script_rules import fold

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
            return "\n".join("X " + (t.replace("{n}", "") if "challenge" in t else t) for t in text.split("\n"))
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

if __name__ == "__main__":
    unittest.main()
