"""Ad A: 2D motion graphic, drawn frame by frame with PIL and piped to ffmpeg. Free, no credits.
Run from the Agent folder: python jobs/supplend/2026-12-09-website-motion/build/motion.py [--still t1,t2,...]
"""
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

JOB = Path(__file__).resolve().parent.parent
W, H, FPS, TOTAL = 1080, 1920, 30, 15.0
BG, INK, TEAL, TEAL2, GOLD, WHITE = (242, 241, 237), (31, 42, 46), (30, 77, 92), (52, 116, 132), (201, 169, 110), (255, 255, 255)
SKIN, SKIN2, NAIL, NAILY = (232, 196, 170), (214, 170, 142), (240, 232, 214), (226, 208, 150)
F = "C:/Windows/Fonts/"
BIG = lambda s: ImageFont.truetype(F + "ariblk.ttf", s)
MID = lambda s: ImageFont.truetype(F + "seguisb.ttf", s)
SCENES = [0, 3.0, 5.0, 7.5, 9.0, 11.3, 13.0, 15.0]  # no wordmark before 3 s  # 15 s, every scene 3 s or shorter

clamp = lambda x: max(0.0, min(1.0, x))
out3 = lambda x: 1 - (1 - clamp(x)) ** 3
inout = lambda x: (lambda x: 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2)(clamp(x))
def back(x, s=1.6):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2
mix = lambda a, b, k: tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def text_block(img, lines, font, y, t0, t, color=INK, gap=1.18, stagger=.12, maxw=860):
    """Lines rise 40 px and fade in, one after another. Shrinks a line that is too wide."""
    for i, s in enumerate(lines):
        k = out3((t - t0 - i * stagger) / .45)
        if k <= 0:
            y += int(font.size * gap)
            continue
        f = font
        while ImageDraw.Draw(img).textlength(s, font=f) > maxw:
            f = f.font_variant(size=f.size - 2)
        tw = ImageDraw.Draw(img).textlength(s, font=f)
        L = layer()
        ImageDraw.Draw(L).text(((W - tw) / 2, y + 40 * (1 - k)), s, font=f, fill=color + (int(255 * k),))
        img.alpha_composite(L)
        y += int(font.size * gap)
    return y


def fade_out(img, base, t, t_end, d=.3):
    """The whole scene fades back to the background in its last d seconds."""
    k = clamp((t_end - t) / d)
    return Image.blend(base, img, k) if k < 1 else img


def background(t):
    img = Image.new("RGBA", (W, H), BG + (255,))
    L = layer()
    d = ImageDraw.Draw(L)
    for i, (cx, cy, r, c) in enumerate([(160, 300, 260, TEAL2), (930, 1500, 340, GOLD), (900, 420, 140, GOLD)]):
        dx, dy = 30 * math.sin(t * .4 + i * 2), 30 * math.cos(t * .3 + i)
        d.ellipse((cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r), fill=c + (28,))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(40)))
    return img


