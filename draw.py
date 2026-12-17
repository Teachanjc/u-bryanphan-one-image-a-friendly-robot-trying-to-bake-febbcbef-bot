import math
import struct
import zlib

W = 1024
H = 1024


def mix(a, b, t):
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def dot(self, x, y, c, a=255):
        if x < 0 or x >= W or y < 0 or y >= H:
            return
        i = (y * W + x) * 3
        if a >= 255:
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]
        else:
            self.px[i] = (c[0] * a + self.px[i] * (255 - a)) // 255
            self.px[i + 1] = (c[1] * a + self.px[i + 1] * (255 - a)) // 255
            self.px[i + 2] = (c[2] * a + self.px[i + 2] * (255 - a)) // 255

    def hline(self, x0, x1, y, c, a=255):
        if y < 0 or y >= H:
            return
        if x0 > x1:
            x0, x1 = x1, x0
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        for x in range(x0, x1 + 1):
            self.dot(x, y, c, a)

    def rect(self, x0, y0, x1, y1, c, a=255):
        for y in range(max(0, y0), min(H, y1 + 1)):
            self.hline(x0, x1, y, c, a)

    def vgrad(self, y0, y1, c0, c1):
        for y in range(max(0, y0), min(H, y1 + 1)):
            t = (y - y0) / max(1, y1 - y0)
            self.hline(0, W - 1, y, mix(c0, c1, t))

    def ellipse(self, cx, cy, rx, ry, c, a=255):
        if rx <= 0 or ry <= 0:
            return
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            s = 1.0 - dy * dy
            if s < 0:
                continue
            dx = rx * math.sqrt(s)
            self.hline(int(cx - dx), int(cx + dx), y, c, a)

    def circle(self, cx, cy, r, c, a=255):
        self.ellipse(cx, cy, r, r, c, a)

    def rrect(self, x0, y0, x1, y1, r, c, a=255):
        self.rect(x0 + r, y0, x1 - r, y1, c, a)
        self.rect(x0, y0 + r, x1, y1 - r, c, a)
        self.circle(x0 + r, y0 + r, r, c, a)
        self.circle(x1 - r, y0 + r, r, c, a)
        self.circle(x0 + r, y1 - r, r, c, a)
        self.circle(x1 - r, y1 - r, r, c, a)

    def poly(self, pts, c, a=255):
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(min(ys), max(ys) + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(xs[i]), int(xs[i + 1]), y, c, a)

    def grow_poly(self, pts, d, c, a=255):
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        out = []
        for x, y in pts:
            vx = x - cx
            vy = y - cy
            L = math.hypot(vx, vy) or 1.0
            out.append((int(x + vx / L * d), int(y + vy / L * d)))
        self.poly(out, c, a)

    def line(self, x0, y0, x1, y1, w, c, a=255):
        d = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(d))
        for i in range(steps + 1):
            t = i / steps
            self.circle(
                int(x0 + (x1 - x0) * t),
                int(y0 + (y1 - y0) * t),
                w // 2,
                c,
                a,
            )

    def arc(self, cx, cy, rx, ry, a0, a1, w, c):
        n = max(8, int(abs(a1 - a0) * max(rx, ry) / 6))
        for i in range(n + 1):
            t = a0 + (a1 - a0) * i / n
            self.circle(
                int(cx + rx * math.cos(t)),
                int(cy + ry * math.sin(t)),
                w // 2,
                c,
            )


CREAM_TOP = (252, 236, 202)
CREAM_BOT = (246, 216, 166)
WOOD_TOP = (198, 142, 84)
WOOD_BOT = (166, 110, 60)
WOOD_DARK = (140, 90, 48)
TEAL = (104, 196, 186)
TEAL_DARK = (62, 148, 140)
TEAL_LIGHT = (168, 226, 218)
TEAL_PALE = (206, 240, 234)
METAL = (88, 120, 128)
CRUST_DARK = (146, 90, 32)
CRUST = (203, 140, 58)
CRUST_LIGHT = (232, 178, 96)
WHITE = (255, 255, 255)
FLOUR = (250, 246, 238)
INK = (42, 52, 58)
BLUSH = (244, 150, 140)
SUN = (255, 214, 120)


