# Streetscript

**Learn to read the signs on your own street, in a script you don't know. Through the words and letters you already know.**

[🌐 Streetscript Live](https://streetscript-oaji.onrender.com) - https://streetscript-oaji.onrender.com

![Streetscript project cover](static/share.jpg)

![Version 4.4](https://img.shields.io/badge/Version-4.4-blue)
![Sarvam Hackathon](https://img.shields.io/badge/Sarvam-Year--End%20Hackathon-purple)
![Languages](https://img.shields.io/badge/Interface%20Languages-8-orange)
![AI](https://img.shields.io/badge/Powered%20by-Sarvam-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

*Built for the Sarvam Year-End Hackathon 2026 | Track: Learn a New Skill*

---

## The idea

**You don't speak the language. You can still read the street.**

Moving to a new city should not mean being unable to read the street around you.

A shop sign, a bus board or a clinic name might be written in a script you have never learned. But the word itself could already be familiar.

Streetscript uses that familiarity to teach you something new.

**The principle is simple: Known → Unknown.**

If you can read Hindi, you can use familiar Hindi letters and sounds to start learning Telugu. Instead of memorising an unfamiliar alphabet from scratch, you build on what you already understand.

## Try it

**[Open the live application](https://streetscript-oaji.onrender.com)**

- Designed for mobile browsers.
- No installation or sign-up required.
- The first visit may take around a minute if the hosting service has been inactive.

## A look inside

![Streetscript application screens showing language selection, symbol lessons, reading feedback and the interactive street](docs/screens.png)

*Choose a familiar language, learn new symbols, read signs and watch the street come alive.*

## How it works

### 1. Start with a language you already know

Choose from eight Indian languages, or English, as your familiar starting language. Then choose the script you want to learn: Telugu, Kannada or Hindi.

### 2. Connect a new symbol to a familiar one

Every new symbol is introduced through a letter or sound the learner already understands.

### 3. Learn through everyday signs

Lessons use familiar words such as bus, tea, hotel and metro. Each sign introduces only the symbols the learner has not encountered yet.

### 4. Read, listen and practise

Read signs aloud using speech recognition, or continue without a microphone. Compare the familiar word with the new script, symbol by symbol.

### 5. Take learning to your own street

Photograph a signboard or say a word, including your own name, to create additional learning material.

### 6. Practise the symbols you missed

When a reading goes wrong, Streetscript identifies the likely missed symbol when there is enough evidence. That symbol can return in another sign for further practice.

## Known → Unknown in action

![A Hindi reader's lesson connecting familiar Hindi letters to Telugu symbols, with a tea stall sign](docs/hindi.png)

A Hindi reader sees a familiar letter beside its Telugu counterpart. The connection helps the learner approach an unfamiliar script through existing knowledge.

The application also explains when two sounds are only approximate matches. It does not present every cross-script relationship as an exact equivalence.

## What makes Streetscript different?

### Learning, not memorisation

Knowing the signs shown during a lesson is not enough. Streetscript includes six signs that are never taught directly.

After the learner has encountered the necessary symbols through other signs, they are asked to read these unseen signs.

- The learner encounters the six signs in a reading challenge.
- Their symbols are introduced through other signs first.
- Wrong choices sound similar to the correct reading.
- Answers are not revealed before the challenge ends.
- Results remain on the street and can be reopened.

### Mistake-driven practice

- The app marks the symbol that appears to have caused a reading mistake when the evidence is sufficient.
- It avoids marking a letter when the transcript does not provide enough evidence.
- Missed symbols can return in different signs.
- A missed symbol must be read correctly twice before it leaves the practice list.
- Challenge mistakes can lead to additional practice using other signs.

### A street that responds to learning

The street begins with every shop closed. When a sign is read, its shutter rolls up, the lit shop appears and its board is painted. The six unseen signs are first shown before sunrise, and the result of the challenge arrives in daylight.

What the word means appears too. Read "bus" and a bus pulls up. Read "park" and there is a park behind the shutter. Every one of the 25 words has its own picture. A shopkeeper points at the letter to look at and is glad when you read it. Sounds can be turned off in Settings.

The challenge is the last stop on the first part of the street. It is dark until the signs before it have been read, and afterwards it shows the result. The signs beyond it appear once it is done.

A sign can be skipped. It comes back before the challenge, because the challenge needs its letters.

Learning progress is reflected in the environment rather than only in a progress bar.

## Language support

Streetscript supports eight Indian languages as familiar starting languages.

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

English is also available as a starting interface language.

The interface, instructions, hints and answers are translated into the eight supported Indian languages. Telugu, Kannada and Hindi are currently available as target scripts.

## Technology

### Sarvam AI integrations

Streetscript uses eight Sarvam products for different parts of the experience.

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

### Architecture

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
│   └── test_lessons.py
│
├── docs/
│   ├── screens.png
│   └── hindi.png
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
- The learning experience needs testing with people who are genuinely unfamiliar with the target scripts.

## Version history

| Version | Changes |
|---|---|
| 4.4 | A picture for each of the 25 words, the challenge and its result as a stop on the street, and pictures that fit low laptop windows |
| 4.3 | Changes asked for by 15 testers: the thing a word names appears when you read it, a shopkeeper who reacts, soft sounds, a hint and a skip button, clearer words for the challenge, and a button to share the result. Fixes a bug that could keep offering the same practice and block the challenge |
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
  Streetscript
  
  Read a new street through a language you already know.
  
  [Try the live application](https://streetscript-oaji.onrender.com)
</p>
