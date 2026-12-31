# Streetscript

**Learn to read the signs on your own street, in a script you don't know. Through the words and letters you already know.**

[Streetscript Live](https://streetscript-oaji.onrender.com)
[Final Demo](https://drive.google.com/file/d/1CtDWcGT4wmdbuDyWaYQE6LhvohndTjJR/view?usp=sharing)



![Streetscript project cover](static/share.jpg)

![Version 4.12.1](https://img.shields.io/badge/Version-4.12.1-blue)
![Sarvam Hackathon](https://img.shields.io/badge/Sarvam-Year--End%20Hackathon-purple)
![Languages](https://img.shields.io/badge/Interface%20Languages-11-orange)
![AI](https://img.shields.io/badge/Powered%20by-Sarvam-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

*Built for the Sarvam Year-End Hackathon 2026 | Track: Learn a New Skill*

---

## The idea

**You don't speak the language. You can still read the street.**

Moving to a new city should not mean being unable to read the street around you.

A shop sign, a bus board or a clinic name might be written in a script you have never learned. But the word itself could already be familiar.

**The principle is simple: Known → Unknown.**

If you can read Hindi, you can use familiar Hindi letters and sounds to start learning Telugu. Instead of memorising an unfamiliar alphabet from scratch, you build on what you already understand.

**Research points the same way.** In a [1975 Stanford study](https://escholarship.org/uc/item/5gb7g0zc), 52 students learned 120 Russian words. One group linked each word to an English word that sounded like part of it, then pictured the two meanings together. They got **72%** right, against **46%** for students who learned in their own way. About six weeks later, it was 43% against 28%.

*Atkinson & Raugh (1975), Journal of Experimental Psychology: Human Learning and Memory, 104(2), 126–133. The study tested vocabulary, not reading a new script, and it did not test Streetscript.*

## Try it in 60 seconds

**[Open Streetscript](https://streetscript-oaji.onrender.com)** on a phone or laptop. No sign-up. If nobody has used it for a while, the first load can take about a minute.

| Do this | You should see |
|---|---|
| Tap **English**, then the **Telugu** sign | Six Telugu signs that Streetscript will never teach you |
| Tap **Not yet, teach me**, then **Learn 2 symbols, read a sign** | The sign టీ, with ట shown beside the "t" you already know |
| Learn the second symbol, then tap **Now read the sign** | A button to read it aloud. No microphone, or a quiet office? Tap **I can't talk now** |
| Read the sign and choose what it means | The shutter rolls up and the shop opens. You have read your first Telugu sign |

Six more signs like this, and you come back to the six it never taught you. **Can you read Telugu already?** Choose Kannada or Hindi instead.

**Tried by 15 people.** Some could not find or reach the final test, so we fixed that first. [What they told us, and what we changed](#what-15-testers-told-us)

## Watch the demo

[![Streetscript demo: three shop signs turn over, a letter is learned, a slip is ringed and six unseen signs are read](docs/demo.gif)](docs/demo.mp4)

**[15 seconds](docs/demo-15s.mp4)** | **[The full minute, with sound](docs/demo.mp4)**

*A recording of the real app. The spoken answers are replayed from our tests, and the score shown is a demo run, not a tester's result.*

## A look inside

![Streetscript application screens showing language selection, symbol lessons, reading feedback and the interactive street](docs/screens.png)

*Choose a familiar language, learn new symbols, read signs and watch the street come alive.*

## How it works

1. **Start with what you can read.** English or one of ten Indian languages: Hindi, Telugu, Kannada, Marathi, Gujarati, Bengali, Malayalam, Odia, Tamil and Punjabi. Then choose the script to learn: Telugu, Kannada or Hindi.
2. **Meet a new symbol beside one you know.** Each everyday sign, such as bus, tea or hotel, brings in only the symbols you have not met yet.
3. **Read the sign.** Aloud, and Saaras checks it, or by tapping if you can't talk.
4. **Practise what slipped.** When there is enough evidence, the symbol you missed is ringed, and it comes back in another sign.
5. **Read six signs nobody taught you.** They use only symbols you have met. This is the test of whether you learned to read or just remembered pictures.
6. **Take it to your own street.** Photograph a signboard, or say any word, such as your name, to get a lesson from it.

## Known → Unknown in action

![A Hindi reader's lesson: the Hindi letter joined to its Telugu twin while the shopkeeper points at the circled letter on the sign. Below it, a street where the shops with read signs are open](docs/hindi.png)

A Hindi reader sees the letter they know beside its Telugu twin.

The application also explains when two sounds are only approximate matches. It does not present every cross-script relationship as an exact equivalence.

## What makes Streetscript different?

### Learning, not memorisation

Remembering the signs from a lesson is not enough. Six signs are never taught, and they are the real test.

- The learner sees them once at the start, then learns their symbols through other signs.
- Wrong choices sound similar to the correct reading.
- No answers are shown before the test ends.

### Mistake-driven practice

- The app marks the symbol that appears to have caused a reading mistake when the evidence is sufficient.
- It avoids marking a letter when the transcript does not provide enough evidence.
- Missed symbols can return in different signs.
- A symbol that was heard wrong must be read correctly twice before it leaves the practice list. After a wrong guess, once is enough.
- Practice comes at most once after each new sign, so it never blocks the way to the challenge.
- Challenge mistakes can lead to additional practice using other signs.

### A street that responds to learning

The street begins with every shop closed. When a sign is read, its shutter rolls up and the thing it names appears: read "bus" and a bus pulls up. All 25 words have their own picture. A shopkeeper points at the letter to look at and is glad when you read it. Sounds can be turned off in Settings.

A sign can be skipped. It comes back before the challenge, because the challenge needs its letters.

## What's special: small things you might miss

None of these show up in a screenshot. We checked each one in the app or its code.

### It remembers you

| Try this | What happens |
|---|---|
| Refresh the page, or close it and come back later in the same browser | The signs you have read, your open shops, the symbols to practise and your challenge score are all still there, with no account. A lesson or challenge you were in the middle of starts again |
| Change the language you read, for example from English to Hindi | Every sign you have read stays read. The lessons now start from Hindi letters |
| Press Back on your phone | You go to the previous screen of the app instead of leaving it |
| Photograph a sign or say a word, learn it, then go to your street | Your own word is now a shop on the street, and it is still there after a refresh |

### The camera helps when a photo fails

| Try this | What happens |
|---|---|
| Open the photo screen on a phone | **Take a photo** asks for the back camera and **Choose a photo** opens your pictures. Some newer Android phones hide the camera behind a single upload button, so there are two |
| Send a photo that is blurred, dark, tilted or too far away | Gemma 4 looks at it once more, and the app tells you the likely reason, so that you know how to take the next one |
| Photograph a sign with several words | The words you would already know by ear come first, such as "coffee" or "store". Only their letters are new |
| You have no sign nearby | **Try our sample sign** runs the same steps on a sign we made |

### It is fair when you make a mistake

| Try this | What happens |
|---|---|
| Say nothing after tapping **Read it aloud** | It notices the silence and asks again. In our first test, silence came back as a letter, so our server now stops it before it reaches Saaras |
| Read slowly, one letter at a time | It keeps listening until you stop, for up to 6 seconds |
| Choose the wrong meaning | It crosses out that choice, shows you the letters again and does not give away the answer |
| Misread one letter | When the transcript is clear enough, that letter is ringed. It comes back later on a different sign if there is one you can read, so remembering the picture is not enough |
| Get one of the six final signs wrong | Letters you read correctly on the others are ruled out first, so you practise the ones you probably missed |
| Forget a letter from an earlier sign | It is shown under the new sign with the place you met it, such as "from Bus". Tap it to see it again |

### It fits where you are

| Try this | What happens |
|---|---|
| Use it on a bus or in a quiet office | **I can't talk now** lets you finish a lesson by tapping, with no microphone |
| Already read Telugu, Kannada or Hindi? | It never offers to teach you a script you said you can read |
| Turn on reduced motion on your phone or laptop | The flips and falling petals become a simple fade |
| Share your result | The message says how you did before and after, and which signs you missed |

### AI does not guess the letters

- Fixed rules match each new letter to one you know. No language model takes part in that step.
- Sounds that are close but not the same are explained. An English reader is told that త is "as in tea, but softer", with the tongue touching the teeth.
- Letters are split the way they are read. గేట్ is taught as గే and ట్, not as loose marks.
- Sarvam 105B suggests what a word in your photo means, and Prism checks it. If those steps fail, you can still learn the letters.

## What 15 testers told us

On 27 December 2026, 15 people tried version 4.2 and told us what they thought. Their feedback shaped versions 4.3 and 4.4. Names are left out.

### Two problems that had to be fixed first

| What testers reported | What was wrong | What we changed | Why it was necessary |
|---|---|---|---|
| Some were always told that 1 sign was left | If a learner opened the practice for a missed symbol and left it, the main button kept offering the same practice | The street's main button now always leads to the next sign, and then to the challenge (4.3) | Learners could not reach the six unseen signs, which are the only real test of whether they learned |
| They did not know what "Your challenge" and "Copy my result" were, and could not find them | The challenge was named but never explained, and it was hard to find | It is now a shop at the end of the first signs, marked "? ? ?", which later shows the score. The result has a **Share my result** button (4.3 and 4.4) | A test that nobody can find cannot show anyone their progress |

<details>
<summary><b>Ideas we built, and why</b></summary>

| Tester | What they asked for | What we built | Why it was necessary |
|---|---|---|---|
| B | A picture of a bus for "bus" and an auto for "auto", instead of the same shop for everything | Each of the 25 words has its own picture. A bus and an auto drive up when their signs are read (4.3 and 4.4) | It ties the new word to something the learner already knows, which is the idea behind Streetscript |
| D | A playful character who reacts to right and wrong answers | A shopkeeper who points at the letter to look at and cheers when a sign is read (4.3) | A slip feels like help instead of failure, and her finger shows where to look |
| C, I | Small but effective animations, and a celebration after a lesson | Falling petals, a cheering shopkeeper, and vehicles that arrive (4.3), added to the shutters and turning letters of 4.2 | Movement is used only when something has happened, so it marks progress and does not distract from the letters |
| H | Subtle sounds for right answers | Soft sounds for right answers, slips and results, with a switch in Settings (4.3) | Learners know the result without looking away from the sign, and can stay silent in public |
| G | Hints before the answer is revealed | The button that shows each symbol's sound is now called **Give me a hint**. A wrong choice never reveals the answer (4.3) | The help existed under the name "Show the parts", and testers did not recognise it |
| J | A skip button | **Skip this sign**. A skipped sign comes back before the challenge (4.3) | Nobody should be stuck on one sign, but the challenge still needs its letters |
| F | Difficulty that grows step by step | Lessons already began with short signs. Each closed shop now shows how many new symbols it holds (4.3) | The learner can see how big the next step is before taking it |
| K | The meaning beside the word, in a language they know | This was already shown after a sign is read. The picture now shows the meaning too (4.3 and 4.4) | Showing it earlier would give away the answer |

</details>

<details>
<summary><b>Ideas we did not build yet</b></summary>

| Tester | What they asked for | Why not now |
|---|---|---|
| A | More scripts to learn | Tamil and Punjabi were added in 4.5 as languages to start from. A new script to learn needs its own fixed rules and a fluent reader to check them. A wrong letter is worse than a missing language |
| L | A game that matches familiar and unfamiliar letters | A good fit for the idea, but it is a new kind of lesson that needs its own testing |
| N | A spelling challenge with learned words | Streetscript teaches reading first. Spelling is a separate skill and a possible next step |
| D, O | A conversation with the character, or an AI tutor that explains confusing letters | The practice call built in 4.5 is a conversation, but it is not switched on in the live app yet. The letters are still taught by fixed rules, so that a language model cannot invent an explanation |
| E | Videos made with AI | We do not expect a video to help someone learn a letter more than the lesson does |
| J | Dark mode | Useful for comfort, but it does not help anyone learn to read |

Tester M liked it as it was.

</details>

**What this feedback is, and what it is not.** These are opinions about using the app. They do not show how much people learned. For that, Streetscript compares how many of the six unseen signs a person can read before and after the lessons. Those results are being collected and will be added here, including the poor ones.

## Language support

Streetscript supports ten Indian languages as familiar starting languages.

| Language | Interface | Learn as target script |
|---|:---:|:---:|
| Hindi | ✓ | ✓ |
| Telugu | ✓ | ✓ |
| Kannada | ✓ | ✓ |
| Marathi | ✓ | Not yet |
| Gujarati | ✓ | Not yet |
| Bengali | ✓ | Not yet |
| Malayalam | ✓ | Not yet |
| Odia | ✓ | Not yet |
| Tamil | ✓ | Not yet |
| Punjabi | ✓ | Not yet |

English is also available as a starting interface language.

The interface, instructions, hints and answers are translated into the ten supported Indian languages. Telugu, Kannada and Hindi are currently available as target scripts.

## Technology

### Sarvam AI integrations

**The code for all eleven Sarvam products is in this repository. Nine are in use today, each with one job. Two are ready, but not switched on.**

**In use**

| Product | How it is used |
|---|---|
| Saaras v4 | Transcribes the learner's spoken reading |
| Bulbul v4 Flash | Generates audio for symbols and words |
| Document AI | Extracts text from photographs of signs |
| Sarvam 105B Conversations | Suggests meanings and familiar-language equivalents for words in photographs |
| Prism | Checks proposed word meanings |
| Gemma 4 via Token Factory | Helps identify why a photograph could not be read |
| Dictate | Transcribes a word spoken by the learner |
| Sarvam Translate | Generates the initial interface translations |
| Cowork | Turns the signs on someone's real route into a reading plan, through our connector in [`connector.py`](connector.py). [Try it](#use-it-from-sarvam-cowork) |

**Code ready, not switched on.** We list these separately because we have not confirmed them with a real run.

| Product | What the code does | What is left |
|---|---|---|
| Voice Agents | A practice call with a shopkeeper, a clinic, a teacher, an auto driver, a tea shop owner or a friend. Each one asks what three signs on their street say, and the learner reads them aloud. The live app hides the call until it is set up. [How to set it up](docs/voice-agent.md) | Create the agent, add its settings to the server and make a first real call |
| Content Studio (dubbing) | Dubs the narrator of a demo video into Hindi and Telugu, in [`tools/dub.py`](tools/dub.py). Only the narrator is sent, so the Telugu signs being taught are never translated | Record a narrated demo, then dub and publish it |

### Use it from Sarvam Cowork

In [Sarvam Cowork](https://indus.sarvam.ai/indus), open **Connectors**, add a connector and give it this address:

```text
https://streetscript-oaji.onrender.com/mcp
```

No sign-in is needed. Cowork may say "Couldn't save the MCP server" although it did save it, so look under **Connectors > Custom** before you add it again.

Then ask for something like: *"These shops are on my way to work: టీ, మెడికల్స్, బస్ స్టాప్. I read Tamil. Make me a one-page sheet to learn them by Friday."*

The connector has one tool, `plan_signs`. It puts the signs in the easiest order and ties each new letter to one the reader knows. It uses the same fixed rules as the lessons, stores nothing and needs no key.

### Architecture

<details>
<summary><b>Three paths: from a photo, a spoken word and a spoken reading</b></summary>

**Photograph to lesson**

```text
Sign photograph
      |
      v
Sarvam Document AI
      |
      v
Extracted text
      |
      v
Fixed script rules
      |
      +----> Sarvam 105B proposes meanings
      |                 |
      |                 v
      |              Prism checks meanings
      |
      v
Learning material
```

**Spoken word to lesson**

```text
Learner speaks a word
      |
      v
Silence check
      |
      v
Sarvam Dictate
      |
      v
Fixed transliteration rules
      |
      v
Learning material
```

**Spoken reading to feedback**

```text
Learner reads a sign
      |
      v
Silence check
      |
      v
Sarvam Saaras
      |
      v
Transcript
      |
      v
Fixed sound comparison
      |
      v
Reading feedback
```

</details>

### Why deterministic rules?

The core script relationships, spellings, symbol breakdowns and sound comparisons are handled through fixed Python logic.

The main files are:

- `script_rules.py`
- `lessons.py`

Language models do not decide how the core teaching engine spells a word or connects two symbols. If a word contains a character the rules cannot handle, it is left out rather than silently generating an unreliable spelling.

Optional AI helpers can fail without preventing the core lesson system from working.

## The speech experiment

Speech recognition is an important part of Streetscript. Before building the reading-checking experience, we tested whether Saaras could distinguish correct readings from similar-sounding incorrect ones.

**Experiment conducted on 25 December 2026.**

The experiment included:

- 15 correctly read signs.
- 15 deliberately incorrect but similar-sounding readings.
- 2 silent recordings.
- Saaras v4 in verbatim mode.
- Fixed sound-comparison rules to evaluate the transcript.

The expected word was not provided to Saaras.

### Results

| Script | Correct readings accepted | Wrong readings caught |
|---|---:|---:|
| Telugu | 15/15 | 15/15 |
| Kannada | 15/15 | 15/15 |

The published raw experiment data currently includes [Telugu results](results/te-verbatim.json).

**Initial decision: Go.**

Additional observations:

- Average Saaras response time on the Telugu clips was approximately 0.33 seconds.
- Both silent Telugu clips returned "ఆ", which showed the need for separate silence detection.

This was a small preliminary experiment involving one speaker. It should not be interpreted as a general speech-recognition accuracy benchmark.

## Technical stack

| Layer | Technology |
|---|---|
| Backend | Python |
| Frontend | HTML, CSS and JavaScript |
| Application server | Python standard library HTTP server |
| Learning engine | Deterministic Python rules |
| AI services | Sarvam AI products |
| Content | JSON-based learning data |
| Progress | Browser storage |
| Hosting | Render |

No separate database or user account is required.

## Project structure

```text
streetscript/
│
├── app.py
├── lessons.py
├── script_rules.py
├── connector.py
├── words.json
├── unseen.json
├── render.yaml
├── requirements.txt
├── LICENSE
│
├── static/
│   ├── lesson.html
│   ├── ui.json
│   ├── ui/
│   ├── fonts/
│   ├── pic/
│   └── sounds/
│
├── tests/
│   ├── test_rules.py
│   ├── test_lessons.py
│   └── test_call_browser.py
│
├── tools/
│   ├── narrate.py
│   └── dub.py
│
├── docs/
│   ├── demo.mp4
│   ├── demo-15s.mp4
│   ├── demo.gif
│   ├── screens.png
│   ├── hindi.png
│   └── voice-agent.md
│
└── results/
    └── te-verbatim.json
```

## Run locally

### Requirements

- Python 3.9 or newer
- A Sarvam API key
- Internet access for Sarvam API calls

### Setup

Clone the repository:

```bash
git clone https://github.com/TaufeeqAhmad933/streetscript.git
cd streetscript
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Create your environment file:

```powershell
Copy-Item .env.example .env
```

Add your API key to `.env`:

```env
SARVAM_API_KEY=your_api_key_here
```

### Generate assets and run

```bash
python app.py sounds
python app.py translate
python app.py check
python app.py
```

Open the application at:

```text
http://localhost:8000
```

### Run tests

```bash
python -m unittest discover tests -v
```

The tests of the practice call run in a real Chrome, with Sarvam's end of the line played by the test. They need `pip install playwright` and are skipped without it. The app itself still needs no packages.

### Speech experiment

The listening test is available at:

```text
http://localhost:8000/test
```

To rerun recordings in another Saaras mode:

```bash
python app.py rerun kn translit
```

## Deployment

The application is hosted on Render.

The repository includes `render.yaml` for service configuration.

Set `SARVAM_API_KEY` as a secret environment variable in the Render dashboard.

The public service includes daily limits per visitor and across all visitors to help control API usage.

**Live application:** [https://streetscript-oaji.onrender.com](https://streetscript-oaji.onrender.com)

## Privacy

- Audio recordings are sent to Sarvam for speech recognition.
- Photographs are sent to Sarvam Document AI for text extraction.
- The application does not store submitted recordings or photographs in its own persistent storage.
- Sarvam Document AI retains photographs for 45 days by default, according to its [data-retention documentation](https://docs.sarvam.ai/doc-ai/resources/data-retention).
- Learning progress remains in the learner's browser.
- No account or separate application database is required.

## Limitations and next steps

Streetscript is a working prototype. There are areas that need further validation.

- Spellings and script relationships need review by fluent readers of each script.
- Interface translations have been corrected but have not been comprehensively reviewed by fluent speakers.
- Only Telugu, Kannada and Hindi are currently available as target scripts.
- The speech experiment used one speaker and a limited set of clear readings.
- Slow, hesitant and varied-accent readings need further testing.
- Missed-symbol detection depends on the accuracy of the speech transcript and comparison rules.
- Word meanings suggested by language models may be incorrect.
- Fifteen people have given feedback on using the app, but their learning results are still being collected. It needs more testing with people who are genuinely unfamiliar with the target scripts.

## Version history

| Version | Changes |
|---|---|
| 4.12.1 | The "Who made this" section is centred and says which products the app was built with |
| 4.12 | The Cowork connector says for each letter whether its sound is an exact match, an approximate one or has no equivalent, [with sources](docs/sounds.md). Words with ృ, such as కృష్ణ, no longer stop a photo lesson for Tamil and Punjabi readers |
| 4.11 | The Cowork connector answers a request for a stream the way the protocol asks. The app itself has not changed |
| 4.10 | On a phone, "Take a photo" opens the camera directly, with a second button for the gallery. The "You read it" screen fits smaller phones |
| 4.9.3 | English readers now see that the soft త and the hard ట are different letters. The same for ద and డ, in Kannada and Hindi too |
| 4.9.2 | A 60-second route to try the app, a 15-second video and a README that gets to the point sooner. The app itself has not changed |
| 4.9.1 | A demo video, new screenshots and a clearer list of the Sarvam products in use. The app itself has not changed |
| 4.9 | A first screen with a sign in each of the three scripts, which open and turn over to say a word everyone knows |
| 4.8 | A logo, a way back from the street to the first screen, and clear steps for setting up the practice call |
| 4.7 | Every lesson shows the letters that came in earlier signs, and a tap opens one again. A word from a photo is always shown with its own letters. Clearer cards for English readers, six recordings that had the wrong vowel or were unclear replaced, and a page foot with who made this |
| 4.6 | Signs are divided the way they are read, so గేట్ is గే and ట్. Every mark is shown on the letter it has on that sign. The practice call lets you choose who to talk to, and can be used from the start |
| 4.5 | Tamil and Punjabi as starting languages, a practice phone call, and a connector for Sarvam Cowork |
| 4.4.1 | Tools that add a voice-over to the demo video and dub it into Hindi and Telugu. The app itself has not changed |
| 4.4 | A picture for each of the 25 words, the challenge and its result as a stop on the street, and pictures that fit low laptop windows |
| 4.3 | Changes asked for by [15 testers](#what-15-testers-told-us): the thing a word names appears when you read it, a shopkeeper who reacts, soft sounds, a hint and a skip button, clearer words for the challenge, and a button to share the result. Fixes a bug that could keep offering the same practice and block the challenge |
| 4.2 | Missed-symbol reinforcement, a new look for phones and laptops with a street rendered in Blender, letters that turn over, shutters that roll up, a choice of script at the start and photo-retention information |
| 4.1 | Improved translations across eight languages |
| 4.0 | Multilingual interface, more signs, personal word learning, navigation and progress |
| 3.0 | Unseen-sign reading challenge |
| 2.0 | Known-to-unknown symbol teaching approach |
| 1.0 | Initial lessons, speech checking and sign photographs |

## Licence

The application code is released under the [MIT Licence](LICENSE).

The street pictures were made for this project in Blender.

Fonts are provided by Ek Type under the SIL Open Font License. See `static/fonts/LICENSE.txt` for details.

---

<p align="center">
  Streetscript : 
  Read a new street through a language you already know.
      
  Try the live application : https://streetscript-oaji.onrender.com
</p>
