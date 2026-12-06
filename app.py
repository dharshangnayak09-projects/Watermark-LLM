from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st

import extras
import features
import forensics_ui
import theme
from watermark_engine import WatermarkEngine

st.set_page_config(
    page_title="WatermarkCheck",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="collapsed",
)
theme.inject()
# Button colours (kept here too so they always win, whichever theme.py version is running)
st.markdown("""<style>
/* ---------- buttons (kept here so they always win, whichever theme.py is running) ---------- */
button[data-testid^="stBaseButton-primary"], .stButton button[kind="primary"] {
  background:#cfe9d6 !important; color:#1b2433 !important; border:1.5px solid #1b2433 !important; box-shadow:none !important; }
button[data-testid^="stBaseButton-primary"]:hover, button[data-testid^="stBaseButton-primary"]:focus,
button[data-testid^="stBaseButton-primary"]:active, .stButton button[kind="primary"]:hover {
  background:#b7dcc3 !important; color:#1b2433 !important; border-color:#1b2433 !important; }
button[data-testid^="stBaseButton-primary"] *, .stButton button[kind="primary"] * { color:#1b2433 !important; }
button[data-testid^="stBaseButton-secondary"], .stButton button[kind="secondary"] {
  background:#ffffff !important; color:#1b2433 !important; border:1.5px solid #1b2433 !important; }
button[data-testid^="stBaseButton-secondary"]:hover, button[data-testid^="stBaseButton-secondary"]:focus,
button[data-testid^="stBaseButton-secondary"]:active, .stButton button[kind="secondary"]:hover {
  background:#dfe9e2 !important; color:#1b2433 !important; border-color:#1b2433 !important; }
button[data-testid^="stBaseButton-secondary"] *, .stButton button[kind="secondary"] * { color:#1b2433 !important; }
button[data-testid^="stBaseButton"]:disabled { background:#eef0f1 !important; border-color:#d9dde1 !important; opacity:.6; }
button[data-testid^="stBaseButton"]:disabled * { color:#5b6678 !important; }

/* ---------- no sidebar: remove it and the space it used to reserve ---------- */
section[data-testid="stSidebar"], [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapseButton"] {
  display:none !important; width:0 !important; min-width:0 !important; }
[data-testid="stMain"], section.main { margin-left:0 !important; padding-left:0 !important; width:100% !important; }

/* ---------- one centred column; the top bar lines up with it ---------- */
.block-container { max-width:1150px !important; margin-left:auto !important; margin-right:auto !important;
  padding-left:2rem !important; padding-right:2rem !important; }
header[data-testid="stHeader"] { background:#eef0f1 !important;
  padding-left:max(1rem, calc((100vw - 1150px) / 2 + 1rem)) !important; padding-right:1rem !important; }
header[data-testid="stHeader"] > div:first-child { margin-left:0 !important; padding-left:0 !important; gap:.5rem !important; }
/* one full-width line under the logo and the menu, like the website */
.stApp::before { content:""; position:fixed; top:3.75rem; left:0; right:0; height:1px; background:#d9dde1; z-index:1000004; pointer-events:none; }

/* ---------- top-right chips: Key and Status ---------- */
div.st-key-topbar_key, div.st-key-topbar_status { position:fixed !important; top:.55rem; z-index:1000002; width:auto !important; }
div.st-key-topbar_key { right:8rem; }
div.st-key-topbar_status { right:16.5rem; }
div.st-key-topbar_key button, div.st-key-topbar_status button[data-testid="stPopoverButton"] {
  min-height:2.2rem; padding:.2rem .85rem; font-size:.85rem; font-weight:400;
  background:#f6f7f8 !important; border:1px solid #d9dde1 !important; border-radius:6px; box-shadow:none !important; }
div.st-key-topbar_key button { min-width:7.5rem; }
div.st-key-topbar_key button:hover, div.st-key-topbar_status button:hover { background:#e6e9eb !important; border-color:#1b2433 !important; }
div.st-key-topbar_key button *, div.st-key-topbar_status button[data-testid="stPopoverButton"] * { color:#1b2433 !important; }

/* ---------- status card (inside the Status chip) ---------- */
.wc-st { background:#fff; border:1px solid #d9dde1; border-radius:8px; padding:.65rem .85rem; }
.wc-st .top { display:flex; align-items:center; gap:.45rem; font-size:.9rem; color:#1b2433; }
.wc-st .dot { width:.5rem; height:.5rem; border-radius:50%; background:#2f8f7b; box-shadow:0 0 0 3px #cfe9d6; }
.wc-st .dev { margin-left:auto; font-size:.68rem; font-weight:600; letter-spacing:.08em; color:#5b6678; background:#eef0f1; border-radius:4px; padding:.1rem .4rem; }
.wc-st .meta { margin:.3rem 0 .55rem 0; font-size:.76rem; color:#5b6678; }
.wc-st .counts { display:flex; align-items:center; border-top:1px solid #e6e9eb; padding-top:.5rem; }
.wc-st .counts > div { flex:1; display:flex; align-items:baseline; gap:.4rem; justify-content:center; }
.wc-st .counts b { font-size:1.15rem; font-weight:600; color:#1b2433; }
.wc-st .counts span { font-size:.72rem; letter-spacing:.06em; text-transform:uppercase; color:#5b6678; }
.wc-st .counts i { width:1px; height:1.2rem; background:#e6e9eb; }
.st-key-reset_session button { min-height:2.1rem; font-size:.85rem; margin-top:.2rem; }
.st-key-glass_gen_settings { margin-bottom:.8rem; }

/* ---------- phones and narrow windows ---------- */
@media (max-width: 800px) {
  .block-container { padding-left:1rem !important; padding-right:1rem !important; padding-top:4.5rem !important; }
  header[data-testid="stHeader"] { padding-left:.75rem !important; padding-right:.5rem !important; }
  /* the chips can't sit next to the menu on a small screen: put them in the page flow instead */
  div.st-key-topbar_key, div.st-key-topbar_status { position:static !important; right:auto !important; top:auto !important;
    display:inline-block; margin:0 .5rem .6rem 0; }
  /* the inline 4-column grids become 2 columns (1 on very small phones) */
  .wc-grid { grid-template-columns:1fr 1fr !important; }
  .wc-hero .wc-title { font-size:2.3rem !important; }
  .wc-title { font-size:1.9rem !important; max-width:none !important; }
  .wc-lead { font-size:1rem !important; }
  .wc-stats { grid-template-columns:1fr 1fr; }
  .stTabs [data-baseweb="tab-list"] { overflow-x:auto; }
}
@media (max-width: 480px) {
  .wc-grid { grid-template-columns:1fr !important; }
}
</style>""", unsafe_allow_html=True)

