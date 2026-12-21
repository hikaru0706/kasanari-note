#!/usr/bin/env python3
"""重なりを読む のすべての図（src/fig/*.svg）を、数式と厳密幾何から描き出す。"""
import math, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'src' / 'fig'
OUT.mkdir(parents=True, exist_ok=True)

DEFS = '''<defs>
  <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--ink)"/></marker>
  <marker id="ahs" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" style="fill:var(--shu)"/></marker>
</defs>'''


def rect_poly(cx, cy, w, h, deg):
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    hw, hh = w / 2, h / 2
    return [(cx + x * c - y * s, cy + x * s + y * c)
            for x, y in [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]]


def poly_area(p):
    if len(p) < 3:
        return 0.0
    a = 0.0
    for i in range(len(p)):
        x1, y1 = p[i]
        x2, y2 = p[(i + 1) % len(p)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


def clip_poly(subj, clip):
    out = list(subj)
    for i in range(len(clip)):
        A, B = clip[i], clip[(i + 1) % len(clip)]
        inp, out = out, []
        if not inp:
            break
        def inside(P):
            return (B[0] - A[0]) * (P[1] - A[1]) - (B[1] - A[1]) * (P[0] - A[0]) >= 0
        def inter(P, Q):
            a1, b1 = B[1] - A[1], A[0] - B[0]
            c1 = a1 * A[0] + b1 * A[1]
            a2, b2 = Q[1] - P[1], P[0] - Q[0]
            c2 = a2 * P[0] + b2 * P[1]
            det = a1 * b2 - a2 * b1
            if abs(det) < 1e-9:
                return P
            return ((b2 * c1 - b1 * c2) / det, (a1 * c2 - a2 * c1) / det)
        S = inp[-1]
        for E in inp:
            if inside(E):
                if not inside(S):
                    out.append(inter(S, E))
                out.append(E)
            elif inside(S):
                out.append(inter(S, E))
            S = E
    return out


def obb_iou(p1, p2):
    inter = poly_area(clip_poly(p1, p2))
    return inter / (poly_area(p1) + poly_area(p2) - inter)


def hbb_of(p):
    xs, ys = [q[0] for q in p], [q[1] for q in p]
    return min(xs), min(ys), max(xs), max(ys)


def hbb_iou(a, b):
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = iw * ih
    ua = (a[2] - a[0]) * (a[3] - a[1])
    ub = (b[2] - b[0]) * (b[3] - b[1])
    return inter / (ua + ub - inter)


def fig_map():
    """1. 全体地図：6 層と 10 テーマ"""
    svg = f'''<svg viewBox="0 0 720 330" role="img" aria-label="重なり・遮蔽改善の 10 テーマの地図">
{DEFS}
<text x="12" y="22" font-size="12" font-weight="700" class="shu">最優先：重なり検出・分離に直結（1〜4）</text>
<rect class="bxs" x="12" y="32" width="160" height="72"/>
<text x="92" y="54" text-anchor="middle" font-size="12.5" font-weight="700">1. Copy-Paste</text>
<text x="92" y="72" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">単体マスクから重なり合成</text>
<text x="92" y="89" text-anchor="middle" font-size="10" class="mono">Ghiasi+ CVPR 2021</text>

<rect class="bxs" x="190" y="32" width="160" height="72"/>
<text x="270" y="54" text-anchor="middle" font-size="12.5" font-weight="700">2. Soft-NMS / OBB</text>
<text x="270" y="72" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">推論 1 行で 2 枚目を救う</text>
<text x="270" y="89" text-anchor="middle" font-size="10" class="mono">Bodla+ ICCV 2017</text>

<rect class="bxs" x="368" y="32" width="160" height="72"/>
<text x="448" y="54" text-anchor="middle" font-size="12.5" font-weight="700">3. BCNet</text>
<text x="448" y="72" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">上層・下層の 2 層 GCN 分離</text>
<text x="448" y="89" text-anchor="middle" font-size="10" class="mono">Ke+ CVPR 2021</text>

<rect class="bxs" x="546" y="32" width="162" height="72"/>
<text x="627" y="54" text-anchor="middle" font-size="12.5" font-weight="700">4. ORCNN / Amodal</text>
<text x="627" y="72" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">可視＋全体＋遮蔽を同時予測</text>
<text x="627" y="89" text-anchor="middle" font-size="10" class="mono">Follmann+ 19 / Li+ 16</text>

<path class="ars" d="M172,68 L188,68"/><path class="ars" d="M350,68 L366,68"/><path class="ars" d="M528,68 L544,68"/>

<text x="12" y="132" font-size="12" font-weight="700" style="fill:var(--ai)">次点：1 段検出器（RTMDet 等）の中身（5〜6）</text>
<rect class="bxa" x="12" y="142" width="338" height="66"/>
<text x="181" y="164" text-anchor="middle" font-size="12.5" font-weight="700">5. OTA（最適輸送ラベル割当 → SimOTA）</text>
<text x="181" y="182" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">密集時の曖昧アンカーを大域的に解消（Ge+ CVPR 2021）</text>
<text x="181" y="198" text-anchor="middle" font-size="10" class="mono">Sinkhorn-Knopp ・ Dynamic k ・ CrowdHuman MR 46.6%</text>

<rect class="bxa" x="368" y="142" width="340" height="66"/>
<text x="538" y="164" text-anchor="middle" font-size="12.5" font-weight="700">6. GFL / VarifocalNet（QFL・DFL・VFL）</text>
<text x="538" y="182" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">分類スコアと箱 IoU の統一・非対称損失（Li+ 20 / Zhang+ 21）</text>
<text x="538" y="198" text-anchor="middle" font-size="10" class="mono">スコア較正 ・ 類似クラス誤読 ・ IACS 上界 74.7 AP</text>

<text x="12" y="236" font-size="12" font-weight="700">底上げ：追跡・評価・注釈・カメラ幾何（7〜10）</text>
<rect class="bx" x="12" y="246" width="160" height="70"/>
<text x="92" y="268" text-anchor="middle" font-size="12.5" font-weight="700">7. HOTA</text>
<text x="92" y="286" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">DetA と AssA の分解評価</text>
<text x="92" y="303" text-anchor="middle" font-size="10" class="mono">Luiten+ IJCV 2021</text>

<rect class="bx" x="190" y="246" width="160" height="70"/>
<text x="270" y="268" text-anchor="middle" font-size="12.5" font-weight="700">8. OC-SORT</text>
<text x="270" y="286" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">遮蔽復帰を観測中心で直す</text>
<text x="270" y="303" text-anchor="middle" font-size="10" class="mono">Cao+ CVPR 2023</text>

<rect class="bx" x="368" y="246" width="160" height="70"/>
<text x="448" y="268" text-anchor="middle" font-size="12.5" font-weight="700">9. SAM 2</text>
<text x="448" y="286" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">録画から注釈下書き 8.4×</text>
<text x="448" y="303" text-anchor="middle" font-size="10" class="mono">Ravi+ ICLR 2025</text>

<rect class="bx" x="546" y="246" width="162" height="70"/>
<text x="627" y="268" text-anchor="middle" font-size="12.5" font-weight="700">10. Zhang (2000)</text>
<text x="627" y="286" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">平面較正・歪み・高さ視差</text>
<text x="627" y="303" text-anchor="middle" font-size="10" class="mono">IEEE TPAMI 2000</text>
</svg>'''
    (OUT / 'map.svg').write_text(svg, encoding='utf-8')


def fig_copypaste():
    """2. Copy-Paste の流れ"""
    svg = f'''<svg viewBox="0 0 720 210" role="img" aria-label="Simple Copy-Paste の合成と可視マスク引き算の図">
{DEFS}
<rect class="bx" x="12" y="28" width="165" height="145"/>
<text x="94" y="20" text-anchor="middle" font-size="12" font-weight="700">コピー元画像 I₁（LSJ 後）</text>
<rect x="46" y="52" width="56" height="82" rx="3" transform="rotate(-15 74 93)" fill="var(--shu-soft)" stroke="var(--shu)" stroke-width="1.8"/>
<text x="74" y="96" text-anchor="middle" font-size="11" class="shu" font-weight="700">切り抜き α</text>
<rect x="116" y="88" width="42" height="60" rx="3" fill="none" stroke="var(--muted)" stroke-dasharray="3 3"/>

<rect class="bx" x="210" y="28" width="165" height="145"/>
<text x="292" y="20" text-anchor="middle" font-size="12" font-weight="700">貼り付け先画像 I₂（LSJ 後）</text>
<rect x="266" y="58" width="58" height="84" rx="3" transform="rotate(12 295 100)" fill="var(--ai-soft)" stroke="var(--ai)" stroke-width="1.8"/>
<text x="295" y="104" text-anchor="middle" font-size="11" style="fill:var(--ai)" font-weight="700">元の物体</text>

<path class="ars" d="M180,100 L206,100"/>
<text x="193" y="92" text-anchor="middle" font-size="14" class="shu" font-weight="700">+</text>
<path class="ar" d="M378,100 L414,100"/>
<text x="396" y="90" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">α 合成</text>

<rect class="bx" x="418" y="28" width="290" height="145"/>
<text x="563" y="20" text-anchor="middle" font-size="12" font-weight="700">合成画像 I_new と更新後の正解マスク</text>
<rect x="468" y="58" width="58" height="84" rx="3" transform="rotate(12 497 100)" fill="var(--ai-soft)" stroke="var(--ai)" stroke-width="1.6"/>
<rect x="444" y="54" width="56" height="82" rx="3" transform="rotate(-15 472 95)" fill="var(--paper)" stroke="var(--shu)" stroke-width="2"/>
<text x="472" y="98" text-anchor="middle" font-size="11" class="shu" font-weight="700">上（貼付）</text>

<text x="546" y="70" font-size="11.5" font-weight="700">正解マスクの更新</text>
<text x="546" y="90" font-size="11">・上：貼ったマスクをそのまま追加</text>
<text x="546" y="108" font-size="11" style="fill:var(--ai)">・下（可視）：元のマスク − α</text>
<text x="546" y="126" font-size="11" style="fill:var(--muted)">・下（全体）：元のマスクを保持</text>
<text x="546" y="144" font-size="10.5" style="fill:var(--muted)">※完全遮蔽された下物体は除外</text>
<text x="12" y="196" font-size="11" class="mono">I_new = I₁ ⊙ α + I₂ ⊙ (1 − α)　（ガウスぼかし無しの二値マスク α でも同等の AP）</text>
</svg>'''
    (OUT / 'copypaste.svg').write_text(svg, encoding='utf-8')


def fig_softnms():
    """3. Soft-NMS のスコア減衰曲線（s0 = 0.90）"""
    x0, y0, pw, ph = 64, 24, 610, 196
    s0 = 0.90
    def pt(iou, sc):
        return x0 + iou * pw, y0 + (1.0 - sc) * ph

    # 座標軸とグリッド
    lines = []
    for i in range(6):
        v = i * 0.2
        gx = x0 + v * pw
        gy = y0 + (1.0 - v) * ph
        lines.append(f'<line x1="{gx:.1f}" y1="{y0}" x2="{gx:.1f}" y2="{y0+ph}" class="ln2" opacity="0.5"/>')
        lines.append(f'<text x="{gx:.1f}" y="{y0+ph+18}" text-anchor="middle" font-size="11" class="mono">{v:.1f}</text>')
        lines.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x0+pw}" y2="{gy:.1f}" class="ln2" opacity="0.5"/>')
        lines.append(f'<text x="{x0-8}" y="{gy+4:.1f}" text-anchor="end" font-size="11" class="mono">{v:.1f}</text>')

    # 標準 NMS (Nt=0.5)
    p_hard = [pt(0, s0), pt(0.5, s0), pt(0.5, 0), pt(1.0, 0)]
    d_hard = 'M ' + ' L '.join(f'{x:.1f},{y:.1f}' for x, y in p_hard)

    # 線形 Soft-NMS (Nt=0.3)
    p_lin = [pt(0, s0), pt(0.3, s0), pt(0.3, s0 * 0.7), pt(1.0, 0)]
    d_lin = 'M ' + ' L '.join(f'{x:.1f},{y:.1f}' for x, y in p_lin)

    # ガウス Soft-NMS (sigma=0.5)
    p_gau = [pt(k / 100, s0 * math.exp(-((k / 100) ** 2) / 0.5)) for k in range(101)]
    d_gau = 'M ' + ' L '.join(f'{x:.1f},{y:.1f}' for x, y in p_gau)

    # IoU = 0.55 の比較点
    xm, _ = pt(0.55, 0)
    y_g = pt(0.55, s0 * math.exp(-(0.55 ** 2) / 0.5))[1]
    y_l = pt(0.55, s0 * (1 - 0.55))[1]
    y_h = pt(0.55, 0)[1]

    svg = f'''<svg viewBox="0 0 720 264" role="img" aria-label="標準 NMS と Soft-NMS（線形・ガウス）のスコア減衰曲線">
{''.join(lines)}
<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" class="ln"/>
<line x1="{xm:.1f}" y1="{y0}" x2="{xm:.1f}" y2="{y0+ph}" stroke="var(--muted)" stroke-width="1" stroke-dasharray="2 2"/>
<path d="{d_hard}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-dasharray="6 4"/>
<path d="{d_lin}" fill="none" stroke="var(--ai)" stroke-width="2.2"/>
<path d="{d_gau}" fill="none" stroke="var(--shu)" stroke-width="2.6"/>

<circle cx="{xm:.1f}" cy="{y_g:.1f}" r="4.2" style="fill:var(--shu)"/>
<circle cx="{xm:.1f}" cy="{y_l:.1f}" r="4.2" style="fill:var(--ai)"/>
<circle cx="{xm:.1f}" cy="{y_h:.1f}" r="4.2" style="fill:var(--ink)"/>

<text x="{xm+8:.1f}" y="{y_g-4:.1f}" font-size="11" class="mono" style="fill:var(--shu)">IoU=0.55: ガウス 0.491</text>
<text x="{xm+8:.1f}" y="{y_l+12:.1f}" font-size="11" class="mono" style="fill:var(--ai)">線形 0.405</text>
<text x="{xm+8:.1f}" y="{y_h-6:.1f}" font-size="11" class="mono" style="fill:var(--ink)">標準 NMS 0.000（消滅）</text>

<text x="{x0+pw/2:.1f}" y="{y0+ph+38}" text-anchor="middle" font-size="12">採用箱 M との重なり IoU(M, bᵢ)</text>
<text x="18" y="{y0+ph/2:.1f}" text-anchor="middle" font-size="12" transform="rotate(-90 18 {y0+ph/2:.1f})">減衰後スコア sᵢ</text>

<line x1="90" y1="14" x2="118" y2="14" stroke="var(--ink)" stroke-width="2" stroke-dasharray="6 4"/>
<text x="124" y="18" font-size="11">標準 NMS (Nₜ=0.5)</text>
<line x1="252" y1="14" x2="280" y2="14" stroke="var(--ai)" stroke-width="2.2"/>
<text x="286" y="18" font-size="11">Soft-NMS 線形 (Nₜ=0.3)</text>
<line x1="440" y1="14" x2="468" y2="14" stroke="var(--shu)" stroke-width="2.6"/>
<text x="474" y="18" font-size="11">Soft-NMS ガウス (σ=0.5)</text>
</svg>'''
    (OUT / 'softnms.svg').write_text(svg, encoding='utf-8')


