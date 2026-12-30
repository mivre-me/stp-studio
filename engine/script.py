"""เขียนบท: ร่าง แล้วให้บรรณาธิการเกลาอีกรอบ"""
import json
import re
from . import config, gemini, rig

VIEWS = {"left": [560, 580, 1120], "center": [960, 580, 1120], "right": [1360, 580, 1120]}
SFX = ("boom", "knock", "knock32", "heartbeat", "wind", "static", "none")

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


def _orbs(fx):
    out = []
    for f in fx or []:
        c, _, v = str(f).partition(":")
        if c in rig.ORB and v:
            out.append((c, *map(float, v.split(","))))
    return out


def clean(ep):
    shots = []
    cast = ep["cast"] = {str(k): v for k, v in (ep.get("cast") or {}).items() if isinstance(v, dict) and v.get("voice")}
    for s in ep.get("shots", []):
        lines = [{"who": l["who"] if l.get("who") == "toby" or l.get("who") in cast else "narrator",
                  "text": str(l["text"]).strip(), "style": str(l.get("style") or "low, calm, suspenseful")}
                 for l in s.get("lines", []) if str(l.get("text") or "").strip()]
        if not lines or not s.get("image_prompt"):
            continue
        try:
            fx, fy = (min(.8, max(.2, float(v))) for v in s.get("focus", [.5, .45]))
        except (TypeError, ValueError):
            fx, fy = .5, .45
        shots.append({"image_prompt": str(s["image_prompt"]), "character": bool(s.get("character")),
                      "focus": [fx, fy], "sfx": s.get("sfx") if s.get("sfx") in SFX else "", "lines": lines,
                      "plate": re.sub(r"[^a-z0-9_-]", "", str(s.get("plate") or "").lower()),
                      "view": s["view"] if isinstance(s.get("view"), list) else VIEWS.get(s.get("view")),
                      "fx": [f for f in s.get("fx") or [] if f in ("torch", "dark", "flick", "rain")],
                      "orbs": _orbs(s.get("fx")),
                      "extra": [rig.clean(a, (fx, fy)) for a in s.get("extra") or []],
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


# ---------- ซีรีส์ 2-3 ตอนจบ ----------

SERIES = """ซีรีส์นี้มี {parts} ตอนจบ ตอนละ 8-10 นาที สิ่งที่ต้องมี
- ความลับหลักหนึ่งข้อที่คนดูอยากรู้ตั้งแต่นาทีแรก และได้คำตอบเต็มๆ ในตอนสุดท้ายเท่านั้น
- ความขัดแย้งระหว่างคน: อย่างน้อยสองฝ่ายพูดไม่ตรงกัน ทั้งคู่มีเหตุผลน่าเชื่อ โทบี้ต้องเลือกว่าจะเชื่อใคร
- ความขัดแย้งในใจโทบี้: นิสัยหรือเรื่องที่เขาหนีมา ต้องกลับมามีผลกับการตัดสินใจครั้งสำคัญ
- มีเส้นตายที่ใกล้เข้ามาเรื่อยๆ
- ทุก 60-90 วินาทีต้องมีข้อมูลใหม่ที่ทำให้สิ่งที่คนดูเชื่ออยู่เปลี่ยนไป
- เบาะแสทุกชิ้นวางไว้ก่อนถูกใช้อย่างน้อยหนึ่งตอนหรือหลายนาที ไม่มีเฉลยลอยๆ
- ตอนที่ไม่ใช่ตอนจบ ต้องจบกลางเหตุการณ์ ที่ประโยคสุดท้ายเปลี่ยนความหมายของทั้งตอน แล้วตัดทันที ห้ามสรุป ห้ามชวนดูตอนต่อไป
- ตอนถัดไปเปิดต่อจากวินาทีนั้นเลย ทวนความไม่เกินสองประโยค
- ตอนจบเฉลยครบ แล้วทิ้งรอยสงสัยเล็กๆ หนึ่งอย่างที่มีเบาะแสรองรับ"""

BIBLE = """ตอบเป็น JSON ก้อนเดียว ไม่มีข้อความอื่น:
{"title":"ชื่อซีรีส์ไทย","secret":"ความจริงทั้งหมดของเรื่อง","conflict":"ใครขัดแย้งกับใคร เพราะอะไร","toby_flaw":"สิ่งที่โทบี้หนีมา",
"deadline":"เส้นตาย","clues":[{"clue":"เบาะแส","planted":"ตอนไหน","paid":"ตอนไหน"}],
"tags":["..."],
"cast":[{"id":"อังกฤษตัวเล็กคำเดียว","name":"ชื่อไทย","voice":"เลือกจาก VOICE","style":"English: age, gender, manner. Native Thai speaker"}],
"plates":[{"id":"อังกฤษตัวเล็กคำเดียว","prompt":"English. The empty location only, no people: place, key objects, light source, straight eye-level camera, clear floor in the lower third"}],
"episodes":[{"subtitle":"ชื่อตอน","beats":["เหตุการณ์เรียงลำดับ 10-14 ข้อ แต่ละข้อมีข้อมูลใหม่"],"last_line":"ประโยคสุดท้ายของตอน"}]}
VOICE หญิงสูงวัย Gacrux, หญิงสาว Leda, หญิงมั่นใจ Kore, ชายอ่อนแรง Enceladus, ชายสูงวัย Algenib, ชายสุขุม Charon
cast ไม่เกิน 3 คน ไม่รวมโทบี้กับผู้เล่า plates ไม่เกิน {plates} ฉาก ใช้ซ้ำได้ทุกตอน ของสำคัญที่ต้องเห็นชัดให้แยกเป็นฉากโคลสอัป"""

SHOTS = """ตอบเป็น JSON ก้อนเดียว ไม่มีข้อความอื่น:
{"youtube_title":"ไม่เกิน 90 ตัวอักษร","description":"2-3 ประโยค ไม่สปอยล์","thumbnail_text":"ไม่เกิน 14 ตัวอักษร","thumbnail_shot":1,
"shots":[{"plate":"id จาก plates","view":"full|left|center|right","fx":["torch|dark|flick|rain"],"sfx":"|none|boom|knock|heartbeat|wind|static",
"character":true,"toby":{"pose":"stand","expr":"nervous","size":"wide","x":0.5},
"lines":[{"who":"narrator|toby|id จาก cast","text":"คำพูดภาษาไทย","style":"English delivery direction"}]}]}
fx ใส่เท่าที่จำเป็น: torch ไฟฉายส่องเป็นวง (ใช้กับช็อตที่ไม่มีโทบี้) dark มืดลง flick ไฟกะพริบ rain ฝนนอกอาคาร
sfx none คือดนตรีหยุดเงียบ ใช้ก่อนจุดช็อก"""


def _shots(ep, plates):
    """ผูกช็อตกับฉากของซีรีส์ ฉากที่ AI อ้างผิดใช้ฉากของช็อตก่อนหน้าแทน"""
    last = next(iter(plates))
    for s in ep.get("shots") or []:
        s["plate"] = re.sub(r"[^a-z0-9_-]", "", str(s.get("plate") or "").lower())
        for l in s.get("lines") or []:
            l["who"] = re.sub(r"[^a-z0-9_-]", "", str(l.get("who") or "").lower())
        if s["plate"] not in plates:
            s["plate"] = last
        last = s["plate"]
        s["image_prompt"] = plates[last]
    return ep


def series(mode, text, genre, parts, past=()):
    num = {"parts": parts, "plates": 9 + 3 * parts}
    fill = lambda t: t.replace("{parts}", str(num["parts"])).replace("{plates}", str(num["plates"]))
    avoid = ("\nห้ามซ้ำกับเรื่องที่ทำไปแล้ว: " + " / ".join(past[:40])) if past else ""
    ask = (f"{RULES}\n\n{fill(SERIES)}\n\nแนว: {config.GENRES.get(genre, config.GENRES['random'])}\n"
           f"{_task(mode, text)}{avoid}\n\nวางโครงซีรีส์ทั้งเรื่องก่อน ยังไม่ต้องเขียนบท\n{fill(BIBLE)}")
    bible = gemini.text_json(ask)
    bible = gemini.text_json(f"{ask}\n\nโครงร่างแรกอยู่ด้านล่าง หาจุดที่เดาง่าย เหตุผลอ่อน หรือเบาะแสไม่ถูกใช้ แล้วแก้ให้แน่นขึ้น "
                             "ส่งโครงฉบับเต็มกลับมา\n" + json.dumps(bible, ensure_ascii=False))
    safe = lambda v: re.sub(r"[^a-z0-9_-]", "", str(v).lower())
    plates = {safe(p["id"]): str(p["prompt"]) for p in (bible.get("plates") or [])[:num["plates"]]
              if isinstance(p, dict) and safe(p.get("id", "")) and p.get("prompt")}
    plan = bible.get("episodes") or []
    if not plates or len(plan) < parts:
        raise gemini.StudioError("AI วางโครงซีรีส์ไม่ครบ ลองกดสร้างใหม่")
    cast = {safe(c["id"]): {k: str(c.get(k) or "") for k in ("name", "voice", "style")}
            for c in (bible.get("cast") or [])[:3] if isinstance(c, dict) and c.get("id") and c.get("voice")}
    cast.pop("toby", None), cast.pop("narrator", None)
    out, told = [], ""
    for k in range(parts):
        size = f"จำนวน 32-38 ช็อต คำพูดรวมทั้งตอนประมาณ {config.EP_CHARS} ตัวอักษร ห้ามต่ำกว่า {int(config.EP_CHARS * .9)}"
        base = (f"{RULES}\n\n{fill(SERIES)}\n\nโครงซีรีส์:\n{json.dumps(bible, ensure_ascii=False)}\n\n"
                f"บทตอนก่อนหน้า:\n{told or 'ยังไม่มี'}\n\n")
        want = f"ตอนที่ {k + 1} จาก {parts}{' ซึ่งเป็นตอนจบ' if k == parts - 1 else ''}\nความยาว: {size}\n\n{SHOTS}"
        read = lambda p: clean(_shots({**gemini.text_json(p), "cast": cast}, plates))
        best = read(f"{base}เขียนบทเต็มของ{want}")
        for _ in range(3):              # เกลาหนึ่งรอบเสมอ และขยายต่อถ้ายังสั้น
            have = spoken(best)
            new = read(f"{base}คุณเป็นบรรณาธิการ เกลาบทด้านล่างแล้วส่งฉบับเต็มกลับมา\n"
                       "- ตัดประโยคซ้ำและสำนวนแปล ให้เป็นภาษาพูด\n- เพิ่มแรงกดดันและความน่าสงสัยในช่วงที่นิ่ง\n"
                       f"- ตอนนี้มี {have} ตัวอักษร ถ้าสั้นไปให้เพิ่มเหตุการณ์และรายละเอียดที่มีความหมาย ห้ามยืดด้วยคำฟุ่มเฟือย\n"
                       f"{want}\n\nบทที่ต้องเกลา:\n{json.dumps({'shots': best['shots']}, ensure_ascii=False)}")
            if spoken(new) >= min(have, config.EP_CHARS * .9):
                best = new
            if spoken(best) >= config.EP_CHARS * .86:
                break
        best["shots"] = best["shots"][:46]
        best.update(title=str(bible.get("title") or "เรื่องเล่าจาก STP"), subtitle=str(plan[k].get("subtitle") or ""),
                    tags=[str(t) for t in bible.get("tags") or []][:15])
        told += f"\n[ตอนที่ {k + 1}]\n" + "\n".join(l["text"] for s in best["shots"] for l in s["lines"])
        print(f"  ตอนที่ {k + 1}: {best['subtitle']} ({len(best['shots'])} ช็อต, {spoken(best)} ตัวอักษร)", flush=True)
        out.append(best)
    return out
