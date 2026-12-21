#!/usr/bin/env python3
"""重なりを読む の OGP 画像（1200x630）を和紙・墨・朱・藍の体裁で生成する。"""
import os, pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
OUT = ROOT / 'public' / 'og.png'

W, H = 1200, 630
PAPER = (243, 236, 220)
PAPER2 = (233, 223, 200)
INK = (31, 27, 22)
MUTED = (106, 97, 82)
SHU = (168, 67, 42)
AI = (40, 78, 110)

im = Image.new('RGB', (W, H), PAPER)
d = ImageDraw.Draw(im)

# 外枠（太い墨線）
d.rectangle([0, 0, W - 1, H - 1], outline=INK, width=16)

# フォント探索
def pick_font(candidates, size):
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

BOLD_CANDS = [
    '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
    '/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
]
REG_CANDS = [
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
]

f_small = pick_font(REG_CANDS, 22)
f_title = pick_font(BOLD_CANDS, 74)
f_sub = pick_font(REG_CANDS, 28)
f_h2 = pick_font(BOLD_CANDS, 24)
f_item = pick_font(REG_CANDS, 21)
f_yr = pick_font(REG_CANDS, 18)

# 左カラム
d.text((68, 128), 'kasanari-note.web.app', font=f_small, fill=SHU)
d.text((64, 176), '重なりを読む', font=f_title, fill=INK)
d.text((68, 294), '重なった物体を、分け、追い、測る', font=f_sub, fill=INK)
d.text((68, 340), '10 テーマ・12 本の論文を', font=f_sub, fill=INK)
d.text((68, 386), '式・原文の表・ブラウザ実験で読む。', font=f_sub, fill=INK)

# 重なりカードのミニアイコン装飾（左下）
d.rectangle([72, 468, 134, 548], fill=PAPER2, outline=AI, width=3)
d.rectangle([106, 456, 168, 536], fill=PAPER, outline=SHU, width=3)
d.text((192, 486), 'データ増強・NMS・2層・アモーダル', font=f_yr, fill=MUTED)
d.text((192, 514), '最適輸送・品質損失・追跡評価・幾何', font=f_yr, fill=MUTED)

# 右カラム（10 テーマ一覧カード）
bx0, by0, bx1, by1 = 608, 66, 1134, 564
d.rectangle([bx0, by0, bx1, by1], fill=PAPER2, outline=INK, width=2)
d.text((bx0 + 28, by0 + 22), '扱う 10 テーマ（12 論文）', font=f_h2, fill=SHU)
d.line([(bx0 + 28, by0 + 60), (bx1 - 28, by0 + 60)], fill=INK, width=1)

items = [
    ('1. Simple Copy-Paste', 'CVPR 2021'),
    ('2. Soft-NMS / 回転枠 OBB', 'ICCV 2017'),
    ('3. BCNet（2 層 GCN）', 'CVPR 2021'),
    ('4. ORCNN / Amodal', 'WACV 2019'),
    ('5. OTA（最適輸送割当）', 'CVPR 2021'),
    ('6. GFL / VarifocalNet', '2020–2021'),
    ('7. HOTA（DetA / AssA）', 'IJCV 2021'),
    ('8. OC-SORT（観測中心）', 'CVPR 2023'),
    ('9. SAM 2（自動注釈下書き）', 'ICLR 2025'),
    ('10. Zhang カメラ較正・視差', 'TPAMI 2000'),
]
y = by0 + 74
for i, (name, yr) in enumerate(items):
    col = SHU if i < 4 else (AI if i < 6 else INK)
    d.text((bx0 + 28, y), name, font=f_item, fill=INK)
    tw = d.textlength(yr, font=f_yr)
    d.text((bx1 - 28 - tw, y + 3), yr, font=f_yr, fill=col)
    if i < len(items) - 1:
        d.line([(bx0 + 28, y + 34), (bx1 - 28, y + 34)], fill=(211, 198, 168), width=1)
    y += 41

im.save(OUT, optimize=True)
print('saved', OUT, im.size)
