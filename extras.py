"""Forensic extras for WatermarkCheck.

Adds token-level explanation, mixed-authorship localisation, robustness
sweeps, an evaluation harness (with ROC/AUC), a quality-vs-strength trade-off,
wrong-key and false-positive tests, and HMAC-signed evidence reports.
Works on top of watermark_engine.WatermarkEngine without changing it.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import html
import json
import math
import random
from typing import Any, Callable

import numpy as np
import torch

REPORT_VERSION = 2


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
        "cum_z": [],
        "window": 0,
        "window_ends": [],
        "window_z": [],
        "spans": [],
    }
    if n:
        counts = np.arange(1, n + 1)
        out["cum_z"] = (
            (np.cumsum(flags) - gamma * counts)
            / np.sqrt(counts * gamma * (1 - gamma))
        ).tolist()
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
SWEEP_ATTACKS = [
    "Random word deletion",
    "Truncate from the end",
    "Insert extra words",
    "Synonym replacement",
]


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
        "roc": roc_curve(wm_z, plain_z),
        "wm_z": wm_z,
        "plain_z": plain_z,
        "tpr": tpr,
        "fpr": fpr,
        "wm_mean": float(np.mean(wm_z)) if wm_z else float("nan"),
        "plain_mean": float(np.mean(plain_z)) if plain_z else float("nan"),
    }


# --------------------------------------------------------------------------
# ROC curve
# --------------------------------------------------------------------------
def roc_curve(pos: list[float], neg: list[float]) -> dict[str, Any]:
    """ROC points and AUC for 'z-score >= t' as the decision rule."""
    p = np.asarray([v for v in pos if not math.isnan(v)], dtype=float)
    q = np.asarray([v for v in neg if not math.isnan(v)], dtype=float)
    if len(p) == 0 or len(q) == 0:
        return {"fpr": [], "tpr": [], "auc": float("nan")}
    thresholds = np.concatenate([[np.inf], np.unique(np.concatenate([p, q]))[::-1]])
    tpr = [float((p >= t).mean()) for t in thresholds]
    fpr = [float((q >= t).mean()) for t in thresholds]
    # AUC = P(random watermarked z > random ordinary z), ties count half.
    auc = float(((p[:, None] > q[None, :]).mean()) + 0.5 * (p[:, None] == q[None, :]).mean())
    return {"fpr": fpr, "tpr": tpr, "auc": auc}


# --------------------------------------------------------------------------
# Quality vs detectability trade-off
# --------------------------------------------------------------------------
def tradeoff(
    engine,
    prompts: list[str],
    deltas: list[float],
    samples_per_prompt: int,
    max_tokens: int,
    temperature: float,
    progress: Callable[[float], None] | None = None,
) -> list[dict[str, Any]]:
    """Vary the watermark strength (delta) and measure z-score and perplexity."""
    settings: list[tuple[str, float | None]] = [("Ordinary", None)]
    settings += [(f"delta={d:g}", float(d)) for d in deltas]
    total = len(settings) * len(prompts) * samples_per_prompt
    thr = float(getattr(engine.detector, "z_threshold", 3.0))
    rows, done = [], 0

    for label, delta in settings:
        zs: list[float] = []
        ppls: list[float] = []
        for prompt in prompts:
            for _ in range(samples_per_prompt):
                text = engine.generate(
                    prompt, max_tokens, temperature,
                    watermarked=delta is not None, bias=delta,
                )
                zs.append(engine.detect(prompt + " " + text)["z_score"])
                ppl = engine.perplexity(prompt, text)
                ppls.append(ppl if math.isfinite(ppl) else float("nan"))
                done += 1
                if progress:
                    progress(done / total)
        rows.append(
            {
                "Setting": label,
                "Mean z-score": float(np.nanmean(zs)),
                "Detected": float(np.mean([z >= thr for z in zs])),
                "Mean perplexity": float(np.nanmean(ppls)) if not np.all(np.isnan(ppls)) else float("nan"),
                "Samples": len(zs),
            }
        )
    return rows


# --------------------------------------------------------------------------
# Wrong-key test
# --------------------------------------------------------------------------
def key_test(engine, text: str, n_wrong: int = 8, seed: int = 2024) -> list[dict[str, Any]]:
    """Score the same text with the real key and several random wrong keys."""
    real_key = int(engine.watermark_config.hashing_key)
    rng = random.Random(seed)
    wrong: list[int] = []
    while len(wrong) < n_wrong:
        k = rng.randrange(10**6, 10**9)
        if k != real_key and k not in wrong:
            wrong.append(k)

    rows = []
    r = engine.detect(text)
    rows.append({"Key": "Correct key", "z_score": r["z_score"],
                 "green_fraction": r["green_fraction"], "detected": r["detected"]})
    for i, k in enumerate(wrong, 1):
        r = engine.detect(text, key=k)
        rows.append({"Key": f"Wrong key {i}", "z_score": r["z_score"],
                     "green_fraction": r["green_fraction"], "detected": r["detected"]})
    return rows


# --------------------------------------------------------------------------
# False-positive stress test on human-style text
# --------------------------------------------------------------------------
HUMAN_STRESS = {
    "Very short sentence": "The meeting is at five tomorrow.",
    "Repetitive text": " ".join(["The sea is blue and the sky is blue."] * 8),
    "Simple English": (
        "I like my school. My teacher is kind. We read a book every day. "
        "After class I play with my friends. We run and we laugh. "
        "Then I go home and eat dinner with my family."
    ),
    "Formal / technical": (
        "A relational database stores data in tables made of rows and columns. "
        "Each table has a primary key that uniquely identifies a row, and "
        "foreign keys link rows in different tables. Queries are written in "
        "SQL and the optimiser chooses an execution plan based on indexes "
        "and table statistics."
    ),
    "Source code": (
        "def total(items):\n    result = 0\n    for item in items:\n"
        "        result += item.price * item.quantity\n    return result\n\n"
        "def average(items):\n    return total(items) / len(items)"
    ),
    "Numbered list": (
        "1. Wash the rice twice. 2. Add two cups of water. 3. Boil for ten "
        "minutes. 4. Turn off the heat. 5. Let it rest for five minutes. "
        "6. Fluff with a fork and serve."
    ),
}


def fairness_test(engine, texts: dict[str, str]) -> list[dict[str, Any]]:
    rows = []
    for name, text in texts.items():
        try:
            r = engine.detect(text)
            rows.append({"Text type": name, "Tokens scored": r["tokens_scored"],
                         "z_score": r["z_score"], "Flagged as watermarked": r["detected"],
                         "Note": ""})
        except Exception as exc:
            rows.append({"Text type": name, "Tokens scored": 0, "z_score": float("nan"),
                         "Flagged as watermarked": False, "Note": f"could not score: {exc}"})
    return rows


# --------------------------------------------------------------------------
# Evidence report: SHA-256 integrity hash + optional HMAC signature
# --------------------------------------------------------------------------
def _canonical(body: dict[str, Any]) -> str:
    return json.dumps(body, sort_keys=True, separators=(",", ":"))


def _digest(body: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def _sign(body: dict[str, Any], signing_key: str) -> str:
    return hmac.new(
        signing_key.encode("utf-8"), _canonical(body).encode("utf-8"), hashlib.sha256
    ).hexdigest()


def build_report(
    engine,
    text: str,
    result: dict[str, Any],
    label: str = "",
    signing_key: str | None = None,
) -> dict[str, Any]:
    """Build a report. With `signing_key` it also carries an HMAC-SHA256 signature.

    The plain SHA-256 only detects accidental changes (anyone can edit the
    report and recompute it). The HMAC needs the secret, so it cannot be
    recomputed by someone who does not hold the key.
    """
    cfg = engine.watermark_config
    body = {
        "report_version": REPORT_VERSION,
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "label": label,
        "signed": bool(signing_key),
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "text_characters": len(text),
        "model": getattr(engine.model.config, "_name_or_path", "unknown"),
        "watermark_setup": {
            "scheme": str(cfg.seeding_scheme),
            "greenlist_ratio": float(cfg.greenlist_ratio),
            "bias": float(cfg.bias),
            # The watermark key is never exported, not even as a hash: a
            # short numeric key could be recovered from its fingerprint.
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
    report = {**body, "report_sha256": _digest(body)}
    if signing_key:
        report["signature_hmac_sha256"] = _sign(body, signing_key)
    return report


def verify_report(
    report: dict[str, Any],
    text: str | None = None,
    signing_key: str | None = None,
) -> dict[str, Any]:
    """Check hash, signature and (optionally) the text.

    signature is one of: 'valid', 'invalid', 'missing' (report says it is
    signed but has no signature), 'not_signed', 'key_not_given'.
    """
    body = {
        k: v for k, v in report.items()
        if k not in ("report_sha256", "signature_hmac_sha256")
    }
    report_ok = hmac.compare_digest(_digest(body), str(report.get("report_sha256", "")))

    sig = report.get("signature_hmac_sha256")
    if body.get("signed") and not sig:
        signature = "missing"
    elif not body.get("signed") and not sig:
        signature = "not_signed"
    elif not signing_key:
        signature = "key_not_given"
    else:
        signature = "valid" if hmac.compare_digest(_sign(body, signing_key), str(sig)) else "invalid"

    text_ok = None
    if text is not None:
        text_ok = hashlib.sha256(text.encode("utf-8")).hexdigest() == report.get("text_sha256")
    return {"report_intact": report_ok, "signature": signature, "text_matches": text_ok}


def forge_report(report: dict[str, Any]) -> dict[str, Any]:
    """Demo attacker: rewrite the verdict, then recompute the SHA-256.

    The original signature is kept (the attacker does not know the key).
    """
    forged = json.loads(json.dumps(report))
    forged["result"]["detected"] = not forged["result"]["detected"]
    forged["result"]["z_score"] = 0.0 if forged["result"]["detected"] is False else 9.99
    body = {k: v for k, v in forged.items() if k not in ("report_sha256", "signature_hmac_sha256")}
    forged["report_sha256"] = _digest(body)
    return forged
