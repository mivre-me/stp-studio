"""ตัวละครลายเส้นใหม่ (สาวสวย หนุ่มหล่อ) ของเรื่อง "เธอท้อง แต่ไม่ใช่กับคน": python3 assets/cast/pretty.py [ตัว ...]"""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).parent
INK = "#1a1118"
def P(d,f="none",s="none",w=0,x=""): return f'<path d="{d}" fill="{f}"'+(f' stroke="{s}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"' if w else '')+f' {x}/>'
def E(x,y,a,b,f,ex=""): return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{f}" {ex}/>'
SK,SK2,SK3="#f8d3b8","#e9ae91","#cf866c"
LOOK = {"A": dict(h="#1d1a26", h2="#3d3a58", h3="#0f0d16", iris="#5a3524"), "C": dict(h="#2a1c22", h2="#6a4650", h3="#170d12", iris="#4a3a2c"), "D": dict(h="#2a1c22", h2="#6a4650", h3="#170d12", iris="#4a3a2c"),
        "M": dict(h="#1f1a1c", h2="#4d4348", h3="#151012", iris="#3f2a20"), "W": dict(h="#26242a", h2="#6c6a72", h3="#1a181c", iris="#2f2420")}
CAST = {
 "rin": dict(l="C", top="uni", sk=("#f8d3b8", "#e9ae91", "#cf866c")),
 "rinp": dict(l="C", top="uni", preg=1, voice="rin", sk=("#f8d3b8", "#e9ae91", "#cf866c")),
 "rinh": dict(l="D", top="home", voice="rin", sk=("#f8d3b8", "#e9ae91", "#cf866c")),
 "rinhp": dict(l="D", top="home", preg=1, voice="rin", sk=("#f8d3b8", "#e9ae91", "#cf866c")),
 "nan": dict(l="A", top="old", preg=1, sk=("#dfd5dc", "#b3a5b8", "#8d7c96")),
 "boy": dict(l="M", top="rider", male=1, sk=("#e3b08a", "#c2855f", "#9c6244")),
 "wut": dict(l="W", top="boss", male=1, sk=("#e6b894", "#c48e6c", "#9b6a4e")),
}
EXPR = {"nervous": dict(o=1.02, b=(-5, 5), m="wobble"), "scared": dict(o=1.26, b=(-10, 5), m="open", sweat=1), "scream": dict(o=1.36, b=(-12, 0), m="scream", sweat=1, pup=.7),
        "suspicious": dict(o=.82, b=(5, -4), m="side", look=(8, 1)), "sad": dict(o=.92, b=(-10, 7), m="frown", look=(2, 5), tear=1), "flinch": dict(o=1, b=(7, -1), m="grit", shut=1, sweat=1),
        "brave": dict(o=.94, b=(7, -6), m="flat"), "relieved": dict(o=.92, b=(-3, 1), m="smile")}


def eye(cx,cy,f,iris,o,look=(0,0),lash=True,pup=1):
    "f=1 ตาซ้ายของภาพ, -1 ตาขวา  หัวตาอยู่ด้านใน"
    X=lambda v:cx+v*f
    i=f"ey{cx}"
    top=26*o; white=f"M{X(-36)} {cy+5}C{X(-26)} {cy-top*.9} {X(4)} {cy-top*1.15} {X(32)} {cy+6}C{X(18)} {cy+19} {X(-20)} {cy+21} {X(-36)} {cy+5}Z"
    s=f'<clipPath id="{i}"><path d="{white}"/></clipPath>'+P(white,"#fffaf6")
    ix,iy=cx+look[0],cy-1+look[1]; r=(20 if o<1.15 else 18)*pup
    s+=f'<g clip-path="url(#{i})">'+E(ix,iy,r,r*1.12,"#24140f")+E(ix,iy+3,r*.84,r*.92,iris)+E(ix,iy+8,r*.6,r*.5,"#c98a55",'opacity=".65"')+E(ix,iy,r*.42,r*.46,"#120808")+P(f"M{X(-40)} {cy-30}H{X(40)}V{cy-9}Q{cx} {cy-18} {X(-40)} {cy-2}Z","#6a4a5a",x='opacity=".28"')+E(ix-7,iy-8,6.5,7.5,"#fff")+E(ix+7,iy+9,3,3.4,"#fff",'opacity=".9"')+'</g>'
    s+=P(f"M{X(-44)} {cy+1}C{X(-30)} {cy-top*1.05-3} {X(4)} {cy-top*1.3-3} {X(33)} {cy+7}C{X(6)} {cy-top*.95} {X(-22)} {cy-top*.72} {X(-36)} {cy+5}Z",INK)
    if lash: s+=P(f"M{X(-38)} {cy-1}L{X(-50)} {cy-8}M{X(-33)} {cy-8}L{X(-44)} {cy-18}",s=INK,w=3)
    s+=P(f"M{X(-34)} {cy-top*1.15-5}C{X(-16)} {cy-top*1.5-7} {X(10)} {cy-top*1.45-5} {X(28)} {cy-top*.75}",s=SK3,w=2.6)+P(f"M{X(-27)} {cy+18}Q{X(-4)} {cy+25} {X(17)} {cy+17}",s=SK3,w=2.4)
    return s
