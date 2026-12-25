import array, io, math, random, sys, unittest, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import check_reading, has_voice
from lessons import LANGS, WORDS, describe_all, lesson, readable, words_in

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

if __name__ == "__main__":
    unittest.main()
