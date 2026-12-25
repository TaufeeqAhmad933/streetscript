import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from script_rules import fold, heard, romanise
WORDS = json.loads((ROOT / "words.json").read_text(encoding="utf-8"))

class Rules(unittest.TestCase):
    def test_romanise(self):
        self.assertEqual(romanise("ಬಸ್"), "bas")
        self.assertEqual(romanise("మెట్రో"), "metroo")
    def test_every_sign_accepts_itself(self):
        for w in WORDS:
            for lang in ("kn", "te", "hi"):
                ok = [w[lang], *w["also"]]
                for said in ok:
                    self.assertTrue(heard(said, ok), (said, ok))
    def test_every_wrong_word_is_rejected(self):
        for w in WORDS:
            for lang in ("kn", "te", "hi"):
                self.assertFalse(heard(w["wrong"], [w[lang], *w["also"]]), w)
    def test_wrong_words_in_native_script(self):
        for sign, wrong in (("bus", "ಬಾರ್"), ("tea", "ಟಿವಿ"), ("coffee", "ಕಾಪಿ"), ("mall", "ಮಿಲ್"),
                            ("metro", "ಮೀಟರ್"), ("doctor", "ಟ್ರಾಕ್ಟರ್"), ("park", "ಪ್ಯಾಕ್"), ("gate", "ಗೇಮ್")):
            w = next(w for w in WORDS if w["id"] == sign)
            self.assertFalse(heard(wrong, [w["kn"], *w["also"]]), (sign, wrong))
    def test_wrong_words_in_hindi(self):
        for sign, wrong in (("bus", "बार"), ("bank", "बाइक"), ("bank", "बैक"), ("tea", "टीवी"), ("coffee", "कॉपी"), ("mall", "मिल"),
                            ("metro", "मीटर"), ("doctor", "ट्रैक्टर"), ("park", "पैक"), ("gate", "गेम"), ("mobile", "मॉडल")):
            w = next(w for w in WORDS if w["id"] == sign)
            self.assertFalse(heard(wrong, [w["hi"], *w["also"]]), (sign, wrong))
    def test_spelling_variants(self):
        self.assertTrue(heard("ಬಸ್ಸು.", ["ಬಸ್"]))
        self.assertTrue(heard("ಹೋಟಲ್", ["ಹೋಟೆಲ್"]))
        self.assertTrue(heard("bus bus", ["bus"]))
    def test_silence_and_mixed(self):
        self.assertFalse(heard("", ["bus"]))
        self.assertFalse(heard("bar bus", ["bus"]))

if __name__ == "__main__":
    unittest.main()
