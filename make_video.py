"""Make Astral Age: an original 80s New Age space-magic pilot, frame by frame.

Everything is drawn and synthesized here: characters, nebula, music.
Renders 540x960 at 12 fps for 48 seconds, pipes frames to ffmpeg (H.264),
and muxes an original ambient synth track generated below.
"""
import math
import random
import struct
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, DUR = 540, 960, 12, 48
ROOT = Path(__file__).resolve().parent
rng = random.Random(1986)

STARS = [(rng.random() * W, rng.random() * H, rng.random() * 2.2 + 0.4,
          rng.choice([(255, 255, 255), (170, 230, 255), (255, 220, 170), (255, 180, 230)]))
         for _ in range(420)]
NEBULA = [(rng.random() * W, rng.random() * H, rng.uniform(90, 260),
           rng.choice([(38, 12, 84), (8, 62, 92), (92, 14, 72), (16, 40, 110)]))
          for _ in range(26)]


def font(size, bold=True):
    names = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sky(top=(6, 4, 34), mid=(24, 10, 66), bot=(64, 14, 74)):
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        t = y / H
        c = tuple(int((top[i] if t < .5 else mid[i]) +
                      ((mid[i] if t < .5 else bot[i]) - (top[i] if t < .5 else mid[i])) *
                      (t * 2 if t < .5 else (t - .5) * 2)) for i in range(3))
        for x in range(0, W, 4):
            for dx in range(4):
                px[x + dx, y] = c
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for x, y, r, c in NEBULA:
        gd.ellipse([x - r, y - r * .55, x + r, y + r * .55], fill=c)
    img = Image.blend(img, Image.blend(img, glow.filter(ImageFilter.GaussianBlur(60)), .8), .55)
    d = ImageDraw.Draw(img, "RGBA")
    for x, y, r, c in STARS:
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (220,))
        if r > 2:
            d.line([x - 7, y, x + 7, y], fill=c + (120,), width=1)
            d.line([x, y - 7, x, y + 7], fill=c + (120,), width=1)
    return img


def planet(d, cx, cy, r, c1=(64, 190, 220), c2=(120, 60, 200), ring=True):
    for i in range(r, 0, -3):
        t = i / r
        c = tuple(int(c2[j] + (c1[j] - c2[j]) * (1 - t)) for j in range(3))
        d.ellipse([cx - i, cy - i, cx + i, cy + i], fill=c + (255,))
    d.ellipse([cx - r * .95, cy - r * .75, cx - r * .1, cy + r * .55], fill=(255, 255, 255, 38))
    if ring:
        for k, a in enumerate((190, 140, 90)):
            rr = r * (1.45 + k * .16)
            d.arc([cx - rr, cy - rr * .30, cx + rr, cy + rr * .30], 8, 172,
                  fill=(255, 214, 140, a), width=5 - k)
            d.arc([cx - rr, cy - rr * .30, cx + rr, cy + rr * .30], 188, 352,
                  fill=(255, 214, 140, a), width=5 - k)


