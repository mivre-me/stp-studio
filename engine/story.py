"""อ่านเรื่องที่เขียนไว้แล้วใน stories/ (ไฟล์ข้อความ แก้คำได้เองในหน้า GitHub)

# ฉาก[:x,y,กว้าง] [torch dark flick rain green:x,y,ขนาด] [> ท่า สีหน้า wide|close|small|far ตำแหน่ง ตัวละคร + ...] [! เสียง]
(green white red คือลูกแก้วลอย  ไม่ใส่ชื่อตัวละคร = ตัวเอกของเรื่อง)
N[วิธีพูด]: คำพูด      N = ผู้เล่า ตัวอื่นดูใน story.json
"""
import json, re
from . import config

DIR = config.ROOT / "stories"


def names():
    return sorted(p.parent.name for p in DIR.glob("*/story.json"))


def load(name):
    d = DIR / name
    info = json.loads((d / "story.json").read_text("utf-8"))
    ids = {k: v["id"] for k, v in info["cast"].items()}
    cast = {v["id"]: v for v in info["cast"].values() if v.get("voice")}
    return [_episode(d / f"ep{i}.txt", info, ids, cast, name) for i in range(1, info["parts"] + 1)]


def _episode(path, info, ids, cast, name):
    ep = {"story": name, "cast": cast, "tags": info["tags"], "shots": []}
    head = {"title": "title", "sub": "subtitle", "youtube": "youtube_title", "desc": "description",
            "thumb": "thumbnail_text", "thumbshot": "thumbnail_shot", "thumborb": "thumbnail_orb"}
    for n, line in enumerate(path.read_text("utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            body, _, sfx = line[1:].partition("!")
            body, _, who = body.partition(">")
            place, *fx = body.split()
            plate, _, view = place.partition(":")
            s = {"plate": plate, "image_prompt": plate, "fx": fx, "sfx": sfx.strip() or "", "lines": [],
                 "character": bool(who.strip())}
            if plate in info.get("focus", {}):
                s["focus"] = info["focus"][plate]
            if view:
                s["view"] = [float(v) for v in view.split(",")]
            if who.strip():
                acts = []
                for one in who.split("+"):
                    pose, expr, size, x, *name = one.split()
                    acts.append({"pose": pose, "expr": expr, "size": size, "x": float(x),
                                 "who": name[0] if name else info.get("lead", "toby")})
                s["toby"], s["extra"] = acts[0], acts[1:]
            ep["shots"].append(s)
            continue
        m = re.match(r"([A-Z])\[([^\]]*)\]:\s*(.+)", line)
        if m:
            ep["shots"][-1]["lines"].append({"who": ids.get(m[1], "narrator"), "style": m[2], "text": m[3]})
            continue
        k, sep, v = line.partition(":")
        if not sep or k not in head or ep["shots"]:
            raise ValueError(f"{path.name} บรรทัด {n} อ่านไม่ออก: {line[:60]}")
        ep[head[k]] = v.strip()
    return ep
