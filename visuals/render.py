"""8workouts looping MP4: gold engraving on dark red, animated by code (no AI video credits).

render(subject, seed, out_path, gif_path=None)
subject = {"figure": "ring-sparring", "title": "WHO WINS?", "subtitle": "BOXING vs MUAY THAI"}
All text is drawn here with real fonts (never by the image model). All motion is periodic,
so the clip loops without a jump.
"""
import math
import os
import random
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
FPS = 30
SECONDS = 8
N = FPS * SECONDS
CRF = 21

HERE = os.path.dirname(__file__)
FIG_DIR = os.path.join(HERE, "figures")
# per-figure cut-off of the grey background (share of pixels treated as background)
FIG_CUT = {"fighter-kick": 0.8, "emblem-gloves": 0.66}
SANS = os.path.join(HERE, "fonts", "DejaVuSans.ttf")
SANS_B = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
ANTON = os.path.join(HERE, "fonts", "Anton-Regular.ttf")

GOLD = (224, 178, 82)
GOLD_HI = (255, 228, 150)
CREAM = (246, 226, 196)
RED_IN = (118, 16, 22)
RED_OUT = (24, 3, 6)


def _font(path, size):
    if not os.path.exists(path):
        path = SANS
    return ImageFont.truetype(path, size)


def _spaced(d, cx, y, text, font, fill, spacing):
    ws = [d.textlength(c, font=font) for c in text]
    x = cx - (sum(ws) + spacing * (len(text) - 1)) / 2
    for c, w in zip(text, ws):
        d.text((x, y), c, font=font, fill=fill)
        x += w + spacing


def _bolt(cx, cy, s):
    p = [(0.15, -1), (-0.45, 0.1), (-0.05, 0.1), (-0.2, 1), (0.45, -0.15), (0.05, -0.15), (0.3, -1)]
    return [(cx + x * s, cy + y * s) for x, y in p]


def _star(cx, cy, r, n=8, inner=0.42, rot=0.0):
    pts = []
    for k in range(2 * n):
        rad = r if k % 2 == 0 else r * inner
        a = rot - math.pi / 2 + math.pi * k / n
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


