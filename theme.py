"""WatermarkCheck theme: calm, light, editorial (matches watermarkcheck.vercel.app).

Public functions used by app.py:
inject, sidebar_title, page_header, verdict, sections, cards, hero,
stat_cards, token_demo, status_panel, legend
"""
from __future__ import annotations

import html
import math

import pandas as pd
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=Source+Serif+4:wght@400;500&display=swap');

:root{
  --bg:#eef0f1; --card:#ffffff; --ink:#1b2433; --muted:#5b6678;
  --line:#d9dde1; --green:#cfe9d6; --green-ink:#1f6f55; --teal:#2f8f7b;
  --red:#b3412f; --radius:6px;
}

html, body, .stApp, [class*="css"] { font-family:'IBM Plex Sans', system-ui, sans-serif; color:var(--ink); }
.stApp { background:var(--bg); }
header[data-testid="stHeader"] { background:var(--bg); border-bottom:1px solid var(--line); }
.block-container { max-width:1150px; padding-top:5rem; padding-bottom:3rem; }
.wc-eyebrow { display:none !important; }

h1,h2,h3,h4 { color:var(--ink); letter-spacing:-0.015em; }
h1 { font-weight:700; }
h3 { font-weight:600; font-size:1.35rem; }
h4 { font-weight:600; font-size:1.1rem; margin-top:1.6rem; }
p, li, label, span { color:var(--ink); }
.stCaption, small, [data-testid="stCaptionContainer"] { color:var(--muted) !important; }
hr { border-color:var(--line); }

