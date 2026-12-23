"""実写カットの絵コンテです。撮る枠・光の向き・人の動きが分かるように、動く絵で描きます。"""
import math, random
import numpy as np, skia
W, H = 1920, 1080
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
sm = lambda t: (lambda t: t * t * (3 - 2 * t))(clamp(t))
C = lambda h, a=255: skia.Color(int(h[:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(a))
BLACK, SKIN, SHADE, LIP, RED, CREAM, GOLD = "0B090B", "E2B596", "4A2A25", "A8463F", "E0341E", "FFF5E0", "FABE34"

def P(col, a=255, stroke=0, blur=0, sh=None, add=False):
    p = skia.Paint(AntiAlias=True, Color=C(col, a))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if sh: p.setShader(sh)
    if add: p.setBlendMode(skia.BlendMode.kPlus)
    return p
def lin(x0, y0, x1, y1, *cs): return skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], [C(*c) if isinstance(c, tuple) else C(c) for c in cs])
def rad(x, y, r, *cs): return skia.GradientShader.MakeRadial(skia.Point(x, y), r, [C(*c) if isinstance(c, tuple) else C(c) for c in cs])
def spline(pts, close=True):
    """点をなめらかにつないだ形です。"""
    p = skia.Path(); n = len(pts); g = lambda i: pts[i % n] if close else pts[max(0, min(n - 1, i))]; p.moveTo(*pts[0])
    for i in range(n if close else n - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); p.cubicTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, *c)
    if close: p.close()
    return p
def bg(c, *g): c.clear(C(BLACK)); c.drawPaint(P(BLACK, sh=rad(*g)) if g else P(BLACK))
def oval(c, x, y, rx, ry, p): c.drawOval(skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry), p)
def rr(c, x, y, w, h, r, p): c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, p)
def shade(c, x0, x1, a=215): c.drawPaint(P(BLACK, sh=lin(x0, 0, x1, 0, (BLACK, a), (BLACK, 0))))

def lips(c, x, y, w, o, smile=0, lit=1):
    """正面の口です。o は 0（閉）から 1（開）です。"""
    h = w * (.16 + .50 * o); k = smile * w * .13; L, R = (x - w / 2, y - k), (x + w / 2, y - k); up = w * .115; lo = w * .15; ih = w * .46 * o
    outer = skia.Path(); outer.moveTo(*L); outer.cubicTo(x - w * .28, y - up - ih * .52, x - w * .12, y - up * 1.55 - ih * .52, x, y - up * 1.05 - ih * .52); outer.cubicTo(x + w * .12, y - up * 1.55 - ih * .52, x + w * .28, y - up - ih * .52, *R); outer.cubicTo(x + w * .30, y + lo * 1.35 + ih * .62, x - w * .30, y + lo * 1.35 + ih * .62, *L); outer.close()
    c.drawPath(outer, P(LIP, sh=lin(x - w / 2, 0, x + w / 2, 0, "4C1C1D", "B0524A", "CF6E62")))
    inn = skia.Path(); inn.moveTo(L[0] + w * .05, L[1]); inn.cubicTo(x - w * .2, y - ih * .62 - 2, x + w * .2, y - ih * .62 - 2, R[0] - w * .05, R[1]); inn.cubicTo(x + w * .22, y + ih * .72 + 3, x - w * .22, y + ih * .72 + 3, L[0] + w * .05, L[1]); inn.close()
    c.save(); c.clipPath(inn, True); c.drawPaint(P("1A0508"))
    if o > .06:
        oval(c, x, y + ih * .66, w * .26, ih * .40, P("B5524F")); tw = w * .092
        for i in range(-4, 5): rr(c, x + i * tw - tw * .47, y - ih * .75 - k * .5, tw * .94, ih * .27 + w * .055 - abs(i) * w * .006, tw * .22, P("F3E8D6", sh=lin(x - w * .4, 0, x + w * .4, 0, "6E5C54", "F3E8D6")))
    c.restore(); oval(c, x + w * .13, y + ih * .52 + lo * .55, w * .09, w * .014, P(CREAM, 190 * lit, blur=max(1, w * .008))); oval(c, x + w * .10, y - ih * .5 - up * .8, w * .05, w * .008, P(CREAM, 120 * lit, blur=max(1, w * .006)))

