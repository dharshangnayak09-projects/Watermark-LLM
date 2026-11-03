# WatermarkCheck

A Streamlit app that generates text with a statistical watermark (GPT-2, green-list method via Hugging Face Transformers), detects it, and provides forensic tools to examine and stress-test the signal.

## How the watermark works
At each generation step the vocabulary is split pseudo-randomly into a "green" list (25%) and a "red" list, seeded by the previous token and a secret key. Green tokens get a logit bias of +2.0. The detector recounts green tokens and computes a z-score; a high z-score means the text is very unlikely to be unwatermarked.

## Features
**Core**
- Generate a watermarked and an ordinary sample side by side
- Detect a watermark in any pasted text (z-score, p-value, green fraction)
- Edit-attack demo (deletion, truncation, insertion, reordering, lowercase/no punctuation)

**Forensics lab (additions)**
1. **Token heatmap** – colours every token green/red so the evidence behind the verdict is visible.
2. **Mixed-authorship localisation** – rolling z-score finds which region of a document is watermarked (e.g. AI text pasted into human writing).
3. **Robustness sweep** – z-score curves for three edits at 5–80% strength.
4. **Evaluation lab** – measures true-positive and false-positive rates and z-score distributions on generated samples.
5. **Evidence report** – exports a JSON report with SHA-256 hashes of the text and the report; uploaded reports can be verified later.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Limitations
- Detection applies to this watermark configuration only; it does not identify an author.
- Heavy paraphrasing can remove the signal; short texts give weak evidence.
- Token colouring uses a private Transformers method (`_get_greenlist_ids`), so pin the Transformers version if you ship this.

## Team
Bisista Shrestha · Dharshan G Nayak · Ayush KC · B Shivani