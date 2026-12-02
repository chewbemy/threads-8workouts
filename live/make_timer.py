"""Builds the 8workouts boxing round-timer loop for the Rumble/YouTube live (no AI credits).

python live/make_timer.py [out.mp4] [rounds]
12 rounds of 3:00 work + 1:00 rest (48 minutes). The file is streamed in an endless loop:
    ffmpeg -re -stream_loop -1 -i timer.mp4 -c copy -f flv rtmp://.../STREAM_KEY
Bell at every round start and end, clapper 10 seconds before each switch.
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from visuals import render as R  # noqa: E402

W, H = 1280, 720
WORK, REST = 180, 60
CYCLE = WORK + REST
FONTS = os.path.join(os.path.dirname(HERE), "visuals", "fonts")
ANTON = os.path.join(FONTS, "Anton-Regular.ttf")
SANS = os.path.join(FONTS, "DejaVuSans.ttf")
SANS_B = os.path.join(FONTS, "DejaVuSans-Bold.ttf")
SR = 44100


def background(path):
    sc = R.Scene({"figure": "ring-sparring", "title": " ", "subtitle": ""}, 7)
    port = sc.bg.copy()
    port.alpha_composite(sc.fig)
    fig = port.crop((80, 150, 1000, 1000)).resize((610, 563), Image.LANCZOS)
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        for x in range(W):
            t = min(1.0, math.hypot(x - 420, y - 330) / 900) ** 1.2
            px[x, y] = tuple(int(R.RED_IN[i] * (1 - t) + R.RED_OUT[i] * t) for i in range(3))
    img = img.convert("RGBA")
    mask = Image.new("L", fig.size, 0)
    md = ImageDraw.Draw(mask)
    for k in range(60):  # soft oval fade
        md.ellipse([k * 2.5, k * 2.5, fig.width - k * 2.5, fig.height - k * 2.5], fill=int(255 * k / 60))
    img.paste(fig, (W - fig.width - 30, 80), mask)
    d = ImageDraw.Draw(img)
    d.rectangle([18, 18, W - 18, H - 18], outline=R.GOLD + (140,), width=2)
    d.rectangle([26, 26, W - 26, H - 26], outline=R.GOLD + (60,), width=1)
    R._spaced(d, 330, 52, "8WORKOUTS", ImageFont.truetype(SANS_B, 26), R.GOLD + (230,), 10)
    R._spaced(d, 330, 92, "BOXING ROUND TIMER", ImageFont.truetype(SANS, 20), R.CREAM + (210,), 6)
    R._spaced(d, 330, 600, "3:00 WORK  ·  1:00 REST  ·  12 ROUNDS", ImageFont.truetype(SANS, 18), R.CREAM + (180,), 3)
    d.rounded_rectangle([672, 640, 1262, 690], 12, fill=(0, 0, 0, 120))
    R._spaced(d, 970, 652, "FREE STARTER GUIDE  ·  8WORKOUTS.COM/FREE", ImageFont.truetype(SANS_B, 17), R.GOLD_HI + (255,), 2)
    img.convert("RGB").save(path)


def tone(freqs, dur, decay, vol):
    t = np.arange(int(SR * dur)) / SR
    sig = sum(a * np.sin(2 * np.pi * f * t) for f, a in freqs)
    return vol * sig * np.exp(-t * decay)


def soundtrack(path, rounds):
    total = rounds * CYCLE
    audio = np.zeros(int(SR * (total + 1)))
    bell = tone([(830, 1), (1660, .5), (2490, .25), (3320, .12)], 2.5, 2.2, .35)
    clap = tone([(2200, 1), (3100, .6)], 0.08, 40, .4) + np.random.default_rng(1).normal(0, .05, int(SR * .08))

    def put(sig, at):
        i = int(at * SR)
        audio[i:i + len(sig)] += sig[: len(audio) - i]

    for r in range(rounds):
        s = r * CYCLE
        for k in range(3):                       # triple bell: round starts
            put(bell, s + k * 0.35)
        put(bell, s + WORK)                      # single bell: round over
        for k in range(3):                       # clapper: 10 seconds left
            put(clap, s + WORK - 10 + k * 0.25)
            put(clap, s + CYCLE - 10 + k * 0.25)
    audio = np.clip(audio, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((audio * 32000).astype(np.int16).tobytes())


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "timer.mp4")
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    bg, wav = os.path.join(HERE, "_bg.png"), os.path.join(HERE, "_audio.wav")
    background(bg)
    soundtrack(wav, rounds)
    total = rounds * CYCLE
    m = f"mod(t\\,{CYCLE})"
    work = f"lt({m}\\,{WORK})"
    left = f"if({work}\\,{WORK}-{m}\\,{CYCLE}-{m})"          # seconds left in this phase
    secs = f"ceil({left}-0.001)"
    mm = f"%{{eif\\:floor({secs}/60)\\:d}}"
    ss = f"%{{eif\\:mod({secs}\\,60)\\:d\\:2}}"
    rnd = f"%{{eif\\:floor(t/{CYCLE})+1\\:d}}"
    gold = "0xFFE496"
    cream = "0xF6E2C4"
    green = "0x9FD39A"
    vf = ",".join([
        # big clock
        f"drawtext=fontfile={ANTON}:text='{mm}\\:{ss}':fontsize=250:fontcolor={gold}:x=330-tw/2:y=170:enable='{work}'",
        f"drawtext=fontfile={ANTON}:text='{mm}\\:{ss}':fontsize=250:fontcolor={green}:x=330-tw/2:y=170:enable='not({work})'",
        # phase + round
        f"drawtext=fontfile={ANTON}:text='WORK':fontsize=64:fontcolor={gold}:x=330-tw/2:y=470:enable='{work}'",
        f"drawtext=fontfile={ANTON}:text='REST':fontsize=64:fontcolor={green}:x=330-tw/2:y=470:enable='not({work})'",
        f"drawtext=fontfile={SANS_B}:text='ROUND {rnd} / {rounds}':fontsize=30:fontcolor={cream}:x=330-tw/2:y=140",
        # last 10 seconds: pulsing border
        f"drawbox=x=40:y=130:w=580:h=420:color={gold}@0.9:t=6:enable='between({left}\\,0\\,10)*lt(mod(t\\,1)\\,0.5)'",
        # progress bar
        f"drawbox=x=70:y=560:w=520:h=10:color=black@0.5:t=fill",
    ])
    bar_w = 520
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-loop", "1", "-framerate", "30", "-i", bg,
           "-f", "lavfi", "-i", f"color=c={gold.replace('0x', '#')}:s={bar_w}x10:r=30",
           "-i", wav,
           "-filter_complex",
           f"[0:v]split[a][c];[c]crop=70:12:0:559[patch];[a]{vf}[b];"
           f"[b][1:v]overlay=x='70-{bar_w}+{bar_w}*if({work}\\,{m}/{WORK}\\,({m}-{WORK})/{REST})':y=560[d];"
           f"[d][patch]overlay=0:559,format=yuv420p[v]",
           "-map", "[v]", "-map", "2:a", "-t", str(total),
           "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "26",
           "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-r", "30",
           "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    os.remove(bg)
    os.remove(wav)
    print("ok", out, os.path.getsize(out) // 1024 // 1024, "MB")


if __name__ == "__main__":
    main()
