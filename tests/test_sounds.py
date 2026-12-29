"""The sound claims that plan_signs makes. See docs/sounds.md for where each one comes from."""
import itertools, json, random, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import connector
from lessons import BASE, KNOWN, LANGS, UNSEEN, WORDS, lay_out, readable, split
from phonetics import APPROXIMATE, EXACT, NONE, iso, match, say

DEMO = ["బస్ స్టాప్", "పాఠశాల", "హోటల్", "ఆసుపత్రి"]
OLD = {"language", "reader", "letters_in_all", "signs", "not_readable"}


def cards(signs, language, reader):
    made = connector.plan(signs if isinstance(signs, list) else [signs], language, reader)
    return made, {x["letter"]: x for s in made["signs"] for x in s["new_letters"]}


class Demonstration(unittest.TestCase):
    """The four signs that we showed in Cowork."""
    READ = {"బస్": ("bas", "bas"), "స్టాప్": ("staap", "sṭāp"), "పాఠశాల": ("paathashaala", "pāṭhaśāla"), "హోటల్": ("hohtal", "hōṭal"), "ఆసుపత్రి": ("aasupatri", "āsupatri")}

    def test_they_are_read_the_same_whoever_asks(self):
        for reader in ("Hindi", "Kannada", "English", "Tamil"):
            made, _ = cards(DEMO, "Telugu", reader)
            self.assertEqual({s["sign"]: (s["sounds_like"], s["iso15919"]) for s in made["signs"]}, self.READ)
            self.assertEqual(made["letters_in_all"], 17)

    def test_every_letter_has_its_twin(self):
        twins = {"Hindi": "ब स स् स्ट स्टा प ठ श ल ह हो ट आ सु त त्र त्रि", "Kannada": "ಬ ಸ ಸ್ ಸ್ಟ ಸ್ಟಾ ಪ ಠ ಶ ಲ ಹ ಹೋ ಟ ಆ ಸು ತ ತ್ರ ತ್ರಿ"}
        for reader, line in twins.items():
            made, _ = cards(DEMO, "Telugu", reader)
            self.assertEqual([x["like"] for s in made["signs"] for x in s["new_letters"]], line.split())
            self.assertEqual({x["match"] for s in made["signs"] for x in s["new_letters"]}, {EXACT})

    def test_the_last_a_of_school_is_kept(self):
        hindi, _ = cards("పాఠశాల", "Telugu", "Hindi")
        self.assertEqual([x["says"] for x in hindi["signs"][0]["syllables"]], ["paa", "tha", "shaa", "la"])
        self.assertIn("Hindi would usually drop it", hindi["signs"][0]["notes"][0])
        kannada, _ = cards("పాఠశాల", "Telugu", "Kannada")
        self.assertNotIn("drop", " ".join(kannada["signs"][0]["notes"]) + kannada["built_in_a"])

    def test_hospital_ends_in_one_cluster(self):
        made, c = cards("ఆసుపత్రి", "Telugu", "Hindi")
        self.assertEqual(made["signs"][0]["syllables"][-1], {"written": "త్రి", "like": "त्रि", "says": "tri"})
        self.assertIn("త + ర = త్ర", c["◌్ర"]["orthography"])
        self.assertEqual(c["◌్ర"]["kind"], "joined consonant")


