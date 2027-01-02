"""ตัดต่อ: กล้องเคลื่อน เปลี่ยนระยะตามคำพูด ซับไทย การ์ดชื่อเรื่อง"""
import json, re, subprocess
from concurrent.futures import ProcessPoolExecutor
import os
import cv2
import numpy as np
from . import config, rig, sound
from .media import lead, read_wav, run, trim

W, H, FPS = config.W, config.H, config.FPS
GAP, HEAD, TAIL, CARD, OUTRO = .35, .45, .65, 3.4, 5.
LEAD = {"knock": 1.5, "knock32": 2.9}      # รอให้เสียงเคาะจบก่อนพูด


def digits(text):
    """ซับแสดงเลขห้องเป็นตัวเลข แม้เสียงจะอ่านทีละตัว"""
    d = dict(zip("ศูนย์ หนึ่ง สอง สาม สี่ ห้า หก เจ็ด แปด เก้า".split(), "0123456789"))
    w = "|".join(d)
    return re.sub(f"({w})(ศูนย์)({w})", lambda m: " " + "".join(d[g] for g in m.groups()) + " ", text).strip()


def tempo(a, k):
    """เร่งหรือผ่อนเสียงเล็กน้อยโดยไม่เปลี่ยนระดับเสียง"""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-", "-af",
                        f"atempo={k:.4f}", "-f", "f32le", "-"], input=a.astype(np.float32).tobytes(),
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def fit(voice, still, joins):
    """ปรับให้ตอนยาว 8-10 นาที: ยืดช่วงเงียบก่อน แล้วค่อยแตะความเร็ว คืน (ความเร็ว, ช่วงเงียบ)"""
    lo, hi = config.EP_SECONDS
    gap, k = GAP, 1.
    if voice + still + joins * gap < lo:
        gap = min(.85, (lo - voice - still) / max(1, joins))
        k = max(.90, voice / max(1, lo - still - joins * gap))
    elif voice + still + joins * gap > hi:
        gap = .25
        k = min(1.15, voice / max(1, hi - still - joins * gap))
    return (k if abs(k - 1) > .005 else 1.), gap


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
    ps = phrases(digits(text))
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


def grade(path, view=None):
    im = cv2.imread(str(path))
    if im is None:
        raise RuntimeError(f"อ่านภาพไม่ได้: {path}")
    if view:                                  # ครอปฉากเดียวให้ได้หลายมุม view = (x, y, กว้าง) บนจอ 1920x1080
        k, (cx, cy, vw) = im.shape[1] / 1920, view
        vw = min(1920, max(360, vw))
        vh = vw * 9 / 16
        x, y = np.clip(cx, vw / 2, 1920 - vw / 2) - vw / 2, np.clip(cy, vh / 2, 1080 - vh / 2) - vh / 2
        im = im[int(y * k):int((y + vh) * k), int(x * k):int((x + vw) * k)]
        if im.shape[1] < 1600:
            im = cv2.resize(im, (1600, 900), interpolation=cv2.INTER_CUBIC)
    h, w = im.shape[:2]                       # ตัดให้เป็น 16:9 พอดี
    if w / h > 16 / 9:
        x = int((w - h * 16 / 9) / 2); im = im[:, x:w - x]
    else:
        y = int((h - w * 9 / 16) / 2); im = im[y:h - y or h]
    h, w = im.shape[:2]
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype(np.float32)
    v = np.clip(1.08 - .30 * (x * x + y * y), .5, 1)[..., None]
    return np.clip(im * v, 0, 255).astype(np.uint8)


def effects(fr, fx, t):
    """แสงของฉาก: มืด ไฟกะพริบ วงไฟฉาย ฝน"""
    H8, W8 = H // 8, W // 8
    g = .84 if "dark" in fx else 1.
    if "flick" in fx and np.sin(t * 31) * np.sin(t * 7.3) * np.sin(t * 2.1) > .42:
        g *= .66
    if g != 1:
        fr = cv2.convertScaleAbs(fr, alpha=g)
    if "torch" in fx:                         # ใช้กับช็อตที่ไม่มีโทบี้
        yy, xx = np.mgrid[0:H8, 0:W8].astype(np.float32)
        x0 = W8 / 2 + 16 * np.sin(t * .9) + 3 * np.sin(t * 5)
        y0 = H8 / 2 - 4 + 8 * np.sin(t * 1.3) + 2 * np.sin(t * 7)
        m = np.clip(1.3 - np.hypot(xx - x0, yy - y0) / 66, 0, 1)
        m = m * m * (3 - 2 * m)
        gain = cv2.resize(np.dstack([.34 + 1.05 * m, .34 + 1.45 * m, .34 + 1.70 * m]).astype(np.float32), (W, H))
        fr = cv2.multiply(fr, gain, dtype=cv2.CV_8U)
    if "rain" in fx:
        lay = np.zeros_like(fr)
        for a, b, c in np.random.default_rng(4).random((170, 3)):
            y, x = int(((b + t * (1.5 + c)) % 1.1) * H), int(((a - t * .08) % 1) * W)
            cv2.line(lay, (x, y), (x - 5, y + int(26 + 26 * c)), (58, 48, 38), 1 + (c > .7), cv2.LINE_AA)
        fr = cv2.add(fr, lay)
    return fr


