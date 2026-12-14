"""Collect fresh official AI news candidates; never publish automatically."""
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FEEDS = {
    "OpenAI": "https://openai.com/news/rss.xml",
    "Google AI": "https://blog.google/technology/ai/rss/",
    "GitHub": "https://github.blog/feed/",
    "NASA": "https://www.nasa.gov/feed/",
    "Windows": "https://blogs.windows.com/feed/",
    "Microsoft": "https://www.microsoft.com/en-us/microsoft-365/blog/feed/",
    "Hugging Face": "https://huggingface.co/blog/feed.xml",
    "Mozilla": "https://blog.mozilla.org/en/feed/",
    "ESA": "https://www.esa.int/rssfeed/Our_Activities/Space_Science",
    "NSF": "https://www.nsf.gov/rss/rss_www_news.xml",
    "NIH": "https://www.nih.gov/news-events/news-releases/feed",
    "Smithsonian": "https://www.smithsonianmag.com/rss/history/",
    "APA": "https://www.apa.org/news/press/releases/rss",
    "NOAA": "https://www.noaa.gov/rss.xml",
}
ROTATION = [
    ("Space & Universe", ("NASA", "ESA")),
    ("Science & Mystery", ("NSF", "NOAA")),
    ("Human Body", ("NIH",)),
    ("AI & Technology", ("OpenAI", "Google AI", "GitHub", "Mozilla", "Hugging Face")),
    ("Psychology", ("APA", "NIH")),
    ("History & Archaeology", ("Smithsonian",)),
    ("Amazing Nature & Earth Facts", ("NOAA", "NSF", "NASA")),
]
def normalize(value):
    return " ".join(re.findall(r"\w+", value.casefold()))
def main():
    history = ROOT / "data/daily_long_history.json"
    used = json.loads(history.read_text()) if history.exists() else []
    seen = {normalize(x["title"]) for x in used}
    urls = {x["url"] for x in used}
    candidates, errors = [], {}
    now = datetime.now(timezone.utc)
    category, preferred = ROTATION[(now + timedelta(hours=5, minutes=30)).weekday()]
    from daily_long_verify import HOSTS
    for provider in preferred:
        feed = FEEDS[provider]
        try:
            with urlopen(Request(feed, headers={"User-Agent":"KatariaVerseResearch/1.0"}), timeout=20) as response:
                root = ET.fromstring(response.read(2000000))
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                url = (item.findtext("link") or "").strip()
                host = urlparse(url).hostname or ""
                if not title or urlparse(url).scheme != "https" or host not in HOSTS:
                    continue
                try:
                    published = parsedate_to_datetime(item.findtext("pubDate") or "")
                    if published.tzinfo is None:
                        published = published.replace(tzinfo=timezone.utc)
                except (ValueError, TypeError):
                    continue
                key = normalize(title)
                if key in seen or url in urls or not now-timedelta(days=365) <= published <= now:
                    continue
                seen.add(key)
                urls.add(url)
                candidates.append({"title":title,"url":url,"provider":provider,"category":category,"published":published.isoformat(),"status":"requires_claim_verification"})
        except Exception as exc:
            errors[provider] = type(exc).__name__
    candidates.sort(key=lambda x:(x["provider"] in preferred, x["published"]), reverse=True)
    out = ROOT / "out/daily-long-research.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"candidates":candidates,"errors":errors,"preferred_category":category},ensure_ascii=False,indent=2))
    if not candidates:
        raise SystemExit("No fresh unused official candidates; stop safely.")
    print(f"Category: {category}; collected {len(candidates)} candidates; verification required.")
if __name__ == "__main__":
    main()
