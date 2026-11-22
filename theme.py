"""Visual layer for WatermarkCheck: CSS and small HTML components."""

from __future__ import annotations

import html

import streamlit as st

import features

CSS = """
.block-container { max-width: 1120px; padding-top: 2rem; padding-bottom: 4rem; }
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }

/* hero */
.wm-hero { padding: 28px 32px; border-radius: 18px; margin-bottom: 14px;
  background: linear-gradient(135deg, rgba(73,198,178,.18), rgba(99,124,255,.10) 60%, rgba(255,255,255,.02));
  border: 1px solid rgba(255,255,255,.09); }
.wm-kicker { color: #49C6B2; font-size: .75rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; }
.wm-hero h1 { margin: .25rem 0 .4rem; padding: 0; font-size: 2.4rem; font-weight: 800; letter-spacing: -.03em;
  background: linear-gradient(90deg, #EAF2F1, #49C6B2); -webkit-background-clip: text; background-clip: text; color: transparent; }
.wm-hero p { margin: 0 0 14px; color: #A9BBBA; font-size: 1.02rem; max-width: 720px; }
.wm-chip { display: inline-block; margin: 0 8px 6px 0; padding: 3px 11px; border-radius: 999px; font-size: .78rem;
  color: #BFEDE5; background: rgba(73,198,178,.12); border: 1px solid rgba(73,198,178,.28); }

/* cards */
.wm-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin: 6px 0 14px; }
.wm-card { padding: 14px 16px; border-radius: 14px; background: rgba(255,255,255,.035); border: 1px solid rgba(255,255,255,.08); }
.wm-card b { color: #EAF2F1; }
.wm-card span { display: block; margin-top: 4px; color: #A9BBBA; font-size: .88rem; line-height: 1.45; }
.wm-num { display: inline-block; width: 24px; height: 24px; line-height: 24px; text-align: center; margin-right: 8px;
  border-radius: 50%; background: #49C6B2; color: #06211d; font-size: .8rem; font-weight: 800; }

/* verdict */
.wm-verdict { padding: 18px 20px; border-radius: 16px; margin: 10px 0 6px; border: 1px solid rgba(255,255,255,.09);
  background: rgba(255,255,255,.035); border-left: 5px solid #5B6B75; }
.wm-verdict.ok { border-left-color: #49C6B2; background: rgba(73,198,178,.07); }
.wm-verdict.warn { border-left-color: #F2B94B; background: rgba(242,185,75,.07); }
.wm-verdict.no { border-left-color: #7F93A0; }
.wm-vtop { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.wm-vtitle { font-weight: 700; color: #EAF2F1; }
.wm-badge { padding: 3px 12px; border-radius: 999px; font-size: .8rem; font-weight: 700; }
.wm-badge.ok { background: #49C6B2; color: #06211d; }
.wm-badge.warn { background: #F2B94B; color: #2b1d00; }
.wm-badge.no { background: #3A4A54; color: #EAF2F1; }
.wm-msg { margin: 10px 0 2px; color: #C8D6D5; font-size: .95rem; line-height: 1.5; }
.wm-gauge { position: relative; height: 10px; margin: 14px 0 4px; border-radius: 99px; background: rgba(255,255,255,.09); }
.wm-fill { height: 100%; border-radius: 99px; background: linear-gradient(90deg, #2E8F80, #49C6B2); }
.wm-mark { position: absolute; top: -5px; width: 2px; height: 20px; background: #F2B94B; }
.wm-glab { color: #8DA0A0; font-size: .74rem; margin-bottom: 10px; }
.wm-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 10px; margin-top: 8px; }
.wm-tile { padding: 9px 12px; border-radius: 10px; background: rgba(0,0,0,.22); }
.wm-tile i { display: block; font-style: normal; color: #8DA0A0; font-size: .72rem; text-transform: uppercase; letter-spacing: .06em; }
.wm-tile b { color: #EAF2F1; font-size: 1.05rem; }

/* diff + legend */
.wm-diff { padding: 14px 16px; border-radius: 12px; line-height: 1.9; background: rgba(0,0,0,.2); border: 1px solid rgba(255,255,255,.07); }
.wm-del { color: #FF9B9B; background: rgba(255,90,90,.12); text-decoration: line-through; padding: 1px 3px; border-radius: 4px; }
.wm-ins { color: #9BF0DE; background: rgba(73,198,178,.16); text-decoration: none; padding: 1px 3px; border-radius: 4px; }
.wm-legend span { display: inline-block; margin-right: 14px; font-size: .8rem; color: #A9BBBA; }
.wm-legend i { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 5px; vertical-align: -1px; }

/* section scan */
.wm-sec { padding: 12px 16px; margin: 8px 0; border-radius: 12px; background: rgba(255,255,255,.03);
  border: 1px solid rgba(255,255,255,.08); border-left: 5px solid #5B6B75; }
.wm-sec.ok { border-left-color: #49C6B2; background: rgba(73,198,178,.07); }
.wm-sec.warn { border-left-color: #F2B94B; }
.wm-sec-h { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 6px; }
.wm-sec-m { color: #8DA0A0; font-size: .8rem; }
.wm-sec-t { color: #C8D6D5; font-size: .9rem; line-height: 1.5; }

/* sidebar brand */
.wm-brand { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }
.wm-logo { width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center; font-size: 1.3rem;
  background: linear-gradient(135deg, #49C6B2, #3E6BE0); }
.wm-brand-name { font-weight: 800; font-size: 1.05rem; color: #EAF2F1; }
.wm-brand-sub { font-size: .74rem; color: #8DA0A0; }

/* widgets */
button[data-baseweb="tab"] p { font-weight: 600; }
div.stButton > button, div.stDownloadButton > button { border-radius: 10px; }
div.stButton > button[kind="primary"] { font-weight: 700; min-height: 2.6rem; color: #06211d; }
textarea { line-height: 1.55; }
"""


