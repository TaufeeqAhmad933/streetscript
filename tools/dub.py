"""Dubs the demo video's narrator into other Indian languages with Sarvam's Dubbing API (Content Studio).

In the streetscript folder:
    python tools/dub.py "the exported video.mp4"            shows the price and sends nothing
    python tools/dub.py "the exported video.mp4" --yes      makes the Hindi and Telugu videos

Dubbing translates every voice it hears, and the point of Streetscript is that the sign stays in
its own language. So only the English narrator is sent. The app's own sounds and the learner's
answers are put back afterwards, unchanged.

You get one video for each language next to the one you exported, and its subtitles as text.
Read the subtitles before you share a video. If the script stops halfway, run it again: it goes
on with the same job and does not pay twice.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import narrate
from narrate import app

URL = app.API + "/dubbing"
RUPEES = 40  # for each minute and language, from Sarvam's price list on 27 December 2026
NAMES = {"hi-IN": "hindi", "te-IN": "telugu", "kn-IN": "kannada", "ta-IN": "tamil", "mr-IN": "marathi", "bn-IN": "bengali",
         "gu-IN": "gujarati", "ml-IN": "malayalam", "pa-IN": "punjabi", "or-IN": "odia"}
FILES = ("audio_vocals", "srt")


def post(path, body=None):
    return app.call(URL + path, json.dumps(body or {}).encode(), "application/json", timeout=60)["data"]


def start(track, langs, note):
    """Creates the job, sends the narrator and starts it. The job's number is kept first."""
    job = post("/jobs", {"src_lang": "en-IN", "target_langs": langs, "export_options": list(FILES), "voice_cloning": True,
                         "num_speakers": 1, "register": "modern-colloquial", "editor_flow": False, "job_name": "streetscript-demo"})
    put = urllib.request.Request(job["upload_url"], track.read_bytes(), {"Content-Type": "audio/wav", "x-ms-blob-type": "BlockBlob"}, method="PUT")
    urllib.request.urlopen(put, timeout=300).close()  # this address is already signed, so the key is not sent to it
    post(f"/jobs/{job['job_id']}/start")
    note.write_text(job["job_id"], encoding="utf-8")
    return job["job_id"]


def wait(job, langs, pause):
    """Waits until every language has its voice and its subtitles, or has failed."""
    end, shown = time.monotonic() + 1800, None
    while time.monotonic() < end:
        state = app.call(f"{URL}/jobs/{job}/live-status")["data"]
        if state["status"] != shown:
            shown = state["status"]
            print("Dubbing:", shown.replace("_", " "), flush=True)
        if shown in ("failed", "deleted"):
            return None, state.get("error_message") or shown
        if shown in ("completed", "partial_failure"):
            found = app.call(f"{URL}/jobs/{job}/export-status?limit=100")["data"].get("exports") or []
            done = {(f["target_language"], f["export_type"]): f for f in found}
            if all(done.get((lang, kind), {}).get("status") in ("completed", "failed") for lang in langs for kind in FILES):
                return {k: f["download_url"] for k, f in done.items() if f["status"] == "completed"}, ""
        time.sleep(pause)
    return None, "it is not ready after 30 minutes. Run the same command again later"


def download(url, path):
    with urllib.request.urlopen(url, timeout=120) as r:
        path.write_bytes(r.read())


def main():
    ask = argparse.ArgumentParser(description="Dub the Streetscript demo video")
    ask.add_argument("video", type=Path, help="the MP4 you exported, without a voice-over")
    ask.add_argument("--to", default="hi-IN,te-IN", help="languages, for example hi-IN,te-IN,kn-IN")
    ask.add_argument("--voice", default="aparna_en_edtech", help="the English narrator to dub")
    ask.add_argument("--yes", action="store_true", help="agree to the price")
    ask.add_argument("--pause", type=float, default=10, help=argparse.SUPPRESS)
    got = ask.parse_args()
    langs = got.to.split(",")
    if not got.video.is_file():
        sys.exit(f"There is no file at {got.video}. Check the path, and keep it in quotes.")
    if not set(langs) <= set(NAMES):
        sys.exit("Choose from: " + ", ".join(NAMES))
    ffmpeg = narrate.find_ffmpeg()
    price = math.ceil(narrate.END) / 60 * RUPEES * len(langs)
    if not got.yes:
        return print(f"This makes {len(langs)} video(s) and costs about {price:.0f} rupees of Sarvam credits.\nNothing was sent. Add --yes at the end to go on.")

    folder = Path(app.ROOT) / "clips" / "voiceover"
    folder.mkdir(parents=True, exist_ok=True)
    track, _ = narrate.narrator(got.voice, folder)
    english = folder / "narrator.wav"
    narrate.save(english, track)
    key = hashlib.sha1(english.read_bytes() + ",".join(langs).encode()).hexdigest()[:10]
    note = folder / f"dub-{key}.txt"
    job = note.read_text(encoding="utf-8") if note.exists() else start(english, langs, note)
    files, problem = wait(job, langs, got.pause)
    if files is None:
        if "minutes" not in problem:
            note.unlink(missing_ok=True)
        sys.exit("The dubbing stopped: " + problem)

    for lang in langs:
        if (lang, "audio_vocals") not in files:
            print(f"\n{NAMES[lang].capitalize()} failed at Sarvam's side. The others are not affected.")
            continue
        raw, voice = folder / f"{lang}-raw.wav", folder / f"{lang}.wav"
        download(files[lang, "audio_vocals"], raw)
        subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(raw), "-ac", "1", "-ar", str(narrate.RATE), "-c:a", "pcm_s16le", str(voice)], check=True)
        spoken = narrate.level(narrate.read(voice), 0.8)
        spoken = (spoken + [0.0] * len(track))[:len(track)]
        narrate.add_answers(spoken)
        narrate.save(voice, spoken)
        if (lang, "srt") in files:
            words = got.video.with_name(f"{got.video.stem}-{NAMES[lang]}.srt")
            download(files[lang, "srt"], words)
            print(f"Read this before you share the video: {words}")
        narrate.join(got.video, voice, NAMES[lang])


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError) as e:  # Sarvam or the network said no
        sys.exit(f"The dubbing stopped: {e}")
