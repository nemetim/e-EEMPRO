"""Pictograma e-EEM PRO (diferită de e-PROVOL): fond verde-petrol, „EEM” alb, bară de cupru."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[1] / "resurse"


def font(m):
    for f in ("DejaVuSansCondensed-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
              "arialbd.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        try:
            return ImageFont.truetype(f, m)
        except OSError:
            pass
    return ImageFont.load_default()


S = 256
im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle((8, 8, S - 8, S - 8), 44, fill=(14, 92, 99))
d.rectangle((40, 182, S - 40, 196), fill=(217, 138, 61))
f = font(104)
w = d.textlength("EEM", font=f)
d.text(((S - w) / 2, 52), "EEM", font=f, fill="white")
f2 = font(30)
w2 = d.textlength("PRO", font=f2)
d.text(((S - w2) / 2, 204), "PRO", font=f2, fill=(255, 255, 255, 230))
im.save(R / "eem.png")
im.save(R / "eem.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