def fig_hbb_obb():
    """4. 斜め 45° の 2 枚で HBB IoU と OBB IoU の乖離を示す厳密幾何図"""
    # 2 枚の長方形 (w=66, h=110), 45° 傾き, 中心を横に 36 px ずらす
    w, h, deg, dx = 66.0, 110.0, 45.0, 36.0
    p1_l = rect_poly(172 - dx / 2, 126, w, h, deg)
    p2_l = rect_poly(172 + dx / 2, 126, w, h, deg)
    hb1, hb2 = hbb_of(p1_l), hbb_of(p2_l)
    iou_h = hbb_iou(hb1, hb2)
    iou_o = obb_iou(p1_l, p2_l)

    p1_r = rect_poly(536 - dx / 2, 126, w, h, deg)
    p2_r = rect_poly(536 + dx / 2, 126, w, h, deg)
    inter_p = clip_poly(p1_r, p2_r)

    def pts_str(p):
        return ' '.join(f'{x:.1f},{y:.1f}' for x, y in p)

    # HBB の重なり領域
    ix1, iy1 = max(hb1[0], hb2[0]), max(hb1[1], hb2[1])
    ix2, iy2 = min(hb1[2], hb2[2]), min(hb1[3], hb2[3])

    svg = f'''<svg viewBox="0 0 720 250" role="img" aria-label="軸平行枠 HBB と回転枠 OBB での IoU の違い">
<text x="172" y="22" text-anchor="middle" font-size="13" font-weight="700">軸平行枠（HBB）で測る</text>
<rect x="{ix1:.1f}" y="{iy1:.1f}" width="{ix2-ix1:.1f}" height="{iy2-iy1:.1f}" fill="var(--shu-soft)" stroke="none"/>
<polygon points="{pts_str(p1_l)}" fill="var(--paper)" stroke="var(--ink)" stroke-width="1.4" opacity="0.8"/>
<polygon points="{pts_str(p2_l)}" fill="var(--paper)" stroke="var(--ink)" stroke-width="1.4" opacity="0.8"/>
<rect x="{hb1[0]:.1f}" y="{hb1[1]:.1f}" width="{hb1[2]-hb1[0]:.1f}" height="{hb1[3]-hb1[1]:.1f}" fill="none" stroke="var(--ai)" stroke-width="1.8" stroke-dasharray="5 3"/>
<rect x="{hb2[0]:.1f}" y="{hb2[1]:.1f}" width="{hb2[2]-hb2[0]:.1f}" height="{hb2[3]-hb2[1]:.1f}" fill="none" stroke="var(--shu)" stroke-width="1.8" stroke-dasharray="5 3"/>
<text x="172" y="226" text-anchor="middle" font-size="12.5" class="mono" style="fill:var(--shu)">HBB IoU = {iou_h:.3f}（余白が重なり過大）</text>

<line x1="360" y1="16" x2="360" y2="236" class="ln2"/>

<text x="536" y="22" text-anchor="middle" font-size="13" font-weight="700">回転枠（OBB / マスク）で測る</text>
<polygon points="{pts_str(p1_r)}" fill="var(--ai-soft)" stroke="var(--ai)" stroke-width="1.8"/>
<polygon points="{pts_str(p2_r)}" fill="var(--paper)" fill-opacity="0.7" stroke="var(--ink)" stroke-width="1.8"/>
<polygon points="{pts_str(inter_p)}" fill="var(--shu)" fill-opacity="0.32" stroke="var(--shu)" stroke-width="1.6"/>
<text x="536" y="226" text-anchor="middle" font-size="12.5" class="mono" style="fill:var(--ai)">OBB IoU = {iou_o:.3f}（実物どうしの重なりだけ）</text>
</svg>'''
    (OUT / 'hbb_obb.svg').write_text(svg, encoding='utf-8')
    return iou_h, iou_o