PRESETS = {"Quick": (40, 0.7), "Balanced": (60, 0.8), "Detailed": (100, 0.9), "Custom": None}
PRESET_NOTES = ["40 tokens · short and focused", "60 tokens · the default", "100 tokens · longer, more varied",
                "Choose length and variation"]
ASSETS = Path(__file__).parent / "assets"
st.session_state.setdefault("history", [])
st.session_state.setdefault("prompt_input", next(iter(features.EXAMPLES.values())))


for _k in ("prompt_input", "detect_input", "batch_raw", "edit_percent", "gen_preset", "gen_tokens", "gen_temp",
           f"robust_input_{st.session_state.get('generation_id', 0)}"):
    if _k in st.session_state:  # widgets on other steps would otherwise lose their value
        st.session_state[_k] = st.session_state[_k]


@st.cache_resource(show_spinner="Loading GPT-2 and detector… (first run downloads ~500 MB)")
def load_engine() -> WatermarkEngine:
    return WatermarkEngine.load()


@st.cache_resource(show_spinner=False)
def engine_for_key(key: int) -> WatermarkEngine:
    return load_engine().with_key(key)


def _set(key: str, value: str) -> None:
    st.session_state[key] = value


def _reset_session() -> None:
    st.session_state.clear()


def _clear_history() -> None:
    st.session_state["history"] = []


