"""เขียนบท: ร่าง แล้วให้บรรณาธิการเกลาอีกรอบ"""
import json
from . import config, gemini, rig

SCHEMA = """ตอบเป็น JSON ก้อนเดียว ไม่มีข้อความอื่น:
{"title":"ชื่อเรื่องไทย","youtube_title":"ไม่เกิน 90 ตัวอักษร","description":"2-3 ประโยค ไม่สปอยล์",
"tags":["..."],"thumbnail_text":"ไม่เกิน 18 ตัวอักษร","thumbnail_shot":1,
"shots":[{"image_prompt":"English. One frozen moment: place, action, camera angle, light source",
"character":true,"focus":[0.5,0.45],"sfx":"none|boom|knock|heartbeat|wind|static",
"lines":[{"who":"narrator|toby","text":"คำพูดภาษาไทย","style":"English delivery direction"}]}]}
focus = จุดสำคัญของภาพ (x,y) ตั้งแต่ 0 ถึง 1"""

RULES = """คุณเป็นนักเขียนบทเรื่องเล่าลี้ลับของช่อง YouTube "STP" โทนมืดเข้ม ไม่ลดโทน
ตัวเอก: โทบี้ ชายอายุ 27 ปี ขี้กลัว ขี้ระแวง พกไฟฉาย ไม่มีสมุดหรือหนังสือ
รูปแบบ: ผู้เล่าคนเดียว แทรกคำพูดสั้นๆ ของโทบี้เฉพาะจังหวะสำคัญ

โครงเรื่อง
- 15 วินาทีแรกเปิดด้วยเหตุการณ์ที่ค้างคาใจ ไม่ทักทาย ไม่เกริ่น
- ปูเรื่องผ่านการกระทำ แล้วไต่ระดับ 2-3 ด่าน ทุกด่านทำให้เรื่องแย่ลง
- จุดหักมุมต้องย้อนไปอธิบายรายละเอียดที่วางไว้ก่อนแล้ว จบสั้นและค้างใจ
- ปมเดียว สถานที่น้อย ตัวละครน้อย

ภาษา
- เขียนให้พูดออกเสียงได้ลื่นเหมือนคนเล่าให้เพื่อนฟังตอนดึก ประโยคสั้นสลับยาว
- เล่าสิ่งที่เห็น ได้ยิน ได้กลิ่นแบบเจาะจง ห้ามบอกอารมณ์ตรงๆ ห้ามสำนวนแปล
- เว้นวรรคตรงจังหวะหายใจ เขียนตัวเลขเป็นคำอ่าน ไม่ใช้อีโมจิหรือวงเล็บ
- text มีแต่คำที่พูดจริง วิธีพูดใส่ใน style เช่น "low, slow, holding back a secret"

ภาพ
- ช็อตติดกันต้องต่างมุมกล้องและระยะ สลับกว้าง กลาง ใกล้ มุมสูง มุมต่ำ
- ใช้เงา แสง และพื้นที่ว่างสร้างความกลัว ไม่มีเลือดหรือความรุนแรงโจ่งแจ้ง
- character เป็น true เฉพาะช็อตที่เห็นโทบี้ และเรียกเขาว่า Toby ใน image_prompt"""

if config.RIG:
    _names = lambda d: ", ".join(f"{k} ({v['th'] if isinstance(v, dict) else v})" for k, v in d.items())
    SCHEMA = SCHEMA.replace('"character":true,', '"character":true,"toby":{"pose":"stand","expr":"nervous","size":"wide","x":0.5},')
    RULES = RULES.replace(" และเรียกเขาว่า Toby ใน image_prompt", f"""
- โทบี้ถูกวางทับทีหลัง image_prompt จึงบรรยายแค่ฉากหลังที่ไม่มีคน ห้ามพูดถึง Toby หรือคนในนั้น
- ช็อตที่ character เป็น true ใส่ toby: pose เลือกจาก {_names(rig.INFO["poses"])}
  expr เลือกจาก {_names(rig.INFO["expressions"])}
  size เป็น wide (เต็มตัว) หรือ close (ครึ่งตัว) x คือตำแหน่งซ้ายไปขวา 0.25 ถึง 0.75
- walk หันซ้าย run วิ่งไปขวา ช็อตที่โทบี้พูดควรเป็น close และสีหน้าต้องตรงกับเหตุการณ์
- ช็อต wide ต้องเป็นมุมระดับสายตาที่เห็นพื้น มุมสูงมุมต่ำใช้กับช็อตที่ไม่มีโทบี้
- เห็นโทบี้ราวครึ่งหนึ่งของช็อตทั้งหมด""")