HAIR = [("17110F", 0), ("2A1A14", 1), ("8B8680", 2), ("120E10", 3)]
def front(c, x, y, s, o=0, smile=0, hmd=True, who=0, tilt=0, puff=0, eyes=0, mark=False, lit=1., robe="E9E3D8"):
    """正面の人です。右から 1 灯が当たります。"""
    hc, hs = HAIR[who % 4]; c.save(); c.translate(x, y); c.scale(s, s)
    body = spline([(-90, 210), (-230, 270), (-420, 330), (-520, 560), (-560, 900), (560, 900), (520, 560), (420, 330), (230, 270), (90, 210)]); c.drawPath(body, P(robe, sh=lin(-520, 0, 520, 0, "15110F", "5E5750", robe)))
    c.drawPath(skia.Path().moveTo(-95, 225).lineTo(40, 520).lineTo(-30, 900), P("9E1F14", 200, stroke=26)); c.drawPath(skia.Path().moveTo(95, 225).lineTo(-60, 560), P(RED, stroke=26))
    c.rotate(tilt); rr(c, -92, 60, 184, 220, 60, P(SKIN, sh=lin(-92, 0, 92, 0, "1E100E", "6E4435", "A97760")))
    if hs in (1, 3): c.drawPath(spline([(-215, -120), (-235, 120), (-215, 330 if hs == 1 else 200), (215, 330 if hs == 1 else 200), (235, 120), (215, -120), (0, -330)]), P(hc))
    w = 188 + puff * 26; oval(c, -w, -10, 26, 52, P(SHADE)); oval(c, w, -10, 26, 52, P("C99478"))
    head = spline([(0, -265), (-140, -225), (-w, -80), (-w + 6, 60), (-150 - puff * 34, 165), (-72, 252 + 34 * o), (0, 275 + 40 * o), (72, 252 + 34 * o), (150 + puff * 34, 165), (w - 6, 60), (w, -80), (140, -225)]); c.drawPath(head, P(SKIN, sh=lin(-w, 0, w, 0, "2A1512", "9A6450", SKIN, "F5D3B8")))
    c.drawPath(spline([(-w - 8, -60), (-205, -190), (-110, -300), (60, -308), (200, -210), (w + 8, -60), (170, -140), (60, -190), (-90, -178), (-168, -120)]), P(hc)); 
    c.drawPath(skia.Path().moveTo(-26, 98).quadTo(0, 116, 30, 96), P("7A4636", 190, stroke=7)); oval(c, 20, 70, 13, 26, P("FBE3CD", 90, blur=9))
    if hmd:
        rr(c, -w - 14, -92, 2 * w + 28, 46, 18, P("2B2A2E")); rr(c, -176, -118, 352, 178, 66, P("D9D8D6", sh=lin(-176, -60, 176, 40, "2B2A2D", "8D8C8E", "F0EFEC")))
        for i in (-1, 0, 1): rr(c, i * 92 - 22, -72, 44, 86, 22, P("1A1A1D"))
    else:
        for e in (-1, 1):
            if eyes: c.drawPath(skia.Path().moveTo(e * 82 - 34, -22).quadTo(e * 82, -50, e * 82 + 34, -22), P("20120F", stroke=9))
            else: oval(c, e * 82, -28, 32, 17, P("F6EDE2")); oval(c, e * 82, -28, 16, 17, P("20120F")); oval(c, e * 82 + 5, -34, 4, 4, P(CREAM))
            c.drawPath(skia.Path().moveTo(e * 82 - 40, -76).quadTo(e * 82, -96, e * 82 + 40, -76), P(hc, stroke=11))
        if mark: rr(c, -166, -108, 332, 158, 62, P("B5503F", 150, stroke=9, blur=3))
    lips(c, 0, 168 + 16 * o, 128 + 14 * smile, o, smile, lit); c.restore()

def fork(c, x, y, ang, s=1., swell=0., cover=1., glint=None):
    """フォーク型の実機です。先端は、水で膨らむ透明な袋です。実物の形に合わせて直してください。"""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(s, s)
    rr(c, 60, -15, 760, 30, 15, P("9A6A35", sh=lin(0, -15, 0, 15, "E9BD78", "9A6A35", "3B2410"))); rr(c, 300, -30, 190, 60, 18, P("222", sh=lin(0, -30, 0, 30, "6E6D72", "232226", "0E0D10")) if False else P("232226", sh=lin(0, -30, 0, 30, "6E6D72", "232226", "0E0D10"))); oval(c, 360, -30, 20, 9, P(RED))
    for e in (-1, 0, 1): c.drawPath(skia.Path().moveTo(70, 0).cubicTo(40, e * 34, 20, e * 34, -56, e * 26), P("D8CFC0", stroke=9))
    rx, ry = 34 + 34 * swell, 17 + 40 * swell; oval(c, -52, 0, rx + 10, ry + 10, P("BFE3F2", 60, blur=12)); oval(c, -52, 0, rx, ry, P("BFE3F2", sh=rad(-60, -10, rx * 1.5, ("FFFFFF", 235), ("9FD0E4", 190), ("35708C", 220)))); oval(c, -52 - rx * .3, -ry * .5, rx * .28, ry * .16, P("FFFFFF", 230))
    if cover: rr(c, -52, -26, 120, 52, 20, P("FFFFFF", 46 * cover)); 
    if glint is not None: c.drawRect(skia.Rect.MakeXYWH(glint * 960 - 160, -60, 70, 120), P(CREAM, 150, blur=22, add=True))
    c.restore()