def log(source: str, text: str, result: dict) -> None:
    hist = st.session_state["history"]
    hist.append({
        "Time": dt.datetime.now().strftime("%H:%M:%S"),
        "Source": source,
        "Words": len(text.split()),
        "Tokens scored": result["tokens_scored"],
        "Z-score": round(result["z_score"], 2),
        "Verdict": "Watermark detected" if result["detected"] else "Not detected",
        "Preview": " ".join(text.split())[:60],
    })
    del hist[:-200]


def heatmap(text: str) -> None:
    pieces, mask = extras.token_green_mask(engine, text)
    theme.legend()
    st.markdown(extras.heatmap_html(pieces, mask), unsafe_allow_html=True)


# ------------------------------------------------------------------ sidebar
def _asset(name: str) -> str | None:
    """Find a brand file in assets/ or next to app.py."""
    for folder in (ASSETS, Path(__file__).parent):
        if (folder / name).is_file():
            return str(folder / name)
    return None


_logo, _icon = _asset("logo.svg"), _asset("icon.svg")
if _logo:
    try:  # brand at the very top of the sidebar (icon only when the sidebar is collapsed)
        st.logo(_logo, size="large", icon_image=_logo)  # full wordmark everywhere (no sidebar, so the small icon is not used)
    except Exception:  # older Streamlit: the app works without a logo
        pass

# (no sidebar: generation presets are on the Generate page, status and reset are in the top-right chip)
# top bar: the secret key chip sits at the top right (positioned by the CSS above)
with st.container(key="topbar_key"):
    with st.popover("Key: " + ("custom" if st.session_state.get("wm_key_raw") else "demo")):
        key_raw = st.text_input("Your own watermark key", type="password", key="wm_key_raw",
                                help="A number or any phrase. Text is only detected with the key it was generated with.")
        st.caption("Leave empty to use the demo key. Change it before generating: older samples will no longer match.")
user_key = features.key_from_text(key_raw)

try:
    engine = engine_for_key(user_key) if user_key else load_engine()
except Exception as exc:
    st.error("The model did not load. Check your installation and internet connection, then restart.")
    st.exception(exc)
    st.stop()

THR = float(getattr(engine.detector, "z_threshold", 3.0))
GAMMA = float(engine.watermark_config.greenlist_ratio)

# -------------------------------------------------------------------- steps

