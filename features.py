"""Pure helper logic for the WatermarkCheck UI (no Streamlit import, easy to test)."""

from __future__ import annotations

import difflib
import html
import math
import re
from typing import Any, Callable

EXAMPLES = {
    "Ocean pollution": "Ocean pollution harms marine life because",
    "Coral reefs": "Coral reefs are important because",
    "Renewable energy": "Renewable energy is useful because",
    "Sleep": "Getting enough sleep matters because",
}

HUMAN_EXAMPLE = (
    "I walked along the shore last weekend and noticed how much plastic had "
    "washed up with the tide. My neighbour says it gets worse every year, and "
    "honestly I think she is right."
)

EDIT_TYPES = [
    "Random word deletion",
    "Truncate from the end",
    "Insert extra words",
    "Synonym replacement",
    "Reorder sentences",
    "Lowercase and remove punctuation",
]
NO_STRENGTH = ("Reorder sentences", "Lowercase and remove punctuation")
STRENGTH_LABEL = {
    "Insert extra words": "Words to insert (%)",
    "Synonym replacement": "Words to replace (%)",
}


def _clean(z: float) -> float:
    return 0.0 if z is None or (isinstance(z, float) and math.isnan(z)) else float(z)


def evidence_level(result: dict[str, Any], threshold: float = 3.0) -> tuple[str, str, str]:
    """Return (label, kind, plain-language message). kind: ok | no | warn."""
    z = _clean(result["z_score"])
    n = int(result["tokens_scored"])
    if n < 20:
        return (
            "Too short to judge", "warn",
            f"Only {n} tokens could be scored. Short texts give weak evidence "
            "either way, so add more text for a reliable verdict.",
        )
    if result["detected"]:
        if z >= 6:
            return ("Very strong signal", "ok",
                    "The green-token pattern is far beyond what chance produces. "
                    "This text almost certainly came from the watermarked model.")
        if z >= 4:
            return ("Strong signal", "ok",
                    "Many more green tokens than chance would give. This text very "
                    "likely carries this watermark.")
        return ("Watermark detected", "ok",
                f"The score is above the detection threshold (z ≥ {threshold:.1f}), "
                "but not by a wide margin. Treat it as likely, not certain.")
    if z >= 2:
        return ("Inconclusive", "warn",
                "A small excess of green tokens, but below the threshold. It could "
                "be a weakened watermark or just chance.")
    return ("No watermark signal", "no",
            "The green-token share is close to chance level. No sign of this watermark.")


def signal_kept(base_z: float, new_z: float) -> float | None:
    """Share of the original z-score that survives an edit (0 to 1)."""
    base_z, new_z = _clean(base_z), _clean(new_z)
    if base_z <= 0:
        return None
    return max(0.0, min(new_z / base_z, 1.0))


def split_texts(raw: str) -> list[str]:
    """Split pasted text into separate documents on lines containing only ---."""
    return [p.strip() for p in re.split(r"(?m)^\s*-{3,}\s*$", raw or "") if p.strip()]


def _preview(text: str, n: int = 70) -> str:
    t = " ".join(text.split())
    return t[:n] + ("…" if len(t) > n else "")


def batch_detect(engine, texts: list[str], progress: Callable[[float], None] | None = None,
                 limit: int = 100) -> list[dict[str, Any]]:
    rows = []
    texts = texts[:limit]
    for i, text in enumerate(texts, 1):
        row = {"#": i, "Preview": _preview(text), "Words": len(text.split())}
        try:
            r = engine.detect(text)
            row.update({
                "Tokens scored": r["tokens_scored"],
                "Z-score": round(r["z_score"], 2),
                "Green %": round(100 * r["green_fraction"], 1),
                "Verdict": "Watermark detected" if r["detected"] else "Not detected",
            })
        except Exception as exc:  # keep the batch going
            row.update({"Tokens scored": 0, "Z-score": float("nan"),
                        "Green %": float("nan"), "Verdict": f"Error: {exc}"})
        rows.append(row)
        if progress:
            progress(i / len(texts))
    return rows


def attack_all(engine, text: str, percent: int = 30) -> list[dict[str, Any]]:
    """Run every edit once and score it."""
    base = engine.detect(text)
    rows = []
    for edit in EDIT_TYPES:
        edited = engine.edit_text(text, edit, percent)
        try:
            r = engine.detect(edited)
            kept = signal_kept(base["z_score"], r["z_score"])
            rows.append({
                "Edit": edit,
                "Z-score": round(r["z_score"], 2),
                "Signal kept": "–" if kept is None else f"{kept:.0%}",
                "Verdict": "Still detected" if r["detected"] else "Signal lost",
            })
        except Exception as exc:
            rows.append({"Edit": edit, "Z-score": float("nan"),
                         "Signal kept": "–", "Verdict": f"Error: {exc}"})
    return rows