def profile(c, x, y, s, o=0., puff=0., tilt=0.):
    """右を向いた横顔です。後ろから光が当たり、線が光ります。"""
    c.save(); c.translate(x, y); c.scale(s, s); c.drawPath(spline([(-250, 300), (-420, 380), (-600, 560), (-640, 900), (330, 900), (250, 560), (60, 350), (30, 250)]), P("D8D2C7", sh=lin(-600, 0, 330, 0, "14100F", "4A443F", "B9B1A5"))); c.rotate(tilt)
    m = 26 * o; pts = [(-20, -330), (110, -300), (196, -200), (212, -90), (206, -30), (246, 50), (214, 76), (218, 100), (238, 122 - m * .4), (222, 138 - m * .3), (196, 146), (224, 156 + m), (214, 180 + m * 1.2), (222, 222 + m * 1.3), (186, 262 + m * 1.3), (110, 262 + m), (40, 236), (24, 330), (40, 420), (-200, 420), (-190, 240), (-262, 60), (-262, -150), (-170, -290)]
    f = spline(pts); c.drawPath(f, P(SKIN, sh=lin(-260, 0, 250, 0, "1A0D0B", "4A2A22", "C08B70", "F7D9BF"))); c.drawPath(spline([(-20, -350), (110, -318), (190, -220), (120, -190), (40, -150), (-20, -20), (-60, 120), (-150, 250), (-250, 180), (-290, 20), (-280, -170), (-180, -310)]), P("151011"))
    if o > .08: c.drawPath(spline([(236, 130), (150, 142), (222, 154 + m)]), P("23080A"))
    if puff: oval(c, 120, 150, 70, 60, P("F7D9BF", 90 * puff, blur=26))
    c.drawPath(spline([(-30, 0), (-60, 60), (-30, 90), (10, 50), (10, 0)]), P("8A5744")); rr(c, -280, -110, 420, 44, 18, P("2B2A2E")); c.drawPath(spline([(96, -170), (236, -176), (300, -140), (306, -50), (262, 6), (150, 20), (96, -10)]), P("D9D8D6", sh=lin(90, 0, 306, 0, "39383B", "B7B6B5", "FBFAF7"))); c.restore()

def grain(c, n, t, seed, fn):
    r = random.Random(seed)
    for i in range(n): fn(i, r, t)
def bowl(c, x, y, r, i, shadow=1.):
    oval(c, x - r * .35, y + r * .12, r * 1.05, r * 1.02, P("000000", 150 * shadow, blur=r * .16)); col = ("B3261A", "1C1719", "8E1D14")[i % 3]; oval(c, x, y, r, r, P(col, sh=rad(x + r * .4, y - r * .4, r * 1.6, ("E8553F", "4B4144", "C93A28")[i % 3], col, "120A0A"))); oval(c, x, y, r * .82, r * .82, P(("7A150D", "0E0B0C", "5E120B")[i % 3]))
    k = i * 7 % 5
    if k == 0: oval(c, x, y, r * .66, r * .66, P("F4EFE4", sh=rad(x + r * .2, y - r * .2, r * .8, "FFFFFF", "CFC6B6")))
    elif k == 1: c.drawPath(spline([(x - r * .6, y + r * .1), (x - r * .1, y - r * .24), (x + r * .45, y), (x + r * .68, y - r * .22), (x + r * .62, y + r * .24), (x + r * .42, y + r * .08), (x - r * .1, y + r * .26)]), P("D98B66"))
    elif k == 2: [oval(c, x + a * r * .3, y + b * r * .26, r * .25, r * .25, P("5B3018", sh=rad(x + a * r * .3 + 6, y + b * r * .26 - 8, r * .3, "A66437", "3A1C0D"))) for a, b in ((-1, .4), (1, .4), (0, -.7))]
    elif k == 3: oval(c, x, y, r * .6, r * .6, P("7D4A22")); [oval(c, x + a * r, y + b * r, r * .13, r * .13, P("F1E7D0")) for a, b in ((-.2, -.2), (.25, .05), (-.05, .3))]
    else: [oval(c, x + a * r, y + b * r, r * .23, r * .15, P("E7792F")) for a, b in ((-.25, -.1), (.2, -.22), (.05, .24))]
def table(c, k, warm=0):
    bg(c, 1500, 300, 1500, ("3A2418" if not warm else "6A3D1D"), "120B09"); r = 104; i = 0
    for yy in range(5):
        for xx in range(9): bowl(c, 60 + xx * 225 + (yy % 2) * 112 - 60, 90 + yy * 225, r, i); i += 1
def arm(c, x0, y0, x1, y1, w=62, sleeve="E9E3D8", hold=None):
    a = math.atan2(y1 - y0, x1 - x0); ux, uy = math.cos(a), math.sin(a); mx, my = x1 - ux * 190, y1 - uy * 190; c.drawLine(x0, y0, x1 - ux * 40, y1 - uy * 40, P("B57F66", stroke=w)); c.drawLine(x0, y0, mx - ux * 130, my - uy * 130, P(sleeve, stroke=w * 2.1))
    if hold: onigiri(c, x1 + ux * 14, y1 + uy * 14, 62, math.degrees(a) + 90)
    for d in (-.52, -.18, .16, .5): c.drawLine(x1 - ux * 40, y1 - uy * 40, x1 + math.cos(a + d) * 44, y1 + math.sin(a + d) * 44, P("D39C80", stroke=w * .36))
    oval(c, x1 - ux * 44, y1 - uy * 44, w * .62, w * .62, P("D39C80"))
