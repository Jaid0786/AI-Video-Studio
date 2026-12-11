"""Builds the long video's voiceover, background music, sound effects and subtitle timing.

Free, no API key. Voice: Microsoft Edge neural TTS through the `edge-tts` package.

    python scripts/long_assets.py              # full build (needs internet)
    python scripts/long_assets.py --no-voice   # music + estimated subtitles only
"""

import argparse
import array
import asyncio
import json
import hashlib
import shutil
import math
import random
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = json.loads((ROOT / "src/long/script.json").read_text(encoding="utf-8"))
ASSETS = ROOT / "public/long"
PROPS = ROOT / "out/long-props.json"
FPS = SCRIPT["fps"]

LEAD = 0.08  # silence before the voice starts in each scene
TAIL = 0.12  # minimum silence after it
SAMPLE_RATE = 44100


async def speak_once(text: str, rate: int, path: Path):
    """Writes one MP3 and returns the word timings as (start, end) seconds."""
    import edge_tts

    words = []
    tts = edge_tts.Communicate(
        text, SCRIPT["voice"], rate=f"{rate:+d}%", pitch="-2Hz", boundary="WordBoundary"
    )
    with path.open("wb") as audio:
        async for chunk in tts.stream():
            if chunk["type"] == "audio":
                audio.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append((start, start + chunk["duration"] / 1e7))
    if not words:
        raise SystemExit(f"The voice service returned no word timings for: {text}")
    return words


async def speak(text: str, rate: int, path: Path):
    """Retry transient TTS failures with a fresh connection and bounded backoff."""
    for attempt in range(5):
        try:
            return await speak_once(text, rate, path)
        except (Exception, SystemExit) as error:
            path.unlink(missing_ok=True)
            if attempt == 4:
                raise
            delay = 5 * 2 ** attempt
            print(f"TTS retry {attempt + 1}/4 for {path.name}: {type(error).__name__}; waiting {delay}s", flush=True)
            await asyncio.sleep(delay)


CACHE = ROOT / ".long-audio-cache"
PREVIEW = False
MEASURE = False

def probe(path):
    value = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)], text=True).strip())
    if not math.isfinite(value) or value <= 0:
        raise ValueError("Invalid audio duration")
    return value

async def cached_voice(text, rate, path):
    key = hashlib.sha256(json.dumps([text, SCRIPT["voice"], rate, "-2Hz", "WordBoundary", "v1"], ensure_ascii=False).encode()).hexdigest()
    CACHE.mkdir(exist_ok=True)
    audio, timing = CACHE / (key + ".mp3"), CACHE / (key + ".json")
    try:
        timed = json.loads(timing.read_text())
        if not timed or any(len(w) != 2 or not 0 <= w[0] <= w[1] for w in timed):
            raise ValueError("Invalid timings")
        probe(audio)
        shutil.copyfile(audio, path)
        return timed
    except (OSError, ValueError, TypeError, subprocess.CalledProcessError):
        timed = await speak(text, rate, path)
        probe(path)
        shutil.copyfile(path, audio)
        timing.write_text(json.dumps(timed))
        return timed

async def fit_voice():
    """Generate narration at the approved fixed rate and measure MP3 durations."""
    rate = SCRIPT["rate"]
    if rate != 5:
        raise SystemExit("Expected fixed +5% narration rate.")
    words, needs, report = [], [], []
    for scene in SCRIPT["scenes"]:
        path = ASSETS / "voice" / f"{scene['id']}.mp3"
        timed = await cached_voice(" ".join(scene["captions"]), rate, path)
        duration = probe(path)
        length = LEAD + max(duration, timed[-1][1]) + TAIL
        words.append(timed)
        needs.append(length)
        report.append({"id": scene["id"], "audio_seconds": duration, "timeline_seconds": length})
        print(f"{scene['id']}: audio={duration:.2f}s timeline={length:.2f}s", flush=True)
    total = sum(needs)
    (PROPS.parent / "duration-report.json").write_text(json.dumps({"preview": PREVIEW, "scenes": report, "audio_seconds": sum(x["audio_seconds"] for x in report), "timeline_seconds": total}, indent=2))
    print(f"Measured timeline: {total:.2f}s at +5%")
    if not PREVIEW and not 1200 <= total <= 1320:
        raise SystemExit("Narration outside 20–22 minutes; inspect duration-report.json.")
    if PREVIEW and total < 40:
        raise SystemExit("Selected preview scene is shorter than 40 seconds.")
    return words, needs


