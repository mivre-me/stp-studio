"""วาดตัวละครของเรื่องด้วยโครงเดียวกับโทบี้: python3 assets/cast/cast.py [ตัว ...] แล้วได้ภาพ webp ครบทุกสีหน้า"""
import json, sys, math
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "toby"))
import toby as T

W, H, S = T.W, T.H, T.S
CAST = {
 "chat": dict(sk="#cf9468", skd="#93592f", tee="#3f6b63", teed="#274841", leg="#4a4d5c", legd="#2c2e3a", cuff="#20242c", shoe="#171a20", sole="#363c47",
              hair="#1d1815", poses=("stand", "shine", "walk", "run")),
 "maew": dict(sk="#e6b28a", skd="#ad7049", tee="#c9869a", teed="#94566b", leg="#5b3f78", legd="#3b274f", cuff="#e6b28a", shoe="#7a5a3e", sole="#d8c39a",
              hair="#241a1c", poses=("stand", "walk")),
 "boon": dict(sk="#c08c66", skd="#85552f", tee="#d9d3c2", teed="#a39b87", leg="#5a5f4a", legd="#3a3e2e", cuff="#c08c66", shoe="#5a4030", sole="#8a7458",
              hair="#d5d5d2", poses=("stand",)),
 "lek": dict(sk="#e0ad86", skd="#a46c47", tee="#7d2f3a", teed="#4f1c25", leg="#33343d", legd="#1c1d24", cuff="#33343d", shoe="#2a1c16", sole="#4a382c",
             hair="#15151b", poses=("stand",)),
 "fah": dict(sk="#e6b28a", skd="#ad7049", tee="#e8c25a", teed="#a98630", leg="#c9869a", legd="#8a5266", cuff="#e6b28a", shoe="#b5483c", sole="#e8dcc4",
             hair="#241a1c", poses=("stand",), scale=.6),
 "thong": dict(sk="#cf9e7a", skd="#8f6240", tee="#eceae2", teed="#a9a79c", leg="#8a6f49", legd="#5c4829", cuff="#cf9e7a", shoe="#6a4a2e", sole="#b59c78",
               hair="#1c1716", poses=("stand",), scale=.74),
}
CAST["chat2"] = dict(CAST["chat"], hair="#1d1815", grey=1, voice="chat", poses=("stand",))

# ---- เรื่อง "รับฝากดวง" และ "หมู่บ้านไม่มีคนตาย": like = โครงหน้า, front/back = ผม, old = ริ้วรอย
def _new(like, sk, skd, tee, teed, leg, legd, hair, poses=("stand",), **k):
    return dict(like=like, sk=sk, skd=skd, tee=tee, teed=teed, leg=leg, legd=legd, cuff=k.pop("cuff", leg), shoe=k.pop("shoe", "#2a2226"), sole=k.pop("sole", "#8a7f78"), hair=hair, poses=poses, **k)


