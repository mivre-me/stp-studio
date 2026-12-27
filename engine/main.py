"""python -m engine.main script|draw|speak|build"""
import json, os, sys, time
from . import config, gemini, media, script, store


def env(k, d=""):
    return os.environ.get(k, "").strip() or d


def main(step):
    config.WORK.mkdir(exist_ok=True)
    epf = config.WORK / "ep.json"
    length = env("STP_LENGTH", "test")
    if length not in config.LENGTHS:
        length = "test"
    if step == "script":
        past = [c["title"] for c in store.index()]
        if config.MOCK:
            ep = script.clean(json.loads((config.ROOT / "tests" / "mock.json").read_text("utf-8")))
        else:
            ep = script.write(env("STP_MODE", "random"), env("STP_TEXT"), env("STP_GENRE", "random"), length, past)
        print(f"เรื่อง: {ep['title']} ({len(ep['shots'])} ช็อต, {script.spoken(ep)} ตัวอักษร)")
    else:
        ep = json.loads(epf.read_text("utf-8"))
        if step == "draw":
            need = any(s["character"] and not s.get("toby") for s in ep["shots"])
            ref = media.toby_ref(store.DATA / "toby_ref.jpg") if need else b""
            media.draw(ep, ref, "1K" if env("STP_QUALITY") == "1K" else "2K")
        elif step == "speak":
            media.speak(ep, config.VOICES.get(env("STP_VOICE"), config.VOICES["deep"]))
        elif step == "build":
            from . import assemble
            ep["seconds"] = round(assemble.build(ep))
            ep["id"] = "c" + env("GITHUB_RUN_ID", str(int(time.time())))
            if not config.MOCK:
                store.add(ep)
            print(f"เสร็จ ยาว {ep['seconds']} วินาที")
    epf.write_text(json.dumps(ep, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except gemini.StudioError as e:
        print(f"::error::{str(e).replace(chr(10), ' ')}")
        sys.exit(1)
