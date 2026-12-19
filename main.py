#!/usr/bin/env python3
"""A tiny sleepy owl barista pouring a crooked latte-art heart.

Drawn programmatically with Pillow (no text in the picture).
Writes a 1600x1200 PNG to /output/entry.png by default, or to a
path given with --output. Rendered at native size (no supersampling)
so it stays light on memory in small sandboxes.
"""

import argparse
import math
import os
import stat
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

W, H = 1600, 1200
SS = 1  # native resolution: 2x RGBA layers + big blurs OOM small sandboxes
DEFAULT_OUTPUT = "/output/entry.png"
DESCRIPTION = (
    "Tiny sleepy owl barista in a cozy cafe apron, one eye "
    "half-shut, feathers ruffled, pouring steamed milk into a "
    "ceramic mug to reveal a hilariously crooked heart."
)

# Palette
INK = (74, 44, 28)
WALL_TOP = (246, 226, 190)
WALL_BOT = (232, 183, 135)
WOOD = (146, 94, 58)
WOOD_DARK = (110, 68, 40)
COUNTER_TOP = (196, 138, 90)
OWL = (138, 90, 59)
OWL_DARK = (105, 64, 40)
OWL_LIGHT = (171, 120, 79)
CREAM = (250, 238, 214)
APRON = (58, 128, 122)
APRON_DARK = (42, 99, 94)
TERRA = (190, 84, 62)
TERRA_DARK = (154, 62, 45)
COFFEE = (107, 62, 35)
MILK = (255, 252, 244)
STEEL = (196, 202, 208)
STEEL_DARK = (140, 148, 156)
AMBER = (232, 164, 60)
PINK = (244, 164, 150)


