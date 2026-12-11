"""Builds the long video's voiceover, background music, sound effects and subtitle timing.

Free, no API key. Voice: Microsoft Edge neural TTS through the `edge-tts` package.

    python scripts/long_assets.py              # full build (needs internet)
    python scripts/long_assets.py --no-voice   # music + estimated subtitles only
"""

import argparse
import array
import asyncio
import json
import math
import random
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = json.loads((ROOT / "src/long/script.json").read_text(encoding="utf-8"))
ASSETS = ROOT / "public/long"
PROPS = ROOT / "out/long-props.json"
FPS = SCRIPT["fps"]

LEAD = 0.08  # silence before the voice starts in each scene
TAIL = 0.12  # minimum silence after it
MAX_RATE = 8  # fastest speaking rate (+8%) before we give up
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


async def fit_voice():
    """Speaks all scenes calmly, speeding up only if the total exceeds the script duration."""
    rate = SCRIPT["rate"]
    total = sum(s["seconds"] for s in SCRIPT["scenes"])
    while True:
        words = []
        for scene in SCRIPT["scenes"]:
            path = ASSETS / "voice" / f"{scene['id']}.mp3"
            words.append(await speak(" ".join(scene["captions"]), rate, path))
        needs = [LEAD + w[-1][1] + TAIL for w in words]
        print(f"  voice needs {sum(needs):.2f}s of {total}s at {rate:+d}%")
        if sum(needs) <= total:
            # Never pad narration with long silent gaps. Validate extended tutorial length.
            if total >= 1200 and sum(needs) < 1200:
                raise SystemExit(f'Narration only {sum(needs):.1f}s; expand script to reach 20 minutes without silence.')
            return words, needs
        if rate >= MAX_RATE:
            raise SystemExit("The voiceover is too long. Shorten the lines in src/long/script.json.")
        rate = min(MAX_RATE, max(math.ceil((100 + rate) * sum(needs) / total - 100), rate + 3))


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

    write_music(ASSETS / "music.wav", lengths)

    # Optional: official logos you downloaded yourself, e.g. public/long/logos/canva.png
    logos = {p.stem: f"long/logos/{p.name}" for p in (ASSETS / "logos").glob("*")
             if p.suffix.lower() in {".png", ".svg", ".webp", ".jpg"}}

    PROPS.write_text(json.dumps(
        {"durations": durations, "voice": voice, "captions": captions,
         "music": "long/music.wav", "logos": logos},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {PROPS.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-voice", action="store_true")
    asyncio.run(main(not parser.parse_args().no_voice))
