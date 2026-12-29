"""ค่าที่ปรับได้ทั้งหมดของ STP Studio"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"            # ไฟล์ชั่วคราวของคลิปที่กำลังทำ
RIG = os.environ.get("STP_TOBY", "").strip() != "ai"   # ใช้โทบี้ตัวประจำ (ค่าเริ่มต้น) หรือให้ AI วาด
FONTS = ROOT / "assets" / "fonts"
BGM = ROOT / "assets" / "bgm"

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip().strip("\"'").strip()   # เผื่อวางติดเครื่องหมายคำพูดมา
MOCK = os.environ.get("STP_MOCK") == "1"   # ทดสอบระบบโดยไม่เรียก AI

TEXT_MODEL = "gemini-3.8-flash"
IMAGE_MODEL = "gemini-nano-banana-2.1"
TTS_MODEL = "gemini-3.8-flash-tts"

W, H, FPS = 1920, 1080, 30
CHARS_PER_SEC = 10              # ความเร็วเล่าภาษาไทยโดยประมาณ
EP_CHARS = 5000                 # คำพูดต่อตอนของซีรีส์ ได้ราว 9 นาที
EP_SECONDS = (490, 590)         # ตอนซีรีส์ต้องยาว 8-10 นาที ระบบปรับจังหวะให้เข้าช่วงนี้

# จำนวนภาพ, นาที
LENGTHS = {"test": (3, 0.7), "short": (8, 3), "medium": (14, 6), "long": (22, 10)}

VOICES = {                      # เสียงผู้เล่า
    "friend": "Achird",         # เป็นกันเอง น้ำเสียงขึ้นลงชัด
    "deep": "Algenib",          # ทุ้มแหบ
    "calm": "Charon",           # นิ่ง น่าเชื่อ
    "whisper": "Enceladus",     # กระซิบ มีลมหายใจ
}
TOBY_VOICE = "Puck"

GENRES = {
    "random": "เลือกแนวเองให้เหมาะ (ลี้ลับ สยองขวัญ สืบสวน หรือตำนานเมือง)",
    "mystery": "ลี้ลับ สืบสวน ไขปม",
    "horror": "สยองขวัญ ผี บรรยากาศกดดัน",
    "zombie": "ซอมบี้ เอาชีวิตรอด",
    "alien": "มนุษย์ต่างดาว สัญญาณลึกลับ",
    "mutant": "สัตว์กลายพันธุ์ การทดลองผิดพลาด",
    "urban": "ตำนานเมือง เรื่องเล่าที่ไม่มีใครยืนยันได้",
}

TOBY = (
    "Toby, a nervous timid 27-year-old Thai man, young adult proportions, round face, "
    "short messy brown hair, round glasses, yellow baseball cap with the letters 'STP' on the front, "
    "rust-orange short-sleeve t-shirt, blue denim overalls, brown sneakers, carrying a flashlight, "
    "no book, no notebook"
)
STYLE = (
    "Premium 2D animated horror-story illustration. Clean minimal character shapes with confident ink "
    "lines, set in richly detailed painterly environments. Cinematic low-key lighting, one motivated light "
    "source, deep blue-black shadows, volumetric haze, strong depth with foreground, midground and "
    "background. Correct anatomy, natural hands, sharp focus. "
    "No captions, no watermark, no border, no split panels, no gore."
)
