"""Render the DocFlags repository social card from the existing project logo.

Optional developer tool; requires Pillow and DejaVu Sans fonts. No network.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), size)


def render():
    im = Image.new("RGB", (1280, 640), "#102535")
    d = ImageDraw.Draw(im)
    for y in range(640):
        t = y / 639
        color = tuple(int(a*(1-t)+b*t) for a,b in zip((25,57,76),(11,22,33)))
        d.line((0,y,1280,y),fill=color)
    d.rounded_rectangle((30,30,1250,610),radius=24,outline="#416779",width=2)
    logo = Image.open(ROOT / ".claude-plugin/icon.png").convert("RGBA")
    logo.thumbnail((96,96), Image.Resampling.LANCZOS)
    im.paste(logo,(77,78),logo)
    d.text((192,102),"OPEN SOURCE  /  DEVELOPER TOOLS",font=font("DejaVuSans-Bold.ttf",20),fill="#a9efc8")
    d.text((73,172),"DocFlags",font=font("DejaVuSans-Bold.ttf",106),fill="#f3faf9")
    d.text((77,313),"Catch CLI documentation drift.",font=font("DejaVuSans-Bold.ttf",41),fill="#d2e7ec")
    d.text((78,380),"Explicit versions. Local checks. Zero example execution.",font=font("DejaVuSans.ttf",25),fill="#a9c2ce")
    d.rounded_rectangle((77,448,1203,562),radius=13,fill="#0b1520",outline="#456475",width=2)
    mono=font("DejaVuSansMono.ttf",25)
    d.text((100,468),"− helm install --name sample ./chart",font=mono,fill="#f6a99f")
    d.text((100,512),"+ helm install sample ./chart",font=mono,fill="#a9efc8")
    small=font("DejaVuSans.ttf",18)
    d.text((1179,468),"Helm 3.17.3",font=small,fill="#b9c9d1",anchor="ra")
    d.text((1179,512),"Static example",font=small,fill="#b9c9d1",anchor="ra")
    im.save(ROOT / "assets/docflags-social-preview.png", optimize=True)


if __name__ == "__main__":
    render()