def caption_times(captions: list, words: list, seconds: float):
    """Start/end (seconds inside the scene) for each subtitle chunk."""
    counts = [len(c.split()) for c in captions]
    total = sum(counts)
    starts, seen = [], 0
    for count in counts:
        if words:
            index = min(len(words) - 1, round(seen * len(words) / total))
            starts.append(LEAD + words[index][0])
        else:
            starts.append(LEAD + (seconds - LEAD - 0.4) * seen / total)
        seen += count
    starts[0] = LEAD if words else 0.1
    return list(zip(starts, starts[1:] + [min(seconds - 0.05, LEAD + words[-1][1] + 0.12) if words else seconds - 0.05]))


def write_music(path: Path, lengths: list) -> None:
    """Original ambient pad, soft pulse and a whoosh at every scene change."""
    total = sum(lengths)
    n = int(total * SAMPLE_RATE)
    out = array.array("f", [0.0]) * n
    chords = [(110.0, 164.81, 261.63), (87.31, 174.61, 220.0),
              (130.81, 196.0, 329.63), (98.0, 146.83, 246.94)]
    bar = total / 8
    for i in range(8):
        a, b = int(i * bar * SAMPLE_RATE), min(n, int((i + 1) * bar * SAMPLE_RATE))
        for freq in chords[i % 4]:
            step = 2 * math.pi * freq / SAMPLE_RATE
            for k in range(a, b):
                edge = min(1.0, (k - a) / (0.6 * SAMPLE_RATE), (b - k) / (0.6 * SAMPLE_RATE))
                out[k] += 0.05 * edge * (math.sin(step * k) + 0.3 * math.sin(2.003 * step * k))
    beat = 0.625  # 96 BPM
    for i in range(int(total / beat)):
        a = int(i * beat * SAMPLE_RATE)
        for k in range(min(n - a, int(0.25 * SAMPLE_RATE))):
            t = k / SAMPLE_RATE
            out[a + k] += 0.12 * math.exp(-t * 18) * math.sin(2 * math.pi * 55 * t)
    rng = random.Random(7)
    cut = 0.0
    for seconds in lengths[:-1]:
        cut += seconds
        a, length, low = int((cut - 0.35) * SAMPLE_RATE), int(0.6 * SAMPLE_RATE), 0.0
        for k in range(length):
            p = k / length
            low += (0.02 + 0.25 * p) * (rng.uniform(-1, 1) - low)
            out[a + k] += 0.28 * math.sin(math.pi * p) ** 2 * low
    samples = array.array("h", (int(32767 * max(-1.0, min(1.0, v))) for v in out))
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        f.writeframes(samples.tobytes())


async def main(with_voice: bool) -> None:
    (ASSETS / "voice").mkdir(parents=True, exist_ok=True)
    PROPS.parent.mkdir(exist_ok=True)
    if with_voice:
        words, lengths = await fit_voice()
    else:
        lengths = [s["seconds"] for s in SCRIPT["scenes"]]
        words = [[] for _ in lengths]

    if MEASURE:
        return
    voice, captions, offset, cuts = [], [], 0.0, [0]
    for scene, timed, seconds in zip(SCRIPT["scenes"], words, lengths):
        if with_voice:
            voice.append({"src": f"long/voice/{scene['id']}.mp3",
                          "from": round((offset + LEAD) * FPS)})
        for text, (start, end) in zip(scene["captions"],
                                      caption_times(scene["captions"], timed, seconds)):
            captions.append({"text": text, "from": round((offset + start) * FPS),
                             "to": round((offset + end) * FPS)})
        offset += seconds
        cuts.append(round(offset * FPS))
    durations = [b - a for a, b in zip(cuts, cuts[1:])]

    write_music(ASSETS / "music.wav", [40] if PREVIEW else lengths)

    # Optional: official logos you downloaded yourself, e.g. public/long/logos/canva.png
    logos = {p.stem: f"long/logos/{p.name}" for p in (ASSETS / "logos").glob("*")
             if p.suffix.lower() in {".png", ".svg", ".webp", ".jpg"}}

    PROPS.write_text(json.dumps(
        {"durations": durations, "sceneIds": [s["id"] for s in SCRIPT["scenes"]], "voice": voice, "captions": captions,
         "music": "long/music.wav", "logos": logos},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {PROPS.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-voice", action="store_true")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--measure", action="store_true")
    args = parser.parse_args()
    PREVIEW, MEASURE = args.preview, args.measure
    if PREVIEW:
        SCRIPT["scenes"] = [s for s in SCRIPT["scenes"] if s["id"] == "github_actions_configuration"]
    asyncio.run(main(not args.no_voice))