# ----------------------------------------------------------------- generate
def page_generate() -> None:
    theme.page_header("✨", "Generate a matched pair", "The same opening written twice: once with the watermark, once without. Both are scored automatically.", "")
    with st.container(border=True, key="glass_gen_settings"):
        preset = st.radio(
            "Preset", list(PRESETS), index=1, horizontal=True, key="gen_preset",
            help="Controls how long and how varied the generated text is. It does not affect detection.",
        )
        if preset == "Custom":
            c1, c2 = st.columns(2)
            max_tokens = c1.slider("Length (tokens)", 30, 100, 60, 10, key="gen_tokens")
            temperature = c2.slider("Variation", 0.2, 1.2, 0.8, 0.1, key="gen_temp",
                                    help="Higher = more creative and less predictable.")
        else:
            max_tokens, temperature = PRESETS[preset]
            st.caption(PRESET_NOTES[list(PRESETS).index(preset)])
    st.text_area(
        "Start of the text", key="prompt_input", height=90,
        help="A sentence opening works better than an instruction, e.g. ‘Coral reefs are important because’.",
    )
    st.caption("Try an example opening:")
    cols = st.columns(len(features.EXAMPLES))
    for col, (name, text) in zip(cols, features.EXAMPLES.items()):
        col.button(name, key=f"ex_{name}", on_click=_set, args=("prompt_input", text))

    if st.button("Generate watermarked and ordinary samples", type="primary"):
        opening = st.session_state["prompt_input"].strip()
        if not opening:
            st.warning("Type an opening first, or tap one of the examples above.")
        else:
            try:
                with st.spinner("Generating both samples…"):
                    wm = engine.generate(opening, max_tokens, temperature, watermarked=True)
                    plain = engine.generate(opening, max_tokens, temperature, watermarked=False)
                    res_wm = engine.detect(opening + " " + wm)
                    res_plain = engine.detect(opening + " " + plain)
                log("Generated: watermarked", opening + " " + wm, res_wm)
                log("Generated: ordinary", opening + " " + plain, res_plain)
                st.session_state.update(
                    wm_text=wm, plain_text=plain, prompt=opening,
                    gen_results={"wm": res_wm, "plain": res_plain},
                    generation_id=st.session_state.get("generation_id", 0) + 1,
                )
            except Exception as exc:
                st.error(f"Generation failed: {exc}")

    if "wm_text" in st.session_state:
        gid = st.session_state.get("generation_id", 0)
        res = st.session_state["gen_results"]
        left, right = st.columns(2)
        panels = (
            (left, "Watermarked sample", "wm_text", "wm"),
            (right, "Ordinary sample", "plain_text", "plain"),
        )
        for col, title, key, rkey in panels:
            with col:
                with st.container(border=True, key=f"glass_{rkey}"):
                    st.markdown(f"**{title}**")
                    st.text_area("Generated continuation", st.session_state[key], height=160,
                                 key=f"show_{rkey}_{gid}", label_visibility="collapsed")
                    theme.verdict(res[rkey], THR, compact=True)

        gap = res["wm"]["z_score"] - res["plain"]["z_score"]
        st.info(
            f"The watermarked sample scores **z = {res['wm']['z_score']:.2f}** against "
            f"**{res['plain']['z_score']:.2f}** for the ordinary one, a gap of **{gap:.2f}**. "
            "Run it a few times: single samples vary, and short ones are weaker evidence."
        )
        d1, d2 = st.columns([1, 3])
        d1.download_button(
            "Download both samples",
            data=(f"OPENING:\n{st.session_state['prompt']}\n\nWATERMARKED:\n{st.session_state['wm_text']}"
                  f"\n\nORDINARY:\n{st.session_state['plain_text']}\n"),
            file_name="watermarkcheck_samples.txt", mime="text/plain",
        )
        with st.expander("See why: which words are green?"):
            try:
                heatmap(st.session_state["prompt"] + " " + st.session_state["wm_text"])
            except Exception as exc:
                st.warning(f"Could not draw the heatmap: {exc}")

