"""เสียงบรรยากาศ เอฟเฟกต์ และมิกซ์รวม"""
import random
import numpy as np
from . import config
from .media import read_wav, run

SR = 48000


def _noise(n, lo, hi, rng):
    """สัญญาณรบกวนเฉพาะช่วงความถี่ สร้างเป็นลูป"""
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = np.where((f > lo) & (f < hi), 1 / np.sqrt(np.maximum(f, 20)), 0)
    x = np.fft.irfft(spec * np.exp(2j * np.pi * rng.random(len(f))), n)
    return (x / np.abs(x).max()).astype(np.float32)


def sfx(name, rng):
    def t(s):
        return np.arange(int(SR * s), dtype=np.float32) / SR
    if name == "boom":
        x = t(3.2)
        return .8 * np.sin(2 * np.pi * (38 * x + 9 * (1 - np.exp(-6 * x)))) * np.exp(-1.6 * x) * np.minimum(1, x * 200)
    if name == "knock":
        out = np.zeros(int(SR * 1.7), np.float32)
        x = t(.18)
        k = (np.sin(2 * np.pi * 145 * x) + .5 * np.sin(2 * np.pi * 310 * x)) * np.exp(-34 * x)
        for at in (0, .42, .84):
            i = int(at * SR)
            out[i:i + len(k)] += .5 * k
        return out
    if name == "knock32":                  # สามครั้ง หยุด แล้วอีกสองครั้ง
        out = np.zeros(int(SR * 2.9), np.float32)
        x = t(.35)
        k = (np.sin(2 * np.pi * 118 * x) + .7 * np.sin(2 * np.pi * 236 * x + .4) + .35 * np.sin(2 * np.pi * 415 * x)) * np.exp(-26 * x)
        for at in (0, .42, .84, 1.85, 2.27):
            i = int(at * SR)
            out[i:i + len(k)] += .5 * k
        return out
    if name == "heartbeat":
        out = np.zeros(int(SR * 5), np.float32)
        x = t(.22)
        k = np.sin(2 * np.pi * 52 * x) * np.exp(-17 * x) * np.minimum(1, x * 300)
        for b in range(5):
            for at, g in ((0, .7), (.24, .45)):
                i = int((b * .95 + at) * SR)
                out[i:i + len(k)] += g * k
        return out
    if name in ("wind", "static"):
        n = int(SR * (5 if name == "wind" else 1.6))
        x = _noise(n, *((150, 900) if name == "wind" else (1500, 9000)), rng)
        return x * np.sin(np.pi * np.arange(n) / n) ** (1 if name == "wind" else .5) * (.3 if name == "wind" else .1)
    return None


def ambience(n, rng):
    """เสียงทุ้มต่ำหม่นๆ ขยับช้าๆ ใช้เมื่อไม่มีเพลงใน assets/bgm"""
    loop = SR * 40
    t = np.arange(loop, dtype=np.float32) / SR
    out = []
    for ch in range(2):
        x = np.zeros(loop, np.float32)
        for f, g in ((55, .30), (82.4, .16), (110, .10), (130.8, .07), (164.8, .04)):
            f = round((f + ch * .15) * 40) / 40
            lfo = .6 + .4 * np.sin(2 * np.pi * rng.integers(1, 5) / 40 * t + rng.random() * 6.28)
            x += g * np.sin(2 * np.pi * f * t) * lfo
        x += .22 * _noise(loop, 60, 500, rng) * (.6 + .4 * np.sin(2 * np.pi * t / 20 + ch))
        out.append(np.resize(x, n))
    return np.stack(out, 1)


def music(n, rng):
    files = [p for p in config.BGM.glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav", ".ogg")]
    if not files:
        return ambience(n, rng)
    a = read_wav(random.choice(sorted(files)))
    a = a / max(.05, float(np.sqrt((a ** 2).mean()))) * .16
    return np.repeat(np.resize(a, n)[:, None], 2, 1)


def mix(total, voices, effects, out, mutes=()):
    """voices, effects = [(เวลาเริ่ม, สัญญาณ)] mutes = ช่วงที่ดนตรีหยุดเงียบ"""
    rng = np.random.default_rng()
    n = int(total * SR)
    v = np.zeros(n + SR * 8, np.float32)
    for at, a in voices:
        i = int(at * SR)
        v[i:i + len(a)] += a
    fx = np.zeros(n + SR * 8, np.float32)
    for at, name in effects:
        a = sfx(name, rng)
        if a is not None:
            i = int(at * SR)
            fx[i:i + len(a)] += a[:len(fx) - i]
    bed = music(n, rng) * .5
    fade = np.minimum(1, np.minimum(np.arange(n) / (SR * 1.5), (n - np.arange(n)) / (SR * 2.5))).astype(np.float32)
    for t0, t1 in mutes:
        i, j, w = int(t0 * SR), min(n, int(t1 * SR)), int(SR * .5)
        gate = np.zeros(max(0, j - i), np.float32)
        a = min(w, len(gate))
        gate[:a] = np.linspace(1, 0, a)
        fade[i:j] *= gate
    bed = bed * fade[:, None] + fx[:n, None] * .8
    for name, a in (("v", v[:n, None]), ("b", bed)):
        np.clip(a, -1, 1).astype(np.float32).tofile(config.WORK / f"{name}.f32")
    raw = lambda name, ch: ["-f", "f32le", "-ar", SR, "-ac", ch, "-i", config.WORK / f"{name}.f32"]
    run(["ffmpeg", "-v", "error", "-y", *raw("v", 1), *raw("b", 2), "-filter_complex",
         "[0:a]highpass=f=75,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3500:t=q:w=1:g=1.5,"
         "acompressor=threshold=-20dB:ratio=3:attack=8:release=160:makeup=2,asplit[v][k];"
         "[1:a][k]sidechaincompress=threshold=0.02:ratio=5:attack=60:release=700[b];"
         "[v]aformat=channel_layouts=stereo[v2];[v2][b]amix=inputs=2:normalize=0,"
         "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]",
         "-map", "[a]", "-c:a", "aac", "-b:a", "192k", out])