def fig_bilayer_amodal():
    """5. BCNet（2 層 GCN）vs ORCNN（可視・全体・遮蔽）"""
    svg = f'''<svg viewBox="0 0 720 262" role="img" aria-label="BCNet と ORCNN のマスク予測構造の比較">
{DEFS}
<text x="176" y="22" text-anchor="middle" font-size="13" font-weight="700">BCNet：上層と下層の 2 層 GCN</text>
<rect class="bx" x="14" y="96" width="66" height="48"/>
<text x="47" y="117" text-anchor="middle" font-size="11">RoI 特徴</text>
<text x="47" y="133" text-anchor="middle" font-size="9.5" class="mono">14×14×256</text>

<path class="ars" d="M80,108 L108,68"/>
<rect class="bxs" x="110" y="42" width="118" height="52"/>
<text x="169" y="63" text-anchor="middle" font-size="11.5" font-weight="700" class="shu">第 1 GCN（上層）</text>
<text x="169" y="80" text-anchor="middle" font-size="10">隠す側 occluder</text>

<path class="ars" d="M228,68 L254,68"/>
<rect class="bx" x="256" y="46" width="84" height="44"/>
<text x="298" y="65" text-anchor="middle" font-size="10.5">上層の輪郭</text>
<text x="298" y="80" text-anchor="middle" font-size="10.5">＋ マスク</text>

<path class="ar" d="M80,132 L134,174"/>
<path class="ars" d="M169,94 L169,144"/>
<circle cx="169" cy="154" r="9" class="bx"/>
<text x="169" y="158" text-anchor="middle" font-size="12" font-weight="700">+</text>
<path class="ar" d="M169,163 L169,178"/>

<rect class="bxa" x="110" y="180" width="118" height="52"/>
<text x="169" y="201" text-anchor="middle" font-size="11.5" font-weight="700" style="fill:var(--ai)">第 2 GCN（下層）</text>
<text x="169" y="218" text-anchor="middle" font-size="10">隠される側 occludee</text>
<path class="ar" d="M228,206 L254,206"/>
<rect class="bx" x="256" y="184" width="84" height="44"/>
<text x="298" y="203" text-anchor="middle" font-size="10.5">対象の輪郭</text>
<text x="298" y="218" text-anchor="middle" font-size="10.5">＋ マスク</text>

<line x1="358" y1="12" x2="358" y2="250" class="ln2"/>

<text x="542" y="22" text-anchor="middle" font-size="13" font-weight="700">ORCNN：可視・全体・遮蔽の 3 出力</text>
<rect class="bx" x="376" y="108" width="66" height="48"/>
<text x="409" y="129" text-anchor="middle" font-size="11">RoI 特徴</text>
<text x="409" y="145" text-anchor="middle" font-size="9.5" class="mono">amodal 箱</text>

<path class="ar" d="M442,120 L476,68"/>
<rect class="bxa" x="478" y="42" width="104" height="48"/>
<text x="530" y="63" text-anchor="middle" font-size="11" font-weight="700" style="fill:var(--ai)">Amodal 枝</text>
<text x="530" y="79" text-anchor="middle" font-size="10">全体ロジット</text>
<path class="ar" d="M582,66 L618,66"/>
<rect class="bx" x="620" y="46" width="86" height="40"/>
<text x="663" y="70" text-anchor="middle" font-size="11">全体マスク</text>

<path class="ar" d="M442,144 L476,196"/>
<rect class="bx" x="478" y="176" width="104" height="48"/>
<text x="530" y="197" text-anchor="middle" font-size="11" font-weight="700">Visible 枝</text>
<text x="530" y="213" text-anchor="middle" font-size="10">可視ロジット</text>
<path class="ar" d="M582,200 L618,200"/>
<rect class="bx" x="620" y="180" width="86" height="40"/>
<text x="663" y="204" text-anchor="middle" font-size="11">可視マスク</text>

<path class="ars" d="M530,90 L530,118"/>
<path class="ars" d="M530,176 L530,146"/>
<rect class="bxs" x="474" y="120" width="112" height="26"/>
<text x="530" y="137" text-anchor="middle" font-size="10" class="mono" style="fill:var(--shu)">AM − ReLU(VM)</text>
<path class="ars" d="M586,133 L618,133"/>
<rect class="bxs" x="620" y="113" width="86" height="40"/>
<text x="663" y="137" text-anchor="middle" font-size="11" class="shu" font-weight="700">遮蔽マスク</text>
</svg>'''
    (OUT / 'bilayer_amodal.svg').write_text(svg, encoding='utf-8')