# ------------------------------------------------------------------- detect
def page_detect() -> None:
    theme.page_header("🔎", "Detect a watermark", "Paste, upload or batch-check text and see the evidence behind the verdict.", "")
    sub_one, sub_batch, sub_hist = st.tabs(["Single text", "Batch check", "History"])

    with sub_one:
        st.markdown("### Check a text for the watermark")
        mode = st.radio("Input", ["Paste text", "Upload a file"], horizontal=True,
                        label_visibility="collapsed")
        detect_text = ""
        if mode == "Paste text":
            st.text_area("Text to check", height=200, key="detect_input",
                         placeholder="Paste text here… (40+ words gives a meaningful result)")
            detect_text = st.session_state.get("detect_input", "")
            q1, q2, _ = st.columns([1.3, 1.3, 3])
            have_wm = "wm_text" in st.session_state
            q1.button("Use my watermarked sample", disabled=not have_wm, on_click=_set,
                      args=("detect_input", (st.session_state.get("prompt", "") + " "
                                             + st.session_state.get("wm_text", "")).strip()))
            q2.button("Use a human example", on_click=_set, args=("detect_input", features.HUMAN_EXAMPLE))
        else:
            up = st.file_uploader("Upload a .txt, .md, .pdf or .docx file",
                                  type=["txt", "md", "pdf", "docx"], key="detect_file")
            if up is not None:
                try:
                    detect_text = features.extract_text(up.name, up.getvalue())
                except Exception as exc:
                    st.error(f"Could not read {up.name}: {exc}")

        if detect_text.strip():
            st.caption(features.length_hint(len(detect_text.split()))[1])

        if st.button("Analyse text", type="primary", key="run_detection"):
            if not detect_text.strip():
                st.warning("Add some text first.")
            else:
                try:
                    with st.spinner("Scoring…"):
                        r = engine.detect(detect_text)
                        secs = features.scan_sections(engine, detect_text, THR) if len(detect_text.split()) >= 80 else []
                        try:
                            pieces, mask = extras.token_green_mask(engine, detect_text)
                        except Exception:
                            pieces, mask = None, None
                        report = features.report_html(
                            text=detect_text, result=r, threshold=THR, gamma=GAMMA, sections=secs,
                            pieces=pieces, mask=mask, custom_key=bool(user_key),
                            bias=float(engine.watermark_config.bias))
                    log("Single check", detect_text, r)
                    st.session_state["detect_out"] = {"text": detect_text, "result": r,
                                                      "sections": secs, "report": report}
                except Exception as exc:
                    st.error(f"Could not check this text: {exc}")

        out = st.session_state.get("detect_out")
        if out:
            theme.verdict(out["result"], THR, title="Result", gamma=GAMMA)
            if out["sections"]:
                summ = features.section_summary(out["sections"])
                with st.expander("Section-by-section breakdown (find the watermarked parts)", expanded=True):
                    s1, s2, s3 = st.columns(3)
                    s1.metric("Sections", summ["sections"])
                    s2.metric("Flagged", summ["flagged"])
                    s3.metric("Share of words flagged", f"{summ['pct_words']:.0%}")
                    theme.sections(out["sections"])
            with st.expander("Token heatmap: the evidence behind the verdict"):
                try:
                    heatmap(out["text"])
                except Exception as exc:
                    st.warning(f"Could not draw the heatmap: {exc}")
            st.download_button("Download readable report (HTML)", out["report"],
                               "watermarkcheck_report.html", "text/html",
                               help="Open it in a browser, then Print → Save as PDF to share.")
            st.caption(
                "Use this as one piece of evidence, never as proof against a person. It applies to this "
                "watermark setup only and does not identify who wrote the text."
            )

    with sub_batch:
        st.markdown("### Check many texts at once")
        st.caption("Separate texts with a line containing only `---`, or upload a CSV with a `text` column (max 100).")
        raw = st.text_area("Texts", height=180, key="batch_raw",
                           placeholder="First text…\n---\nSecond text…\n---\nThird text…")
        csv = st.file_uploader("Or upload a CSV", type="csv", key="batch_csv")
        if st.button("Check all", type="primary", key="run_batch"):
            texts = features.split_texts(raw)
            if csv is not None:
                try:
                    df_in = pd.read_csv(csv)
                    col = "text" if "text" in df_in.columns else df_in.columns[0]
                    texts += df_in[col].dropna().astype(str).tolist()
                except Exception as exc:
                    st.error(f"Could not read the CSV: {exc}")
            if not texts:
                st.warning("Add at least one text.")
            else:
                bar = st.progress(0.0, text="Scoring…")
                st.session_state["batch_rows"] = features.batch_detect(engine, texts, progress=bar.progress)
                bar.empty()
        rows = st.session_state.get("batch_rows")
        if rows:
            bdf = pd.DataFrame(rows)
            flagged = int((bdf["Verdict"] == "Watermark detected").sum())
            m1, m2, m3 = st.columns(3)
            m1.metric("Texts checked", len(bdf))
            m2.metric("Watermark detected", flagged)
            m3.metric("Not detected", len(bdf) - flagged)
            st.dataframe(bdf, hide_index=True)
            st.download_button("Download results (CSV)", bdf.to_csv(index=False),
                               "watermark_batch_results.csv", "text/csv")

    with sub_hist:
        st.markdown("### Session history")
        hist = st.session_state["history"]
        if not hist:
            st.info("Nothing yet. Every check you run in this session shows up here.")
        else:
            hdf = pd.DataFrame(hist[::-1])
            st.dataframe(hdf, hide_index=True)
            h1, h2, _ = st.columns([1, 1, 3])
            h1.download_button("Download CSV", hdf.to_csv(index=False), "watermark_history.csv", "text/csv")
            h2.button("Clear history", on_click=_clear_history)

