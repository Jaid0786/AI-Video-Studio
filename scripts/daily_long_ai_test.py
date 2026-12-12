import os,json,urllib.request,urllib.parse
key=os.environ["GEMINI_API_KEY"]
base="https://generativelanguage.googleapis.com/v1beta/"
def call(path,body=None):
    req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={"x-goog-api-key":key,"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=90) as response:
        return json.load(response)
models=call("models").get("models",[])
choices=[m["name"] for m in models if "generateContent" in m.get("supportedGenerationMethods",[]) and "flash" in m["name"] and not any(x in m["name"] for x in ("image","audio","tts","preview","experimental","exp"))]
if not choices: raise SystemExit("No eligible Flash model")
model=sorted(choices,key=lambda x:("lite" not in x,x))[0]
result=call(model+":generateContent",{"contents":[{"parts":[{"text":"Return JSON with title and captions (array of three short conversational Hindi sentences) for an illustrative tutorial about organizing files. Do not make factual product claims."}]}],"generationConfig":{"responseMimeType":"application/json","maxOutputTokens":2048}})
raw="".join(p.get("text","") for p in result["candidates"][0]["content"]["parts"] if not p.get("thought"))
data=json.loads(raw)
assert isinstance(data["title"],str) and len(data["captions"])==3 and all(isinstance(x,str) for x in data["captions"])
print("Structured Hindi generation passed:",model)
