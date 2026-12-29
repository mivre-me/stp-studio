# STP Studio

ทำคลิปเรื่องเล่าบนออนไลน์ทั้งหมด เครื่องของ GitHub เป็นคนทำงาน มือถือเป็นรีโมต

## ตั้งค่าครั้งแรก

1. **เปิดหน้าเว็บ:** Settings > Pages > Deploy from a branch > `main` / `(root)`
2. **กุญแจ AI:** สร้างที่ https://aistudio.google.com/apikey และเปิดบิล (โมเดลภาพไม่มีแบบฟรี)
   แล้วใส่ที่ Settings > Secrets and variables > Actions ชื่อ `GEMINI_API_KEY`
3. **รหัสเข้าหน้าเว็บ:** GitHub > Settings > Developer settings > Fine-grained tokens
   เลือกเฉพาะ repo นี้ ให้สิทธิ์ **Actions: Read and write** และ **Contents: Read** และ **Checks: Read** (ถ้ามีให้เลือก)
4. เปิด `https://<ชื่อบัญชี>.github.io/<ชื่อ repo>/` ใส่รหัส แล้วกดสร้างครบทุกตอน

อย่าส่งกุญแจหรือรหัสให้ใครทางแชต

## เชื่อม YouTube (ทำทีหลังได้)

1. Google Cloud Console: สร้างโปรเจกต์ เปิด **YouTube Data API v3**
2. ตั้ง OAuth consent เป็น External แล้วกด **Publish app** (ถ้าค้างเป็น Testing สิทธิ์จะหมดอายุใน 7 วัน)
3. สร้าง OAuth client แบบ Web application ใส่ redirect URI `https://developers.google.com/oauthplayground`
4. เปิด https://developers.google.com/oauthplayground กดรูปเฟือง ใส่ client ของตัวเอง
   ขอ scope `https://www.googleapis.com/auth/youtube.upload` ด้วยบัญชีช่อง STP แล้วแลกเป็น refresh token
5. ใส่ Secrets: `YT_CLIENT_ID` `YT_CLIENT_SECRET` `YT_REFRESH_TOKEN`

ถ้ายังไม่เชื่อม กดดาวน์โหลดตัวเต็มแล้วลงผ่านแอป YouTube เองได้

## ซีรีส์ 2-3 ตอนจบ

- **เรื่องพร้อมใช้** อยู่ใน `stories/` แก้คำพูดในไฟล์ `ep1.txt` ถึง `ep3.txt` ได้เลย เสียค่า AI แค่เสียงพากย์
- **ให้ AI แต่งใหม่** เลือกรูปแบบซีรีส์ ระบบวางความลับ ความขัดแย้ง และเบาะแสทั้งเรื่องก่อน แล้วค่อยเขียนทีละตอน ฉากใช้ร่วมกันทุกตอน
- ทุกตอนถูกปรับจังหวะให้ยาว 8-10 นาที ค่าเป้าหมายอยู่ที่ `EP_SECONDS` ใน `engine/config.py`

## ปรับแต่ง

- เสียง ความยาว ลายเส้น หน้าตาโทบี้: `engine/config.py`
- โทบี้ตัวประจำ: ภาพอยู่ใน `assets/toby/` ท่าและสีหน้าแก้ที่ `assets/toby/toby.py` การวาง ลำแสง และการขยับปากอยู่ที่ `engine/rig.py`
- เพลงประกอบ: วางไฟล์ใน `assets/bgm/`
- ใช้ภาพโทบี้ของตัวเอง (เฉพาะแบบให้ AI วาด): วางเป็น `toby_ref.jpg` ใน branch `data`

repo เป็นสาธารณะ คนอื่นเปิดดูโค้ดและคลิปที่ยังไม่เผยแพร่ได้ถ้ารู้ที่อยู่ แต่กุญแจใน Secrets ไม่แสดงให้ใครเห็น