def diff_html(before: str, after: str) -> str:
    """Word-level diff: removed words struck through, added words highlighted."""
    a, b = before.split(), after.split()
    out: list[str] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(html.escape(" ".join(a[i1:i2])))
        else:
            if i2 > i1:
                out.append(f'<del class="wm-del">{html.escape(" ".join(a[i1:i2]))}</del>')
            if j2 > j1:
                out.append(f'<ins class="wm-ins">{html.escape(" ".join(b[j1:j2]))}</ins>')
    return '<div class="wm-diff">' + " ".join(out) + "</div>"


# ==========================================================================
# Real-life additions: own key, file import, section scan, readable report
# ==========================================================================
import datetime as _dt
import hashlib
import io


def key_from_text(raw: str | None) -> int | None:
    """Turn a user's secret (a number or any phrase) into a watermark key."""
    raw = (raw or "").strip()
    if not raw:
        return None
    if raw.isdigit() and 0 < int(raw) < 10**9:
        return int(raw)
    return int(hashlib.sha256(raw.encode("utf-8")).hexdigest(), 16) % (10**9 - 1) + 1


def length_hint(n_words: int) -> tuple[str, str]:
    """(kind, message): live guidance on whether a text is long enough."""
    if n_words == 0:
        return "warn", "Paste or upload some text to begin."
    if n_words < 25:
        return "warn", f"⚠️ {n_words} words: too short for a reliable result. Aim for 40+ (about {40 - n_words} more)."
    if n_words < 40:
        return "fair", f"🟡 {n_words} words: usable, but 40+ words gives much stronger evidence."
    return "ok", f"✅ {n_words} words: enough for a meaningful check."


