#!/usr/bin/env python3
"""Generate the animated SVGs used by the profile README.

Outputs (in assets/):
  banner-light.svg, banner-dark.svg  animated header banner
  atom-light.svg,   atom-dark.svg    waving webatom mark next to the greeting
  typing.svg                         typewriter line (theme-neutral)

All text is converted to vector paths (Inter Tight 400/600, OFL), so nothing depends on
fonts installed on the viewer's machine. The webatom wordmark comes from
wordmark.svg (traced once from the landing's og-v3.png), so the output is pure
vector with no embedded images.

Run from the repo root:
  python3 -m venv .venv
  .venv/bin/pip install fonttools brotli uharfbuzz
  .venv/bin/python assets/banner-src/build.py
"""

import html
import io
import pathlib
import re

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent

BLUE = '#2B74E2'
THEMES = {
    'light': {'bg': '#ffffff', 'border': '#d0d7de', 'fg': '#1f2328', 'soft': 0.08},
    'dark': {'bg': '#0d1117', 'border': '#30363d', 'fg': '#f0f6fc', 'soft': 0.16},
}

TYPING_PHRASES = [
    'Shipping products end to end',
    'Full-stack: TypeScript & Python',
    'CRMs, PWAs and Telegram bots',
    'AI assistants for real business',
]

REDUCED_MOTION = '@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }'


# ---------------------------------------------------------------- text → path

def _load(weight):
    font = TTFont(HERE / f'InterTight-{weight}.woff2')
    font.flavor = None
    ttf = io.BytesIO()
    font.save(ttf)
    return hb.Font(hb.Face(ttf.getvalue())), font.getGlyphSet(), font.getGlyphOrder(), font['head'].unitsPerEm


FONTS = {w: _load(w) for w in (400, 600)}


def _num(v):
    s = f'{v:.2f}'.rstrip('0').rstrip('.')
    return '0' if s == '-0' else s


def text_path(text, size, x=0.0, y=0.0, weight=400):
    """Return (svg path data, advance width) for `text` with its left baseline at (x, y)."""
    _HB_FONT, _GLYPHS, _ORDER, _UPM = FONTS[weight]
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(_HB_FONT, buf, {'kern': True, 'liga': True})
    scale = size / _UPM
    pen_x = 0
    parts = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        pen = SVGPathPen(_GLYPHS, ntos=_num)
        ox = x + (pen_x + pos.x_offset) * scale
        oy = y - pos.y_offset * scale
        _GLYPHS[_ORDER[info.codepoint]].draw(TransformPen(pen, (scale, 0, 0, -scale, ox, oy)))
        cmd = pen.getCommands()
        if cmd:
            parts.append(cmd)
        pen_x += pos.x_advance
    return ' '.join(parts), pen_x * scale


def glyph_stops(text, size, weight=400):
    """Cumulative advance after each glyph: [0, after 1st, after 2nd, ..., full width]."""
    _HB_FONT, _, _, _UPM = FONTS[weight]
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(_HB_FONT, buf, {'kern': True, 'liga': True})
    stops, pen_x = [0.0], 0
    for pos in buf.glyph_positions:
        pen_x += pos.x_advance
        stops.append(pen_x * size / _UPM)
    return stops


# ---------------------------------------------------------------- wordmark

_WORDMARK = (HERE / 'wordmark.svg').read_text()
WORDMARK_D = re.search(r'id="letters"[^>]* d="([^"]+)"', _WORDMARK).group(1)
WORDMARK_DOTS = {
    m.group(1): tuple(float(m.group(i)) for i in (2, 3, 4))
    for m in re.finditer(r'<circle id="(\w+)" cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"', _WORDMARK)
}


def wordmark(fg, x, y, width):
    """The wordmark as a nested, scaled <svg>; its two dots get CSS classes for animation."""
    (ccx, ccy, cr), (ecx, ecy, er) = WORDMARK_DOTS['core'], WORDMARK_DOTS['electron']
    return (
        f'<svg x="{_num(x)}" y="{_num(y)}" width="{_num(width)}" height="{_num(width * 290 / 1490)}" viewBox="0 0 1490 290">'
        f'<path fill="{fg}" d="{WORDMARK_D}"/>'
        f'<circle class="core" cx="{ccx}" cy="{ccy}" r="{cr}" fill="{BLUE}"/>'
        f'<circle class="electron" cx="{ecx}" cy="{ecy}" r="{er}" fill="{BLUE}"/>'
        '</svg>'
    )


# ---------------------------------------------------------------- banner