def toe(img, cx, cy, s, t, glow=0.0, shine=0.0):
    """A big toe seen from above with its broad nail, two smaller toes beside it. glow: teal line at the nail base. shine: thin layer wiped on."""
    L = layer()
    d = ImageDraw.Draw(L)
    for dx, dy, w, h in [(330, 70, 170, 330), (215, 30, 200, 380)]:  # neighbour toes, behind
        x = cx + dx * s
        d.rounded_rectangle((x - w * s / 2, cy - 230 * s + dy * s, x + w * s / 2, cy - 230 * s + (dy + h) * s), radius=w * s / 2, fill=SKIN2)
        d.rounded_rectangle((x - w * s / 2 + 8 * s, cy - 222 * s + dy * s, x + w * s / 2 - 8 * s, cy - 236 * s + (dy + h) * s), radius=w * s / 2, fill=SKIN)
        d.rounded_rectangle((x - w * s * .3, cy - 205 * s + dy * s, x + w * s * .3, cy - 205 * s + dy * s + w * s * .62), radius=w * s * .25, fill=NAIL)
    tw = 380 * s
    d.rounded_rectangle((cx - tw / 2, cy - 230 * s, cx + tw / 2, cy + 260 * s), radius=tw / 2.1, fill=SKIN, outline=SKIN2, width=int(6 * s))
    nw, nh = 280 * s, 235 * s
    top = cy - 200 * s
    box = (cx - nw / 2, top, cx + nw / 2, top + nh)
    d.rounded_rectangle(box, radius=nw / 2.6, fill=NAIL, outline=SKIN2, width=int(4 * s))
    for (ox, oy, r) in [(-.18, .25, .17), (.2, .45, .13), (-.05, .62, .11)]:  # dull patches, calm not shocking
        x, y = cx + ox * nw, top + oy * nh
        d.ellipse((x - r * nw, y - r * nh * .6, x + r * nw, y + r * nh * .6), fill=NAILY + (170,))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(1)))
    base = top + nh  # the nail's root edge, at the cuticle
    if glow > 0:
        G = layer()
        g = ImageDraw.Draw(G)
        g.arc((cx - nw / 2, base - 60 * s, cx + nw / 2, base + 50 * s), 20, 160, fill=TEAL + (int(255 * glow),), width=int(16 * s))
        img.alpha_composite(G.filter(ImageFilter.GaussianBlur(6 * s)))
        img.alpha_composite(G)
    if shine > .03:  # a thinner wipe is too small to draw
        S = layer()
        sd = ImageDraw.Draw(S)
        y = base - nh * shine  # wiped from the cuticle up
        sd.rounded_rectangle((box[0] + 8 * s, y, box[2] - 8 * s, base - 4 * s), radius=nw / 3, fill=WHITE + (110,))
        sd.line((box[0] + 40 * s, y + 30 * s, box[0] + 40 * s, base - 40 * s), fill=WHITE + (200,), width=int(10 * s))
        img.alpha_composite(S)
    return base


def pen_image(s=1.0, flip=False):
    """The pen, upright, brush up: white body, teal twist end, label."""
    w, h = int(150 * s), int(980 * s)
    P = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(P)
    o = 20
    d.rounded_rectangle((o + w * .3, o, o + w * .7, o + 90 * s), radius=int(20 * s), fill=(236, 230, 214))  # brush
    d.rounded_rectangle((o + w * .18, o + 70 * s, o + w * .82, o + 160 * s), radius=int(18 * s), fill=(210, 214, 214))  # neck
    d.rounded_rectangle((o, o + 150 * s, o + w, o + h - 170 * s), radius=int(55 * s), fill=WHITE, outline=(214, 214, 210), width=3)
    d.rounded_rectangle((o + 6, o + 150 * s, o + w * .32, o + h - 180 * s), radius=int(40 * s), fill=(246, 246, 243))  # highlight
    d.rounded_rectangle((o, o + h - 200 * s, o + w, o + h), radius=int(55 * s), fill=TEAL)  # twist end
    for k in range(6):
        y = o + h - 170 * s + k * 22 * s
        d.line((o + 14 * s, y, o + w - 14 * s, y), fill=TEAL2, width=int(5 * s))
    lab = Image.new("RGBA", (int(420 * s), int(96 * s)), (0, 0, 0, 0))
    ImageDraw.Draw(lab).text((0, 0), "Supplend", font=BIG(int(70 * s)), fill=TEAL)
    lab = lab.rotate(-90 if flip else 90, expand=True)
    P.alpha_composite(lab, (int(o + w / 2 - lab.width / 2 + 8 * s), int(o + 270 * s)))
    return P


PEN, PEN_DOWN = pen_image(), pen_image(flip=True)


