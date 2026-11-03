"""Forensic extras for WatermarkCheck.

Adds token-level explanation, mixed-authorship localisation, robustness
sweeps, a small evaluation harness and tamper-evident evidence reports.
Works on top of watermark_engine.WatermarkEngine without changing it.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import math
from typing import Any, Callable

import numpy as np
import torch

REPORT_VERSION = 1


# --------------------------------------------------------------------------
# Token-level analysis
# --------------------------------------------------------------------------
def _gamma(engine) -> float:
    return float(engine.watermark_config.greenlist_ratio)


def token_green_mask(engine, text: str, max_length: int = 1024):
    """Return (token_pieces, mask).

    mask[i] is True (green), False (red) or None (not scored, e.g. the first
    token which has no preceding context). Uses the detector's own green-list
    function so the colours match the detector's verdict.
    """
    ids = engine.tokenizer(
        text, return_tensors="pt", truncation=True, max_length=max_length
    )["input_ids"][0].tolist()

    processor = engine.detector.processor
    context_width = int(getattr(processor, "context_width", 1))
    cache: dict[tuple, set] = {}
    mask: list[bool | None] = []

    for i, tok in enumerate(ids):
        if i < context_width:
            mask.append(None)
            continue
        prefix = tuple(ids[i - context_width:i])
        if prefix not in cache:
            green = processor._get_greenlist_ids(
                torch.tensor(prefix, device=engine.device, dtype=torch.long)
            )
            cache[prefix] = set(green.tolist())
        mask.append(tok in cache[prefix])

    pieces = [engine.tokenizer.decode([t]) for t in ids]
    return pieces, mask


def heatmap_html(pieces: list[str], mask: list[bool | None]) -> str:
    spans = []
    for piece, m in zip(pieces, mask):
        text = html.escape(piece).replace("\n", "<br>")
        if m is True:
            style = "background:rgba(73,198,178,0.40);"
        elif m is False:
            style = "background:rgba(255,255,255,0.06);"
        else:
            style = "text-decoration:underline dotted;"
        spans.append(
            f'<span style="{style}padding:2px 1px;border-radius:3px;">{text}</span>'
        )
    return (
        '<div style="white-space:pre-wrap;line-height:2.1;font-size:0.95rem;">'
        + "".join(spans)
        + "</div>"
    )


# --------------------------------------------------------------------------
# Rolling z-score / localisation
# --------------------------------------------------------------------------
def z_score(green: float, n: float, gamma: float) -> float:
    if n <= 0:
        return 0.0
    return (green - gamma * n) / math.sqrt(n * gamma * (1 - gamma))


def analyse(engine, text: str, window: int = 40, threshold: float = 4.0) -> dict[str, Any]:
    pieces, mask = token_green_mask(engine, text)
    gamma = _gamma(engine)
    scored_idx = [i for i, m in enumerate(mask) if m is not None]
    flags = np.array([1.0 if mask[i] else 0.0 for i in scored_idx])
    n = len(flags)

    out: dict[str, Any] = {
        "pieces": pieces,
        "mask": mask,
        "scored": n,
        "green": int(flags.sum()) if n else 0,
        "overall_z": z_score(flags.sum(), n, gamma) if n else 0.0,
        "window": 0,
        "window_ends": [],
        "window_z": [],
        "spans": [],
    }
    if n < 5:
        return out

    w = min(window, n)
    csum = np.concatenate([[0.0], np.cumsum(flags)])
    greens = csum[w:] - csum[:-w]
    z = (greens - gamma * w) / math.sqrt(w * gamma * (1 - gamma))

    covered = np.zeros(n, dtype=bool)
    for s in np.where(z >= threshold)[0]:
        covered[s:s + w] = True

    spans, start = [], None
    for i, c in enumerate(covered):
        if c and start is None:
            start = i
        if start is not None and (not c or i == n - 1):
            end = i + 1 if c else i
            spans.append((scored_idx[start], scored_idx[end - 1] + 1))
            start = None

    out.update(
        window=w,
        window_ends=list(range(w, n + 1)),
        window_z=z.tolist(),
        spans=spans,
    )
    return out


# --------------------------------------------------------------------------
# Robustness sweep
# --------------------------------------------------------------------------
SWEEP_ATTACKS = ["Random word deletion", "Truncate from the end", "Insert extra words"]


def robustness_sweep(engine, text: str, percents: list[int]) -> list[dict[str, Any]]:
    rows = []
    for attack in SWEEP_ATTACKS:
        for p in percents:
            edited = engine.edit_text(text, attack, p)
            try:
                r = engine.detect(edited)
                z, det = r["z_score"], r["detected"]
            except Exception:
                z, det = float("nan"), False
            rows.append({"attack": attack, "percent": p, "z_score": z, "detected": det})
    return rows


# --------------------------------------------------------------------------
# Evaluation lab
# --------------------------------------------------------------------------
def evaluate(
    engine,
    prompts: list[str],
    samples_per_prompt: int,
    max_tokens: int,
    temperature: float,
    progress: Callable[[float], None] | None = None,
) -> dict[str, Any]:
    wm_z: list[float] = []
    plain_z: list[float] = []
    total = len(prompts) * samples_per_prompt * 2
    done = 0

    for prompt in prompts:
        for _ in range(samples_per_prompt):
            for watermarked, bucket in ((True, wm_z), (False, plain_z)):
                text = engine.generate(prompt, max_tokens, temperature, watermarked)
                bucket.append(engine.detect(prompt + " " + text)["z_score"])
                done += 1
                if progress:
                    progress(done / total)

    thr = float(getattr(engine.detector, "z_threshold", 3.0))
    tpr = float(np.mean([z >= thr for z in wm_z])) if wm_z else float("nan")
    fpr = float(np.mean([z >= thr for z in plain_z])) if plain_z else float("nan")
    return {
        "threshold": thr,
        "wm_z": wm_z,
        "plain_z": plain_z,
        "tpr": tpr,
        "fpr": fpr,
        "wm_mean": float(np.mean(wm_z)) if wm_z else float("nan"),
        "plain_mean": float(np.mean(plain_z)) if plain_z else float("nan"),
    }


# --------------------------------------------------------------------------
# Tamper-evident evidence report
# --------------------------------------------------------------------------
def _digest(body: dict[str, Any]) -> str:
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_report(engine, text: str, result: dict[str, Any], label: str = "") -> dict[str, Any]:
    cfg = engine.watermark_config
    body = {
        "report_version": REPORT_VERSION,
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "label": label,
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "text_characters": len(text),
        "model": getattr(engine.model.config, "_name_or_path", "unknown"),
        "watermark_setup": {
            "scheme": str(cfg.seeding_scheme),
            "greenlist_ratio": float(cfg.greenlist_ratio),
            "bias": float(cfg.bias),
            # The secret key itself is never exported, only a short fingerprint.
            "key_fingerprint": hashlib.sha256(str(cfg.hashing_key).encode()).hexdigest()[:12],
        },
        "result": {
            "detected": result["detected"],
            "z_score": result["z_score"],
            "p_value": result["p_value"],
            "tokens_scored": result["tokens_scored"],
            "green_tokens": result["green_tokens"],
            "green_fraction": result["green_fraction"],
        },
        "note": "A result applies to this watermark configuration only; "
                "it does not identify who wrote the text.",
    }
    return {**body, "report_sha256": _digest(body)}


def verify_report(report: dict[str, Any], text: str | None = None) -> dict[str, bool | None]:
    body = {k: v for k, v in report.items() if k != "report_sha256"}
    report_ok = _digest(body) == report.get("report_sha256")
    text_ok = None
    if text is not None:
        text_ok = hashlib.sha256(text.encode("utf-8")).hexdigest() == report.get("text_sha256")
    return {"report_intact": report_ok, "text_matches": text_ok}
