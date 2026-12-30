"""โทบี้ตัวประจำ: วางภาพชุดท่าทางทับฉากหลัง ขยับปากตามเสียง กะพริบตา และส่องไฟฉาย"""
import functools, json, math
import cv2
import numpy as np
from . import config

DIR = config.ROOT / "assets" / "toby"
INFO = json.loads((DIR / "toby.json").read_text("utf-8"))
CASTDIR = config.ROOT / "assets" / "cast"        # ตัวละครอื่น วาดด้วย assets/cast/cast.py
CAST = json.loads((CASTDIR / "cast.json").read_text("utf-8")) if (CASTDIR / "cast.json").exists() else {}
POSES, EXPRS = list(INFO["poses"]), list(INFO["expressions"])
FPS = config.FPS
WALK = {"walk": -1, "run": 1}          # ทิศที่ภาพหันไป ห้ามกลับด้านเพราะหมวกมีตัวอักษร
SHAKY = {"scared", "scream", "flinch", "sad"}


def poses(who):
    return CAST[who]["poses"] if who in CAST else INFO["poses"]


def voice(t):
    """ตัวนี้ขยับปากตามเสียงของใคร"""
    return CAST.get(t["who"], {}).get("voice", t["who"])


def clean(t, focus):
    """ทำให้ค่าที่ AI เลือกใช้ได้เสมอ"""
    t = t if isinstance(t, dict) else {}
    try:
        x = min(.76, max(.24, float(t.get("x", focus[0]))))
    except (TypeError, ValueError):
        x = .5
    who = t.get("who") if t.get("who") in CAST else "toby"
    pose = t.get("pose") if t.get("pose") in poses(who) else "stand"
    expr = t.get("expr") if t.get("expr") in EXPRS else "nervous"
    return {"pose": pose, "expr": expr, "size": t.get("size") if t.get("size") in ("close", "small", "far") else "wide", "x": round(x, 3), "who": who}


@functools.lru_cache(24)
def _sprite(who, name):
    im = cv2.imread(str((CASTDIR / who if who in CAST else DIR) / f"{name}.webp"), cv2.IMREAD_UNCHANGED)
    if im is None or im.shape[2] != 4:
        raise RuntimeError(f"ไม่พบภาพตัวละคร: {who} {name}")
    a = im[..., 3:].astype(np.float32) / 255
    im[..., :3] = im[..., :3] * a + .5        # คูณความทึบไว้ก่อน ขอบจะไม่มีเส้นขาว
    return im


