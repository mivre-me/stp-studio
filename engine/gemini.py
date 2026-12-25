"""เรียก Gemini Interactions API: เขียนบท วาดภาพ พากย์เสียง"""
import base64, json, re, time
import requests
from . import config

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


class StudioError(RuntimeError):
    """ข้อผิดพลาดที่อธิบายให้ผู้ใช้อ่านรู้เรื่อง"""


def call(body, tries=6, timeout=300):
    if not config.API_KEY:
        raise StudioError("ยังไม่ได้ใส่ GEMINI_API_KEY ใน Settings > Secrets > Actions")
    last = ""
    for n in range(tries):
        try:
            r = requests.post(URL, json=body, timeout=timeout,
                              headers={"x-goog-api-key": config.API_KEY})
        except requests.RequestException as e:
            last = type(e).__name__
        else:
            if r.status_code == 200:
                return r.json()
            try:
                last = str(r.json().get("error", {}).get("message", ""))[:400]
            except Exception:
                last = r.text[:400]
            last = f"{r.status_code} {last}"
            if r.status_code in (401, 403):
                raise StudioError(f"กุญแจ Gemini ใช้ไม่ได้หรือไม่มีสิทธิ์: {last}")
            if r.status_code not in (408, 429) and r.status_code < 500:
                raise StudioError(f"Gemini ไม่รับคำขอ: {last}")
        if n < tries - 1:
            time.sleep(min(60, 5 * 2 ** n))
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
                {"type": "text", "text": text, "speech_metadata": {"style": style}}]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]}}
    for _ in range(tries):
        out = _blocks(call(body), "audio")
        if out and out[0].get("data"):
            return base64.b64decode(out[0]["data"])
    raise StudioError("AI พากย์เสียงไม่ส่งไฟล์เสียงกลับมา ลองกดสร้างใหม่")
