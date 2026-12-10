"""Animate the profile banner artwork into assets/banner.webp.

Layers: slow Ken Burns zoom, drifting hydrangea petals, soft bokeh, twinkling
sparkles. Deterministic (seeded) so reruns are reproducible.

Usage: python scripts/banner_anim.py
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

SRC = Path("assets/banner-base.jpg")
OUT = Path("assets/banner.webp")

W, H = 960, 540
FPS = 12
SECONDS = 6
FRAMES = FPS * SECONDS
MAX_ZOOM = 1.03

PETAL_COLORS = [
    (140, 175, 255),
    (168, 162, 255),
    (204, 168, 255),
    (255, 190, 226),
    (222, 232, 255),
]


def petal_sprite(size, color, alpha, far=False):
    scale = 4
    sprite = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sprite)
    s = size * scale
    cx, cy = s / 2, s / 2
    w, h = s * 0.34, s * 0.48
    for step in range(22):
        t = step / 21
        k = 0.35 + 0.65 * t
        draw.ellipse(
            [cx - w * k, cy - h * k, cx + w * k, cy + h * k],
            fill=(
                int(min(255, color[0] + (255 - color[0]) * t * 0.3)),
                int(min(255, color[1] + (255 - color[1]) * t * 0.3)),
                int(min(255, color[2] + (255 - color[2]) * t * 0.2)),
                int(alpha * 0.16),
            ),
        )
    sprite = sprite.resize((size, size), Image.LANCZOS)
    if far:
        sprite = sprite.filter(ImageFilter.GaussianBlur(1.4))
    return sprite


def bokeh_sprite(diameter, color):
    size = diameter * 4
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    steps = 16
    for step in range(steps, 0, -1):
        r = size / 2 * step / steps
        draw.ellipse(
            [size / 2 - r, size / 2 - r, size / 2 + r, size / 2 + r],
            fill=(*color, int(24 * (1 - step / steps) ** 1.5)),
        )
    img = img.filter(ImageFilter.GaussianBlur(diameter * 0.16))
    return img.resize((diameter, diameter), Image.LANCZOS)


def star_sprite(size, color):
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = cy = s / 2
    long_r, short_r = s * 0.5, s * 0.09
    draw.polygon(
        [(cx, cy - long_r), (cx + short_r, cy), (cx, cy + long_r), (cx - short_r, cy)],
        fill=(*color, 255),
    )
    draw.polygon(
        [(cx - long_r, cy), (cx, cy + short_r), (cx + long_r, cy), (cx, cy - short_r)],
        fill=(*color, 255),
    )
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    return img.resize((size, size), Image.LANCZOS)


def main():
    random.seed(20261210)

    petals = []
    for _ in range(18):
        size = random.randint(8, 18)
        color = random.choice(PETAL_COLORS)
        sprite = petal_sprite(size, color, random.randint(110, 190), random.random() < 0.35)
        petals.append(
            {
                "sprite": sprite,
                "x": random.uniform(-40, W + 40),
                "y": random.uniform(-40, H + 40),
                "vy": random.uniform(0.35, 0.95),
                "amp": random.uniform(6, 18),
                "freq": random.choice([1, 1, 2]),
                "phase": random.uniform(0, math.tau),
                "rot0": random.uniform(0, 360),
                "spin": random.uniform(-1.6, 1.6),
            }
        )

    bokehs = []
    for _ in range(10):
        diameter = random.randint(24, 70)
        color = random.choice([(160, 190, 255), (190, 175, 255), (215, 230, 255)])
        bokehs.append(
            {
                "sprite": bokeh_sprite(diameter, color),
                "x": random.uniform(0, W),
                "y": random.uniform(0, H),
                "vy": random.uniform(0.08, 0.28),
                "amp": random.uniform(4, 12),
                "phase": random.uniform(0, math.tau),
                "pulse": random.uniform(0, math.tau),
            }
        )

    sparkles = []
    for _ in range(12):
        size = random.randint(4, 9)
        color = random.choice([(235, 244, 255), (200, 215, 255), (255, 230, 245)])
        sparkles.append(
            {
                "sprite": star_sprite(size, color),
                "x": random.uniform(20, W - 20),
                "y": random.uniform(20, H - 20),
                "phase": random.uniform(0, math.tau),
                "speed": random.choice([1, 2]),
            }
        )

    base = Image.open(SRC).convert("RGB")
    big = base.resize((int(W * MAX_ZOOM) + 4, int(H * MAX_ZOOM) + 4), Image.LANCZOS)

    frames = []
    for frame in range(FRAMES):
        phase = math.tau * frame / FRAMES

        zoom = 1 + (MAX_ZOOM - 1) * (0.5 - 0.5 * math.cos(phase))
        crop_w = big.width * MAX_ZOOM / zoom
        crop_h = big.height * MAX_ZOOM / zoom
        left = (big.width - crop_w) / 2 + 6 * math.sin(phase) * zoom
        top = (big.height - crop_h) / 2 + 3 * math.sin(2 * phase) * zoom
        canvas = big.crop((left, top, left + crop_w, top + crop_h)).resize((W, H), Image.LANCZOS).convert("RGBA")

        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))

        for b in bokehs:
            x = b["x"] + b["amp"] * math.sin(phase + b["phase"])
            y = (b["y"] - b["vy"] * frame) % (H + 120) - 60
            alpha = 0.55 + 0.45 * math.sin(phase * 2 + b["pulse"])
            sprite = b["sprite"].copy()
            _, _, _, a = sprite.split()
            sprite.putalpha(a.point(lambda value, k=alpha: int(value * max(0.0, k))))
            layer.alpha_composite(sprite, (int(x - sprite.width / 2), int(y - sprite.height / 2)))

        for p in petals:
            x = p["x"] + p["amp"] * math.sin(phase * p["freq"] + p["phase"])
            y = (p["y"] + p["vy"] * frame) % (H + 60) - 30
            sprite = p["sprite"].rotate(p["rot0"] + p["spin"] * frame, resample=Image.BICUBIC, expand=True)
            layer.alpha_composite(sprite, (int(x - sprite.width / 2), int(y - sprite.height / 2)))

        canvas = Image.alpha_composite(canvas, layer)

        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(glow)
        pulse = 10 + 6 * math.sin(phase * 2)
        draw.ellipse([W * 0.15, -H * 0.5, W * 0.85, H * 0.9], fill=(185, 210, 255, int(pulse)))
        glow = glow.filter(ImageFilter.GaussianBlur(78))
        canvas = Image.alpha_composite(canvas, glow)

        for s in sparkles:
            twinkle = 0.5 + 0.5 * math.sin(phase * 2 * s["speed"] + s["phase"])
            alpha = int(255 * (twinkle ** 2.2))
            if alpha < 8:
                continue
            sprite = s["sprite"].copy()
            _, _, _, a = sprite.split()
            sprite.putalpha(a.point(lambda value, k=alpha: int(value * k / 255)))
            canvas.alpha_composite(sprite, (int(s["x"]), int(s["y"])))

        frames.append(canvas.convert("RGB"))

    frames[0].save(
        OUT,
        save_all=True,
        append_images=frames[1:],
        duration=round(1000 / FPS),
        loop=0,
        quality=60,
        method=4,
    )
    print(f"Wrote {OUT} ({len(frames)} frames, {OUT.stat().st_size / 1e6:.2f} MB)")

    frames[FRAMES // 3].save(OUT.parent / "banner-preview.png")
    print("Preview frame: assets/banner-preview.png")


if __name__ == "__main__":
    main()