def traveller(d, x, y, s=1.0, cloak=(30, 34, 102), trim=(255, 196, 86), staff=True, flip=1):
    """Hooded traveller silhouette, feet at (x, y), height about 190*s."""
    h = 190 * s
    d.polygon([(x - 52 * s, y), (x - 34 * s, y - h * .62), (x - 12 * s, y - h * .9),
               (x + 20 * s, y - h * .92), (x + 40 * s, y - h * .58), (x + 58 * s, y)],
              fill=cloak + (255,))
    d.polygon([(x - 34 * s, y - h * .62), (x, y - h * .78), (x + 40 * s, y - h * .58),
               (x + 30 * s, y - h * .30), (x - 22 * s, y - h * .30)], fill=(58, 64, 150, 255))
    # hood + shadowed face + glowing eyes
    d.ellipse([x - 30 * s, y - h, x + 32 * s, y - h * .68], fill=cloak + (255,))
    d.ellipse([x - 19 * s, y - h * .94, x + 21 * s, y - h * .71], fill=(4, 4, 18, 255))
    for ex in (-8, 9):
        d.ellipse([x + (ex - 3) * s, y - h * .855, x + (ex + 3) * s, y - h * .825],
                  fill=(140, 240, 255, 255))
    d.arc([x - 30 * s, y - h, x + 32 * s, y - h * .68], 200, 340, fill=trim + (255,), width=max(2, int(3 * s)))
    # sash and trim
    d.line([x - 30 * s, y - h * .55, x + 34 * s, y - h * .38], fill=trim + (255,), width=max(2, int(5 * s)))
    d.line([x - 50 * s, y - 3 * s, x + 56 * s, y - 3 * s], fill=trim + (220,), width=max(2, int(3 * s)))
    if staff:
        sx = x + flip * 62 * s
        d.line([sx, y, sx - flip * 10 * s, y - h * 1.12], fill=(90, 58, 30, 255), width=max(3, int(6 * s)))
        gx, gy = sx - flip * 12 * s, y - h * 1.18
        for r, a in ((26, 60), (17, 110), (10, 255)):
            d.ellipse([gx - r * s, gy - r * s, gx + r * s, gy + r * s], fill=(120, 235, 255, a))
        d.polygon([(gx, gy - 16 * s), (gx + 5 * s, gy), (gx, gy + 16 * s), (gx - 5 * s, gy)],
                  fill=(230, 255, 255, 255))


def fox(d, x, y, s=1.0):
    """Small comet fox companion, feet at (x, y)."""
    d.ellipse([x - 34 * s, y - 44 * s, x + 30 * s, y - 8 * s], fill=(238, 128, 52, 255))
    d.polygon([(x + 18 * s, y - 62 * s), (x + 34 * s, y - 84 * s), (x + 40 * s, y - 58 * s)],
              fill=(238, 128, 52, 255))
    d.polygon([(x + 38 * s, y - 62 * s), (x + 58 * s, y - 82 * s), (x + 56 * s, y - 52 * s)],
              fill=(238, 128, 52, 255))
    d.ellipse([x + 16 * s, y - 68 * s, x + 58 * s, y - 30 * s], fill=(250, 160, 76, 255))
    d.polygon([(x + 50 * s, y - 46 * s), (x + 72 * s, y - 38 * s), (x + 50 * s, y - 30 * s)],
              fill=(255, 238, 214, 255))
    d.ellipse([x + 42 * s, y - 54 * s, x + 49 * s, y - 47 * s], fill=(20, 16, 30, 255))
    # comet tail
    for i in range(5):
        tx = x - (34 + i * 20) * s
        r = (17 - i * 2.6) * s
        d.ellipse([tx - r, y - 40 * s - r, tx + r, y - 40 * s + r],
                  fill=(120, 225, 255, 210 - i * 36))
    for lx in (-22, 16):
        d.line([x + lx * s, y - 14 * s, x + lx * s, y], fill=(200, 96, 40, 255), width=max(3, int(6 * s)))


def chrome_title(img, text, y, size=64):
    d = ImageDraw.Draw(img, "RGBA")
    f = font(size)
    box = d.textbbox((0, 0), text, font=f)
    x = (W - (box[2] - box[0])) / 2 - box[0]
    for dy, c in ((4, (40, 10, 80, 255)), (2, (200, 60, 180, 255))):
        d.text((x, y + dy), text, font=f, fill=c)
    grad = Image.new("RGB", (W, size + 24))
    gp = grad.load()
    stops = [(255, 255, 255), (150, 225, 255), (40, 90, 220), (255, 190, 90)]
    for yy in range(size + 24):
        t = yy / (size + 24) * (len(stops) - 1)
        i = min(int(t), len(stops) - 2)
        c = tuple(int(stops[i][j] + (stops[i + 1][j] - stops[i][j]) * (t - i)) for j in range(3))
        for xx in range(W):
            gp[xx, yy] = c
    mask = Image.new("L", (W, size + 24), 0)
    ImageDraw.Draw(mask).text((x, -box[1]), text, font=f, fill=255)
    img.paste(grad, (0, int(y + box[1])), mask)