def shut(cx, cy, f, tight):
    X = lambda v: cx + v * f
    if tight: return P(f"M{X(-34)} {cy-14}L{X(26)} {cy+4} {X(-34)} {cy+18}", s=INK, w=6)
    return P(f"M{X(-38)} {cy+4}Q{X(-4)} {cy+24} {X(32)} {cy+10}", s=INK, w=6.5) + P(f"M{X(-36)} {cy+8}l{-12*f} 5M{X(-26)} {cy+14}l{-9*f} 9", s=INK, w=3)
def mouth(m, male, talk):
    lip, lin, dk = ("#b96a58", "#8a4636", "#4a1a18") if male else ("#d9636e", "#8a2f3c", "#5a1820")
    if talk: m = {"open": "ah", "scream": "open", "smile": "grin"}.get(m, "ah")
    if m == "ah": return P("M432 464Q450 456 468 464 466 482 450 483 434 482 432 464Z", dk, s=lip, w=4.5) + P("M438 464Q450 460 462 464L460 468H440Z", "#fff")
    if m == "grin": return P("M424 462Q450 468 476 462 470 486 450 487 430 486 424 462Z", dk, s=lip, w=4.5) + P("M430 465Q450 470 470 465L466 473H434Z", "#fff")
    if m == "open": return P("M430 466C432 452 444 450 450 453 456 450 468 452 470 466 472 490 428 490 430 466Z", dk, s=lip, w=4.5) + P("M437 461Q450 456 463 461L461 466H439Z", "#fff") + E(450, 484, 10, 4, "#c9606c")
    if m == "scream": return P("M424 462C430 446 470 446 476 462 484 504 416 504 424 462Z", dk, s=lip, w=5) + P("M432 457Q450 451 468 457L465 464H435Z", "#fff") + E(450, 494, 15, 6, "#c9606c")
    if m == "grit": return P("M426 460Q450 454 474 460L472 478Q450 484 428 478Z", "#fff", s=lip, w=5) + P("M428 469H472M442 459V480M458 459V480", s=lin, w=2)
    if male:
        d = {"smile": "M422 463Q450 482 478 461", "frown": "M428 474Q450 462 472 474", "side": "M430 470Q456 470 474 463", "wobble": "M428 469Q440 463 450 469T472 468", "flat": "M428 468H472"}[m]
        return P(d, s=lin, w=5) + P("M438 483Q450 487 462 483", s=lip, w=3, x='opacity=".6"')
    k = {"smile": 7, "frown": -5, "side": 1, "wobble": -2, "flat": 0}[m]
    s = P(f"M424 {466-k*.7}C434 460 443 456 450 460 457 456 466 460 476 {466-k*.7} 462 {468+k*.3} 438 {468+k*.3} 424 {466-k*.7}Z", "#cf5a66") + P(f"M429 {468-k*.3}C440 {469+k*.5} 460 {469+k*.5} 471 {468-k*.3} 464 482 436 482 429 {468-k*.3}Z", "#e5808a") + P(f"M424 {466-k*.7}Q450 {471+k*.6} 476 {466-k*.7}", s=lin, w=2.6) + E(450, 476, 9, 2.6, "#fff", 'opacity=".5"')
    return f'<g transform="rotate(-6 450 468)">{s}</g>' if m == "side" else s