/* ---------- top navigation (st.navigation position="top") ---------- */
[data-testid="stHeader"] a, [data-testid="stTopNavLink"] { color:var(--muted) !important; font-weight:500; border-radius:0 !important; }
[data-testid="stHeader"] a:hover { color:var(--ink) !important; background:transparent !important; }
[data-testid="stHeader"] a[aria-current="page"], [data-testid="stTopNavLink"][aria-current="page"] {
  color:var(--ink) !important; background:transparent !important; box-shadow:inset 0 -2px 0 var(--ink);
}

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] { background:#e6e9eb; border-right:1px solid var(--line); }
section[data-testid="stSidebar"] * { color:var(--ink); }
.wc-side-title { display:flex; align-items:center; gap:.5rem; margin:1.4rem 0 .6rem 0;
  font-size:.72rem; font-weight:600; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
.wc-side-title::after { content:""; flex:1; height:1px; background:var(--line); }

/* keyed containers: st.container(border=True, key="glass_...") */
[class*="st-key-glass"] { background:#fff; border:1px solid var(--line) !important; border-radius:var(--radius); box-shadow:none; }

/* ---------- inputs ---------- */
.stTextArea textarea {
  font-family:'Source Serif 4', Georgia, serif; font-size:1.05rem; line-height:1.7;
  background:#fff; color:var(--ink); border:1px solid var(--line); border-radius:var(--radius);
}
.stTextInput input, .stNumberInput input, [data-baseweb="select"] > div {
  background:#fff !important; border:1px solid var(--line) !important; border-radius:var(--radius) !important; color:var(--ink) !important;
}
.stTextArea textarea:focus, .stTextInput input:focus { border-color:var(--ink); box-shadow:none; }
[data-testid="stFileUploaderDropzone"] { background:#fff; border:1px dashed var(--line); border-radius:var(--radius); }

/* ---------- buttons: flat and outlined ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stPageLink"] a {
  background:#fff; color:var(--ink); border:1.5px solid var(--ink); border-radius:var(--radius);
  font-weight:500; box-shadow:none; transition:background .15s, color .15s;
}
.stButton > button:hover, .stDownloadButton > button:hover { background:#dfe9e2; color:var(--ink); border-color:var(--ink); }
.stButton > button[kind="primary"] { background:var(--green); color:var(--ink); border-color:var(--ink); }
.stButton > button[kind="primary"]:hover { background:#b7dcc3; color:var(--ink); }
.stButton > button:disabled { opacity:.45; }
/* button text must beat the generic p/span colour rule above */
.stButton > button p, .stButton > button span, .stDownloadButton > button p { color:inherit !important; }
.stButton > button[kind="primary"], .stButton > button[kind="primary"] *,
button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primary"] *,
section[data-testid="stSidebar"] button[kind="primary"] * { color:#1b2433 !important; }
button[data-testid="stBaseButton-primary"] { background:#cfe9d6 !important; border:1.5px solid #1b2433 !important; }
button[data-testid="stBaseButton-primary"]:hover { background:#b7dcc3 !important; }
.stButton > button:hover:not(:disabled), .stButton > button:hover:not(:disabled) *,
.stDownloadButton > button:hover, .stDownloadButton > button:hover * { color:#1b2433 !important; }

/* ---------- tabs, metrics, expanders, alerts ---------- */
.stTabs [data-baseweb="tab-list"] { gap:1.6rem; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { background:transparent; color:var(--muted); font-weight:500; padding:.7rem 0; }
.stTabs [aria-selected="true"] { color:var(--ink); }
.stTabs [data-baseweb="tab-highlight"] { background:var(--ink); height:2px; }
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:var(--radius); padding:.8rem 1rem; }
[data-testid="stMetricLabel"] { color:var(--muted); }
[data-testid="stExpander"] { background:#fff; border:1px solid var(--line); border-radius:var(--radius); }
[data-testid="stAlert"] { border-radius:var(--radius); }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:var(--radius); }

/* ---------- page header ---------- */
.wc-eyebrow { font-size:.75rem; font-weight:600; letter-spacing:.14em; text-transform:uppercase; color:var(--muted); margin-bottom:.5rem; }
.wc-title { font-size:2.8rem; font-weight:700; line-height:1.08; letter-spacing:-0.02em; margin:0 0 .8rem 0; max-width:16ch; }
.wc-lead { font-size:1.15rem; line-height:1.6; color:var(--muted); max-width:62ch; margin:0 0 1.6rem 0; }
.wc-hero .wc-title { font-size:3.4rem; max-width:none; }
.wc-hero .wc-title mark { background:var(--green); color:inherit; padding:0 .06em; border-radius:3px; }

/* chips */
.wc-chips { display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.2rem; }
.wc-chip { border:1px solid var(--line); background:#fff; border-radius:999px; padding:.25rem .75rem; font-size:.85rem; color:var(--muted); }

/* ---------- cards ---------- */
.wc-card { background:var(--card); border:1px solid var(--line); border-radius:var(--radius); padding:1.4rem 1.5rem; }
.wc-grid { display:grid; gap:1rem; margin:.4rem 0 1.4rem 0; }
.wc-item { background:#fff; border:1px solid var(--line); border-radius:var(--radius); padding:1.1rem 1.2rem; }
.wc-item .ic { font-size:1.3rem; margin-bottom:.4rem; }
.wc-item .num { display:inline-flex; width:1.6rem; height:1.6rem; align-items:center; justify-content:center;
  border:1.5px solid var(--ink); border-radius:50%; font-size:.8rem; font-weight:600; margin-bottom:.5rem; }
.wc-item h5 { margin:0 0 .3rem 0; font-size:1rem; font-weight:600; }
.wc-item p { margin:0; font-size:.92rem; color:var(--muted); line-height:1.5; }

/* stat cards */
.wc-stat .lab { font-size:.72rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
.wc-stat .val { font-size:2.2rem; font-weight:600; line-height:1.15; margin:.2rem 0; }
.wc-stat .sub { font-size:.85rem; color:var(--muted); }

/* verdict */
.wc-verdict { border-left:4px solid var(--ink); padding-left:1rem; margin-bottom:.9rem; }
.wc-verdict.hit { border-left-color:var(--teal); }
.wc-verdict .tag { font-size:.72rem; font-weight:600; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); margin-bottom:.15rem; }
.wc-verdict h3 { margin:0 0 .2rem 0; font-size:1.5rem; }
.wc-verdict p { margin:0; color:var(--muted); font-size:.95rem; line-height:1.5; }
.wc-verdict.compact h3 { font-size:1.2rem; }
.wc-curve { width:100%; height:auto; display:block; margin:.6rem 0 .2rem 0; }
.wc-curve text { font-family:'IBM Plex Sans', sans-serif; fill:#5b6678; font-size:10px; }
.wc-stats { display:grid; grid-template-columns:1fr 1fr; gap:1rem 1.5rem; border-top:1px solid var(--line); margin-top:.9rem; padding-top:.9rem; }
.wc-stats .lab { color:var(--muted); font-size:.82rem; }
.wc-stats .val { font-size:1.45rem; font-weight:500; }
.wc-stats .sub { font-size:.78rem; color:var(--muted); margin-left:.35rem; }

/* legend + token demo */
.wc-legend { display:flex; gap:1rem; font-size:.85rem; color:var(--muted); margin:.3rem 0 .6rem 0; }
.wc-legend i { display:inline-block; width:.9rem; height:.9rem; border-radius:3px; margin-right:.35rem; vertical-align:-2px; border:1px solid var(--line); }
.wc-demo { font-family:'Source Serif 4', Georgia, serif; font-size:1.2rem; line-height:2; }
.wc-demo .g { background:var(--green); border-radius:3px; padding:.1rem .25rem; }
.wc-demo .r { padding:.1rem .25rem; }
.wc-demo-note { font-size:.88rem; color:var(--muted); margin-top:.6rem; font-family:'IBM Plex Sans', sans-serif; }

/* sidebar status panel */
.wc-status .row { display:flex; align-items:center; gap:.5rem; font-weight:600; margin-bottom:.6rem; }
.wc-status .dot { width:.6rem; height:.6rem; border-radius:50%; background:var(--teal); }
.wc-status .mini { display:grid; grid-template-columns:1fr 1fr; gap:.6rem; margin-top:.7rem; }
.wc-status .mini div { border:1px solid var(--line); border-radius:var(--radius); padding:.5rem .7rem; background:#f6f7f8; }
.wc-status .mini .lab { font-size:.68rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
.wc-status .mini .val { font-size:1.35rem; font-weight:600; }
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


apply_theme = inject  # alias for the earlier snippet name


def _h(value) -> str:
    return html.escape(str(value))


def _md(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


# ------------------------------------------------------------------ headers
def sidebar_title(icon: str, text: str) -> None:
    _md(f'<div class="wc-side-title"><span>{_h(icon)}</span><span>{_h(text)}</span></div>')


def page_header(icon: str, title: str, description: str = "", eyebrow: str = "") -> None:
    # the small "WatermarkCheck · Workspace" label is intentionally not drawn (the site has none)
    _md(f'<h1 class="wc-title">{_h(title)}</h1><p class="wc-lead">{_h(description)}</p>')


def hero(eyebrow: str, title: str, description: str, chips=None) -> None:
    shown = _h(title)
    if title == "WatermarkCheck":
        shown = "Water<mark>mark</mark>Check"
    chip_html = "".join(f'<span class="wc-chip">{_h(c)}</span>' for c in (chips or []))
    _md(
        f'<div class="wc-hero">'
        f'<h1 class="wc-title">{shown}</h1><p class="wc-lead">{_h(description)}</p>'
        f'<div class="wc-chips">{chip_html}</div></div><div style="height:1.6rem"></div>'
    )


# ------------------------------------------------------------- card grids
def cards(items, numbered: bool = True, columns: int | None = None) -> None:
    items = list(items)
    cols = columns or min(len(items), 4) or 1
    out = []
    for i, item in enumerate(items, 1):
        title, text = item[0], item[1]
        icon = item[2] if len(item) > 2 else ""
        badge = f'<div class="num">{i}</div>' if numbered else (f'<div class="ic">{_h(icon)}</div>' if icon else "")
        out.append(f'<div class="wc-item">{badge}<h5>{_h(title)}</h5><p>{_h(text)}</p></div>')
    _md(f'<div class="wc-grid" style="grid-template-columns:repeat({cols},1fr)">{"".join(out)}</div>')


def stat_cards(items) -> None:
    items = list(items)
    out = "".join(
        f'<div class="wc-card wc-stat"><div class="lab">{_h(lab)}</div>'
        f'<div class="val">{_h(val)}</div><div class="sub">{_h(sub)}</div></div>'
        for lab, val, sub in items
    )
    _md(f'<div class="wc-grid" style="grid-template-columns:repeat({len(items) or 1},1fr)">{out}</div>')


# ------------------------------------------------------------------ verdict
def _p_value(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def _curve_svg(z: float, thr: float) -> str:
    """Bell curve of ordinary text with the z-score marker and the threshold line."""
    w, h, pad, base = 420, 120, 14, 96
    x_min, x_max = -4.0, 10.0

    def px(x: float) -> float:
        return pad + (x - x_min) / (x_max - x_min) * (w - 2 * pad)

    def py(x: float) -> float:
        return base - math.exp(-x * x / 2) * 70

    pts = [(px(x / 10), py(x / 10)) for x in range(int(x_min * 10), int(x_max * 10) + 1)]
    line = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    area = f"{px(x_min):.1f},{base} {line} {px(x_max):.1f},{base}"
    zc = max(x_min, min(x_max, z))
    ticks = "".join(
        f'<line x1="{px(t):.1f}" x2="{px(t):.1f}" y1="{base}" y2="{base + 4}" stroke="#5b6678"/>'
        f'<text x="{px(t):.1f}" y="{base + 14}" text-anchor="middle">{t}</text>'
        for t in range(-4, 11, 2)
    )
    return (
        f'<svg class="wc-curve" viewBox="0 0 {w} {h + 4}" role="img" aria-label="z-score against ordinary text">'
        f'<polygon points="{area}" fill="#dde1e4"/>'
        f'<line x1="{pad}" x2="{w - pad}" y1="{base}" y2="{base}" stroke="#5b6678"/>{ticks}'
        f'<line x1="{px(thr):.1f}" x2="{px(thr):.1f}" y1="22" y2="{base}" stroke="#2f8f7b" stroke-dasharray="3 3"/>'
        f'<text x="{px(thr) + 4:.1f}" y="20">threshold</text>'
        f'<line x1="{px(zc):.1f}" x2="{px(zc):.1f}" y1="{py(zc) - 4:.1f}" y2="{base}" stroke="#1b2433" stroke-width="2"/>'
        f'<circle cx="{px(zc):.1f}" cy="{base}" r="3.5" fill="#1b2433"/>'
        f'<text x="{px(zc) + 6:.1f}" y="{py(zc) + 2:.1f}" style="fill:#1b2433;font-weight:600">z = {z:.2f}</text>'
        f'<text x="{px(0):.1f}" y="14" text-anchor="middle">ordinary text</text></svg>'
    )


def verdict(result: dict, threshold: float = 3.0, title: str | None = None,
            gamma: float | None = None, compact: bool = False) -> None:
    z = float(result.get("z_score", 0.0))
    n = int(result.get("tokens_scored", result.get("num_tokens", 0)) or 0)
    detected = bool(result.get("detected", z >= threshold))
    gamma = float(gamma) if gamma else float(result.get("gamma", 0.25))

    p = result.get("p_value")
    p = float(p) if p is not None else _p_value(z)
    green = result.get("green_tokens", result.get("num_green", result.get("green_count")))
    if green is None:
        green = round(gamma * n + z * math.sqrt(max(n * gamma * (1 - gamma), 0)))
    green = int(max(0, min(n, green))) if n else 0
    share = (green / n) if n else 0.0

    if detected:
        head, body, cls = "Watermark detected", "The green-token share is far above chance. This is strong evidence of this watermark.", "hit"
    elif n < 25:
        head, body, cls = "Not enough text", "Too few tokens to judge. Evidence builds with length.", ""
    else:
        head, body, cls = "No watermark signal", "The green-token share is close to chance level. No sign of this watermark.", ""

    tag = f'<div class="tag">{_h(title)}</div>' if title else ""
    curve = "" if compact else _curve_svg(z, threshold)
    pv = f"{p:.3f}" if p >= 0.001 else f"{p:.1e}"
    _md(
        f'<div class="wc-card"><div class="wc-verdict {cls} {"compact" if compact else ""}">{tag}'
        f'<h3>{head}</h3><p>{body}</p></div>{curve}'
        f'<div class="wc-stats">'
        f'<div><div class="lab">z-score</div><div class="val">{z:.2f}</div></div>'
        f'<div><div class="lab">p-value</div><div class="val">{pv}</div></div>'
        f'<div><div class="lab">Green tokens</div><div class="val">{green} of {n}</div></div>'
        f'<div><div class="lab">Green share</div><div class="val">{share:.0%}'
        f'<span class="sub">vs {gamma:.0%} by chance</span></div></div>'
        f'</div></div>'
    )


def sections(rows) -> None:
    """Section-by-section table (rows come from features.scan_sections)."""
    try:
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    except Exception:
        for row in rows:
            st.write(row)


# ------------------------------------------------------------ small widgets
def legend() -> None:
    _md('<div class="wc-legend"><span><i style="background:#cfe9d6"></i>Green token</span>'
        '<span><i style="background:#fff"></i>Other token</span></div>')


def token_demo() -> None:
    words = [("Coral", 0), ("reefs", 1), ("are", 0), ("important", 1), ("because", 0), ("they", 0),
             ("shelter", 1), ("a", 0), ("quarter", 1), ("of", 0), ("all", 0), ("marine", 1), ("life", 0)]
    spans = "".join(f'<span class="{"g" if g else "r"}">{w}</span> ' for w, g in words)
    _md(f'<div class="wc-card"><div class="wc-demo">{spans}</div>'
        '<div class="wc-demo-note">Highlighted words are on the secret green list. Ordinary writing lands on it about '
        'a quarter of the time; watermarked text lands on it far more often.</div></div>')


def status_panel(title: str, chips, stats) -> None:
    chip_html = "".join(f'<span class="wc-chip">{_h(c)}</span>' for c in chips)
    mini = "".join(f'<div><div class="lab">{_h(a)}</div><div class="val">{_h(b)}</div></div>' for a, b in stats)
    _md(f'<div class="wc-card wc-status"><div class="row"><span class="dot"></span>{_h(title)}</div>'
        f'<div class="wc-chips">{chip_html}</div><div class="mini">{mini}</div></div>')