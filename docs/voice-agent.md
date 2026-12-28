# The caller

**Talk to someone** on the street lets the learner choose a person: a shopkeeper, the front desk of a clinic, a teacher, an auto driver, a tea shop owner or a friend. Each one asks what three signs on their own street say, and the learner reads them aloud. One [Sarvam Voice Agent](https://docs.sarvam.ai/voice-agents/overview) plays all six.

The signs come first, on their own. A learner who is stuck can tap a sign to see its letters next to the ones they already know. If that is not enough, the caller sounds the word out. The sounds come from our fixed rules, so the agent does not make them up.

A caller guesses, as people do. So a call never marks a sign as read. The lessons do that, letter by letter, and the call ends by offering the lesson for the first of its signs that has not been read.

## Set it up

The agent has to be made by hand in Sarvam's own builder. It takes about 15 minutes.

1. Open [Voice Agents](https://indus.sarvam.ai/samvaad/home), then **Build → Agents → Create from Scratch**.
2. Open the **Variables** tab. Under **Input variables**, add these eight, with exactly these names and default values:

| Name | Default value |
| --- | --- |
| `caller` | a shopkeeper in a busy market |
| `language` | English |
| `sign_1` | Shop |
| `sign_2` | Market |
| `sign_3` | Bakery |
| `hint_1` | shaa-p |
| `hint_2` | maa-rke-t |
| `hint_3` | bay-ka-ree |

3. Open the **Instruction** tab. Paste the greeting and the instructions below. Where they say `@caller`, delete it, type `@` and pick `caller` from the list. Do the same for every other name with an `@`. A name must turn into a chip. Plain text is not filled in.
4. Open **Settings**. Turn on **Switch language during call**, and allow English, Hindi, Telugu, Kannada, Marathi, Gujarati, Bengali, Malayalam, Odia, Tamil and Punjabi. Set **Max call length** to 2 minutes.
5. Press **test agent** and talk to it.
6. Commit a version. Without one the call cannot connect.
7. In the Voice Agents settings, open **API Key** and make a key. It starts with `sk_samvaad_`. The usual Sarvam key does not work here.
8. Put the key and the three ids in `.env` on your own computer, or in the settings of the server:

```
SARVAM_ORG_ID=
SARVAM_WORKSPACE_ID=
SARVAM_AGENT_ID=
SARVAM_VOICE_KEY=
```

9. Run `python app.py check`. Voice Agents should say OK. Then make one real call.

Until all four are there, the button does not appear on the public site, and everything else works as before. On your own computer the button is there, so the screens can be seen, but the call itself says that it is not set up.

## The greeting

> Hello! I am glad you called. What does the first sign say?

## The instructions

> You play @caller, on the phone. The learner is new in the city and is practising reading signs. They have three signs in front of them on the screen.
>
> Speak @language. Use one or two short sentences at a time, warm and natural, like the person you play.
>
> The signs, in order, are @sign_1, @sign_2 and @sign_3. Ask about one at a time.
>
> Never say a sign before the learner has tried to read it. When they say a word that means or sounds like the sign you asked about, tell them it is right, say in one short sentence what they would do there, and ask about the next sign.
>
> If they are wrong or do not know, ask them to tap the sign and look at its letters. If they still cannot read it, sound it out slowly and ask them to say the whole word. The sounds of the first sign are @hint_1, of the second @hint_2 and of the third @hint_3. After that, go on to the next sign.
>
> After the third sign, thank them the way the person you play would, and end the call.
>
> You are an AI caller. If they ask, say so. Never give medical advice. Never ask for a name, an address, a phone number, money or a code. If they want to talk about something else, go back to the signs.