def face(w, ex, talk=False, blink=False):
    d, x = CAST[w], EXPR[ex]; c = LOOK[d["l"]]; male = d.get("male"); o = x["o"] * (.84 if male else 1); look = x.get("look", (0, 0)); bi, bo = x["b"]
    s = E(343, 372, 13, 27, SK2) + E(557, 372, 13, 27, SK2)
    f = "M344 290C338 372 344 436 376 484 404 516 432 524 450 524S496 516 524 484C556 436 562 372 556 290Q450 190 344 290Z" if male else "M346 290C340 372 350 430 388 480 416 510 436 519 450 519S484 510 512 480C550 430 560 372 554 290Q450 190 346 290Z"
    s += '<clipPath id="fc"><path d="' + f + '"/></clipPath>' + P(f, SK) + '<g clip-path="url(#fc)">' + P("M340 240H560V306C520 284 500 322 450 300 400 322 380 286 340 312Z", SK2, x='opacity=".75"') + P("M556 300C560 430 510 500 456 522L580 530V300Z", SK2, x='opacity=".5"')
    if not male and w != "nan": s += E(384, 426, 31, 17, "#ee8f80", 'opacity=".38" filter="url(#b8)"') + E(516, 426, 31, 17, "#ee8f80", 'opacity=".38" filter="url(#b8)"')
    if w == "nan": s += E(398, 394, 40, 22, "#6a5078", 'opacity=".5" filter="url(#b8)"') + E(502, 394, 40, 22, "#6a5078", 'opacity=".5" filter="url(#b8)"')
    if w == "wut": s += P("M378 440Q450 560 522 440 530 500 450 530 370 500 378 440Z", "#6a5a58", x='opacity=".2" filter="url(#b8)"') + P("M404 424Q394 446 402 462M496 424Q506 446 498 462M384 398Q398 406 414 402M516 398Q502 406 486 402", s=SK3, w=3)
    s += "</g>"
    for cx, f in ((398, 1), (502, -1)):
        s += shut(cx, 372, f, True) if x.get("shut") else shut(cx, 372, f, False) if blink else eye(cx, 372, f, c["iris"], o, look, not male, x.get("pup", 1) * (.88 if male else 1))
    for k in (1, -1):
        X = lambda v: 450 + v * k
        t = 7 if male else 0
        s += P(f"M{X(-88)} {326+bo}C{X(-72)} {312+(bo+bi)/2-t} {X(-48)} {311+bi*.8-t} {X(-24)} {320+bi*1.1-t*.5}L{X(-24)} {322+bi*1.1+t*.6}C{X(-46)} {317+bi*.8+t*.3} {X(-70)} {319+(bo+bi)/2} {X(-88)} {326+bo}Z", c["h3"], s=c["h3"], w=2.4)
    s += P("M442 426Q450 434 460 426", s=SK3, w=3.5 if male else 3) + P("M455 388Q463 410 459 420", s=SK2, w=4)
    s += mouth(x["m"], male, talk)
    if x.get("sweat"): s += P("M566 300q-7 15 0 19 7-4 0-19z", "#cfeaff") + P("M352 420q-6 13 0 17 6-4 0-17z", "#cfeaff")
    if x.get("tear"): s += P("M380 398q-4 36 4 58", s="#dff2ff", w=5, x='opacity=".85"') + E(385, 458, 5, 7, "#dff2ff")
    if w == "wut": s += P("M352 366h16M432 366q18-10 36 0M532 366h16", s="#2c2a30", w=5) + "".join(f'<rect x="{a}" y="340" width="72" height="58" rx="16" fill="#cfe4ff" fill-opacity=".10" stroke="#2c2a30" stroke-width="5"/>' for a in (363, 465))
    return s
