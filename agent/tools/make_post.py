#!/usr/bin/env python3
"""Build post slides (1080x1350 JPG) and a slideshow MP4 from post.json.

Usage:  python3 -I make_post.py media/<id>/post.json

All paths inside post.json are relative to its folder. Output goes to the
same folder: slide1.jpg ... slideN.jpg and slideshow.mp4.

post.json:
{
  "price": "13 500 ₽",
  "cover": {                       # first slide
    "title": ["Сушилка", "для одежды"],
    "subtitle": "Midea · складная · 1000 Вт",
    "bullets": ["Сухо за ~1 час", "10 вещей за раз", "Таймер 1–6 ч"],
    # either cut-out pictures (PNG with transparency, from cutout.py) ...
    "main": {"file": "cut/main.png", "scale": 1.1},
    "second": {"file": "cut/folded.png", "scale": 0.95, "caption": "а так — в сложенном виде"},
    # ... or a photo crop instead of "main"/"second":
    "photo": {"file": "src/3.jpg", "box": [x1, y1, x2, y2]}
  },
  "slides": [
    {"type": "photo", "file": "src/2.jpg", "box": [x1, y1, x2, y2],
     "title": "Тёплый воздух со всех сторон", "sub": "Сохнут даже рукава и карманы"},
    {"type": "cutout", "file": "cut/folded.png", "scale": 2.2,
     "title": "Сложили — и убрали", "sub": "...",
     "specs": [["Размер", "53 × 32 × 124 см"], ["Вес", "3,4 кг"]]}
  ]
}
"""
import json
import os
import subprocess
import sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1080, 1350
CREAM = (247, 240, 231)
BROWN = (74, 52, 40)
ACCENT = (214, 112, 72)
SOFT = (150, 120, 100)
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "Montserrat.ttf")

cfg_path = sys.argv[1]
BASE = os.path.dirname(os.path.abspath(cfg_path))
cfg = json.load(open(cfg_path, encoding="utf-8"))
PRICE = cfg["price"]


def P(rel):
    return os.path.join(BASE, rel)


def font(size, weight="Bold"):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name(weight)
    return f


def enhance(im):
    im = ImageEnhance.Brightness(im).enhance(1.04)
    im = ImageEnhance.Color(im).enhance(1.06)
    im = ImageEnhance.Contrast(im).enhance(1.04)
    return im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))


def scaled(im, s):
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


def rounded(im, r):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, *im.size), r, fill=255)
    o = im.convert("RGBA")
    o.putalpha(m)
    return o


def soft_shadow(box, blur=30, alpha=90, r=40):
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle(box, r, fill=(90, 60, 40, alpha))
    return s.filter(ImageFilter.GaussianBlur(blur))


def floor_shadow(c, x, y, im, alpha=120, blur=22):
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(s).ellipse((x - 10, y + im.height - 30, x + im.width + 30, y + im.height + 25), fill=(80, 50, 30, alpha))
    c.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur)))


