"""Persist upload state before network operations using a caller-provided durable save."""
from datetime import datetime, timezone

def begin(history, checksum, run_id, artifact_id, title, save):
    records = history["uploads"]
    if checksum in records:
        raise RuntimeError("Existing upload record: reconcile or retry thumbnail only")
    if any(r["status"] == "pending" for r in records.values()):
        raise RuntimeError("Unresolved pending upload; manual reconciliation required")
    records[checksum] = {"status":"pending","run_id":str(run_id),"artifact_id":str(artifact_id),"title":title,"created_at":datetime.now(timezone.utc).isoformat(),"privacy":"private","thumbnail":"pending","video_id":None}
    save(history)

def uploaded(history, checksum, video_id, save):
    if not video_id or history["uploads"][checksum]["status"] != "pending":
        raise ValueError("Invalid upload transition")
    history["uploads"][checksum].update(status="uploaded",video_id=video_id)
    save(history)

def thumbnail_done(history, checksum, save):
    record = history["uploads"][checksum]
    if record["status"] != "uploaded" or not record["video_id"]:
        raise ValueError("No confirmed upload")
    record["thumbnail"]="complete"
    save(history)