def render(job):
    """เรนเดอร์หนึ่งช็อต ซับฝังในรอบเดียวกัน"""
    cv2.setNumThreads(1)
    img, out, dur, cuts, focus, sub, seed, blur = (job[k] for k in
        ("img", "out", "dur", "cuts", "focus", "sub", "seed", "blur"))
    src = grade(img, job.get("view"))
    if blur:
        small = cv2.GaussianBlur(cv2.resize(src, (480, 270), interpolation=cv2.INTER_AREA), (0, 0), 7)
        src = cv2.convertScaleAbs(cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC), alpha=.42)
    h, w = src.shape[:2]
    rng = np.random.default_rng(seed)
    n = max(1, round(dur * FPS))
    actor, more = None, []
    if job.get("toby") and not blur:
        actor = rig.Actor(job["toby"], src, seed, n, job["talk"].get(rig.voice(job["toby"])))
        focus = actor.head if job["toby"]["size"] != "small" else [.5, .5]
        more = [rig.Actor(t, src, seed + 7 * k, n, job["talk"].get(rig.voice(t))) for k, t in enumerate(job.get("extra") or [], 1)]
        if more:
            focus = [sum(a.t["x"] for a in (actor, *more)) / (1 + len(more)), .5]
    # แต่ละท่อน: (ซูมเริ่ม, ซูมจบ, น้ำหนักเข้าหาจุดสำคัญ) เปลี่ยนระยะเหมือนตัดกล้อง
    moves = [(1.03, 1.13, .3), (1.38, 1.48, 1.), (1.16, 1.05, .5), (1.52, 1.42, 1.), (1.08, 1.20, .7)]
    if actor and actor.close:                 # ภาพครึ่งตัวใกล้อยู่แล้ว ซูมน้อยลง
        moves = [(1.02, 1.08, .3), (1.16, 1.22, .8), (1.10, 1.03, .4), (1.24, 1.17, .8), (1.04, 1.12, .5)]
    elif more or job.get("orbs") or job.get("view"):                     # เลือกมุมมาแล้ว ขยับกล้องแค่เบาๆ
        moves = [(1.02, 1.10, .5), (1.18, 1.26, 1.), (1.10, 1.03, .7), (1.24, 1.16, 1.), (1.05, 1.14, .8)]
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
        cam = (cx - vw / 2, cy - vh / 2, s)
        if job.get("orbs"):
            fr = rig.orbs(fr, job["orbs"], f, cam, w, h)
        for a in sorted(more, key=lambda a: not a.far):          # คนที่อยู่ไกลอยู่ข้างหลัง
            fr = a.draw(fr, f, cam)
        if actor:
            fr = actor.draw(fr, f, (cx - vw / 2, cy - vh / 2, s))
        t = f / FPS
        if job.get("fx"):
            fr = effects(fr, [x for x in job["fx"] if not (actor and x == "torch")], t)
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
    jobs, voices, fx, mutes, clock = [], [], [], [], 0.
    part, parts = ep.get("part") or 1, ep.get("parts") or 1
    sounds, shown = {}, []
    for l in (l for s in ep["shots"] for l in s["lines"]):
        a = read_wav(l["wav"])
        if l.get("cues"):
            l["off"] = lead(a) / 48000
        a = trim(a)
        sounds[l["wav"]] = a * (.12 / max(.01, float(np.sqrt((a ** 2).mean()))))   # ให้ทุกท่อนดังเท่ากัน
    speed, gap = 1., GAP
    if parts > 1:
        n = len(ep["shots"])
        still = n * (HEAD + TAIL) + CARD + OUTRO + sum(LEAD.get(s.get("sfx"), 0) for s in ep["shots"])
        speed, gap = fit(sum(map(len, sounds.values())) / 48000, still, len(sounds) - n)
        if speed != 1:
            sounds = {k: tempo(a, speed) for k, a in sounds.items()}
        print(f"  จังหวะเล่า x{speed:.2f} เว้นช่วง {gap:.2f} วินาที")
    for i, s in enumerate(ep["shots"]):
        t, ev, marks, said = (HEAD if i else .25) + LEAD.get(s.get("sfx"), 0), [], [], []
        for l in s["lines"]:
            a = sounds[l["wav"]]
            voices.append((clock + t, a))
            if l["who"] != "narrator":
                said.append((l["who"], t, a))
            end = len(a) / 48000
            heard = [(min(end, max(0, (x - l["off"]) / speed)), min(end, max(0, (y - l["off"]) / speed)), p)
                     for x, y, p in l["cues"]] if l.get("cues") else None
            for c0, c1, txt in heard or cues(l["text"], a):
                ev.append((t + c0, t + c1, "N" if l["who"] == "narrator" else "T", r"{\fad(90,70)}", txt))
                marks.append(t + c1)
                shown.append((clock + t + c0, txt))
            t += len(a) / 48000 + gap
        frames = round((t - gap + TAIL) * FPS)
        dur = frames / FPS
        talk = {}
        for who, t0, a in said:
            talk[who] = talk.get(who, False) | rig.talking(a, t0, frames)
        cuts = []
        for m in marks:                         # เปลี่ยนระยะกล้องทุก 5-9 วินาที ตรงรอยต่อประโยค
            if m - (cuts[-1] if cuts else 0) >= 5 and dur - m >= 3:
                cuts.append(m)
        ev.append((0, dur, "Mark", "", "STP"))
        sub = cl / f"{i:02d}.ass"
        ass(sub, ev)
        jobs.append(dict(img=config.WORK / "img" / s["img"], view=s.get("view"), fx=s.get("fx"), out=cl / f"{i:02d}.mp4", dur=dur, cuts=cuts,
                         focus=s["focus"], sub=sub, seed=i, blur=False,
                         toby=s.get("toby"), extra=s.get("extra"), orbs=s.get("orbs"), talk=talk))
        if s.get("sfx") == "none":
            mutes.append((clock, clock + dur))
        elif s.get("sfx"):
            fx.append((clock + .1, s["sfx"]))
        clock += dur
        if i == 0:                              # หลังเปิดเรื่อง ขึ้นการ์ดชื่อเรื่อง
            sub = cl / "card.ass"
            ass(sub, [(.25, CARD, "Tag", r"{\fad(500,300)}", f"ตอนที่ {part}   {ep.get('subtitle', '')}" if parts > 1 else "S T P"),
                      (.45, CARD, "Title", r"{\fad(700,300)\t(0,3400,\fscx106\fscy106)}", ep["title"])])
            jobs.append(dict(img=config.WORK / "img" / s["img"], out=cl / "card.mp4", dur=CARD, cuts=[],
                             focus=[.5, .5], sub=sub, seed=99, blur=True))
            fx.append((clock + .3, "boom"))
            clock += CARD
    if parts > 1:                               # ปิดตอน
        sub, last = cl / "end.ass", ep["shots"][-1]
        words = ("ตอนที่ %d เร็วๆ นี้" % (part + 1), "ติดตามต่อ") if part < parts else (ep["title"], "จบบริบูรณ์")
        ass(sub, [(.9, OUTRO, "Tag", r"{\fad(500,500)}", words[1]), (1.1, OUTRO, "Title", r"{\fad(700,500)}", words[0])])
        jobs.append(dict(img=config.WORK / "img" / last["img"], out=cl / "end.mp4", dur=OUTRO, cuts=[], focus=[.5, .5],
                         sub=sub, seed=98, blur=True))
        fx.append((clock + .1, "boom"))
        clock += OUTRO
    (config.WORK / "cues.json").write_text(json.dumps(shown, ensure_ascii=False), "utf-8")
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2 + 1)) as ex:
        total = sum(ex.map(render, jobs)) / FPS
    (cl / "list.txt").write_text("".join(f"file '{j['out']}'\n" for j in jobs))
    sound.mix(total, voices, fx, config.WORK / "mix.m4a", mutes)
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
    im = cv2.resize(grade(config.WORK / "img" / ep["shots"][k]["img"], ep["shots"][k].get("view")), (1280, 720), interpolation=cv2.INTER_AREA)
    if ep.get("thumbnail_orb") in rig.ORB:
        im = rig.orbs(im, [(ep["thumbnail_orb"], .27, .36, 3.4)], 0, (0, 0, 1), 1280, 720)
    if ep["shots"][k].get("toby"):              # โทบี้ครึ่งตัวชิดขวา ตัวหนังสืออยู่ซ้าย
        im = rig.still(im, dict(ep["shots"][k]["toby"], expr="scream"), .77)
    x = np.linspace(0, 1, 1280, dtype=np.float32)[None, :, None]
    im = np.clip(im * (.45 + .75 * np.clip(x * 1.6, 0, 1)), 0, 255).astype(np.uint8)
    cv2.imwrite(str(config.WORK / "tb.png"), im)
    ass(config.WORK / "tb.ass", [(0, 5, "Thumb", "", r"\N".join(phrases(ep["thumbnail_text"], 10)))])
    run(["ffmpeg", "-v", "error", "-y", "-i", config.WORK / "tb.png", "-vf",
         f"ass={config.WORK/'tb.ass'}:fontsdir={config.FONTS}", "-frames:v", "1", "-q:v", "3", config.WORK / "thumb.jpg"])