def put_pen(img, cx, cy, angle, scale=1.0, alpha=1.0, pen=None):
    pen = pen or PEN
    p = pen if scale == 1 else pen.resize((int(pen.width * scale), int(pen.height * scale)), Image.LANCZOS)
    p = p.rotate(angle, expand=True, resample=Image.BICUBIC)
    pad = 60  # room for the blur, so the shadow fades out instead of ending in a hard box
    sh = Image.new("RGBA", (p.width + 2 * pad, p.height + 2 * pad), (0, 0, 0, 0))
    m = Image.new("L", sh.size, 0)
    m.paste(p.getchannel("A").point(lambda a: int(a * .25 * alpha)), (pad, pad))
    sh.putalpha(m)
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)), (int(cx - p.width / 2 + 18 - pad), int(cy - p.height / 2 + 26 - pad)))
    if alpha < 1:
        p.putalpha(p.getchannel("A").point(lambda a: int(a * alpha)))
    img.alpha_composite(p, (int(cx - p.width / 2), int(cy - p.height / 2)))


def icon(img, kind, cx, cy, r, k):
    """Round icon that pops in with an overshoot."""
    if k <= 0:
        return
    rr = r * back(k)
    L = layer()
    d = ImageDraw.Draw(L)
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=WHITE, outline=(222, 220, 212), width=4)
    q = rr / r
    if kind == "leaf":  # tea tree
        d.ellipse((cx - 30 * q, cy - 70 * q, cx + 30 * q, cy + 50 * q), fill=(82, 140, 92))
        d.line((cx, cy - 55 * q, cx, cy + 75 * q), fill=(52, 96, 60), width=int(6 * q))
        d.ellipse((cx - 85 * q, cy - 30 * q, cx - 25 * q, cy + 50 * q), fill=(110, 168, 112))
        d.ellipse((cx + 25 * q, cy - 30 * q, cx + 85 * q, cy + 50 * q), fill=(110, 168, 112))
    elif kind == "citrus":  # vitamin C
        d.ellipse((cx - 70 * q, cy - 70 * q, cx + 70 * q, cy + 70 * q), fill=(240, 170, 60))
        d.ellipse((cx - 56 * q, cy - 56 * q, cx + 56 * q, cy + 56 * q), fill=(252, 214, 120))
        for a in range(0, 360, 45):
            d.line((cx, cy, cx + 56 * q * math.cos(math.radians(a)), cy + 56 * q * math.sin(math.radians(a))), fill=(240, 170, 60), width=int(5 * q))
    elif kind == "aloe":
        for dx, h, tilt in [(-38, 120, -18), (0, 150, 0), (38, 120, 18)]:
            pts = [(cx + dx * q - 16 * q, cy + 70 * q), (cx + dx * q + tilt * q, cy + (70 - h) * q), (cx + dx * q + 16 * q, cy + 70 * q)]
            d.polygon(pts, fill=(96, 158, 120))
    elif kind == "sun":
        d.ellipse((cx - 40 * q, cy - 40 * q, cx + 40 * q, cy + 40 * q), fill=GOLD)
        for a in range(0, 360, 45):
            u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
            d.line((cx + 55 * q * u, cy + 55 * q * v, cx + 80 * q * u, cy + 80 * q * v), fill=GOLD, width=int(9 * q))
    elif kind == "moon":
        d.ellipse((cx - 60 * q, cy - 60 * q, cx + 60 * q, cy + 60 * q), fill=TEAL)
        d.ellipse((cx - 30 * q, cy - 80 * q, cx + 80 * q, cy + 30 * q), fill=WHITE)
    img.alpha_composite(L)


def s1(t):  # 0-3 HOOK: nail on frame one, headline
    img = background(t)
    toe(img, 470, 640 - 20 * out3(t / 3), 1.0 - .04 * out3(t / 3), t, glow=clamp((t - .9) / .4) * (.65 + .35 * math.sin((t - 1) * 5)))
    text_block(img, ["Kalknagels aanpakken", "bij de wortel."], BIG(84), 990, -.35, t)  # readable on frame 1
    return img


