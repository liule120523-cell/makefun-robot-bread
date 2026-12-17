"""Loaf No. 1 - a tiny kitchen robot proudly holding its first sourdough.

Draws one square 1024x1024 picture with Pillow at 3x supersampling and
writes it to /output/entry.png (falling back to ./entry.png locally).
One clear comic idea: the lopsided loaf is nearly as big as the robot,
whose knees buckle and one foot slips in spilled flour, yet it beams.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 3                      # supersample factor
W = 1024 * S


def sc(*vals):
    return tuple(v * S for v in vals)


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size * S)
    return ImageFont.load_default(size=size * S)


def blob(cx, cy, rx, ry, wobble, seed, tilt=0.0):
    """Closed lumpy ellipse outline, for the lopsided loaf and flour piles."""
    rnd = random.Random(seed)
    bumps = [rnd.uniform(-wobble, wobble) for _ in range(9)]
    pts = []
    for i in range(140):
        t = i / 140 * 2 * math.pi
        k = 1 + sum(b * math.cos((j + 2) * t + j) for j, b in enumerate(bumps)) / 3
        x, y = rx * k * math.cos(t), ry * k * math.sin(t)
        pts.append(((cx + x * math.cos(tilt) - y * math.sin(tilt)) * S,
                    (cy + x * math.sin(tilt) + y * math.cos(tilt)) * S))
    return pts


def limb(d, pts, width, color):
    d.line([sc(*p) for p in pts], fill=color, width=width * S, joint="curve")
    for p in (pts[0], pts[-1]):
        r = width / 2
        d.ellipse(sc(p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=color)


def heart(d, cx, cy, r, color):
    d.ellipse(sc(cx - r, cy - r * 0.7, cx, cy + r * 0.3), fill=color)
    d.ellipse(sc(cx, cy - r * 0.7, cx + r, cy + r * 0.3), fill=color)
    d.polygon([sc(cx - r * 0.92, cy), sc(cx + r * 0.92, cy), sc(cx, cy + r * 1.25)],
              fill=color)


def main():
    img = Image.new("RGB", (W, W), (255, 243, 222))
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(7)

    # --- kitchen backdrop: warm wall, arched window, tiled floor ----------
    for y in range(0, 760, 4):
        t = y / 760
        d.rectangle(sc(0, y, 1024, y + 4),
                    fill=(255 - int(14 * t), 243 - int(26 * t), 222 - int(40 * t)))
    d.rounded_rectangle(sc(96, 84, 356, 430), 130 * S, fill=(255, 252, 240),
                        outline=(214, 164, 110), width=10 * S)
    d.rounded_rectangle(sc(120, 108, 332, 406), 110 * S, fill=(186, 226, 238))
    d.ellipse(sc(238, 140, 316, 218), fill=(255, 214, 110))          # sun
    d.polygon([sc(120, 406), sc(120, 320), sc(210, 262), sc(300, 330), sc(332, 300),
               sc(332, 406)], fill=(150, 198, 168))                    # hills
    d.line([sc(226, 112), sc(226, 402)], fill=(255, 252, 240), width=12 * S)
    d.line([sc(124, 258), sc(328, 258)], fill=(255, 252, 240), width=12 * S)
    # hanging pans, kept quiet on the right
    for cx, r in ((806, 46), (916, 36)):
        d.line([sc(cx, 60), sc(cx, 128)], fill=(150, 110, 80), width=6 * S)
        d.ellipse(sc(cx - r, 128, cx + r, 128 + 2 * r), fill=(96, 116, 128))
        d.ellipse(sc(cx - r + 12, 140, cx + r - 12, 116 + 2 * r), fill=(128, 150, 162))
    # shelf with jars
    d.rectangle(sc(700, 330, 968, 348), fill=(190, 138, 92))
    for x, h, c in ((726, 74, (232, 150, 110)), (792, 96, (150, 196, 178)),
                    (862, 64, (244, 196, 120))):
        d.rounded_rectangle(sc(x, 330 - h, x + 48, 330), 10 * S, fill=c)
        d.rectangle(sc(x + 6, 322 - h, x + 42, 332 - h), fill=(120, 84, 60))
    # floor + rug
    d.rectangle(sc(0, 760, 1024, 1024), fill=(226, 178, 132))
    for x in range(-200, 1100, 170):
        d.line([sc(x, 1024), sc(x + 130, 760)], fill=(205, 155, 108), width=5 * S)
    d.line([sc(0, 760), sc(1024, 760)], fill=(198, 146, 100), width=6 * S)
    d.ellipse(sc(196, 838, 848, 992), fill=(216, 110, 96))
    d.ellipse(sc(240, 856, 804, 974), outline=(255, 226, 190), width=7 * S)

    # --- flour spill the robot is slipping in ------------------------------
    d.polygon(blob(560, 928, 300, 46, 0.16, 3), fill=(255, 253, 246))
    d.polygon(blob(300, 900, 120, 30, 0.2, 5), fill=(255, 253, 246))
    for _ in range(46):
        x, y = rnd.uniform(180, 900), rnd.uniform(852, 972)
        r = rnd.uniform(2, 7)
        d.ellipse(sc(x - r, y - r / 2, x + r, y + r / 2), fill=(255, 255, 252))

    # --- the lopsided loaf, held high --------------------------------------
    loaf = blob(512, 268, 300, 168, 0.055, 11, tilt=-0.07)
    d.polygon([(x + 10 * S, y + 16 * S) for x, y in loaf], fill=(196, 124, 62))
    d.polygon(loaf, fill=(222, 152, 76))
    d.polygon(blob(470, 216, 236, 104, 0.05, 12, tilt=-0.07), fill=(238, 178, 98))
    # one side bulges far more than the other: the joke in the silhouette
    d.polygon(blob(742, 300, 108, 92, 0.06, 13), fill=(228, 160, 82))
    d.polygon(blob(716, 272, 76, 58, 0.05, 14), fill=(242, 188, 110))
    for i, (x, y) in enumerate(((356, 196), (472, 168), (588, 190))):
        d.arc(sc(x - 62, y - 34, x + 62, y + 44), 200, 345,
              fill=(255, 240, 210), width=17 * S)                     # scores
        d.arc(sc(x - 62, y - 26, x + 62, y + 52), 205, 340,
              fill=(178, 106, 50), width=6 * S)
    for _ in range(60):                                               # flour dusting
        x, y = rnd.gauss(512, 190), rnd.gauss(240, 80)
        if 250 < x < 800 and 120 < y < 400:
            r = rnd.uniform(2, 6)
            d.ellipse(sc(x - r, y - r, x + r, y + r), fill=(255, 248, 232, 200))
    for cx, cy, r in ((330, 92, 17), (512, 62, 21), (700, 96, 15)):
        heart(d, cx, cy, r, (238, 120, 110, 235))                     # steam hearts

    # --- robot: arms straining up to the loaf -------------------------------
    teal, dark, cream = (94, 184, 178), (52, 96, 104), (255, 248, 232)
    limb(d, [(430, 612), (356, 500), (330, 402)], 44, teal)
    limb(d, [(596, 612), (676, 508), (700, 408)], 44, teal)
    for cx, cy in ((330, 396), (702, 402)):                           # oven mitts
        d.ellipse(sc(cx - 44, cy - 40, cx + 44, cy + 44), fill=(232, 110, 96))
        d.ellipse(sc(cx - 44, cy - 40, cx + 44, cy + 44),
                  outline=(196, 80, 68), width=6 * S)
        d.ellipse(sc(cx - 20, cy - 22, cx + 20, cy + 18), fill=(244, 140, 124))
    # legs: knees buckling, right foot sliding away in the flour
    limb(d, [(468, 788), (442, 852), (452, 908)], 40, dark)
    limb(d, [(562, 788), (630, 838), (706, 884)], 40, dark)
    d.rounded_rectangle(sc(404, 900, 506, 940), 20 * S, fill=(232, 110, 96))
    d.rounded_rectangle(sc(664, 872, 772, 910), 20 * S, fill=(232, 110, 96))
    for i in range(3):                                                # slip marks
        d.arc(sc(596 + i * 34, 886 + i * 8, 668 + i * 34, 926 + i * 8),
              300, 40, fill=(255, 255, 255), width=6 * S)
    # body with apron
    d.rounded_rectangle(sc(398, 566, 628, 806), 86 * S, fill=teal)
    d.rounded_rectangle(sc(398, 566, 628, 806), 86 * S, outline=dark, width=7 * S)
    d.polygon([sc(446, 612), sc(580, 612), sc(606, 796), sc(420, 796)], fill=cream)
    d.line([sc(446, 612), sc(580, 612)], fill=(232, 110, 96), width=12 * S)
    heart(d, 513, 686, 30, (238, 120, 110))
    d.rounded_rectangle(sc(468, 736, 558, 782), 12 * S,
                        outline=(214, 196, 168), width=6 * S)         # apron pocket
    # head: big screen face, eyes up at the loaf, proud grin
    d.rounded_rectangle(sc(372, 400, 654, 592), 92 * S, fill=(255, 251, 240))
    d.rounded_rectangle(sc(372, 400, 654, 592), 92 * S, outline=dark, width=7 * S)
    d.rounded_rectangle(sc(398, 424, 628, 566), 70 * S, fill=(43, 62, 74))
    for cx in (466, 560):                                             # eyes
        d.ellipse(sc(cx - 34, 452, cx + 34, 524), fill=(255, 255, 255))
        d.ellipse(sc(cx - 15, 452, cx + 21, 494), fill=(38, 48, 58))
        d.ellipse(sc(cx - 6, 456, cx + 8, 472), fill=(255, 255, 255))
    d.arc(sc(472, 492, 554, 566), 15, 165, fill=(255, 214, 140), width=11 * S)
    for cx in (428, 598):                                             # cheeks
        d.ellipse(sc(cx - 26, 508, cx + 26, 540), fill=(244, 140, 130, 220))
    # flour handprint on the face + dusting everywhere
    for dx, dy, r in ((0, 0, 17), (-22, -20, 8), (-8, -28, 8), (8, -28, 8), (22, -18, 8)):
        d.ellipse(sc(596 + dx - r, 452 + dy - r, 596 + dx + r, 452 + dy + r),
                  fill=(255, 253, 246, 235))
    for _ in range(70):
        x, y = rnd.gauss(513, 130), rnd.gauss(620, 150)
        if 380 < x < 650 and 410 < y < 800:
            r = rnd.uniform(2, 7)
            d.ellipse(sc(x - r, y - r, x + r, y + r), fill=(255, 255, 250, 215))
    # chef hat sliding off one side, antenna poking out
    limb(d, [(513, 404), (513, 366)], 10, dark)
    d.ellipse(sc(496, 338, 530, 372), fill=(255, 196, 86))
    hat = Image.new("RGBA", (340 * S, 200 * S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hat)
    for cx, cy, r in ((90, 110, 62), (170, 78, 76), (252, 108, 60)):
        hd.ellipse(sc(cx - r, cy - r, cx + r, cy + r), fill=(255, 253, 248))
    hd.rounded_rectangle(sc(52, 118, 292, 176), 24 * S, fill=(255, 253, 248))
    hd.rounded_rectangle(sc(52, 118, 292, 176), 24 * S,
                         outline=(222, 208, 188), width=6 * S)
    img.paste(hat.rotate(16, resample=Image.BICUBIC, expand=True),
              (330 * S, 238 * S), hat.rotate(16, resample=Image.BICUBIC, expand=True))
    d = ImageDraw.Draw(img, "RGBA")

    # --- props: tipped flour sack and a chalkboard sign ---------------------
    d.polygon([sc(108, 806), sc(232, 806), sc(252, 934), sc(88, 934)],
              fill=(244, 228, 198))
    d.polygon([sc(108, 806), sc(232, 806), sc(240, 856), sc(100, 856)],
              fill=(232, 110, 96))
    d.text(sc(170, 886), "FLOUR", font=font(30), fill=(150, 104, 66), anchor="mm")
    d.polygon(blob(268, 936, 66, 20, 0.2, 21), fill=(255, 253, 246))
    d.rounded_rectangle(sc(796, 700, 966, 852), 14 * S, fill=(74, 92, 88),
                        outline=(160, 112, 74), width=10 * S)
    d.text(sc(881, 752), "LOAF", font=font(44), fill=(255, 248, 232), anchor="mm")
    d.text(sc(881, 806), "No. 1!", font=font(44), fill=(255, 214, 140), anchor="mm")
    limb(d, [(830, 852), (812, 934)], 14, (160, 112, 74))
    limb(d, [(932, 852), (950, 934)], 14, (160, 112, 74))

    img = img.resize((1024, 1024), Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        out = "entry.png"
    img.save(out, optimize=True)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