def onigiri(c, x, y, r, rot=0, bite=0):
    c.save(); c.translate(x, y); c.rotate(rot); c.drawPath(spline([(0, -r), (r * .34, -r * .78), (r * .98, r * .48), (r * .78, r * .8), (-r * .78, r * .8), (-r * .98, r * .48), (-r * .34, -r * .78)]), P("F7F2E8", sh=rad(r * .3, -r * .4, r * 2, "FFFFFF", "CFC5B2"))); c.drawRect(skia.Rect.MakeXYWH(-r * .42, r * .10, r * .84, r * .74), P("17201A")); c.restore()
def person_back(c, x, y, s, turn=0, white=True, headset=True):
    c.save(); c.translate(x, y); c.scale(s, s); col = "D8D2C7" if white else "1B181A"; c.drawPath(spline([(-40, -150), (-120, -110), (-140, 60), (-120, 330), (120, 330), (140, 60), (120, -110), (40, -150)]), P(col, sh=lin(-140, 0, 140, 0, "1A1614", col))); oval(c, turn * 10, -215, 58, 72, P("151011"))
    if headset: c.drawRect(skia.Rect.MakeXYWH(-60 + turn * 10, -232, 120, 18), P("59585C")); rr(c, turn * 62 - 22, -246, 44, 46, 14, P("E4E3E0"))
    c.restore()
def diorama(c, x, y, w):
    c.drawPath(skia.Path().moveTo(x - w / 2, y).lineTo(x - w * .36, y - w * .2).lineTo(x + w * .36, y - w * .2).lineTo(x + w / 2, y).close(), P("5C7A3A", sh=lin(x - w / 2, 0, x + w / 2, 0, "4B6B33", "7C9A45", "4FB2D6"))); rr(c, x - w / 2, y, w, w * .09, 6, P("4B301B")); [c.drawRect(skia.Rect.MakeXYWH(x + a * w - 12, y + w * .09, 24, w * .3), P("2A1A10")) for a in (-.42, .40)]
    for i, (a, b, h) in enumerate(((-.26, .13, .16), (-.18, .15, .2), (-.08, .15, .13))): c.drawPath(skia.Path().moveTo(x + (a - .06) * w, y - b * w).lineTo(x + a * w, y - (b + h) * w).lineTo(x + (a + .06) * w, y - b * w).close(), P("46554A"))
    for a, b in ((-.1, .05), (0, .08), (-.2, .04)): c.drawPath(skia.Path().moveTo(x + a * w - 26, y - b * w).lineTo(x + a * w, y - b * w - 34).lineTo(x + a * w + 26, y - b * w).close(), P("A8402C")); c.drawRect(skia.Rect.MakeXYWH(x + a * w - 18, y - b * w, 36, 20), P("D9B98A"))
def cone(c, x, w, y1): c.drawPath(skia.Path().moveTo(x - 60, -40).lineTo(x + 60, -40).lineTo(x + w, y1).lineTo(x - w, y1).close(), P(CREAM, blur=26, sh=lin(0, 0, 0, y1, ("FFE9BE", 88), ("FFE9BE", 6))))