class Sounds(unittest.TestCase):
    def level(self, sign, letter, language, reader):
        return cards(sign, language, reader)[1][letter]["match"]

    def test_sh_is_not_turned_into_s(self):
        for sign, letter, language, reader, like in (("శాల", "శ", "Telugu", "Kannada", "ಶ"), ("శాల", "శ", "Telugu", "Hindi", "श"), ("ಶಾಲೆ", "ಶ", "Kannada", "Telugu", "శ"), ("ಶಾಲೆ", "ಶ", "Kannada", "Hindi", "श")):
            card = cards(sign, language, reader)[1][letter]
            self.assertEqual((card["match"], card["like"], card["sounds"]), (EXACT, like, "sh"))
            self.assertFalse(set("సಸस") & set(json.dumps(card, ensure_ascii=False)), card)  # it never speaks of s

    def test_same_place_in_the_script_is_not_always_the_same_sound(self):
        for sign, letter, language, reader, want in (
                ("కౌంటర్", "◌ౌ", "Telugu", "Hindi", APPROXIMATE), ("కౌంటర్", "◌ౌ", "Telugu", "Kannada", APPROXIMATE),
                ("సైకిల్", "◌ై", "Telugu", "Hindi", APPROXIMATE), ("సైకిల్", "◌ై", "Telugu", "Kannada", APPROXIMATE), ("ఐస్", "ఐ", "Telugu", "Kannada", APPROXIMATE), ("ಐಸ್", "ಐ", "Kannada", "Telugu", APPROXIMATE),
                ("మెట్రో", "◌ె", "Telugu", "Hindi", APPROXIMATE), ("మెట్రో", "◌ె", "Telugu", "Kannada", EXACT), ("మెట్రో", "◌ో", "Telugu", "Hindi", EXACT),
                ("భాష", "ష", "Telugu", "Hindi", APPROXIMATE), ("భాష", "ష", "Telugu", "Kannada", APPROXIMATE),
                ("చాయ్", "చ", "Telugu", "Hindi", APPROXIMATE), ("ಚಹಾ", "ಚ", "Kannada", "Hindi", EXACT), ("डाक", "ड", "Hindi", "Telugu", EXACT),
                ("पेड़", "ड़", "Hindi", "Telugu", APPROXIMATE), ("मौसम", "◌ौ", "Hindi", "Kannada", APPROXIMATE)):
            self.assertEqual(self.level(sign, letter, language, reader), want, (sign, letter, reader))

    def test_hindi_has_no_curled_l(self):
        for sign, letter, language in (("కళ", "ళ", "Telugu"), ("ಕಳೆ", "ಳ", "Kannada")):
            card = cards(sign, language, "Hindi")[1][letter]
            self.assertEqual((card["match"], card["like"]), (NONE, "ल"))
            self.assertNotIn("ळ", json.dumps(cards(sign, language, "Hindi")[0], ensure_ascii=False))
        self.assertEqual(self.level("కళ", "ళ", "Telugu", "Kannada"), EXACT)

    def test_letters_that_english_spells_alike_are_told_apart(self):
        for sign in ("టత", "ఠథ", "డద", "ణన", "శష"):
            _, c = cards(sign, "Telugu", "Hindi")
            a, b = c.values()
            self.assertNotEqual(a["pronunciation"], b["pronunciation"], sign)
            self.assertNotEqual(iso(sign[0]), iso(sign[1]), sign)

    def test_nothing_is_called_exact_for_a_reader_we_have_not_compared(self):
        for reader in ("Marathi", "Gujarati", "Bengali", "Malayalam", "Odia", "Tamil", "Punjabi"):
            self.assertNotIn(EXACT, {x["match"] for x in cards(DEMO + ["కళ", "దుకాణం"], "Telugu", reader)[1].values()}, reader)


