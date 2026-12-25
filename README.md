# Streetscript

Learn to read an Indian script you don't know, through the words and letters you already do.

**Try it: https://streetscript-oaji.onrender.com** (works best on a phone)

Built for the Sarvam Year-End Hackathon 2026. Track: Learn a New Skill. Version 3.0.

Move to a new city and the shop, bus and clinic signs can be unreadable, even though many of them say words you already know.

If you read Hindi, you already know that ट becomes टी. In Telugu, ట becomes టీ in the same way. Two symbols later you can read a tea stall sign: టీ is टी.

## Known to unknown

- **It starts with "What can you already read?"** English, Hindi, Telugu or Kannada.
- **Every new symbol comes from one you know.** Hindi readers see ट beside ట. English readers start from the sound, "t, as in tea".
- **The first signs are words you already say**, such as bus, tea, hotel and metro.
- **After you read a sign, both words are lined up**, piece by piece: టీ beside टी.
- **When two scripts only come close, it says so.** Hindi has no short "e", so मे is shown as the closest match for మె, not as the same sound.

A test fails if any symbol is taught without a link to something the learner already knows.

## Can you really read it?

Knowing 15 signs by heart is not reading. So six signs, such as సేల్ (sale) and బోట్ (boat), are never taught.

- The learner sees them at the start.
- After at most seven lessons, every symbol in them has been met inside other signs. The learner then tries to read all six.
- Wrong choices sound close, such as "gate" for "game". No answers are shown before the end.

Add `/?test` to the address to make the learner try all six at the start too. A test checks that these signs never appear in a lesson and use only symbols already taught.

## What it does

- **Your street starts as bare boards.** Each sign is painted in when you can read it.
- **Telugu, Kannada and Hindi**, with 15 everyday signs in each. Every sign teaches only the symbols you have not met yet.
- **Read aloud, then tap the meaning.** The tap decides, because speech recognition can make mistakes. After a wrong reading, the app says what it sounded like.
- **Photograph a sign you pass every day.** Words you already know when you hear them come first, then the new ones.
- Every sign can also be done without a microphone.

## How it uses Sarvam

| Product | Job | Where in `app.py` |
| --- | --- | --- |
| Saaras v4 | Hears the learner read a sign | `saaras()` |
| Bulbul v4 Flash | Says each symbol and word. Each clip is made once and stored | `bulbul()` |
| Document AI | Reads the words in a photo of a sign | `document_ai()` |
| Sarvam 105B Conversations | Explains what each word on the photo means, and gives the same word in your language if there is one | `sarvam_105b()` |

    photo of a sign -> Document AI -> fixed rules split each word into symbols -> lesson
                                   -> Sarvam 105B gives the meaning and the twin word
                                      (kept only if fixed rules agree the two words sound alike)
    learner reads aloud -> silence check -> Saaras -> fixed rules compare the sounds

Spellings, sounds and links between scripts come from fixed rules in `script_rules.py` and `lessons.py`, so no model can invent one. If a word has a character the rules do not cover, it is left out.

## Can Saaras hear a wrong reading?

The lesson depends on this, so it was tested first.

- 15 signs read correctly, 15 read as a similar wrong word (such as "bar" for "bus"), and 2 silent clips.
- Saaras v4 transcribes each clip in verbatim mode. It is never told the expected word.
- Fixed rules turn the transcript into sounds and compare it with the sign. No language model decides.
- Go: at least 13 of 15 right readings accepted and at least 14 of 15 wrong ones caught.

### Results, 25 December 2026, one speaker

| Script | Right readings accepted | Wrong readings caught | Raw data |
| --- | --- | --- | --- |
| Telugu | 15 of 15 | 15 of 15 | [te-verbatim.json](results/te-verbatim.json) |
| Kannada | 15 of 15 | 15 of 15 | Not published yet |

- Decision: go. Speech can help check a learner.
- Saaras answered in 0.33 seconds on average (Telugu clips).
- Both silent Telugu clips came back as "ఆ", so silence has to be detected separately.

## Versions

- **3.0** Checks reading with six signs the app never teaches, before and after the lessons.
- **2.0** Teaches every symbol through a script or sound the learner already knows.
- **1.0** Lessons in Telugu, Kannada and Hindi, reading aloud, and photos of signs.

## Run it

Needs Python 3.9 or newer and a [Sarvam API key](https://docs.sarvam.ai). There is nothing to install.

    cp .env.example .env        # paste your key after SARVAM_API_KEY=
    python app.py sounds        # make the sounds, once
    python app.py               # open http://localhost:8000
    python -m unittest discover tests

The listening test is at http://localhost:8000/test. Its recordings stay in `clips/`, which git ignores.

To put it online, `render.yaml` describes the service for Render. Set `SARVAM_API_KEY` there. Online, daily limits per visitor and for everyone stop a public link from spending all the credits.

## Privacy

Recordings and photos are sent to Sarvam to be read. The app does not store them. Progress stays in the learner's browser.

## Limits

- The spellings still need checking by a fluent reader of each script.
- The speech test had one speaker reading clear words. Slow sounding out has not been measured.
- Meanings of words in a photo come from a language model and can be wrong.
- Nobody new to a script has tried the lessons yet.

Fonts by Ek Type, under the SIL Open Font License (`static/fonts/LICENSE.txt`).
