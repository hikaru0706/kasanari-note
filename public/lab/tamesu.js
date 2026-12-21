/* 重なりを読む ― 実験 1（扇形・V 字の重なりと NMS）と実験 2（HOTA の DetA / AssA 分解） */
(function () {
  'use strict';

  /* ===== 幾何ユーティリティ（厳密な凸多角形クリッピングで OBB IoU を計算） ===== */
  function rectPoly(cx, cy, w, h, deg) {
    const rad = deg * Math.PI / 180;
    const c = Math.cos(rad), s = Math.sin(rad);
    const hw = w / 2, hh = h / 2;
    const pts = [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]];
    return pts.map(([x, y]) => [cx + x * c - y * s, cy + x * s + y * c]);
  }

  function polyArea(p) {
    if (p.length < 3) return 0;
    let a = 0;
    for (let i = 0; i < p.length; i++) {
      const [x1, y1] = p[i], [x2, y2] = p[(i + 1) % p.length];
      a += x1 * y2 - x2 * y1;
    }
    return Math.abs(a) / 2;
  }

  function clipPoly(subject, clip) {
    let out = subject.slice();
    for (let i = 0; i < clip.length; i++) {
      const A = clip[i], B = clip[(i + 1) % clip.length];
      const inp = out;
      out = [];
      if (!inp.length) break;
      const inside = (P) => (B[0] - A[0]) * (P[1] - A[1]) - (B[1] - A[1]) * (P[0] - A[0]) >= 0;
      const intersect = (P, Q) => {
        const a1 = B[1] - A[1], b1 = A[0] - B[0], c1 = a1 * A[0] + b1 * A[1];
        const a2 = Q[1] - P[1], b2 = P[0] - Q[0], c2 = a2 * P[0] + b2 * P[1];
        const det = a1 * b2 - a2 * b1;
        if (Math.abs(det) < 1e-9) return P;
        return [(b2 * c1 - b1 * c2) / det, (a1 * c2 - a2 * c1) / det];
      };
      let S = inp[inp.length - 1];
      for (const E of inp) {
        if (inside(E)) {
          if (!inside(S)) out.push(intersect(S, E));
          out.push(E);
        } else if (inside(S)) {
          out.push(intersect(S, E));
        }
        S = E;
      }
    }
    return out;
  }

  function polyIoU(p1, p2) {
    const inter = polyArea(clipPoly(p1, p2));
    const u = polyArea(p1) + polyArea(p2) - inter;
    return u > 0 ? inter / u : 0;
  }

  function hbbOf(poly) {
    let x1 = Infinity, y1 = Infinity, x2 = -Infinity, y2 = -Infinity;
    for (const [x, y] of poly) {
      if (x < x1) x1 = x; if (y < y1) y1 = y;
      if (x > x2) x2 = x; if (y > y2) y2 = y;
    }
    return [x1, y1, x2, y2];
  }

  function hbbIoU(a, b) {
    const ix1 = Math.max(a[0], b[0]), iy1 = Math.max(a[1], b[1]);
    const ix2 = Math.min(a[2], b[2]), iy2 = Math.min(a[3], b[3]);
    const iw = Math.max(0, ix2 - ix1), ih = Math.max(0, iy2 - iy1);
    const inter = iw * ih;
    const ua = (a[2] - a[0]) * (a[3] - a[1]);
    const ub = (b[2] - b[0]) * (b[3] - b[1]);
    return (ua + ub - inter) > 0 ? inter / (ua + ub - inter) : 0;
  }

  /* ===== 実験 1：重なりと NMS ===== */
  const nmsRoot = document.getElementById('knms');
  if (nmsRoot) {
    const st = { layout: 'v', mode: 'hard-hbb', step: 38, ang: 28, th: 0.50, cut: 0.35 };
    const W = 74, H = 108;

    function buildCards() {
      const cards = [];
      if (st.layout === 'v') {
        const dx = st.step * 0.72;
        cards.push({ id: '1', cx: 360 - dx / 2, cy: 162, deg: -st.ang, s0: 0.94, dup: false });
        cards.push({ id: '2', cx: 360 + dx / 2, cy: 162, deg: st.ang, s0: 0.86, dup: false });
      } else if (st.layout === 'fan5') {
        const n = 5;
        for (let i = 0; i < n; i++) {
          const t = i - (n - 1) / 2;
          const deg = t * (st.ang * 0.48);
          const cx = 360 + t * st.step * 0.95;
          const cy = 166 + t * t * 5.5;
          cards.push({ id: String(i + 1), cx, cy, deg, s0: 0.95 - i * 0.04, dup: false });
        }
      } else {
        const n = 4;
        for (let i = 0; i < n; i++) {
          const t = i - (n - 1) / 2;
          const cx = 360 + t * 10;
          const cy = 160 + t * st.step * 0.78;
          cards.push({ id: String(i + 1), cx, cy, deg: st.ang * 0.45, s0: 0.94 - i * 0.04, dup: false });
        }
      }
      // 1 枚目に密着した偽重複候補（IoU ~ 0.85）を追加
      const c0 = cards[0];
      cards.push({ id: '重複', cx: c0.cx + 4, cy: c0.cy + 4, deg: c0.deg + 2, s0: 0.78, dup: true });
      for (const c of cards) {
        c.poly = rectPoly(c.cx, c.cy, W, H, c.deg);
        c.hbb = hbbOf(c.poly);
      }
      return cards;
    }

    function runNMS(cards) {
      const pool = cards.map((c, idx) => ({ ...c, idx, score: c.s0, kept: false, order: -1 }));
      const out = [];
      let order = 1;
      const useObb = st.mode === 'hard-obb';
      const rem = pool.slice();
      while (rem.length) {
        rem.sort((a, b) => b.score - a.score);
        const top = rem.shift();
        if (top.score < st.cut) {
          top.kept = false;
          out.push(top);
          continue;
        }
        top.kept = true;
        top.order = order++;
        out.push(top);
        for (const o of rem) {
          const iou = useObb ? polyIoU(top.poly, o.poly) : hbbIoU(top.hbb, o.hbb);
          if (st.mode === 'hard-hbb' || st.mode === 'hard-obb') {
            if (iou >= st.th) o.score = 0;
          } else if (st.mode === 'lin-hbb') {
            if (iou >= st.th) o.score = o.score * (1 - iou);
          } else if (st.mode === 'gau-hbb') {
            o.score = o.score * Math.exp(-(iou * iou) / st.th);
          }
        }
      }
      out.sort((a, b) => a.idx - b.idx);
      return out;
    }

    function renderNMS() {
      const cards = buildCards();
      const res = runNMS(cards);
      const iouH = hbbIoU(cards[0].hbb, cards[1].hbb);
      const iouO = polyIoU(cards[0].poly, cards[1].poly);

      const reals = res.filter(c => !c.dup);
      const tp = reals.filter(c => c.kept).length;
      const fn = reals.length - tp;
      const fp = res.filter(c => c.dup && c.kept).length;

      let svg = `<svg viewBox="0 0 720 315" role="img" aria-label="重なり矩形に対する NMS 結果の可視化">`;
      // HBB を先に薄く描く（OBB モード以外）
      if (st.mode !== 'hard-obb') {
        for (const c of res) {
          if (c.dup) continue;
          const [x1, y1, x2, y2] = c.hbb;
          svg += `<rect x="${x1.toFixed(1)}" y="${y1.toFixed(1)}" width="${(x2 - x1).toFixed(1)}" height="${(y2 - y1).toFixed(1)}" fill="none" stroke="var(--ai)" stroke-width="1" stroke-dasharray="4 3" opacity="${c.kept ? '0.65' : '0.35'}"/>`;
        }
      }
      // 各カード本体（多角形）
      for (const c of res) {
        const pts = c.poly.map(p => p.map(v => v.toFixed(1)).join(',')).join(' ');
        if (c.dup) {
          const stCol = c.kept ? 'var(--shu)' : 'var(--muted)';
          svg += `<polygon points="${pts}" fill="none" stroke="${stCol}" stroke-width="${c.kept ? 2 : 1.1}" stroke-dasharray="3 3" opacity="${c.kept ? 0.95 : 0.45}"/>`;
        } else if (c.kept) {
          svg += `<polygon points="${pts}" fill="var(--paper)" fill-opacity="0.88" stroke="var(--ink)" stroke-width="2"/>`;
        } else {
          svg += `<polygon points="${pts}" fill="var(--shu-soft)" stroke="var(--shu)" stroke-width="1.6" stroke-dasharray="5 3"/>`;
        }
      }
      // ラベルと最終スコア
      for (const c of res) {
        if (c.dup) continue;
        const col = c.kept ? 'var(--ink)' : 'var(--shu)';
        const status = c.kept ? `${c.score.toFixed(2)}` : `消滅(${c.score.toFixed(2)})`;
        svg += `<text x="${c.cx.toFixed(1)}" y="${(c.cy - 6).toFixed(1)}" text-anchor="middle" font-size="13" font-weight="700" style="fill:${col}">#${c.id}</text>`;
        svg += `<text x="${c.cx.toFixed(1)}" y="${(c.cy + 12).toFixed(1)}" text-anchor="middle" font-size="11" class="mono" style="fill:${col}">${status}</text>`;
      }
      // 凡例
      svg += `<text x="14" y="22" font-size="11.5" style="fill:var(--muted)">実線＝採用された本物 ／ 朱の破線＝NMS で消された本物 ／ 藍の点線矩形＝軸平行枠（HBB）</text>`;
      svg += `<text x="14" y="302" font-size="11.5" class="mono" style="fill:var(--muted)">偽重複候補（#1 に密着）：元 0.78 → 処理後 ${res[res.length - 1].score.toFixed(3)}（${fp ? '残存＝FP' : '除去OK'}）</text>`;
      svg += `</svg>`;

      document.getElementById('knms-svg').innerHTML = svg;
      document.getElementById('knms-tp').textContent = `${tp} / ${reals.length} 枚`;
      document.getElementById('knms-fn').textContent = `${fn} 枚`;
      document.getElementById('knms-fp').textContent = `${fp} 件`;
      document.getElementById('knms-iou').textContent = `${iouH.toFixed(2)} / ${iouO.toFixed(2)}`;
      document.getElementById('knms-read').innerHTML =
        `隣接 #1–#2 の重なり：軸平行枠 HBB IoU = <b>${iouH.toFixed(3)}</b>、実物体 OBB IoU = <b>${iouO.toFixed(3)}</b>（差 +${(iouH - iouO).toFixed(3)}）。` +
        (st.mode === 'gau-hbb' ? `ガウス減衰は σ = ${st.th.toFixed(2)} で計算。` : `しきい値 N_t = ${st.th.toFixed(2)}。`);

      nmsRoot.querySelector('[data-v="step"]').textContent = `${st.step} px`;
      nmsRoot.querySelector('[data-v="ang"]').textContent = `${st.ang}°`;
      nmsRoot.querySelector('[data-v="th"]').textContent = st.th.toFixed(2);
      nmsRoot.querySelector('[data-v="cut"]').textContent = st.cut.toFixed(2);
    }

    nmsRoot.querySelectorAll('.seg button').forEach(btn => {
      btn.addEventListener('click', () => {
        const g = btn.closest('.seg').dataset.g;
        st[g] = btn.dataset.v;
        btn.closest('.seg').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
        if (g === 'layout') {
          if (st.layout === 'v') { st.step = 38; st.ang = 28; }
          if (st.layout === 'fan5') { st.step = 32; st.ang = 32; }
          if (st.layout === 'stair') { st.step = 30; st.ang = 20; }
          nmsRoot.querySelector('input[data-k="step"]').value = st.step;
          nmsRoot.querySelector('input[data-k="ang"]').value = st.ang;
        }
        renderNMS();
      });
    });

    nmsRoot.querySelectorAll('input[type="range"]').forEach(inp => {
      inp.addEventListener('input', () => {
        st[inp.dataset.k] = parseFloat(inp.value);
        renderNMS();
      });
    });
    renderNMS();
  }

  /* ===== 実験 2：HOTA 分解器 ===== */
  const hotaRoot = document.getElementById('khota');
  if (hotaRoot) {
    const hs = { tp: 100, fp: 0, sw: 3 };
    const GT = 100;

    function renderHOTA() {
      const tp = hs.tp, fn = GT - tp, fp = hs.fp, sw = hs.sw;
      const segs = sw + 1;
      // 検出された tp フレームを segs 個の予測 ID にほぼ均等に分割（各予測 ID に FP も按分）
      const lens = [];
      const base = Math.floor(tp / segs), rem = tp % segs;
      for (let i = 0; i < segs; i++) lens.push(base + (i < rem ? 1 : 0));
      const fpaEach = fp / segs; // 簡易モデルとして誤検出もトラックに均等付随

      const detA = tp / (tp + fn + fp);
      let sumA = 0;
      for (const L of lens) {
        if (L === 0) continue;
        // TPA = L, FNA = GT - L, FPA = fpaEach
        const A = L / (L + (GT - L) + fpaEach);
        sumA += L * A;
      }
      const assA = tp > 0 ? sumA / tp : 0;
      const hota = Math.sqrt(detA * assA);
      const mota = (tp - fp - sw) / GT;
      // IDF1: 最長の 1 セグメントのみ 1 対 1 対応（総予測数 = tp + fp）
      const maxL = Math.max(...lens);
      const idf1 = (2 * maxL) / (GT + tp + fp);

      // バー図を描画（上段：正解 100 フレーム、下段：予測 ID の分断状況）
      const cols = ['#284e6e', '#a8432a', '#4f7a5a', '#9c6b27', '#6c4f82', '#2e7573', '#8c3c4c', '#556b2f', '#3d5a80', '#b5651d'];
      let svg = `<svg viewBox="0 0 720 148" role="img" aria-label="正解軌道と予測トラックの分断の図">`;
      svg += `<text x="12" y="24" font-size="12" font-weight="700">正解（GT = 100 フレーム）</text>`;
      svg += `<rect x="12" y="32" width="696" height="22" fill="var(--ink)" opacity="0.14" stroke="var(--ink)" stroke-width="1"/>`;
      svg += `<text x="360" y="47" text-anchor="middle" font-size="11" class="mono">gtID = 1（全 100 フレーム）</text>`;

      svg += `<text x="12" y="78" font-size="12" font-weight="700">予測トラック（TP = ${tp}、ID 切替 = ${sw}、FP = ${fp}）</text>`;
      let x = 12;
      const scale = 696 / GT;
      lens.forEach((L, idx) => {
        if (L <= 0) return;
        const w = L * scale;
        svg += `<rect x="${x.toFixed(1)}" y="86" width="${Math.max(1, w - 1.5).toFixed(1)}" height="24" fill="${cols[idx % cols.length]}" opacity="0.88"/>`;
        if (w > 28) {
          svg += `<text x="${(x + w / 2).toFixed(1)}" y="102" text-anchor="middle" font-size="11" style="fill:#f3ecdc;font-family:var(--mono)">ID${idx + 1}(${L})</text>`;
        }
        x += w;
      });
      if (fn > 0) {
        const w = fn * scale;
        svg += `<rect x="${x.toFixed(1)}" y="86" width="${w.toFixed(1)}" height="24" fill="none" stroke="var(--muted)" stroke-width="1" stroke-dasharray="4 3"/>`;
        if (w > 48) {
          svg += `<text x="${(x + w / 2).toFixed(1)}" y="102" text-anchor="middle" font-size="10.5" style="fill:var(--muted)">見逃し ${fn}</text>`;
        }
      }
      svg += `<text x="12" y="134" font-size="11.5" class="mono" style="fill:var(--muted)">各 TP の平均 A(c) = ${(assA * 100).toFixed(1)}% ／ DetA = ${tp}/(${tp}+${fn}+${fp}) = ${(detA * 100).toFixed(1)}% ／ HOTA = √(DetA × AssA) = ${(hota * 100).toFixed(1)}%</text>`;
      svg += `</svg>`;

      document.getElementById('khota-svg').innerHTML = svg;
      document.getElementById('khota-hota').textContent = `${(hota * 100).toFixed(1)}%`;
      document.getElementById('khota-deta').textContent = `${(detA * 100).toFixed(1)}%`;
      document.getElementById('khota-assa').textContent = `${(assA * 100).toFixed(1)}%`;
      document.getElementById('khota-mota').textContent = `${(mota * 100).toFixed(1)}%`;
      document.getElementById('khota-idf1').textContent = `${(idf1 * 100).toFixed(1)}%`;
      document.getElementById('khota-read').innerHTML =
        `MOTA と IDF1 の開きは <b>${Math.abs(mota - idf1) * 100 < 0.05 ? '0.0' : (Math.abs(mota - idf1) * 100).toFixed(1)} ポイント</b>。` +
        (detA - assA > 0.15 ? 'DetA が高く AssA が低い → <b>追跡器（対応付け）を直すべき</b>状態。' :
          assA - detA > 0.15 ? 'AssA に対して DetA が低い → <b>検出器（見逃し・誤検出）を直すべき</b>状態。' :
            '検出と対応付けのバランスが近い状態。');

      hotaRoot.querySelector('[data-v="tp"]').textContent = `${tp}`;
      hotaRoot.querySelector('[data-v="fp"]').textContent = `${fp}`;
      hotaRoot.querySelector('[data-v="sw"]').textContent = `${sw} 回`;
    }

    hotaRoot.querySelectorAll('.seg button').forEach(btn => {
      btn.addEventListener('click', () => {
        const v = btn.dataset.v;
        btn.closest('.seg').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
        if (v === 'A') { hs.tp = 50; hs.fp = 0; hs.sw = 0; }
        if (v === 'B') { hs.tp = 70; hs.fp = 0; hs.sw = 1; }
        if (v === 'C') { hs.tp = 100; hs.fp = 0; hs.sw = 3; }
        if (v === 'fp') { hs.tp = 85; hs.fp = 30; hs.sw = 1; }
        hotaRoot.querySelector('input[data-k="tp"]').value = hs.tp;
        hotaRoot.querySelector('input[data-k="fp"]').value = hs.fp;
        hotaRoot.querySelector('input[data-k="sw"]').value = hs.sw;
        renderHOTA();
      });
    });

    hotaRoot.querySelectorAll('input[type="range"]').forEach(inp => {
      inp.addEventListener('input', () => {
        hs[inp.dataset.k] = parseInt(inp.value, 10);
        renderHOTA();
      });
    });
    renderHOTA();
  }
})();
