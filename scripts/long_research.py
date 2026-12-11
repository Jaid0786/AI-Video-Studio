"""Collect public RSS trend evidence without inventing popularity metrics."""
import json
import re
import argparse
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from pathlib import Path

FEEDS = {
    "google_trends_india": "https://trends.google.com/trending/rss?geo=IN",
    "github_blog": "https://github.blog/feed/",
    "google_developers": "https://developers.googleblog.com/en/feed/",
}
def collect(keywords):
    terms = [k.casefold() for k in keywords if len(k.strip()) >= 3]
    results = []
    for name, url in FEEDS.items():
        entry = {"source":name,"url":url,"checked_at":datetime.now(timezone.utc).isoformat(),"matches":[]}
        try:
            with urlopen(Request(url,headers={"User-Agent":"KatariaVerseResearch/1.0"}),timeout=15) as response:
                raw = response.read(2000001)
            if len(raw)>2000000:
                raise ValueError("Feed too large")
            root = ElementTree.fromstring(raw)
            for item in root.findall(".//item"):
                title = item.findtext("title","")
                matched = [k for k in terms if k in title.casefold()]
                if matched:
                    entry["matches"].append({"title":title,"url":item.findtext("link",""),"published":item.findtext("pubDate",""),"matched_terms":matched})
            entry["status"]="ok"
        except (OSError,ValueError,ElementTree.ParseError) as exc:
            entry["status"]="unavailable"
            entry["error_type"]=type(exc).__name__
        results.append(entry)
    return {"sources":results,"limitations":["RSS matches are evidence of mentions, not measured search volume or CTR.","YouTube suggestions and competitor metrics are not collected by this module."],"trend_confirmed":any(x["matches"] for x in results if x["source"]=="google_trends_india")}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("keywords",nargs="+")
    p.add_argument("--output",default="out/long-research.json")
    a=p.parse_args()
    path=Path(a.output)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(collect(a.keywords),ensure_ascii=False,indent=2),encoding="utf-8")