# --------------------------------------------------------------- attack lab
def page_attack() -> None:
    theme.page_header("🧪", "Attack lab", "Edit a watermarked text and see how much of the signal survives.", "")
    gid = st.session_state.get("generation_id", 0)
    default_source = (st.session_state.get("prompt", "") + " " + st.session_state.get("wm_text", "")).strip()
    source_text = st.text_area("Source text", value=default_source, height=130, key=f"robust_input_{gid}",
                               placeholder="Generate a watermarked sample first, or paste text here.")
    e1, e2 = st.columns([2, 1])
    edit_type = e1.selectbox("Edit to try", features.EDIT_TYPES)
    edit_percent = 30
    if edit_type in features.NO_STRENGTH:
        e2.caption("This edit has no strength setting.")
    else:
        edit_percent = e2.slider(features.STRENGTH_LABEL.get(edit_type, "Text to remove (%)"),
                                 5, 80, 30, 5, key="edit_percent")

    b1, b2, _ = st.columns([1.2, 1.2, 3])
    if b1.button("Apply edit and compare", type="primary"):
        if len(source_text.split()) < 8:
            st.warning("Use at least 8 words.")
        else:
            try:
                edited = engine.edit_text(source_text, edit_type, edit_percent)
                st.session_state["attack"] = {
                    "source": source_text, "edited": edited, "edit": edit_type,
                    "base": engine.detect(source_text), "after": engine.detect(edited),
                }
                log(f"Attack: {edit_type}", edited, st.session_state["attack"]["after"])
            except Exception as exc:
                st.error(f"The edit test failed: {exc}")
    if b2.button("Try every edit at once"):
        if len(source_text.split()) < 8:
            st.warning("Use at least 8 words.")
        else:
            try:
                with st.spinner("Running all six edits at 30%…"):
                    st.session_state["attack_all"] = features.attack_all(engine, source_text, 30)
            except Exception as exc:
                st.error(f"The test failed: {exc}")

    atk = st.session_state.get("attack")
    if atk:
        st.markdown(f"**What changed · {atk['edit']}**")
        st.markdown(features.diff_html(atk["source"], atk["edited"]), unsafe_allow_html=True)
        st.caption("Struck-through red = removed or replaced · teal = added.")
        ca, cb = st.columns(2)
        with ca:
            theme.verdict(atk["base"], THR, title="Original", compact=True)
        with cb:
            theme.verdict(atk["after"], THR, title="After edit", compact=True)
        kept = features.signal_kept(atk["base"]["z_score"], atk["after"]["z_score"])
        if kept is not None:
            if atk["after"]["detected"]:
                st.success(f"The watermark survived this edit, keeping about {kept:.0%} of its original z-score.")
            else:
                st.warning(f"This edit pushed the signal below the threshold; about {kept:.0%} of the z-score remains.")

    all_rows = st.session_state.get("attack_all")
    if all_rows:
        st.markdown("**Every edit at 30% strength**")
        adf = pd.DataFrame(all_rows)
        st.dataframe(adf, hide_index=True)
        st.bar_chart(adf.set_index("Edit")["Z-score"])
        st.caption("Taller bars = stronger surviving watermark. For full 5–80% curves use Forensics lab → Robustness sweep.")

# ------------------------------------------------------------- forensics lab
def page_forensics() -> None:
    theme.page_header("🔬", "Forensics lab", "Locate the signal in mixed documents, measure error rates and export verifiable evidence.", "")
    forensics_ui.render(engine)

