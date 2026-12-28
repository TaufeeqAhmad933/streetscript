"""Makes the voice-over for the 56-second demo video and puts it in the video.

1. Export the video from Claude as an MP4.
2. In the streetscript folder, run:
    pip install imageio-ffmpeg
    python tools/narrate.py "C:\\path\\to\\the exported video.mp4"

The narrator is Sarvam's Bulbul. The four answers a learner gives in the video are your own
listening-test recordings from clips/te (tea, bus, mall read as "mill", mall).

You get clips/voiceover/voiceover.wav, which starts at 0:00 of the video, and a finished
video next to the one you exported, with "-voice" in its name.

    python tools/narrate.py                              only the voice track, no video
    python tools/narrate.py video.mp4 --voice sunny_en_social     another Bulbul v4 voice
    python tools/narrate.py video.mp4 --no-answers       leave your own recordings out
"""
import argparse
import array
import base64
import hashlib
import io
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE if (HERE / "app.py").exists() else HERE.parent))
import app

END = 56.47
RATE = 24000
# start second, latest end, words. The gaps are where the app itself makes a sound or listens.
LINES = [
    (0.3, 3.4, "Can't read this sign? You're two letters away."),
    (3.7, 6.4, "Streetscript will never teach these six."),
    (6.6, 8.4, "Let's learn some others."),
    (9.25, 11.5, "This is T, as in tea."),
    (12.8, 15.4, "Add one mark, and it says tee."),
    (20.3, 22.5, "And the tea shop opens."),
    (26.75, 29.4, "Every sign you read comes alive."),
    (30.9, 34.4, "That was mill. It circles the letter that slipped."),
    (38.5, 41.3, "Seven signs later, remember those six?"),
    (41.8, 47.3, "Nobody taught you these. But you've met every letter in them."),
    (48.3, 51.5, "Five out of six, in our demo run."),
    (52.2, 56.3, "You don't speak the language. You can still read the street."),
]
# second the voice should be heard, listening-test clip. These are the answers the video replays.
ANSWERS = [(15.8, "tea-right"), (22.9, "bus-right"), (29.6, "mall-wrong"), (34.8, "mall-right")]
ROOM = 1.15  # the app stops listening after this


def speak(text, voice, pace, folder):
    """One line from Bulbul. It is kept, so running this again costs nothing."""
    name = hashlib.sha1(f"{voice}|{pace}|{text}".encode()).hexdigest()[:12]
    path = folder / "lines" / f"{name}.wav"
    if not path.exists():
        out = app.call(app.TTS_URL, json.dumps({"text": text, "language_code": "en-IN", "model": "bulbul:v4-flash", "speaker": voice,
                                                "pace": pace, "speech_sample_rate": RATE, "output_audio_codec": "wav"}).encode(), "application/json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(out["audios"][0]))
    return read(path)


def read(path):
    """A WAV as mono samples from -1 to 1, at RATE."""
    with wave.open(io.BytesIO(Path(path).read_bytes())) as w:
        if w.getsampwidth() != 2:
            sys.exit(f"{path} is not a 16-bit WAV.")
        step, rate, raw = w.getnchannels(), w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    x = [s / 32768 for s in raw[::step]]
    if rate == RATE or not x:
        return x
    out = []
    for i in range(int(len(x) * RATE / rate)):
        p = i * rate / RATE
        k = int(p)
        out.append(x[k] + (x[min(k + 1, len(x) - 1)] - x[k]) * (p - k))
    return out


def trim(x):
    """Cuts the quiet before and after the voice."""
    win = RATE // 100
    loud = [max((abs(s) for s in x[i:i + win]), default=0) for i in range(0, len(x), win)]
    if not loud or max(loud) < 0.02:
        return []
    on = [i for i, v in enumerate(loud) if v > max(loud) * 0.08]
    return x[max(0, on[0] - 2) * win:(on[-1] + 6) * win]


def level(x, peak):
    top = max((abs(s) for s in x), default=0)
    return [s * peak / top for s in x] if top else x


def place(track, x, start, stop):
    at, room = int(start * RATE), int((stop - start) * RATE)
    x = x[:room]
    fade = min(len(x), RATE // 50)
    for i, s in enumerate(x):
        if at + i < len(track):
            track[at + i] += s * min(1, (len(x) - i) / fade)


def save(path, track):
    data = array.array("h", (int(max(-1, min(1, s)) * 32767) for s in track))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())


def find_ffmpeg():
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("The voice track is saved, but adding it to the video needs one more package. Run this, then run the same command again:\n    pip install imageio-ffmpeg")


def join(video, voice, name="voice"):
    ffmpeg = find_ffmpeg()
    info = subprocess.run([ffmpeg, "-hide_banner", "-i", str(video)], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    out = video.with_name(f"{video.stem}-{name}.mp4")
    if "Audio:" in info:  # the music and the app's own sounds step back while the narrator speaks
        mix = ("[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,asplit[v][key];[0:a]aresample=48000,aformat=channel_layouts=stereo[m];"
               "[m][key]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=350[low];"
               "[low][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    else:
        mix = "[1:a]aresample=48000,aformat=channel_layouts=stereo,apad[a]"
    done = subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(video), "-i", str(voice), "-filter_complex", mix, "-map", "0:v:0", "-map", "[a]",
                           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        sys.exit("The video could not be made:\n" + done.stderr)
    print(f"Saved the finished video: {out}")


def add_answers(track):
    """The learner's four answers, from your own listening-test recordings."""
    for start, name in ANSWERS:
        path = Path(app.ROOT) / "clips" / "te" / f"{name}.wav"
        x = trim(read(path)) if path.exists() else []
        if x:
            place(track, level(x, 0.7), start, start + ROOM)
        print(f"{start:5.1f}s  {len(x) / RATE:4.1f} s  " + (f"your recording, {name}" if x else f"no recording at clips/te/{name}.wav, so this answer stays silent"))


def narrator(voice, folder):
    """The narrator alone, every line at its place. Returns the track and how many lines ran long."""
    track, late = [0.0] * int(END * RATE), 0
    for start, latest, text in LINES:
        room, x = latest - start, trim(speak(text, voice, 1.0, folder))
        if len(x) / RATE > room:  # a little faster, never rushed
            x = trim(speak(text, voice, round(min(1.2, len(x) / RATE / room + 0.03), 2), folder))
        long = len(x) / RATE - room
        late += long > 0.05
        place(track, level(x, 0.8), start, latest)
        print(f"{start:5.1f}s  {len(x) / RATE:4.1f} s  {text}" + (f"  <- {long:.1f} s too long, its end is cut" if long > 0.05 else ""))
    return track, late


def main():
    ask = argparse.ArgumentParser(description="Voice-over for the Streetscript demo video")
    ask.add_argument("video", nargs="?", type=Path, help="the MP4 you exported")
    ask.add_argument("--voice", default="aparna_en_edtech")
    ask.add_argument("--no-answers", action="store_true")
    got = ask.parse_args()
    if got.video and not got.video.is_file():
        sys.exit(f"There is no file at {got.video}. Check the path, and keep it in quotes.")
    folder = Path(app.ROOT) / "clips" / "voiceover"
    folder.mkdir(parents=True, exist_ok=True)
    track, late = narrator(got.voice, folder)
    if not got.no_answers:
        add_answers(track)
    save(folder / "voiceover.wav", track)
    print("\nSaved clips/voiceover/voiceover.wav. It starts at 0:00 of the video.")
    if late:
        print(f"{late} line(s) ran long. Try another voice.")
    if got.video:
        join(got.video, folder / "voiceover.wav")


if __name__ == "__main__":
    main()
