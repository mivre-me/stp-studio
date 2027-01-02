"""ฟังเสียงพากย์จริงแล้วจับคู่กับบท เพื่อให้ตัดท่อนถูกและซับขึ้นตรงคำพูด (ใช้ Whisper บนเครื่อง ไม่มีค่า AI)"""
import os, re, threading
import numpy as np

MODEL = os.environ.get("STP_WHISPER", "large-v3-turbo")
_lock, _model = threading.Lock(), []


def hear(a, sr=48000):
    """คืน [(ตัวอักษร, เริ่ม, จบ)] ตามที่ได้ยิน"""
    with _lock:
        if not _model:
            from faster_whisper import WhisperModel
            _model.append(WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 2))
        x = a[:len(a) // 3 * 3].reshape(-1, 3).mean(1).astype(np.float32)        # 48k -> 16k
        x = x * (.5 / max(.05, float(np.abs(x).max())))
        segs, _ = _model[0].transcribe(x, language="th", word_timestamps=True, beam_size=5,
                                       condition_on_previous_text=False, vad_filter=False)
        out = []
        for s in segs:
            for w in s.words or []:
                t = plain(w.word)
                out += [(c, w.start + (w.end - w.start) * i / len(t), w.start + (w.end - w.start) * (i + 1) / len(t))
                        for i, c in enumerate(t)]
    return out


def hear_again(a, size=14., sr=48000):
    """ฟังทีละช่วงสั้นที่ตัดตรงความเงียบ ใช้เมื่อฟังยาวแล้วข้ามบางประโยค"""
    total, cuts = len(a) / sr, [0.]
    for s, e in silences(a, sr):
        if (s + e) / 2 - cuts[-1] >= size * .5 and e - s > .25:
            cuts.append((s + e) / 2)
    cuts.append(total)
    out = []
    for x, y in zip(cuts, cuts[1:]):
        if y - x > .3:
            out += [(c, p + x, q + x) for c, p, q in hear(a[int(x * sr):int(y * sr)])]
    return out


def best(a, texts):
    """align แล้วถ้ามีท่อนที่ฟังไม่ออก ลองฟังใหม่ทีละช่วง เลือกรอบที่ตรงบทกว่า"""
    got = hear(a)
    r = align(a, texts, got)
    if min(r[2]) < .55:
        for size in (14., 7.):
            g2 = hear_again(a, size)
            r2 = align(a, texts, g2)
            if min(r2[2]) + np.mean(r2[2]) > min(r[2]) + np.mean(r[2]):
                r, got = r2, g2
            if min(r[2]) >= .55:
                break
    t, sil = 0., silences(a)
    for p, cs in zip(r[0], r[1]):               # วรรคที่ยาวผิดปกติ: มีคำแทรกหรือเงียบ
        for u, v, q in cs:
            hush = sum(max(0, min(v + t, e) - max(u + t, b)) for b, e in sil)
            if v - u - hush > 2 + len(plain(q)) * .11 or v - u > 2.6 + len(plain(q)) * .12 or v - u < len(plain(q)) * .035:
                w = [(c, x) for c, x, _ in got if t + u - .2 <= x < t + v]
                print(f"  ? {v - u:.1f} วิ (เงียบ {hush:.1f}) บท: {q!r} ได้ยิน: " + " ".join(f"{x - t - u:.1f}:" + "".join(c for c, y in w if x <= y < x + 1) for x in np.arange(t + u, t + v, 1.)), flush=True)
        t += len(p) / 48000
    t = 0.
    for p, x, sc in zip(r[0], texts, r[2]):
        u = t + len(p) / 48000
        if sc < .55:
            print(f"  ! {sc:.0%} {u - t:.1f} วิ บท: {x[:70]!r} ได้ยิน: {''.join(c for c, q, _ in got if t <= q < u)[:90]!r}", flush=True)
        t = u
    return r


def plain(t):
    return re.sub(r"[^0-9a-z\u0e01-\u0e4e]", "", t.lower().translate(str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")))


def match(ref, got):
    """จับคู่ตัวอักษรสองชุดให้ต่างกันน้อยที่สุด คืนตำแหน่งใน got ของแต่ละตัวใน ref (-1 ถ้าไม่เจอ)"""
    n, m = len(ref), len(got)
    prev, back = [j for j in range(m + 1)], []
    for i in range(1, n + 1):
        cur, b, c = [i], bytearray(m + 1), ref[i - 1]
        b[0] = 1
        for j in range(1, m + 1):
            d = prev[j - 1] + (0 if c == got[j - 1] else 1.5)
            u, l = prev[j] + 1, cur[j - 1] + 1
            if d <= u and d <= l:
                cur.append(d)
            elif u <= l:
                cur.append(u); b[j] = 1
            else:
                cur.append(l); b[j] = 2
        back.append(b)
        prev = cur
    hit, i, j = [-1] * n, n, m
    while i and j:
        b = back[i - 1][j]
        if b == 0:
            i -= 1; j -= 1
            if ref[i] == got[j]:
                hit[i] = j
        elif b == 1:
            i -= 1
        else:
            j -= 1
    i = 0                                       # ตรงกันแค่ตัวเดียวสองตัวถือว่าบังเอิญ
    while i < n:
        k = i
        while k < n and hit[k] >= 0 and (k == i or hit[k] == hit[k - 1] + 1):
            k += 1
        if 0 < k - i < 3:
            hit[i:k] = [-1] * (k - i)
        i = max(k, i + 1)
    return hit


def silences(a, sr=48000):
    w = sr // 100
    e = np.sqrt((a[:len(a) // w * w].reshape(-1, w) ** 2).mean(1))
    quiet, out, st = e < max(.004, np.percentile(e, 95) * .07), [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and st is None:
            st = i
        elif not q and st is not None:
            if i - st >= 7:
                out.append((st / 100, i / 100))
            st = None
    return out


def align(a, texts, got=None, sr=48000):
    """texts = บทของแต่ละท่อน คืน (ท่อนเสียง, ซับของแต่ละท่อน, คะแนนที่ตรงของแต่ละท่อน)"""
    from .assemble import digits, phrases
    total = len(a) / sr
    subs = [phrases(digits(t)) for t in texts]
    flat = [(n, p) for n, ps in enumerate(subs) for p in ps]
    chars = [(k, c) for k, (_, p) in enumerate(flat) for c in plain(p)]
    got = hear(a) if got is None else got
    hit = match([c for _, c in chars], [g[0] for g in got])
    # เวลาของทุกตัวอักษร: ตัวที่ได้ยินใช้เวลาจริง ที่เหลือเฉลี่ยระหว่างกัน
    xs, ys = [-.5], [0.]
    for i, j in enumerate(hit):
        if j >= 0:
            y = (got[j][1] + got[j][2]) / 2
            if y > ys[-1]:
                xs.append(i); ys.append(y)
    xs.append(len(chars) - .5); ys.append(max(total, ys[-1]))
    sil = silences(a, sr)
    tt, vv = [0.], [0.]                         # นาฬิกาที่เดินเฉพาะตอนมีเสียงพูด ตัวที่ฟังไม่ออกจะได้ไม่ไปตกในช่วงเงียบ
    for s, e in sil:
        for x, k in ((s, 1.), (e, .02)):
            if x > tt[-1]:
                vv.append(vv[-1] + (x - tt[-1]) * k); tt.append(x)
    vv.append(vv[-1] + max(.01, total - tt[-1])); tt.append(max(total, tt[-1] + .01))
    at = np.interp(np.interp(np.arange(len(chars)), xs, np.interp(ys, tt, vv)), vv, tt)

    first, last = {}, {}
    for i, (k, _) in enumerate(chars):
        first.setdefault(k, i); last[k] = i
    edge = [(0., 0.)]                           # รอยต่อก่อนวรรค k = (เริ่มเงียบ, จบเงียบ)
    for k in range(1, len(flat)):
        p = at[last[k - 1]] if k - 1 in last else edge[-1][1]
        q = at[first[k]] if k in first else p
        mid = lambda i, z: at[(first[i] + last[i]) // 2] if i in first else z
        lo, hi = mid(k - 1, p), mid(k, q)       # ช่วงเงียบต้องอยู่ระหว่างกลางวรรคก่อนกับกลางวรรคนี้
        new = flat[k][0] != flat[k - 1][0]
        reach = .8 if new else .4
        best = None
        for s, e in sil:
            far = max(0, s - q, p - e)
            if far <= reach and s < hi and e > lo and e > edge[-1][1] + .05 and s > .05 and e < total - .05:
                v = far - (1.2 if new else .6) * min(e - s, 1.)
                if best is None or v < best[0]:
                    best = (v, s, e)
        edge.append(best[1:] if best else (max((p + q) / 2, edge[-1][1] + .05),) * 2)
    edge.append((total, total))

    parts, cues, score, k = [], [], [], 0
    for n, ps in enumerate(subs):
        k1 = k + len(ps)
        t0 = 0. if n == 0 else sum(edge[k]) / 2
        t1 = total if n == len(subs) - 1 else sum(edge[k1]) / 2
        parts.append(a[int(t0 * sr):int(t1 * sr)])
        beg = [max(0., edge[i][1] - .06 - t0) if i > k else 0. for i in range(k, k1)] + [t1 - t0]
        cues.append([(round(x, 3), round(y, 3), p) for x, y, p in zip(beg, beg[1:], ps)])
        mine = [hit[i] >= 0 for i, (q, _) in enumerate(chars) if k <= q < k1]
        score.append(sum(mine) / max(1, len(mine)))
        k = k1
    return parts, cues, score


def check():
    """ฟังคลิปที่เสร็จแล้วทั้งเพลงและเสียงประกอบ เทียบกับเวลาที่ซับขึ้นจริง"""
    import json
    from . import config
    from .media import read_wav
    shown = json.loads((config.WORK / "cues.json").read_text("utf-8"))
    got = hear_again(read_wav(config.WORK / "full.mp4"), 20.)
    chars = [(k, n, c) for k, (_, t) in enumerate(shown) for n, c in enumerate(plain(t))]
    hit = match([c for *_, c in chars], [g[0] for g in got])
    late = {}
    for (k, n, _), j in zip(chars, hit):
        if j >= 0 and n < 3 and k not in late:
            late[k] = shown[k][0] - got[j][1]
    d = np.array(list(late.values()))
    print(f"ตรวจคลิปเสร็จแล้ว: เทียบได้ {len(d)}/{len(shown)} วรรค คลาดกลาง {np.median(np.abs(d)):.2f} วิ 95% ไม่เกิน {np.percentile(np.abs(d), 95):.2f} วิ เกิน 1 วิ {int((np.abs(d) > 1).sum())} วรรค")
    for k, x in sorted(late.items(), key=lambda v: -abs(v[1]))[:6]:
        h = shown[k][0] - x
        print(f"  {shown[k][0]:.1f} วิ ต่าง {x:+.2f}: {shown[k][1]} | ได้ยินตอน {h:.1f}: {''.join(c for c, p, _ in got if h - .1 <= p < h + 2.5)}")


if __name__ == "__main__":
    check()
