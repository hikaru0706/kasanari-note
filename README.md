# 重なりを読む（kasanari-note）

物体が重なり・隠れ合う場面でのインスタンス分割・検出・多物体追跡・カメラ較正を、10 テーマ（12 論文）の式と原文の表で読む精読ノート。

- 公開想定: https://kasanari-note.web.app （Firebase `fukuoka-cs-study` の Hosting サイト `kasanari-note`）
- 会社・案件のコードや名前は載せない。使うのは論文の原文・式・表・手元の計算とブラウザ実験だけ。
- 9 ページ: トップ / gousei（Copy-Paste）/ nms（Soft-NMS と回転枠）/ shaei（BCNet・ORCNN）/ wariate（OTA・GFL・VFL）/ tsuiseki（HOTA・OC-SORT）/ unyou（SAM 2・Zhang 2000）/ tamesu（実験）/ bunken（文献）

## 作り

- `src/*.html` … 各ページの本文（先頭のコメントが title と description）。`<!--include: fig/xxx.svg-->` で図を差し込む
- `src/_head.html` … 共通の head（BIZ UDP の明朝・ゴシック、IBM Plex Mono、KaTeX）
- `tools/figs.py` → `src/fig/*.svg`（全体地図・Soft-NMS 減衰曲線・GFL/VFL 損失曲線・視差誤差の幾何図）
- `tools/verify.py` … 本文で使う手計算の数字（Soft-NMS のスコア減衰、HOTA の幾何平均と分解、視差ズレの計算）を標準ライブラリだけで検証
- `public/lab/tamesu.js` … ブラウザ上で動かす実験（扇形・V 字の重なり NMS 比較と HOTA の DetA/AssA 分解）
- `build.py` … `src` → `public`（ナビ・前後リンク・OGP、最後に ops の seo.py）。`--no-seo` で seo.py を飛ばす
- `tools/og/og.html` → headless Chrome で 1200×630 に撮って `public/og.png`

## ビルドと公開

```
python3 tools/figs.py && python3 tools/verify.py && python3 build.py
npx firebase-tools deploy --only hosting --project fukuoka-cs-study   # サンドボックスの外で
```