def strands(ps,c,w=3): return "".join(P(d,s=c,w=w,x='opacity=".75"') for d in ps)
def hairback(l):
    c=LOOK[l]
    if l=="A": return P("M330 330C300 190 370 128 450 128S600 190 570 330C590 520 640 760 618 1010 580 1040 560 1000 540 1020 500 980 400 980 360 1020 330 1000 318 1040 282 1010 260 760 310 520 330 330Z",c["h"])+strands(["M318 520Q280 760 306 1000","M582 520Q620 760 594 1000","M338 600Q316 780 340 990","M566 600Q586 780 562 990"],c["h2"],5)
    if l=="D": return P("M326 340C296 190 370 126 450 126S604 190 574 340C620 430 560 480 622 590 600 650 560 620 540 650 500 610 400 610 362 650 340 620 300 652 278 590 340 480 280 430 326 340Z",c["h"])+strands(["M330 470Q312 540 340 622","M570 470Q588 540 560 622"],c["h2"],6)
    if l in "MW": return P("M340 350C318 200 380 140 450 140S582 200 560 350L548 420H352Z",c["h"])
    return P("M334 330C312 190 380 132 450 132S588 190 566 330Q560 420 540 440H360Q340 420 334 330Z",c["h"])+P("M540 170C650 150 700 260 680 420 668 560 720 640 660 790 660 700 610 690 610 590 600 470 620 330 520 240Z",c["h"])+strands(["M610 210Q664 330 640 480T672 740","M584 210Q640 320 622 470"],c["h2"],6)+E(556,196,20,26,"#b3262a",'transform="rotate(-30 556 196)"')
def hairfront(l):
    c=LOOK[l]
    if l=="A": s=P("M330 400C310 220 372 138 450 136S590 220 570 400C566 330 548 280 520 246 510 290 470 306 448 250 430 300 388 300 372 322 350 340 340 370 330 400Z",c["h"])+P("M334 330C322 430 330 520 344 590 356 520 342 430 352 330ZM566 330C578 430 570 520 556 590 544 520 558 430 548 330Z",c["h"])
    elif l=="M": return P("M336 372C318 210 372 128 462 126S586 200 564 372L552 350C556 310 546 280 530 262 500 300 470 246 440 290 420 250 392 312 372 276 352 300 350 330 348 356Z",c["h"])+P("M380 196Q440 150 520 178M400 226Q450 190 500 206",s=c["h2"],w=9,x='opacity=".7"')
    elif l=="W": return P("M338 366C322 214 380 140 450 140S578 214 562 366L550 340C552 292 530 262 500 244 450 262 390 250 366 276 352 300 350 320 350 340Z",c["h"])+P("M384 210Q440 164 524 198M374 236Q440 196 530 226",s=c["h2"],w=7,x='opacity=".7"')
    elif l=="D": s=P("M326 420C300 220 372 134 452 134S602 220 574 420C572 340 556 300 530 262 480 300 420 262 404 222 400 280 352 320 326 420Z",c["h"])+P("M330 350C300 430 350 470 322 560 372 510 340 430 352 340ZM570 350C600 430 550 470 578 560 528 510 560 430 548 340Z",c["h"])
    else: s=P("M334 380C314 220 380 140 452 140S586 220 566 380C562 310 540 262 498 226 440 290 380 270 334 380Z",c["h"])+P("M344 320C322 400 344 460 334 530 368 470 352 390 362 312ZM560 330C574 400 562 440 568 490 544 450 548 380 544 320Z",c["h"])
    if l in "ACD": s+=P("M553 262C562 320 564 390 555 440L567 420V300ZM347 262C338 320 336 390 345 440L333 420V300Z",c["h"])
    return s+P("M378 196Q440 156 520 184",s=c["h2"],w=13,x='opacity=".8"')+P("M392 218Q446 186 500 202",s=c["h2"],w=6,x='opacity=".7"')