def _h(s: str) -> str:
    """Collapse indented multi-line HTML (blank/indented lines would break markdown)."""
    return "".join(line.strip() for line in s.strip().splitlines())


def show(s: str) -> None:
    st.markdown(_h(s), unsafe_allow_html=True)


def inject() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def brand() -> None:
    show("""
    <div class="wm-brand"><div class="wm-logo">💧</div>
    <div><div class="wm-brand-name">WatermarkCheck</div>
    <div class="wm-brand-sub">GPT-2 · green-list watermark</div></div></div>
    """)


def hero(kicker: str, title: str, subtitle: str, chips=()) -> None:
    chip_html = "".join(f'<span class="wm-chip">{html.escape(c)}</span>' for c in chips)
    show(f"""
    <div class="wm-hero"><div class="wm-kicker">{html.escape(kicker)}</div>
    <h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p>
    <div>{chip_html}</div></div>
    """)


def cards(items, numbered: bool = True) -> None:
    """items: list of (title, text)."""
    parts = []
    for i, (title, text) in enumerate(items, 1):
        num = f'<span class="wm-num">{i}</span>' if numbered else ""
        parts.append(
            f'<div class="wm-card">{num}<b>{html.escape(title)}</b>'
            f"<span>{html.escape(text)}</span></div>"
        )
    show(f'<div class="wm-cards">{"".join(parts)}</div>')


def legend() -> None:
    show("""
    <div class="wm-legend">
    <span><i style="background:rgba(73,198,178,.55)"></i>Green token (favoured by the watermark)</span>
    <span><i style="background:rgba(255,255,255,.14)"></i>Red token</span>
    <span><i style="border-bottom:2px dotted #A9BBBA"></i>Not scored</span></div>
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
    show(f"""
    <div class="wm-verdict {kind}">
    <div class="wm-vtop">{title_html}<span class="wm-badge {kind}">{html.escape(label)}</span></div>
    {msg_html}
    <div class="wm-gauge"><div class="wm-fill" style="width:{fill:.1f}%"></div>
    <div class="wm-mark" style="left:{mark:.1f}%"></div></div>
    <div class="wm-glab">Bar = z-score · amber marker = detection threshold (z = {threshold:.1f})</div>
    <div class="wm-tiles">{tile_html}</div></div>
    """)


def sections(rows) -> None:
    """Colour-coded cards, one per document section."""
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