class Marks(unittest.TestCase):
    def test_the_vowel_remover_takes_only_the_vowel(self):
        _, c = cards("బస్", "Telugu", "Hindi")
        self.assertIn("స is sa, స్ is only s", c["◌్"]["pronunciation"])
        self.assertEqual((c["◌్"]["kind"], c["◌్"]["sounds"]), ("vowel remover", "silent"))
        self.assertIn("ends in the consonant", cards("హోటల్", "Telugu", "Kannada")[0]["signs"][0]["notes"][0])

    def test_vowel_signs_replace_the_built_in_a(self):
        for sign, letter, said, long_or_short in (("కా", "◌ా", "kaa", "long"), ("కి", "◌ి", "ki", "short"), ("కీ", "◌ీ", "kee", "long"), ("కు", "◌ు", "ku", "short"), ("కూ", "◌ూ", "koo", "long"),
                                                  ("కె", "◌ె", "ke", "short"), ("కే", "◌ే", "kay", "long"), ("కొ", "◌ొ", "ko", "short"), ("కో", "◌ో", "koh", "long")):
            made, c = cards(sign + "ట", "Telugu", "Hindi")
            self.assertEqual(made["signs"][0]["syllables"][0]["says"], said)
            self.assertIn(long_or_short, c[letter]["pronunciation"])
            self.assertIn(f"క + {letter} = {sign}", c[letter]["orthography"])

    def test_the_nasal_mark_follows_its_place(self):
        for word, said in (("దుకాణం", "dukaanam"), ("పాఠం", "paatham"), ("పంపు", "pampu"), ("బ్యాంక్", "byaank"), ("కౌంటర్", "kauntar"), ("ಬೆಂಗಳೂರು", "bengalooru"), ("में", "mayn")):
            self.assertEqual(say(word), said)
        made, c = cards("దుకాణం", "Telugu", "Hindi")
        self.assertEqual((c["◌ం"]["match"], c["◌ం"]["sounds"], made["signs"][0]["syllables"][-1]["says"]), (APPROXIMATE, "m", "nam"))
        self.assertEqual(cards("బ్యాంక్", "Telugu", "Hindi")[1]["◌ం"]["match"], EXACT)
        self.assertIn("The last mark is said as m.", cards(["బ్యాంక్", "దుకాణం"], "Telugu", "Hindi")[0]["signs"][1]["notes"])  # also when the mark was met before

    def test_the_nasal_mark_is_m_before_the_letters_our_sources_name(self):
        for word, said in (("సంస్థ", "samstha"), ("సింహం", "simham")):
            for reader in ("Hindi", "Kannada", "English"):
                made, c = cards(word, "Telugu", reader)
                self.assertEqual(made["signs"][0]["sounds_like"], said)
                self.assertEqual((c["◌ం"]["match"], c["◌ం"]["sounds"]), (APPROXIMATE, "m"), (word, reader))
                self.assertIn("m", made["signs"][0]["syllables"][0]["says"])
        for after in "రలవశషసహ":
            self.assertEqual(say("సం" + after), "sam" + say(after))

    def test_the_nasal_mark_is_not_always_m(self):
        for word, said in (("మంచం", "mancham"), ("కుండ", "kunda"), ("అంతం", "antam"), ("అంగడి", "angadi"), ("బ్యాంక్", "byaank")):
            self.assertEqual(say(word), said)
        self.assertEqual(cards("కుండ", "Telugu", "Hindi")[1]["◌ం"]["match"], EXACT)

    def test_what_no_source_says_is_called_unconfirmed(self):
        for word, language, reader in (("సంయుక్త", "Telugu", "Hindi"), ("ಸಂಸ್ಥೆ", "Kannada", "Hindi"), ("ಸಿಂಹ", "Kannada", "Telugu"), ("संस्था", "Hindi", "Telugu")):
            made, c = cards(word, language, reader)
            card = next(x for x in c.values() if x["kind"] == "nasal mark")
            self.assertEqual(card["match"], APPROXIMATE)
            for text in (card["match_reason"], card["pronunciation"], " ".join(made["signs"][0]["notes"])):
                self.assertIn("not been confirmed", text, word)

    def test_hindi_letters_follow_hindi(self):
        for word, said in (("ऋषि", "rishi"), ("कृषि", "krishi"), ("ज्ञान", "gyaan"), ("बस", "bas")):
            self.assertEqual(say(word), said)
        self.assertIn("One pair of letters", " ".join(cards("జ్ఞానం", "Telugu", "Hindi")[0]["signs"][0]["notes"]))

    def test_r_before_a_letter(self):
        for word, language, spelled in (("वर्क", "Hindi", "varka"), ("ವರ್ಕ್", "Kannada", "vark"), ("వర్క్", "Telugu", "vark")):
            self.assertEqual(cards(word, language, "English")[0]["signs"][0]["iso15919"], spelled)
        self.assertIn("said first", cards("ವರ್ಕ್", "Kannada", "Hindi")[1]["ರ್ಕ"]["orthography"])