def talking(a, start, n, sr=48000):
    """เฟรมไหนควรอ้าปาก วัดจากความดังของเสียงโทบี้"""
    out, w = np.zeros(n, bool), sr // FPS
    e = np.sqrt((a[:len(a) // w * w].reshape(-1, w) ** 2).mean(1)) if len(a) >= w else np.zeros(0)
    if len(e):
        for i in range(0, len(e), 4):         # สลับปากราว 4 เฟรมต่อครั้ง
            f = round(start * FPS) + i
            if e[i:i + 4].mean() > e.max() * .22 and (i // 4) % 3 != 2:
                out[f:f + 4] = True
    return out


class Actor:
    def __init__(self, t, bg, seed, n, talk=None):
        self.t, self.n = t, n
        self.h, self.w = bg.shape[:2]
        self.close = t["size"] == "close"
        self.talk = talk if talk is not None else np.zeros(n, bool)
        self.rng = np.random.default_rng(seed + 500)
        self.blink, f = set(), int(self.rng.integers(25, 80))
        while f < n:
            self.blink.update(range(f, f + 4))
            f += int(self.rng.integers(80, 150))
        self.size = self.h * (.94 / 1200 if self.close else .24 / 1400 if t["size"] == "small" else .30 / 1400 if t["size"] == "far" else .78 / 1400)
        self.who, self.far = t.get("who", "toby"), t["size"] == "far"
        self.scale = CAST.get(self.who, {}).get("scale", 1)
        if not self.close:
            self.size *= self.scale
        self.foot = .80 if self.far else .91   # พิกเซลฉากต่อพิกเซลภาพ
        x = t["x"]
        x0, x1 = max(0, int((x - .16) * self.w)), int((x + .16) * self.w)
        tone = cv2.resize(bg[int(self.h * .3):int(self.h * .9), x0:x1], (1, 1), interpolation=cv2.INTER_AREA)[0, 0].astype(float)
        lum = tone.mean()
        hue = np.clip(tone / max(lum, 1), .7, 1.3) * .28 + .72            # ย้อมสีและแสงให้เข้ากับฉาก
        self.gain = np.append(hue * np.clip(.72 + lum / 260, .74, 1.08), 1.)
        self.head = (x, .40) if self.close else (x, self._head_y())

    def _head_y(self):
        return .91 - (1334 - (690 if self.t["pose"] == "cower" else 340)) * .78 / 1400 * self.scale

    def frame(self, f):
        e, shut = self.t["expr"], self.t["expr"] == "flinch"
        kind = "talk" if self.talk[min(f, self.n - 1)] else "blink" if f in self.blink and not shut else "base"
        return _sprite(self.who, f"closeup/{e}_{kind}" if self.close else f"night/{self.t['pose']}/{e}_{kind}")

    def place(self, f, cam):
        """เมทริกซ์จากพิกเซลภาพโทบี้ไปพิกเซลจอ cam = (ซ้าย, บน, อัตราส่วน) ของกล้องในฉาก"""
        t, p = f / FPS, self.t["pose"]
        x, y, s = self.t["x"] * self.w, self.h * (1.005 if self.close else self.foot), self.size
        ax, ay = (600, 1200) if self.close else (500, 1334)
        r, sy = .35 * math.sin(t * 1.3), 1 + .007 * math.sin(t * 2.3)
        if not self.close and p in WALK:
            span = min(.22, (.028 if p == "walk" else .07) * self.n / FPS) * self.w * (.6 if self.far else 1)
            x += WALK[p] * span * (f / max(1, self.n - 1) - .5)
            step = t * (1.7 if p == "walk" else 3.1) * math.pi
            y -= abs(math.sin(step)) * self.h * (.008 if p == "walk" else .02) * (.4 if self.far else 1)
            r = 1.4 * math.sin(step)
        if self.t["expr"] in SHAKY:
            x += 1.1 * math.sin(t * 47) * self.w / 1920
        c, d = math.cos(math.radians(r)) * s, math.sin(math.radians(r)) * s
        L, T, z = cam
        M = np.float32([[c, -d * sy, x - c * ax + d * sy * ay], [d, c * sy, y - d * ax - c * sy * ay]])
        M[0, 2] -= L
        M[1, 2] -= T
        return M / z

    def _beam(self, fr, M, f):
        """ลำแสงไฟฉาย วาดเล็กแล้วขยาย จึงเบาและนุ่ม"""
        a = poses(self.who)[self.t["pose"]]
        if self.far or not a.get("lens"):            # ไม่ได้ถือไฟ หรืออยู่ไกลเกินจะเห็นลำแสง
            return fr
        H, W = fr.shape[:2]
        q = 6
        s = math.hypot(M[0, 0], M[1, 0])
        p = M @ np.float32([*a["lens"], 1])
        ang = math.radians(a["angle"]) + math.atan2(M[1, 0], M[0, 0]) + .012 * math.sin(f / FPS * 5)
        far = 1250 * s
        lay = np.zeros((H // q, W // q), np.uint8)
        for k, (spread, v) in enumerate(((.24, 26), (.17, 44), (.10, 62))):
            tip = [p + far * np.array([math.cos(ang + g), math.sin(ang + g)]) for g in (-spread, 0, spread)]
            side = 26 * s * np.array([-math.sin(ang), math.cos(ang)])
            pts = np.array([p - side, *tip, p + side]) / q * 8
            cv2.fillPoly(lay, [pts.astype(np.int32)], v, cv2.LINE_AA, 3)
        yy, xx = np.ogrid[:H // q, :W // q]
        fall = np.clip(1 - np.hypot(xx * q - p[0], yy * q - p[1]) / far, 0, 1).astype(np.float32) ** 1.3
        lay = (cv2.GaussianBlur(lay, (0, 0), 4) * fall)
        cv2.circle(lay, (int(p[0] / q), int(p[1] / q)), max(2, int(42 * s / q)), 150, -1, cv2.LINE_AA)
        lay = cv2.GaussianBlur(lay, (0, 0), 3)
        lay *= 1 if (f + 17) % 131 > 5 else .35          # ไฟกะพริบนานๆ ครั้ง
        col = np.dstack([lay * .62, lay * .88, lay]).clip(0, 255).astype(np.uint8)
        return cv2.add(fr, cv2.resize(col, (W, H), interpolation=cv2.INTER_LINEAR))

    def draw(self, fr, f, cam):
        M = self.place(f, cam)
        H, W = fr.shape[:2]
        im = self.frame(f)
        if not self.close:                                # เงาใต้เท้า
            c = M @ np.float32([500, 1326, 1])
            s = math.hypot(M[0, 0], M[1, 0])
            sh = np.zeros((H // 6, W // 6), np.uint8)
            cv2.ellipse(sh, (int(c[0] / 6), int(c[1] / 6)), (max(1, int(215 * s / 6)), max(1, int(30 * s / 6))), 0, 0, 360, 165, -1, cv2.LINE_AA)
            y0, y1 = max(0, int(c[1] - 90 * s)), min(H, int(c[1] + 90 * s))
            if y1 > y0:
                sh = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 2.2), (W, H))[y0:y1, :, None]
                fr[y0:y1] = (fr[y0:y1] * (1 - sh.astype(np.float32) / 255)).astype(np.uint8)
        q = np.float32([[0, 0, 1], [im.shape[1], 0, 1], [0, im.shape[0], 1], [im.shape[1], im.shape[0], 1]]) @ M.T
        x0, y0 = np.maximum(0, np.floor(q.min(0))).astype(int)
        x1, y1 = np.minimum([W, H], np.ceil(q.max(0))).astype(int)
        if x1 > x0 and y1 > y0:
            N = M.copy(); N[:, 2] -= (x0, y0)
            sp = cv2.warpAffine(im, N, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_AREA if N[0, 0] < .5 else cv2.INTER_LINEAR)
            sp = cv2.transform(sp, np.diag(self.gain).astype(np.float32))
            roi = fr[y0:y1, x0:x1]
            inv = cv2.cvtColor(255 - sp[..., 3], cv2.COLOR_GRAY2BGR)
            fr[y0:y1, x0:x1] = cv2.add(cv2.multiply(roi, inv, scale=1 / 255), sp[..., :3])
        return fr if self.close else self._beam(fr, M, f)


ORB = {"white": (255, 250, 236), "red": (52, 44, 255), "green": (110, 255, 96)}      # BGR


def orbs(fr, items, f, cam, w, h):
    """ลูกแก้วว่านลอยอยู่ในฉาก items = [(สี, x, y, ขนาด)] ตำแหน่งเป็นสัดส่วนของภาพ"""
    L, T, z = cam
    H, W = fr.shape[:2]
    q, t = 4, f / FPS
    yy, xx = np.ogrid[:H // q, :W // q]
    for i, (c, x, y, k) in enumerate(items):
        px = (x * w + .012 * w * math.sin(t * .55 + i) - L) / z / q
        py = (y * h + .016 * h * math.sin(t * .9 + i * 2) - T) / z / q
        r = .030 * h * k / z / q * (1 + .03 * math.sin(t * 2.2 + i))
        d = np.hypot(xx - px, yy - py).astype(np.float32) / max(r, .5)
        core = np.clip((1.06 - d) / .12, 0, 1)                     # ตัวลูกแก้ว ขอบสว่างกว่าใจกลาง
        ball = core * (.50 + .42 * np.clip(d, 0, 1) ** 3)
        hot = np.exp(-(np.hypot(xx - px + r * .32, yy - py + r * .36) / max(r * .30, .5)) ** 2) * core
        halo = (.50 * np.exp(-(d / 1.9) ** 2) + .20 * np.exp(-(d / 5.5) ** 2)) * (.88 + .12 * math.sin(t * 2.2 + i))
        lay = (np.maximum(ball, halo)[..., None] * np.float32(ORB[c]) + hot[..., None] * 210).clip(0, 255).astype(np.uint8)
        fr = cv2.add(fr, cv2.resize(lay, (W, H), interpolation=cv2.INTER_LINEAR))
    return fr


def still(bg, t, x=None):
    """วางโทบี้บนภาพนิ่ง ใช้ทำภาพปก"""
    t = dict(t, size="close", x=x if x is not None else t["x"])
    return Actor(t, bg, 0, 1).draw(bg.copy(), 0, (0, 0, bg.shape[1] / bg.shape[1]))
