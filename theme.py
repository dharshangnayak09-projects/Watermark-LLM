"""Dark-glass visual layer for WatermarkCheck: frosted panels, neon accents."""

from __future__ import annotations

import html

import streamlit as st

import features

NEON = "#2DF5C9"
KIND_COLOUR = {"ok": NEON, "warn": "#FFC857", "no": "#7E8CA8"}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --neon:#2DF5C9; --blue:#4DB8FF; --violet:#8B5CF6; --glass:rgba(255,255,255,.055);
  --glass-b:rgba(255,255,255,.13); --ink:#E8F1FF; --muted:#9FB0CC; }

/* atmosphere: deep navy with blurred colour orbs */
.stApp, [data-testid="stAppViewContainer"] {
  background: radial-gradient(700px 420px at 6% -4%, rgba(45,245,201,.17), transparent 60%),
              radial-gradient(760px 480px at 98% 4%, rgba(139,92,246,.22), transparent 60%),
              radial-gradient(900px 600px at 50% 112%, rgba(77,184,255,.13), transparent 60%), #070B14 !important;
  background-attachment: fixed !important; }
.block-container { max-width: 1120px; padding-top: 5.5rem; padding-bottom: 4rem; }
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }
.stMarkdown, .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4,
[class^="wm-"], [class*=" wm-"], button p, label p { font-family: 'Inter', 'Segoe UI', system-ui, sans-serif; }

/* frosted glass on native elements */
[class*="st-key-glass"], [data-testid="stExpander"], [data-testid="stMetric"] {
  background: var(--glass) !important; backdrop-filter: blur(16px) saturate(150%); -webkit-backdrop-filter: blur(16px) saturate(150%);
  border: 1px solid var(--glass-b) !important; border-radius: 16px !important;
  box-shadow: 0 10px 34px rgba(0,0,0,.38), inset 0 1px 0 rgba(255,255,255,.07); }
[data-testid="stMetric"] { padding: .7rem .9rem; }
[data-testid="stAlert"] { border-radius: 14px; backdrop-filter: blur(10px); }
[data-baseweb="textarea"]:focus-within, [data-baseweb="input"]:focus-within, [data-baseweb="select"]:focus-within {
  border-color: var(--neon) !important; box-shadow: 0 0 0 1px var(--neon), 0 0 18px rgba(45,245,201,.25) !important; }
textarea { line-height: 1.55; }
button[data-baseweb="tab"] p { font-weight: 600; }

