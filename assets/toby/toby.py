"""Toby rig for STP Studio: svg(pose, expr, talk, blink, night) returns an SVG string."""
import math
W,H=1000,1400
S=.46
# joints are canvas pixels. torch = (hand, angle): 0 right, 90 down, 180 left, -90 up
POSES={
"stand":dict(th="ยืนถือไฟฉาย",L=((345,680),(335,790)),R=((655,680),(660,800)),k=((450,1060),(550,1060)),a=((442,1275),(558,1275)),torch=("L",125)),
"shine":dict(th="ส่องไฟ",L=((315,640),(225,575)),R=((655,690),(565,655)),k=((445,1060),(560,1060)),a=((425,1275),(575,1275)),torch=("L",180),front=1),
"walk":dict(th="ย่องเดิน",lean=-4,L=((325,665),(230,640)),R=((655,670),(705,780)),k=((405,1045),(560,1060)),a=((375,1275),(655,1255)),torch=("L",172),front=1,dir=(-1,-1),rot=(0,-18)),
"run":dict(th="วิ่งหนี",hip=(470,880),lean=9,tilt=-6,L=((325,640),(285,520)),R=((705,690),(780,585)),k=((390,1090),(640,1010)),a=((225,1100),(640,1235)),torch=("R",-40),dir=(1,1),rot=(75,-8)),
"cower":dict(th="นั่งยองกลัว",hip=(500,1130),L=((345,985),(455,955)),R=((655,985),(545,955)),k=((375,1065),(625,1065)),a=((420,1275),(580,1275)),torch=("L",-100),front=1,legs_front=1,hw=74),
"ears":dict(th="ปิดหู",L=((285,565),(392,425)),R=((715,565),(608,425)),k=((468,1060),(532,1060)),a=((430,1275),(570,1275)),torch=("floor",180),front=1),
"point":dict(th="ชี้นิ้ว",tilt=4,L=((345,680),(335,790)),R=((710,600),(815,545)),k=((450,1060),(555,1060)),a=((440,1275),(575,1275)),torch=("L",125),finger=-25),
"recoil":dict(th="ผงะถอย",hip=(520,835),lean=9,tilt=5,L=((370,690),(285,590)),R=((700,690),(610,665)),k=((410,1040),(610,1050)),a=((400,1275),(700,1265)),torch=("R",180),front=1,palm=1,dir=(-1,-1),rot=(-14,0)),
}
# pupil scale/offset, eye height, inner/outer brow offsets, mouth shape
EXPR={
"nervous":dict(th="กังวล",p=1,o=(0,0),e=1,b=(-8,10),m="wobble"),
"scared":dict(th="กลัว",p=.55,o=(0,0),e=1.08,b=(-16,10),m="open",sweat=1),
"scream":dict(th="กรี๊ด",p=.38,o=(0,0),e=1.16,b=(-20,0),m="scream",sweat=1),
"suspicious":dict(th="สงสัย",p=.95,o=(17,2),e=1,b=(10,-6),m="side",lid=.38),
"sad":dict(th="เศร้า",p=1.15,o=(0,9),e=.95,b=(-18,16),m="frown",tear=1),
"flinch":dict(th="หลับตาปี๋",p=1,o=(0,0),e=1,b=(12,-2),m="grit",shut=1,sweat=1),
"brave":dict(th="ฮึดสู้",p=1,o=(0,0),e=.95,b=(16,-10),m="flat",lid=.16),
"relieved":dict(th="โล่งใจ",p=1.05,o=(0,0),e=.95,b=(-4,2),m="smile"),
}
SK,SKD,TEE,TEED,DN,DND,DNL="#ecb78f","#b8754f","#d4662c","#a2481b","#4c74aa","#2f4f7d","#7fa3cf"
MOUTH={
"wobble":('<path d="M1036 698Q1052 684 1068 697T1100 697 1124 692" fill="none" stroke="#5a221c" stroke-width="9" stroke-linecap="round"/>',"open"),
"side":('<path d="M1050 700Q1090 700 1122 684" fill="none" stroke="#5a221c" stroke-width="9" stroke-linecap="round"/>',"open"),
"flat":('<path d="M1042 694H1118" fill="none" stroke="#5a221c" stroke-width="10" stroke-linecap="round"/>',"open"),
"frown":('<path d="M1038 708Q1080 672 1122 708" fill="none" stroke="#5a221c" stroke-width="9" stroke-linecap="round"/>',"open"),
"smile":('<path d="M1026 684Q1080 730 1134 684" fill="none" stroke="#5a221c" stroke-width="9" stroke-linecap="round"/>',"grin"),
"grit":('<path d="M1030 680H1130Q1138 712 1118 716H1042Q1022 712 1030 680Z" fill="#fff" stroke="#5a221c" stroke-width="7"/><path d="M1055 682V714M1080 682V714M1105 682V714M1030 698H1130" stroke="#5a221c" stroke-width="4"/>',"scream"),
"open":('<ellipse cx="1080" cy="698" rx="25" ry="17" fill="#4a1a1a"/>',"big"),
"scream":('<path d="M1034 688Q1080 660 1126 688Q1134 738 1080 740T1034 688Z" fill="#4a1a1a"/><path d="M1052 684Q1080 670 1108 684L1104 692H1056Z" fill="#fff"/><ellipse cx="1080" cy="728" rx="24" ry="10" fill="#c4574d"/>',"wide"),
"big":('<path d="M1042 684Q1080 670 1118 684Q1124 730 1080 730T1042 684Z" fill="#4a1a1a"/><path d="M1056 683Q1080 675 1104 683L1101 692H1059Z" fill="#fff"/>',""),
"wide":('<path d="M1040 678Q1080 654 1120 678Q1128 742 1080 744T1040 678Z" fill="#4a1a1a"/><path d="M1056 675Q1080 663 1104 675L1101 684H1059Z" fill="#fff"/><ellipse cx="1080" cy="731" rx="22" ry="9" fill="#c4574d"/>',""),
"grin":('<path d="M1026 682Q1080 696 1134 682Q1126 736 1080 736T1026 682Z" fill="#4a1a1a"/><path d="M1036 686Q1080 698 1124 686L1118 702Q1080 710 1042 702Z" fill="#fff"/>',""),
}
def head(e,talk,blink):
    x=EXPR[e]; m,t=MOUTH[x["m"]]
    if talk: m=MOUTH[t][0]
    o=['<path d="M850 400L836 520 862 505 856 580 890 555H1270L1304 580 1298 505 1324 520 1310 400Z" fill="#4e3222"/>']
    for cx in(872,1288): o.append(f'<ellipse cx="{cx}" cy="560" rx="30" ry="46" fill="#dca079"/>')
    o.append('<path d="M862 545Q880 555 872 585M1298 545Q1280 555 1288 585" stroke="#a9694a" stroke-width="5" fill="none"/>')
    o.append(f'<path d="M876 440C872 670 965 752 1080 752S1288 670 1284 440Z" fill="{SK}"/>')
    for cx in(958,1202): o.append(f'<ellipse cx="{cx}" cy="662" rx="34" ry="18" fill="#e08b6c" opacity=".5"/>')
    o.append('<path d="M872 400H1288L1290 500 1262 456 1240 480 1205 442 1172 462 1130 436 1098 458 1060 434 1020 462 985 440 948 478 922 452 874 505Z" fill="#5a3a27"/>')
    for i,cx in enumerate((992,1168)):
        if x.get("shut"):
            d=1 if i==0 else -1
            o.append(f'<path d="M{cx-30*d} 548L{cx+26*d} 572 {cx-30*d} 596" fill="none" stroke="#3a241a" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>');continue
        if blink:
            o.append(f'<path d="M{cx-42} 576Q{cx} 600 {cx+42} 576" fill="none" stroke="#3a241a" stroke-width="9" stroke-linecap="round"/>');continue
        r=19*x["p"];px=cx+x["o"][0];py=572+x["o"][1]
        o.append(f'<ellipse cx="{cx}" cy="570" rx="43" ry="{47*x["e"]:.1f}" fill="#fdf8ee"/><circle cx="{px}" cy="{py}" r="{r:.1f}" fill="#2b1a12"/><circle cx="{px-r*.35:.1f}" cy="{py-r*.4:.1f}" r="{r*.32:.1f}" fill="#fff"/>')
        if x.get("lid"):
            y=523+94*x["lid"];o.append(f'<path d="M{cx-50} 515H{cx+50}V{y:.0f}H{cx-50}Z" fill="#dca079"/><path d="M{cx-43} {y:.0f}H{cx+43}" stroke="#3a241a" stroke-width="7" stroke-linecap="round"/>')
        if x.get("tear"): o.append(f'<path d="M{cx-34} 606Q{cx} 624 {cx+34} 606L{cx+24} 618Q{cx} 632 {cx-24} 618Z" fill="#cfeaff"/>')
    if x.get("tear"): o.append('<path d="M968 652Q950 684 968 692 986 684 968 652Z" fill="#cfeaff"/>')
    o.append('<g fill="none" stroke="#241c1a" stroke-width="10"><circle cx="992" cy="570" r="76"/><circle cx="1168" cy="570" r="76"/><path d="M1066 560Q1080 546 1094 560M917 556L880 544M1243 556L1280 544"/></g>')
    o.append('<path d="M942 545Q955 515 985 508M1118 545Q1131 515 1161 508" stroke="#fff" stroke-width="7" opacity=".6" fill="none" stroke-linecap="round"/>')
    i,u=x["b"]
    o.append(f'<path d="M928 {484+u}Q972 {470+(i+u)/2:.0f} 1028 {476+i}M1232 {484+u}Q1188 {470+(i+u)/2:.0f} 1132 {476+i}" stroke="#2f1c12" stroke-width="16" stroke-linecap="round" fill="none"/>')
    o.append(f'<path d="M1070 628Q1062 652 1088 652" stroke="{SKD}" stroke-width="7" fill="none" stroke-linecap="round"/>'+m)
    if x.get("sweat"): o.append('<path d="M905 610Q886 646 905 656 924 646 905 610ZM1262 520Q1248 546 1262 554 1276 546 1262 520Z" fill="#cfeaff"/>')
    o.append('<path d="M850 415C835 230 960 160 1080 160S1325 230 1310 415Q1080 330 850 415Z" fill="#f2bf36"/><path d="M1080 160V345M965 185Q915 270 920 375M1195 185Q1245 270 1240 375" stroke="#cf9a2b" stroke-width="4" fill="none"/><ellipse cx="1080" cy="162" rx="20" ry="9" fill="#cf9a2b"/><text x="1080" y="328" font-family="Kanit" font-size="112" font-weight="800" text-anchor="middle" fill="#1f2d55" letter-spacing="4">STP</text><path d="M826 425Q1080 312 1334 425 1344 468 1298 460 1080 376 862 460 816 468 826 425Z" fill="#dba52c"/><path d="M850 440Q1080 340 1310 440" stroke="#f7d670" stroke-width="5" fill="none"/>')
    return "".join(o)
