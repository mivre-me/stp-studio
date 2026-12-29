"""สร้างภาพและเสียงของแต่ละช็อต"""
import shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from . import config, gemini


def run(cmd):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"{cmd[0]} failed: {p.stderr[-1500:]}")
    return p


def toby_ref(path):
    """ภาพต้นแบบโทบี้ สร้างครั้งแรกครั้งเดียว แล้วใช้คุมหน้าตาทุกคลิป"""
    if path.exists() or config.MOCK:
        return path.read_bytes() if path.exists() else b""
    b = gemini.image(f"Character reference sheet on a plain mid-grey background: {config.TOBY}. "
                     "Same person shown three times: full body front view, full body three-quarter view, and "
                     f"head close-up with an anxious expression. Even soft light. {config.STYLE}", size="2K")
    if not b:
        raise gemini.StudioError("สร้างภาพต้นแบบโทบี้ไม่สำเร็จ ลองใหม่อีกครั้ง")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b)
    return b


def _mock_image(i):
    y, x = np.mgrid[0:768, 0:1376].astype(np.float32)
    g = np.exp(-(((x - 700) / 420) ** 2 + ((y - 330) / 260) ** 2))
    im = np.stack([40 + 90 * g, 30 + 80 * g, 20 + (60 + 25 * (i % 4)) * g], -1).astype(np.uint8)
    cv2.rectangle(im, (560, 200), (820, 640), (25, 22, 20), -1)
    cv2.circle(im, (690, 330), 60, (70, 190, 230), -1, cv2.LINE_AA)
    return cv2.imencode(".jpg", im)[1].tobytes()


def draw_plates(eps, size):
    """ฉากของซีรีส์ วาดครั้งเดียวใช้ร่วมกันทุกตอน เรื่องใน stories/ มีภาพมาให้แล้ว"""
    d = config.WORK / "img"
    d.mkdir(parents=True, exist_ok=True)
    want = {}
    for ep in eps:
        for s in ep["shots"]:
            s["img"] = s["plate"] + ".jpg"
            want.setdefault(s["plate"], (ep.get("story"), s["image_prompt"]))
    todo = []
    for name, (story, prompt) in want.items():
        src = config.ROOT / "stories" / str(story) / "plates" / f"{name}.jpg"
        if story and src.exists():
            shutil.copy(src, d / f"{name}.jpg")
        elif not (d / f"{name}.jpg").exists():
            todo.append((name, prompt))

    def one(job, anchor=None):
        name, prompt = job
        if config.MOCK:
            b = _mock_image(len(name))
        else:
            note = ("Reference image 1 sets the art style and colour grade only. Do not copy its composition."
                    if anchor else "")
            rule = "Background plate only: nobody present, no people, no silhouettes, no hands, no readable text."
            b = (gemini.image(f"{config.STYLE}\nScene: {prompt}\n{rule}\n{note}", [anchor] if anchor else [], size)
                 or gemini.image(f"{config.STYLE}\nScene: an empty dim old room at night, one weak lamp, long shadows.\n"
                                 f"{rule}\n{note}", [anchor] if anchor else [], size))
            if not b:
                raise gemini.StudioError(f"สร้างฉาก {name} ไม่สำเร็จ")
        (d / f"{name}.jpg").write_bytes(b)
        print(f"  ฉาก {name}", flush=True)
        return b
    if todo:
        first = one(todo[0])
        with ThreadPoolExecutor(3) as ex:
            list(ex.map(lambda j: one(j, None if config.MOCK else first), todo[1:]))