def banner(theme):
    t = THEMES[theme]
    W, H = 1280, 320
    mark_w = 560
    mark_h = mark_w * 290 / 1490
    gap = 26
    size = 30
    line = 36
    top = (H - (mark_h + gap + line)) / 2
    baseline = top + mark_h + gap + 27

    words = ['Websites', 'Apps', 'Integrations', 'AI']
    widths = [text_path(w, size)[1] for w in words]
    sep = 18 + 9 + 18
    total = sum(widths) + sep * (len(words) - 1)
    x = (W - total) / 2
    word_paths, dots = [], []
    for i, (w, wd) in enumerate(zip(words, widths)):
        word_paths.append(text_path(w, size, x, baseline)[0])
        x += wd
        if i < len(words) - 1:
            dots.append(f'<circle cx="{_num(x + 18 + 4.5)}" cy="{_num(baseline - 10.5)}" r="4.5" fill="{BLUE}"/>')
            x += sep

    soft = t['soft']
    ring_cx, ring_cy, ring_r = 1190, 60, 182
    css = f'''
    .orbit {{ transform-origin: {ring_cx}px {ring_cy}px; animation: spin 26s linear infinite; }}
    .orbit.b {{ animation-duration: 40s; animation-direction: reverse; }}
    .float-a {{ animation: float 7s ease-in-out infinite alternate; }}
    .float-b {{ animation: float 5s ease-in-out -2s infinite alternate; }}
    .tw {{ animation: tw 4s ease-in-out infinite; }}
    .tw.d1 {{ animation-delay: -1.3s; }}
    .tw.d2 {{ animation-delay: -2.6s; }}
    .core {{ transform-box: fill-box; transform-origin: center; animation: pulse 3.2s ease-in-out infinite; }}
    .electron {{ transform-box: fill-box; transform-origin: center; animation: pulse 3.2s ease-in-out -1.6s infinite; }}
    @keyframes pulse {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(.82); }} }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    @keyframes float {{ from {{ transform: translateY(-7px); }} to {{ transform: translateY(9px); }} }}
    @keyframes tw {{ 0%, 100% {{ opacity: .15; }} 50% {{ opacity: .8; }} }}
    {REDUCED_MOTION}'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="webatom: websites, apps, integrations, AI">
  <style>{css}
  </style>
  <defs><clipPath id="card"><rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="24"/></clipPath></defs>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="{t['bg']}"/>
    <circle cx="{ring_cx}" cy="{ring_cy}" r="{ring_r}" fill="none" stroke="{BLUE}" stroke-opacity="{soft}" stroke-width="56"/>
    <g class="orbit"><circle cx="{ring_cx}" cy="{ring_cy + ring_r}" r="11" fill="{BLUE}" fill-opacity=".6"/></g>
    <g class="orbit b"><circle cx="{ring_cx - ring_r}" cy="{ring_cy}" r="6" fill="{BLUE}" fill-opacity=".45"/></g>
    <g class="float-a"><circle cx="24" cy="304" r="60" fill="{BLUE}" fill-opacity="{soft}"/></g>
    <g class="float-b"><circle cx="126" cy="240" r="22" fill="{BLUE}" fill-opacity="{soft * 1.4:.3f}"/></g>
    <circle class="tw" cx="248" cy="78" r="4" fill="{BLUE}"/>
    <circle class="tw d1" cx="1010" cy="276" r="5" fill="{BLUE}"/>
    <circle class="tw d2" cx="318" cy="268" r="3" fill="{BLUE}"/>
    {wordmark(t['fg'], (W - mark_w) / 2, top, mark_w)}
    <path fill="{t['fg']}" d="{' '.join(word_paths)}"/>
    {''.join(dots)}
  </g>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" stroke="{t['border']}"/>
</svg>
'''


# ---------------------------------------------------------------- atom

ATOM_C = (
    'M500 124.836C707.195 124.836 875.163 292.804 875.163 500C875.159 707.192 707.193 875.164 500 875.164'
    'C496.787 875.163 493.584 875.104 490.39 875.024C484.074 874.184 478.116 873.077 472.636 871.603'
    'C431.046 860.419 414.236 821.551 433.032 780.087C448.081 746.9 463.423 736.939 508.144 731.362'
    'C589.592 721.189 651.096 678.178 685.964 606.967C710.305 557.259 717.624 500.347 706.464 447.668'
    'C690.724 373.413 630.248 308.342 554.379 284.065C521.493 273.538 458.533 273.654 425.284 284.321'
    'C355.01 306.875 300.587 365.697 281.971 439.268C275.352 465.395 274.646 522.048 280.505 555.682'
    'C287.981 598.631 272.986 620.596 220.983 642.778C187.714 656.977 171.312 656.892 161.066 642.498'
    'C151.441 628.974 141.262 605.762 133.516 580.417C127.856 554.509 124.837 527.605 124.836 500'
    'C124.836 292.807 292.808 124.841 500 124.836Z'
)


