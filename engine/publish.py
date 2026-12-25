"""อัปโหลดคลิปที่อนุมัติแล้วขึ้น YouTube หรือทิ้งคลิป"""
import os, re, subprocess, sys
import requests
from . import config, store

CID = os.environ.get("STP_CLIP", "")
ACTION = os.environ.get("STP_ACTION", "")


def fail(msg):
    print(f"::error::{msg}")
    sys.exit(1)


def token():
    v = {k: os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")}
    if not all(v.values()):
        fail("ยังไม่ได้เชื่อม YouTube: ขาด " + ", ".join(k for k, x in v.items() if not x))
    r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": v["YT_CLIENT_ID"], "client_secret": v["YT_CLIENT_SECRET"],
        "refresh_token": v["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    if r.status_code != 200:
        fail(f"สิทธิ์ YouTube หมดอายุหรือไม่ถูกต้อง ต้องขอ refresh token ใหม่ ({r.json().get('error', r.status_code)})")
    return r.json()["access_token"]


def main():
    if not re.fullmatch(r"c\d+", CID):
        fail("รหัสคลิปไม่ถูกต้อง")
    store.pull()
    clip = next((c for c in store.index() if c["id"] == CID), None)
    if not clip:
        fail("ไม่พบคลิปนี้")
    if ACTION == "reject":
        store.update(CID, status="rejected")
        return
    if ACTION not in ("public", "unlisted", "private"):
        fail("คำสั่งไม่ถูกต้อง")
    if clip.get("youtube"):
        fail("คลิปนี้ขึ้น YouTube แล้ว")
    head = {"Authorization": f"Bearer {token()}"}
    config.WORK.mkdir(exist_ok=True)
    subprocess.run(["gh", "release", "download", CID, "-D", str(config.WORK), "--clobber"], check=True, cwd=config.ROOT)
    f = config.WORK / "full.mp4"
    body = {"snippet": {"title": clip["youtube_title"], "description": clip["description"], "tags": clip["tags"],
                        "categoryId": "24", "defaultLanguage": "th", "defaultAudioLanguage": "th"},
            "status": {"privacyStatus": ACTION, "selfDeclaredMadeForKids": False}}
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      json=body, timeout=60, headers={**head, "X-Upload-Content-Type": "video/mp4",
                                                      "X-Upload-Content-Length": str(f.stat().st_size)})
    if r.status_code != 200:
        fail(f"YouTube ไม่รับคลิป: {r.status_code} {r.text[:300]}".replace("\n", " "))
    with f.open("rb") as fh:
        r = requests.put(r.headers["Location"], data=fh, headers={**head, "Content-Type": "video/mp4"}, timeout=1800)
    if r.status_code not in (200, 201):
        fail(f"อัปโหลดไม่สำเร็จ: {r.status_code} เช็กใน YouTube Studio ก่อนกดซ้ำ")
    vid = r.json()["id"]
    store.update(CID, status="published", youtube=vid, privacy=ACTION)
    r = requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}", timeout=120,
                      headers={**head, "Content-Type": "image/jpeg"}, data=(config.WORK / "thumb.jpg").read_bytes())
    if r.status_code != 200:
        print("::warning::คลิปขึ้นแล้ว แต่ตั้งภาพปกไม่ได้ (ช่องต้องยืนยันเบอร์โทรก่อน)")
    print(f"ขึ้นแล้ว https://youtu.be/{vid}")


if __name__ == "__main__":
    main()