TOPS = {"uni": ("#1f8a8c", "#135a62", "#f3c53c", "#23222e"), "old": ("#5f8f93", "#3f656c", "#c9b070", "#34323e"), "home": ("#cdb7df", "#9a82b4", "#b49cca", "#8d9cc0"), "rider": ("#a83a34", "#6f211f", "#e8e2d8", "#2b303c"), "boss": ("#eef0f2", "#b4b9c6", "#9aa0b0", "#2a2c36")}
SHF = "M300 606C340 582 400 574 418 560 436 590 464 590 482 560 500 574 560 582 600 606 640 650 650 760 648 840L590 850 584 760"
def legs(w, c, male, bare=False):
    k = 1.12 if male else 1; X = lambda v: 450 + (v - 450) * k; s = ""
    for f in (1, -1):
        Y = lambda v: X(450 + (v - 450) * f)
        s += P(f"M{Y(300+20)} 990H{Y(452)}L{Y(446)} 1150C{Y(438)} 1290 {Y(430)} 1450 {Y(426)} 1592H{Y(350)}C{Y(346)} 1410 {Y(312)} 1180 {Y(320)} 990Z", c) + P(f"M{Y(400)} 1060Q{Y(386)} 1290 {Y(392)} 1580", s="#000", w=5, x='opacity=".16"')
        if w == "home": s += P(f"M{Y(346)} 1592H{Y(430)}V1618H{Y(346)}Z", SK2) + P(f"M{Y(434)} 1640V1620C{Y(434)} 1604 {Y(346)} 1604 {Y(334)} 1622L{Y(326)} 1640Z", "#f0c9d2")
        else: s += P(f"M{Y(434)} 1640V1602C{Y(434)} 1584 {Y(346)} 1584 {Y(338)} 1608L{Y(318)} 1640Z", "#1b1a20" if w == "boss" else "#e9e6e0") + P(f"M{Y(436)} 1640H{Y(316)}", s="#111" if w == "boss" else "#8a8690", w=9)
    return s