def extract_text(name: str, data: bytes) -> str:
    """Read text from .txt/.md/.pdf/.docx bytes."""
    ext = name.lower().rsplit(".", 1)[-1]
    if ext in ("txt", "md"):
        return data.decode("utf-8", errors="ignore")
    if ext == "pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("PDF support needs pypdf: pip install pypdf") from exc
        pages = [(pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages]
        return "\n\n".join(p.strip() for p in pages if p.strip())
    if ext == "docx":
        try:
            import docx
        except ImportError as exc:
            raise RuntimeError("Word support needs python-docx: pip install python-docx") from exc
        paras = [p.text.strip() for p in docx.Document(io.BytesIO(data)).paragraphs]
        return "\n\n".join(p for p in paras if p)
    raise ValueError(f"Unsupported file type: .{ext}")


def make_sections(text: str, min_words: int = 40) -> list[str]:
    """Group a document into sections of at least `min_words` words."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    units, sep = (paras, "\n\n") if len(paras) >= 2 else (re.split(r"(?<=[.!?])\s+", text.strip()), " ")
    sections: list[str] = []
    buf: list[str] = []
    for u in units:
        if not u.strip():
            continue
        buf.append(u)
        if sum(len(x.split()) for x in buf) >= min_words:
            sections.append(sep.join(buf))
            buf = []
    if buf:
        if sections and sum(len(x.split()) for x in buf) < min_words:
            sections[-1] += sep + sep.join(buf)
        else:
            sections.append(sep.join(buf))
    return sections


def scan_sections(engine, text: str, threshold: float, min_words: int = 40) -> list[dict[str, Any]]:
    rows = []
    for i, sec in enumerate(make_sections(text, min_words), 1):
        try:
            r = engine.detect(sec)
        except Exception:
            continue
        label, kind, _ = evidence_level(r, threshold)
        rows.append({
            "n": i, "words": len(sec.split()), "tokens": r["tokens_scored"],
            "z": r["z_score"], "label": label, "kind": kind,
            "flagged": bool(r["detected"]) and r["tokens_scored"] >= 20, "text": sec,
        })
    return rows


def section_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = sum(r["words"] for r in rows)
    flagged_words = sum(r["words"] for r in rows if r["flagged"])
    return {
        "sections": len(rows),
        "flagged": sum(r["flagged"] for r in rows),
        "pct_words": (flagged_words / total) if total else 0.0,
    }


def report_html(*, text: str, result: dict[str, Any], threshold: float, gamma: float,
                sections: list[dict[str, Any]] | None = None,
                pieces: list[str] | None = None, mask: list | None = None,
                custom_key: bool = False, bias: float | None = None) -> str:
    """A standalone, print-friendly HTML report (open it, then Print → Save as PDF)."""
    label, kind, msg = evidence_level(result, threshold)
    colour = {"ok": "#1f9d8a", "warn": "#c98a00", "no": "#5b6b75"}[kind]
    esc = html.escape
    n, g = int(result["tokens_scored"]), int(result["green_tokens"])
    frac = g / n if n else 0.0
    now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    tiles = "".join(
        f'<div class="t"><i>{k}</i><b>{esc(v)}</b></div>'
        for k, v in [("Z-score", f"{_clean(result['z_score']):.2f}"), ("P-value", result["p_value_display"]),
                     ("Green tokens", f"{g}/{n} ({frac:.0%})"), ("Threshold", f"z ≥ {threshold:.1f}")]
    )
    sec_html = ""
    if sections:
        rows = "".join(
            f"<tr><td>{r['n']}</td><td>{r['words']}</td><td>{_clean(r['z']):.2f}</td>"
            f"<td>{esc(r['label'])}</td><td>{esc(' '.join(r['text'].split())[:90])}…</td></tr>"
            for r in sections
        )
        s = section_summary(sections)
        sec_html = (
            f"<h2>Section-by-section</h2><p>{s['flagged']} of {s['sections']} sections flagged "
            f"(about {s['pct_words']:.0%} of the words).</p>"
            f"<table><tr><th>#</th><th>Words</th><th>Z</th><th>Verdict</th><th>Starts with</th></tr>{rows}</table>"
        )
    heat_html = ""
    if pieces and mask:
        spans = []
        for piece, m in zip(pieces, mask):
            t = esc(piece).replace("\n", "<br>")
            style = "background:#bfeee5;" if m is True else ("border-bottom:1px dotted #999;" if m is None else "")
            spans.append(f'<span style="{style}">{t}</span>')
        heat_html = ("<h2>Token evidence</h2><p class='m'>Highlighted = green token (favoured by the watermark). "
                     "Ordinary text is about " f"{gamma:.0%} green.</p><div class='heat'>{''.join(spans)}</div>")

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>WatermarkCheck report</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:820px;margin:32px auto;padding:0 18px;color:#1c2a2e;line-height:1.55}}
h1{{margin:0 0 4px}}h2{{margin-top:28px;border-bottom:1px solid #dde5e4;padding-bottom:4px}}.m{{color:#667}}
.v{{border-left:6px solid {colour};background:#f4f8f8;padding:14px 18px;border-radius:8px;margin:16px 0}}
.v b.l{{color:{colour};font-size:1.25rem}}.tiles{{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}}
.t{{background:#fff;border:1px solid #dde5e4;border-radius:8px;padding:8px 12px}}.t i{{display:block;font-style:normal;font-size:.7rem;color:#778;text-transform:uppercase}}
table{{border-collapse:collapse;width:100%;font-size:.85rem}}td,th{{border:1px solid #dde5e4;padding:5px 8px;text-align:left}}
.heat{{line-height:2;white-space:pre-wrap;font-size:.92rem}}.note{{background:#fff8e6;border:1px solid #f0d58a;border-radius:8px;padding:10px 14px;font-size:.88rem;margin-top:24px}}
code{{font-size:.78rem;word-break:break-all}}@media print{{body{{margin:0}}}}</style></head><body>
<h1>WatermarkCheck report</h1><div class="m">Generated {now} · GPT-2 green-list watermark{' · custom key' if custom_key else ' · demo/default key'}{f' · bias +{bias:g}' if bias is not None else ''}</div>
<div class="v"><b class="l">{esc(label)}</b><div>{esc(msg)}</div><div class="tiles">{tiles}</div></div>
<h2>Text analysed</h2><p class="m">{len(text.split())} words · SHA-256 <code>{hashlib.sha256(text.encode('utf-8')).hexdigest()}</code></p>
{sec_html}{heat_html}
<div class="note"><b>Responsible use.</b> This result applies to this watermark setup only; it does not identify who wrote the text.
Treat it as one piece of evidence, never as proof against a person. Short, repetitive or heavily edited texts can mislead. The secret key is not included in this report.</div>
</body></html>"""