def s2(t):  # 3-5.5 PRODUCT
    img = background(t + SCENES[1])
    k = out3(t / .9)
    put_pen(img, 540 + 500 * (1 - k), 700, -28 + 60 * (1 - k) + 3 * math.sin(t * 2) * k, .7)  # whole pen stays in y 300-1230
    text_block(img, ["De Supplend"], MID(64), 1060, .35, t, color=TEAL)
    text_block(img, ["Nagelverzorgingspen"], BIG(84), 1125, .5, t, maxw=900)
    return img


def s3(t):  # 5.5-8.5 DEMO: click, twist, thin layer
    img = background(t + SCENES[2])
    shine = inout((t - 1.0) / 1.1)
    base = toe(img, 400, 920, .78, t, shine=shine)
    click = clamp((t - .15) / .25)
    land = out3((t - .7) / .35)  # brush lands on the cuticle, then follows the thin layer up the nail
    tip = (400 + 90 * (1 - land), base - 12 - 150 * (1 - land) - 150 * shine)  # keeps the twist arrow on screen
    pen_cx, pen_cy = tip[0] + 222, tip[1] - 128  # angle 120: brush points down-left onto the nail
    put_pen(img, pen_cx, pen_cy, 120, .5, pen=PEN_DOWN)
    ex, ey = pen_cx + 205, pen_cy - 118  # the twist end
    if .15 < t < .85:  # click ring
        L = layer()
        r = 30 + 90 * out3((t - .15) / .6)
        a = int(200 * (1 - clamp((t - .15) / .7)))
        ImageDraw.Draw(L).ellipse((ex - r, ey - r, ex + r, ey + r), outline=TEAL + (a,), width=8)
        img.alpha_composite(L)
    tw = clamp((t - .35) / .45)  # twist: a turning arrow around the twist end
    if 0 < tw and t < 1.1:
        L = layer()
        d = ImageDraw.Draw(L)
        a = int(255 * clamp((1.1 - t) / .25))
        sweep = 40 + 230 * out3(tw)
        d.arc((ex - 75, ey - 75, ex + 75, ey + 75), -90, -90 + sweep, fill=GOLD + (a,), width=10)
        e = math.radians(-90 + sweep)
        hx, hy = ex + 75 * math.cos(e), ey + 75 * math.sin(e)
        u, v = -math.sin(e), math.cos(e)  # direction of travel
        d.polygon([(hx + 22 * u, hy + 22 * v), (hx - 16 * math.cos(e) - 8 * u, hy - 16 * math.sin(e) - 8 * v), (hx + 16 * math.cos(e) - 8 * u, hy + 16 * math.sin(e) - 8 * v)], fill=GOLD + (a,))
        img.alpha_composite(L)
    text_block(img, ["Een dun laagje", "tot aan de nagelriem,"], BIG(76), 330, .1, t)
    return img


def s4(t):  # 8.5-11 DEMO: twice a day
    img = background(t + SCENES[3])
    icon(img, "sun", 370, 700, 150, t / .4)
    icon(img, "moon", 710, 700, 150, (t - .15) / .4)
    text_block(img, ["twee keer per dag."], BIG(84), 1000, .15, t)
    return img


def s5(t):  # 11-14 PROOF: ingredients, vegan
    img = background(t + SCENES[4])
    y = text_block(img, ["Met tea tree olie,", "vitamine C en aloë vera."], BIG(72), 340, .1, t)
    for i, kind in enumerate(["leaf", "citrus", "aloe"]):
        icon(img, kind, 230 + i * 310, 760, 120, (t - .6 - i * .18) / .5)
    k = back((t - 1.4) / .5)
    if k > 0:
        L = layer()
        d = ImageDraw.Draw(L)
        w, h = 300 * k, 104 * k
        d.rounded_rectangle((540 - w / 2, 1020 - h / 2, 540 + w / 2, 1020 + h / 2), radius=h / 2, fill=TEAL)
        if k > .6:
            f = MID(int(60 * min(k, 1)))
            tw = d.textlength("Vegan", font=f)
            d.text((540 - tw / 2, 1020 - f.size * .68), "Vegan", font=f, fill=WHITE)
        img.alpha_composite(L)
    return img


