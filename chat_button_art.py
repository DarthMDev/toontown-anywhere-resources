"""Redraws the three round chat buttons (up, rollover, down) of the sheet gamegui_palette_4alla_3 at 4x.

In the game's own sheet each button is a 15 pixel disc; a phone draws it about 130 pixels wide, so it is badly
blurred and nothing in Toontown Texture Restoration is bigger. These are drawn from scratch, in the same colours,
shape and position, so the edges stay sharp. Used by build_restoration_pack.py.
"""
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SCALE = 4                       # the sheet is enlarged 4x; centres and sizes below are in the original 256 px sheet
CENTERS = [(13.5, 241.5), (40.5, 241.5), (67.5, 241.5)]
STYLES = [   # edge, middle, highlight, top rim, bottom rim
    dict(edge=(50, 62, 124), mid=(94, 110, 192), hi=(146, 160, 232), rim_top=(46, 58, 114), rim_bot=(122, 134, 200)),
    dict(edge=(18, 118, 150), mid=(42, 178, 228), hi=(104, 232, 255), rim_top=(70, 170, 204), rim_bot=(30, 140, 176)),
    dict(edge=(46, 56, 108), mid=(78, 92, 166), hi=(122, 134, 210), rim_top=(46, 56, 108), rim_bot=(98, 108, 172)),
]
SS = 8                          # drawing is done 8x bigger, then shrunk, for clean edges
REGION = 27 * SCALE             # one button's square in the enlarged sheet (the buttons are 27 px apart)


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _button(style):
    size = REGION * SS
    c = size / 2
    R = 7.5 * SCALE * SS
    img = Image.new("RGB", (size, size), (0, 0, 0))
    d = ImageDraw.Draw(img)
    steps = int(R)
    for i in range(steps, 0, -1):
        t = 1 - i / R                                    # 0 at the edge, 1 in the middle
        col = _lerp(style["edge"], style["mid"], min(1, t * 2.2))
        col = _lerp(col, style["hi"], max(0, (t - 0.35) / 0.65) ** 1.4)
        ox, oy = -0.20 * R * t, -0.26 * R * t            # light comes from the top left
        d.ellipse([c + ox - i, c + oy - i, c + ox + i, c + oy + i], fill=col)
    w = max(2, int(0.05 * R))
    d.arc([c - R + w, c - R + w, c + R - w, c + R - w], 195, 345, fill=style["rim_top"], width=w)
    d.arc([c - R + w, c - R + w, c + R - w, c + R - w], 15, 165, fill=style["rim_bot"], width=w)
    # speech bubble
    bw, bh = 1.08 * R, 0.66 * R
    bx0, by0 = c - bw / 2 - 0.02 * R, c - bh / 2 - 0.08 * R
    rad = bh * 0.42
    shade = (146, 160, 204)
    d.rounded_rectangle([bx0, by0 + 0.09 * bh, bx0 + bw, by0 + bh + 0.09 * bh], rad, fill=shade)
    d.polygon([(bx0 + 0.16 * bw, by0 + bh), (bx0 + 0.38 * bw, by0 + bh), (bx0 + 0.10 * bw, by0 + bh * 1.36)], fill=shade)
    d.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], rad, fill=(243, 246, 248))
    d.polygon([(bx0 + 0.16 * bw, by0 + bh - 2), (bx0 + 0.38 * bw, by0 + bh - 2), (bx0 + 0.10 * bw, by0 + bh * 1.28)], fill=(243, 246, 248))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([c - R, c - R, c + R, c + R], fill=255)
    rgb = img.resize((REGION, REGION), Image.LANCZOS)
    disc = mask.resize((REGION, REGION), Image.LANCZOS)
    return rgb, disc


def redraw(rgb, alpha):
    """rgb and alpha are the enlarged (1024 px) sheet and its mask; the three buttons are painted over them."""
    rgb, alpha = rgb.copy(), alpha.copy()
    for (cx, cy), style in zip(CENTERS, STYLES):
        btn, disc = _button(style)
        halo = disc.filter(ImageFilter.GaussianBlur(1.7 * SCALE)).point(lambda v: int(v * 0.55))
        a = ImageChops.lighter(disc, halo)
        btn = Image.composite(btn, Image.new("RGB", btn.size, (0, 0, 0)), disc)
        x0, y0 = round(cx * SCALE - REGION / 2), round(cy * SCALE - REGION / 2)
        rgb.paste(btn, (x0, y0))
        alpha.paste(a, (x0, y0))
    return rgb, alpha