class Answer(unittest.TestCase):
    def test_everything_that_was_there_is_still_there(self):
        made, c = cards(DEMO, "Telugu", "Hindi")
        self.assertLessEqual(OLD, set(made))
        for s in made["signs"]:
            self.assertLessEqual({"sign", "sounds_like", "new_letters"}, set(s))
        for x in c.values():
            self.assertLessEqual({"letter", "like", "sounds", "tip"}, set(x))
        self.assertEqual(connector.TOOL["name"], "plan_signs")
        self.assertEqual(connector.TOOL["inputSchema"]["required"], ["signs", "language"])
        self.assertEqual(set(connector.TOOL["inputSchema"]["properties"]), {"signs", "language", "reader"})

    def test_the_text_carries_the_same_distinctions(self):
        made, c = cards(["కళ", "కౌంటర్", "బస్"], "Telugu", "Hindi")
        text = connector.as_text(made)
        for x in c.values():
            self.assertIn(f"{x['letter']}: like {x['like']}. Match: {x['match']}. {x['match_reason']}", text)
            self.assertIn(x["pronunciation"], text)
        self.assertIn(made["guidance"], text)

    def test_a_vowel_that_some_scripts_cannot_write_in_one_letter(self):
        for reader, twin in (("ta", "க்ரு"), ("pa", "ਕ੍ਰੁ")):  # this used to stop the tool, and a photo lesson
            self.assertEqual(lay_out("కృష్ణ", {}, reader)["units"][0]["known"], twin)
            self.assertEqual(cards("కృష్ణ", "Telugu", KNOWN[reader])[1]["◌ృ"]["match"], APPROXIMATE)

    def test_an_example_comes_from_its_own_sign(self):
        for order in itertools.permutations(["ಬೆಂಗಳೂರು", "ಶಾಲೆ"]):
            self.assertEqual(cards(list(order), "Kannada", "Hindi")[1]["◌ೆ"]["like"], "ले")

    def test_no_sign_breaks_it(self):
        rng, tried = random.Random(4), 0
        words = {l: [w[l] for w in WORDS + UNSEEN] for l in LANGS}
        for lang in LANGS:
            block = [chr(BASE[lang] + i) for i in range(0x80)]
            for _ in range(1500):
                w = "".join(rng.choices(block, k=rng.randint(1, 7)))
                if readable(w, lang):
                    words[lang].append(w)
        for lang, reader in itertools.product(LANGS, KNOWN):
            if BASE.get(reader) == BASE[lang]:
                continue
            for w in words[lang]:
                made = connector.plan([w], LANGS[lang], KNOWN[reader])
                for s in made["signs"]:
                    tried += 1
                    self.assertEqual("".join(x["written"] for x in s["syllables"]), s["sign"])
                    self.assertEqual(len(s["new_letters"]), len(set(split(s["sign"]))))
                    for x in s["new_letters"]:
                        self.assertIn(x["match"], (EXACT, APPROXIMATE, NONE))
                        self.assertTrue(all(x[k] for k in ("like", "sounds", "tip", "kind", "match_reason", "pronunciation", "orthography")), (w, reader, x))
        self.assertGreater(tried, 2000)
        self.assertEqual(connector.plan(["బ\u0c49"], "Telugu", "Hindi")["not_readable"], ["బ\u0c49"])  # a character that Telugu does not have


if __name__ == "__main__":
    unittest.main()