def caption(d, text, y=872, size=25, color=(235, 240, 255)):
    f = font(size, bold=False)
    box = d.textbbox((0, 0), text, font=f)
    x = (W - (box[2] - box[0])) / 2
    d.rounded_rectangle([x - 16, y - 8, x + (box[2] - box[0]) + 16, y + size + 14],
                        radius=14, fill=(4, 6, 28, 165))
    d.text((x, y), text, font=f, fill=color + (255,))


def ground(d, y=820, c=(16, 12, 48)):
    d.polygon([(0, H), (0, y + 60), (120, y), (300, y + 34), (440, y - 8), (W, y + 44), (W, H)],
              fill=c + (255,))
    d.line([0, y + 60, 120, y, 300, y + 34, 440, y - 8, W, y + 44],
           fill=(120, 235, 255, 200), width=3)


def crystals(d, base_y=850):
    for x, h, c in [(52, 150, (90, 220, 255)), (96, 96, (190, 110, 255)),
                    (452, 170, (255, 150, 220)), (498, 104, (110, 240, 210))]:
        d.polygon([(x - 24, base_y), (x, base_y - h), (x + 24, base_y)], fill=c + (215,))
        d.polygon([(x, base_y - h), (x + 24, base_y), (x, base_y)], fill=(255, 255, 255, 90))


