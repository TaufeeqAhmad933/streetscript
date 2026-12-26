# Streetscript

Learn to read an Indian script you don't know, through the words and letters you already do.

## [live app](https://streetscript-oaji.onrender.com)

**https://streetscript-oaji.onrender.com**

Works best on a phone. Nothing to install and no sign-up. If nobody has used it for a while, the first load can take about a minute.

Built for the Sarvam Year-End Hackathon 2026. Track: Learn a New Skill. Version 4.2.

**Works in 8 Indian languages:** Hindi, Telugu, Kannada, Marathi, Gujarati, Bengali, Malayalam and Odia. The buttons, lessons, hints and answers are in all eight, and in English. Three of them, Telugu, Kannada and Hindi, can also be learned.


![Four screens: choose what you can read, a new letter turning over from a sound you know, the letter that was read wrong marked on the sign, and a tea shop that opened because its sign was read](docs/screens.png)

## See it in 60 seconds

1. Open **[the live app](https://streetscript-oaji.onrender.com)** and choose something you can read, such as English or Hindi.
2. Tap **Not yet, teach me**, then the yellow button. Two symbols later you can read à°Ÿà±€, a tea stall sign, and the shop opens.
3. Read it aloud, or tap **I can't talk now**.
4. Go to **My street**, tap **Say a word** and say your name. It becomes a sign you can learn to read.
5. Tap **Take a photo**, then **Try our sample sign**, to see a whole signboard turned into lessons.

## Why

Move to a new city and the shop, bus and clinic signs can be unreadable, even though many of them say words you already know.

If you read Hindi, you already know that à¤Ÿ becomes à¤Ÿà¥€. In Telugu, à°Ÿ becomes à°Ÿà±€ in the same way. Two symbols later you can read a tea stall sign: à°Ÿà±€ is à¤Ÿà¥€.

## Known to unknown

![A Hindi reader's lesson: the Telugu letter turning over from its Hindi twin, the tea shop open with the Hindi word inside, and a street where the read shops are open](docs/hindi.png)

- **It starts with "What can you already read?"** English, Hindi, Telugu, Kannada, Marathi, Gujarati, Bengali, Malayalam or Odia.
- **Every new symbol comes from one you know.** Hindi readers see à¤Ÿ beside à°Ÿ. English readers start from the sound, "t, as in tea".
- **The first signs are words you already say**, such as bus, tea, hotel and metro.
- **The lesson is in the language you read.** The instructions, the hints and the answers are all in it.
- **After you read a sign, both words are lined up**, piece by piece: à°Ÿà±€ beside à¤Ÿà¥€.
- **When two scripts only come close, it says so.** Hindi has no short "e", so à¤®à¥‡ is shown as the closest match for à°®à±†, not as the same sound.

A test fails if any symbol is taught without a link to something the learner already knows.

## It remembers what you missed

- **It shows the letter that slipped.** Read à°—à±‡à°Ÿà± (gate) as "kayt" and à°— is marked on the sign, because that is the one you heard wrong.
- **It only blames a letter when it is sure.** One or two letters can be marked, and only if another one was read correctly. Otherwise it says what it heard and marks nothing.
- **The letter comes back on another sign.** That way you practise the letter, not the picture of one word. If no other sign you can read has it, the same one is used again.
- **A letter heard wrong has to be read correctly twice** before it leaves the list. After a wrong guess, once is enough.
- **Signs missed in the challenge lead to practice too**, with other signs. The challenge answers are never used as lessons.

All of this stays in your browser. There is no account and no database.

## Can you really read it?

Knowing 25 signs by heart is not reading. So six signs, such as à°¸à±‡à°²à± (sale) and à°¬à±‹à°Ÿà± (boat), are never taught.

- The learner sees them at the start.
- After at most seven lessons, every symbol in them has been met inside other signs. The learner then tries to read all six.
- Wrong choices sound close, such as "gate" for "game". No answers are shown before the end. The result stays on the street and can be opened again.

Add `/?test` to the address to make the learner try all six at the start too. A test checks that these signs never appear in a lesson and use only symbols already taught.

## What it does

- **Your street starts before sunrise, with every shop shut.** Read a sign and its board is painted, the shutter lifts and the morning gets a little brighter.
- **Teaches Telugu, Kannada and Hindi**, with 25 everyday signs in each. Every sign teaches only the symbols you have not met yet.
- **Read aloud, then tap the meaning.** The tap decides, because speech recognition can make mistakes. After a wrong reading, the app says what it sounded like and marks the letter that slipped.
- **Photograph a sign you pass every day.** Words you already know when you hear them come first, then the new ones.
- **Say your name, or any word**, and learn to read it in the new script.
- **You always know where you are.** Every screen has Back, which does the same as the phone's own back button. Lessons show "Symbol 1 of 2", and the street shows how many signs are left until the challenge.
- Every sign can also be done without a microphone.

## How it uses Sarvam

| Product | Job | Where in `app.py` |
| --- | --- | --- |
| Saaras v4 | Hears the learner read a sign | `saaras()` |
| Bulbul v4 Flash | Says each symbol and word. Each clip is made once and stored | `bulbul()` |
| Document AI | Reads the words in a photo of a sign | `document_ai()` |
| Sarvam 105B Conversations | Explains what each word on the photo means, in the learner's language, and gives the same word in it if there is one | `sarvam_105b()` |
| Prism | Checks each of those answers as a yes or no question. An answer it does not agree with is not shown | `prism()` |
| Gemma 4 on Token Factory | When no word can be read in a photo, looks at it and picks the reason, such as too dark or too far, so the next photo works | `gemma()` |
| Dictate | Writes down the name or word a learner says, in the script they already read | `dictate()` |
| Sarvam Translate | Wrote the first draft of the app's own lines in eight Indian languages. Done once and saved, not on every visit | `sarvam_translate()` |

    photo of a sign -> Document AI -> fixed rules split each word into symbols -> lesson
                                   -> Sarvam 105B gives the meaning and the twin word
                                      -> Prism checks the meaning, fixed rules check the twin
                                   -> no words found: Gemma 4 says why
    learner says a word -> silence check -> Dictate -> fixed rules spell it in the new script -> lesson
    learner reads aloud -> silence check -> Saaras -> fixed rules compare the sounds

If one of the helpers (105B, Prism or Gemma 4) fails, the lesson still works without it.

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
- Both silent Telugu clips came back as "à°†", so silence has to be detected separately.

## Versions

- **4.2** Remembers the letters you miss, marks them on the sign and brings them back on another one. Letters turn over, shops open as you read, and both languages moved into Settings. Faster second visits, and the photo page now says how long Sarvam may keep a photo.
- **4.1** Corrected the translated lines in all eight languages.
- **4.0** Lessons in the learner's own language, five more languages to start from, ten more signs, say any word, Back on every screen and progress.
- **3.0** Checks reading with six signs the app never teaches, before and after the lessons.
- **2.0** Teaches every symbol through a script or sound the learner already knows.
- **1.0** Lessons in Telugu, Kannada and Hindi, reading aloud, and photos of signs.

## Run it

Needs Python 3.9 or newer and a [Sarvam API key](https://docs.sarvam.ai). There is nothing to install.

    cp .env.example .env        # paste your key after SARVAM_API_KEY=
    python app.py sounds        # make the sounds, once
    python app.py translate     # put the app's lines into eight languages, once
    python app.py check         # one small live call to each Sarvam product
    python app.py               # open http://localhost:8000
    python -m unittest discover tests

The listening test is at http://localhost:8000/test. Its recordings stay in `clips/`, which git ignores.

To put it online, `render.yaml` describes the service for Render. Set `SARVAM_API_KEY` there. Online, daily limits per visitor and for everyone stop a public link from spending all the credits.

## Privacy

Recordings and photos are sent to Sarvam to be read. This app does not store them. Sarvam's Document AI [keeps photos for 45 days by default](https://docs.sarvam.ai/doc-ai/resources/data-retention), and the app says so beside the camera button. Progress stays in the learner's browser.

## Limits

- The spellings still need checking by a fluent reader of each script. So do the app's lines: many machine translations were wrong and have been corrected, but no fluent reader has checked them yet. `static/ui` keeps each one beside its English line for that.
- A spoken word is spelled by its sound, so a name may differ from the way its owner spells it.
- Marathi, Gujarati, Bengali, Malayalam and Odia can be learned from, but not learned yet.
- The speech test covers the first 15 signs, with one speaker reading clear words. Slow sounding out has not been measured.
- The letter that slipped is worked out by comparing the sign with what Saaras heard, so it can only be as good as what was heard.
- Meanings of words in a photo come from a language model and can be wrong.
- Nobody new to a script has tried the lessons yet.

## Licence

The code is under the [MIT licence](LICENSE). The fonts are by Ek Type, under the SIL Open Font License (`static/fonts/LICENSE.txt`).