def fig_qfl_vfl():
    """6. QFL と VFL の損失曲線（正例 q=0.8 と負例 q=0）"""
    x0, y0, pw, ph = 64, 28, 610, 196
    ymax = 3.0
    def pt(p, L):
        return x0 + p * pw, y0 + (1.0 - min(L, ymax) / ymax) * ph

    def qfl(p, y, beta=2.0):
        p = max(1e-5, min(1 - 1e-5, p))
        ce = -((1 - y) * math.log(1 - p) + y * math.log(p))
        return (abs(y - p) ** beta) * ce

    def vfl(p, q, alpha=0.75, gamma=2.0):
        p = max(1e-5, min(1 - 1e-5, p))
        if q > 0:
            return -q * (q * math.log(p) + (1 - q) * math.log(1 - p))
        return -alpha * (p ** gamma) * math.log(1 - p)

    grid = []
    for i in range(6):
        v = i * 0.2
        gx = x0 + v * pw
        grid.append(f'<line x1="{gx:.1f}" y1="{y0}" x2="{gx:.1f}" y2="{y0+ph}" class="ln2" opacity="0.45"/>')
        grid.append(f'<text x="{gx:.1f}" y="{y0+ph+18}" text-anchor="middle" font-size="11" class="mono">{v:.1f}</text>')
    for lv in [0.0, 1.0, 2.0, 3.0]:
        gy = y0 + (1.0 - lv / ymax) * ph
        grid.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x0+pw}" y2="{gy:.1f}" class="ln2" opacity="0.45"/>')
        grid.append(f'<text x="{x0-8}" y="{gy+4:.1f}" text-anchor="end" font-size="11" class="mono">{lv:.1f}</text>')

    ps = [k / 120 for k in range(2, 119)]
    def path_of(fn):
        return 'M ' + ' L '.join(f'{pt(p, fn(p))[0]:.1f},{pt(p, fn(p))[1]:.1f}' for p in ps)

    d_q_pos = path_of(lambda p: qfl(p, 0.8))
    d_v_pos = path_of(lambda p: vfl(p, 0.8))
    d_v_neg = path_of(lambda p: vfl(p, 0.0))

    xq8 = x0 + 0.8 * pw
    svg = f'''<svg viewBox="0 0 720 268" role="img" aria-label="QFL と VFL の損失曲線（目標 IoU 0.8 と負例 0）">
{''.join(grid)}
<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" class="ln"/>
<line x1="{xq8:.1f}" y1="{y0}" x2="{xq8:.1f}" y2="{y0+ph}" stroke="var(--muted)" stroke-width="1" stroke-dasharray="3 3"/>
<text x="{xq8:.1f}" y="{y0+14}" text-anchor="middle" font-size="10.5" class="mono">最適点 p = q = 0.8</text>

<path d="{d_v_pos}" fill="none" stroke="var(--shu)" stroke-width="2.5"/>
<path d="{d_q_pos}" fill="none" stroke="var(--ai)" stroke-width="2.3"/>
<path d="{d_v_neg}" fill="none" stroke="var(--ink)" stroke-width="1.8" stroke-dasharray="5 4"/>

<text x="{x0+pw/2:.1f}" y="{y0+ph+38}" text-anchor="middle" font-size="12">予測スコア p（シグモイド出力）</text>
<text x="18" y="{y0+ph/2:.1f}" text-anchor="middle" font-size="12" transform="rotate(-90 18 {y0+ph/2:.1f})">損失値</text>

<line x1="76" y1="15" x2="104" y2="15" stroke="var(--shu)" stroke-width="2.5"/>
<text x="110" y="19" font-size="11">VFL 正例 (q=0.8)：減衰なし・q 倍</text>
<line x1="312" y1="15" x2="340" y2="15" stroke="var(--ai)" stroke-width="2.3"/>
<text x="346" y="19" font-size="11">QFL 正例 (y=0.8, β=2)</text>
<line x1="496" y1="15" x2="524" y2="15" stroke="var(--ink)" stroke-width="1.8" stroke-dasharray="5 4"/>
<text x="530" y="19" font-size="11">VFL 負例 (q=0, α=0.75)</text>
</svg>'''
    (OUT / 'qfl_vfl.svg').write_text(svg, encoding='utf-8')


