"""Generate chapters from measured scene durations, never estimated script timings."""
import json
from pathlib import Path
from decimal import Decimal
import argparse

def chapters(report, script):
    scenes = report["scenes"]
    expected = script["scenes"]
    if report.get("preview") or [s["id"] for s in scenes] != [s["id"] for s in expected]:
        raise ValueError("Full measured scene order required")
    elapsed = Decimal(0)
    result = []
    for measured, scene in zip(scenes, expected):
        duration = Decimal(str(measured["timeline_seconds"]))
        if not duration.is_finite() or duration <= 0:
            raise ValueError("Invalid scene duration")
        start = int(elapsed)
        if not result or start - result[-1]["seconds"] >= 10:
            result.append({"seconds": start, "title": scene.get("title") or scene.get("name") or scene["id"]})
        elapsed += duration
    if int(elapsed) - result[-1]["seconds"] < 10:
        result.pop()
    if len(result) < 3 or abs(elapsed - Decimal(str(report["timeline_seconds"]))) > Decimal("0.1"):
        raise ValueError("Invalid chapter timeline")
    return result

def format_chapters(items):
    return "\n".join(f'{x["seconds"]//60:02d}:{x["seconds"]%60:02d} {x["title"]}' for x in items)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", default="out/duration-report.json")
    p.add_argument("--script", default="src/long/script.json")
    args = p.parse_args()
    print(format_chapters(chapters(json.loads(Path(args.report).read_text()), json.loads(Path(args.script).read_text()))))
