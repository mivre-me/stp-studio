"""เก็บรายการคลิปใน branch 'data' (มี commit เดียวเสมอ repo จึงไม่บวม) และคลิปเต็มใน Releases"""
import json, os, shutil, subprocess, time
from . import config

DATA = config.ROOT / "data"
KEEP = 40                       # เก็บตัวอย่างไว้กี่คลิปล่าสุด


def git(*a, cwd=None, check=True):
    p = subprocess.run(["git", *a], cwd=cwd or config.ROOT, capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(f"git {a[0]}: {p.stderr.strip()[-400:]}")
    return p


def pull():
    """ดึง data ล่าสุดเป็นโฟลเดอร์ คืนค่า commit เดิม ('' ถ้ายังไม่มี)"""
    keep = DATA / "toby_ref.jpg"
    ref = keep.read_bytes() if keep.exists() else None
    git("worktree", "remove", "--force", str(DATA), check=False)
    shutil.rmtree(DATA, ignore_errors=True)
    git("worktree", "prune")
    old = ""
    if git("ls-remote", "--heads", "origin", "data").stdout.strip():
        git("fetch", "--depth=1", "origin", "+data:refs/remotes/origin/data")
        old = git("rev-parse", "refs/remotes/origin/data").stdout.strip()
        git("worktree", "add", "--detach", str(DATA), old)
    DATA.mkdir(exist_ok=True)
    if ref and not keep.exists():
        keep.write_bytes(ref)
    return old


def index():
    f = DATA / "index.json"
    return json.loads(f.read_text("utf-8")) if f.exists() else []


def change(edit, tries=14):
    """แก้ data แล้ว push ทับแบบปลอดภัย ถ้ามีงานอื่น push ตัดหน้าจะดึงใหม่แล้วแก้ซ้ำ"""
    for n in range(tries):
        old = pull()
        clips = edit(index())
        (DATA / "index.json").write_text(json.dumps(clips, ensure_ascii=False, indent=1), "utf-8")
        env = {"GIT_INDEX_FILE": str(config.ROOT / ".data-index")}
        def g(*a):
            p = subprocess.run(["git", f"--work-tree={DATA}", *a], cwd=config.ROOT, env={**os.environ, **env},
                               capture_output=True, text=True)
            if p.returncode:
                raise RuntimeError(p.stderr[-400:])
            return p.stdout.strip()
        (config.ROOT / ".data-index").unlink(missing_ok=True)
        g("add", "-A", "-f", ".")
        c = g("-c", "user.name=stp-studio", "-c", "user.email=stp-studio@users.noreply.github.com",
              "commit-tree", g("write-tree"), "-m", "data")
        p = git("push", f"--force-with-lease=data:{old}", "origin", f"{c}:refs/heads/data", check=False)
        if p.returncode == 0:
            return
        print("มีงานอื่นบันทึกพร้อมกัน ลองใหม่")
        time.sleep(3 + n * 3 + os.getpid() % 7)
    raise RuntimeError("บันทึกรายการคลิปไม่สำเร็จ")


def add(ep):
    w = config.WORK
    subprocess.run(["gh", "release", "delete", ep["id"], "--yes", "--cleanup-tag"], cwd=config.ROOT, capture_output=True)
    subprocess.run(["gh", "release", "create", ep["id"], str(w / "full.mp4"), str(w / "thumb.jpg"),
                    "--title", ep["youtube_title"], "--notes", "STP Studio"], check=True, cwd=config.ROOT)
    meta = {k: ep.get(k) for k in ("id", "title", "youtube_title", "description", "tags", "seconds", "subtitle", "part", "parts")}
    meta.update(status="review", created=int(time.time()))

    def edit(clips):
        d = DATA / "clips" / ep["id"]
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy(w / "preview.mp4", d)
        shutil.copy(w / "thumb.jpg", d)
        if os.environ.get("STP_REPLACE") == "1":     # ทำตอนเดิมใหม่: แทนที่ในรายการ (คลิปเก่ายังอยู่ใน Releases)
            same = lambda c: c["title"] == ep["title"] and c.get("part") == ep.get("part")
            for c in clips:
                if same(c):
                    shutil.rmtree(DATA / "clips" / c["id"], ignore_errors=True)
            at = next((k for k, c in enumerate(clips) if same(c)), 0)
            clips = [c for c in clips if not same(c)]
            clips.insert(at, meta)
            return clips
        clips = [meta] + [c for c in clips if c["id"] != ep["id"]]
        for c in clips[KEEP:]:
            shutil.rmtree(DATA / "clips" / c["id"], ignore_errors=True)
        return clips
    change(edit)


def update(cid, **kw):
    def edit(clips):
        for c in clips:
            if c["id"] == cid:
                c.update(kw)
        return clips
    change(edit)


if __name__ == "__main__":
    pull()
