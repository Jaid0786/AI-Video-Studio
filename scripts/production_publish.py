import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

def select(history, uploads, day):
    slot = history[day]
    matches = [(sha, r) for sha, r in uploads.items() if str(r.get("run_id")) == str(slot["run_id"])]
    if len(matches) != 1:
        raise RuntimeError("Expected exactly one production upload")
    sha, record = matches[0]
    if record["status"] != "uploaded" or record["thumbnail"] != "complete" or not record["video_id"]:
        raise RuntimeError("Upload or thumbnail incomplete")
    return sha, record

def main():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    p = argparse.ArgumentParser()
    p.add_argument("--publish", action="store_true")
    a = p.parse_args()
    day = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
    history = json.loads(Path("data/production_long_history.json").read_text())
    uploads = json.loads(Path("data/long_upload_history.json").read_text())["uploads"]
    run_id = os.environ.get("PRODUCTION_RUN_ID")
    if run_id:
        days = [d for d, slot in history.items() if str(slot["run_id"]) == run_id]
        if len(days) != 1: raise RuntimeError("Expected exactly one production slot for completed run")
        day = days[0]
    sha, record = select(history, uploads, day)
    c = Credentials(None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token", client_id=os.environ["YOUTUBE_CLIENT_ID"], client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
    yt = build("youtube", "v3", credentials=c, cache_discovery=False)
    expected = os.environ["LONG_YOUTUBE_CHANNEL_ID"]
    def read():
        items = yt.videos().list(part="snippet,status,processingDetails", id=record["video_id"]).execute(num_retries=3)["items"]
        if len(items) != 1 or items[0]["snippet"]["channelId"] != expected:
            raise RuntimeError("Channel mismatch")
        return items[0]
    video = read()
    for attempt in range(50):
        state = video["processingDetails"]["processingStatus"]
        if state == "succeeded": break
        if state != "processing" or not a.publish: raise RuntimeError("Processing incomplete: "+state)
        time.sleep(60)
        video = read()
    else: raise RuntimeError("Processing timeout; video remains private")
    if video["status"]["privacyStatus"] not in ("private", "public"):
        raise RuntimeError("Unexpected privacy")
    if not a.publish:
        print("Dry run passed; no privacy change")
        return
    if video["status"]["privacyStatus"] == "private":
        yt.videos().update(part="status", body={"id":record["video_id"],"status":{**{k:video["status"][k] for k in ("selfDeclaredMadeForKids","license","embeddable","publicStatsViewable") if k in video["status"]},"privacyStatus":"public"}}).execute()
    if read()["status"]["privacyStatus"] != "public":
        raise RuntimeError("Public status not confirmed")
    history[day].update(status="published",video_id=record["video_id"],video_sha256=sha)
    Path("data/production_long_history.json").write_text(json.dumps(history,indent=2)+"\n")

if __name__ == "__main__":
    main()
