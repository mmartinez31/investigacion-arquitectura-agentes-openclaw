#!/usr/bin/env python3
"""Generate on-brand (MuleSoft palette) architecture diagrams for the Accelerant
Anypoint Platform Architecture Document. Pure PIL so it runs without extra deps.

Palette taken from the MuleSoft template heading styles:
  MuleSoft blue   #00A1DF
  dark grey text  #414042
  mid grey        #666666
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(__file__), "diagrams")
os.makedirs(OUT, exist_ok=True)

BLUE   = (0, 161, 223)
BLUE_D = (0, 122, 170)
BLUE_L = (224, 244, 252)
DARK   = (65, 64, 66)
GREY   = (102, 102, 102)
LGREY  = (191, 191, 191)
WHITE  = (255, 255, 255)
AZURE  = (0, 120, 212)
AZURE_L= (224, 240, 252)
AWS    = (255, 153, 0)
AWS_L  = (255, 243, 224)

AR  = "/System/Library/Fonts/Supplemental/Arial.ttf"
ARB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

def f(size, bold=False):
    return ImageFont.truetype(ARB if bold else AR, size)

def canvas(w, h):
    img = Image.new("RGB", (w, h), WHITE)
    return img, ImageDraw.Draw(img)

def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

def box(draw, x, y, w, h, fill, outline, radius=14, width=2):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill,
                           outline=outline, width=width)

def text_block(draw, x, y, w, h, title, lines=None, fill=BLUE_L, outline=BLUE,
               title_color=DARK, body_color=GREY, title_size=22, body_size=16,
               radius=14, width=2, badge=None, badge_color=None):
    box(draw, x, y, w, h, fill, outline, radius, width)
    tf = f(title_size, bold=True)
    cy = y + 14
    for ln in wrap(draw, title, tf, w - 24):
        tw = draw.textlength(ln, font=tf)
        draw.text((x + (w - tw) / 2, cy), ln, font=tf, fill=title_color)
        cy += title_size + 4
    if lines:
        bf = f(body_size)
        cy += 4
        for raw in lines:
            for ln in wrap(draw, raw, bf, w - 24):
                tw = draw.textlength(ln, font=bf)
                draw.text((x + (w - tw) / 2, cy), ln, font=bf, fill=body_color)
                cy += body_size + 3
    if badge:
        bf = f(13, bold=True)
        bw = draw.textlength(badge, font=bf) + 16
        bx = x + w - bw - 8
        draw.rounded_rectangle([bx, y + 8, bx + bw, y + 30], radius=10,
                               fill=badge_color or BLUE)
        draw.text((bx + 8, y + 11), badge, font=bf, fill=WHITE)

def arrow(draw, x1, y1, x2, y2, color=GREY, width=3, label=None, dashed=False):
    if dashed:
        # simple dashed line
        import math
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        steps = int(dist // 12)
        for i in range(steps):
            if i % 2 == 0:
                sx = x1 + dx * (i / steps); sy = y1 + dy * (i / steps)
                ex = x1 + dx * ((i + 1) / steps); ey = y1 + dy * ((i + 1) / steps)
                draw.line([sx, sy, ex, ey], fill=color, width=width)
    else:
        draw.line([x1, y1, x2, y2], fill=color, width=width)
    # arrowhead
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    L = 12
    draw.polygon([
        (x2, y2),
        (x2 - L * math.cos(ang - 0.4), y2 - L * math.sin(ang - 0.4)),
        (x2 - L * math.cos(ang + 0.4), y2 - L * math.sin(ang + 0.4)),
    ], fill=color)
    if label:
        lf = f(13)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        tw = draw.textlength(label, font=lf)
        draw.rectangle([mx - tw/2 - 4, my - 10, mx + tw/2 + 4, my + 10], fill=WHITE)
        draw.text((mx - tw / 2, my - 8), label, font=lf, fill=GREY)

def title_bar(draw, w, title):
    draw.rectangle([0, 0, w, 8], fill=BLUE)
    tf = f(26, bold=True)
    draw.text((40, 26), title, font=tf, fill=DARK)

def paste_logo(img, x, y, h=34):
    logo_path = "/tmp/lion_media/word/media/image4.png"
    if os.path.exists(logo_path):
        lg = Image.open(logo_path).convert("RGBA")
        # crop the MuleSoft wordmark region (avoid the blue top band)
        lw, lh = lg.size
        crop = lg.crop((int(lw*0.085), int(lh*0.5), int(lw*0.24), int(lh*0.78)))
        ratio = h / crop.height
        crop = crop.resize((int(crop.width * ratio), h))
        img.paste(crop, (x, y), crop)

# ---------------------------------------------------------------- Diagram 1
def context_diagram():
    W, H = 1700, 1180
    img, d = canvas(W, H)
    title_bar(d, W, "Figure 1. Context Diagram")

    # Top: channels / consumers
    text_block(d, 120, 110, 460, 110, "API Consumers & Channels",
               ["Internal applications, partners and", "project front-ends (per project)"],
               fill=WHITE, outline=GREY, title_color=DARK)
    text_block(d, 1120, 110, 460, 110, "SaaS & External Systems",
               ["Salesforce and other cloud", "applications integrated per project"],
               fill=WHITE, outline=GREY, title_color=DARK)

    # Center: Anypoint Platform
    cx, cy, cw, ch = 470, 360, 760, 300
    box(d, cx, cy, cw, ch, BLUE_L, BLUE, radius=18, width=3)
    tf = f(26, bold=True)
    d.text((cx + 30, cy + 22), "MuleSoft Anypoint Platform", font=tf, fill=DARK)
    sf = f(17)
    d.text((cx + 30, cy + 62), "CloudHub 2.0  |  Control Plane: EU (eu1)  |  Runtime: EU (eu-west-1)",
           font=sf, fill=GREY)
    # inner capability chips
    chips = ["API-Led Connectivity", "Event-Driven", "Scheduled ETL",
             "API Management", "API Governance", "Agentic Governance"]
    chx, chy = cx + 28, cy + 110
    cf = f(15, bold=True)
    for i, c in enumerate(chips):
        col = i % 3
        row = i // 3
        bx = chx + col * 240
        by = chy + row * 64
        box(d, bx, by, 220, 48, WHITE, BLUE, radius=10, width=2)
        tw = d.textlength(c, font=cf)
        d.text((bx + (220 - tw) / 2, by + 14), c, font=cf, fill=BLUE_D)

    arrow(d, 350, 220, 600, 358, BLUE, 3)
    arrow(d, 1350, 220, 1100, 358, BLUE, 3)

    # Bottom: backend system groups (multi-cloud, all in Azure or AWS)
    by = 770
    text_block(d, 300, by, 460, 250, "Microsoft Azure",
               ["SQL Server (Lloyds project)",
                "Azure SQL Database",
                "Azure Blob Storage",
                "Corporate systems (accelins.com)",
                "", "Reached over Anypoint VPN"],
               fill=AZURE_L, outline=AZURE, title_color=AZURE, body_color=DARK,
               badge="Cloud", badge_color=AZURE)
    text_block(d, 940, by, 460, 250, "Amazon Web Services",
               ["RedPanda OSS (Velocity project)",
                "", "Reached over AWS PrivateLink",
                "(temporary, until RedPanda",
                "Cloud is available)"],
               fill=AWS_L, outline=AWS, title_color=(180,110,0), body_color=DARK,
               badge="Cloud", badge_color=AWS)

    arrow(d, 700, 660, 530, 768, GREY, 3)
    arrow(d, 1000, 660, 1170, 768, GREY, 3)

    note = ("The most up-to-date catalog of all integrated systems is maintained in the project "
            "Confluence space. This document covers the shared platform only.")
    nf = f(15)
    for i, ln in enumerate(wrap(d, note, nf, W - 240)):
        d.text((120, 1050 + i * 22), ln, font=nf, fill=GREY)

    img.save(os.path.join(OUT, "context.png"))
    print("context.png", img.size)

# ---------------------------------------------------------------- Diagram 2
def deployment_model():
    W, H = 1700, 1180
    img, d = canvas(W, H)
    title_bar(d, W, "Figure 2. CloudHub 2.0 Deployment Model")

    # Control plane
    box(d, 120, 110, W - 240, 130, BLUE_L, BLUE, radius=16, width=3)
    d.text((150, 128), "Management Plane (Control Plane)", font=f(22, bold=True), fill=DARK)
    d.text((150, 166), "MuleSoft-hosted SaaS, EU region (eu1.anypoint.mulesoft.com).",
           font=f(16), fill=GREY)
    d.text((150, 192), "Runtime Manager, API Manager, Exchange, Design Center, API Governance, Monitoring.",
           font=f(16), fill=GREY)

    # Runtime plane container = CloudHub 2.0
    box(d, 120, 290, W - 240, 760, WHITE, GREY, radius=16, width=2)
    d.text((150, 303), "Runtime Plane: CloudHub 2.0", font=f(20, bold=True), fill=DARK)
    d.text((150, 335), "Private Spaces are network-isolation components within CloudHub 2.0:",
           font=f(15), fill=GREY)

    # PS pre-prod
    text_block(d, 170, 380, 640, 250, "accelerant-pre-prod-ps",
               ["Region: EU West (Ireland) eu-west-1",
                "CIDR: 10.250.0.0/20",
                "Environments: dev, test, uat, pre-prod",
                "Internal DNS: 10.101.0.4"],
               fill=BLUE_L, outline=BLUE, title_color=DARK, body_color=DARK,
               badge="Active", badge_color=(46,160,67))
    # env chips preprod
    for i, e in enumerate(["dev", "test", "uat", "pre-prod"]):
        bx = 190 + i * 150
        box(d, bx, 560, 132, 44, WHITE, BLUE, 10, 2)
        tw = d.textlength(e, font=f(15, bold=True))
        d.text((bx + (132 - tw)/2, 573), e, font=f(15, bold=True), fill=BLUE_D)

    # PS prod
    text_block(d, 890, 380, 640, 250, "accelerant-prod-ps",
               ["Region: EU West (Ireland) eu-west-1",
                "CIDR: 10.250.16.0/20",
                "Environment: prod",
                "Internal DNS: 10.101.0.4"],
               fill=BLUE_L, outline=BLUE, title_color=DARK, body_color=DARK,
               badge="Active", badge_color=(46,160,67))
    box(d, 1090, 560, 240, 44, WHITE, BLUE, 10, 2)
    tw = d.textlength("prod", font=f(15, bold=True))
    d.text((1090 + (240-tw)/2, 573), "prod", font=f(15, bold=True), fill=BLUE_D)

    # Shared services row
    d.text((170, 680), "High Availability: multiple replicas per deployment (CloudHub 2.0).",
           font=f(16), fill=GREY)
    d.text((170, 712), "Inbound access: HTTPS over the CloudHub 2.0 shared ingress.",
           font=f(16), fill=GREY)

    # Connectivity boxes inside runtime plane
    text_block(d, 170, 770, 640, 230, "Private connectivity (Azure)",
               ["acc-azure-pre-prod-vpn",
                "acc-azure-prod-vpn",
                "Anypoint VPN, dual tunnel (HA), BGP",
                "To Azure SQL Server / Lloyds and",
                "systems under accelins.com"],
               fill=AZURE_L, outline=AZURE, title_color=AZURE, body_color=DARK)
    text_block(d, 890, 770, 640, 230, "Private connectivity (AWS)",
               ["AWS PrivateLink to RedPanda OSS",
                "(pre-prod space, Velocity project)",
                "Temporary until RedPanda Cloud",
                "is available"],
               fill=AWS_L, outline=AWS, title_color=(180,110,0), body_color=DARK)

    arrow(d, 850, 240, 850, 288, BLUE, 3)
    d.text((872, 252), "manage / deploy", font=f(14), fill=GREY)
    arrow(d, 490, 630, 490, 768, AZURE, 3)
    arrow(d, 1210, 630, 1210, 768, AWS, 3)

    img.save(os.path.join(OUT, "deployment.png"))
    print("deployment.png", img.size)

# ---------------------------------------------------------------- Diagram 3
def network_diagram():
    W, H = 1700, 1080
    img, d = canvas(W, H)
    title_bar(d, W, "Figure 3. Network Connectivity")

    # Center: Private Spaces
    text_block(d, 600, 380, 500, 300, "Anypoint Private Spaces",
               ["accelerant-pre-prod-ps",
                "  10.250.0.0/20",
                "accelerant-prod-ps",
                "  10.250.16.0/20",
                "Region: eu-west-1",
                "Internal DNS: 10.101.0.4"],
               fill=BLUE_L, outline=BLUE, title_color=DARK, body_color=DARK,
               title_size=22, body_size=16)

    # Left: Azure
    text_block(d, 90, 200, 420, 250, "Microsoft Azure",
               ["SQL Server (Lloyds)",
                "Azure SQL: database.windows.net",
                "Blob: blob.core.windows.net",
                "Corporate: accelins.com"],
               fill=AZURE_L, outline=AZURE, title_color=AZURE, body_color=DARK,
               badge="Cloud", badge_color=AZURE)
    # Left-bottom: AWS
    text_block(d, 90, 620, 420, 220, "Amazon Web Services",
               ["RedPanda OSS",
                "redpanda.velocity.dev",
                "Velocity project",
                "(pre-prod space only)"],
               fill=AWS_L, outline=AWS, title_color=(180,110,0), body_color=DARK,
               badge="Cloud", badge_color=AWS)

    # Right: management
    text_block(d, 1200, 380, 420, 300, "Consumers",
               ["HTTPS only, via CloudHub 2.0",
                "shared ingress",
                "Authentication & authorization",
                "by API Manager",
                "(Client ID enforcement)"],
               fill=WHITE, outline=GREY, title_color=DARK, body_color=GREY)

    arrow(d, 512, 320, 598, 430, AZURE, 4,
          "Anypoint VPN  (dual tunnel, BGP)")
    arrow(d, 512, 700, 598, 600, AWS, 4, "AWS PrivateLink (temporary)", dashed=True)
    arrow(d, 1100, 500, 1198, 500, GREY, 4, "HTTPS")

    note = ("Route and system updates per project are recorded in the project Confluence space. "
            "VPN pre-shared keys and tunnel parameters are managed in Anypoint and are not reproduced here.")
    nf = f(15)
    for i, ln in enumerate(wrap(d, note, nf, W - 180)):
        d.text((90, 900 + i * 22), ln, font=nf, fill=GREY)

    img.save(os.path.join(OUT, "network.png"))
    print("network.png", img.size)

if __name__ == "__main__":
    context_diagram()
    deployment_model()
    network_diagram()