def draw(ep, ref, size):
    d = config.WORK / "img"
    d.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(ep["shots"]):
        s["img"] = f"{i:02d}.jpg"

    def one(i, anchor=None):
        s = ep["shots"][i]
        out = d / f"{i:02d}.jpg"
        if out.exists():
            return out.read_bytes()
        if config.MOCK:
            b = _mock_image(i)
        else:
            refs, notes = [], []
            if s.get("toby"):              # โทบี้ตัวประจำถูกวางทับตอนตัดต่อ ภาพนี้เป็นฉากหลังล้วน
                side = {0: "left", 1: "centre", 2: "right"}[min(2, int(s["toby"]["x"] * 3))]
                notes.append("Background plate only: nobody present, no people, no silhouettes, no hands. "
                             + (f"Softly out-of-focus background, keep the {side} area simple."
                                if s["toby"]["size"] == "close" else
                                "Straight eye-level camera, clear walkable floor across the lower third, "
                                f"open standing space at the {side}, no furniture there."))
            elif s["character"]:
                refs.append(ref)
                notes.append(f"Reference image {len(refs)} is Toby's character sheet. Keep his exact face, "
                             f"age, cap, glasses and outfit. {config.TOBY}. Show him once.")
            else:
                notes.append("Toby is not in this image.")
            if anchor:
                refs.append(anchor)
                notes.append(f"Reference image {len(refs)} sets the art style and colour grade only. "
                             "Do not copy its composition.")
            p = f"{config.STYLE}\nScene: {s['image_prompt']}\n" + "\n".join(notes)
            b = gemini.image(p, refs, size)
            if not b:   # โดนตัวกรองหรือไม่ได้ภาพ: ใช้ฉากบรรยากาศที่ปลอดภัยแทน
                print(f"  ช็อต {i+1}: ไม่ได้ภาพ ลองฉากบรรยากาศแทน", flush=True)
                b = gemini.image(f"{config.STYLE}\nScene: an empty dim corridor at night, one weak lamp, long "
                                 "shadows, drifting dust, nobody present.", [anchor] if anchor else [], size)
            if not b:
                raise gemini.StudioError(f"สร้างภาพช็อต {i+1} ไม่สำเร็จ")
        out.write_bytes(b)
        print(f"  ภาพ {i+1}/{len(ep['shots'])}", flush=True)
        return b

    first = one(0)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda i: one(i, None if config.MOCK else first), range(1, len(ep["shots"]))))


def _mock_speech(text):
    n = int(24000 * len(text) / config.CHARS_PER_SEC)
    t = np.arange(n) / 24000
    a = .25 * np.sin(2 * np.pi * 130 * t) * (np.sin(2 * np.pi * 2.2 * t) > -.6)
    return (a * 32767).astype(np.int16)


def read_wav(path, sr=48000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def trim(a, sr=48000):
    loud = np.flatnonzero(np.abs(a) > .008)
    if not len(loud):
        raise gemini.StudioError("ได้ไฟล์เสียงเงียบกลับมา ลองกดสร้างใหม่")
    return a[max(0, loud[0] - sr // 20): loud[-1] + sr // 8]


def speak(ep, narrator):
    d = config.WORK / "voice"
    d.mkdir(parents=True, exist_ok=True)
    jobs = []
    for i, s in enumerate(ep["shots"]):
        merged = []
        for l in s["lines"]:          # รวมประโยคผู้เล่าที่ติดกัน เสียงจะไหลต่อเนื่องกว่า
            if merged and merged[-1]["who"] == l["who"] and len(merged[-1]["text"]) + len(l["text"]) < 420:
                merged[-1]["text"] += "\n\n" + l["text"]
                if l["style"] != merged[-1]["style"]:
                    merged[-1]["style"] += ", then " + l["style"]
            else:
                merged.append(dict(l))
        s["lines"] = merged
        jobs += [(i, j, l) for j, l in enumerate(merged)]

    def one(job):
        i, j, l = job
        out = d / f"{i:02d}_{j}.wav"
        if not out.exists():
            if config.MOCK:
                run_in = _mock_speech(l["text"])
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1",
                                "-i", "-", str(out)], input=run_in.tobytes(), check=True)
            else:
                if l["who"] == "toby":
                    v, st = config.TOBY_VOICE, "Native Thai speaker, nervous young man, breathy, natural. "
                elif l["who"] in ep.get("cast", {}):
                    c = ep["cast"][l["who"]]
                    v, st = c["voice"], c.get("style", "Native Thai speaker.") + " "
                else:
                    v, st = narrator, ("ผู้ชายไทยวัย 30 ต้นๆ เล่าเรื่องผีให้เพื่อนฟังตอนดึก เป็นกันเอง น้ำเสียงขึ้นลงชัด "
                                       "เว้นจังหวะจริงตามอารมณ์ ช่วงหลอนให้ช้าลงและเบาลง Delivery: ")
                out.write_bytes(gemini.speech(l["text"], v, st + l["style"]))
            print(f"  เสียง ช็อต {i+1} ท่อน {j+1}", flush=True)
        l["wav"] = str(out)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, jobs))