def fig_hota_decomp():
    """7. HOTA の 5 誤差分解木"""
    svg = f'''<svg viewBox="0 0 720 245" role="img" aria-label="HOTA を位置・検出・対応付けの 5 誤差へ分解する木">
{DEFS}
<rect class="bxs" x="280" y="14" width="160" height="38"/>
<text x="360" y="38" text-anchor="middle" font-size="14" font-weight="700" class="shu">HOTA（総合点）</text>

<path class="ar" d="M320,52 L176,84"/>
<path class="ar" d="M400,52 L544,84"/>
<text x="220" y="72" font-size="10.5" style="fill:var(--muted)">α=0.05..0.95 平均</text>

<rect class="bx" x="96" y="86" width="160" height="38"/>
<text x="176" y="109" text-anchor="middle" font-size="12.5" font-weight="700">LocA（位置精度）</text>

<rect class="bxa" x="454" y="86" width="180" height="38"/>
<text x="544" y="109" text-anchor="middle" font-size="12.5" font-weight="700" style="fill:var(--ai)">HOTA_α = √(DetA·AssA)</text>

<path class="ar" d="M500,124 L374,154"/>
<path class="ar" d="M588,124 L610,154"/>

<rect class="bx" x="242" y="156" width="196" height="34"/>
<text x="340" y="177" text-anchor="middle" font-size="12" font-weight="700">DetA_α（検出精度）</text>

<rect class="bx" x="476" y="156" width="228" height="34"/>
<text x="590" y="177" text-anchor="middle" font-size="12" font-weight="700">AssA_α（対応付け精度）</text>

<path class="ar" d="M294,190 L264,206"/><path class="ar" d="M386,190 L402,206"/>
<path class="ar" d="M540,190 L526,206"/><path class="ar" d="M640,190 L656,206"/>

<rect class="bx" x="200" y="208" width="124" height="28"/>
<text x="262" y="226" text-anchor="middle" font-size="11">DetRe（見逃し）</text>
<rect class="bx" x="336" y="208" width="124" height="28"/>
<text x="398" y="226" text-anchor="middle" font-size="11">DetPr（誤検出）</text>

<rect class="bx" x="472" y="208" width="114" height="28"/>
<text x="529" y="226" text-anchor="middle" font-size="11">AssRe（分断）</text>
<rect class="bx" x="596" y="208" width="114" height="28"/>
<text x="653" y="226" text-anchor="middle" font-size="11">AssPr（乗移り）</text>

<text x="16" y="170" font-size="11" style="fill:var(--muted)">誤差の切り分け：</text>
<text x="16" y="188" font-size="11" style="fill:var(--muted)">DetA が低い → 検出器</text>
<text x="16" y="206" font-size="11" style="fill:var(--muted)">AssA が低い → 追跡器</text>
<text x="16" y="224" font-size="11" style="fill:var(--muted)">LocA が低い → 箱・マスク形</text>
</svg>'''
    (OUT / 'hota_decomp.svg').write_text(svg, encoding='utf-8')


