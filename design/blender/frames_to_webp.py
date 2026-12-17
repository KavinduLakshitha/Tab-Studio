"""
Turns the PNG frames rendered by clay_to_pot.py into the WebP files the site uses.

    python design/blender/frames_to_webp.py /tmp/frames public/story --last 120

The soft shadow on the floor reaches the edges of the picture, which would show
as a faint box on the page. So the shadow is faded out in an oval round the
wheel before it gets there. Needs Pillow (pip install pillow).
"""

import argparse
from pathlib import Path

from PIL import Image, ImageChops

CENTRE = (0.5, 0.74)  # the middle of the wheel, as a share of the width and height
REACH = (0.5, 0.5, 0.26)  # how far the shadow may spread: sideways, upwards and downwards
HAZE = 8  # the faint, even shadow the renderer leaves over the whole floor (0 to 255)


def ease(low, high, v):
    v = max(0.0, min(1.0, (v - low) / (high - low)))
    return v * v * (3 - 2 * v)


def shadow_pool(width, height):
    """White round the wheel, fading to black in an oval before the edges of the picture."""
    cx, cy = CENTRE[0] * width, CENTRE[1] * height
    out = bytearray()
    for y in range(height):
        dy = (y - cy) / (height * (REACH[2] if y > cy else REACH[1]))
        for x in range(width):
            dx = (x - cx) / (width * REACH[0])
            out.append(round(255 * (1 - ease(0.55, 1.0, (dx * dx + dy * dy) ** 0.5))))
    return Image.frombytes("L", (width, height), bytes(out))


# Solid things (the wheel, the clay) are fully opaque and are left alone; anything
# fainter is shadow. Its haze is taken off, then it is faded by the oval.
SOLID = [round(255 * ease(150, 250, a)) for a in range(256)]
NO_HAZE = [max(0, round((a - HAZE) * 255 / (255 - HAZE))) for a in range(256)]


def clean_alpha(alpha, pool):
    solid = alpha.point(SOLID)
    shadow = ImageChops.multiply(alpha.point(NO_HAZE), pool)
    return ImageChops.lighter(ImageChops.multiply(alpha, solid), shadow)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path, help="folder of PNG frames (000.png, 001.png, ...)")
    parser.add_argument("out", type=Path, help="folder to write the WebP files to")
    parser.add_argument("--last", type=int, default=120, help="last frame to convert (the site uses 0 to 120)")
    parser.add_argument("--quality", type=int, default=80)
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    fade = None
    total = 0
    for frame in range(args.last + 1):
        image = Image.open(args.frames / f"{frame:03d}.png").convert("RGBA")
        fade = fade or shadow_pool(*image.size)
        image.putalpha(clean_alpha(image.getchannel("A"), fade))
        target = args.out / f"{frame:03d}.webp"
        image.save(target, "WEBP", quality=args.quality, alpha_quality=90, method=6)
        total += target.stat().st_size
    print(f"{args.last + 1} frames, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
