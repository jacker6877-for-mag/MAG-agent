"""README 첫 화면 그림(hero.png)을 만든다: 케이스 분해도 + PCB 렌더 + 전원 회로도.

python docs/images/make_hero.py <프로젝트 폴더> <PCB 렌더 png> <회로도 pdf>
회로도 pdf는 `kicad-cli sch export pdf`로 만든다. 2쪽(Power)을 쓴다.
"""
import sys
from pathlib import Path

import fitz
from PIL import Image

proj, pcb_png, sch_pdf = sys.argv[1:4]
BG, H, GAP = (46, 52, 64), 900, 40  # 케이스 그림의 배경색에 맞춘다


def fit(im, h):
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


case = fit(Image.open(Path(proj) / "01-Case/05-Assembly/case_explode.png").convert("RGB").crop((480, 170, 1120, 1110)), H)

pcb_src = fit(Image.open(pcb_png).convert("RGBA"), H - 2 * GAP)
pcb = Image.new("RGB", (H, H), BG)
pcb.paste(pcb_src, (GAP, GAP), pcb_src)

page = fitz.open(sch_pdf)[1]
pix = page.get_pixmap(dpi=220, clip=fitz.Rect(26, 33, 541, 399))  # USB 입력·보호·전원 스위치 부분
sch_src = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
sch_src = sch_src.resize((H, round(sch_src.height * H / sch_src.width)), Image.LANCZOS)
sch = Image.new("RGB", (H, H), BG)
sch.paste(sch_src, (0, (H - sch_src.height) // 2))

panels = [case, pcb, sch]
out = Image.new("RGB", (sum(p.width for p in panels) + GAP * (len(panels) + 1), H + 2 * GAP), BG)
x = GAP
for p in panels:
    out.paste(p, (x, GAP))
    x += p.width + GAP
out = fit(out, round(out.height * 2000 / out.width))
out.save(Path(__file__).with_name("hero.png"), optimize=True)  # 메타데이터 없이 저장
print(out.size)
