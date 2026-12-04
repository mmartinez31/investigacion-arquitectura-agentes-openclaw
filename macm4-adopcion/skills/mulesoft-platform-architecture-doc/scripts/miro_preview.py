#!/usr/bin/env python3
"""Render the shared DIAGRAMS layout to PNGs for visual QA (proxy for the Miro board).
Geometry is identical to miro_build.py because both import miro_layout.DIAGRAMS.
"""
import os, math
from PIL import Image, ImageDraw, ImageFont
import miro_layout as L

OUT = os.path.join(os.path.dirname(__file__), "diagrams", "miro_preview")
os.makedirs(OUT, exist_ok=True)
AR  = "/System/Library/Fonts/Supplemental/Arial.ttf"
ARB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

def f(sz, bold=False):
    return ImageFont.truetype(ARB if bold else AR, sz)

def hx(c):
    c = c.lstrip("#"); return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))

def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def border_point(b, tx, ty):
    cx, cy = b["x"] + b["w"] / 2, b["y"] + b["h"] / 2
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0: return cx, cy
    hw, hh = b["w"] / 2, b["h"] / 2
    sx = hw / abs(dx) if dx else math.inf
    sy = hh / abs(dy) if dy else math.inf
    s = min(sx, sy)
    return cx + dx * s, cy + dy * s

def arrow(d, x1, y1, x2, y2, color, width=3, dashed=False):
    if dashed:
        dist = math.hypot(x2 - x1, y2 - y1); steps = max(1, int(dist // 14))
        for i in range(steps):
            if i % 2 == 0:
                d.line([x1 + (x2-x1)*i/steps, y1 + (y2-y1)*i/steps,
                        x1 + (x2-x1)*(i+1)/steps, y1 + (y2-y1)*(i+1)/steps], fill=color, width=width)
    else:
        d.line([x1, y1, x2, y2], fill=color, width=width)
    ang = math.atan2(y2 - y1, x2 - x1); Ln = 16
    d.polygon([(x2, y2),
               (x2 - Ln*math.cos(ang-0.4), y2 - Ln*math.sin(ang-0.4)),
               (x2 - Ln*math.cos(ang+0.4), y2 - Ln*math.sin(ang+0.4))], fill=color)

def draw_box(d, b):
    fill, border, tcolor = hx(b["fill"]), hx(b["border"]), hx(b["tcolor"])
    d.rounded_rectangle([b["x"], b["y"], b["x"]+b["w"], b["y"]+b["h"]], radius=14,
                        fill=fill, outline=border, width=2)
    lines = b["lines"]
    if b["align"] == "tl":
        cy = b["y"] + 14
        tf = f(b["fs"], bold=True)
        d.text((b["x"]+18, cy), lines[0], font=tf, fill=tcolor); cy += b["fs"]+8
        bf = f(13)
        for ln in lines[1:]:
            d.text((b["x"]+18, cy), ln, font=bf, fill=hx(L.GREY)); cy += 16
        return
    # centered title + body
    rendered = []
    tf = f(b["fs"], bold=True); rendered.append((lines[0], tf, tcolor))
    bf = f(max(12, b["fs"]-2))
    for ln in lines[1:]:
        for sub in wrap(d, ln, bf, b["w"]-24):
            rendered.append((sub, bf, hx(L.GREY) if b["fill"] != b["border"] else tcolor))
    total = sum((fnt.size + 5) for _, fnt, _ in rendered)
    cy = b["y"] + (b["h"] - total) / 2
    for txt, fnt, col in rendered:
        tw = d.textlength(txt, font=fnt)
        d.text((b["x"] + (b["w"]-tw)/2, cy), txt, font=fnt, fill=col); cy += fnt.size + 5

def render(diag):
    W, H = diag["w"], diag["h"]
    img = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=hx(L.BLUE))
    d.text((40, 26), diag["title"], font=f(26, bold=True), fill=hx(L.DARK))
    B = diag["boxes"]
    for b in B.values(): draw_box(d, b)
    for a, b, color, w, dashed in diag["arrows"]:
        ba, bb = B[a], B[b]
        ca = (ba["x"]+ba["w"]/2, ba["y"]+ba["h"]/2); cb = (bb["x"]+bb["w"]/2, bb["y"]+bb["h"]/2)
        x1, y1 = border_point(ba, *cb); x2, y2 = border_point(bb, *ca)
        arrow(d, x1, y1, x2, y2, hx(color), w, dashed)
    for lb in diag["labels"]:
        fnt = f(lb["fs"], bold=True); col = hx(lb["color"])
        tw = d.textlength(lb["text"], font=fnt)
        x = lb["cx"] - tw/2; y = lb["cy"] - lb["fs"]/2
        # soft white halo so the colored label reads against any background
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                d.text((x+ox, y+oy), lb["text"], font=fnt, fill=(255, 255, 255))
        d.text((x, y), lb["text"], font=fnt, fill=col)
    path = os.path.join(OUT, "%s.png" % diag["key"])
    img.save(path); print(diag["key"], img.size, "->", path)

if __name__ == "__main__":
    for dg in L.DIAGRAMS:
        render(dg)
