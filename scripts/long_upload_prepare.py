import json, subprocess, hashlib
from pathlib import Path
from fractions import Fraction
from PIL import Image
from long_research import collect
from long_seo import build
out=Path("out")
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def main():
    video=out/"long-video.mp4"
    report=load(out/"duration-report.json")
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(video)]))
    v=next(s for s in probe["streams"] if s["codec_type"]=="video")
    duration=float(probe["format"]["duration"])
    assert 1200<=duration<=1320 and abs(duration-report["timeline_seconds"])<1
    assert (v["width"],v["height"],v["codec_name"])==(1920,1080,"h264") and Fraction(v["avg_frame_rate"])==30
    assert any(s["codec_type"]=="audio" for s in probe["streams"])
    with Image.open(out/"long-thumbnail.png") as im:
        assert im.size==(1280,720) and im.format in ("PNG","JPEG")
        im.verify()
    assert (out/"long-thumbnail.png").stat().st_size<=2000000
    with video.open("rb") as f: checksum=hashlib.file_digest(f,"sha256").hexdigest()
    keywords=["YouTube Automation","GitHub Actions","Python","Google Drive","YouTube API"]
    research=collect(keywords)
    brief={"keywords":keywords,"research":research,
    "titles":["YouTube Automation "+s for s in [
    "Kaise Banaye? Free GitHub Actions & Python Hindi Tutorial",
    "with Python and GitHub Actions | Complete Hindi Tutorial",
    "Free Setup: Google Drive to YouTube API | Hindi Tutorial",
    "Step by Step Hindi Guide | Python and Google Drive",
    "for Beginners | GitHub Actions and YouTube API Hindi",
    "Hindi Tutorial: Python Uploads and OAuth Setup",
    "Using GitHub Actions | Free Python Workflow Hindi",
    "Complete Guide in Hindi | Google Cloud and Python",
    "Private Upload Setup | GitHub Actions Hindi Tutorial",
    "Hindi Guide | Scheduling, OAuth and Duplicate Protection"]],
    "description":"""YouTube Automation सीखना चाहते हैं? इस KATARIA VERSE tutorial में Python, Google Drive और GitHub Actions की मदद से अपने वीडियो का automated upload workflow बनाना सीखें।

Learn how to configure Google Cloud, enable the YouTube Data API and Drive API, set up OAuth credentials and securely store refresh tokens in GitHub Secrets. The tutorial explains selecting files, downloading videos, preparing metadata, resumable uploads, custom thumbnails and maintaining persistent upload history.

Start with private uploads and verify the target channel before enabling a schedule. Learn how to avoid repeated uploads and troubleshoot authorization, token expiry and quota errors. Use only content you own or have permission to upload.

Official resources:
https://developers.google.com/youtube/v3
https://developers.google.com/drive/api
https://developers.google.com/identity/protocols/oauth2
https://docs.github.com/en/actions
https://console.cloud.google.com/

Free service limits, API quotas and account eligibility apply. This tutorial does not guarantee unlimited uploads or earnings. Subscribe to KATARIA VERSE for practical Hindi technology tutorials.""",
    "tags":["youtube automation","free youtube automation","github actions","python automation","hindi tutorial","youtube data api","google drive automation","google cloud","oauth tutorial","youtube upload python","automatic video upload","github secrets","resumable upload","youtube scheduling","duplicate prevention","tech hindi","python hindi","kataria verse","youtube api tutorial","automation for beginners"],
    "hashtags":["#YouTubeAutomation","#GitHubActions","#PythonAutomation","#HindiTutorial","#YouTubeAPI","#GoogleDrive","#GoogleCloud","#TechTutorial","#Automation","#KatariaVerse"],
    "engagement":{"pinned_comment":"Which automation step should we explain next?","community_posts":["Learn private YouTube uploads with Python.","Explore GitHub Actions scheduling.","What OAuth issue are you facing?"],"promotional_captions":["Build a YouTube upload workflow.","Learn Python automation in Hindi.","Start with safe private uploads."],"future_ideas":["OAuth troubleshooting","GitHub Actions basics","Drive API","Resumable uploads","Upload history"],"playlist":"Python automation Hindi","end_screen":"Related GitHub Actions tutorial"}}
    metadata=build(load("out/original-script.json"),report,brief)
    for name,data in [("long-metadata",metadata),("long-research",research),("media-validation",{"sha256":checksum,"duration":duration,"probe":probe})]:
        (out/(name+".json")).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__": main()