# ---------------------------------------------------------------- learn tab
def page_learn() -> None:
    theme.page_header("📖", "Learn", "How the watermark works, key terms and responsible use.", "")
    st.markdown("#### How the watermark works")
    theme.cards([
        ("Split the vocabulary", "Before each word, the previous token and a secret key pseudo-randomly mark 25% of "
                                 "all tokens as ‘green’."),
        ("Nudge the model", "Green tokens get a small boost (+2.0 logit bias), so the text reads naturally but "
                            "leans green."),
        ("Count green tokens", "The detector recomputes the green list for every token and counts how many "
                               "landed on it."),
        ("Test the surplus", "Ordinary text is ~25% green. A z-score measures how unlikely a bigger share is by chance."),
    ])
    with st.expander("Glossary"):
        st.markdown(
            "- **Green list**: the secret 25% of tokens favoured at each step.\n"
            "- **Z-score**: how many standard deviations the green count is above chance. Higher = stronger evidence.\n"
            "- **P-value**: the chance of seeing this many green tokens in unwatermarked text.\n"
            "- **Delta / bias**: how strongly green tokens are boosted. Bigger = easier to detect, less natural text.\n"
            "- **True / false positive**: flagging watermarked text correctly / flagging human text wrongly.\n"
            "- **Perplexity**: how surprised GPT-2 is by a text. Lower = more fluent."
        )
    with st.expander("Common questions"):
        st.markdown(
            "**Why is my short text ‘inconclusive’?** Evidence builds with length; under ~25 tokens there is too little to judge.\n\n"
            "**Can I detect ChatGPT or other AI text?** No. This only finds text made with *this* key and setup.\n\n"
            "**Why does paraphrasing hurt?** Replacing words changes the token pairs the green list depends on.\n\n"
            "**Can a human be falsely flagged?** Rarely, but repetitive or very short text can look unusually green. "
            "Test it in Forensics lab → Key & fairness tests."
        )
    with st.expander("Responsible use (please read)"):
        st.markdown(
            "- A detection is **evidence, not proof**. Never accuse someone based on this alone.\n"
            "- A *not detected* result does not mean a human wrote it: edited or paraphrased text can lose the signal.\n"
            "- Short, repetitive or code-like text can give misleading scores either way.\n"
            "- Only text made with **your** key can be detected. Keep the key secret and never share it in reports."
        )
    with st.expander("Limitations"):
        st.markdown(
            "- Heavy paraphrasing can remove the signal; short texts give weak evidence.\n"
            "- Detection proves a watermark setup, not authorship.\n"
            "- The heatmap uses a private Transformers method, so pin your Transformers version when you ship."
        )

def page_method() -> None:
    theme.page_header("📐", "Method", "How the watermark is written, how it is detected, and what it cannot tell you.", "")

    st.markdown("#### How the watermark works")
    st.markdown(
        "A language model writes one token at a time, choosing from about 50,000 possibilities at each step. "
        "Before every choice, the watermark splits that vocabulary into two groups using a secret key and the "
        "token that came just before. A quarter of the vocabulary goes on the green list, the rest on the red list."
    )
    st.markdown(
        "The model is then given a small push toward green tokens. It still writes what it wanted to say, because "
        "a sensible green option is usually available, but over a paragraph the share of green tokens climbs well "
        "above the 25% that chance would give."
    )

    st.markdown("#### Detecting it")
    st.markdown(
        "Detection needs only the key and the tokenizer, never the model. Retokenize the text, recompute each "
        "token’s green list from the token before it, and count. If n tokens were scored and g were green, the "
        "z-score is"
    )
    st.latex(r"z = \frac{g - \gamma n}{\sqrt{n\,\gamma\,(1-\gamma)}}")
    st.markdown(
        "where γ is the green fraction. Unwatermarked text scores near zero. A score of 3 or more happens by "
        "chance about once in 740 texts, so that is where this tool reports a watermark. Watermarked paragraphs "
        "of 80 tokens typically score between 5 and 10."
    )

    st.markdown("#### Settings in this build")
    st.markdown(
        "| Setting | Value |\n|---|---|\n"
        "| Model | GPT-2 (124M), running on your machine |\n"
        "| Green fraction γ | 0.25 |\n"
        "| Default strength | +2.0 added to green-token logits |\n"
        "| Context | One previous token (“left-hash” seeding) |\n"
        "| Detection threshold | z ≥ 3 |\n"
        "| Sampling | temperature 0.8, top-k 50, top-p 0.9, repetition penalty 1.15, no repeated 3-grams |"
    )

    st.markdown("#### What it cannot tell you")
    st.markdown(
        "- It detects this watermark, made with this key. It does not tell you whether text was written by AI "
        "in general, or by whom.\n"
        "- Short texts give weak evidence either way. Below about 25 words, treat any result as a hint.\n"
        "- Heavy paraphrasing, translation, or rewriting by another model can remove the signal. The stress test "
        "shows how much each kind of edit costs.\n"
        "- A watermark should never be the only evidence in a decision that affects a person."
    )

    st.markdown("#### Privacy")
    st.markdown(
        "Everything runs on your machine. Text you paste is scored locally and is not sent anywhere. The only "
        "network request is the one-time download of GPT-2 the first time the model loads."
    )

    st.markdown("#### Credits")
    st.markdown(
        "Built by Dharshan G Nayak, Bisista Shrestha, Ayush KC and B Shivani. The method follows Kirchenbauer "
        "et al., [A Watermark for Large Language Models](https://arxiv.org/abs/2301.10226) (ICML 2023). Source on "
        "[GitHub](https://github.com/dharshangnayak09-projects/Watermark-LLM)."
    )