def body(w):
    d = CAST[w]; top = d["top"]; a, b, t, leg = TOPS[top]; preg, male = d.get("preg"), d.get("male")
    o = P("M418 480H482V566Q450 600 418 566Z", SK2) if not male else P("M404 480H496V580Q450 610 404 580Z", SK2)
    o = legs(top, leg, male) + o
    L = f'{b}'
    if preg: body_ = "C600 850 648 930 640 1010 632 1090 560 1120 450 1120S268 1090 262 1010C256 930 300 850 316 760L310 850 252 840C250 760 260 650 300 606Z"
    elif top == "home": body_ = "C592 860 606 960 612 1060H288C294 960 308 860 316 760L310 850 252 840C250 760 260 650 300 606Z"
    else: body_ = "C580 860 570 930 580 1010L320 1010C330 930 320 860 316 760L310 850 252 840C250 760 260 650 300 606Z"
    sh = SHF
    if male:
        sh = "M282 606C330 582 392 576 410 560 436 592 464 592 490 560 508 576 570 582 618 606 656 650 664 780 664 900L604 910 598 770"; body_ = "C600 860 596 930 598 1030H302C304 930 300 860 302 770L296 910 236 900C236 780 244 650 282 606Z"
        if top == "rider": sh = sh.replace("664 780 664 900L604 910", "668 800 672 1080L606 1086"); body_ = body_.replace("L296 910 236 900C236 780", "L294 1086 228 1080C232 800")
        if top == "boss": sh = sh.replace("664 780 664 900L604 910", "666 800 668 1070L606 1076"); body_ = body_.replace("L296 910 236 900C236 780", "L294 1076 232 1070C234 800")
    o += '<clipPath id="bc"><path d="' + sh + body_ + '"/></clipPath>' + P(sh + body_, a)
    g = P("M530 560C600 700 560 860 640 900V1130H480C590 1090 590 980 560 900 540 800 560 700 510 600Z", b, x='opacity=".6"')
    if preg: g += P("M300 862Q450 804 590 862M276 950Q300 900 330 880", s=b, w=6) + E(430, 960, 140, 110, "#fff", 'opacity=".16" filter="url(#b20)"')
    if top in ("uni", "old"):
        g += P("M230 800H330V850H230ZM570 800H670V850H570Z", t) + P(f"M418 560Q450 760 482 560", s=t, w=0)
        g += P("M262 690L330 640V668L258 722ZM638 690L570 640V668L642 722Z", "#fff", x='opacity=".0"')
    if top == "rider":
        g += P("M402 560L440 1040H460L498 560Z", "#e8e2d8") + P("M402 560L440 1040M498 560L460 1040", s=b, w=8) + P("M220 760H320V790H220ZM580 760H680V790H580Z", t) + P("M320 700H410M490 700H580", s=b, w=6)
    o += '<g clip-path="url(#bc)">' + g + "</g>"
    if top in ("uni", "old"):
        o += P("M414 562Q450 612 486 562L516 592 472 650 450 612 428 650 384 592Z", t, s=b, w=3) + P("M450 616V720", s=b, w=4) + "".join(E(450, y, 5, 5, "#fff") for y in (650, 690))
        o += f'<rect x="498" y="676" width="76" height="34" rx="5" fill="#fff" stroke="{b}" stroke-width="3"/>' + P("M508 688h44M508 698h30", s="#8a8a96", w=4)
        if not preg: o += P("M322 984H578V1012H322Z", "#17161c")
    elif top == "home":
        o += P("M414 562Q450 622 486 562", s=b, w=9) + P("M412 760a38 38 0 1 0 50 50 44 44 0 1 1-50-50z", "#f4ecd0") + E(486, 764, 6, 6, "#f4ecd0") + E(500, 800, 4, 4, "#f4ecd0")
    elif top == "rider":
        o += P("M402 562L424 600 384 660 364 590ZM498 562L476 600 516 660 536 590Z", b) + P("M414 566Q450 606 486 566", s="#bdb5a8", w=7)
    else:
        o += P("M404 562L450 618 496 562 520 588 482 656 450 618 418 656 380 588Z", "#fff", s=t, w=3) + P("M438 622H462L470 650 462 660 476 900 450 940 424 900 438 660 430 650Z", "#3a3f5a") + P("M450 940V1020", s=t, w=3) + f'<rect x="520" y="700" width="62" height="80" rx="6" fill="#fff" stroke="#9aa0b0" stroke-width="3"/>' + E(551, 728, 13, 14, "#c9a088") + P("M532 756h38M538 766h26", s="#8a8a96", w=4) + P("M302 1006H598V1034H302Z", "#17161c")
    o += P("M316 760Q322 700 334 670M584 760Q578 700 566 670", s=b, w=4)
    preg = preg or d.get("arms") == "hold"
    def arm(f):
        X = lambda v: 450 + v * f
        if d.get("arms") == "give" and f == -1:
            return P("M610 800C680 850 730 850 800 846L804 884C730 900 650 900 590 860Z", SK) + P("M646 760C670 800 690 812 700 816L672 874C630 862 600 850 584 830V760Z", t) + E(818, 864, 28, 22, SK)
        if male:
            y = 1080
            return P(f"M{X(-216)} {y-184}C{X(-222)} {y-110} {X(-214)} {y-40} {X(-208)} {y+20}L{X(-168)} {y+20}C{X(-160)} {y-40} {X(-152)} {y-110} {X(-152)} {y-184}Z", a if top != "x" else SK) + P(f"M{X(-212)} {y}H{X(-160)}V{y+16}H{X(-212)}Z", b) + E(X(-186), y + 42, 28, 38, SK) + P(f"M{X(-172)} {y+30}q{6*f} 20 {-2*f} 34", s=SK2, w=4)
        if preg:
            q = f > 0
            A = P(f"M{X(-196)} 836C{X(-226)} 900 {X(-214)} 960 {X(-190)} 984C{X(-150)} {1016 if q else 930} {X(-90)} {1004 if q else 914} {X(-40)} {1012 if q else 916}L{X(-36)} {972 if q else 880}C{X(-90)} {958 if q else 872} {X(-130)} {950 if q else 884} {X(-142)} 840Z", SK); y = 992 if q else 898
            return A + "".join(P(f"M{X(-52)} {y-16+i*13}Q{X(-6)} {y-22+i*13} {X(26-abs(i-1)*9)} {y-12+i*13}", s=SK2, w=15.5) + P(f"M{X(-52)} {y-17+i*13}Q{X(-6)} {y-23+i*13} {X(25-abs(i-1)*9)} {y-13+i*13}", s=SK, w=12) for i in range(4))
        return P(f"M{X(-196)} 838C{X(-210)} 930 {X(-196)} 1010 {X(-188)} 1090L{X(-152)} 1092C{X(-146)} 1010 {X(-138)} 920 {X(-142)} 842Z", SK) + E(X(-170), 1110, 24, 34, SK)
    return o + arm(1) + arm(-1)