CAST.update({
 "nim": _new("maew", "#efbe97", "#b87b55", "#8f7fc4", "#5f5190", "#3f5878", "#263a55", "#4a2c24", ("stand", "walk"), shoe="#e8e2da", sole="#ffffff",
   back='<path d="M850 430C835 215 960 150 1080 150S1325 215 1310 430C1330 560 1300 640 1350 790 1300 850 1240 810 1200 770 960 770 920 810 860 850 810 790 860 640 830 560 850 430Z" fill="#4a2c24"/><path d="M872 640q-22 70 10 130M1290 640q22 70-10 130" stroke="#7a4a3a" stroke-width="9" fill="none" stroke-linecap="round"/>',
   front='<path d="M866 540C848 300 930 196 1080 196S1312 300 1294 540Q1290 430 1236 372 1160 400 1088 330 1010 420 925 392 880 440 866 540Z" fill="#4a2c24"/><path d="M930 300Q1000 226 1100 226" stroke="#8a5a48" stroke-width="10" fill="none" stroke-linecap="round"/><path d="M856 548Q850 700 985 716" stroke="#22222c" stroke-width="9" fill="none"/><ellipse cx="858" cy="548" rx="24" ry="38" fill="#22222c"/><ellipse cx="992" cy="716" rx="17" ry="12" fill="#22222c"/>'),
 "chan": _new("maew", "#dcaa82", "#9a6642", "#4f8a86", "#2f5c5a", "#6a4a52", "#42292f", "#b9b4b0", old=1, skirt=1, shoe="#6a4a3a", sole="#c9b08a", cuff="#dcaa82", scale=.94,
   back='<circle cx="1080" cy="176" r="78" fill="#a7a29f"/><path d="M1020 170q60-50 120 0M1026 200q54-40 108 0" stroke="#d8d4d0" stroke-width="7" fill="none"/>',
   front='<path d="M866 520C848 300 940 206 1080 206S1312 300 1294 520Q1284 400 1190 340 1080 300 970 340 876 400 866 520Z" fill="#b9b4b0"/><path d="M1080 212V318M980 240Q940 290 910 370M1180 240Q1220 290 1250 370" stroke="#8f8a88" stroke-width="6" fill="none"/><g fill="none" stroke="#7a4a3a" stroke-width="9"><circle cx="988" cy="574" r="66"/><circle cx="1172" cy="574" r="66"/><path d="M1054 566q26-14 52 0"/></g>'),
 "ton": _new("thong", "#dda983", "#99643f", "#2f3340", "#1a1c26", "#4d5a4a", "#2f3a2e", "#2a2220", shoe="#c8c2b4", sole="#ffffff",
   front='<path d="M860 520C836 250 950 170 1090 176S1322 270 1298 520L1276 470Q1262 420 1230 430 1210 370 1160 440 1130 360 1080 450 1040 370 1000 450 960 390 930 460 890 430 884 500Z" fill="#2a2220"/><path d="M960 230Q1040 190 1130 204M940 270Q1000 226 1070 226" stroke="#54443e" stroke-width="9" fill="none" stroke-linecap="round"/>'),
 "sorn": _new("lek", "#cf9f7c", "#8a5c3e", "#ece8dc", "#aaa592", "#cfc7b2", "#8f886f", "#3a3a40", shoe="#3a2a22", sole="#5a463a",
   back='<path d="M862 440C850 230 960 170 1080 170S1310 230 1298 440L1312 700Q1290 740 1250 730V500H910V730Q870 740 848 700Z" fill="#3a3a40"/>',
   front='<path d="M868 500C856 270 950 196 1080 196S1304 270 1292 500Q1270 330 1080 290 890 330 868 500Z" fill="#3a3a40"/><path d="M930 300Q1080 210 1230 300M905 350Q960 270 1060 250M1255 350Q1200 270 1100 250" stroke="#85858c" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M1050 745Q1080 735 1110 745L1096 812Q1080 830 1064 812Z" fill="#4a4a50"/>'),
 "phop": _new("thong", "#e0b088", "#9f6c48", "#7fb0c8", "#4c7a92", "#33435a", "#1f2a3c", "#17171c", ("stand", "shine", "walk", "run"), shoe="#e4e0d8", sole="#ffffff",
   front='<path d="M866 500C850 270 940 186 1100 184S1312 270 1294 500L1274 480Q1268 380 1220 350 1090 380 960 320 900 380 888 480Z" fill="#17171c"/><path d="M960 262Q1060 206 1190 236" stroke="#474752" stroke-width="10" fill="none" stroke-linecap="round"/>'),
 "dao": _new("maew", "#f0c8a6", "#b98560", "#eef0ea", "#a5aeb0", "#2f6a72", "#1b434a", "#14141a", skirt=1, cuff="#f0c8a6", shoe="#4a3a34", sole="#8a7a6a",
   back='<path d="M850 440C835 215 960 160 1080 160S1325 215 1310 440L1330 930Q1290 960 1240 940V560H920V940Q870 960 830 930Z" fill="#14141a"/>',
   front='<path d="M868 560C850 290 940 200 1080 200S1310 290 1292 560Q1290 400 1080 268 870 400 868 560Z" fill="#14141a"/><path d="M905 380Q960 270 1040 240M1255 380Q1200 270 1120 240" stroke="#3c3c48" stroke-width="8" fill="none" stroke-linecap="round"/><g transform="translate(1290 420)"><g fill="#fdfbf2" stroke="#c9c2b0" stroke-width="4"><ellipse rx="20" ry="36" cy="-30"/><ellipse rx="20" ry="36" cy="-30" transform="rotate(72)"/><ellipse rx="20" ry="36" cy="-30" transform="rotate(144)"/><ellipse rx="20" ry="36" cy="-30" transform="rotate(216)"/><ellipse rx="20" ry="36" cy="-30" transform="rotate(288)"/></g><circle r="14" fill="#f0c040"/></g>'),
 "kham": _new("lek", "#c08a62", "#7f5232", "#b29a66", "#7d6a40", "#6b5c3a", "#453a22", "#8f8f92", old=1, shoe="#221a16", sole="#4a3a30",
   front='<path d="M864 510C850 280 940 200 1080 200S1310 280 1296 510L1272 490Q1266 390 1226 356 1080 320 934 356 894 390 888 490Z" fill="#8f8f92"/><path d="M950 290Q1080 230 1210 290M930 326Q1080 270 1230 326" stroke="#c4c4c8" stroke-width="7" fill="none" stroke-linecap="round"/>'),
 "yaysi": _new("maew", "#cf9c78", "#8a5a3c", "#efe6d2", "#b5a888", "#7a4a3a", "#4f2d22", "#f0efec", old=2, skirt=1, cuff="#cf9c78", shoe="#5a4030", sole="#a88a68", scale=.86,
   back='<circle cx="1080" cy="170" r="66" fill="#dcdad6"/><path d="M1150 150l70-34" stroke="#c9a040" stroke-width="12" stroke-linecap="round"/>',
   front='<path d="M868 490C852 300 950 214 1080 214S1308 300 1292 490Q1270 380 1180 330 1080 306 980 330 890 380 868 490Z" fill="#f0efec"/><path d="M1010 236Q950 280 920 360M1080 226V312M1150 236Q1210 280 1240 360" stroke="#c4c2be" stroke-width="6" fill="none"/>'),
})
TOPS = {
 "nim": lambda a, b: f'<path d="M-70 -322Q0 -262 70 -322 60 -270 0 -248 -60 -270 -70 -322Z" fill="{b}"/><path d="M0 -250V-6" stroke="{b}" stroke-width="7"/><path d="M-28 -246V-170M28 -246V-176" stroke="#fff" stroke-width="7" stroke-linecap="round"/><path d="M-80 -110H-14V-40H-92ZM80 -110H14V-40H92Z" fill="none" stroke="{b}" stroke-width="6"/><path d="M-108 -18H108V6H-108Z" fill="{b}"/>',
 "chan": lambda a, b: "".join(f'<circle cx="{x}" cy="{y}" r="9" fill="#e8c9b0"/><circle cx="{x}" cy="{y}" r="3.5" fill="#b5443c"/>' for x, y in ((-80, -230), (-50, -150), (-88, -80), (-30, -60), (40, -90), (84, -140), (70, -220), (88, -40), (6, -190))) + f'<path d="M0 -296V0" stroke="{b}" stroke-width="5"/><path d="M-52 -312Q-84 -200 -58 -90M52 -312Q84 -210 62 -120" stroke="#f0c93c" stroke-width="17" fill="none"/>' + "".join(f'<path d="M{-70 + i} {-250 + i * 24}h12M{66 - i} {-250 + i * 20}h12" stroke="#5a4210" stroke-width="3"/>' for i in range(7)),
 "ton": lambda a, b: '<path d="M-62 -200H62L84 6H-84Z" fill="#a87a4a" stroke="#6b4a28" stroke-width="5"/><path d="M-62 -200Q-60 -290 -40 -316M62 -200Q60 -290 40 -316" stroke="#6b4a28" stroke-width="10" fill="none"/><path d="M-46 -96H46V-34H-46Z" fill="none" stroke="#6b4a28" stroke-width="5"/><circle cx="0" cy="-146" r="26" fill="none" stroke="#e8d9b0" stroke-width="14"/>',
 "sorn": lambda a, b: f'<path d="M-36 -322H36V-296H-36Z" fill="{a}" stroke="{b}" stroke-width="5"/><path d="M0 -296V0" stroke="{b}" stroke-width="5"/>' + "".join(f'<circle cx="{76 * math.sin(t / 10):.0f}" cy="{-302 + 150 * (1 - math.cos(t / 10)) / 1.6:.0f}" r="11" fill="#5a2f1c" stroke="#2f170c" stroke-width="3"/>' for t in range(-21, 22, 3)) + '<path d="M-14 -150h28v40q-14 18-28 0z" fill="#c9a04a" stroke="#7a5a1c" stroke-width="4"/>',
 "phop": lambda a, b: f'<path d="M-40 -320L0 -250 40 -320 58 -304 0 -214 -58 -304Z" fill="{b}"/><path d="M26 -206H84V-140H26Z" fill="none" stroke="{b}" stroke-width="5"/><path d="M42 -222V-170M56 -222V-170" stroke="#d2504a" stroke-width="7"/><path d="M-66 -312Q-86 -190 -40 -150 0 -120 -4 -84M66 -312Q82 -250 70 -224" stroke="#2a2f3a" stroke-width="11" fill="none"/><circle cx="-4" cy="-72" r="19" fill="#c8ced4" stroke="#2a2f3a" stroke-width="6"/>',
 "dao": lambda a, b: f'<path d="M-60 -318Q0 -240 60 -318Q80 -280 50 -262 20 -240 0 -250 -20 -240 -50 -262 -80 -280 -60 -318Z" fill="#fff" stroke="{b}" stroke-width="4"/><path d="M0 -248V0" stroke="{b}" stroke-width="4"/>' + "".join(f'<circle cx="0" cy="{y}" r="6" fill="{b}"/>' for y in (-210, -160, -110, -60)),
 "kham": lambda a, b: f'<path d="M-46 -318L0 -262 46 -318 62 -296 8 -232 -8 -232 -62 -296Z" fill="{b}"/><path d="M0 -240V-10" stroke="{b}" stroke-width="5"/><path d="M-88 -220H-24V-150H-88ZM24 -220H88V-150H24Z" fill="none" stroke="{b}" stroke-width="6"/><path d="M-88 -204H-24M24 -204H88" stroke="{b}" stroke-width="6"/><path d="M28 -242H84V-226H28Z" fill="#1c2430"/><path d="M-110 -296L-58 -316M110 -296L58 -316" stroke="#c9a04a" stroke-width="15"/><path d="M-108 -26H108V4H-108Z" fill="#2a1f16"/><rect x="-20" y="-28" width="40" height="34" rx="4" fill="#d9b04a"/>',
 "yaysi": lambda a, b: f'<path d="M0 -300V0" stroke="{b}" stroke-width="4"/><path d="M-118 -286Q-60 -330 -30 -314L104 -40 60 -4 -112 -190Z" fill="#7d5a94" stroke="#543a68" stroke-width="5"/><path d="M-92 -262L74 -24M-60 -290L92 -48" stroke="#c9b0d8" stroke-width="6" stroke-dasharray="14 12"/>',
}

