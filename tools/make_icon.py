"""Gera o ícone do app (assets/icon.ico, assets/icon.png e assets/logo.png).

Uso: python tools/make_icon.py
Tamanhos grandes usam a versão escura com mira vermelha; 32 px ou menos usam
a versão vermelha simplificada, que aparece melhor na barra de tarefas.
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 1024
FONT = "C:/Windows/Fonts/seguibl.ttf"  # Segoe UI Black
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")


def gradient(size, c1, c2):
    big = int(size * 1.5)
    g = Image.new("RGB", (1, 256))
    for y in range(256):
        t = y / 255
        g.putpixel((0, y), tuple(int(a + (b - a) * t) for a, b in zip(c1, c2)))
    g = g.resize((big, big), Image.BICUBIC).rotate(45, resample=Image.BICUBIC)
    o = (big - size) // 2
    return g.crop((o, o, o + size, o + size)).convert("RGBA")

def radial_glow(color, radius, alpha):
    g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((S/2 - radius, S/2 - radius, S/2 + radius, S/2 + radius), fill=color + (alpha,))
    return g.filter(ImageFilter.GaussianBlur(radius * 0.45))

def reticle(draw, color, w):
    cx = cy = S / 2
    r = S * 0.335
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=w)
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        r_in, r_out = S * 0.27, S * 0.42
        draw.line((cx + r_in * math.cos(a), cy + r_in * math.sin(a),
                   cx + r_out * math.cos(a), cy + r_out * math.sin(a)), fill=color, width=w)

def text_layer(size, fill, shadow_color, dy=0):
    f = ImageFont.truetype(FONT, size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    box = tmp.textbbox((0, 0), "45s", font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    tx, ty = S / 2 - tw / 2 - box[0], S / 2 - th / 2 - box[1] + dy
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((tx, ty + 16), "45s", font=f, fill=shadow_color)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    tl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(tl).text((tx, ty), "45s", font=f, fill=fill)
    return sh, tl

def finish(content, rim_color):
    pad, radius = 40, 230
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((pad, pad, S - pad, S - pad), radius=radius, fill=255)
    rim = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle((pad + 5, pad + 5, S - pad - 5, S - pad - 5), radius=radius - 5,
                                          outline=rim_color, width=10)
    content = Image.alpha_composite(content, rim)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(content, (0, 0), mask)
    return out

def red_icon(detailed):
    bg = gradient(S, (255, 40, 66), (120, 4, 22))
    top = Image.new("L", (S, S), 0)
    ImageDraw.Draw(top).ellipse((-S * 0.3, -S * 0.75, S * 1.3, S * 0.42), fill=34)
    top = top.filter(ImageFilter.GaussianBlur(70))
    bg = Image.composite(Image.new("RGBA", (S, S), (255, 255, 255, 255)), bg, top)
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    if detailed:
        reticle(ImageDraw.Draw(layer), (255, 255, 255, 235), int(S * 0.03))
    sh, tl = text_layer(300 if detailed else 440, (255, 255, 255, 255), (70, 0, 12, 180), -8 if detailed else -18)
    out = Image.alpha_composite(bg, sh)
    out = Image.alpha_composite(out, layer)
    out = Image.alpha_composite(out, tl)
    return finish(out, (255, 255, 255, 40))

def dark_icon(detailed):
    bg = gradient(S, (34, 30, 36), (8, 8, 10))
    bg = Image.alpha_composite(bg, radial_glow((240, 24, 48), S * 0.42, 120))
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    if detailed:
        reticle(ImageDraw.Draw(layer), (255, 40, 66, 255), int(S * 0.032))
        glow = layer.filter(ImageFilter.GaussianBlur(18))
        layer = Image.alpha_composite(glow, layer)
    sh, tl = text_layer(300 if detailed else 440, (255, 255, 255, 255), (0, 0, 0, 200), -8 if detailed else -18)
    out = Image.alpha_composite(bg, layer)
    out = Image.alpha_composite(out, sh)
    out = Image.alpha_composite(out, tl)
    return finish(out, (255, 60, 80, 70))


def main():
    big = dark_icon(True)
    small = red_icon(False)
    sizes = [16, 24, 32, 48, 64, 128, 256]
    images = {size: (big if size >= 48 else small).resize((size, size), Image.LANCZOS) for size in sizes}

    os.makedirs(ASSETS, exist_ok=True)
    images[256].save(
        os.path.join(ASSETS, "icon.ico"),
        sizes=[(size, size) for size in sizes],
        append_images=[images[size] for size in sizes if size != 256]
    )
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(ASSETS, "icon.png"))
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(ASSETS, "logo.png"))
    print("assets/icon.ico, assets/icon.png e assets/logo.png gerados")


if __name__ == "__main__":
    main()
