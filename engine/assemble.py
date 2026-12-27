"""ตัดต่อ: กล้องเคลื่อน เปลี่ยนระยะตามคำพูด ซับไทย การ์ดชื่อเรื่อง"""
import subprocess
from concurrent.futures import ProcessPoolExecutor
import os
import cv2
import numpy as np
from . import config, rig, sound
from .media import read_wav, run, trim

W, H, FPS = config.W, config.H, config.FPS
GAP, HEAD, TAIL, CARD = .35, .45, .65, 3.4


def phrases(text, limit=34):
    """แบ่งซับตามจังหวะหายใจ และไม่ตัดกลางคำไทย"""
    from pythainlp.tokenize import word_tokenize
    out = []
    for part in text.split():
        if out and len(out[-1]) + len(part) < limit:
            out[-1] += " " + part
        elif len(part) <= limit:
            out.append(part)
        else:
            cur = ""
            for w in word_tokenize(part, engine="newmm"):
                if cur and len(cur) + len(w) > limit:
                    out.append(cur)
                    cur = ""
                cur += w
            if len(cur) < 7 and out and len(out[-1]) + len(cur) < limit + 8:
                out[-1] += cur
            elif cur:
                out.append(cur)
    return out


def pauses(a, sr=48000):
    """จุดกลางของช่วงเงียบ ใช้ดึงเวลาซับให้ตรงเสียงจริง"""
    w = sr // 50
    e = np.sqrt((a[:len(a) // w * w].reshape(-1, w) ** 2).mean(1))
    quiet, res, st = e < max(.006, e.max() * .05), [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and st is None:
            st = i
        elif not q and st is not None:
            if i - st >= 6:
                res.append((st + i) / 2 / 50)
            st = None
    return res


def cues(text, a):
    ps = phrases(text)
    dur = len(a) / 48000
    ends = np.cumsum([len(p) for p in ps]) / max(1, sum(len(p) for p in ps)) * dur
    sil, last, out = pauses(a), 0., []
    for p, e in zip(ps, ends):
        near = min(sil, key=lambda s: abs(s - e), default=None)
        if near is not None and abs(near - e) < .7 and near > last + .4 and e < dur - .05:
            e = near
        e = max(e, last + .2)
        out.append((last, min(e, dur), p))
        last = min(e, dur)
    return out


def ts(s):
    s = max(0, s)
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def ass(path, events, w=W, h=H):
    st = ("Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,"
          "Shadow,Alignment,MarginL,MarginR,MarginV\n"
          "Style: N,Kanit Medium,80,&H00F4F8FA,&H00140C08,&H80000000,0,1,3.5,1.5,2,160,160,56\n"
          "Style: T,Kanit Medium,80,&H0062CFFF,&H00140C08,&H80000000,0,1,3.5,1.5,2,160,160,56\n"
          "Style: Title,Kanit,150,&H00F4F8FA,&H00140C08,&H80000000,1,1,4,2,5,180,180,0\n"
          "Style: Tag,Kanit,60,&H0062CFFF,&H00140C08,&H80000000,1,1,3,0,8,180,180,300\n"
          "Style: Mark,Kanit,42,&HB0FFFFFF,&HFF000000,&HFF000000,1,1,0,0,9,40,40,34\n"
          "Style: Thumb,Kanit,250,&H00F4F8FA,&H00100804,&H80000000,1,1,9,4,1,60,300,30\n")
    body = "".join(f"Dialogue: 0,{ts(a)},{ts(b)},{s},,0,0,0,,{fx}{t.replace('{','(').replace('}',')')}\n"
                   for a, b, s, fx, t in events)
    path.write_text(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 0\n"
                    f"ScaledBorderAndShadow: yes\n\n[V4+ Styles]\n{st}\n[Events]\n"
                    "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + body, "utf-8")


def grade(path):
    im = cv2.imread(str(path))
    if im is None:
        raise RuntimeError(f"อ่านภาพไม่ได้: {path}")
    h, w = im.shape[:2]                       # ตัดให้เป็น 16:9 พอดี
    if w / h > 16 / 9:
        x = int((w - h * 16 / 9) / 2); im = im[:, x:w - x]
    else:
        y = int((h - w * 9 / 16) / 2); im = im[y:h - y or h]
    h, w = im.shape[:2]
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype(np.float32)
    v = np.clip(1.08 - .30 * (x * x + y * y), .5, 1)[..., None]
    return np.clip(im * v, 0, 255).astype(np.uint8)


def render(job):
    """เรนเดอร์หนึ่งช็อต ซับฝังในรอบเดียวกัน"""
    cv2.setNumThreads(1)
    img, out, dur, cuts, focus, sub, seed, blur = (job[k] for k in
        ("img", "out", "dur", "cuts", "focus", "sub", "seed", "blur"))
    src = grade(img)
    if blur:
        small = cv2.GaussianBlur(cv2.resize(src, (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 7)
        src = cv2.convertScaleAbs(cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC), alpha=.42)
    h, w = src.shape[:2]
    rng = np.random.default_rng(seed)
    n = max(1, round(dur * FPS))
    actor = None
    if job.get("toby") and not blur:
        actor = rig.Actor(job["toby"], src, seed, n, job["talk"])
        focus = actor.head
    # แต่ละท่อน: (ซูมเริ่ม, ซูมจบ, น้ำหนักเข้าหาจุดสำคัญ) เปลี่ยนระยะเหมือนตัดกล้อง
    moves = [(1.03, 1.13, .3), (1.38, 1.48, 1.), (1.16, 1.05, .5), (1.52, 1.42, 1.), (1.08, 1.20, .7)]
    if actor and actor.close:                 # ภาพครึ่งตัวใกล้อยู่แล้ว ซูมน้อยลง
        moves = [(1.02, 1.08, .3), (1.16, 1.22, .8), (1.10, 1.03, .4), (1.24, 1.17, .8), (1.04, 1.12, .5)]
    k0 = int(rng.integers(0, 2)) * 2
    bounds = [0, *[round(c * FPS) for c in cuts], n]
    dust = rng.random((34, 5))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-vf", f"ass={sub}:fontsdir={config.FONTS},format=yuv420p", "-c:v", "libx264",
           "-preset", "veryfast", "-crf", "19", "-threads", "2", "-video_track_timescale", "30000", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    seg = 0
    for f in range(n):
        while seg < len(bounds) - 2 and f >= bounds[seg + 1]:
            seg += 1
        a, b = bounds[seg], bounds[seg + 1]
        u = (f - a) / max(1, b - a)
        u = .5 * u + .5 * u * u * (3 - 2 * u)
        z0, z1, pull = moves[(seg + k0) % len(moves)] if not blur else (1.02, 1.08, 0)
        z = z0 + (z1 - z0) * u
        vw, vh = w / z, h / z
        cx = np.clip(w / 2 + (focus[0] * w - w / 2) * pull + (u - .5) * w * .012, vw / 2, w - vw / 2)
        cy = np.clip(h / 2 + (focus[1] * h - h / 2) * pull, vh / 2, h - vh / 2)
        s = vw / W
        M = np.float32([[s, 0, cx - vw / 2], [0, s, cy - vh / 2]])
        fr = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
        if actor:
            fr = actor.draw(fr, f, (cx - vw / 2, cy - vh / 2, s))
        t = f / FPS
        lay = np.zeros((H // 4, W // 4, 3), np.uint8)      # ฝุ่นลอยบางๆ ให้ภาพมีชีวิต
        for q in dust:
            px = (q[0] + .012 * t * (q[2] - .3) + .006 * np.sin(t * .6 + q[3] * 6.28)) % 1
            py = (q[1] - .010 * t * (.4 + q[4])) % 1
            g = int((16 + 30 * q[2]) * (.6 + .4 * np.sin(t * (.5 + q[3]) + q[4] * 6.28)))
            cv2.circle(lay, (int(px * W * 4), int(py * H * 4)), int(16 * (.6 + 1.3 * q[2])), (g, g, g), -1, cv2.LINE_AA, 4)
        fr = cv2.add(fr, cv2.resize(cv2.GaussianBlur(lay, (0, 0), .9), (W, H), interpolation=cv2.INTER_LINEAR))
        g = min(1, (f + 1) / 9, (n - f) / 9)
        if g < 1:
            fr = cv2.convertScaleAbs(fr, alpha=g)
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(f"เรนเดอร์ {out} ไม่สำเร็จ")
    return n


def build(ep):
    cl = config.WORK / "clip"
    cl.mkdir(parents=True, exist_ok=True)
    jobs, voices, fx, clock = [], [], [], 0.
    for i, s in enumerate(ep["shots"]):
        t, ev, marks, said = HEAD if i else .25, [], [], []
        for l in s["lines"]:
            a = trim(read_wav(l["wav"]))
            a = a * (.12 / max(.01, float(np.sqrt((a ** 2).mean()))))   # ให้ทุกท่อนดังเท่ากัน
            voices.append((clock + t, a))
            if l["who"] == "toby":
                said.append((t, a))
            for c0, c1, txt in cues(l["text"], a):
                ev.append((t + c0, t + c1, "T" if l["who"] == "toby" else "N", r"{\fad(90,70)}", txt))
                marks.append(t + c1)
            t += len(a) / 48000 + GAP
        frames = round((t - GAP + TAIL) * FPS)
        dur = frames / FPS
        talk = np.zeros(frames, bool)
        for t0, a in said:
            talk |= rig.talking(a, t0, frames)
        cuts = []
        for m in marks:                         # เปลี่ยนระยะกล้องทุก 5-9 วินาที ตรงรอยต่อประโยค
            if m - (cuts[-1] if cuts else 0) >= 5 and dur - m >= 3:
                cuts.append(m)
        ev.append((0, dur, "Mark", "", "STP"))
        sub = cl / f"{i:02d}.ass"
        ass(sub, ev)
        jobs.append(dict(img=config.WORK / "img" / f"{i:02d}.jpg", out=cl / f"{i:02d}.mp4", dur=dur, cuts=cuts,
                         focus=s["focus"], sub=sub, seed=i, blur=False,
                         toby=s.get("toby"), talk=talk))
        if s.get("sfx") not in (None, "none"):
            fx.append((clock + .1, s["sfx"]))
        clock += dur
        if i == 0:                              # หลังเปิดเรื่อง ขึ้นการ์ดชื่อเรื่อง
            sub = cl / "card.ass"
            ass(sub, [(.25, CARD, "Tag", r"{\fad(500,300)}", "S T P"),
                      (.45, CARD, "Title", r"{\fad(700,300)\t(0,3400,\fscx106\fscy106)}", ep["title"])])
            jobs.append(dict(img=config.WORK / "img" / "00.jpg", out=cl / "card.mp4", dur=CARD, cuts=[],
                             focus=[.5, .5], sub=sub, seed=99, blur=True))
            fx.append((clock + .3, "boom"))
            clock += CARD
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2 + 1)) as ex:
        total = sum(ex.map(render, jobs)) / FPS
    (cl / "list.txt").write_text("".join(f"file '{j['out']}'\n" for j in jobs))
    sound.mix(total, voices, fx, config.WORK / "mix.m4a")
    full = config.WORK / "full.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", cl / "list.txt", "-i", config.WORK / "mix.m4a",
         "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", f"{total:.3f}", "-movflags", "+faststart", full])
    run(["ffmpeg", "-v", "error", "-y", "-i", full, "-vf", "scale=854:480", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "29", "-c:a", "aac", "-b:a", "80k", "-movflags", "+faststart", config.WORK / "preview.mp4"])
    thumb(ep)
    return total


def thumb(ep):
    try:
        k = int(ep.get("thumbnail_shot", 1)) - 1
    except (TypeError, ValueError):
        k = 0
    k = k if 0 <= k < len(ep["shots"]) else 0
    im = cv2.resize(grade(config.WORK / "img" / f"{k:02d}.jpg"), (1280, 720), interpolation=cv2.INTER_AREA)
    if ep["shots"][k].get("toby"):              # โทบี้ครึ่งตัวชิดขวา ตัวหนังสืออยู่ซ้าย
        im = rig.still(im, dict(ep["shots"][k]["toby"], expr="scream"), .77)
    x = np.linspace(0, 1, 1280, dtype=np.float32)[None, :, None]
    im = np.clip(im * (.45 + .75 * np.clip(x * 1.6, 0, 1)), 0, 255).astype(np.uint8)
    cv2.imwrite(str(config.WORK / "tb.png"), im)
    ass(config.WORK / "tb.ass", [(0, 5, "Thumb", "", r"\N".join(phrases(ep["thumbnail_text"], 10)))])
    run(["ffmpeg", "-v", "error", "-y", "-i", config.WORK / "tb.png", "-vf",
         f"ass={config.WORK/'tb.ass'}:fontsdir={config.FONTS}", "-frames:v", "1", "-q:v", "3", config.WORK / "thumb.jpg"])