def s6(t):  # 14-17 PROOF: guarantee
    img = background(t + SCENES[5])
    L = layer()
    d = ImageDraw.Draw(L)
    cx, cy, r = 540, 690, 260
    pts = [(cx, cy - r), (cx + r * .85, cy - r * .62), (cx + r * .78, cy + r * .25), (cx, cy + r), (cx - r * .78, cy + r * .25), (cx - r * .85, cy - r * .62)]
    k = inout(t / .6)
    n = len(pts)
    edge = k * n  # the outline draws itself
    for i in range(int(edge) + 1):
        a, b = pts[i % n], pts[(i + 1) % n]
        f = min(1, edge - i)
        if f > 0:
            d.line((a, (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)), fill=TEAL + (255,), width=18)
    if t > .4:
        d.polygon(pts, fill=TEAL + (int(40 * clamp((t - .4) / .4)),))
    img.alpha_composite(L)
    num = "365" if t > .3 else ""  # no count-up: every frame shows only the real number
    if num:
        f = BIG(150)
        tw = ImageDraw.Draw(img).textlength(num, font=f)
        ImageDraw.Draw(img).text((cx - tw / 2, cy - 110), num, font=f, fill=TEAL)
    text_block(img, ["dagen geld terug"], BIG(84), 1060, .45, t)
    return img


def s7(t):  # 17-20 CTA end card
    img = background(t + SCENES[6])
    L = layer()
    r = 1300 * out3(t / .35)
    ImageDraw.Draw(L).ellipse((540 - r, 960 - r, 540 + r, 960 + r), fill=TEAL + (255,))
    img.alpha_composite(L)
    put_pen(img, 540, 560 + 40 * (1 - out3((t - .1) / .5)), -12, .5, alpha=clamp((t - .1) / .3))
    text_block(img, ["Supplend"], BIG(130), 850, .15, t, color=WHITE)
    text_block(img, ["Ontdek meer op"], MID(60), 1025, .2, t, color=WHITE)
    k = back((t - .25) / .4)
    if k > 0:
        P = layer()
        d = ImageDraw.Draw(P)
        w, h = 560 * k, 120 * k
        d.rounded_rectangle((540 - w / 2, 1165 - h / 2, 540 + w / 2, 1165 + h / 2), radius=h / 2, fill=WHITE)
        if k > .6:
            f = BIG(int(62 * min(k, 1)))
            tw = d.textlength("supplend.com", font=f)
            d.text((540 - tw / 2, 1165 - f.size * .72), "supplend.com", font=f, fill=TEAL)
        img.alpha_composite(P)
    return img


SCENE_FN = [s1, s2, s3, s4, s5, s6, s7]


def frame(T):
    i = max(j for j in range(7) if SCENES[j] <= T)
    t, end = T - SCENES[i], SCENES[i + 1] - SCENES[i]
    img = SCENE_FN[i](t)
    if i < 6:  # out: fade to background before the next scene
        img = fade_out(img, background(T), t, end)
    return img.convert("RGB")


if __name__ == "__main__":
    if "--still" in sys.argv:
        for ts in sys.argv[sys.argv.index("--still") + 1].split(","):
            frame(float(ts)).save(JOB / "frames" / f"still-{float(ts):05.2f}.png")
        sys.exit()
    out = JOB / "renders" / "A" / "clean.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    n = int(TOTAL * FPS)
    for k in range(n):
        ff.stdin.write(frame(k / FPS).tobytes())
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg failed"
    sq = out.with_name("clean-4x5.mp4")  # 4:5 = the client safe zone, y 285 to 1635
    assert subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-vf", "crop=1080:1350:0:285", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(sq)]).returncode == 0
    print(out, sq, n, "frames")