def scene(idx, t):
    """t is 0..1 inside the shot."""
    img = sky()
    d = ImageDraw.Draw(img, "RGBA")
    drift = math.sin(t * math.pi * 2) * 8
    if idx == 0:  # opening: traveller before ringed planet
        planet(d, 270, 330, 168)
        ground(d, 790)
        crystals(d, 880)
        traveller(d, 246, 892, 1.48)
        fox(d, 404, 892, 1.0)
        chrome_title(img, "ASTRAL AGE", 92, 66)
        caption(d, "The stars remember her name.")
    elif idx == 1:  # crystal bridge, twin moons
        planet(d, 108, 180, 58, (240, 220, 190), (200, 140, 90), ring=False)
        planet(d, 442, 132, 40, (190, 240, 255), (90, 120, 220), ring=False)
        for i in range(9):
            x = 30 + i * 58
            y = 700 - math.sin(i / 8 * math.pi) * 90
            d.polygon([(x, y), (x + 46, y - 12), (x + 52, y + 26), (x + 6, y + 38)],
                      fill=(70, 200, 235, 225))
            d.line([x, y, x + 46, y - 12], fill=(255, 255, 255, 220), width=3)
        d.polygon([(0, H), (0, 830), (W, 790), (W, H)], fill=(10, 8, 40, 255))
        traveller(d, 238 + t * 70, 668 - math.sin((238 + t * 70) / W * math.pi) * 62, .92)
        fox(d, 150 + t * 70, 700 - math.sin((150 + t * 70) / W * math.pi) * 58, .62)
        caption(d, "One bridge. Two moons. No way back.")
    elif idx == 2:  # rune circle casting
        for r, c, wd in [(215, (120, 235, 255), 5), (178, (255, 196, 86), 3), (132, (255, 120, 220), 3)]:
            d.ellipse([270 - r, 470 - r, 270 + r, 470 + r], outline=c + (230,), width=wd)
        for k in range(12):
            a = k / 12 * math.pi * 2 + t * .6
            x, y = 270 + math.cos(a) * 196, 470 + math.sin(a) * 196
            d.polygon([(x, y - 15), (x + 11, y + 11), (x - 11, y + 11)], fill=(255, 230, 160, 255))
        for k in range(26):
            a = k * 2.4 + t * 4
            r = 60 + (k * 37) % 190
            x, y = 270 + math.cos(a) * r, 470 + math.sin(a) * r - t * 60
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(170, 245, 255, 255))
        ground(d, 812)
        traveller(d, 270, 892, 1.38)
        fox(d, 118, 884, .72)
        caption(d, "She speaks, and orbit answers.")
    elif idx == 3:  # floating islands + airship
        for x, y, s in [(96, 300, 1), (420, 210, .8), (300, 430, .62), (120, 540, .55)]:
            d.polygon([(x - 86 * s, y), (x + 86 * s, y), (x + 26 * s, y + 76 * s), (x - 30 * s, y + 62 * s)],
                      fill=(38, 30, 92, 255))
            d.ellipse([x - 88 * s, y - 22 * s, x + 88 * s, y + 14 * s], fill=(46, 190, 160, 255))
            d.polygon([(x - 8 * s, y - 18 * s), (x + 6 * s, y - 88 * s), (x + 22 * s, y - 18 * s)],
                      fill=(140, 235, 255, 235))
        sx, sy = 120 + t * 300, 620 + drift
        d.ellipse([sx - 118, sy - 42, sx + 118, sy + 42], fill=(232, 120, 70, 255))
        d.polygon([(sx - 118, sy), (sx - 168, sy - 52), (sx - 156, sy + 34)], fill=(255, 196, 86, 255))
        d.rounded_rectangle([sx - 52, sy + 34, sx + 52, sy + 78], radius=14, fill=(70, 44, 96, 255))
        for k in range(4):
            d.ellipse([sx - 38 + k * 24, sy + 48, sx - 24 + k * 24, sy + 62], fill=(255, 230, 150, 255))
        traveller(d, sx - 8, sy + 36, .42, staff=False)
        fox(d, sx + 58, sy + 36, .34)
        caption(d, "Next stop: the ninth heaven.")
    elif idx == 4:  # nebula whale
        planet(d, 452, 150, 54, (255, 190, 220), (150, 70, 190))
        wx, wy = 270, 420 + drift
        d.ellipse([wx - 235, wy - 92, wx + 205, wy + 92], fill=(58, 92, 190, 255))
        d.polygon([(wx + 190, wy - 10), (wx + 300, wy - 104), (wx + 286, wy + 66), (wx + 196, wy + 42)],
                  fill=(74, 120, 220, 255))
        d.ellipse([wx - 235, wy - 40, wx + 120, wy + 92], fill=(120, 200, 245, 190))
        for k in range(30):
            x = wx - 210 + (k * 53) % 400
            y = wy - 70 + (k * 37) % 130
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255, 235))
        d.ellipse([wx - 178, wy - 34, wx - 146, wy - 2], fill=(8, 10, 34, 255))
        d.ellipse([wx - 168, wy - 26, wx - 156, wy - 14], fill=(255, 255, 255, 255))
        d.arc([wx - 226, wy - 8, wx - 120, wy + 76], 18, 96, fill=(230, 248, 255, 255), width=5)
        d.polygon([(wx - 30, wy + 78), (wx + 46, wy + 168), (wx + 86, wy + 70)], fill=(74, 120, 220, 255))
        ground(d, 820)
        traveller(d, 190, 900, 1.22)
        fox(d, 338, 900, .92)
        caption(d, "Even leviathans bow to a kind heart.")
    elif idx == 5:  # pyramid gate
        planet(d, 270, 196, 92, (255, 214, 140), (230, 110, 90), ring=False)
        d.polygon([(270, 330), (66, 830), (474, 830)], fill=(52, 36, 104, 255))
        d.polygon([(270, 330), (474, 830), (270, 830)], fill=(82, 52, 140, 255))
        for i in range(6):
            y = 430 + i * 66
            half = (y - 330) / 500 * 204
            d.line([270 - half, y, 270 + half, y], fill=(140, 235, 255, 130), width=2)
        d.ellipse([232, 560, 308, 690], fill=(6, 4, 26, 255))
        d.ellipse([244, 574, 296, 676], outline=(255, 214, 120, 255), width=4)
        ground(d, 830)
        traveller(d, 270, 908, .86)
        fox(d, 392, 908, .6)
        caption(d, "The gate opens for the brave.")
    elif idx == 6:  # supernova bloom
        cx, cy = 270, 392
        for k in range(18):
            a = k / 18 * math.pi * 2 + t * .25
            L = 150 + (k % 3) * 62 + t * 46
            d.line([cx, cy, cx + math.cos(a) * L, cy + math.sin(a) * L],
                   fill=(255, 214, 130, 210), width=7)
        for r, c in [(132, (255, 120, 190, 90)), (96, (255, 170, 90, 130)),
                     (62, (255, 230, 160, 210)), (34, (255, 255, 255, 255))]:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
        ground(d, 806)
        crystals(d, 892)
        traveller(d, 232, 908, 1.42)
        fox(d, 378, 900, .78)
        caption(d, "A new star is born tonight.")
    else:  # finale dawn city, traveller returns
        img = sky((30, 16, 74), (110, 36, 96), (238, 128, 84))
        d = ImageDraw.Draw(img, "RGBA")
        planet(d, 270, 300, 126, (255, 226, 170), (240, 140, 110), ring=False)
        for x, h, wd in [(18, 300, 64), (92, 420, 58), (158, 330, 52), (338, 390, 56),
                         (402, 300, 62), (466, 440, 58)]:
            d.rectangle([x, 850 - h, x + wd, 850], fill=(24, 18, 66, 255))
            d.polygon([(x - 4, 850 - h), (x + wd / 2, 850 - h - 58), (x + wd + 4, 850 - h)],
                      fill=(44, 30, 104, 255))
            for wy in range(850 - h + 26, 826, 34):
                for wx in range(x + 10, x + wd - 8, 20):
                    if (wx * 7 + wy * 13) % 5:
                        d.rectangle([wx, wy, wx + 8, wy + 12], fill=(255, 222, 140, 255))
        ground(d, 828, (20, 14, 54))
        traveller(d, 246, 918, 1.32)
        fox(d, 390, 918, .94)
        chrome_title(img, "ASTRAL AGE", 84, 62)
        caption(d, "Pilot episode. The journey begins.")
    # gentle vignette + scanlines for the 80s video feel
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse([-W * .35, -H * .22, W * 1.35, H * 1.22], fill=255)
    img = Image.composite(img, Image.blend(img, Image.new("RGB", (W, H), (2, 2, 14)), .55),
                          vig.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(0, H, 4):
        d.line([0, y, W, y], fill=(0, 0, 0, 26))
    return img


def make_audio(path):
    sr, dur = 22050, DUR
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63],
              [196.0, 246.94, 293.66], [164.81, 196.0, 246.94]]
    lead = [440, 523.25, 659.25, 523.25, 587.33, 440, 392, 493.88]
    frames = bytearray()
    for i in range(sr * dur):
        t = i / sr
        chord = chords[int(t // 6) % 4]
        v = sum(math.sin(2 * math.pi * f * t) * .11 for f in chord)
        v += math.sin(2 * math.pi * chord[0] / 2 * t) * .16
        note = lead[int(t // 1.5) % len(lead)]
        env = math.exp(-((t % 1.5)) * 2.2)
        v += math.sin(2 * math.pi * note * t) * .12 * env
        v += math.sin(2 * math.pi * note * 2 * t) * .03 * env
        fade = min(1.0, t / 2, (dur - t) / 3)
        s = max(-32767, min(32767, int(v * fade * 26000)))
        frames += struct.pack("<h", s)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def main():
    audio = ROOT / "_score.wav"
    make_audio(audio)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(audio),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
           "-c:a", "aac", "-b:a", "128k", "-shortest", str(ROOT / "video.mp4")]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    shots = 8
    per = DUR * FPS // shots
    for f in range(DUR * FPS):
        idx = min(shots - 1, f // per)
        t = (f % per) / per
        frame = scene(idx, t)
        # crossfade the last 6 frames of each shot into the next
        if f % per >= per - 6 and idx < shots - 1:
            nxt = scene(idx + 1, 0)
            frame = Image.blend(frame, nxt, (f % per - (per - 6) + 1) / 7)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    audio.unlink(missing_ok=True)
    print("video.mp4 written")


if __name__ == "__main__":
    main()
