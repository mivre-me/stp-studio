"""เรียก Gemini Interactions API: เขียนบท วาดภาพ พากย์เสียง"""
import base64, json, random, re, time
import requests
from . import config

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


class StudioError(RuntimeError):
    """ข้อผิดพลาดที่อธิบายให้ผู้ใช้อ่านรู้เรื่อง"""


def _message(r):
    """ข้อความผิดพลาดจาก Google ซึ่งบางครั้งห่อมาเป็นรายการ"""
    try:
        j = r.json()
        j = j[0] if isinstance(j, list) else j
        return str(j.get("error", {}).get("message", ""))[:400]
    except Exception:
        return r.text[:400]


def _daily(msg):
    """โควตารายวันหมด บอกเวลาไทยที่กลับมาใช้ได้"""
    m = re.search(r"retry in (?:(\d+)h)?(?:(\d+)m)?", msg)
    when = ""
    if m and (m[1] or m[2]):
        t = time.time() + int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + 7 * 3600
        t = -(-t // 1800) * 1800                # ปัดขึ้นเป็นครึ่งชั่วโมง
        when = " กลับมาใช้ได้ราว " + time.strftime("%H:%M น. วันที่ %d/%m", time.gmtime(t))
    return f"โควตา AI ของวันนี้หมดแล้ว{when} เสียงที่ทำเสร็จถูกเก็บไว้ กดสร้างใหม่แล้วจะทำต่อเฉพาะที่ขาด"


def _bad_key():
    """เดาว่าวางอะไรผิด โดยไม่แสดงตัวกุญแจ เพราะบันทึกการทำงานเปิดเป็นสาธารณะ"""
    k = config.API_KEY
    if k.startswith(("github_pat_", "ghp_")):
        why = "ค่าที่ใส่ไว้เป็นรหัส GitHub ไม่ใช่กุญแจ Gemini"
    elif "GEMINI_API_KEY" in k:
        why = "ค่าที่ใส่ไว้มีชื่อ GEMINI_API_KEY ปนอยู่ ช่อง Value ต้องมีแค่ตัวกุญแจ"
    elif any(c.isspace() for c in k):
        why = "ค่าที่ใส่ไว้มีเว้นวรรคหรือขึ้นบรรทัดใหม่ปนอยู่"
    elif "..." in k or "…" in k or "*" in k or len(k) < 30:
        why = "ค่าที่ใส่ไว้สั้นเกินไป น่าจะคัดลอกมาแค่ที่แสดงบนจอ ให้กดไอคอนคัดลอกแทน"
    else:
        why = "Google ไม่รู้จักกุญแจนี้ อาจคัดลอกไม่ครบ หรือกุญแจถูกลบไปแล้ว"
    return StudioError(f"กุญแจ Gemini ใช้ไม่ได้: {why} แก้ที่ Settings > Secrets > Actions > GEMINI_API_KEY")


def check():
    """ลองกุญแจก่อนเริ่มงาน แค่ขอรายชื่อโมเดล ไม่มีค่าใช้จ่าย"""
    if not config.API_KEY:
        raise StudioError("ยังไม่ได้ใส่ GEMINI_API_KEY ใน Settings > Secrets > Actions")
    if not config.API_KEY.isascii() or any(c.isspace() for c in config.API_KEY):
        raise _bad_key()
    try:
        r = requests.get(URL.replace("interactions", "models"), params={"pageSize": 1}, timeout=60,
                         headers={"x-goog-api-key": config.API_KEY})
    except requests.RequestException:
        return                      # เน็ตสะดุด ให้ขั้นต่อไปลองเอง
    if r.status_code in (400, 401) and "key" in _message(r).lower():
        raise _bad_key()
    if r.status_code == 403:
        raise StudioError(f"กุญแจ Gemini ไม่มีสิทธิ์ใช้งาน: {_message(r)}")


def call(body, tries=6, timeout=300):
    if not config.API_KEY:
        raise StudioError("ยังไม่ได้ใส่ GEMINI_API_KEY ใน Settings > Secrets > Actions")
    last, n, busy = "", 0, time.time() + 25 * 60
    while n < tries:
        n += 1
        try:
            r = requests.post(URL, json=body, timeout=timeout,
                              headers={"x-goog-api-key": config.API_KEY})
        except requests.RequestException as e:
            last = type(e).__name__
        else:
            if r.status_code == 200:
                return r.json()
            last = f"{r.status_code} {_message(r)}"
            if "api key not valid" in last.lower():
                raise _bad_key()
            if r.status_code == 429 and "per day" in last.lower():
                raise StudioError(_daily(last))
            if r.status_code == 429 and time.time() < busy:
                n -= 1                  # เรียกถี่เกินโควตาต่อนาที รอแล้วลองใหม่ ไม่นับเป็นความล้มเหลว
                time.sleep(15 + 15 * random.random())
                continue
            if r.status_code in (401, 403):
                raise StudioError(f"กุญแจ Gemini ใช้ไม่ได้หรือไม่มีสิทธิ์: {last}")
            if r.status_code not in (408, 429) and r.status_code < 500:
                raise StudioError(f"Gemini ไม่รับคำขอ: {last}")
        if n < tries:
            time.sleep(min(60, 5 * 2 ** (n - 1)))
    raise StudioError(f"Gemini ไม่ตอบหลังลอง {tries} ครั้ง (โควตาเต็มหรือยังไม่เปิดบิล?): {last}")


def _blocks(resp, kind):
    """หา output ชนิดที่ต้องการ เฉพาะส่วนที่โมเดลตอบ ไม่เอาภาพอ้างอิงที่เราส่งไป"""
    found = []

    def walk(x):
        if isinstance(x, dict):
            if x.get("type") in ("user_input", "thought"):
                return
            if x.get("type") == kind and (x.get("data") or x.get("text")):
                found.append(x)
                return
            for k, v in x.items():
                if k != "input":
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(resp.get("steps") or resp.get("outputs") or [])
    top = resp.get(f"output_{kind}")
    if not found and isinstance(top, dict):
        found.append(top)
    if not found and kind == "text" and isinstance(top, str):
        found.append({"text": top})
    return found


def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON")
    return json.loads(m.group(0), strict=False)


def text_json(prompt, tries=3):
    err = None
    for _ in range(tries):
        out = _blocks(call({"model": config.TEXT_MODEL, "input": prompt}), "text")
        try:
            return parse_json("".join(b["text"] for b in out))
        except ValueError as e:
            err = e
    raise StudioError(f"AI เขียนบทกลับมาไม่ครบรูปแบบ ลองกดสร้างใหม่ ({err})")


def image(prompt, refs=(), size="2K", ratio="16:9", tries=3):
    inp = [{"type": "text", "text": prompt}]
    for b in refs:
        mime = "image/png" if b[:4] == b"\x89PNG" else "image/jpeg"
        inp.append({"type": "image", "mime_type": mime, "data": base64.b64encode(b).decode()})
    for _ in range(tries):
        out = _blocks(call({"model": config.IMAGE_MODEL, "input": inp,
                            "response_format": {"type": "image", "mime_type": "image/jpeg",
                                                "aspect_ratio": ratio, "image_size": size}}), "image")
        if out and out[-1].get("data"):
            return base64.b64decode(out[-1]["data"])
    return None


def speech(text, voice, style, tries=3):
    body = {"model": config.TTS_MODEL,
            "input": [{"type": "user_input", "content": [
                {"type": "text", "text": text,
                 "annotations": [{"type": "speech_metadata", "style": style}]}]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]}}
    for _ in range(tries):
        out = _blocks(call(body), "audio")
        if out and out[0].get("data"):
            return base64.b64decode(out[-1]["data"])
    raise StudioError("AI พากย์เสียงไม่ส่งไฟล์เสียงกลับมา ลองกดสร้างใหม่")
