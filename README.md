# Streetscript

Learn to read the signs on your own street, in an Indian script you don't know.

Built for the Sarvam Year-End Hackathon 2026. Track: Learn a New Skill.

## Status

Day 1. The learning app is not built yet. This repository holds the first experiment: **can Saaras tell a right reading of a sign from a wrong one?** The answer decides how the app checks a learner.

## The experiment

- 15 signs read correctly, 15 read as a similar wrong word (such as "bar" for "bus"), and 2 silent clips.
- Saaras v4 transcribes each clip in verbatim mode. It is never told the expected word.
- Fixed rules turn the transcript into sounds and compare it with the sign. No language model decides.
- Go: at least 13 of 15 right readings accepted and at least 14 of 15 wrong ones caught.

Results: not run yet.

## Run it

Needs Python 3.9 or newer and a [Sarvam API key](https://docs.sarvam.ai). There is nothing to install.

    cp .env.example .env        # paste your key after SARVAM_API_KEY=
    python app.py               # open http://localhost:8000
    python -m unittest discover tests

To try the same recordings in another Saaras mode:

    python app.py rerun kn translit

Recordings stay in `clips/`, which git ignores. Transcripts and scores go to `results/`.

## Limits

- The Kannada and Telugu spellings still need checking by a fluent reader.
- 30 clips from one speaker is a small test, not a measure of accuracy.


## Results, 25 December 2026, one speaker:

- Telugu: 15 of 15 right readings accepted, 15 of 15 wrong readings caught
- Kannada: 15 of 15 accepted, 15 of 15 caught
- Silence was transcribed as "ఆ" in both silent Telugu clips, so silence has to be detected separately.