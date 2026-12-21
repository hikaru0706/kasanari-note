#!/usr/bin/env python3
"""重なりを読む。src/<slug>.html（本文だけ）に、頭・メニュー・前後のページ・足を付けて public/ に書き出す。
各原稿の先頭は <!--title: …--> <!--desc: …-->。最後に ops の seo.py を走らせる。"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).parent
PUB = ROOT / 'public'
SITE = 'https://kasanari-note.web.app'
NAME = '重なりを読む'
SUB = '重なった物体を、分け、追い、測る 10 本の論文'
# (slug, メニューの名前, ページの短い名前)
ORDER = [
    ('index', 'トップ', '全体像'),
    ('gousei', '合成', '重なりを合成して学ぶ'),
    ('nms', 'NMS', '重なりを消さない後処理'),
    ('shaei', '遮蔽', '2 層とアモーダル'),
    ('wariate', '割当と点数', '密集時の正例と品質スコア'),
    ('tsuiseki', '追跡と評価', 'HOTA と OC-SORT'),
    ('unyou', '注釈と幾何', 'SAM 2 とカメラ較正'),
    ('tamesu', '試す', '重なり NMS と HOTA を動かす'),
    ('bunken', '文献', '読む順と文献'),
]
HEAD = (ROOT / 'src/_head.html').read_text(encoding='utf-8')


def url(slug):
    return '/' if slug == 'index' else f'/{slug}'


def header(cur):
    links = ''.join(
        f'<a href="{url(s)}"{" aria-current=\"page\"" if s == cur else ""}>{n}</a>'
        for s, n, _ in ORDER
    )
    return f'<header class="site"><div class="wrap"><a class="logo" href="/">{NAME}<span>{SUB}</span></a><nav>{links}</nav></div></header>'


def pager(cur):
    i = [s for s, _, _ in ORDER].index(cur)
    prev = f'<a href="{url(ORDER[i - 1][0])}"><small>← 前へ</small>{ORDER[i - 1][2]}</a>' if i > 0 else ''
    nxt = f'<a class="next" href="{url(ORDER[i + 1][0])}"><small>次へ →</small>{ORDER[i + 1][2]}</a>' if i + 1 < len(ORDER) else ''
    return f'<nav class="pager">{prev}{nxt}</nav>'


FOOTER = (
    f'<footer><div class="wrap">{NAME} ・ 物体が重なり・隠れ合う場面での検出・分割・追跡・較正を扱う 10 テーマ（12 論文）を、'
    '原文の式と表から日本語でまとめた精読ノートです。数字は原文の表・本文から取り、出典を各節の頭に書いています。図は原文のものを写さず、式と数字から描き直しました。'
    '<br>関連：<a href="https://rtmdet-note.web.app/">RTMDet を読む</a>・'
    '<a href="https://detr-note.web.app/">DETR を読む</a>・'
    '<a href="https://kurabekata-note.web.app/">比べ方を読む</a>・'
    '<a href="https://kalman-note.web.app/">カルマンフィルタ・ノート</a></div></footer>'
)


def split_top(tex, sep='\\qquad'):
    """\\qquad で並べた式を、波かっこ・\\begin…\\end の外側でだけ切る"""
    parts, depth, env, i, start = [], 0, 0, 0, 0
    while i < len(tex):
        if tex.startswith('\\begin{', i) or (tex.startswith('\\left', i) and not tex[i + 5:i + 6].isalpha()):
            env += 1
        elif tex.startswith('\\end{', i) or (tex.startswith('\\right', i) and not tex[i + 6:i + 7].isalpha()):
            env -= 1
        c = tex[i]
        if c == '\\' and i + 1 < len(tex) and tex[i + 1] in '{}':
            i += 2
            continue
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
        elif depth == 0 and env == 0 and tex.startswith(sep, i) and not tex[i + len(sep):i + len(sep) + 1].isalpha():
            parts.append(tex[start:i])
            i += len(sep)
            start = i
            continue
        i += 1
    parts.append(tex[start:])
    return [q.strip() for q in parts if q.strip()]


def eq_rows(body):
    """<div class="eq"> の中の式を 1 行ずつ <div class="eqrow"> にし、\\qquad の区切りで分ける（スマホで折り返す）"""
    def one_div(m):
        rows = []
        for tex in re.findall(r'\$\$(.*?)\$\$', m.group(1), re.S):
            rows.append('<div class="eqrow">' + ' '.join(f'$${q}$$' for q in split_top(tex)) + '</div>')
        return '<div class="eq">' + ''.join(rows) + '</div>'
    return re.sub(r'<div class="eq">(.*?)</div>', one_div, body, flags=re.S)


def write(slug, text):
    out = PUB / ('index.html' if slug == 'index' else f'{slug}.html')
    old = out.read_text(encoding='utf-8') if out.exists() else ''
    for k in re.findall(r'<nav class="sister-sites".*?</nav>', old, re.S):
        text = text.replace('</body>', k + '</body>', 1)
    for k in re.findall(r'<script async src="https://unei-dash\.web\.app/pv\.js"[^>]*></script>', old):
        text = text.replace('</body>', k + '\n</body>', 1)
    out.write_text(text, encoding='utf-8')


def build(seo=True):
    PUB.mkdir(parents=True, exist_ok=True)
    for slug, _, short in ORDER:
        src = (ROOT / 'src' / f'{slug}.html').read_text(encoding='utf-8')
        src = re.sub(r'<!--include: (\S+)-->', lambda m: (ROOT / 'src' / m.group(1)).read_text(encoding='utf-8'), src)
        meta = dict(re.findall(r'<!--(title|desc): (.*?)-->', src))
        body = eq_rows(re.sub(r'<!--(title|desc): .*?-->\n?', '', src))
        title = meta['title'] if slug == 'index' else f'{meta["title"]}｜{NAME}'
        html = f'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{meta['desc']}">
<link rel="canonical" href="{SITE}{url(slug)}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{meta['desc']}">
<meta property="og:type" content="{'website' if slug == 'index' else 'article'}">
<meta property="og:url" content="{SITE}{url(slug)}">
<meta property="og:image" content="{SITE}/og.png">
{HEAD}</head>
<body>
{header(slug)}
<main class="wrap">
{body}
{pager(slug)}
</main>
{FOOTER}
</body>
</html>
'''
        write(slug, html)
    print('built', len(ORDER), 'pages')
    if seo:
        seo_py = pathlib.Path.home() / 'personal/hikaru-apps-ops/scripts/seo.py'
        if seo_py.exists():
            subprocess.run([sys.executable, str(seo_py), str(PUB),
                            '--base', SITE, '--name', NAME, '--color', '#a8432a', '--sub', SUB, '--noslash'], check=True)


if __name__ == '__main__':
    build(seo='--no-seo' not in sys.argv)