def price_tag(c, x=None, y=None, size=38):
    d = ImageDraw.Draw(c)
    f = font(size, "ExtraBold")
    pw, ph = int(d.textlength(PRICE, font=f) + 70), size + 44
    x = W - pw - 70 if x is None else x
    y = H - ph - 60 if y is None else y
    c.alpha_composite(soft_shadow((x, y + 8, x + pw, y + ph + 8), 14, 70, ph // 2))
    d.rounded_rectangle((x, y, x + pw, y + ph), ph // 2, fill=ACCENT)
    d.text((x + 35, y + ph / 2), PRICE, font=f, fill="white", anchor="lm")


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return [l for l in lines if l]


def background():
    c = Image.new("RGBA", (W, H), CREAM)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    d.ellipse((-300, -350, 900, 650), fill=(255, 214, 180, 150))
    d.ellipse((500, 700, 1500, 1700), fill=(236, 214, 196, 140))
    return Image.alpha_composite(c, g.filter(ImageFilter.GaussianBlur(120)))


def caption_block(c, y, title, sub, sub_w=640):
    d = ImageDraw.Draw(c)
    ft, fs = font(52, "ExtraBold"), font(34, "Medium")
    for l in wrap(d, title, ft, 960):
        d.text((60, y), l, font=ft, fill=BROWN)
        y += 64
    y += 10
    for l in wrap(d, sub or "", fs, sub_w):
        d.text((60, y), l, font=fs, fill=SOFT)
        y += 46


def cover(cv):
    c = background()
    if "photo" in cv:  # photo cover: picture on top, text below
        ph = cv["photo"]
        im = enhance(Image.open(P(ph["file"])).convert("RGB").crop(tuple(ph["box"])))
        s = min(980 / im.width, 820 / im.height)
        im = scaled(im, s)
        x, y = (W - im.width) // 2, 50 + (820 - im.height) // 2
        c.alpha_composite(soft_shadow((x + 10, y + 20, x + im.width - 10, y + im.height + 20), 28, 80, 36))
        c.alpha_composite(rounded(im, 36), (x, y))
        d = ImageDraw.Draw(c)
        y = 900
        for l in cv["title"]:
            d.text((60, y), l, font=font(64, "ExtraBold"), fill=BROWN)
            y += 74
        d.text((60, y + 6), cv.get("subtitle", ""), font=font(32, "Medium"), fill=SOFT)
        y += 60
        for t in cv.get("bullets", [])[:3]:
            d.ellipse((62, y + 12, 80, y + 30), fill=ACCENT)
            d.text((96, y), t, font=font(34, "SemiBold"), fill=BROWN)
            y += 52
        price_tag(c, size=44)
        return c
    # cut-out cover: product on a warm "room" background, text on the right
    fl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(fl).rectangle((0, 1080, W, H), fill=(232, 218, 204, 255))
    c.alpha_composite(fl.filter(ImageFilter.GaussianBlur(40)))
    main = scaled(enhance(Image.open(P(cv["main"]["file"])).convert("RGBA")), cv["main"].get("scale", 1.0))
    mx, my = 90, 1180 - main.height
    floor_shadow(c, mx, my, main)
    c.alpha_composite(main, (mx, my))
    d = ImageDraw.Draw(c)
    if "second" in cv:
        sec = cv["second"]
        im = scaled(enhance(Image.open(P(sec["file"])).convert("RGBA")), sec.get("scale", 1.0))
        sx, sy = 640, 1180 - im.height
        floor_shadow(c, sx, sy, im)
        c.alpha_composite(im, (sx, sy))
        d = ImageDraw.Draw(c)
        if sec.get("caption"):
            d.text((sx + im.width // 2, sy - 30), sec["caption"], font=font(28, "Medium"), fill=SOFT, anchor="ms")
    y = 110
    for l in cv["title"]:
        d.text((W - 70, y), l, font=font(84, "ExtraBold"), fill=BROWN, anchor="ra")
        y += 95
    d.text((W - 70, y + 18), cv.get("subtitle", ""), font=font(34, "Medium"), fill=SOFT, anchor="ra")
    y += 115
    for t in cv.get("bullets", [])[:3]:
        d.ellipse((W - 430, y + 12, W - 410, y + 32), fill=ACCENT)
        d.text((W - 390, y), t, font=font(38, "SemiBold"), fill=BROWN)
        y += 72
    price_tag(c, size=46)
    return c


def photo_slide(s):
    c = background()
    im = enhance(Image.open(P(s["file"])).convert("RGB").crop(tuple(s["box"])))
    sc = min(980 / im.width, 960 / im.height)
    im = scaled(im, sc)
    x, y = (W - im.width) // 2, 60 + (960 - im.height) // 2
    c.alpha_composite(soft_shadow((x + 10, y + 20, x + im.width - 10, y + im.height + 20), 28, 80, 36))
    c.alpha_composite(rounded(im, 36), (x, y))
    caption_block(c, 1065, s["title"], s.get("sub"))
    price_tag(c)
    return c


def cutout_slide(s):
    c = background()
    im = scaled(enhance(Image.open(P(s["file"])).convert("RGBA")), s.get("scale", 1.0))
    specs = s.get("specs", [])
    top = 300
    bottom_limit = H - 210 - len(specs) * 62
    x, y = (W - im.width) // 2, min(top, bottom_limit - im.height - 60)
    floor_shadow(c, x, y, im, 110, 26)
    c.alpha_composite(im, (x, y))
    d = ImageDraw.Draw(c)
    d.text((W // 2, 110), s["title"], font=font(64, "ExtraBold"), fill=BROWN, anchor="ma")
    if s.get("sub"):
        d.text((W // 2, 200), s["sub"], font=font(36, "Medium"), fill=SOFT, anchor="ma")
    y0 = H - 190 - len(specs) * 62
    for i, (k, v) in enumerate(specs):
        yy = y0 + i * 62
        d.text((150, yy), k, font=font(36, "Medium"), fill=SOFT)
        d.text((W - 150, yy), v, font=font(36, "Bold"), fill=BROWN, anchor="ra")
        if i < len(specs) - 1:
            d.line((150, yy + 52, W - 150, yy + 52), fill=(225, 208, 192), width=2)
    price_tag(c)
    return c


slides = [cover(cfg["cover"])]
for s in cfg.get("slides", []):
    slides.append(photo_slide(s) if s["type"] == "photo" else cutout_slide(s))

names = []
for i, s in enumerate(slides, 1):
    n = P(f"slide{i}.jpg")
    s.convert("RGB").save(n, quality=92)
    names.append(n)
    print(n)

# slideshow: 3.5 s per slide, alternating fade / slide-left transitions
dur, tr = 3.5, 0.6
cmd = ["ffmpeg", "-y", "-loglevel", "error"]
for n in names:
    cmd += ["-loop", "1", "-t", str(dur), "-i", n]
parts = [f"[{i}]scale={W}:{H},setsar=1,fps=30[v{i}]" for i in range(len(names))]
last = "v0"
for i in range(1, len(names)):
    kind = "fade" if i % 2 else "slideleft"
    off = round(i * (dur - tr), 2)
    out = f"x{i}"
    parts.append(f"[{last}][v{i}]xfade=transition={kind}:duration={tr}:offset={off}[{out}]")
    last = out
parts.append(f"[{last}]format=yuv420p[out]")
cmd += ["-filter_complex", ";".join(parts), "-map", "[out]", "-c:v", "libx264",
        "-preset", "medium", "-crf", "20", "-movflags", "+faststart", P("slideshow.mp4")]
subprocess.run(cmd, check=True)
print(P("slideshow.mp4"))