def page_home() -> None:
    theme.hero(
        "Mini project",
        "WatermarkCheck",
        "Generate text with an invisible statistical watermark, detect it, see exactly "
        "which words carry it, and test how well it survives editing.",
        chips=["GPT-2", "Green-list watermark", "z-score detection", "Runs on your machine"],
    )
    hist = st.session_state["history"]
    theme.stat_cards([
        ("Checks run", len(hist), "this session"),
        ("Watermark flagged", sum(h["Verdict"] == "Watermark detected" for h in hist), "verdict: detected"),
        ("Sample pairs", st.session_state.get("generation_id", 0), "generated"),
        ("Last z-score", hist[-1]["Z-score"] if hist else "–", f"threshold z ≥ {THR:.1f}"),
    ])
    st.markdown("#### Where do you want to start?")
    items = [
        ("gen", "✨", "Generate", "Create a watermarked and an ordinary text side by side."),
        ("det", "🔎", "Detect", "Check any text, file or batch for the watermark."),
        ("atk", "🧪", "Attack lab", "Edit the text and see if the signal survives."),
        ("for", "🔬", "Forensics lab", "Heatmaps, error rates and signed evidence."),
    ]
    theme.cards([(name, text, icon) for _, icon, name, text in items], numbered=False, columns=len(items))
    for col, (key, _, name, _) in zip(st.columns(len(items)), items):
        col.page_link(PG[key], label=f"Open {name}")
    st.markdown("#### See the idea in 10 seconds")
    theme.token_demo()


PG = {
    "home": st.Page(page_home, title="Home", default=True),
    "gen": st.Page(page_generate, title="Generate", url_path="generate"),
    "det": st.Page(page_detect, title="Detect", url_path="detect"),
    "atk": st.Page(page_attack, title="Attack lab", url_path="attack-lab"),
    "for": st.Page(page_forensics, title="Forensics lab", url_path="forensics"),
    "learn": st.Page(page_learn, title="Learn", url_path="learn"),
    "method": st.Page(page_method, title="Method", url_path="method"),
}
_pages = [PG["home"], PG["gen"], PG["det"], PG["atk"], PG["for"], PG["learn"], PG["method"]]
nav = st.navigation(_pages, position="top")  # needs Streamlit >= 1.46 (see requirements.txt)
nav.run()

# status chip (top right): drawn after the page runs so the counters are always up to date
with st.container(key="topbar_status"):
    with st.popover("● Model ready"):
        hist = st.session_state["history"]
        flagged = sum(h["Verdict"] == "Watermark detected" for h in hist)
        st.markdown(
            f'''<div class="wc-st"><div class="top"><span class="dot"></span><b>Model ready</b>
            <span class="dev">{engine.device.upper()}</span></div>
            <div class="meta">z ≥ {THR:.1f} · green {GAMMA:.0%} · bias +{engine.watermark_config.bias:g}{" · custom key" if user_key else ""}</div>
            <div class="counts"><div><b>{len(hist)}</b><span>Checks</span></div><i></i><div><b>{flagged}</b><span>Flagged</span></div></div></div>'''.replace("\n", ""),
            unsafe_allow_html=True,
        )
        st.button("↺ Reset usage", key="reset_session", on_click=_reset_session, use_container_width=True,
                  help="Clears history, samples and results.")

st.divider()