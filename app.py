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
    initial_sidebar_state="expanded",
)
theme.inject()

PRESETS = {"Quick": (40, 0.7), "Balanced": (60, 0.8), "Detailed": (100, 0.9), "Custom": None}
PRESET_NOTES = ["40 tokens · short and focused", "60 tokens · the default", "100 tokens · longer, more varied",
                "Choose length and variation"]
ASSETS = Path(__file__).parent / "assets"
st.session_state.setdefault("history", [])
st.session_state.setdefault("prompt_input", next(iter(features.EXAMPLES.values())))


for _k in ("prompt_input", "detect_input", "batch_raw", "edit_percent",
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
        st.logo(_logo, size="large", icon_image=_icon or _logo)
    except Exception:  # older Streamlit: the app works without a logo
        pass

with st.sidebar:
    theme.sidebar_title("⚙️", "Generation")
    with st.container(border=True, key="glass_side_gen"):
        preset = st.radio(
            "Preset", list(PRESETS), index=1, captions=PRESET_NOTES, label_visibility="collapsed",
            help="Controls how long and how varied the generated text is. It does not affect detection.",
        )
        if preset == "Custom":
            max_tokens = st.slider("Length (tokens)", 30, 100, 60, 10)
            temperature = st.slider("Variation", 0.2, 1.2, 0.8, 0.1,
                                    help="Higher = more creative and less predictable.")
        else:
            max_tokens, temperature = PRESETS[preset]
    theme.sidebar_title("🔑", "Security")
    with st.expander("Secret key (optional)"):
        key_raw = st.text_input("Your own watermark key", type="password",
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
    theme.page_header("✨", "Generate a matched pair", "The same opening written twice: once with the watermark, once without. Both are scored automatically.", "WatermarkCheck · Workspace")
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
    theme.page_header("🔎", "Detect a watermark", "Paste, upload or batch-check text and see the evidence behind the verdict.", "WatermarkCheck · Workspace")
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
    theme.page_header("🧪", "Attack lab", "Edit a watermarked text and see how much of the signal survives.", "WatermarkCheck · Workspace")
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
    theme.page_header("🔬", "Forensics lab", "Locate the signal in mixed documents, measure error rates and export verifiable evidence.", "WatermarkCheck · Advanced")
    forensics_ui.render(engine)

# ---------------------------------------------------------------- learn tab
def page_learn() -> None:
    theme.page_header("📖", "Learn", "How the watermark works, key terms and responsible use.", "WatermarkCheck · Advanced")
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
    "home": st.Page(page_home, title="Home", icon="🏠", default=True),
    "gen": st.Page(page_generate, title="Generate", icon="✨", url_path="generate"),
    "det": st.Page(page_detect, title="Detect", icon="🔎", url_path="detect"),
    "atk": st.Page(page_attack, title="Attack lab", icon="🧪", url_path="attack-lab"),
    "for": st.Page(page_forensics, title="Forensics lab", icon="🔬", url_path="forensics"),
    "learn": st.Page(page_learn, title="Learn", icon="📖", url_path="learn"),
}
_pages = [PG["home"], PG["gen"], PG["det"], PG["atk"], PG["for"], PG["learn"]]
try:  # horizontal menu across the top (Streamlit >= 1.46)
    nav = st.navigation(_pages, position="top")
except TypeError:  # older Streamlit: fall back to the grouped sidebar menu
    nav = st.navigation({
        "Overview": [PG["home"]],
        "Workspace": [PG["gen"], PG["det"], PG["atk"]],
        "Advanced": [PG["for"], PG["learn"]],
    })
nav.run()

# drawn after the page runs so the counters are always up to date
with st.sidebar:
    theme.sidebar_title("🛰️", "Status")
    hist = st.session_state["history"]
    theme.status_panel(
        f"Model ready · {engine.device.upper()}" + (" · custom key" if user_key else ""),
        [f"z ≥ {THR:.1f}", f"green {GAMMA:.0%}", f"bias +{engine.watermark_config.bias:g}"],
        [("Checks", len(hist)), ("Flagged", sum(h["Verdict"] == "Watermark detected" for h in hist))],
    )
    st.button("↺ Reset session", key="reset_session", on_click=_reset_session,
              help="Clears history, samples and results.")

st.divider()
st.caption("Dharshan G Nayak · Bisista Shrestha · Ayush KC · B Shivani")