/* buttons */
button[kind="primary"], button[data-testid="stBaseButton-primary"] {
  background: linear-gradient(135deg, #2DF5C9, #4DB8FF) !important; border: 0 !important; border-radius: 10px;
  box-shadow: 0 0 22px rgba(45,245,201,.35); font-weight: 700; min-height: 2.6rem; transition: box-shadow .2s, transform .2s; }
button[kind="primary"] p, button[data-testid="stBaseButton-primary"] p { color: #03201a !important; font-weight: 700; }
button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { box-shadow: 0 0 34px rgba(45,245,201,.65); transform: translateY(-1px); }
button[kind="secondary"], button[data-testid="stBaseButton-secondary"], .stDownloadButton button {
  background: var(--glass) !important; border: 1px solid var(--glass-b) !important; border-radius: 10px; backdrop-filter: blur(10px); }
button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover { border-color: var(--neon) !important; box-shadow: 0 0 16px rgba(45,245,201,.25); }

/* sidebar: glass rail + neon active page */
section[data-testid="stSidebar"] { background: rgba(8,13,26,.72) !important; backdrop-filter: blur(20px) saturate(160%);
  border-right: 1px solid rgba(255,255,255,.08); }
section[data-testid="stSidebar"] > div { background: transparent !important; }
a[data-testid="stSidebarNavLink"] { border-radius: 10px; margin: 2px 0; transition: background .2s; }
a[data-testid="stSidebarNavLink"]:hover { background: rgba(255,255,255,.07); }
a[data-testid="stSidebarNavLink"][aria-current="page"] {
  background: linear-gradient(90deg, rgba(45,245,201,.2), rgba(139,92,246,.1)); box-shadow: inset 3px 0 0 var(--neon), 0 0 18px rgba(45,245,201,.12); }

/* hero + page header */
.wm-hero { padding: 30px 34px; border-radius: 22px; margin-bottom: 16px; position: relative; overflow: hidden;
  background: linear-gradient(135deg, rgba(45,245,201,.13), rgba(139,92,246,.13) 55%, rgba(77,184,255,.07));
  background-size: 200% 200%; animation: wmShift 14s ease infinite; backdrop-filter: blur(16px);
  border: 1px solid rgba(45,245,201,.3); box-shadow: 0 0 44px rgba(45,245,201,.12), inset 0 1px 0 rgba(255,255,255,.1); }
@keyframes wmShift { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
.wm-kicker { color: var(--neon); font-size: .74rem; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; }
.wm-hero h1 { margin: .3rem 0 .4rem; padding: 0; font-size: 2.6rem; font-weight: 800; letter-spacing: -.03em;
  background: linear-gradient(90deg, #fff, #2DF5C9 60%, #4DB8FF); -webkit-background-clip: text; background-clip: text; color: transparent; }
.wm-hero p { margin: 0 0 14px; color: var(--muted); font-size: 1.02rem; max-width: 720px; }
.wm-chip { display: inline-block; margin: 0 8px 6px 0; padding: 3px 12px; border-radius: 999px; font-size: .78rem; color: #C9FFF3;
  background: rgba(45,245,201,.1); border: 1px solid rgba(45,245,201,.35); }
.wm-ph { display: flex; gap: 16px; align-items: center; margin: 2px 0 18px; }
.wm-ph-ic { width: 58px; height: 58px; flex: none; border-radius: 18px; display: grid; place-items: center; font-size: 1.75rem;
  background: linear-gradient(135deg, rgba(45,245,201,.22), rgba(139,92,246,.22)); border: 1px solid rgba(45,245,201,.4);
  box-shadow: 0 0 26px rgba(45,245,201,.25); }
.wm-ph h2 { margin: 2px 0; padding: 0; font-size: 1.85rem; font-weight: 800; letter-spacing: -.02em; color: var(--ink); }
.wm-ph p { margin: 0; color: var(--muted); font-size: .96rem; }

/* cards, stats */
@media (max-width: 640px) { .wm-cards { grid-template-columns: 1fr 1fr !important; } }
.wm-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin: 6px 0 14px; }
.wm-card { padding: 16px 18px; border-radius: 16px; background: var(--glass); border: 1px solid var(--glass-b);
  backdrop-filter: blur(14px); box-shadow: 0 8px 28px rgba(0,0,0,.3); transition: transform .2s, border-color .2s, box-shadow .2s; }
.wm-card:hover { transform: translateY(-3px); border-color: rgba(45,245,201,.6); box-shadow: 0 0 26px rgba(45,245,201,.2); }
.wm-card b { color: var(--ink); }
.wm-card span { display: block; margin-top: 5px; color: var(--muted); font-size: .88rem; line-height: 1.5; }
.wm-card .ic { font-size: 1.5rem; display: block; margin-bottom: 4px; }
.wm-num { display: inline-block; width: 24px; height: 24px; line-height: 24px; text-align: center; margin-right: 8px; border-radius: 50%;
  background: var(--neon); color: #03201a; font-size: .8rem; font-weight: 800; box-shadow: 0 0 12px rgba(45,245,201,.6); }
.wm-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 8px 0 18px; }
.wm-stat { padding: 16px 18px; border-radius: 16px; background: var(--glass); border: 1px solid var(--glass-b); backdrop-filter: blur(14px); }
.wm-stat i { display: block; font-style: normal; color: var(--muted); font-size: .72rem; text-transform: uppercase; letter-spacing: .09em; }
.wm-stat b { display: block; font-size: 2rem; font-weight: 800; color: var(--neon); text-shadow: 0 0 18px rgba(45,245,201,.55); line-height: 1.2; }
.wm-stat span { color: var(--muted); font-size: .78rem; }

/* verdict */
.wm-verdict { padding: 18px 20px; border-radius: 18px; margin: 10px 0 6px; border: 1px solid var(--glass-b); background: var(--glass);
  backdrop-filter: blur(16px); border-left: 5px solid #7E8CA8; box-shadow: 0 10px 34px rgba(0,0,0,.35); }
.wm-verdict.ok { border-left-color: var(--neon); box-shadow: 0 0 34px rgba(45,245,201,.14), 0 10px 34px rgba(0,0,0,.35); }
.wm-verdict.warn { border-left-color: #FFC857; }
.wm-vwrap { display: flex; gap: 20px; align-items: center; flex-wrap: wrap; }
.wm-vmain { flex: 1; min-width: 260px; }
.wm-vtop { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.wm-vtitle { font-weight: 700; color: var(--ink); }
.wm-badge { padding: 3px 12px; border-radius: 999px; font-size: .8rem; font-weight: 700; }
.wm-badge.ok { background: var(--neon); color: #03201a; box-shadow: 0 0 14px rgba(45,245,201,.5); }
.wm-badge.warn { background: #FFC857; color: #2b1d00; }
.wm-badge.no { background: #34415C; color: var(--ink); }
.wm-msg { margin: 10px 0 2px; color: #CBD8EE; font-size: .95rem; line-height: 1.5; }
.wm-gauge { position: relative; height: 10px; margin: 14px 0 4px; border-radius: 99px; background: rgba(255,255,255,.09); }
.wm-fill { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #4DB8FF, #2DF5C9); box-shadow: 0 0 14px rgba(45,245,201,.5); }
.wm-mark { position: absolute; top: -5px; width: 2px; height: 20px; background: #FFC857; box-shadow: 0 0 8px #FFC857; }
.wm-glab { color: #8393B0; font-size: .74rem; margin-bottom: 10px; }
.wm-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 10px; margin-top: 8px; }
.wm-tile { padding: 9px 12px; border-radius: 10px; background: rgba(0,0,0,.28); border: 1px solid rgba(255,255,255,.06); }
.wm-tile i { display: block; font-style: normal; color: #8393B0; font-size: .72rem; text-transform: uppercase; letter-spacing: .06em; }
.wm-tile b { color: var(--ink); font-size: 1.05rem; }
.wm-ring { width: 104px; height: 104px; flex: none; border-radius: 50%; display: grid; place-items: center;
  background: conic-gradient(var(--c) var(--p), rgba(255,255,255,.09) 0); box-shadow: 0 0 30px var(--g); }
.wm-ring-in { width: 82px; height: 82px; border-radius: 50%; background: #0A1120; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.wm-ring-in b { font-size: 1.5rem; color: var(--ink); line-height: 1.1; }
.wm-ring-in i { font-style: normal; font-size: .62rem; letter-spacing: .1em; text-transform: uppercase; color: #8393B0; }

/* section scan, diff, legend, token demo */
.wm-sec { padding: 12px 16px; margin: 8px 0; border-radius: 14px; background: var(--glass); backdrop-filter: blur(12px);
  border: 1px solid var(--glass-b); border-left: 5px solid #7E8CA8; }
.wm-sec.ok { border-left-color: var(--neon); box-shadow: 0 0 22px rgba(45,245,201,.1); }
.wm-sec.warn { border-left-color: #FFC857; }
.wm-sec-h { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 6px; }
.wm-sec-m { color: #8393B0; font-size: .8rem; }
.wm-sec-t { color: #CBD8EE; font-size: .9rem; line-height: 1.5; }
.wm-diff { padding: 14px 16px; border-radius: 14px; line-height: 1.9; background: rgba(0,0,0,.3); border: 1px solid var(--glass-b); }
.wm-del { color: #FF9AA8; background: rgba(255,90,110,.14); text-decoration: line-through; padding: 1px 3px; border-radius: 4px; }
.wm-ins { color: #A8FFEA; background: rgba(45,245,201,.18); text-decoration: none; padding: 1px 3px; border-radius: 4px; }
.wm-legend span { display: inline-block; margin-right: 14px; font-size: .8rem; color: var(--muted); }
.wm-legend i { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 5px; vertical-align: -1px; }
.wm-demo { padding: 16px 18px; border-radius: 16px; margin: 8px 0; background: var(--glass); border: 1px solid var(--glass-b); backdrop-filter: blur(14px); }
.wm-demo-h { display: flex; justify-content: space-between; margin-bottom: 8px; font-size: .85rem; color: var(--muted); }
.wm-demo-h b { color: var(--ink); }
.wm-tok { display: inline-block; margin: 3px 2px; padding: 3px 9px; border-radius: 8px; font-size: .9rem; color: #B7C4DC; background: rgba(255,255,255,.06); }
.wm-tok.g { background: rgba(45,245,201,.2); color: #CCFFF5; border: 1px solid rgba(45,245,201,.6); box-shadow: 0 0 14px rgba(45,245,201,.35); }

/* sidebar polish */
[data-testid="stSidebarHeader"] { padding: 1.3rem 1rem .5rem; }
/* no logo rendered -> drop the empty header band; keep only the collapse arrow, floated on top */
[data-testid="stSidebarHeader"]:not(:has([data-testid="stLogo"], [data-testid="stSidebarLogo"], img)) {
  height: 0 !important; min-height: 0 !important; padding: 0 !important; margin: 0 !important; overflow: visible; }
[data-testid="stSidebarHeader"]:not(:has([data-testid="stLogo"], [data-testid="stSidebarLogo"], img)) [data-testid="stSidebarCollapseButton"] {
  position: absolute; top: .6rem; right: .6rem; z-index: 5; }
[data-testid="stSidebarNav"] { padding-top: .1rem; }
[data-testid="stNavSectionHeader"] { text-transform: uppercase; letter-spacing: .14em; font-size: .66rem !important;
  color: #7F90AE !important; font-weight: 700; margin-top: .7rem; }
a[data-testid="stSidebarNavLink"] { padding: .5rem .75rem; font-weight: 500; }
a[data-testid="stSidebarNavLink"][aria-current="page"] { font-weight: 700; }
[data-testid="stSidebarUserContent"] { padding-top: .2rem; }

/* top navigation bar */
header[data-testid="stHeader"] { background: rgba(8,13,26,.72); backdrop-filter: blur(16px) saturate(160%);
  border-bottom: 1px solid rgba(255,255,255,.08); }
a[data-testid="stTopNavLink"], [data-testid="stTopNavLink"] { border-radius: 10px; padding: .4rem .8rem; font-weight: 500;
  transition: background .2s; }
[data-testid="stTopNavLink"]:hover { background: rgba(255,255,255,.07); }
[data-testid="stTopNavLink"][aria-current="page"] { font-weight: 700;
  background: linear-gradient(90deg, rgba(45,245,201,.2), rgba(139,92,246,.12));
  box-shadow: inset 0 -2px 0 var(--neon), 0 0 16px rgba(45,245,201,.12); }

/* top menu: centred on the whole bar, equal space left of Home and right of Learn */
header[data-testid="stHeader"] { height: 3.75rem; align-items: center; }
@media (min-width: 980px) {
  [data-testid="stTopNav"] { position: absolute; left: 0; right: 0; top: 50%; transform: translateY(-50%);
    width: 100%; justify-content: center; pointer-events: none; z-index: 1; }
  [data-testid="stTopNav"] > * { pointer-events: auto; }
  [data-testid="stToolbar"], [data-testid="stHeaderLogo"] { position: relative; z-index: 2; }
}
.wm-sbh { display: flex; align-items: center; gap: 8px; margin: 14px 0 8px; font-size: .68rem; font-weight: 700;
  letter-spacing: .15em; text-transform: uppercase; color: #7F90AE; }
.wm-sbh::after { content: ""; flex: 1; height: 1px; background: linear-gradient(90deg, rgba(255,255,255,.14), transparent); }
.wm-status { padding: 14px 14px 12px; border-radius: 16px; background: var(--glass); border: 1px solid var(--glass-b);
  backdrop-filter: blur(14px); box-shadow: 0 8px 26px rgba(0,0,0,.32); }
.wm-live { display: flex; align-items: center; gap: 10px; font-size: .86rem; font-weight: 600; color: var(--ink); }
.wm-live i { width: 9px; height: 9px; border-radius: 50%; background: var(--neon); animation: wmPulse 2s infinite; }
@keyframes wmPulse { 0%{box-shadow:0 0 0 0 rgba(45,245,201,.65)} 70%{box-shadow:0 0 0 9px rgba(45,245,201,0)} 100%{box-shadow:0 0 0 0 rgba(45,245,201,0)} }
.wm-mini { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.wm-mini span { padding: 3px 9px; border-radius: 999px; font-size: .72rem; color: #BCD0EE; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.1); }
.wm-counters { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 10px; }
.wm-counter { padding: 8px 10px; border-radius: 12px; background: rgba(0,0,0,.28); border: 1px solid rgba(255,255,255,.07); }
.wm-counter i { display: block; font-style: normal; font-size: .64rem; letter-spacing: .09em; text-transform: uppercase; color: #8393B0; }
.wm-counter b { font-size: 1.35rem; font-weight: 800; color: var(--neon); text-shadow: 0 0 14px rgba(45,245,201,.5); }
"""


def _h(s: str) -> str:
    """Collapse indented multi-line HTML (blank/indented lines would break markdown)."""
    return "".join(line.strip() for line in s.strip().splitlines())


def show(s: str) -> None:
    st.markdown(_h(s), unsafe_allow_html=True)


def inject() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def hero(kicker: str, title: str, subtitle: str, chips=()) -> None:
    chip_html = "".join(f'<span class="wm-chip">{html.escape(c)}</span>' for c in chips)
    show(f"""
    <div class="wm-hero"><div class="wm-kicker">{html.escape(kicker)}</div>
    <h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p>
    <div>{chip_html}</div></div>
    """)


def page_header(icon: str, title: str, subtitle: str, kicker: str = "WatermarkCheck") -> None:
    show(f"""
    <div class="wm-ph"><div class="wm-ph-ic">{icon}</div><div>
    <div class="wm-kicker">{html.escape(kicker)}</div><h2>{html.escape(title)}</h2>
    <p>{html.escape(subtitle)}</p></div></div>
    """)


def cards(items, numbered: bool = True, columns: int | None = None) -> None:
    """items: list of (title, text) or (title, text, icon)."""
    parts = []
    for i, item in enumerate(items, 1):
        title, text = item[0], item[1]
        lead = f'<span class="wm-num">{i}</span>' if numbered else ""
        icon = f'<span class="ic">{html.escape(item[2])}</span>' if len(item) > 2 else ""
        parts.append(f'<div class="wm-card">{icon}{lead}<b>{html.escape(title)}</b><span>{html.escape(text)}</span></div>')
    style = f' style="grid-template-columns:repeat({columns},1fr);gap:1rem"' if columns else ""
    show(f'<div class="wm-cards"{style}>{"".join(parts)}</div>')


def stat_cards(items) -> None:
    """items: list of (label, value, note)."""
    parts = [f'<div class="wm-stat"><i>{html.escape(l)}</i><b>{html.escape(str(v))}</b><span>{html.escape(n)}</span></div>'
             for l, v, n in items]
    show(f'<div class="wm-stats">{"".join(parts)}</div>')


def brand_note() -> None:
    show('<div class="wm-glab">💧 WatermarkCheck · GPT-2 green-list watermark</div>')


def legend() -> None:
    show("""
    <div class="wm-legend">
    <span><i style="background:rgba(45,245,201,.55)"></i>Green token (favoured by the watermark)</span>
    <span><i style="background:rgba(255,255,255,.14)"></i>Red token</span>
    <span><i style="border-bottom:2px dotted #9FB0CC"></i>Not scored</span></div>
    """)


def verdict(result: dict, threshold: float, title: str = "", compact: bool = False,
            gamma: float = 0.25) -> None:
    label, kind, msg = features.evidence_level(result, threshold)
    z = result["z_score"]
    z = 0.0 if z != z else float(z)
    n, g = int(result["tokens_scored"]), int(result["green_tokens"])
    frac = g / n if n else 0.0
    top = max(8.0, z * 1.15)
    fill = max(0.0, min(z / top, 1.0)) * 100
    mark = min(threshold / top, 1.0) * 100

    tiles = [("Z-score", f"{z:.2f}"), ("P-value", result["p_value_display"]),
             ("Green tokens", f"{g}/{n} · {frac:.0%}")]
    if not compact:
        tiles.append(("Tokens scored", str(n)))
    tile_html = "".join(f'<div class="wm-tile"><i>{k}</i><b>{html.escape(v)}</b></div>' for k, v in tiles)
    msg_html = "" if compact else (
        f'<div class="wm-msg">{html.escape(msg)} Unwatermarked text is expected to be about '
        f"{gamma:.0%} green; this text is {frac:.0%}.</div>"
    )
    title_html = f'<span class="wm-vtitle">{html.escape(title)}</span>' if title else ""
    ring = ""
    if not compact:
        col = KIND_COLOUR[kind]
        ring = (f'<div class="wm-ring" style="--p:{fill:.1f}%;--c:{col};--g:{col}55"><div class="wm-ring-in">'
                f'<b>{z:.1f}</b><i>z-score</i></div></div>')
    show(f"""
    <div class="wm-verdict {kind}"><div class="wm-vwrap">{ring}<div class="wm-vmain">
    <div class="wm-vtop">{title_html}<span class="wm-badge {kind}">{html.escape(label)}</span></div>
    {msg_html}
    <div class="wm-gauge"><div class="wm-fill" style="width:{fill:.1f}%"></div>
    <div class="wm-mark" style="left:{mark:.1f}%"></div></div>
    <div class="wm-glab">Bar = z-score · amber marker = detection threshold (z = {threshold:.1f})</div>
    <div class="wm-tiles">{tile_html}</div></div></div></div>
    """)


def sections(rows) -> None:
    """Colour-coded glass cards, one per document section."""
    parts = []
    for r in rows:
        flat = " ".join(r["text"].split())
        prev = html.escape(flat[:230]) + ("…" if len(flat) > 230 else "")
        z = 0.0 if r["z"] != r["z"] else r["z"]
        parts.append(
            f'<div class="wm-sec {r["kind"]}"><div class="wm-sec-h"><b>Section {r["n"]}</b>'
            f'<span class="wm-badge {r["kind"]}">{html.escape(r["label"])}</span>'
            f'<span class="wm-sec-m">{r["words"]} words · z = {z:.2f}</span></div>'
            f'<div class="wm-sec-t">{prev}</div></div>'
        )
    show("".join(parts))


def token_demo() -> None:
    """Static illustration of green-token share in watermarked vs ordinary text."""
    rows = [
        ("Watermarked text", [("Ocean", 0), ("pollution", 1), ("harms", 1), ("marine", 0), ("life", 1), ("because", 1),
                              ("plastic", 1), ("waste", 0), ("poisons", 1), ("the", 0), ("water", 1), ("and", 1),
                              ("kills", 1), ("fish", 0), ("every", 1), ("year", 1)]),
        ("Ordinary text", [("I", 0), ("saw", 0), ("plastic", 1), ("washed", 0), ("up", 0), ("on", 0), ("the", 0),
                           ("beach", 0), ("last", 1), ("weekend", 0), ("and", 0), ("it", 0), ("really", 0),
                           ("bothered", 1), ("me", 0), ("a", 0)]),
    ]
    parts = []
    for title, toks in rows:
        g = sum(f for _, f in toks)
        chips = "".join(f'<span class="wm-tok{" g" if f else ""}">{html.escape(w)}</span>' for w, f in toks)
        parts.append(f'<div class="wm-demo"><div class="wm-demo-h"><b>{title}</b>'
                     f'<span>{g} of {len(toks)} words green · {g / len(toks):.0%}</span></div>{chips}</div>')
    show("".join(parts) + '<div class="wm-glab">Illustration only. Glowing words are “green”: ordinary text hits about 1 in 4 '
                          "by chance, watermarked text far more often.</div>")


def sidebar_title(icon: str, text: str) -> None:
    show(f'<div class="wm-sbh"><span>{html.escape(icon)}</span><span>{html.escape(text)}</span></div>')


def status_panel(text: str, chips, counters) -> None:
    """Live model status with settings chips and session counters. counters: [(label, value)]."""
    chip_html = "".join(f"<span>{html.escape(c)}</span>" for c in chips)
    count_html = "".join(f'<div class="wm-counter"><i>{html.escape(l)}</i><b>{html.escape(str(v))}</b></div>' for l, v in counters)
    show(f"""
    <div class="wm-status"><div class="wm-live"><i></i>{html.escape(text)}</div>
    <div class="wm-mini">{chip_html}</div><div class="wm-counters">{count_html}</div></div>
    """)