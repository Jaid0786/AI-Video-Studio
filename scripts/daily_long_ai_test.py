import os,json,urllib.request,urllib.error,re
key=os.environ["GEMINI_API_KEY"]
base="https://generativelanguage.googleapis.com/v1beta/"
def call(path,body=None):
    req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={"x-goog-api-key":key,"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        try:
            detail=json.loads(e.read()).get("error",{})
            print("API status:",e.code,detail.get("status",""),str(detail.get("message","")).replace(key,"[REDACTED]")[:500],flush=True)
        except Exception:
            print("API status:",e.code,flush=True)
        raise
models=call("models?pageSize=100").get("models",[])
choices=[m["name"] for m in models if "generateContent" in m.get("supportedGenerationMethods",[]) and re.fullmatch(r"models/gemini-[0-9.]+-flash(?:-lite)?(?:-00[0-9])?",m["name"])]
def rank(name):
    version=re.search(r"gemini-([0-9.]+)",name).group(1)
    return tuple(map(int,version.split("."))),"lite" in name
choices=sorted(choices,key=rank,reverse=True)
print("Eligible stable models:",choices,flush=True)
for model in choices[:4]:
    print("Testing",model,flush=True)
    try:
        result=call(model+":generateContent",{"contents":[{"parts":[{"text":"Return JSON with title and captions (array of three short conversational Hindi sentences) for an illustrative tutorial about organizing files. Do not make factual product claims."}]}],"generationConfig":{"responseMimeType":"application/json","maxOutputTokens":2048}})
    except urllib.error.HTTPError as e:
        if e.code in (404,429): continue
        raise
    raw="".join(p.get("text","") for p in result["candidates"][0]["content"]["parts"] if not p.get("thought"))
    data=json.loads(raw)
    assert isinstance(data["title"],str) and len(data["captions"])==3 and all(isinstance(x,str) for x in data["captions"])
    print("Structured Hindi generation passed:",model)
    break
else:
    raise SystemExit("No eligible stable Flash model completed generation.")