def s(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def pts(points):
    return [(s(x), s(y)) for x, y in points]


def composite_soft(img, overlay, blur_radius):
    """Blur+composite an optional glow/shadow overlay.

    Decorative only: if the blur runs out of memory in a small
    sandbox, skip the effect instead of failing the whole entry.
    """
    try:
        img.alpha_composite(
            overlay.filter(ImageFilter.GaussianBlur(blur_radius)))
    except Exception:
        pass


def ellipse(d, xy, **kw):
    if "width" in kw:
        kw["width"] = s(kw["width"])
    d.ellipse(box(*xy), **kw)


def rrect(d, xy, radius, **kw):
    if "width" in kw:
        kw["width"] = s(kw["width"])
    d.rounded_rectangle(box(*xy), radius=s(radius), **kw)


def rect(d, xy, **kw):
    if "width" in kw:
        kw["width"] = s(kw["width"])
    d.rectangle(box(*xy), **kw)


def poly(d, points, **kw):
    if "width" in kw:
        kw["width"] = s(kw["width"])
    d.polygon(pts(points), **kw)


def line(d, points, fill, width, joint="curve"):
    d.line(pts(points), fill=fill, width=s(width), joint=joint)
    # Round caps.
    r = width / 2
    for x, y in (points[0], points[-1]):
        ellipse(d, (x - r, y - r, x + r, y + r), fill=fill)


def arc(d, xy, start, end, fill, width):
    d.arc(box(*xy), start, end, fill=fill, width=s(width))


def curve_points(p0, p1, p2, n=40):
    """Quadratic Bezier sample points."""
    out = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t**2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t**2 * p2[1]
        out.append((x, y))
    return out


def heart_points(cx, cy, size, tilt_deg, squash=0.78):
    """A deliberately lopsided heart: one lobe bigger, tilted."""
    raw = []
    for i in range(121):
        t = 2 * math.pi * i / 120
        x = 16 * math.sin(t) ** 3
        y = (
            13 * math.cos(t)
            - 5 * math.cos(2 * t)
            - 2 * math.cos(3 * t)
            - math.cos(4 * t)
        )
        # Stretch the left lobe, pinch the right: crooked on purpose.
        x *= 1.18 if x < 0 else 0.82
        raw.append((x * size / 16, -y * size / 16 * squash))
    a = math.radians(tilt_deg)
    return [
        (cx + x * math.cos(a) - y * math.sin(a),
         cy + x * math.sin(a) + y * math.cos(a))
        for x, y in raw
    ]


def draw_background(img, d):
    # Warm wall gradient.
    for y in range(H):
        t = y / H
        color = tuple(
            round(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
            for i in range(3)
        )
        d.line([(0, s(y)), (s(W), s(y))], fill=color, width=s(1) + 1)

    # Arched window, left, with a sleepy crescent moon outside.
    rrect(d, (70, 90, 430, 640), 170, fill=(94, 116, 140),
          outline=WOOD_DARK, width=14)
    rrect(d, (98, 118, 402, 612), 145, fill=(70, 92, 122))
    ellipse(d, (150, 170, 245, 265), fill=(250, 230, 170))
    ellipse(d, (185, 155, 272, 252), fill=(70, 92, 122))
    for x, y, r in [(320, 200, 7), (355, 300, 5), (140, 360, 5),
                    (300, 430, 6), (180, 500, 5), (350, 520, 4)]:
        ellipse(d, (x - r, y - r, x + r, y + r), fill=(255, 244, 200))
    line(d, [(250, 118), (250, 612)], WOOD_DARK, 10)
    line(d, [(98, 380), (402, 380)], WOOD_DARK, 10)
    # Curtains.
    poly(d, [(70, 120), (150, 100), (135, 640), (70, 640)],
         fill=(186, 92, 74))
    poly(d, [(430, 120), (350, 100), (365, 640), (430, 640)],
         fill=(186, 92, 74))
    for x in (95, 118):
        line(d, [(x, 140), (x - 6, 620)], (160, 74, 58), 6)
    for x in (405, 382):
        line(d, [(x, 140), (x + 6, 620)], (160, 74, 58), 6)

    # Shelves with jars and cups, right (no labels, no text).
    for shelf_y in (250, 430):
        rect(d, (1080, shelf_y, 1540, shelf_y + 18), fill=WOOD,
             outline=WOOD_DARK, width=4)
    jar_colors = [(214, 164, 96), (150, 178, 150), (196, 120, 96),
                  (120, 150, 178), (222, 196, 140)]
    for i, color in enumerate(jar_colors):
        x = 1110 + i * 86
        rrect(d, (x, 168, x + 62, 250), 14, fill=color,
              outline=INK, width=4)
        rect(d, (x + 6, 150, x + 56, 170), fill=WOOD_DARK)
        ellipse(d, (x + 12, 205, x + 50, 240), fill=(90, 58, 36))
    for i, color in enumerate(jar_colors[::-1]):
        x = 1120 + i * 84
        rrect(d, (x, 368, x + 58, 430), 12, fill=color,
              outline=INK, width=4)
        arc(d, (x + 44, 380, x + 82, 420), -70, 80, INK, 6)

    # Pendant lamps with a soft glow (composited overlay).
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for cx in (620, 980):
        line(d, [(cx, 0), (cx, 108)], INK, 6)
        poly(d, [(cx - 78, 178), (cx + 78, 178), (cx + 34, 104),
                 (cx - 34, 104)], fill=(64, 110, 104),
             outline=INK, width=5)
        ellipse(d, (cx - 26, 168, cx + 26, 214), fill=(255, 224, 150),
                outline=INK, width=4)
        ellipse(gd, (cx - 190, 60, cx + 190, 420),
                fill=(255, 214, 130, 52))
    composite_soft(img, glow, s(18))

    # Bunting across the top.
    rope = curve_points((430, 60), (800, 150), (1170, 60), 60)
    line(d, rope, INK, 4)
    flag_colors = [TERRA, AMBER, APRON, (150, 178, 150), PINK]
    for i in range(9):
        x, y = rope[4 + i * 6]
        poly(d, [(x - 26, y), (x + 26, y + 4), (x, y + 58)],
             fill=flag_colors[i % len(flag_colors)], outline=INK, width=3)


def draw_counter(d):
    # Counter the owl stands on.
    rect(d, (0, 884, W, 928), fill=COUNTER_TOP, outline=WOOD_DARK, width=5)
    rect(d, (0, 928, W, H), fill=WOOD)
    for x in range(60, W, 260):
        rrect(d, (x, 962, x + 200, 1150), 18, outline=WOOD_DARK, width=6)
    line(d, [(0, 884), (W, 884)], (226, 176, 122), 6)


def draw_owl(img, d):
    cx = 640
    # Ruffled ear tufts and cheek spikes, behind the body.
    poly(d, [(500, 400), (452, 262), (540, 330), (548, 252),
             (612, 340), (560, 420)], fill=OWL_DARK, outline=INK, width=5)
    poly(d, [(780, 400), (828, 262), (740, 330), (732, 252),
             (668, 340), (720, 420)], fill=OWL_DARK, outline=INK, width=5)
    for side in (-1, 1):
        base_x = cx + side * 188
        spikes = []
        for i in range(5):
            y = 470 + i * 62
            spikes += [(base_x, y), (base_x + side * 36, y + 30)]
        spikes.append((base_x, 470 + 5 * 62))
        poly(d, spikes, fill=OWL_DARK, outline=INK, width=4)

    # Body: a round little egg.
    ellipse(d, (448, 318, 832, 900), fill=OWL, outline=INK, width=6)
    # Belly.
    ellipse(d, (522, 560, 758, 892), fill=CREAM)
    for row, y in enumerate(range(610, 880, 52)):
        for x in range(566 + (row % 2) * 34, 730, 68):
            arc(d, (x - 30, y - 18, x + 30, y + 26), 15, 165,
                (214, 188, 152), 5)

    # Face discs.
    ellipse(d, (492, 368, 652, 560), fill=CREAM)
    ellipse(d, (628, 368, 788, 560), fill=CREAM)
    # Ruffled brow feathers.
    for x in range(510, 780, 38):
        arc(d, (x, 352, x + 52, 404), 180, 350, OWL_DARK, 7)

    # Left eye: open, but the lid is winning.
    ellipse(d, (528, 412, 616, 512), fill=(255, 255, 255),
            outline=INK, width=5)
    ellipse(d, (546, 428, 600, 500), fill=AMBER, outline=INK, width=4)
    ellipse(d, (560, 444, 588, 486), fill=INK)
    ellipse(d, (552, 434, 568, 452), fill=(255, 255, 255))
    # Heavy upper lid.
    d.pieslice(box(524, 404, 620, 500), 180, 360, fill=OWL_LIGHT,
               outline=INK, width=s(5))
    line(d, [(528, 452), (572, 466), (616, 452)], INK, 6)

    # Right eye: half-shut, just a sleepy slit with a peek of pupil.
    ellipse(d, (664, 412, 752, 512), fill=(255, 255, 255),
            outline=INK, width=5)
    ellipse(d, (682, 446, 734, 506), fill=AMBER)
    ellipse(d, (696, 460, 722, 500), fill=INK)
    d.pieslice(box(660, 402, 756, 522), 180, 360, fill=OWL_LIGHT,
               outline=INK, width=s(5))
    rect(d, (664, 452, 752, 486), fill=OWL_LIGHT)
    line(d, [(664, 486), (708, 500), (752, 486)], INK, 7)
    # Lashes drooping from the shut lid.
    for x, tilt in [(680, -8), (708, 0), (736, 8)]:
        line(d, [(x, 494), (x + tilt, 516)], INK, 5)

    # Sleepy slanted brows.
    line(d, [(520, 398), (612, 420)], OWL_DARK, 11)
    line(d, [(760, 398), (668, 420)], OWL_DARK, 11)

    # Tiny beak, slightly open in a yawn.
    poly(d, [(614, 512), (666, 512), (640, 552)], fill=(238, 150, 52),
         outline=INK, width=4)
    ellipse(d, (626, 540, 654, 572), fill=(120, 58, 44),
            outline=INK, width=3)

    # Blush.
    blush = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush)
    ellipse(bd, (498, 516, 566, 556), fill=PINK + (120,))
    ellipse(bd, (714, 516, 782, 556), fill=PINK + (120,))
    composite_soft(img, blush, s(8))

    # Apron: bib, straps, pocket, waist tie, crescent-moon pin.
    # Straps disappear behind the cheek feathers; buttons show.
    poly(d, [(552, 596), (728, 596), (764, 884), (516, 884)],
         fill=APRON, outline=INK, width=6)
    line(d, [(552, 596), (728, 596)], APRON_DARK, 8)
    for bx in (574, 706):
        ellipse(d, (bx - 11, 606, bx + 11, 628), fill=AMBER,
                outline=INK, width=3)
    rrect(d, (584, 742, 696, 838), 16, fill=APRON_DARK,
          outline=INK, width=5)
    line(d, [(584, 776), (696, 776)], CREAM, 5)
    # A spoon peeking from the pocket.
    line(d, [(662, 748), (692, 690)], STEEL_DARK, 10)
    ellipse(d, (676, 656, 712, 700), fill=STEEL, outline=INK, width=4)
    # Waist tie bow at the side.
    poly(d, [(522, 700), (452, 664), (458, 736)], fill=TERRA,
         outline=INK, width=4)
    poly(d, [(522, 700), (452, 740), (486, 780)], fill=TERRA,
         outline=INK, width=4)
    ellipse(d, (504, 684, 540, 720), fill=TERRA_DARK, outline=INK, width=4)
    # Crescent pin (no letters anywhere).
    ellipse(d, (566, 630, 606, 670), fill=AMBER, outline=INK, width=3)
    ellipse(d, (580, 624, 614, 662), fill=APRON)

    # Left wing resting down the body, feather lines showing.
    poly(d, [(478, 580), (420, 760), (470, 872), (548, 820),
             (540, 620)], fill=OWL_DARK, outline=INK, width=5)
    for i in range(3):
        line(d, curve_points((492, 640 + i * 62), (470, 730 + i * 50),
                             (512, 812 + i * 22), 24),
             OWL_LIGHT, 6)

    # Feet on the counter.
    for fx in (556, 692):
        ellipse(d, (fx, 862, fx + 76, 896), fill=(238, 150, 52),
                outline=INK, width=4)
        for tx in (fx + 18, fx + 38, fx + 58):
            line(d, [(tx, 872), (tx, 892)], INK, 4)


def draw_pour(d):
    # Right wing reaching out to the pitcher handle.
    poly(d, [(786, 606), (946, 520), (992, 566), (838, 700),
             (764, 700)], fill=OWL_DARK, outline=INK, width=5)
    for i in range(3):
        line(d, curve_points((812, 640 + i * 22), (890, 596 + i * 20),
                             (952, 552 + i * 16), 24), OWL_LIGHT, 6)
    # Wing-tip "fingers" gripping the handle.
    for i in range(3):
        ellipse(d, (944 + i * 16, 528 + i * 20, 982 + i * 16,
                    562 + i * 20), fill=OWL, outline=INK, width=4)

    # Tilted steel milk pitcher, spout toward the mug.
    poly(d, [(968, 512), (1128, 452), (1168, 512), (1108, 656),
             (1004, 680), (956, 584)], fill=STEEL, outline=INK, width=6)
    poly(d, [(1128, 452), (1206, 478), (1168, 512)], fill=STEEL,
         outline=INK, width=5)  # spout
    ellipse(d, (962, 478, 1140, 530), fill=MILK, outline=INK, width=5)
    arc(d, (900, 500, 1010, 640), 90, 300, STEEL_DARK, 16)  # handle
    line(d, [(1006, 556), (1096, 522)], (255, 255, 255), 10)
    line(d, [(1014, 606), (1084, 580)], STEEL_DARK, 7)

    # The milk stream: a wobbly white ribbon into the mug.
    stream = curve_points((1196, 492), (1236, 600), (1218, 716), 48)
    line(d, stream, MILK, 15)
    line(d, [(x - 3, y) for x, y in stream], (255, 255, 255), 6)
    for x, y, r in [(1246, 640, 8), (1196, 668, 6), (1252, 706, 7)]:
        ellipse(d, (x - r, y - r, x + r, y + r), fill=MILK,
                outline=(214, 204, 186), width=2)


def draw_mug(img, d):
    # Soft contact shadow grounds the mug on the counter.
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    ellipse(sd, (1030, 852, 1424, 910), fill=(70, 38, 20, 90))
    composite_soft(img, shadow, s(10))
    d = ImageDraw.Draw(img)
    # Saucer.
    ellipse(d, (1046, 842, 1406, 900), fill=CREAM, outline=INK, width=5)
    ellipse(d, (1110, 852, 1342, 888), fill=(232, 216, 188))
    # Handle behind the body.
    arc(d, (1320, 716, 1468, 850), -78, 84, TERRA_DARK, 34)
    arc(d, (1320, 716, 1468, 850), -78, 84, TERRA, 22)
    # Mug body.
    poly(d, [(1072, 692), (1380, 692), (1352, 868), (1100, 868)],
         fill=TERRA, outline=INK, width=6)
    poly(d, [(1072, 692), (1136, 692), (1124, 868), (1100, 868)],
         fill=(206, 108, 84))
    # A wonky cream stripe, painted by a very tired owl.
    stripe = [(1086, 792), (1160, 776), (1240, 798), (1320, 778),
              (1366, 794), (1362, 828), (1280, 812), (1190, 832),
              (1092, 824)]
    poly(d, stripe, fill=CREAM)
    # Rim and coffee surface.
    ellipse(d, (1064, 656, 1388, 730), fill=CREAM, outline=INK, width=6)
    ellipse(d, (1086, 664, 1366, 722), fill=COFFEE)
    # The hilariously crooked heart: tilted, lopsided, off-centre,
    # with a wobbly extra ring where the pour wandered.
    ring = [(1226 + 104 * math.cos(a), 693 + 24 * math.sin(a))
            for a in [i * math.pi / 40 for i in range(81)]]
    line(d, ring, (226, 196, 160), 5)
    poly(d, heart_points(1218, 692, 60, -24, squash=0.68), fill=MILK)
    ellipse(d, (1138, 686, 1158, 696), fill=MILK)  # stray blob
    ellipse(d, (1296, 700, 1318, 712), fill=MILK)  # another one
    # Drip down the side.
    line(d, curve_points((1112, 716), (1104, 764), (1114, 806), 24),
         MILK, 11)
    ellipse(d, (1102, 800, 1126, 826), fill=MILK)

    # Steam curls (soft overlay, left of the milk stream).
    steam = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(steam)
    for base_x, phase in [(1130, 0), (1320, 2)]:
        curl = [
            (base_x + 26 * math.sin(phase + i / 9), 648 - i * 4.4)
            for i in range(42)
        ]
        line(sd, curl, (255, 255, 255, 150), 13)
    composite_soft(img, steam, s(6))


def draw_foreground(d):
    # A croissant on a plate, front left, plus scattered beans.
    ellipse(d, (120, 896, 420, 956), fill=CREAM, outline=INK, width=5)
    for i, (x, y, rx, ry) in enumerate([
            (196, 862, 58, 44), (248, 846, 70, 54), (306, 862, 58, 44)]):
        ellipse(d, (x - rx, y - ry, x + rx, y + ry),
                fill=(216, 150, 84) if i != 1 else (228, 168, 98),
                outline=INK, width=4)
    for x in (222, 282):
        arc(d, (x - 26, 818, x + 26, 900), -60, 90, (176, 112, 58), 7)
    for x, y, a in [(486, 918, 20), (530, 938, -30), (1446, 924, 40),
                    (1496, 900, -15), (956, 932, 10)]:
        bean = [(x + 20 * math.cos(math.radians(a + t)),
                 y + 13 * math.sin(math.radians(a + t)))
                for t in range(0, 360, 15)]
        poly(d, bean, fill=(96, 58, 34), outline=INK, width=3)
        line(d, [(x - 14 * math.cos(math.radians(a)),
                  y - 14 * math.sin(math.radians(a))),
                 (x + 14 * math.cos(math.radians(a)),
                  y + 14 * math.sin(math.radians(a)))],
             (64, 38, 22), 4)
    # Little potted plant, far right.
    poly(d, [(1470, 800), (1560, 800), (1544, 884), (1486, 884)],
         fill=TERRA, outline=INK, width=5)
    for dx, dy in [(-38, -70), (0, -96), (40, -72), (-18, -52),
                   (22, -48)]:
        ellipse(d, (1515 + dx - 26, 800 + dy - 20, 1515 + dx + 26,
                    800 + dy + 20), fill=(96, 150, 96),
                outline=INK, width=3)


def render() -> Image.Image:
    img = Image.new("RGBA", (s(W), s(H)), WALL_TOP + (255,))
    d = ImageDraw.Draw(img)
    draw_background(img, d)
    d = ImageDraw.Draw(img)  # refresh after compositing
    draw_counter(d)
    draw_owl(img, d)
    d = ImageDraw.Draw(img)
    draw_pour(d)
    draw_mug(img, d)
    d = ImageDraw.Draw(img)
    draw_foreground(d)
    rgb = img.convert("RGB")
    if rgb.size != (W, H):
        rgb = rgb.resize((W, H), Image.LANCZOS)
    return rgb


def validate(img: Image.Image) -> None:
    if img.size != (W, H):
        raise ValueError(f"image is {img.size}; must be {(W, H)}")
    if img.mode != "RGB":
        raise ValueError(f"image mode is {img.mode}; must be RGB")
    # Cheap non-blank check on a tiny thumbnail only. getcolors() on
    # the full 1600x1200 frame builds a huge list and can OOM a
    # 256MB sandbox; a 80x60 sample proves the same point.
    thumb = img.resize((80, 60))
    if len(thumb.getcolors(maxcolors=80 * 60) or []) < 100:
        raise ValueError("image looks blank or near-blank")
    centre = thumb.crop((20, 15, 60, 45))
    if len(centre.getcolors(maxcolors=40 * 30) or []) < 50:
        raise ValueError("image centre looks blank or near-blank")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Draw the sleepy owl barista entry image."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"output file path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args(argv)

    img = render()
    try:
        validate(img)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    img.save(output, format="PNG")
    os.chmod(output, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)

    # Re-open what was written and check it round-trips.
    with Image.open(output) as written:
        written.load()
        if written.size != (W, H) or written.format != "PNG":
            print("error: written file is not a 1600x1200 PNG",
                  file=sys.stderr)
            return 1

    print(DESCRIPTION)
    print(f"Wrote {output} ({W}x{H} PNG)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
