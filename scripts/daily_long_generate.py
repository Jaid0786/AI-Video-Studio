import json,os,re,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
candidate=json.loads((ROOT/"out/daily-long-research.json").read_text())["candidates"][0]
key=os.environ["GEMINI_API_KEY"]
def call(path,body=None):
    req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/"+path,data=json.dumps(body).encode() if body else None,headers={"x-goog-api-key":key,"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=180) as r:return json.load(r)
model="models/gemini-3.8-flash"
prompt="""Create a DRAFT Hindi/Hinglish educational video script, 15–25 minutes, 2200–3000 spoken words. Use this news headline only as topic inspiration, not evidence of features. Do not invent current product claims, prices or capabilities. Explain general concepts with clearly illustrative examples. Return JSON object with title, scenes. Each scene has unique id, kind (title/note/tool), seconds, captions (short Hindi Devanagari sentences with English technical terms), and title/subtitle for title, title/points for note, or number/name/tagline/accent/steps/demo for tool. demo has question, answer, source (label illustrative). Use 25–40 varied scenes, four short steps per tool, concise visual text. First scene title, last scene CTA. No repeated filler. Topic: """+json.dumps(candidate,ensure_ascii=False)
r=call(model+":generateContent",{"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json","maxOutputTokens":30000}})
c=r["candidates"][0]
if c.get("finishReason")!="STOP":raise SystemExit("Incomplete generation")
d=json.loads("".join(p.get("text","") for p in c["content"]["parts"] if not p.get("thought")))
scenes=d["scenes"]
assert 25<=len(scenes)<=40
assert len({s["id"] for s in scenes})==len(scenes)
for s in scenes:
    assert re.fullmatch(r"[a-zA-Z0-9_-]+",s["id"])
    assert s["kind"] in ("title","note","tool") and isinstance(s["seconds"],(int,float)) and s["seconds"]>0
    assert isinstance(s["captions"],list) and s["captions"] and all(isinstance(x,str) and x.strip() for x in s["captions"])
    required={"title":["title","subtitle"],"note":["title","points"],"tool":["number","name","tagline","steps","demo"]}[s["kind"]]
    assert all(k in s for k in required)
words=sum(len(x.split()) for s in scenes for x in s["captions"])
assert 2000<=words<=3500,words
out={"fps":30,"width":1920,"height":1080,"voice":"hi-IN-MadhurNeural","rate":5,"scenes":scenes}
(ROOT/"out/daily-long-draft.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
(ROOT/"out/daily-long-review.json").write_text(json.dumps({"title":d["title"],"candidate":candidate,"words":words,"status":"requires_factual_and_editorial_review"},ensure_ascii=False,indent=2))
print("Draft generated:",len(scenes),"scenes;",words,"words. Review required.")