def line(p,c,w,cap="round"):
    return f'<path d="M{" L".join(f"{a:.1f} {b:.1f}" for a,b in p)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="{cap}" stroke-linejoin="round"/>'
def mix(a,b,t): return(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
def rot(x,y,d): c,s=math.cos(math.radians(d)),math.sin(math.radians(d)); return(x*c-y*s,x*s+y*c)
def torch_svg(p,ang):
    f=" scale(1 -1)" if 90<abs(ang)<=180 else ""
    return f'<g transform="translate({p[0]} {p[1]}) rotate({ang}){f}"><rect x="-46" y="-17" width="104" height="34" rx="8" fill="#2b2f39"/><rect x="-46" y="-13" width="104" height="7" fill="#626a7b"/><path d="M52 -20L74 -29H92V29H74L52 20Z" fill="#454b59"/><path d="M74 -29V29M82 -29V29" stroke="#1c1f27" stroke-width="3"/><ellipse cx="92" cy="0" rx="10" ry="28" fill="#fff3c4"/><ellipse cx="93" cy="0" rx="5" ry="18" fill="#fff"/></g>'
def arm(s,e,h,kind,ang):
    pts=[s,e,h]; o=line(pts,SKD,50)+line(pts,SK,43)
    sl=[s,mix(s,e,.62)]; o+=line(sl,TEED,74)+line(sl,TEE,67)
    if kind=="torch":
        o+=torch_svg(h,ang)+f'<g transform="translate({h[0]} {h[1]}) rotate({ang})" fill="{SK}" stroke="{SKD}" stroke-width="3">'+"".join(f'<rect x="{x}" y="-25" width="18" height="50" rx="9"/>' for x in(-34,-17,0,17))+'</g>'
    else:
        d=math.degrees(math.atan2(h[1]-e[1],h[0]-e[0]))
        o+=f'<g transform="translate({h[0]} {h[1]}) rotate({d:.1f})" fill="{SK}" stroke="{SKD}" stroke-width="3">'
        if kind=="finger": o+='<rect x="8" y="-22" width="66" height="19" rx="9.5"/><rect x="-24" y="-27" width="54" height="54" rx="22"/><path d="M8 -4H28M8 10H26" fill="none"/>'
        elif kind=="palm": o+="".join(f'<rect x="8" y="-8" width="50" height="17" rx="8.5" transform="rotate({r})"/>' for r in(-38,-14,10,34))+'<rect x="-8" y="-9" width="44" height="18" rx="9" transform="rotate(78)"/><circle r="27"/>'
        else: o+='<rect x="-24" y="-27" width="62" height="54" rx="25"/><path d="M20 -9H37M20 7H37" fill="none"/>'
        o+='</g>'
    return o
def leg(h,k,a,d,r):
    o=line([h,k,a],DND,106)+line([h,k,a],DN,98)
    c=mix(k,a,.88); o+=line([c,a],DNL,102,"butt")
    ang=math.degrees(math.atan2(a[1]-k[1],a[0]-k[0]))-90 if abs(r)>40 else r
    body='<path d="M-50 0H50Q58 56 40 56H-40Q-58 56 -50 0Z" fill="#7a4a2c"/><rect x="-54" y="44" width="108" height="15" rx="7" fill="#e2d3b6"/><path d="M-20 14H20M-22 27H22" stroke="#e2d3b6" stroke-width="5"/>' if not d else f'<g transform="scale({d} 1)"><path d="M-48 0H42Q48 16 82 24 102 34 96 56H-46Q-56 26 -48 0Z" fill="#7a4a2c"/><rect x="-52" y="44" width="152" height="15" rx="7" fill="#e2d3b6"/><path d="M22 10L42 4M34 20L54 14" stroke="#e2d3b6" stroke-width="5"/></g>'
    return o+f'<g transform="translate({a[0]} {a[1]}) rotate({ang:.1f})">{body}</g>'
def svg(pose="stand",expr="nervous",talk=False,blink=False,night=True,closeup=False):
    p=POSES[pose]; hip=p.get("hip",(500,830)); ln=p.get("lean",0); tor,ta=p["torch"]
    J=lambda x,y:(lambda q:(hip[0]+q[0],hip[1]+q[1]))(rot(x,y,ln))
    d=p.get("dir",(0,0)); r=p.get("rot",(0,0))
    legs="".join(leg(J((-1,1)[i]*p.get("hw",50),0),p["k"][i],p["a"][i],d[i],r[i]) for i in(0,1))
    tors=f'<g transform="translate({hip[0]} {hip[1]}) rotate({ln})"><path d="M-34 -350H34V-290H-34Z" fill="#c98f69"/><path d="M-112 -290Q-60 -318 -34 -318Q0 -290 34 -318 60 -318 112 -290L108 0H-108Z" fill="{TEE}"/><path d="M-34 -318Q0 -290 34 -318" stroke="{TEED}" stroke-width="7" fill="none"/><path d="M-84 -305H-54L-46 -180H-78ZM84 -305H54L46 -180H78Z" fill="{DN}"/><path d="M-84 -196H84V-90L110 -60V20Q0 60 -110 20V-60L-84 -90Z" fill="{DN}"/><path d="M-84 -186H84" stroke="{DNL}" stroke-width="4" stroke-dasharray="10 7"/><path d="M-42 -150H42V-86Q0 -66 -42 -86Z" fill="{DND}" opacity=".55"/><path d="M-108 -52H108" stroke="{DND}" stroke-width="5"/><circle cx="-62" cy="-190" r="12" fill="#e3bb62"/><circle cx="62" cy="-190" r="12" fill="#e3bb62"/></g>'
    n=J(0,-330); hd=f'<g transform="translate({n[0]:.1f} {n[1]:.1f}) rotate({ln*.4+p.get("tilt",0):.1f}) scale({S}) translate(-1080 -748)">{head(expr,talk,blink)}</g>'
    arms=""
    for s,x in(("R",96),("L",-96)):
        kind="torch" if tor==s else "finger" if "finger" in p and s=="R" else "palm" if "palm" in p else "fist"
        arms+=arm(J(x,-262),*p[s],kind,ta)
    fl=torch_svg((225,1305),180) if tor=="floor" else ""
    parts=[tors,legs] if p.get("legs_front") else [legs,tors]
    body=fl+"".join(parts)+(hd+arms if p.get("front") else arms+hd)
    if pose=="cower": body=fl+tors+legs+hd+arms
    out=f'<g id="t">{body}</g>'
    if night:
        x1,y1,x2,y2=(1,.5,0,.2) if tor=="R" and ta!=180 else (.5,.75,.6,.35) if pose=="cower" else (0,.7,1,.25)
        if closeup: x1,y1,x2,y2=.2,.42,.76,.17
        out=f'<defs><linearGradient id="n" gradientUnits="userSpaceOnUse" x1="{x1*W}" y1="{y1*H}" x2="{x2*W}" y2="{y2*H}"><stop offset=".2" stop-color="#fff0d6"/><stop offset=".52" stop-color="#dfc7b5"/><stop offset=".8" stop-color="#8b8eb0"/><stop offset="1" stop-color="#4a5687"/></linearGradient><mask id="k" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><use href="#t"/></mask></defs>'+out+f'<rect width="{W}" height="{H}" fill="url(#n)" mask="url(#k)" style="mix-blend-mode:multiply"/>'
    vb,w,h=("250 150 500 500",1200,1200) if closeup else (f"0 0 {W} {H}",W,H)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{w}" height="{h}" style="isolation:isolate">{out}</svg>'
def anchors():
    """Lens position + angle per pose, for drawing the light beam."""
    o={}
    for n,p in POSES.items():
        s,a=p["torch"]; h=(225,1305) if s=="floor" else p[s][1]
        o[n]=dict(th=p["th"],lens=[round(h[0]+92*math.cos(math.radians(a))),round(h[1]+92*math.sin(math.radians(a)))],angle=a,ground_y=1334)
    return o