def atom(theme):
    fg = THEMES[theme]['fg']
    css = f'''
    .wave {{ transform-origin: 300px 800px; animation: wave 2.6s ease-in-out infinite; }}
    .core {{ transform-origin: 482px 506px; animation: pulse 2.6s ease-in-out infinite; }}
    .e {{ transform-origin: 313px 740px; animation: pulse 2.6s ease-in-out -1.3s infinite; }}
    @keyframes wave {{
      0%, 55%, 100% {{ transform: rotate(0); }}
      8% {{ transform: rotate(14deg); }} 16% {{ transform: rotate(-8deg); }}
      24% {{ transform: rotate(14deg); }} 32% {{ transform: rotate(-4deg); }}
      40% {{ transform: rotate(10deg); }}
    }}
    @keyframes pulse {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(.86); }} }}
    {REDUCED_MOTION}'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="80 80 840 840" role="img" aria-label="webatom">
  <style>{css}
  </style>
  <g class="wave">
    <path fill="{fg}" d="{ATOM_C}"/>
    <circle class="core" cx="482.257" cy="506.067" r="142.964" fill="{BLUE}"/>
    <circle class="e" cx="313.57" cy="739.622" r="71.482" fill="{BLUE}"/>
  </g>
</svg>
'''


# ---------------------------------------------------------------- typing line

