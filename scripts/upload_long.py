"""Private-only uploader. Requires explicit channel ID and durable Git history."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from long_history import begin, uploaded, thumbnail_done

LEDGER=Path("data/long_upload_history.json")

def save(history):
    LEDGER.write_text(json.dumps(history,indent=2)+"\n")
    subprocess.run(["git","add",str(LEDGER)],check=True)
    subprocess.run(["git","commit","-m","Persist long video upload state"],check=True)
    subprocess.run(["git","push","origin","HEAD:main"],check=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--run-id",required=True)
    p.add_argument("--artifact-id",required=True)
    p.add_argument("--video",default="out/long-video.mp4")
    p.add_argument("--thumbnail",default="out/long-thumbnail.png")
    p.add_argument("--metadata",default="out/long-metadata.json")
    a=p.parse_args()
    meta=json.loads(Path(a.metadata).read_text())
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",a.video]))
    streams=probe["streams"]
    if not any(s["codec_type"]=="audio" for s in streams) or not any(s["codec_type"]=="video" and s["codec_name"]=="h264" and s["width"]==1920 and s["height"]==1080 for s in streams):
        raise ValueError("Unexpected media streams")
    duration=float(probe["format"]["duration"])
    if duration<=0 or meta["chapters"][-1]["seconds"]>=duration:
        raise ValueError("Invalid duration")
    from PIL import Image
    with Image.open(a.thumbnail) as im:
        if im.size!=(1280,720) or im.format not in ("PNG","JPEG"):
            raise ValueError("Invalid thumbnail")
        im.verify()
    if Path(a.thumbnail).stat().st_size>2000000:
        raise ValueError("Thumbnail too large")
    with open(a.video,"rb") as f:
        checksum=hashlib.file_digest(f,"sha256").hexdigest()
    credentials=Credentials(None,refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],token_uri="https://oauth2.googleapis.com/token",client_id=os.environ["YOUTUBE_CLIENT_ID"],client_secret=os.environ["YOUTUBE_CLIENT_SECRET"])
    yt=build("youtube","v3",credentials=credentials,cache_discovery=False)
    channels=yt.channels().list(part="id,contentDetails",mine=True).execute()["items"]
    expected=os.environ["LONG_YOUTUBE_CHANNEL_ID"]
    if len(channels)!=1 or channels[0]["id"]!=expected:
        raise RuntimeError("Target channel mismatch")
    history=json.loads(LEDGER.read_text())
    record=history["uploads"].get(checksum)
    if record:
        if record["status"]!="uploaded" or not record["video_id"]:
            raise RuntimeError("Pending upload requires reconciliation")
        video_id=record["video_id"]
    else:
        playlist=channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        token=None
        while True:
            page=yt.playlistItems().list(part="snippet",playlistId=playlist,maxResults=50,pageToken=token).execute()
            if any(i["snippet"]["title"]==meta["title"] for i in page["items"]):
                raise RuntimeError("Matching existing title; reconcile before upload")
            token=page.get("nextPageToken")
            if not token: break
        begin(history,checksum,a.run_id,a.artifact_id,meta["title"],save)
        request=yt.videos().insert(part="snippet,status",body={"snippet":{"title":meta["title"],"description":meta["description"],"tags":meta["tags"],"categoryId":"28"},"status":{"privacyStatus":"private","selfDeclaredMadeForKids":False}},media_body=MediaFileUpload(a.video,mimetype="video/mp4",chunksize=8*1024*1024,resumable=True))
        response=None
        while response is None:
            status,response=request.next_chunk(num_retries=3)
            if status: print("Upload progress:",round(status.progress()*100),flush=True)
        video_id=response["id"]
        uploaded(history,checksum,video_id,save)
    items=yt.videos().list(part="snippet,status,processingDetails",id=video_id).execute()["items"]
    if len(items)!=1 or items[0]["snippet"]["channelId"]!=expected or items[0]["status"]["privacyStatus"]!="private":
        raise RuntimeError("Upload verification failed")
    if history["uploads"][checksum]["thumbnail"]!="complete":
        yt.thumbnails().set(videoId=video_id,media_body=MediaFileUpload(a.thumbnail)).execute(num_retries=3)
        thumbnail_done(history,checksum,save)
    print(json.dumps({"video_id":video_id,"privacy":"private","processing":items[0].get("processingDetails",{}),"sha256":checksum}))

if __name__=="__main__":
    main()