def draw_background(cv):
    cv.vgrad(0, 780, CREAM_TOP, CREAM_BOT)
    cv.vgrad(780, H - 1, WOOD_TOP, WOOD_BOT)
    cv.rect(0, 776, W - 1, 784, (226, 182, 120))
    for y in (862, 942):
        cv.rect(0, y, W - 1, y + 3, WOOD_DARK, 110)
    for x in (300, 700):
        cv.rect(x, 790, x + 3, H - 1, WOOD_DARK, 90)
    cv.poly([(60, 70), (330, 70), (330, 360), (60, 360)], (222, 196, 150))
    cv.rrect(72, 82, 318, 348, 10, (188, 220, 238))
    cv.circle(250, 150, 42, (255, 226, 140))
    cv.circle(250, 150, 30, (255, 240, 170))
    cv.rect(72, 200, 318, 210, (240, 244, 246))
    cv.rect(188, 82, 198, 348, (240, 244, 246))
    cv.poly([(330, 360), (560, 360), (760, 780), (420, 780)], (255, 246, 214), 46)
    cv.poly([(330, 360), (520, 360), (700, 780), (470, 780)], (255, 250, 226), 30)


def draw_flour_bag(cv):
    pts = [(96, 800), (84, 700), (110, 640), (150, 618), (196, 620), (232, 648), (252, 700), (244, 800)]
    cv.grow_poly(pts, 6, (196, 176, 148))
    cv.poly(pts, (240, 230, 210))
    cv.rect(96, 716, 244, 742, (198, 82, 66))
    cv.rect(96, 748, 244, 754, (198, 82, 66))
    cv.ellipse(170, 628, 46, 16, (226, 214, 190))
    cv.line(150, 620, 192, 620, 10, (210, 196, 170))


def draw_oven(cv):
    cv.rrect(776, 560, 984, 800, 18, (96, 104, 112))
    cv.rrect(788, 572, 972, 788, 12, (70, 78, 88))
    cv.rrect(812, 620, 948, 748, 10, (52, 58, 66))
    cv.rrect(828, 640, 932, 728, 8, (255, 176, 92))
    cv.rrect(844, 656, 916, 712, 6, (255, 214, 130))
    cv.rect(828, 676, 932, 682, (220, 140, 60))
    cv.rect(828, 700, 932, 706, (220, 140, 60))
    cv.circle(824, 596, 9, (200, 206, 212))
    cv.circle(852, 596, 9, (200, 206, 212))
    cv.rect(812, 748, 948, 758, (120, 128, 136))


def draw_rolling_pin(cv):
    cv.line(700, 856, 920, 830, 26, (214, 170, 110))
    cv.circle(700, 856, 13, (190, 146, 88))
    cv.circle(920, 830, 13, (190, 146, 88))
    cv.circle(686, 858, 8, (150, 110, 62))
    cv.circle(934, 828, 8, (150, 110, 62))


def draw_shadow(cv):
    cv.ellipse(512, 806, 138, 22, (120, 80, 40), 70)
    cv.ellipse(512, 802, 104, 16, (120, 80, 40), 60)


def draw_robot(cv):
    cv.rrect(452, 700, 486, 776, 10, TEAL_DARK)
    cv.rrect(538, 700, 572, 776, 10, TEAL_DARK)
    cv.ellipse(468, 776, 30, 16, TEAL_DARK)
    cv.ellipse(556, 776, 30, 16, TEAL_DARK)
    cv.ellipse(468, 772, 30, 14, TEAL)
    cv.ellipse(556, 772, 30, 14, TEAL)
    cv.line(452, 590, 406, 316, 40, TEAL_DARK)
    cv.line(572, 590, 618, 316, 40, TEAL_DARK)
    cv.line(452, 590, 406, 316, 30, TEAL)
    cv.line(572, 590, 618, 316, 30, TEAL)
    cv.rrect(424, 536, 600, 712, 34, TEAL_DARK)
    cv.rrect(430, 542, 594, 706, 30, TEAL)
    cv.rrect(452, 566, 572, 688, 22, TEAL_LIGHT)
    cv.rrect(478, 614, 546, 672, 12, TEAL_PALE)
    cv.circle(512, 630, 6, TEAL_DARK)
    cv.circle(512, 652, 6, TEAL_DARK)
    cv.circle(406, 486, 22, TEAL_DARK)
    cv.circle(618, 486, 22, TEAL_DARK)
    cv.circle(406, 486, 13, (255, 214, 120))
    cv.circle(618, 486, 13, (255, 214, 120))
    cv.ellipse(512, 478, 108, 98, TEAL_DARK)
    cv.ellipse(512, 478, 102, 92, TEAL)
    cv.ellipse(512, 496, 82, 66, TEAL_PALE)
    cv.ellipse(512, 492, 82, 62, TEAL_LIGHT)
    cv.ellipse(470, 466, 27, 33, WHITE)
    cv.ellipse(554, 466, 27, 33, WHITE)
    cv.ellipse(472, 452, 13, 17, INK)
    cv.ellipse(552, 452, 13, 17, INK)
    cv.circle(477, 446, 5, WHITE)
    cv.circle(557, 446, 5, WHITE)
    cv.arc(448, 440, 26, 12, math.pi * 1.15, math.pi * 1.85, 6, INK)
    cv.arc(532, 440, 26, 12, math.pi * 1.15, math.pi * 1.85, 6, INK)
    cv.ellipse(438, 512, 20, 12, BLUSH, 150)
    cv.ellipse(586, 512, 20, 12, BLUSH, 150)
    cv.arc(486, 512, 30, 18, math.pi * 0.15, math.pi * 0.85, 7, INK)
    cv.ellipse(470, 402, 20, 8, FLOUR, 220)
    cv.circle(540, 398, 6, FLOUR, 220)
    cv.circle(452, 556, 7, FLOUR, 220)
    cv.circle(566, 552, 6, FLOUR, 220)
    cv.circle(486, 560, 5, FLOUR, 220)