def fig_parallax():
    """8. 平面ホモグラフィにおける高さ h の視差ズレ"""
    svg = f'''<svg viewBox="0 0 720 250" role="img" aria-label="高さのある物体を平面ホモグラフィで射影したときの視差ズレ">
{DEFS}
<!-- カメラ光学中心 -->
<circle cx="96" cy="34" r="6" style="fill:var(--ink)"/>
<text x="112" y="38" font-size="12" font-weight="700">カメラ光学中心（高さ H_cam）</text>
<line x1="96" y1="40" x2="96" y2="206" class="ln2"/>
<text x="86" y="128" text-anchor="end" font-size="11.5" class="mono">H_cam</text>

<!-- 卓面 Z = 0 -->
<line x1="40" y1="206" x2="684" y2="206" stroke="var(--ink)" stroke-width="2"/>
<text x="52" y="224" font-size="11.5">光軸の足（R = 0）</text>
<text x="680" y="224" text-anchor="end" font-size="11.5" style="fill:var(--muted)">卓面 Z = 0（ホモグラフィの仮定平面）</text>

<!-- 高さ h の物体 -->
<rect x="406" y="140" width="44" height="66" fill="var(--ai-soft)" stroke="var(--ai)" stroke-width="1.8"/>
<text x="428" y="176" text-anchor="middle" font-size="11" style="fill:var(--ai)" font-weight="700">高さ h</text>

<!-- 光線：光学中心 (96,34) から天面中心 (428,140) を通り Z=0 (y=206) へ -->
<!-- t = (206-34)/(140-34) = 172/106 = 1.6226 => x' = 96 + 332*1.6226 = 634.7 -->
<line x1="96" y1="34" x2="635" y2="206" stroke="var(--shu)" stroke-width="2"/>
<circle cx="428" cy="140" r="4" style="fill:var(--ai)"/>
<circle cx="635" cy="206" r="4.5" style="fill:var(--shu)"/>
<text x="438" y="132" font-size="11" style="fill:var(--ai)">天面の本当の位置 (R, h)</text>
<text x="635" y="194" text-anchor="middle" font-size="11" class="shu" font-weight="700">射影位置 R&apos;</text>

<!-- 距離 R と ズレ Δr -->
<path class="ar" d="M96,238 L428,238"/>
<text x="262" y="234" text-anchor="middle" font-size="11.5" class="mono">水平距離 R</text>
<path class="ars" d="M430,238 L633,238"/>
<text x="532" y="234" text-anchor="middle" font-size="11.5" class="mono" style="fill:var(--shu)">視差ズレ Δr = h·R / (H_cam − h)</text>

<!-- 具体例ボックス -->
<rect class="bxs" x="456" y="24" width="246" height="68"/>
<text x="468" y="44" font-size="11.5" font-weight="700" class="shu">例：H_cam = 1200 mm, R = 800 mm</text>
<text x="468" y="63" font-size="11" class="mono">h =   1 mm → Δr =  0.7 mm</text>
<text x="468" y="80" font-size="11" class="mono" style="fill:var(--shu)">h =  50 mm → Δr = 34.8 mm</text>
</svg>'''
    (OUT / 'parallax.svg').write_text(svg, encoding='utf-8')


if __name__ == '__main__':
    fig_map()
    fig_copypaste()
    fig_softnms()
    iou_h, iou_o = fig_hbb_obb()
    fig_bilayer_amodal()
    fig_qfl_vfl()
    fig_hota_decomp()
    fig_parallax()
    print(f'generated 8 SVGs in {OUT} (HBB IoU={iou_h:.4f}, OBB IoU={iou_o:.4f})')