def locks(l):
    c=LOOK[l]
    if l=="A": return P("M338 340C318 450 322 560 346 650 364 740 340 830 352 930 384 850 394 740 378 640 360 560 356 450 364 350ZM562 340C582 450 578 560 554 650 536 740 560 830 548 930 516 850 506 740 522 640 540 560 544 450 536 350Z",c["h"])+strands(["M350 420Q338 540 360 650T360 880","M550 420Q562 540 540 650T540 880"],c["h2"],4)
    if l=="D": return P("M336 350C306 440 346 490 318 560 300 620 350 650 372 700 386 640 350 590 372 540 394 480 350 440 362 350ZM564 350C594 440 554 490 582 560 600 620 550 650 528 700 514 640 550 590 528 540 506 480 550 440 538 350Z",c["h"])+strands(["M346 400Q330 460 348 510T344 610","M554 400Q570 460 552 510T556 610"],c["h2"],5)
    return ""
SQ = lambda g: f'<g transform="translate(0 34) scale(1 .915)">{g}</g>'
DEF = '<filter id="b8"><feGaussianBlur stdDeviation="8"/></filter><filter id="b20" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="20"/></filter>'
def figure(w, ex="nervous", talk=False, blink=False):
    global SK, SK2, SK3
    d = CAST[w]; l = d["l"]; SK, SK2, SK3 = d["sk"]; k = .98 if d.get("male") else .87
    return SQ(hairback(l)) + f'<g transform="translate({450-450*k} 0) scale({k} 1)">' + body(w) + "</g>" + P("M420 540Q450 568 480 540L482 520H418Z", SK3, x='opacity=".5"') + face(w, ex, talk, blink) + locks(l) + SQ(hairfront(l))
def svg(w, ex="nervous", talk=False, blink=False, closeup=False):
    g = figure(w, ex, talk, blink); cold = w == "nan"
    if closeup: vb, W, H, g = "0 0 1200 1200", 1200, 1200, f'<g transform="translate(-300 -190) scale(2)">{g}</g>'
    else: vb, W, H, g = "0 0 1000 1400", 1000, 1400, f'<g transform="translate({500-450*.815} {1334-1640*.815}) scale(.815)">{g}</g>'
    a, b = ("#dfe8ff", "#7f8fc0") if cold else ("#fff3e2", "#9a97bd")
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{W}" height="{H}" style="isolation:isolate;display:block"><defs>{DEF}<linearGradient id="n" gradientUnits="userSpaceOnUse" x1="0" y1="{H*.5}" x2="{W}" y2="{H*.35}"><stop offset=".3" stop-color="{a}"/><stop offset=".62" stop-color="#dccdcb"/><stop offset=".85" stop-color="{b}"/></linearGradient><mask id="k" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><use href="#t"/></mask></defs><g id="t">{g}</g><rect width="{W}" height="{H}" fill="url(#n)" mask="url(#k)" style="mix-blend-mode:multiply"/></svg>'


def main(names):
    import cv2, numpy as np
    from playwright.sync_api import sync_playwright
    f = HERE / "cast.json"; info = json.loads(f.read_text("utf-8"))
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome"); pg = b.new_page(viewport=dict(width=1200, height=1400))
        for w in names:
            info[w] = {"scale": 1.05 if CAST[w].get("male") else 1, "voice": CAST[w].get("voice", w), "poses": {"stand": {}}}
            for close in (0, 1):
                for e in EXPR:
                    for kind in ("base", "talk", "blink"):
                        if e == "flinch" and kind == "blink": continue
                        out = HERE / w / ("closeup" if close else "night/stand") / f"{e}_{kind}.webp"; out.parent.mkdir(parents=True, exist_ok=True)
                        pg.set_content("<style>body{margin:0;background:transparent}</style>" + svg(w, e, kind == "talk", kind == "blink", close))
                        im = cv2.imdecode(np.frombuffer(pg.locator("svg").first.screenshot(omit_background=True), np.uint8), -1)
                        cv2.imwrite(str(out), im, [cv2.IMWRITE_WEBP_QUALITY, 86])
            print(w, flush=True)
        b.close()
    f.write_text(json.dumps(info, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or list(CAST))