def draw_hat(cv):
    cv.rrect(436, 386, 588, 412, 10, WHITE)
    cv.circle(462, 372, 34, (244, 246, 248))
    cv.circle(512, 356, 40, WHITE)
    cv.circle(562, 372, 34, (244, 246, 248))
    cv.circle(512, 352, 34, WHITE)
    cv.circle(486, 330, 5, FLOUR, 230)
    cv.circle(528, 322, 6, FLOUR, 230)
    cv.circle(556, 344, 4, FLOUR, 230)


LOAF = [
    (358, 262), (368, 188), (408, 142), (468, 126),
    (528, 128), (584, 146), (628, 178), (660, 224),
    (674, 270), (662, 288), (618, 292), (520, 286),
    (436, 280), (388, 272),
]


def draw_loaf(cv):
    cv.grow_poly(LOAF, 9, CRUST_DARK)
    cv.poly(LOAF, CRUST)
    cv.ellipse(462, 176, 96, 34, CRUST_LIGHT, 120)
    cv.ellipse(606, 250, 48, 18, (178, 118, 44), 140)
    cv.line(408, 168, 462, 200, 11, (150, 96, 34))
    cv.line(478, 150, 530, 180, 11, (150, 96, 34))
    cv.line(548, 158, 596, 188, 11, (150, 96, 34))
    cv.circle(436, 146, 6, FLOUR, 230)
    cv.circle(500, 134, 7, FLOUR, 230)
    cv.circle(566, 150, 5, FLOUR, 230)
    cv.circle(616, 184, 6, FLOUR, 230)
    cv.circle(392, 200, 5, FLOUR, 230)


def draw_mitts(cv):
    cv.circle(404, 296, 32, (214, 196, 170))
    cv.circle(620, 296, 32, (214, 196, 170))
    cv.circle(404, 296, 28, WHITE)
    cv.circle(620, 296, 28, WHITE)
    cv.circle(388, 278, 11, WHITE)
    cv.circle(636, 278, 11, WHITE)
    cv.circle(418, 312, 5, FLOUR, 220)
    cv.circle(606, 312, 5, FLOUR, 220)


def draw_motes(cv):
    for x, y, r, a in (
        (300, 480, 5, 130), (340, 560, 4, 110), (700, 470, 6, 120),
        (730, 560, 4, 100), (250, 640, 5, 120), (760, 640, 5, 110),
        (640, 420, 4, 100), (380, 430, 4, 100),
    ):
        cv.circle(x, y, r, FLOUR, a)


def draw_flour_pile(cv):
    cv.ellipse(300, 800, 60, 12, FLOUR, 200)
    cv.ellipse(724, 800, 46, 10, FLOUR, 180)
    cv.circle(330, 790, 6, FLOUR, 200)
    cv.circle(700, 792, 5, FLOUR, 200)


def render():
    cv = Canvas()
    draw_background(cv)
    draw_flour_bag(cv)
    draw_oven(cv)
    draw_rolling_pin(cv)
    draw_shadow(cv)
    draw_robot(cv)
    draw_hat(cv)
    draw_loaf(cv)
    draw_mitts(cv)
    draw_motes(cv)
    draw_flour_pile(cv)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += cv.px[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        return (
            struct.pack(">I", len(data))
            + typ
            + data
            + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", comp)
        + chunk(b"IEND", b"")
    )