ARMS = {"stand": dict(L=((338, 690), (322, 812)), R=((662, 690), (678, 812))),
        "maew": dict(L=((335, 680), (425, 742)), R=((662, 690), (676, 812))),
        "boon": dict(L=((338, 690), (322, 812)), R=((680, 680), (735, 765)))}


def head(who, e, talk, blink):
    c, x = CAST[who], T.EXPR[e]
    who = c.get("like", who)
    m, t = T.MOUTH[x["m"]]
    if talk:
        m = T.MOUTH[t][0]
    hr, sk, skd, o = c["hair"], c["sk"], c["skd"], []
    lash = who in ("maew", "fah")
    if "back" in c:
        o.append(c["back"])
    elif who == "maew" and "front" not in c:
        o.append(f'<path d="M842 430C830 210 960 150 1080 150S1330 210 1318 430C1330 600 1345 730 1300 800H1235V560H925V800H860C815 730 830 600 842 430Z" fill="{hr}"/>')
    if who == "fah":
        for s in (-1, 1):
            o.append(f'<path d="M{1080+s*225} 430Q{1080+s*370} 420 {1080+s*340} 660 {1080+s*280} 640 {1080+s*215} 520Z" fill="{hr}"/><circle cx="{1080+s*238}" cy="440" r="26" fill="#d2504a"/>')
    for cx in (872, 1288):
        o.append(f'<ellipse cx="{cx}" cy="560" rx="30" ry="46" fill="{skd}"/><ellipse cx="{cx}" cy="560" rx="25" ry="41" fill="{sk}"/>')
    jaw = 772 if who in ("chat", "chat2") else 752
    o.append(f'<path d="M876 440C872 670 965 {jaw} 1080 {jaw}S1288 670 1284 440Q1270 230 1080 230T876 440Z" fill="{sk}"/>')
    if who in ("chat", "chat2"):
        o.append(f'<path d="M888 590C905 720 985 772 1080 772S1255 720 1272 590C1240 660 1190 652 1130 656Q1080 640 1030 656C970 652 920 660 888 590Z" fill="{hr}" opacity=".17"/>')
    if lash or who == "thong":
        for cx in (958, 1202):
            o.append(f'<ellipse cx="{cx}" cy="662" rx="36" ry="19" fill="#e07a68" opacity=".42"/>')
    # ผมหน้า
    if c.get("old"):
        o.append(f'<path d="M985 392Q1080 372 1175 392M1000 430Q1080 414 1160 430" stroke="{skd}" stroke-width="6" fill="none" stroke-linecap="round" opacity=".6"/>')
    glasses = ""
    if "front" in c:
        o.append(c["front"].split("<g fill=\"none\"")[0]); glasses = c["front"][len(c["front"].split("<g fill=\"none\"")[0]):]
    elif who in ("chat", "chat2"):
        o.append(f'<path d="M858 520C840 260 950 175 1080 175S1320 260 1302 520L1278 505Q1282 420 1250 380 1200 420 1150 385 1105 425 1055 380 1000 425 955 385 905 410 884 505Z" fill="{hr}"/>')
        if c.get("grey"):
            o.append('<path d="M858 520C840 260 950 175 1080 175Q1010 260 1060 382 1000 425 955 385 905 410 884 505ZM1180 190Q1290 240 1302 520L1278 505Q1282 420 1250 380 1190 300 1180 190Z" fill="#cfd0d0"/>')
        o.append('<path d="M862 395Q1080 300 1298 395L1298 432Q1080 340 862 432Z" fill="#2b3040"/><path d="M866 405Q1080 312 1294 405" stroke="#5c6680" stroke-width="5" fill="none"/>')
        o.append('<rect x="1018" y="296" width="124" height="92" rx="26" fill="#1b1f2a"/><circle cx="1080" cy="342" r="37" fill="#5c6680"/><circle cx="1080" cy="342" r="29" fill="#fff1bd"/><circle cx="1072" cy="334" r="11" fill="#fff"/>')
    elif who == "maew":
        o.append(f'<path d="M868 540C850 300 920 200 1080 200S1310 300 1292 540Q1282 420 1180 345 1120 400 1000 400 895 420 868 540Z" fill="{hr}"/><path d="M930 300Q1010 220 1130 226" stroke="#5a464a" stroke-width="9" fill="none" stroke-linecap="round"/>')
    elif who == "fah":
        o.append(f'<path d="M866 520C845 260 950 180 1080 180S1315 260 1294 520L1272 450H888Z" fill="{hr}"/><path d="M960 240Q1030 205 1110 212" stroke="#5a464a" stroke-width="9" fill="none" stroke-linecap="round"/>')
    elif who == "thong":
        o.append(f'<path d="M868 490C855 280 960 215 1080 215S1305 280 1292 490Q1262 370 1210 360H950Q898 370 868 490Z" fill="{hr}"/>')
    elif who == "lek":
        o.append(f'<path d="M866 520C850 270 930 190 1090 190S1310 270 1294 520L1272 500Q1270 400 1215 350 1080 300 940 370 890 410 888 500Z" fill="{hr}"/><path d="M950 330Q1070 240 1220 300M930 370Q1050 270 1180 270" stroke="#4a4a58" stroke-width="7" fill="none" stroke-linecap="round"/>')
    elif who == "boon":
        o.append(f'<path d="M862 545C845 420 865 340 905 300Q885 400 893 500ZM1298 545C1315 420 1295 340 1255 300Q1275 400 1267 500Z" fill="{hr}"/><path d="M960 330Q1080 300 1200 330M975 372Q1080 348 1185 372M990 412Q1080 394 1170 412" stroke="{skd}" stroke-width="6" fill="none" stroke-linecap="round" opacity=".7"/><path d="M985 262Q1080 236 1180 262" stroke="#fff" stroke-width="10" opacity=".22" fill="none" stroke-linecap="round"/>')
    small = .84 if who in ("chat", "chat2", "boon", "lek") else 1.06
    for i, cx in enumerate((988, 1172)):
        d = 1 if i == 0 else -1
        if x.get("shut"):
            o.append(f'<path d="M{cx-30*d} 548L{cx+26*d} 572 {cx-30*d} 596" fill="none" stroke="#2a1a14" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>'); continue
        if blink:
            o.append(f'<path d="M{cx-42} 572Q{cx} 596 {cx+42} 572" fill="none" stroke="#2a1a14" stroke-width="10" stroke-linecap="round"/>'); continue
        ry = 47 * x["e"] * small; r = 20 * x["p"]; px, py = cx + x["o"][0], 572 + x["o"][1]
        o.append(f'<ellipse cx="{cx}" cy="570" rx="43" ry="{ry:.1f}" fill="#fdf8ee"/><circle cx="{px}" cy="{py}" r="{r:.1f}" fill="#20130e"/><circle cx="{px-r*.35:.1f}" cy="{py-r*.4:.1f}" r="{r*.32:.1f}" fill="#fff"/>')
        top = 570 - ry
        if x.get("lid"):
            y = top + 94 * x["lid"]
            o.append(f'<path d="M{cx-48} {top-4:.0f}H{cx+48}V{y:.0f}H{cx-48}Z" fill="{sk}"/><path d="M{cx-43} {y:.0f}H{cx+43}" stroke="#2a1a14" stroke-width="9" stroke-linecap="round"/>')
        else:
            o.append(f'<path d="M{cx-44} {570-ry*.25:.0f}Q{cx-36} {top-2:.0f} {cx} {top-2:.0f}T{cx+44} {570-ry*.25:.0f}" fill="none" stroke="#2a1a14" stroke-width="{11 if lash else 8}" stroke-linecap="round"/>')
        if lash:
            q = cx - 44 * d; o.append(f'<path d="M{q} {558-ry*.2:.0f}l{-20*d} -14M{q+8*d} {546-ry*.3:.0f}l{-16*d} -18" stroke="#2a1a14" stroke-width="7" stroke-linecap="round"/>')
        if who == "boon" or c.get("old"):
            o.append(f'<path d="M{cx-34} 626Q{cx} 644 {cx+34} 626M{cx-58*d} 566l{-26*d} -12M{cx-58*d} 582l{-26*d} 6" stroke="{skd}" stroke-width="6" fill="none" stroke-linecap="round"/>')
        if x.get("tear"):
            o.append(f'<path d="M{cx-34} 604Q{cx} 622 {cx+34} 604L{cx+24} 616Q{cx} 630 {cx-24} 616Z" fill="#cfeaff"/>')
    if x.get("tear"):
        o.append('<path d="M968 645Q950 680 968 690 986 680 968 645Z" fill="#cfeaff"/>')
    i, u = x["b"]
    bw, bc = (18, "#cfcfcb") if who == "boon" else (10, hr) if lash else (17, hr)
    o.append(f'<path d="M930 {492+u}Q972 {476+(i+u)/2:.0f} 1028 {484+i}M1230 {492+u}Q1188 {476+(i+u)/2:.0f} 1132 {484+i}" stroke="{bc}" stroke-width="{bw}" stroke-linecap="round" fill="none"/>')
    o.append(f'<path d="{"M1070 626Q1062 648 1086 648" if lash or who == "thong" else "M1066 590Q1044 648 1082 652"}" stroke="{skd}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    if who == "boon":
        o.append('<path d="M985 690Q1000 655 1080 662 1160 655 1175 690 1130 672 1080 678 1030 672 985 690Z" fill="#cfcfcb"/>' + f'<path d="M940 640Q925 690 950 716M1220 640Q1235 690 1210 716" stroke="{skd}" stroke-width="6" fill="none" stroke-linecap="round"/>')
    if c.get("old") == 2:
        o.append(f'<path d="M930 650Q915 700 942 724M1230 650Q1245 700 1218 724M1040 738v14M1080 744v14M1120 738v14" stroke="{skd}" stroke-width="6" fill="none" stroke-linecap="round"/>')
    o.append(glasses)
    if who == "lek":
        o.append(f'<path d="M1020 668Q1080 650 1140 668" stroke="{hr}" stroke-width="12" stroke-linecap="round" fill="none"/>')
    dy = 16 if who == "boon" else 6 if who == "lek" else 0
    o.append(f'<g transform="translate(0 {dy})">{m}</g>')
    if x.get("sweat"):
        o.append('<path d="M905 610Q886 646 905 656 924 646 905 610ZM1262 520Q1248 546 1262 554 1276 546 1262 520Z" fill="#cfeaff"/>')
    return "".join(o)


def torso(who):
    c = CAST[who]; a, b, s, d = c["tee"], c["teed"], c["sk"], c["skd"]
    neck = f'<path d="M-34 -350H34V-285H-34Z" fill="{d}"/>'
    body = f'<path d="M-112 -290Q-60 -318 -34 -318Q0 -290 34 -318 60 -318 112 -290L108 0H-108Z" fill="{a}"/><path d="M-34 -318Q0 -290 34 -318" stroke="{b}" stroke-width="7" fill="none"/>'
    if who in TOPS:
        return neck + body + TOPS[who](a, b)
    if who in ("chat", "chat2"):
        checks = "".join(f'<path d="M{x} -308V0" stroke="{b}" stroke-width="9" opacity=".55"/>' for x in (-78, -26, 26, 78)) + "".join(f'<path d="M-110 {y}H110" stroke="{b}" stroke-width="9" opacity=".55"/>' for y in (-240, -180, -120))
        cloth = '<path d="M-116 -60Q0 -30 116 -60V8Q0 40 -116 8Z" fill="#b5443c"/><path d="M-116 -38Q0 -8 116 -38M-116 -14Q0 16 116 -14" stroke="#eadbc4" stroke-width="7" fill="none" opacity=".85"/>' + "".join(f'<path d="M{x} {-52+18*(1-abs(x)/116)}v66" stroke="#eadbc4" stroke-width="7" opacity=".6"/>' for x in (-84, -42, 0, 42, 84)) + '<path d="M62 -26l34 6 6 104-40 4z" fill="#a33a34"/><path d="M66 20l34-3M64 52l36-3" stroke="#eadbc4" stroke-width="6" opacity=".8"/>'
        return neck + body + checks + f'<path d="M0 -300V-50" stroke="{b}" stroke-width="5"/>' + "".join(f'<circle cx="0" cy="{y}" r="6" fill="#e8dfc8"/>' for y in (-250, -190, -130, -80)) + cloth
    if who == "maew":
        return neck + f'<path d="M-104 -290Q-60 -318 -34 -318Q0 -286 34 -318 60 -318 104 -290L112 -150Q168 -70 128 30 0 74 -128 30 -168 -70 -112 -150Z" fill="{a}"/><path d="M-34 -318Q0 -286 34 -318" stroke="#f2dfd6" stroke-width="9" fill="none"/><path d="M-96 -168Q0 -140 96 -168" stroke="{b}" stroke-width="6" fill="none"/><path d="M-60 -20Q0 34 74 -34" stroke="{b}" stroke-width="6" fill="none" opacity=".55" stroke-linecap="round"/>' + "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="#f2dfd6" opacity=".8"/>' for x, y in ((-70, -110), (-20, -90), (40, -108), (90, -70), (-100, -40), (-48, -36), (14, -40), (62, -8), (-6, 16), (-66, -230), (58, -236)))
    if who == "boon":
        return neck + body + f'<path d="M0 -300V0" stroke="{b}" stroke-width="5"/>' + "".join(f'<path d="M-12 {y}H12" stroke="{b}" stroke-width="7" stroke-linecap="round"/>' for y in (-250, -190, -130, -70)) + '<path d="M-96 -304Q-60 -324 -44 -314L-20 -40 -74 -30Z" fill="#8a5a8a"/><path d="M-84 -250l50 -4M-78 -190l48 -4M-74 -130l46 -4M-70 -80l46 -4" stroke="#d9c9a0" stroke-width="6"/>'
    if who == "lek":
        return neck + body + f'<path d="M-46 -318L0 -262 46 -318 60 -300 6 -228 -6 -228 -60 -300Z" fill="{b}"/><path d="M-40 -296Q0 -190 40 -296" stroke="#e8bf45" stroke-width="12" fill="none"/><circle cx="0" cy="-236" r="17" fill="#e8bf45" stroke="#a47a1e" stroke-width="4"/><path d="M-108 -26H108V4H-108Z" fill="#1a1a20"/><rect x="-22" y="-28" width="44" height="34" rx="5" fill="#d9b04a"/>'
    if who == "thong":
        return neck + body + f'<path d="M-44 -318L-6 -276 -30 -250 -66 -300ZM44 -318L6 -276 30 -250 66 -300Z" fill="#fff" stroke="{b}" stroke-width="4"/><path d="M0 -276V-20" stroke="{b}" stroke-width="5"/><path d="M34 -226h52v58h-52z" fill="none" stroke="{b}" stroke-width="5"/><path d="M-108 -24H108V4H-108Z" fill="#5a4024"/>'
    return neck + body + '<path d="M-40 -170c0-34 40-34 40-6 0-28 40-28 40 6 0 28-40 52-40 52s-40-24-40-52z" fill="#d2504a"/>'


def skirt(who, hip, k, a):
    c = CAST[who]; x = (a[0][0] + a[1][0]) / 2
    lo, w = (1250, 128) if who != "fah" else (1085, 172)
    pat = ""
    if who != "fah":
        pat = f'<path d="M{x-w} {lo-46}Q{x} {lo-22} {x+w} {lo-46}L{x+w+3} {lo}Q{x} {lo+24} {x-w-3} {lo}Z" fill="#d9a441"/>' + "".join(f'<path d="M{x-w+18+i*38} {lo-30}l12 -10 12 10 -12 12z" fill="#7a2f4a"/>' for i in range(6)) + "".join(f'<path d="M{hip[0]-118} {y}Q{(hip[0]+x)/2} {y+18} {hip[0]+118} {y}" stroke="{"#8a68aa" if who == "maew" else c["legd"]}" stroke-width="6" fill="none" opacity=".7"/>' for y in (960, 1040, 1120))
    return f'<path d="M{hip[0]-112} {hip[1]-10}L{hip[0]+112} {hip[1]-10}Q{hip[0]+140} {(hip[1]+lo)/2} {x+w} {lo}Q{x} {lo+24} {x-w} {lo}Q{hip[0]-140} {(hip[1]+lo)/2} {hip[0]-112} {hip[1]-10}Z" fill="{c["leg"]}" stroke="{c["legd"]}" stroke-width="5"/>{pat}'


def svg(who, pose="stand", expr="nervous", talk=False, blink=False, closeup=False):
    c = CAST[who]
    T.SK, T.SKD, T.TEE, T.TEED, T.DN, T.DND, T.DNL = c["sk"], c["skd"], c["tee"], c["teed"], c["leg"], c["legd"], c["cuff"]
    p = dict(T.POSES[pose])
    lit = pose != "stand"
    if not lit:
        p.update(ARMS.get(who, ARMS["stand"]), torch=("", 0), front=who in ("maew", "boon"))
    hip = p.get("hip", (500, 830)); ln = p.get("lean", 0); tor, ta = p["torch"]
    J = lambda x, y: (lambda q: (hip[0] + q[0], hip[1] + q[1]))(T.rot(x, y, ln))
    d, r = p.get("dir", (0, 0)), p.get("rot", (0, 0))
    legs = ""
    for i in (0, 1):
        if who in ("maew", "fah", "thong", "boon") or c.get("skirt"):       # ขาเปลือยใต้ซิ่นหรือขาสั้น
            keep = T.DN, T.DND; T.DN, T.DND = c["sk"], c["skd"]
            g = T.leg(J((-1, 1)[i] * 50, 0), p["k"][i], p["a"][i], d[i], r[i]).replace('stroke-width="106"', 'stroke-width="66"').replace('stroke-width="98"', 'stroke-width="58"').replace('stroke-width="102"', 'stroke-width="58"')
            T.DN, T.DND = keep
            if who in ("thong", "boon"):
                h, k, a = J((-1, 1)[i] * 50, 0), p["k"][i], p["a"][i]; z = T.mix(k, a, .02 if who == "thong" else .5)
                g += T.line([h, k, z], c["legd"], 112, "butt") + T.line([h, k, z], c["leg"], 102, "butt")
            legs += g
        else:
            legs += T.leg(J((-1, 1)[i] * 50, 0), p["k"][i], p["a"][i], d[i], r[i])
    legs = legs.replace("#7a4a2c", c["shoe"]).replace("#e2d3b6", c["sole"])
    if who in ("chat", "chat2"):                            # รองเท้าบูทยาง
        for i in (0, 1):
            k, a = p["k"][i], p["a"][i]; z = T.mix(k, a, .5)
            legs += T.line([z, a], c["shoe"], 104, "butt") + T.line([T.mix(k, a, .5), T.mix(k, a, .56)], c["sole"], 108, "butt")
    if who in ("maew", "fah") or c.get("skirt"):
        legs += skirt(who, hip, p["k"], p["a"])
    tors = f'<g transform="translate({hip[0]} {hip[1]}) rotate({ln})">{torso(who)}</g>'
    n = J(0, -330)
    hs = S * (1.28 if who == "fah" else 1.12 if who == "thong" else 1)
    hd = f'<g transform="translate({n[0]:.1f} {n[1]:.1f}) rotate({ln*.4+p.get("tilt",0):.1f}) scale({hs}) translate(-1080 -748)">{head(who, expr, talk, blink)}</g>'
    arms = ""
    if who == "boon":
        arms = '<path d="M738 720Q742 690 775 700M738 715L752 1325" stroke="#3a2618" stroke-width="22" fill="none" stroke-linecap="round"/><path d="M738 715L752 1325" stroke="#7a5636" stroke-width="13" stroke-linecap="round"/>'
    for s, x in (("R", 96), ("L", -96)):
        arms += T.arm(J(x, -262), *p[s], "torch" if tor == s else "fist", ta)
    body = legs + tors + (hd + arms if p.get("front") else arms + hd)
    if who == "maew" and pose == "stand":
        body = legs + tors + hd + arms
    x1, y1, x2, y2 = (.2, .42, .76, .17) if closeup else (1, .5, 0, .2) if pose == "run" else (0, .7, 1, .25)
    out = (f'<defs><linearGradient id="n" gradientUnits="userSpaceOnUse" x1="{x1*W}" y1="{y1*H}" x2="{x2*W}" y2="{y2*H}"><stop offset=".2" stop-color="#fff0d6"/><stop offset=".52" stop-color="#dfc7b5"/><stop offset=".8" stop-color="#8b8eb0"/><stop offset="1" stop-color="#4a5687"/></linearGradient>'
           f'<mask id="k" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><use href="#t"/></mask></defs><g id="t">{body}</g><rect width="{W}" height="{H}" fill="url(#n)" mask="url(#k)" style="mix-blend-mode:multiply"/>')
    vb, w, h = ("250 150 500 500", 1200, 1200) if closeup else (f"0 0 {W} {H}", W, H)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{w}" height="{h}" style="isolation:isolate;display:block">{out}</svg>'


def main(names):
    import cv2, numpy as np
    from playwright.sync_api import sync_playwright
    an, info = T.anchors(), {}
    f = HERE / "cast.json"
    if f.exists():
        info = json.loads(f.read_text("utf-8"))
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = b.new_page(viewport=dict(width=1200, height=1400))
        for who in names:
            c = CAST[who]
            info[who] = {"scale": c.get("scale", 1), "voice": c.get("voice", who),
                         "poses": {p: ({k: an[p][k] for k in ("lens", "angle")} if p != "stand" else {}) for p in c["poses"]}}
            for pose in (*c["poses"], None):
                for e in T.EXPR:
                    for kind in ("base", "talk", "blink"):
                        if e == "flinch" and kind == "blink":
                            continue
                        out = HERE / who / ("closeup" if pose is None else f"night/{pose}") / f"{e}_{kind}.webp"
                        out.parent.mkdir(parents=True, exist_ok=True)
                        pg.set_content("<style>body{margin:0;background:transparent}</style>" + svg(who, pose or "stand", e, kind == "talk", kind == "blink", pose is None))
                        im = cv2.imdecode(np.frombuffer(pg.locator("svg").first.screenshot(omit_background=True), np.uint8), -1)
                        cv2.imwrite(str(out), im, [cv2.IMWRITE_WEBP_QUALITY, 84])
            print(who, flush=True)
        b.close()
    f.write_text(json.dumps(info, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or list(CAST))