class Scene:
    def __init__(self, subject, seed):
        self.s = subject
        r = self.rng = random.Random(seed)
        self.cx, self.cy = W / 2, 560
        self.bg = self._background()
        self.fig, self.spark = self._figure()
        # embers rising from the bottom, each crosses once per loop
        self.embers = [(r.uniform(60, W - 60), r.random(), r.uniform(0.35, 0.8), r.uniform(1.5, 4.5),
                        r.uniform(20, 70), r.random()) for _ in range(r.randint(55, 75))]
        # ring of small symbols orbiting the figure
        self.orbit = [(k / 12, r.choice(["bolt", "star", "diamond"])) for k in range(12)]
        self.orbit_r = r.choice([455, 470, 485])
        self.spin = r.choice([-1, 1])
        self.hits = sorted(r.sample([0.18, 0.31, 0.47, 0.62, 0.79, 0.9], 3))   # impact moments
        self.hit_pts = [(self.cx + r.uniform(-150, 150), self.cy + r.uniform(-180, 40)) for _ in self.hits]
        self.text = self._text()

    def _background(self):
        r = self.rng
        bg = Image.new("RGB", (W, H))
        px = bg.load()
        gx, gy = self.cx + r.uniform(-80, 80), self.cy - 120
        maxd = math.hypot(W, H) * 0.6
        for y in range(H):
            for x in range(0, W, 2):
                t = min(1.0, math.hypot(x - gx, y - gy) / maxd) ** 1.25
                c = tuple(int(RED_IN[i] * (1 - t) + RED_OUT[i] * t) for i in range(3))
                px[x, y] = c
                px[min(W - 1, x + 1), y] = c
        bg = bg.convert("RGBA")
        o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(o)
        # ring ropes in perspective at the bottom + octagon frame
        for k, yy in enumerate((1000, 1040, 1080)):
            d.line([(0, yy + k * 6), (W, yy - k * 6)], fill=GOLD + (60,), width=3)
        for rad, a in ((self.rng.choice([420, 430]), 70), (448, 40)):
            pts = [(self.cx + rad * math.cos(math.pi / 8 + k * math.pi / 4), self.cy + rad * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
            d.polygon(pts, outline=GOLD + (a,), width=2)
        m = 30
        d.rectangle([m, m, W - m, H - m], outline=GOLD + (90,), width=2)
        d.rectangle([m + 9, m + 9, W - m - 9, H - m - 9], outline=GOLD + (45,), width=1)
        for x, y in ((m + 9, m + 9), (W - m - 9, m + 9), (m + 9, H - m - 9), (W - m - 9, H - m - 9)):
            d.polygon(_star(x, y, 14, 4, 0.35), fill=GOLD + (200,))
        bg.alpha_composite(o)
        return bg

    def _figure(self):
        src = Image.open(os.path.join(FIG_DIR, self.s["figure"] + ".png")).convert("L")
        m = int(src.width * 0.03)
        src = src.crop((m, m, src.width - m, src.height - m))
        src = src.resize((src.width // 2, src.height // 2), Image.LANCZOS)
        # background level = a high percentile of the whole picture, so grey hatching drops out
        hist = src.histogram()
        total, acc, bg = sum(hist), 0, 0
        for v, c in enumerate(hist):
            acc += c
            if acc >= total * self.s.get("cut", FIG_CUT.get(self.s["figure"], 0.62)):
                bg = v
                break
        src = src.point(lambda v: max(0, min(255, int((v - bg) * 255 / max(1, 255 - bg)))))
        box_w, box_h = 760, 820
        sc = min(box_w / src.width, box_h / src.height)
        src = src.resize((int(src.width * sc), int(src.height * sc)), Image.LANCZOS)
        ox, oy = int(self.cx - src.width / 2), int(self.cy - src.height / 2)
        base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        spark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd, sd = ImageDraw.Draw(base), ImageDraw.Draw(spark)
        # vignette so the figure melts into the background (no hard rectangle)
        px = src.load()
        step = 3
        for y in range(0, src.height, step):
            for x in range(0, src.width, step):
                dx = (x / src.width - 0.5) * 2
                dy = (y / src.height - 0.5) * 2
                fall = max(0.0, 1 - max(0.0, math.hypot(dx * 0.95, dy * 0.85) - 0.62) / 0.38)
                v = px[x, y] / 255 * fall
                if v < 0.2:
                    continue
                rr = 0.4 + 1.1 * v
                X, Y = ox + x + (step / 2 if (y // step) % 2 else 0), oy + y
                col = tuple(int(GOLD[i] * (1 - v) + GOLD_HI[i] * v) for i in range(3))
                bd.ellipse([X - rr, Y - rr, X + rr, Y + rr], fill=col + (int(60 + 195 * v ** 1.5),))
                if v > 0.75 and self.rng.random() < 0.04:
                    sd.ellipse([X - rr * 2.5, Y - rr * 2.5, X + rr * 2.5, Y + rr * 2.5], fill=GOLD_HI + (210,))
        return base, spark.filter(ImageFilter.GaussianBlur(3))

    def _text(self):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        title = self.s["title"].upper()
        size = 124 if len(title) <= 10 else (100 if len(title) <= 14 else 80)
        ty = 1080
        f = _font(ANTON, size)
        # dark plate behind the title for legibility
        _spaced(d, W / 2 + 4, ty + 5, title, f, (0, 0, 0, 160), size * 0.08)
        _spaced(d, W / 2, ty, title, f, GOLD_HI + (255,), size * 0.08)
        if self.s.get("subtitle"):
            _spaced(d, W / 2, ty + size * 1.32, self.s["subtitle"].upper(), _font(SANS, 30), CREAM + (235,), 6)
        _spaced(d, W / 2, 62, "8WORKOUTS", _font(SANS_B, 24), GOLD + (200,), 9)
        return lay

    def frame(self, i):
        p = i / N
        img = self.bg.copy()
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(glow)
        sharp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        s = ImageDraw.Draw(sharp)

        # sweeping spotlight
        a = math.sin(2 * math.pi * p) * 0.35
        top = (self.cx + math.sin(a) * 900, -200)
        g.polygon([top, (self.cx - 360 + 300 * math.sin(a), 1050), (self.cx + 360 + 300 * math.sin(a), 1050)],
                  fill=(255, 210, 140, 22))

        # impact: short punch-in of the figure + shockwave + flash
        kick = 0.0
        for t0, (hx, hy) in zip(self.hits, self.hit_pts):
            q = (p - t0) % 1.0
            if q < 0.06:
                e = q / 0.06
                kick = max(kick, math.sin(math.pi * e))
                for k in range(3):
                    rr = 30 + 260 * e + k * 26
                    al = int(220 * (1 - e) * (1 - k * 0.3))
                    s.ellipse([hx - rr, hy - rr, hx + rr, hy + rr], outline=GOLD_HI + (al,), width=4 - k)
                g.ellipse([hx - 90, hy - 90, hx + 90, hy + 90], fill=GOLD_HI + (int(160 * (1 - e)),))
                for k in range(10):
                    ang = 2 * math.pi * k / 10 + t0 * 7
                    r0, r1 = 40 + 120 * e, 90 + 220 * e
                    s.line([(hx + r0 * math.cos(ang), hy + r0 * math.sin(ang)), (hx + r1 * math.cos(ang), hy + r1 * math.sin(ang))],
                           fill=GOLD_HI + (int(230 * (1 - e)),), width=3)
        sc = 1 + 0.035 * kick
        breathe = 0.5 + 0.5 * math.sin(2 * math.pi * 2 * p)
        fig = self.fig
        if sc != 1:
            fw, fh = int(W * sc), int(H * sc)
            fig = fig.resize((fw, fh), Image.BILINEAR).crop(((fw - W) // 2, (fh - H) // 2, (fw - W) // 2 + W, (fh - H) // 2 + H))
        dx = int(6 * kick * self.rng.choice([-1, 1])) if kick else 0
        img.alpha_composite(fig, (dx, 0)) if dx >= 0 else img.alpha_composite(fig.crop((-dx, 0, W, H)), (0, 0))
        img.alpha_composite(Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), self.spark, breathe))

        # orbiting symbols
        for k, (ph, kind) in enumerate(self.orbit):
            ang = 2 * math.pi * (ph + self.spin * p / 4)
            x, y = self.cx + self.orbit_r * math.cos(ang), self.cy + self.orbit_r * 1.02 * math.sin(ang)
            if y > 1000 or (y < 120 and abs(x - self.cx) < 200):
                continue
            tw = 0.55 + 0.45 * math.sin(2 * math.pi * (2 * p + ph))
            col = GOLD_HI + (int(150 + 100 * tw),)
            if kind == "bolt":
                s.polygon(_bolt(x, y, 17), fill=col)
            elif kind == "star":
                s.polygon(_star(x, y, 13, 5, 0.45, ang), fill=col)
            else:
                s.polygon([(x, y - 11), (x + 8, y), (x, y + 11), (x - 8, y)], fill=col)
            g.ellipse([x - 22, y - 22, x + 22, y + 22], fill=GOLD + (int(70 * tw),))

        # rising embers
        for x0, t0, dur, rad, sway, ph in self.embers:
            t = (p - t0) % 1.0
            if t > dur:
                continue
            q = t / dur
            y = 1290 - q * 1250
            x = x0 + sway * math.sin(2 * math.pi * (q * 2 + ph))
            al = int(255 * math.sin(math.pi * q))
            s.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(255, 200, 120, al))
            g.ellipse([x - rad * 3, y - rad * 3, x + rad * 3, y + rad * 3], fill=(255, 140, 60, int(al * 0.5)))

        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(8)))
        img.alpha_composite(sharp)
        img.alpha_composite(self.text)
        return img.convert("RGB")


def _ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def render(subject, seed, out_path, gif_path=None):
    scene = Scene(subject, seed)
    ff = _ffmpeg()
    cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(CRF), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(N):
        proc.stdin.write(scene.frame(i).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    if gif_path:
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", out_path, "-vf",
                        "fps=15,scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse",
                        "-loop", "0", gif_path], check=True)
    return out_path


def figures():
    return sorted(f[:-4] for f in os.listdir(FIG_DIR) if f.endswith(".png"))


def still(subject, seed, out_path):
    """One frame (no impact flash) saved as JPEG: the picture for question posts."""
    scene = Scene(subject, seed)
    for i in range(N // 10, N):
        p = i / N
        if all((p - t0) % 1.0 >= 0.08 for t0 in scene.hits):
            break
    scene.frame(i).save(out_path, "JPEG", quality=90, optimize=True)
    return out_path
