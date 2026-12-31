import sys
from PIL import Image, ImageDraw, ImageFont

f = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
W = 1110
c = Image.new("RGB", (W * 2, 1020), "white")
d = ImageDraw.Draw(c)
for i, (t, name) in enumerate((("fusion", "Fusion 360"), ("solidcraft", "SolidCraft"))):
    im = Image.open(f"sec_{t}.png").convert("RGB")
    x = W * i
    c.paste(im.crop((0, 0, W, 523)), (x, 40))
    d.text((x + 30, 8), name, font=f, fill="black")
    d.ellipse((x + 32, 325, x + 92, 373), outline="red", width=3)
    d.text((x + 100, 308), "①", font=f, fill="red")
    c.paste(im.crop((40, 280, 100, 340)).resize((420, 420), 0), (x + 345, 585))
    d.rectangle((x + 345, 585, x + 765, 1005), outline="red", width=3)
    d.text((x + 30, 590), "① 확대 (USB-C 혀 끝)", font=f, fill="red")
d.line((W, 0, W, 1020), fill="gray", width=2)
c.save(sys.argv[1])
