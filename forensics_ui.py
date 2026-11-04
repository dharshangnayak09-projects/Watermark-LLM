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

    t_loc, t_sweep, t_eval, t_trade, t_key, t_report = st.tabs(
        [
            "Token heatmap & localisation",
            "Robustness sweep",
            "Evaluation lab",
            "Quality vs strength",
            "Key & fairness tests",
            "Evidence report",
        ]
    )
    det_thr = float(getattr(engine.detector, "z_threshold", 3.0))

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

                if len(a["cum_z"]) >= 10:
                    st.markdown("**How much text is needed? (evidence builds with length)**")
                    cum = pd.DataFrame(
                        {
                            "Cumulative z-score": a["cum_z"][4:],
                            "Detection threshold": [det_thr] * len(a["cum_z"][4:]),
                        },
                        index=range(5, len(a["cum_z"]) + 1),
                    )
                    cum.index.name = "Tokens read from the start"
                    st.line_chart(cum)
                    st.caption(
                        "For a watermarked text the line climbs as more tokens are "
                        "read; the point where it crosses the threshold is roughly "
                        "the minimum length needed. Most meaningful on a text that "
                        "is watermarked from the start."
                    )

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
            "Applies four edits (including a synonym-replacement paraphrase) at 5–80% strength and plots the detection "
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
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("True-positive rate", f"{ev['tpr']:.0%}")
            c2.metric("False-positive rate", f"{ev['fpr']:.0%}")
            c3.metric("Threshold (z)", f"{ev['threshold']:.1f}")
            c4.metric("AUC", f"{ev['roc']['auc']:.3f}")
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

            roc = ev["roc"]
            if roc["fpr"]:
                st.markdown("**ROC curve**")
                roc_df = pd.DataFrame(
                    {"False-positive rate": roc["fpr"], "True-positive rate": roc["tpr"]}
                )
                st.line_chart(roc_df, x="False-positive rate", y="True-positive rate")
                st.caption(
                    "Each point is one possible z-threshold. A curve hugging the "
                    "top-left corner (AUC near 1.0) means watermarked and ordinary "
                    "text can be separated cleanly, whichever threshold you pick. "
                    "AUC = chance that a random watermarked sample scores higher "
                    "than a random ordinary one."
                )

    # ---------------------------------------------------------------- 4
    with t_trade:
        st.subheader("Quality vs detectability")
        st.write(
            "A stronger watermark (larger delta, the bias added to green "
            "tokens) is easier to detect but pushes the model away from its "
            "natural word choices, so the text gets less fluent. Perplexity "
            "(from GPT-2) measures that loss of fluency: lower is more natural."
        )
        tr_prompts = st.text_area(
            "Prompts (one per line)", DEFAULT_PROMPTS, height=90, key="trade_prompts"
        )
        tc1, tc2, tc3 = st.columns(3)
        deltas = tc1.multiselect(
            "Watermark strengths (delta)", [0.5, 1.0, 1.5, 2.0, 3.0, 4.0], default=[1.0, 2.0, 3.0]
        )
        tr_k = tc2.slider("Samples per prompt", 1, 4, 2, key="trade_k")
        tr_tokens = tc3.slider("Tokens per sample", 40, 100, 60, 10, key="trade_tokens")
        n_runs = (1 + len(deltas)) * len([p for p in tr_prompts.splitlines() if p.strip()]) * tr_k
        st.caption(f"This will generate {n_runs} samples; expect a few minutes on CPU.")

        if st.button("Run trade-off experiment", type="primary", key="run_trade"):
            prompts = [p.strip() for p in tr_prompts.splitlines() if p.strip()]
            if not prompts or not deltas:
                st.warning("Add at least one prompt and one delta.")
            else:
                bar = st.progress(0.0, text="Generating and scoring…")
                try:
                    st.session_state["trade_rows"] = extras.tradeoff(
                        engine, prompts, sorted(deltas), tr_k, tr_tokens, 0.8,
                        progress=lambda f: bar.progress(min(f, 1.0), text="Generating and scoring…"),
                    )
                except Exception as exc:
                    st.error(f"Experiment failed: {exc}")
                bar.empty()

        trows = st.session_state.get("trade_rows")
        if trows:
            tdf = pd.DataFrame(trows).set_index("Setting")
            show = tdf.copy()
            show["Detected"] = show["Detected"].map(lambda v: f"{v:.0%}")
            st.dataframe(show.round(2))
            g1, g2 = st.columns(2)
            with g1:
                st.markdown("**Detection strength** (mean z-score)")
                st.bar_chart(tdf[["Mean z-score"]])
            with g2:
                st.markdown("**Text quality cost** (mean perplexity)")
                st.bar_chart(tdf[["Mean perplexity"]])
            st.caption(
                "Expected shape: z-score rises with delta while perplexity also "
                "rises. Choosing delta is a trade-off between being easy to "
                "detect and keeping the text natural. Small sample: treat as a trend."
            )

    # ---------------------------------------------------------------- 5
    with t_key:
        st.subheader("Wrong-key test")
        st.write(
            "The watermark depends on a secret key. Scoring the same text with "
            "the correct key and with random wrong keys shows that without the "
            "key nobody can detect (or forge) the watermark."
        )
        key_default = (
            st.session_state.get("prompt", "") + " " + st.session_state.get("wm_text", "")
        ).strip()
        key_src = st.text_area(
            "Watermarked text",
            value=key_default,
            height=120,
            key=f"key_src_{st.session_state.get('generation_id', 0)}",
        )
        n_wrong = st.slider("Number of wrong keys", 3, 15, 8, key="n_wrong")
        if st.button("Run wrong-key test", type="primary", key="run_key"):
            if len(key_src.split()) < 10:
                st.warning("Use at least 10 words (a watermarked sample).")
            else:
                try:
                    with st.spinner("Scoring with different keys…"):
                        st.session_state["key_rows"] = extras.key_test(engine, key_src, n_wrong)
                except Exception as exc:
                    st.error(f"Key test failed: {exc}")

        krows = st.session_state.get("key_rows")
        if krows:
            kdf = pd.DataFrame(krows)
            right = kdf.iloc[0]
            wrongs = kdf.iloc[1:]
            k1, k2, k3 = st.columns(3)
            k1.metric("Correct key z-score", f"{right['z_score']:.2f}")
            k2.metric("Highest wrong-key z-score", f"{wrongs['z_score'].max():.2f}")
            k3.metric("Wrong keys that 'detected'", f"{int(wrongs['detected'].sum())} / {len(wrongs)}")
            st.bar_chart(kdf.set_index("Key")[["z_score"]])
            st.caption(
                "Wrong keys should score near zero (about 25% green tokens, the "
                "chance level). Only the real key reveals the pattern."
            )

        st.divider()
        st.subheader("False-positive check on human-style text")
        st.write(
            "A detector must not wrongly accuse a human. These unwatermarked "
            "texts are the kinds most likely to cause trouble: very short, "
            "repetitive, simple, technical, code and lists."
        )
        stress = dict(extras.HUMAN_STRESS)
        with st.expander("Built-in test texts"):
            for name, txt in stress.items():
                st.markdown(f"**{name}**")
                st.code(txt, language=None)
        own = st.text_area("Add your own human-written text (optional)", height=90, key="fair_own")
        if own.strip():
            stress["Your own text"] = own
        if st.button("Run false-positive check", type="primary", key="run_fair"):
            with st.spinner("Scoring…"):
                st.session_state["fair_rows"] = extras.fairness_test(engine, stress)

        frows = st.session_state.get("fair_rows")
        if frows:
            fdf = pd.DataFrame(frows).set_index("Text type")
            st.dataframe(fdf.round(2))
            flagged = int(fdf["Flagged as watermarked"].sum())
            if flagged:
                st.warning(
                    f"{flagged} human-style text(s) were flagged. This is a real "
                    "limitation: repeated phrases repeat the same token pairs, so "
                    "they can look unusually green by chance. Report it honestly."
                )
            else:
                st.success("No human-style text was flagged.")
            st.caption("Very short texts give weak evidence either way; treat them with caution.")

    # ---------------------------------------------------------------- 4
    with t_report:
        st.subheader("Evidence report")
        st.write(
            "Creates a JSON report with the text's SHA-256 hash, the watermark "
            "settings (the key is never included), the detection result and a "
            "hash of the report. A plain hash only catches accidental changes, "
            "because anyone can edit the report and recompute it. Enter a "
            "signing secret to also add an HMAC signature, which cannot be "
            "recomputed without that secret."
        )
        rep_text = st.text_area("Text to certify", height=150, key="report_text")
        sign_key = st.text_input(
            "Signing secret (optional, makes the report tamper-evident)",
            type="password",
            key="sign_key",
        )
        if st.button("Analyse and build report", type="primary", key="build_report"):
            try:
                res = engine.detect(rep_text)
                st.session_state["report"] = extras.build_report(
                    engine, rep_text, res, "WatermarkCheck evidence report",
                    signing_key=sign_key or None,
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
        verify_key = st.text_input(
            "Signing secret (needed to check the signature)", type="password", key="verify_key"
        )
        check_text = st.text_area(
            "Optional: text to compare against the report's hash", height=100, key="verify_text"
        )

        def show_verdict(rep: dict, text_value: str | None) -> None:
            v = extras.verify_report(rep, text_value, (verify_key or sign_key) or None)
            if v["report_intact"]:
                st.success("Hash check passed: the report matches its own SHA-256.")
            else:
                st.error("Hash check failed: the report has been modified or is not valid.")
            sig = v["signature"]
            if sig == "valid":
                st.success("Signature valid: the report was made by someone holding the secret and is unchanged.")
            elif sig == "invalid":
                st.error("Signature INVALID: wrong secret, or the report was edited by someone without the secret.")
            elif sig == "missing":
                st.error("The report says it is signed but carries no signature.")
            elif sig == "key_not_given":
                st.info("The report is signed. Enter the signing secret to check the signature.")
            else:
                st.warning(
                    "This report is not signed, so the hash only proves it was not "
                    "changed by accident. Someone could edit it and recompute the hash."
                )
            if v["text_matches"] is True:
                st.success("The text matches the certified text exactly.")
            elif v["text_matches"] is False:
                st.error("The text is different from the certified text.")

        if up is not None:
            try:
                loaded = json.load(up)
                show_verdict(loaded, check_text if check_text.strip() else None)
            except Exception as exc:
                st.error(f"Could not read the report: {exc}")

        st.markdown("**Attacker demo**")
        st.caption(
            "Edits the verdict in the report above, then recomputes the SHA-256 "
            "exactly as an attacker could. Watch which check still passes."
        )
        if st.button("Simulate an attacker forging the report", key="forge"):
            if not st.session_state.get("report"):
                st.warning("Build a report first.")
            else:
                st.session_state["forged"] = extras.forge_report(st.session_state["report"])
        if st.session_state.get("forged"):
            st.json(st.session_state["forged"], expanded=False)
            show_verdict(st.session_state["forged"], None)
