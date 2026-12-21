#!/usr/bin/env python3
"""本文に載せた手計算の数値をすべて標準ライブラリだけで検算する。"""
import math
from figs import rect_poly, hbb_of, hbb_iou, obb_iou

# 1. Soft-NMS の減衰値（s0=0.90, IoU=0.55）
s0, iou = 0.90, 0.55
s_hard = 0.0 if iou >= 0.5 else s0
s_lin = s0 * (1.0 - iou) if iou >= 0.3 else s0
s_gau = s0 * math.exp(-(iou ** 2) / 0.5)
print(f'[Soft-NMS] s0={s0}, IoU={iou}: hard={s_hard:.3f}, linear={s_lin:.3f}, gaussian(sigma=0.5)={s_gau:.3f}')
assert round(s_lin, 3) == 0.405
assert round(s_gau, 3) == 0.491

# 2. 斜め 45° の 2 枚の HBB IoU vs OBB IoU
p1 = rect_poly(-18.0, 0.0, 66.0, 110.0, 45.0)
p2 = rect_poly(+18.0, 0.0, 66.0, 110.0, 45.0)
ih = hbb_iou(hbb_of(p1), hbb_of(p2))
io = obb_iou(p1, p2)
print(f'[HBB vs OBB] 45deg, w=66, h=110, dx=36: HBB IoU={ih:.4f}, OBB IoU={io:.4f}')

# 3. ORCNN 3.2 節のロジット差の検算 (amodal=14, visible=10 -> sigmoid(4))
p_occ = 1.0 / (1.0 + math.exp(-(14.0 - 10.0)))
print(f'[ORCNN] sigmoid(14 - 10) = {p_occ:.4f} (paper: 0.982)')
assert round(p_occ, 3) == 0.982

# 4. HOTA Fig.1 の A, B, C 検算 (GT=100)
for name, tp, segs in [('A', 50, [50]), ('B', 70, [35, 35]), ('C', 100, [25, 25, 25, 25])]:
    fn = 100 - tp
    detA = tp / (tp + fn)
    assA = sum(L * (L / 100.0) for L in segs) / tp
    hota = math.sqrt(detA * assA)
    mota = (tp - (len(segs) - 1)) / 100.0
    idf1 = 2 * max(segs) / (100 + tp)
    print(f'[HOTA {name}] DetA={detA*100:.1f}%, AssA={assA*100:.1f}%, HOTA={hota*100:.1f}%, MOTA={mota*100:.1f}%, IDF1={idf1*100:.1f}%')

# 5. Zhang (2000) 平面ホモグラフィの視差ズレ Δr = h * R / (H_cam - h)
H_cam, R = 1200.0, 800.0
for h in (1.0, 50.0, 100.0):
    dr = h * R / (H_cam - h)
    print(f'[Parallax] H_cam={H_cam}mm, R={R}mm, h={h}mm -> dr={dr:.2f}mm')
assert round(1.0 * 800.0 / 1199.0, 2) == 0.67
assert round(50.0 * 800.0 / 1150.0, 1) == 34.8
assert round(100.0 * 800.0 / 1100.0, 1) == 72.7

print('ALL CHECKS PASSED')
