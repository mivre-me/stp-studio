"""สร้างภาพและเสียงของแต่ละช็อต"""
import hashlib, os, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from . import align, config, gemini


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
    out = []
    for t in text.split("<long pause>"):
        x = np.arange(int(24000 * len(t.strip()) / config.CHARS_PER_SEC)) / 24000
        out += [.25 * np.sin(2 * np.pi * 130 * x) * (np.sin(2 * np.pi * 2.2 * x) > -.6), np.zeros(24000)]
    return (np.concatenate(out[:-1]) * 32767).astype(np.int16)


def read_wav(path, sr=48000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def lead(a, sr=48000):
    """จำนวนตัวอย่างที่ trim ตัดออกจากต้นเสียง"""
    return max(0, int(np.argmax(np.abs(a) > .008)) - sr // 20)


def trim(a, sr=48000):
    loud = np.flatnonzero(np.abs(a) > .008)
    if not len(loud):
        raise gemini.StudioError("ได้ไฟล์เสียงเงียบกลับมา ลองกดสร้างใหม่")
    return a[lead(a, sr): loud[-1] + sr // 8]


PAUSE = "\n\n<long pause>\n\n"
TAKE = 700                       # ตัวอักษรต่อการเรียกเสียงหนึ่งครั้ง (Tier 1 เรียกได้ 100 ครั้งต่อวัน)
CACHE = config.ROOT / "voice-cache"
CACHED = os.environ.get("STP_CACHED") == "1"     # ใช้เฉพาะเสียงที่เคยพากย์แล้ว ไม่เรียก AI


def cut(a, texts, sr=48000):
    """ตัดเสียงยาวกลับเป็นท่อนๆ ตรงช่วงเงียบ คืน (ท่อนเสียง, มั่นใจไหม)"""
    k = len(texts)
    if k == 1:
        return [a], True
    w = sr // 50
    e = np.sqrt((a[:len(a) // w * w].reshape(-1, w) ** 2).mean(1))
    quiet, gaps, st = e < max(.004, np.percentile(e, 95) * .06), [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and st is None:
            st = i
        elif not q and st is not None:
            if i - st >= 10 and st > 5 and i < len(e) - 5:
                gaps.append(((st + i) / 100, (i - st) / 50))     # (จุดกลาง, ความยาว) วินาที
            st = None
    if len(gaps) < k - 1:
        return None, False
    total = len(a) / sr
    size = np.array([len(t) for t in texts], float)
    want = size / size.sum() * total
    at = np.array([0, *[g[0] for g in gaps], total])
    bonus = np.array([0, *[min(g[1], 1.6) for g in gaps], 0]) * .9
    cost = lambda n, i, j: ((at[j] - at[i] - want[n]) / (.25 * want[n] + .8)) ** 2 - bonus[j]
    m = len(at)
    best, back = np.full((k + 1, m), np.inf), np.zeros((k + 1, m), int)
    best[0, 0] = 0
    for n in range(k):
        for j in range(n + 1, m):
            c = [best[n, i] + cost(n, i, j) for i in range(j)]
            back[n + 1, j] = int(np.argmin(c))
            best[n + 1, j] = min(c)
    path, j = [m - 1], m - 1
    for n in range(k, 0, -1):
        j = back[n, j]
        path.append(j)
    path = path[::-1]
    parts = [a[int(at[i] * sr):int(at[j] * sr)] for i, j in zip(path, path[1:])]
    ratio = np.array([len(p) / sr for p in parts]) / want
    return parts, bool((ratio > .45).all() and (ratio < 2.2).all())


def compare(who, lines, old, parts, cues, score):
    """บอกว่าวิธีเดิมคลาดจากเสียงจริงเท่าไร"""
    from .assemble import cues as guess
    was, now, t, u = [], [], 0., 0.
    for n, l in enumerate(lines):
        now += [t + c[0] for c in cues[n]]
        t += len(parts[n]) / 48000
        if old:
            was += [u + c[0] for c in guess(l["text"], old[n])]
            u += len(old[n]) / 48000
    d = np.abs(np.array(was) - np.array(now)) if old and len(was) == len(now) else np.zeros(1)
    print(f"  ตรวจ {who}: ตรงบท {np.mean(score):.0%} ต่ำสุด {min(score):.0%} | เดิมคลาดเฉลี่ย {d.mean():.2f} วิ สูงสุด {d.max():.2f} วิ เกิน 1 วิ {int((d > 1).sum())}/{len(now)} วรรค", flush=True)


def speak(ep, narrator):
    """พากย์เป็นช่วงยาวต่อเนื่องแล้วค่อยตัด เรียก AI น้อยลงหลายเท่าและน้ำเสียงไหลกว่า"""
    d = config.WORK / "voice"
    d.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    byvoice = {}
    for i, s in enumerate(ep["shots"]):
        merged = []
        for l in s["lines"]:
            if merged and merged[-1]["who"] == l["who"] and len(merged[-1]["text"]) + len(l["text"]) < 420:
                merged[-1]["text"] += "\n\n" + l["text"]
                if l["style"] != merged[-1]["style"]:
                    merged[-1]["style"] += ", then " + l["style"]
            else:
                merged.append(dict(l))
        s["lines"] = merged
        for j, l in enumerate(merged):
            l["wav"] = str(d / f"{i:02d}_{j}.wav")
            byvoice.setdefault(l["who"], []).append(l)

    if CACHED:                                  # ทำซ้ำจากเสียงเดิม หาว่าคราวก่อนใช้เสียงผู้เล่าคนไหน
        narrator = None

    def cast(who):
        if who == "toby":
            return config.TOBY_VOICE, "Native Thai speaker, nervous young man, breathy, natural. "
        if who in ep.get("cast", {}):
            c = ep["cast"][who]
            return c["voice"], c.get("style", "Native Thai speaker.") + " "
        return narrator, ("ผู้ชายไทยวัย 30 ต้นๆ เล่าเรื่องผีให้เพื่อนฟังตอนดึก เป็นกันเอง น้ำเสียงขึ้นลงชัด "
                          "เว้นจังหวะจริงตามอารมณ์ ช่วงหลอนให้ช้าลงและเบาลง ")

    def name(who, lines):
        voice, base = cast(who)
        style = base + ("Delivery: " + lines[0]["style"] if len(lines) == 1 else
                        "Pause clearly between parts. Delivery part by part: "
                        + "; ".join(f"{n}) {l['style']}" for n, l in enumerate(lines, 1)))
        text = PAUSE.join(l["text"] for l in lines)
        f = CACHE / (hashlib.sha256("|".join((config.TTS_MODEL, voice, style, text)).encode()).hexdigest()[:24] + ".wav")
        return f, text, voice, style

    def record(who, lines):
        nonlocal narrator
        if who == "narrator" and narrator is None:
            for v in config.VOICES.values():
                narrator = v
                if name(who, lines)[0].exists():
                    break
            else:
                raise gemini.StudioError("ไม่มีเสียงผู้เล่าที่เก็บไว้")
        f, text, voice, style = name(who, lines)
        if f.exists():
            f.touch()
        elif CACHED:
            raise gemini.StudioError(f"ไม่มีเสียงที่เก็บไว้ของ {who} {len(lines)} ท่อน")
        elif config.MOCK:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "-", str(f)],
                           input=_mock_speech(text).tobytes(), check=True)
        else:
            b = gemini.speech(text, voice, style)
            f.with_suffix(".part").write_bytes(b)
            f.with_suffix(".part").replace(f)
        a = trim(read_wav(f))
        parts, sure = cut(a, [l["text"] for l in lines])
        try:                                    # ฟังเสียงจริงแล้วจับคู่กับบท แม่นกว่าเดาจากช่วงเงียบ
            if config.MOCK:
                raise RuntimeError("โหมดทดสอบ")
            old = parts if sure else None
            parts, cues, score = align.best(a, [l["text"] for l in lines])
            size = [len(l["text"]) for l in lines]      # คำสั้นมากฟังพลาดได้ ไม่นับ
            sure = all(x >= .25 or n < 14 for x, n in zip(score, size)) and np.average(score, weights=size) >= .45
            compare(who, lines, old, parts, cues, score)
            if sure or CACHED:
                for l, c in zip(lines, cues):
                    l["cues"] = c
                sure = True
        except Exception as e:
            if CACHED:
                raise
            if not config.MOCK:
                print(f"  ::warning::จับคู่เสียงไม่ได้ ใช้วิธีเดิม: {e}", flush=True)
        if not sure and len(lines) > 1:         # ตัดไม่ลงตัว แบ่งครึ่งแล้วพากย์ใหม่
            print("  ตัดท่อนไม่ลงตัว แบ่งครึ่งแล้วพากย์ใหม่", flush=True)
            h = len(lines) // 2
            record(who, lines[:h])
            record(who, lines[h:])
            return
        for l, a in zip(lines, parts):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-", l["wav"]],
                           input=a.astype(np.float32).tobytes(), check=True)
        print(f"  เสียง {who} {len(lines)} ท่อน", flush=True)

    jobs = []
    for who, lines in byvoice.items():
        take = []
        for l in lines:
            if take and sum(len(x["text"]) for x in take) + len(l["text"]) > TAKE:
                jobs.append((who, take))
                take = []
            take.append(l)
        jobs.append((who, take))
    print(f"  พากย์ {len(jobs)} ช่วง", flush=True)
    with ThreadPoolExecutor(2) as ex:
        runs = [ex.submit(record, *j) for j in jobs]
        errors = [r.exception() for r in runs if r.exception()]       # รอให้ครบก่อน ที่เสร็จแล้วจะได้ถูกเก็บ
    for old in sorted(CACHE.glob("*.wav"), key=lambda p: p.stat().st_mtime)[:-80]:
        old.unlink()
    if errors:
        raise errors[0]
