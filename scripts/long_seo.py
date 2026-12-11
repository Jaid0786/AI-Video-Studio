"""Independent long-video SEO metadata foundation; no publishing side effects."""
import argparse
import json
from pathlib import Path
from long_chapters import chapters, format_chapters

def tag_cost(tags):
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags)-1)

def build(script, report, brief):
    items = chapters(report, script)
    titles = list(dict.fromkeys(brief["titles"]))
    if len(titles) < 10 or any(not t or len(t)>100 for t in titles):
        raise ValueError("Ten distinct valid title candidates required")
    keywords = brief["keywords"]
    def score(t):
        return (sum(k.casefold() in t.casefold() for k in keywords), 65 <= len(t) <= 95, -abs(len(t)-80))
    title = max(titles, key=score)
    tags = []
    for t in dict.fromkeys(brief["tags"]):
        if tag_cost(tags+[t]) <= 490:
            tags.append(t)
    hashtags = list(dict.fromkeys(brief["hashtags"]))[:15]
    if any(not h.startswith("#") or any(c.isspace() for c in h) for h in hashtags):
        raise ValueError("Invalid hashtag")
    description = brief["description"].strip() + "\n\nChapters\n" + format_chapters(items) + "\n\n" + " ".join(hashtags)
    if len(description.encode("utf-8")) > 5000:
        raise ValueError("Description exceeds API byte limit")
    if not brief.get("research"):
        raise ValueError("Research evidence required")
    return {"title":title,"description":description,"tags":tags,"hashtags":hashtags,"chapters":items,"research":brief["research"],"title_candidates":[{"title":t,"heuristic":score(t)} for t in titles],"engagement":brief.get("engagement",{}),"validation":{"title_characters":len(title),"description_bytes":len(description.encode("utf-8")),"tag_cost":tag_cost(tags),"hashtag_count":len(hashtags),"research_independently_verified":False}}

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--brief",required=True)
    p.add_argument("--report",default="out/duration-report.json")
    p.add_argument("--script",default="src/long/script.json")
    p.add_argument("--output",default="out/long-metadata.json")
    a=p.parse_args()
    load=lambda f:json.loads(Path(f).read_text(encoding="utf-8"))
    result=build(load(a.script),load(a.report),load(a.brief))
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
