"""Draws the Virtual Mouse app icon (virtual_mouse.ico + virtual_mouse.png)."""
import os
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024  # draw big, scale down for crisp edges


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def capsule(draw, p1, p2, width, fill):
    """Thick line with round ends."""
    draw.line((p1, p2), fill=fill, width=width)
    for x, y in (p1, p2):
        draw.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=fill)


# rounded-square background with a diagonal blue -> violet gradient
grad = Image.new("RGB", (S, S))
px = grad.load()
top, bottom = (59, 91, 219), (132, 71, 232)
for y in range(S):
    for x in range(S):
        px[x, y] = lerp(top, bottom, (x + y) / (2 * S))
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle((40, 40, S - 40, S - 40), radius=220, fill=255)
icon = Image.new("RGBA", (S, S), (0, 0, 0, 0))
icon.paste(grad, (0, 0), mask)

c = (512, 512)  # pinch point
# ripple ring around the pinch point
ring = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(ring).ellipse((c[0] - 300, c[1] - 300, c[0] + 300, c[1] + 300), outline=(255, 255, 255, 70), width=26)
icon = Image.alpha_composite(icon, ring)

# glow behind the pinch point
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(glow).ellipse((c[0] - 150, c[1] - 150, c[0] + 150, c[1] + 150), fill=(255, 230, 120, 190))
icon = Image.alpha_composite(icon, glow.filter(ImageFilter.GaussianBlur(45)))

d = ImageDraw.Draw(icon)
white = (255, 255, 255, 255)
# index finger from the top right, thumb from the bottom left, tips almost touching at the centre
capsule(d, (790, 170), (575, 445), 150, white)
capsule(d, (220, 850), (450, 585), 165, white)
# the pinch spark
d.ellipse((c[0] - 48, c[1] - 48, c[0] + 48, c[1] + 48), fill=(255, 214, 80, 255))
d.ellipse((c[0] - 22, c[1] - 22, c[0] + 22, c[1] + 22), fill=white)

icon = icon.resize((256, 256), Image.LANCZOS)
icon.save(os.path.join(HERE, "virtual_mouse.png"))
icon.save(os.path.join(HERE, "virtual_mouse.ico"),
          sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icon written")