def typing():
    """Typewriter line. Driven by SMIL <animate> (works in Chrome, Firefox and Safari/WebKit)."""
    size, base, H, W = 22, 28, 40, 560
    n = len(TYPING_PHRASES)
    slot = 1 / n
    dur = f'{3.5 * n:g}s'
    body = []

    def anim(attr, frames):
        # discrete keyframes; for equal times keep the last value
        merged = {}
        for t, v in frames:
            merged[round(t, 5)] = v
        times = sorted(merged)
        assert times[0] == 0
        kt = ';'.join(f'{t:g}' for t in times)
        vals = ';'.join(_num(merged[t]) for t in times)
        return (
            f'<animate attributeName="{attr}" values="{vals}" keyTimes="{kt}" dur="{dur}"'
            ' calcMode="discrete" repeatCount="indefinite"/>'
        )

    for i, phrase in enumerate(TYPING_PHRASES):
        d, w = text_path(phrase, size, 0, base)
        stops = glyph_stops(phrase, size)
        g = len(stops) - 1
        s = i * slot
        typed, hold, gone = s + slot * 0.42, s + slot * 0.80, s + slot * 0.95
        # one step per glyph boundary, so the reveal never cuts a letter in half
        frames = [(0.0, 0.0)]
        frames += [(s + (typed - s) * k / g, stops[k]) for k in range(g + 1)]
        frames += [(hold + (gone - hold) * (g - k) / g, stops[k]) for k in range(g, -1, -1)]
        vis = [(0.0, 1.0 if i == 0 else 0.0), (s, 1.0), (s + slot, 0.0)]
        static_w = w + 1 if i == 0 else 0
        static_x = 3 + (w if i == 0 else 0)
        body.append(
            f'<clipPath id="p{i}"><rect x="0" y="0" width="{_num(static_w)}" height="{H}">'
            + anim('width', [(t, v + (1 if v else 0)) for t, v in frames])
            + f'</rect></clipPath><path clip-path="url(#p{i})" d="{d}"/>'
            f'<rect class="blink" x="{_num(static_x)}" y="{base - 18}" width="2" height="22" rx="1" opacity="{1 if i == 0 else 0}">'
            + anim('x', [(t, 3 + v) for t, v in frames])
            + anim('opacity', vis)
            + '</rect>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(' · '.join(TYPING_PHRASES))}">
  <style>
    .blink {{ animation: blink 1s steps(1, end) infinite; }}
    @keyframes blink {{ 50% {{ visibility: hidden; }} }}
    {REDUCED_MOTION}
  </style>
  <g fill="{BLUE}">
    {chr(10).join('    ' + b for b in body).strip()}
  </g>
</svg>
'''


# ---------------------------------------------------------------- "What we build" cards

# Icons: Lucide (ISC License, https://lucide.dev), 24×24 stroke icons.
SERVICES = [
    (
        'Websites & stores',
        'Landing pages, corporate sites, e-commerce',
        '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
    ),
    (
        'Services & apps',
        'CRMs, client portals, PWAs, Telegram bots',
        '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/>'
        '<rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
    ),
    (
        'Integrations & automation',
        'CRM & 1C, AI assistants, payments, Web3',
        '<rect width="8" height="8" x="3" y="3" rx="2"/><path d="M7 11v4a2 2 0 0 0 2 2h4"/><rect width="8" height="8" x="13" y="13" rx="2"/>',
    ),
    (
        'Design & brand',
        'Interface design, logos, brand identity',
        '<path d="M15.707 21.293a1 1 0 0 1-1.414 0l-1.586-1.586a1 1 0 0 1 0-1.414l5.586-5.586a1 1 0 0 1 1.414 0l1.586 1.586a1 1 0 0 1 0 1.414z"/>'
        '<path d="m18 13-1.375-6.874a1 1 0 0 0-.746-.776L3.235 2.028a1 1 0 0 0-1.207 1.207L5.35 15.879a1 1 0 0 0 .776.746L13 18"/>'
        '<path d="m2.3 2.3 7.286 7.286"/><circle cx="11" cy="11" r="2"/>',
    ),
]

CARD_THEMES = {
    'light': {'card': '#f6f8fa', 'border': '#d0d7de', 'title': '#1f2328', 'text': '#59636e', 'tile': 0.12},
    'dark': {'card': '#161b22', 'border': '#30363d', 'title': '#f0f6fc', 'text': '#9198a1', 'tile': 0.2},
}


def _wrap(text, size, max_w):
    lines, cur = [], ''
    for word in text.split():
        trial = f'{cur} {word}'.strip()
        if cur and text_path(trial, size)[1] > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + [cur]


def services(theme):
    c = CARD_THEMES[theme]
    W, gap, pad = 1000, 16, 28
    card_w = (W - gap) / 2
    tile = 52
    title_size, text_size, lh = 26, 19, 28
    text_top = pad + tile + 36  # first description baseline
    wrapped = [_wrap(desc, text_size, card_w - 2 * pad) for _, desc, _ in SERVICES]
    rows = [wrapped[i : i + 2] for i in range(0, len(wrapped), 2)]
    row_h = [text_top + (max(len(l) for l in r) - 1) * lh + pad for r in rows]
    H = sum(row_h) + gap * (len(rows) - 1)

    cards = []
    for i, ((title, _, icon), lines) in enumerate(zip(SERVICES, wrapped)):
        r, col = divmod(i, 2)
        x = col * (card_w + gap)
        y = sum(row_h[:r]) + gap * r
        h = row_h[r]
        title_d, _ = text_path(title, title_size, x + pad + tile + 18, y + pad + tile / 2 + 9, weight=600)
        text_d = ' '.join(text_path(line, text_size, x + pad, y + text_top + k * lh)[0] for k, line in enumerate(lines))
        cards.append(
            f'<rect x="{_num(x + 0.5)}" y="{_num(y + 0.5)}" width="{_num(card_w - 1)}" height="{_num(h - 1)}" rx="14" '
            f'fill="{c["card"]}" stroke="{c["border"]}"/>'
            f'<rect x="{_num(x + pad)}" y="{_num(y + pad)}" width="{tile}" height="{tile}" rx="13" fill="{BLUE}" fill-opacity="{c["tile"]}"/>'
            f'<g transform="translate({_num(x + pad + 12)} {_num(y + pad + 12)}) scale(1.1667)" fill="none" stroke="{BLUE}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{icon}</g>'
            f'<path fill="{c["title"]}" d="{title_d}"/>'
            f'<path fill="{c["text"]}" d="{text_d}"/>'
        )
    label = html.escape('; '.join(f'{t}: {d}' for t, d, _ in SERVICES))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{_num(H)}" viewBox="0 0 {W} {_num(H)}" '
        f'role="img" aria-label="{label}">\n  ' + '\n  '.join(cards) + '\n</svg>\n'
    )


def main():
    for theme in THEMES:
        (ASSETS / f'banner-{theme}.svg').write_text(banner(theme))
        (ASSETS / f'atom-{theme}.svg').write_text(atom(theme))
        (ASSETS / f'services-{theme}.svg').write_text(services(theme))
    (ASSETS / 'typing.svg').write_text(typing())
    for f in sorted(ASSETS.glob('*.svg')):
        print(f'{f.relative_to(ASSETS.parent)}  {f.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
