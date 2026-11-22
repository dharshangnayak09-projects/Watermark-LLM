# WatermarkCheck

A Streamlit app that generates text with a statistical watermark (GPT-2, green-list method via Hugging Face Transformers), detects it, shows exactly which tokens carry the signal, and provides forensic tools to stress-test it.

## How the watermark works
At each generation step the vocabulary is split pseudo-randomly into a "green" list (25%) and a "red" list, seeded by the previous token and a secret key. Green tokens get a logit bias of +2.0. The detector recounts green tokens and computes a z-score; a high z-score means the text is very unlikely to be unwatermarked.

## Features
**Layout**: a dark-glass interface (frosted panels, neon accents) with a sidebar menu of separate pages: Home, Generate, Detect, Attack lab, Forensics lab and Learn. Home shows live session stats and shortcuts.

**Generate**: matched watermarked/ordinary pair, auto-scored, with presets, one-tap example openings, download, and a green-token heatmap.
**Detect**: verdict card with plain-language evidence level and z-score gauge; paste text or upload `.txt`/`.md`/`.pdf`/`.docx`; live length guidance; section-by-section breakdown that finds which parts of a long document are watermarked; token heatmap; downloadable print-ready HTML report; batch check (`---`-separated or CSV) with CSV export; session history.
**Your own secret key**: sidebar → Secret key. Use a number or any phrase; text is only detected with the key it was made with.
**Attack lab**: six edits (deletion, truncation, insertion, synonym replacement, reordering, lowercase/no punctuation) with a word-level diff, before/after verdicts, "signal kept" %, and a one-click run of every edit.
**Forensics lab**: mixed-authorship localisation, robustness sweep, evaluation lab (TPR/FPR/ROC/AUC), quality-vs-strength trade-off, wrong-key and false-positive tests, signed evidence reports with an attacker demo.
**Learn**: plain-English explanation, glossary, FAQ, responsible-use guidance, limitations.

## Project layout
| File | Purpose |
|---|---|
| `app.py` | Pages and sidebar navigation |
| `theme.py` | Dark-glass CSS and HTML components (hero, stat cards, verdict ring) |
| `features.py` | UI logic: evidence levels, batch, attack-all, diff (no Streamlit import) |
| `forensics_ui.py` / `extras.py` | Forensics lab UI and analysis |
| `watermark_engine.py` / `paraphrase.py` | Model, generation, detection, edits |
| `.streamlit/config.toml` | Dark neon theme |

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
Optional: `WATERMARK_KEY=123456` (env var) sets your own secret key.

## Limitations
- Detection applies to this watermark configuration only; it does not identify an author.
- Heavy paraphrasing can remove the signal; short texts give weak evidence.
- Token colouring uses a private Transformers method (`_get_greenlist_ids`), so pin the Transformers version if you ship this.

## Team
Dharshan G Nayak · Bisista Shrestha · Ayush KC · B Shivani