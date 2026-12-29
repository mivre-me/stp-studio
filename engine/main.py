"""python -m engine.main script|draw|speak|build

script กับ draw ทำครั้งเดียวทั้งเรื่อง speak กับ build ทำทีละตอนตาม STP_PART
"""
import json, os, sys, time
from . import config, gemini, media, script, store, story


def env(k, d=""):
    return os.environ.get(k, "").strip() or d


def number(k, d):
    v = env(k)
    return int(v) if v.isdigit() else d


def path(part):
    return config.WORK / f"ep{part}.json"


def save(part, ep):
    path(part).write_text(json.dumps(ep, ensure_ascii=False, indent=1), "utf-8")


def write():
    """คืนบทของทุกตอน"""
    mode, text = env("STP_MODE", "random"), env("STP_TEXT")
    genre, parts = env("STP_GENRE", "random"), min(3, max(1, number("STP_PARTS", 1)))
    if mode == "ready":
        if text not in story.names():
            raise gemini.StudioError(f"ไม่พบเรื่องพร้อมใช้ชื่อ {text}")
        return [script.clean(ep) for ep in story.load(text)]
    if config.MOCK:
        return [script.clean(json.loads((config.ROOT / "tests" / "mock.json").read_text("utf-8")))]
    past = [c["title"] for c in store.index()]
    if parts > 1:
        if not config.RIG:
            raise gemini.StudioError("ซีรีส์ใช้ได้กับโทบี้ตัวประจำเท่านั้น")
        return script.series(mode, text, genre, parts, list(dict.fromkeys(past)))
    length = env("STP_LENGTH", "test")
    return [script.write(mode, text, genre, length if length in config.LENGTHS else "test", past)]


def main(step):
    config.WORK.mkdir(exist_ok=True)
    part = number("STP_PART", 1)
    size = "1K" if env("STP_QUALITY") == "1K" else "2K"
    if step == "script":
        if not config.API_KEY and not config.MOCK:      # เช็กก่อน จะได้ไม่ไปล้มกลางทาง
            raise gemini.StudioError("ยังไม่ได้ใส่ GEMINI_API_KEY ใน Settings > Secrets > Actions")
        eps = write()
        for k, ep in enumerate(eps, 1):
            ep.update(part=k, parts=len(eps))
            save(k, ep)
            print(f"ตอนที่ {k}: {ep['title']} {ep.get('subtitle', '')} ({len(ep['shots'])} ช็อต, {script.spoken(ep)} ตัวอักษร)")
        if env("GITHUB_OUTPUT"):
            with open(env("GITHUB_OUTPUT"), "a", encoding="utf-8") as f:
                f.write(f"parts={json.dumps(list(range(1, len(eps) + 1)))}\n")
        return
    if step == "draw":
        eps = [json.loads(p.read_text("utf-8")) for p in sorted(config.WORK.glob("ep?.json"))]
        if all(s.get("plate") for ep in eps for s in ep["shots"]):
            media.draw_plates(eps, size)
        else:
            need = any(s["character"] and not s.get("toby") for s in eps[0]["shots"])
            media.draw(eps[0], media.toby_ref(store.DATA / "toby_ref.jpg") if need else b"", size)
        for ep in eps:
            save(ep["part"], ep)
        return
    ep = json.loads(path(part).read_text("utf-8"))
    if step == "speak":
        media.speak(ep, config.VOICES.get(env("STP_VOICE"), config.VOICES["friend"]))
    elif step == "build":
        from . import assemble
        ep["seconds"] = round(assemble.build(ep))
        ep["id"] = f"c{env('GITHUB_RUN_ID', str(int(time.time())))}{part}"
        if not config.MOCK:
            store.add(ep)
        print(f"เสร็จ ยาว {ep['seconds'] // 60}:{ep['seconds'] % 60:02d} นาที")
    save(part, ep)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except gemini.StudioError as e:
        print(f"::error::{str(e).replace(chr(10), ' ')}")
        sys.exit(1)