def _task(mode, text):
    if text and mode == "title":
        return f"แต่งเรื่องจากชื่อนี้: {text}"
    if text and mode == "brief":
        return f"ขยายพล็อตคร่าวๆ นี้ให้เป็นเรื่องสมบูรณ์: {text}"
    if text and mode == "full":
        return ("ผู้ใช้เขียนเรื่องมาเองตามด้านล่าง ให้คงเหตุการณ์และใจความเดิมทั้งหมด "
                f"แค่แบ่งช็อตและเกลาให้พูดลื่น:\n{text}")
    return "คิดเรื่องใหม่ที่แปลกและไม่ซ้ำใคร"


def clean(ep):
    shots = []
    for s in ep.get("shots", []):
        lines = [{"who": "toby" if l.get("who") == "toby" else "narrator",
                  "text": str(l["text"]).strip(), "style": str(l.get("style") or "low, calm, suspenseful")}
                 for l in s.get("lines", []) if str(l.get("text") or "").strip()]
        if not lines or not s.get("image_prompt"):
            continue
        try:
            fx, fy = (min(.8, max(.2, float(v))) for v in s.get("focus", [.5, .45]))
        except (TypeError, ValueError):
            fx, fy = .5, .45
        shots.append({"image_prompt": str(s["image_prompt"]), "character": bool(s.get("character")),
                      "focus": [fx, fy], "sfx": s.get("sfx", "none"), "lines": lines,
                      "toby": rig.clean(s.get("toby"), (fx, fy)) if config.RIG and s.get("character") else None})
    if not shots:
        raise gemini.StudioError("AI เขียนบทกลับมาว่าง ลองกดสร้างใหม่")
    ep["shots"] = shots
    ep["title"] = str(ep.get("title") or "เรื่องเล่าจาก STP")
    ep["youtube_title"] = str(ep.get("youtube_title") or ep["title"]).replace("<", "").replace(">", "")[:95]
    ep["description"] = str(ep.get("description") or "")
    ep["thumbnail_text"] = str(ep.get("thumbnail_text") or ep["title"])[:24]
    ep["tags"] = [str(t) for t in ep.get("tags") or []][:15]
    return ep


def spoken(ep):
    return sum(len(l["text"]) for s in ep["shots"] for l in s["lines"])


def write(mode, text, genre, length, past=()):
    n, minutes = config.LENGTHS[length]
    target = int(minutes * 60 * config.CHARS_PER_SEC)
    size = (f"จำนวน {n} ช็อตพอดี คำพูดรวมทั้งเรื่องประมาณ {target} ตัวอักษร "
            f"เฉลี่ยช็อตละ {target // n} ตัวอักษร")
    avoid = ("\nห้ามซ้ำกับเรื่องที่ทำไปแล้ว: " + " / ".join(past[:40])) if past else ""
    draft = clean(gemini.text_json(
        f"{RULES}\n\nแนว: {config.GENRES.get(genre, config.GENRES['random'])}\n"
        f"{_task(mode, text)}\nความยาว: {size}{avoid}\n\n{SCHEMA}"))
    have = spoken(draft)
    final = clean(gemini.text_json(
        f"{RULES}\n\nด้านล่างคือร่างแรก คุณเป็นบรรณาธิการ เกลาให้ดีขึ้นจริงแล้วส่งฉบับเต็มกลับมา\n"
        "- ช็อตแรกต้องหยุดคนเลื่อนผ่านได้\n- ตัดประโยคที่พูดซ้ำหรืออธิบายเกิน\n"
        "- แก้ประโยคที่ฟังเหมือนอ่านหนังสือให้เป็นภาษาพูด\n- เช็กว่าจุดหักมุมมีเบาะแสปูไว้แล้ว\n"
        f"- ความยาว: {size} (ร่างนี้มี {have} ตัวอักษร)\n\n{SCHEMA}\n\nร่างแรก:\n"
        + json.dumps(draft, ensure_ascii=False)))
    # ถ้าเกลาแล้วสั้นผิดปกติ ใช้ฉบับที่ใกล้ความยาวเป้าหมายกว่า
    ep = final if spoken(final) >= .7 * target or spoken(final) >= have else draft
    ep["shots"] = ep["shots"][:n + 2]      # กันค่าภาพบาน
    return ep
