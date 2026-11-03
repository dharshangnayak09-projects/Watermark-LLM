"""Streamlit UI for the WatermarkCheck forensics lab."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import streamlit as st

import extras

HUMAN_BEFORE = (
    "I walked along the shore last weekend and noticed how much plastic had "
    "washed up with the tide. My neighbour says it gets worse every year."
)
HUMAN_AFTER = (
    "Anyway, that is just my own opinion, and I would love to hear what "
    "other people in the class think about it."
)
DEFAULT_PROMPTS = (
    "Ocean pollution harms marine life because\n"
    "Coral reefs are important because\n"
    "Renewable energy is useful because"
)


def render(engine) -> None:
    st.divider()
    st.header("Forensics lab")
    st.caption(
        "Tools that go beyond a yes/no verdict: see which tokens carry the "
        "signal, find where in a document it sits, stress-test it, measure "
        "error rates and export verifiable evidence."
    )

    t_loc, t_sweep, t_eval, t_report = st.tabs(
        [
            "Token heatmap & localisation",
            "Robustness sweep",
            "Evaluation lab",
            "Evidence report",
        ]
    )

    # ---------------------------------------------------------------- 1
    with t_loc:
        st.subheader("Where is the watermark?")
        st.write(
            "Green tokens are the ones the watermark favours. A rolling "
            "z-score then shows which stretch of a document is watermarked, "
            "which is useful when AI text has been pasted into human writing."
        )

        if st.button("Load demo mixed document (human + watermarked + human)"):
            wm = st.session_state.get("wm_text")
            if not wm:
                st.warning("Generate a watermarked sample first in the 'Generate samples' tab.")
            else:
                prompt = st.session_state.get("prompt", "")
                st.session_state["loc_input"] = (
                    f"{HUMAN_BEFORE} {prompt} {wm} {HUMAN_AFTER}"
                ).strip()

        text = st.text_area("Text to inspect", height=200, key="loc_input")
        c1, c2 = st.columns(2)
        window = c1.slider("Window size (tokens)", 20, 80, 40, 5)
        thr = c2.slider("Flag windows with z ≥", 2.0, 6.0, 4.0, 0.5)

        if text.strip():
            try:
                a = extras.analyse(engine, text, window, thr)
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")
                a = None

            if a and a["scored"] >= 5:
                m1, m2, m3 = st.columns(3)
                m1.metric("Tokens scored", a["scored"])
                m2.metric("Green fraction", f"{a['green'] / a['scored']:.1%}")
                m3.metric("Overall z-score", f"{a['overall_z']:.2f}")

                st.markdown("**Token heatmap**")
                st.markdown(
                    extras.heatmap_html(a["pieces"], a["mask"]),
                    unsafe_allow_html=True,
                )
                st.caption(
                    "Teal = green token · grey = red token · dotted underline = not scored. "
                    "Unwatermarked text is expected to be about 25% green."
                )

                st.markdown("**Rolling z-score**")
                chart = pd.DataFrame(
                    {
                        "Window z-score": a["window_z"],
                        "Threshold": [thr] * len(a["window_z"]),
                    },
                    index=a["window_ends"],
                )
                chart.index.name = "Token position (end of window)"
                st.line_chart(chart)

                if a["spans"]:
                    st.success(f"{len(a['spans'])} watermarked region(s) found.")
                    for k, (s, e) in enumerate(a["spans"], 1):
                        st.write(f"**Region {k}** (tokens {s}–{e})")
                        st.code("".join(a["pieces"][s:e]).strip(), language=None)
                    st.caption(
                        "Region edges are approximate: a window that overlaps "
                        "human text on one side can extend the region slightly."
                    )
                else:
                    st.info("No region crosses the threshold.")
            elif a:
                st.info("Text is too short to analyse. Add more words.")

    # ---------------------------------------------------------------- 2
    with t_sweep:
        st.subheader("Robustness curves")
        st.write(
            "Applies three edits at 5–80% strength and plots the detection "
            "z-score of each. The curve shows how much editing it takes to "
            "erase the watermark."
        )
        default = (
            st.session_state.get("prompt", "") + " " + st.session_state.get("wm_text", "")
        ).strip()
        src = st.text_area(
            "Source text (use a watermarked sample)",
            value=default,
            height=140,
            key=f"sweep_src_{st.session_state.get('generation_id', 0)}",
        )
        if st.button("Run sweep", type="primary", key="run_sweep"):
            if len(src.split()) < 10:
                st.warning("Use at least 10 words.")
            else:
                with st.spinner("Attacking the text…"):
                    percents = list(range(5, 85, 5))
                    st.session_state["sweep_rows"] = extras.robustness_sweep(engine, src, percents)
                    st.session_state["sweep_thr"] = float(
                        getattr(engine.detector, "z_threshold", 3.0)
                    )

        rows = st.session_state.get("sweep_rows")
        if rows:
            df = pd.DataFrame(rows)
            wide = df.pivot(index="percent", columns="attack", values="z_score")
            wide["Detection threshold"] = st.session_state["sweep_thr"]
            wide.index.name = "Edit strength (%)"
            st.line_chart(wide)

            survive = (
                df[df["detected"]]
                .groupby("attack")["percent"]
                .max()
                .reindex(extras.SWEEP_ATTACKS)
            )
            st.markdown("**Highest edit strength still detected**")
            st.table(
                pd.DataFrame(
                    {
                        "Attack": survive.index,
                        "Still detected up to": [
                            f"{int(v)}%" if pd.notna(v) else "not detected at any level"
                            for v in survive.values
                        ],
                    }
                ).set_index("Attack")
            )

    # ---------------------------------------------------------------- 3
    with t_eval:
        st.subheader("Evaluation lab")
        st.write(
            "Generates many watermarked and ordinary samples, runs the "
            "detector on all of them and reports how often it is right."
        )
        prompts_text = st.text_area(
            "Prompts (one per line)", DEFAULT_PROMPTS, height=100, key="eval_prompts"
        )
        k = st.slider("Samples per prompt (each type)", 1, 5, 2)
        eval_tokens = st.slider("Tokens per sample", 30, 100, 60, 10, key="eval_tokens")

        if st.button("Run evaluation", type="primary", key="run_eval"):
            prompts = [p.strip() for p in prompts_text.splitlines() if p.strip()]
            if not prompts:
                st.warning("Add at least one prompt.")
            else:
                bar = st.progress(0.0, text="Generating and scoring…")
                try:
                    st.session_state["eval_result"] = extras.evaluate(
                        engine, prompts, k, eval_tokens, 0.8,
                        progress=lambda f: bar.progress(min(f, 1.0), text="Generating and scoring…"),
                    )
                except Exception as exc:
                    st.error(f"Evaluation failed: {exc}")
                bar.empty()

        ev = st.session_state.get("eval_result")
        if ev:
            c1, c2, c3 = st.columns(3)
            c1.metric("True-positive rate", f"{ev['tpr']:.0%}")
            c2.metric("False-positive rate", f"{ev['fpr']:.0%}")
            c3.metric("Threshold (z)", f"{ev['threshold']:.1f}")
            st.write(
                f"Mean z-score: watermarked **{ev['wm_mean']:.2f}**, "
                f"ordinary **{ev['plain_mean']:.2f}** "
                f"({len(ev['wm_z'])} samples each)."
            )

            allz = ev["wm_z"] + ev["plain_z"]
            bins = np.linspace(min(allz), max(allz) + 1e-6, 11)
            wm_h, _ = np.histogram(ev["wm_z"], bins=bins)
            pl_h, _ = np.histogram(ev["plain_z"], bins=bins)
            labels = [f"{bins[i]:.1f}" for i in range(len(bins) - 1)]
            st.bar_chart(
                pd.DataFrame({"Watermarked": wm_h, "Ordinary": pl_h}, index=labels)
            )
            st.caption(
                "Good separation means the two groups barely overlap. With so "
                "few samples these rates are only indicative; use more "
                "prompts for a firmer estimate."
            )

    # ---------------------------------------------------------------- 4
    with t_report:
        st.subheader("Evidence report")
        st.write(
            "Creates a JSON report containing the text's SHA-256 hash, the "
            "watermark settings (the secret key is not included), the "
            "detection result and a hash of the report itself. Any later "
            "change to the report or the text can be detected."
        )
        rep_text = st.text_area("Text to certify", height=150, key="report_text")
        if st.button("Analyse and build report", type="primary", key="build_report"):
            try:
                res = engine.detect(rep_text)
                st.session_state["report"] = extras.build_report(
                    engine, rep_text, res, "WatermarkCheck evidence report"
                )
            except Exception as exc:
                st.error(f"Could not build the report: {exc}")

        report = st.session_state.get("report")
        if report:
            st.json(report, expanded=False)
            st.download_button(
                "Download report (JSON)",
                data=json.dumps(report, indent=2),
                file_name="watermark_report.json",
                mime="application/json",
            )

        st.markdown("**Verify a report**")
        up = st.file_uploader("Upload a report", type="json", key="verify_upload")
        check_text = st.text_area(
            "Optional: text to compare against the report's hash", height=100, key="verify_text"
        )
        if up is not None:
            try:
                loaded = json.load(up)
                v = extras.verify_report(loaded, check_text if check_text.strip() else None)
                if v["report_intact"]:
                    st.success("Report is intact: its contents have not been changed.")
                else:
                    st.error("Report has been modified or is not valid.")
                if v["text_matches"] is True:
                    st.success("The text matches the certified text exactly.")
                elif v["text_matches"] is False:
                    st.error("The text is different from the certified text.")
            except Exception as exc:
                st.error(f"Could not read the report: {exc}")