def draw(c, k, t, u, idx=0):
    """カット k を描きます。t は始まりからの秒、u は 0〜1 の進みです。"""
    if k == "L01": bg(c, 1350, 420, 1300, "2A1A17", BLACK); front(c, 960, 480, 1.45, sm((u - .30) / .65))
    elif k in ("L02", "L27"):
        w = k == "L27"; c.clear(C("8A5744")); c.drawPaint(P(SKIN, sh=lin(0, 0, W, 0, "1C0D0B", "7E4D3C", "D9A486" if not w else "F0B585"))); o = .02 + .62 * sm((u - .35) / .6) if not w else (.78 - .74 * sm((u - .45) / .12) + .10 * abs(math.sin(t * 7)) * (u > .6))
        oval(c, 960, 250, 150, 60, P("5A3026", 170, blur=40)); oval(c, 960, 940, 330, 60, P("5A3026", 120, blur=60)); lips(c, 960, 560, 1060, o)
        if w: 
            x = 2500 - 1180 * sm(u / .42) if u < .5 else 1320 + 260 * sm((u - .55) / .3); onigiri(c, x, 575, 330, -90)
    elif k == "L03":
        bg(c, 1500, 100, 1400, "2A201A", BLACK)
        def g(i, r, t): x, v, y0 = r.gauss(960, 150), r.uniform(330, 760), r.uniform(-1500, 200); y = (y0 + v * t * 1.3) ; y = y % 1900 - 300; L = r.uniform(12, 24); c.save(); c.translate(x + (y - 500) * (x - 960) * .0006, y); c.rotate(r.uniform(0, 180) + t * r.uniform(-120, 120)); a = 255 if y < 860 else 120; oval(c, 0, 0, L, L * .42, P("FFF9EC", a, blur=0 if abs(L - 18) < 4 else 2.4, sh=lin(-L, -L, L, L, "FFFFFF", "9C8D77"))); c.restore()
        grain(c, 620, t, 3, g); c.drawPath(skia.Path().moveTo(560, 900).lineTo(1360, 900).lineTo(1310, 1100).lineTo(610, 1100).close(), P("A5763F", sh=lin(560, 0, 1360, 0, "3B2410", "D9A661"))); oval(c, 960, 905, 370, 60 + 30 * u, P("F4ECDC", sh=lin(600, 0, 1300, 0, "7C6E5C", "FFFFFF")))
    elif k == "L04":
        bg(c, 1400, 200, 1400, "16262E", BLACK); c.drawRect(skia.Rect.MakeXYWH(0, 800, W, 280), P("0F1519", sh=lin(0, 800, 0, 1080, "24343C", "080A0C"))); y = -200 + 960 * clamp(u / .28) ** 2; hit = max(0, u - .28) * 2.48; y -= 90 * math.exp(-hit * 4) * abs(math.sin(hit * 9)) if hit else 0; x = 960; c.save(); c.translate(x, y); c.rotate(-38 * (1 - clamp(u / .28)) + 3 * math.sin(hit * 20) * math.exp(-hit * 5))
        c.drawPath(spline([(-360, 0), (-230, -74), (0, -100), (210, -46), (300, -10), (400, -84), (382, 0), (402, 84), (300, 14), (200, 52), (0, 86), (-230, 58)]), P("B9C7CC", sh=lin(0, -100, 0, 90, "2B4A5E", "7FA0AE", "F2F6F4"))); oval(c, -262, -16, 17, 17, P("F5E9C8")); oval(c, -262, -16, 9, 9, P("0A0A0A")); c.drawPath(skia.Path().moveTo(-200, -56).quadTo(-168, 0, -202, 48), P("35525F", stroke=6)); c.restore()
        if hit > 0:
            r = random.Random(5)
            for i in range(110): a = r.uniform(-2.9, -.24); v = r.uniform(280, 1150); px, py = x + math.cos(a) * (v * hit + 220 * math.copysign(1, math.cos(a))), 830 + math.sin(a) * v * hit + 1300 * hit * hit; oval(c, px, py, r.uniform(3, 10), r.uniform(3, 12), P("DFF1F7", 230)) if py < 860 else None
    elif k == "L05":
        c.clear(C("E8C48A")); c.drawPaint(P(CREAM, sh=rad(960, 560, 1150, "FFE3A8", "D99C4A", "4A2810"))); q = sm(u / .35); dy = 8 * math.sin(t * 5); m = 16 * (math.sin(t * 9) > 0)
        # 牛の頭の影です。手首から先で作ります
        c.save(); c.translate(960 + 380 * (1 - q), 560 + dy); b = P("2A140A", 235, blur=5); c.drawPath(spline([(560, 620), (300, 330), (170, 110), (150, -110), (40, -190), (-150, -170), (-330, -40), (-420, 40), (-400, 96), (-250, 110), (-100, 150), (0, 300), (120, 560)]), b); c.drawPath(spline([(-410, 104 + m), (-240, 128 + m), (-110, 168 + m), (-210, 204 + m), (-370, 172 + m)]), b)
        for a, d in ((-26, 0), (14, 90)): c.save(); c.translate(20 + d, -170); c.rotate(a); rr(c, -26, -220, 52, 260, 26, b); c.restore()
        c.save(); c.translate(140, -90); c.rotate(62); rr(c, -26, -170, 52, 200, 26, b); c.restore(); oval(c, -120, -60, 24, 18, P("FFE3A8")); c.restore()
        for x in range(0, W + 1, 240): c.drawRect(skia.Rect.MakeXYWH(x - 9, 0, 18, H), P("3A2010"))
        for y in range(40, H + 1, 250): c.drawRect(skia.Rect.MakeXYWH(0, y - 9, W, 18), P("3A2010"))
    elif k == "L06":
        table(c, 0); q = sm(u / .5); c.save(); x, y = 953, 540; dx = 620 * (1 - q) if u < .6 else 700 * sm((u - .6) / .3); c.drawCircle(x, y, 116, P("1A100D")); bx = x + 620 * (1 - q); by = y + 420 * (1 - q); bowl(c, bx, by, 104, 5); arm(c, 2100 + dx, 1250 + dx * .6, x + dx + 104, y + dx * .68 + 70); c.restore()
    elif k == "L07":
        bg(c, 1500, 300, 1500, "3A2418", "0F0909"); c.drawRect(skia.Rect.MakeXYWH(0, 760, W, 320), P("5E1610", sh=lin(0, 760, W, 1080, "2A0A07", "9C2B1D"))); q = sm(u / .34); y = 700 - 240 * (1 - q); rr(c, 520, 712, 150, 60, 22, P("E8E2D4", sh=lin(520, 0, 670, 0, "7C766B", "FFFFFF")))
        for d in (0, 30): c.save(); c.translate(430, y + d * .55); c.rotate(-1.5 - 9 * (1 - q)); c.drawPath(skia.Path().moveTo(0, 0).lineTo(1080, -13).lineTo(1080, 13).lineTo(0, 7).close(), P("2A1412", sh=lin(0, -12, 0, 14, "E06A4E", "8E1D14", "2A0806"))); c.restore()
        a = 700 * sm((u - .5) / .4); arm(c, 2060 + a, 160 - a * .4, 1330 + a, y - 20 - a * .5, 78, "1B181A")
    elif k == "L08":
        off = u > .42; bg(c, 960, 430, 1000, "4A2410" if not off else "0E0A0A", BLACK); rr(c, 900, 560, 120, 700, 10, P("E9DFC9", sh=lin(900, 0, 1020, 0, "6A5A44" if not off else "1E1A17", "FFF1D2" if not off else "3A332C"))); c.drawLine(960, 560, 960, 515, P("1A0F0A", stroke=7))
        if not off: k2 = sm((u - .30) / .12); sx = 170 * k2 + 7 * math.sin(t * 13); c.drawPath(spline([(960, 530), (925 + sx * .3, 460), (960 + sx, 330 + 120 * k2), (995 + sx * .4, 460)]), P("FFB43A", sh=rad(960, 480, 170, "FFFFFF", "FFD36B", "E8601C"))); oval(c, 960 + sx * .5, 440, 260, 260, P("FF9A3C", 60, blur=90, add=True))
        else:
            v = (u - .42) * 4 * .83 * 2
            for i in range(26): z = i / 26 * min(1, v) * 470; oval(c, 960 + math.sin(z * .017 + t * 1.6) * z * .22, 505 - z, 9 + z * .05, 16 + z * .03, P("CFC8C0", 70 * (1 - z / 520), blur=9))
            oval(c, 960, 516, 5, 5, P("FF5A2A", 255 * clamp(1 - v)))
    elif k in ("L09", "L10"):
        bg(c, 1500, 100, 1700, "C9C1B4", "57504A", "171314"); [c.drawPath(spline([(-100, 260 + i * 210), (500, 200 + i * 230), (1100, 300 + i * 200), (2050, 210 + i * 220)], False), P("8A8279", 90, stroke=34, blur=22)) for i in range(5)]
        if k == "L09": c.save(); c.translate(-40 * u, 0); oval(c, 1000, 640, 720, 46, P("000000", 150, blur=30)); fork(c, 420, 590, -4, 1.45, 0, 0, u * 1.2); c.restore()
        else: q = sm(u / .55); fork(c, 760, 560, 0, 1.75, 0, 0); xx = 430 + 190 * q - 90; rr(c, xx, 500, 250, 120, 56, P("FFFFFF", 105)); rr(c, xx, 500, 250, 120, 56, P("FFFFFF", 220, stroke=4)); arm(c, 60, -200, xx + 60, 470, 92, "E9E3D8"); arm(c, 40, 1300, xx + 60, 650, 92, "E9E3D8"); [oval(c, xx + 40 + i * 24, yy, 26, 40, P("F5F3EF")) for i in range(3) for yy in (476, 646)]; arm(c, 1750, 1300, 1450, 640, 92, "E9E3D8")
    elif k == "L11":
        bg(c, 1350, 420, 1300, "2A1A17", BLACK); q = sm(u / .6); front(c, 960, 480, 1.45, 0, 0, False, 0, eyes=1); y = -430 * (1 - q); c.save(); c.translate(960, 480 + y); c.scale(1.45, 1.45); rr(c, -202, -92, 404, 46, 18, P("2B2A2E")); rr(c, -176, -118, 352, 178, 66, P("D9D8D6", sh=lin(-176, -60, 176, 40, "2B2A2D", "8D8C8E", "F0EFEC"))); [rr(c, i * 92 - 22, -72, 44, 86, 22, P("1A1A1D")) for i in (-1, 0, 1)]; c.restore(); z = 400 + y; arm(c, 60, z + 500, 690, z + 20, 74, "1B181A"); arm(c, 1860, z + 500, 1230, z + 20, 74, "2B2729")
    elif k in ("L12", "L17"):
        bg(c, 300, 300, 1500, "2B1C18", BLACK); q = sm(u / .72) if k == "L12" else 1 - clamp((u - .12) / .3) ** 1.6; o = (1 - sm((u - .74) / .14)) * sm(u / .4) if k == "L12" else sm((u - .1) / .2); profile(c, 720, 470, 1.35, o); x = 720 + 1.35 * 226 + 820 * (1 - q) + 40; fork(c, x, 668 + 18 * o - 60 * (1 - q), -7 * q, 1.15, .0 if k == "L12" else .5); 
        if k == "L17" and u > .3: [c.drawLine(1100 + i * 60, 560 + (i * 53 % 230), 1600 + i * 70, 540 + (i * 53 % 230), P(CREAM, 80, stroke=4)) for i in range(7)]
        c.drawPath(spline([(1180, 720), (1130, 716), (1080, 700)], False), P(CREAM, 0))
    elif k == "L13": bg(c, 1200, 420, 1300, "17303A", BLACK); s = .10 + .9 * sm((u - .15) / .7) + .03 * math.sin(t * 9); oval(c, 760, 540, 420 * (.5 + s * .7), 330 * (.4 + s * .7), P("6EC3E4", 70, blur=90, add=True)); fork(c, 980, 540, 0, 4.6, s, .5)
    elif k == "L14":
        bg(c, 1400, 200, 1500, "2C2B30", BLACK); rr(c, 250, 380, 900, 220, 26, P("DDEBF0", 60)); rr(c, 250, 380, 900, 220, 26, P("DDEBF0", 200, stroke=6)); x = 1000 - 420 * sm(u); c.drawRect(skia.Rect.MakeXYWH(262, 392, x - 262, 196), P("8FCDE4", 170)); rr(c, x, 388, 50, 204, 10, P("1C1B1E")); c.drawRect(skia.Rect.MakeXYWH(x + 50, 450, 900, 80), P("C9C6C0", sh=lin(0, 450, 0, 530, "F0EEEA", "6A6864"))); [c.drawLine(300 + i * 80, 380, 300 + i * 80, 420, P("DDEBF0", 200, stroke=4)) for i in range(10)]; [c.drawRect(skia.Rect.MakeXYWH(x + 90 + i * 46, 530, 24, 26), P("8F8C87")) for i in range(18)]
        c.save(); c.translate(1420, 760); c.rotate(-u * 160 + 4); [(c.save(), c.rotate(i * 18), c.drawRect(skia.Rect.MakeXYWH(-14, -222, 28, 50), P("B98A3A")), c.restore()) for i in range(20)]; oval(c, 0, 0, 185, 185, P("B98A3A", sh=rad(60, -60, 300, "F2CE82", "8A6222"))); oval(c, 0, 0, 46, 46, P("1C1B1E")); c.restore()
    elif k == "L15": bg(c, 1350, 420, 1300, "2A1A17", BLACK); a = math.sin(t * 2.1); front(c, 960 + 10 * a, 400, 1.95, .05, -.35 * abs(math.sin(t * 2.7)), True, 1, 9 * sm(u * 2) * (1 if math.sin(t * 1.5) > -.4 else -1), .5 + .5 * math.sin(t * 4.3)); fork(c, 1000 + 10 * a, 800, 62, 1.0, 0, 0)
    elif k == "L16": bg(c, 1500, 100, 1700, "6D645B", "1B1616"); q = sm((u - .35) / .15); fork(c, -420, 650, 0, 3.2, 0, 0); oval(c, 732, 560 + 14 * q, 90, 34, P(RED, sh=lin(640, 0, 820, 0, "8E1D14", "FF6A4E"))); c.save(); c.translate(790, 520 + 34 * q - 46 * (1 - q)); c.rotate(-24); rr(c, -70, -92, 640, 176, 88, P("D39C80", sh=lin(0, -92, 0, 84, "F5D3B8", "C08B70", "5A3026"))); rr(c, -52, -62, 130, 96, 46, P("F7DCCB")); c.restore()
    elif k == "L18":
        bg(c, 960, 100, 1300, "3A2E22", BLACK); cone(c, 1100, 760, 900); diorama(c, 1180, 800, 980); person_back(c, 600, 640, 1.9, .2 + .8 * sm((u - .2) / .5)); fork(c, 850, 700, 150, .42, 0, 0)
    elif k == "L19":
        bg(c, 960, 540, 900, "5A4632", "100C0B"); c.save(); c.translate(960, 540); rr(c, -250, -250, 500, 500, 10, P("5C7A3A")); c.drawRect(skia.Rect.MakeLTRB(0, 0, 250, 250), P("4FB2D6")); c.drawRect(skia.Rect.MakeLTRB(-250, -250, 0, 0), P("46554A")); c.drawRect(skia.Rect.MakeLTRB(-250, 0, 0, 250), P("B98A5A")); a0 = -2.4; c.drawCircle(0, 0, 400, P(CREAM, 60, stroke=4))
        for i in range(12): a = a0 + i * .16; oval(c, math.cos(a) * (400 + 22 * (-1) ** i), math.sin(a) * (400 + 22 * (-1) ** i), 14, 14, P(CREAM, 170 * (i / 12 < u + .1)))
        a = a0 + 2.0 * u; c.translate(math.cos(a) * 400, math.sin(a) * 400); c.rotate(math.degrees(a) + 180); oval(c, 0, 0, 48, 104, P("E9E3D8")); oval(c, 6, 0, 46, 46, P("151011")); rr(c, 30, -36, 34, 72, 12, P("E4E3E0")); c.drawLine(40, 90, 130, 40, P("D9A661", stroke=9)); c.restore()
    elif k == "L20": bg(c, 960, 200, 1300, "33281E", BLACK); cone(c, 960, 620, 860); oval(c, 960, 900, 760, 70, P("FFE9BE", 34, blur=30)); person_back(c, 700, 560, 1.0, .6); diorama(c, 1010, 740, 620); person_back(c, 330, 660, .85, 0, False, False); person_back(c, 1620, 660, .85, 0, False, False); [c.drawRect(skia.Rect.MakeXYWH(700 + i * 150, 60, 90, 250), P("E9E3D8", 150)) for i in range(4)]; [c.drawRect(skia.Rect.MakeXYWH(700 + i * 150, 60, 90, 250), P(RED, 170, stroke=7)) for i in range(4)]
    elif k == "L21":
        bg(c, 500, 300, 1500, "1E3A52", BLACK)
        for i, (x, y, s) in enumerate(((420, 520, 1.0), (960, 470, 1.12), (1500, 540, 1.0))): front(c, x, y + 12 * math.sin(t * 16 + i * 2), s, .30 + .2 * math.sin(t * 13 + i), 1, False, i + 1, 5 * math.sin(t * 5 + i * 2), eyes=1, robe="6E7F93")
    elif k == "L22": bg(c, 1350, 420, 1300, "2A1A17", BLACK); q = sm((u - .1) / .25); front(c, 960, 470 + 16 * math.sin(t * 19) * q, 1.55, .5 * q, q, True, 3, 7 * math.sin(t * 7) * q); arm(c, 1700, 1250, 1180 + 60 * (1 - q), 880 + 200 * (1 - q), 86)
    elif k == "L23": bg(c, 1350, 420, 1300, "2A1A17", BLACK); q = sm(u / .7); front(c, 960, 480, 1.45, .55 * (1 - sm((u - .6) / .25)) + .04, 0, True, (idx + 1) % 4); fork(c, 975, 735 + 420 * (1 - q), 78, 1.0, 0, 0)
    elif k == "L24": i = min(2, int(u * 3)); bg(c, 1350, 420, 1500, "6A4A38", "1A1110"); front(c, 960, 470, 1.8, .04 + .28 * sm((u * 3 - i) * 1.6 - .5), .9 * sm((u * 3 - i) * 1.6 - .4), False, (i + 1) % 4, 0, mark=True, eyes=(u * 3 - i) > .62)
    elif k == "L25":
        table(c, 0, 1); [onigiri(c, x, y, 78, a) for x, y, a in ((840, 470, -10), (1060, 470, 14), (840, 640, 20), (1060, 640, -16), (950, 555, 0))]
        for i, (x0, y0, x1, y1) in enumerate(((-200, 200, 800, 470), (2100, 150, 1110, 470), (300, 1300, 830, 670), (1650, 1300, 1080, 670), (960, -260, 950, 500))): q = sm((u - .08 * i) / .3); z = sm((u - .08 * i - .4) / .35); d = 1 - q + z; arm(c, x0 - (x1 - x0) * z * .4 * 0 + (x0 - x1) * d * .5, y0 + (y0 - y1) * d * .5, x1 + (x0 - x1) * d * .62, y1 + (y0 - y1) * d * .62, 72, ("E9E3D8", "1B181A", "8E2B20", "4F6A7F", "C9A35C")[i], hold=z > .02)
    elif k == "L26":
        bg(c, 960, 100, 1500, "B07A48", "2A1810")
        for i in range(6): front(c, 210 + i * 300, 520 + 8 * math.sin(t * 5 + i * 1.7), .74, .22 * abs(math.sin(t * 6.4 + i * 1.3)), .6, False, i, 3 * math.sin(t * 2 + i), .5 * abs(math.sin(t * 3 + i)), eyes=(int(t * 1.2 + i) % 3 != 0), robe=("E9E3D8", "5C5A60", "B8584A", "6E8FA6", "D7B26A", "E9E3D8")[i])
        c.drawRect(skia.Rect.MakeXYWH(0, 850, W, 230), P("7E1C12", sh=lin(0, 850, 0, 1080, "C23A28", "4A0E08"))); [onigiri(c, 210 + i * 300, 800 + 6 * math.sin(t * 5 + i), 56, 0) for i in range(6)]; [oval(c, 60 + i * 200, 930, 74, 24, P(("1C1719", "E9E3D8")[i % 2])) for i in range(10)]
    elif k == "L28": bg(c, 1350, 420, 1300, "2A1A17", BLACK); q = sm((u - .55) / .2); o = .12 + .1 * abs(math.sin(t * 11)) * (u < .55) + .32 * q; front(c, 960, 480 + 10 * math.sin(t * 17) * q, 1.45, o, q, True, 0, 4 * math.sin(t * 3)); fork(c, 975, 745, 74 + 5 * math.sin(t * 11), 1.0, 0, 0)

def render(k, t, u, idx=0):
    s = skia.Surface(W, H); c = s.getCanvas(); z = 1 + .035 * u; c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2); draw(c, k, t, u, idx)
    return s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3].astype(np.float32) / 255
