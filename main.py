"""Loaf No. 1 - a tiny kitchen robot proudly holding its first sourdough.

Pure Python standard library only (no Pillow): a small software rasterizer
draws the scene at 2x and box-downscales to a 1024x1024 PNG written to
/output/entry.png (falling back to ./entry.png when /output is unwritable).
One clear comic idea: the lopsided loaf is nearly as big as the robot,
whose knees buckle and one foot slips in spilled flour, yet it beams.
"""
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = 1024 * S

# 5x7 bitmap glyphs for the few words the picture needs.
GLYPHS = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


class Canvas:
    """RGB pixel buffer with the handful of shapes this picture needs."""

    def __init__(self, w, h, color):
        self.w, self.h = w, h
        self.px = bytearray(bytes(color) * (w * h))

    def blend(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if len(color) == 4:
                a = color[3] / 255.0
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + color[k] * a)
            else:
                self.px[i:i + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, int(x0 * S)), min(self.w, int(x1 * S))
        for y in range(max(0, int(y0 * S)), min(self.h, int(y1 * S))):
            base = y * self.w * 3
            if len(color) == 4:
                for x in range(x0, x1):
                    self.blend(x, y, color)
            else:
                self.px[base + x0 * 3:base + x1 * 3] = bytes(color) * (x1 - x0)

    def ellipse(self, x0, y0, x1, y1, color):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(1.0, (x1 - x0) / 2), max(1.0, (y1 - y0) / 2)
        for yy in range(int(y0 * S), int(y1 * S) + 1):
            t = ((yy / S - cy) / ry) ** 2
            if t >= 1:
                continue
            half = rx * math.sqrt(1 - t)
            self.rect(cx - half, yy / S, cx + half, yy / S + 1 / S, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx - r, cy - r, cx + r, cy + r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
            y = yy / S
            nodes = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) / (y2 - y1) * (x2 - x1))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.rect(a, y, b, y + 1 / S, color)

    def line(self, pts, width, color):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
            for i in range(steps + 1):
                self.circle(x1 + (x2 - x1) * i / steps,
                            y1 + (y2 - y1) * i / steps, width / 2, color)

    def arc(self, x0, y0, x1, y1, start, end, width, color):
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        steps = max(8, int(abs(end - start) * 2))
        for i in range(steps + 1):
            t = math.radians(start + (end - start) * i / steps)
            self.circle(cx + rx * math.cos(t), cy + ry * math.sin(t), width / 2, color)

    def rounded(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def text(self, cx, cy, word, size, color):
        unit = size / 7.0
        total = len(word) * 6 * unit - unit
        x = cx - total / 2
        for ch in word:
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for row, line in enumerate(glyph):
                for col, bit in enumerate(line):
                    if bit == "1":
                        self.rect(x + col * unit, cy - size / 2 + row * unit,
                                  x + (col + 1) * unit, cy - size / 2 + (row + 1) * unit,
                                  color)
            x += 6 * unit

    def downscale(self):
        """Box-filter 2x -> 1x, returning (size, rgb bytes)."""
        out_w, out_h = self.w // S, self.h // S
        out = bytearray(out_w * out_h * 3)
        for y in range(out_h):
            for x in range(out_w):
                acc = [0, 0, 0]
                for dy in range(S):
                    base = ((y * S + dy) * self.w + x * S) * 3
                    for dx in range(S):
                        i = base + dx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                j = (y * out_w + x) * 3
                n = S * S
                out[j:j + 3] = bytes((acc[0] // n, acc[1] // n, acc[2] // n))
        return out_w, out_h, bytes(out)


def write_png(path, w, h, rgb):
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))
    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def blob(cx, cy, rx, ry, wobble, seed, tilt=0.0):
    """Closed lumpy ellipse outline, for the lopsided loaf and flour piles."""
    rnd = random.Random(seed)
    bumps = [rnd.uniform(-wobble, wobble) for _ in range(9)]
    pts = []
    for i in range(140):
        t = i / 140 * 2 * math.pi
        k = 1 + sum(b * math.cos((j + 2) * t + j) for j, b in enumerate(bumps)) / 3
        x, y = rx * k * math.cos(t), ry * k * math.sin(t)
        pts.append((cx + x * math.cos(tilt) - y * math.sin(tilt),
                    cy + x * math.sin(tilt) + y * math.cos(tilt)))
    return pts


def heart(d, cx, cy, r, color):
    d.ellipse(cx - r, cy - r * 0.7, cx, cy + r * 0.3, color)
    d.ellipse(cx, cy - r * 0.7, cx + r, cy + r * 0.3, color)
    d.polygon([(cx - r * 0.92, cy), (cx + r * 0.92, cy), (cx, cy + r * 1.25)], color)


def limb(d, pts, width, color):
    d.line(pts, width, color)


def main():
    d = Canvas(W, W, (255, 243, 222))
    rnd = random.Random(7)

    # --- kitchen backdrop: warm wall, arched window, tiled floor ----------
    for y in range(0, 760, 4):
        t = y / 760
        d.rect(0, y, 1024, y + 4,
               (255 - int(14 * t), 243 - int(26 * t), 222 - int(40 * t)))
    d.rounded(96, 84, 356, 430, 110, (214, 164, 110))
    d.rounded(108, 96, 344, 418, 100, (255, 252, 240))
    d.rounded(120, 108, 332, 406, 92, (186, 226, 238))
    d.ellipse(238, 140, 316, 218, (255, 214, 110))                    # sun
    d.polygon([(124, 402), (124, 320), (210, 262), (300, 330), (328, 300),
               (328, 402)], (150, 198, 168))                          # hills
    d.line([(226, 112), (226, 402)], 12, (255, 252, 240))
    d.line([(124, 258), (328, 258)], 12, (255, 252, 240))
    for cx, r in ((806, 46), (916, 36)):                              # pans
        d.line([(cx, 60), (cx, 128)], 6, (150, 110, 80))
        d.ellipse(cx - r, 128, cx + r, 128 + 2 * r, (96, 116, 128))
        d.ellipse(cx - r + 12, 140, cx + r - 12, 116 + 2 * r, (128, 150, 162))
    d.rect(700, 330, 968, 348, (190, 138, 92))                         # shelf
    for x, h, c in ((726, 74, (232, 150, 110)), (792, 96, (150, 196, 178)),
                    (862, 64, (244, 196, 120))):
        d.rounded(x, 330 - h, x + 48, 330, 10, c)
        d.rect(x + 6, 322 - h, x + 42, 332 - h, (120, 84, 60))
    d.rect(0, 760, 1024, 1024, (226, 178, 132))                       # floor
    for x in range(-200, 1100, 170):
        d.line([(x, 1024), (x + 130, 760)], 5, (205, 155, 108))
    d.line([(0, 760), (1024, 760)], 6, (198, 146, 100))
    d.ellipse(196, 838, 848, 992, (216, 110, 96))                     # rug
    d.arc(240, 856, 804, 974, 0, 360, 7, (255, 226, 190))

    # --- flour spill the robot is slipping in ------------------------------
    d.polygon(blob(560, 928, 300, 46, 0.16, 3), (255, 253, 246))
    d.polygon(blob(300, 900, 120, 30, 0.2, 5), (255, 253, 246))
    for _ in range(46):
        x, y = rnd.uniform(180, 900), rnd.uniform(852, 972)
        r = rnd.uniform(2, 7)
        d.ellipse(x - r, y - r / 2, x + r, y + r / 2, (255, 255, 252))

    # --- the lopsided loaf, held high --------------------------------------
    loaf = blob(512, 268, 300, 168, 0.055, 11, tilt=-0.07)
    d.polygon([(x + 10, y + 16) for x, y in loaf], (196, 124, 62))
    d.polygon(loaf, (222, 152, 76))
    d.polygon(blob(470, 216, 236, 104, 0.05, 12, tilt=-0.07), (238, 178, 98))
    d.polygon(blob(742, 300, 108, 92, 0.06, 13), (228, 160, 82))      # big bulge
    d.polygon(blob(716, 272, 76, 58, 0.05, 14), (242, 188, 110))
    for x, y in ((356, 196), (472, 168), (588, 190)):                 # scores
        d.arc(x - 62, y - 34, x + 62, y + 44, 200, 345, 17, (255, 240, 210))
        d.arc(x - 62, y - 26, x + 62, y + 52, 205, 340, 6, (178, 106, 50))
    for _ in range(60):                                               # flour dust
        x, y = rnd.gauss(512, 190), rnd.gauss(240, 80)
        if 250 < x < 800 and 120 < y < 400:
            r = rnd.uniform(2, 6)
            d.ellipse(x - r, y - r, x + r, y + r, (255, 248, 232, 200))
    for cx, cy, r in ((330, 92, 17), (512, 62, 21), (700, 96, 15)):
        heart(d, cx, cy, r, (238, 120, 110, 235))                     # steam hearts

    # --- robot: arms straining up to the loaf -------------------------------
    teal, dark, cream = (94, 184, 178), (52, 96, 104), (255, 248, 232)
    limb(d, [(430, 612), (356, 500), (330, 402)], 44, teal)
    limb(d, [(596, 612), (676, 508), (700, 408)], 44, teal)
    for cx, cy in ((330, 396), (702, 402)):                           # oven mitts
        d.ellipse(cx - 44, cy - 40, cx + 44, cy + 44, (196, 80, 68))
        d.ellipse(cx - 38, cy - 34, cx + 38, cy + 38, (232, 110, 96))
        d.ellipse(cx - 20, cy - 22, cx + 20, cy + 18, (244, 140, 124))
    limb(d, [(468, 788), (442, 852), (452, 908)], 40, dark)           # buckling legs
    limb(d, [(562, 788), (630, 838), (706, 884)], 40, dark)
    d.rounded(404, 900, 506, 940, 20, (232, 110, 96))                 # shoes
    d.rounded(664, 872, 772, 910, 20, (232, 110, 96))
    for i in range(3):                                                # slip marks
        d.arc(596 + i * 34, 886 + i * 8, 668 + i * 34, 926 + i * 8,
              300, 400, 6, (255, 255, 255))
    d.rounded(398, 566, 628, 806, 86, dark)                           # body
    d.rounded(405, 573, 621, 799, 80, teal)
    d.polygon([(446, 612), (580, 612), (606, 796), (420, 796)], cream)  # apron
    d.line([(446, 612), (580, 612)], 12, (232, 110, 96))
    heart(d, 513, 686, 30, (238, 120, 110))
    d.rounded(468, 736, 558, 782, 12, (214, 196, 168))                # pocket
    d.rounded(474, 742, 552, 776, 9, cream)
    d.rounded(372, 400, 654, 592, 92, dark)                           # head
    d.rounded(379, 407, 647, 585, 86, (255, 251, 240))
    d.rounded(398, 424, 628, 566, 70, (43, 62, 74))                   # screen face
    for cx in (466, 560):                                             # eyes up
        d.ellipse(cx - 34, 452, cx + 34, 524, (255, 255, 255))
        d.ellipse(cx - 15, 452, cx + 21, 494, (38, 48, 58))
        d.ellipse(cx - 6, 456, cx + 8, 472, (255, 255, 255))
    d.arc(472, 492, 554, 566, 15, 165, 11, (255, 214, 140))           # proud grin
    for cx in (428, 598):                                             # cheeks
        d.ellipse(cx - 26, 508, cx + 26, 540, (244, 140, 130, 220))
    for dx, dy, r in ((0, 0, 17), (-22, -20, 8), (-8, -28, 8),
                      (8, -28, 8), (22, -18, 8)):                    # flour handprint
        d.ellipse(596 + dx - r, 452 + dy - r, 596 + dx + r, 452 + dy + r,
                  (255, 253, 246, 235))
    for _ in range(70):                                               # dusting
        x, y = rnd.gauss(513, 130), rnd.gauss(620, 150)
        if 380 < x < 650 and 410 < y < 800:
            r = rnd.uniform(2, 7)
            d.ellipse(x - r, y - r, x + r, y + r, (255, 255, 250, 215))
    limb(d, [(513, 404), (513, 366)], 10, dark)                       # antenna
    d.ellipse(496, 338, 530, 372, (255, 196, 86))
    # chef hat sliding off one side (drawn tilted, puff by puff)
    for cx, cy, r in ((452, 352, 58), (528, 322, 72), (604, 348, 56)):
        d.ellipse(cx - r, cy - r, cx + r, cy + r, (222, 208, 188))
        d.ellipse(cx - r + 5, cy - r + 5, cx + r - 5, cy + r - 5, (255, 253, 248))
    d.polygon([(420, 372), (644, 330), (652, 384), (428, 426)], (222, 208, 188))
    d.polygon([(426, 370), (640, 330), (646, 378), (434, 418)], (255, 253, 248))

    # --- props: tipped flour sack and a chalkboard sign ---------------------
    d.polygon([(108, 806), (232, 806), (252, 934), (88, 934)], (244, 228, 198))
    d.polygon([(108, 806), (232, 806), (240, 856), (100, 856)], (232, 110, 96))
    d.text(170, 892, "FLOUR", 30, (150, 104, 66))
    d.polygon(blob(268, 936, 66, 20, 0.2, 21), (255, 253, 246))
    limb(d, [(830, 852), (812, 934)], 14, (160, 112, 74))
    limb(d, [(932, 852), (950, 934)], 14, (160, 112, 74))
    d.rounded(796, 700, 966, 852, 14, (160, 112, 74))
    d.rounded(806, 710, 956, 842, 10, (74, 92, 88))
    d.text(881, 756, "LOAF", 44, (255, 248, 232))
    d.text(881, 812, "No. 1!", 28, (255, 214, 140))

    w, h, rgb = d.downscale()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out, w, h, rgb)
    except OSError:
        out = "entry.png"
        size = write_png(out, w, h, rgb)
    print("wrote", out, size, "bytes")


if __name__ == "__main__":
    main()
