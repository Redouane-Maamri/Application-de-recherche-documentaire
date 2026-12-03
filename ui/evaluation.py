"""Evaluation page: measured quality of the question-answering pipeline."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from ui.components import RESULTS_DIR, load_json, page_header

page_header("Evaluation",
            "30 reference questions on a fictional FR/EN corpus, with expected document and page.")

loaded = {p.stem: load_json(p) for p in sorted(RESULTS_DIR.glob("*.json"))}
runs: dict[str, dict] = {k: v for k, v in loaded.items() if v and "generation" in v.get("summary", {})}
if not runs:
    st.info("No evaluation results yet. Run: `python -m evaluation.run_rag --tag baseline`")
    st.stop()

default = [t for t in ("baseline", "after_guardrails") if t in runs] or list(runs)[-1:]
selected = st.multiselect("Runs to compare", list(runs), default=default)
if not selected:
    st.stop()

latest = runs[selected[-1]]["summary"]
g, r = latest["generation"], latest["retrieval"]
first = runs[selected[0]]["summary"] if len(selected) > 1 else None


def delta(section: str, key: str) -> str | None:
    if not first:
        return None
    before = first[section][key]
    return f"{(latest[section][key] - before) * 100:+.0f} pts"


c1, c2, c3, c4 = st.columns(4)
c1.metric("Overall accuracy", f"{g['overall_accuracy']:.0%}", delta("generation", "overall_accuracy"),
          border=True)
c2.metric("Citation accuracy", f"{g['citation_accuracy']:.0%}", delta("generation", "citation_accuracy"),
          border=True)
c3.metric("Recall@5", f"{r['recall@5']:.0%}", delta("retrieval", "recall@5"), border=True)
c4.metric("Median latency", f"{g['latency_s_p50']:.1f} s", border=True)

metric_names = {
    "overall_accuracy": "Overall accuracy", "answer_accuracy": "Answer accuracy",
    "citation_accuracy": "Citation accuracy", "abstention_accuracy": "Correct abstentions",
    "false_refusal_rate": "False refusals",
}
rows = [{"run": tag, "metric": label, "value": runs[tag]["summary"]["generation"][key]}
        for tag in selected for key, label in metric_names.items()]
rows += [{"run": tag, "metric": "Recall@3", "value": runs[tag]["summary"]["retrieval"]["recall@3"]}
         for tag in selected]
chart = (
    alt.Chart(pd.DataFrame(rows)).mark_bar(cornerRadiusEnd=3)
    .encode(x=alt.X("value:Q", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1]), title=None),
            y=alt.Y("run:N", title=None),
            color=alt.Color("run:N", legend=alt.Legend(orient="bottom", title=None)),
            row=alt.Row("metric:N", title=None, header=alt.Header(labelAngle=0, labelAlign="left")),
            tooltip=["run", "metric", alt.Tooltip("value:Q", format=".0%")])
    .properties(height=22 * len(selected))
)
st.altair_chart(chart)

st.markdown("**Accuracy by question type**")
by_type = pd.DataFrame([
    {"type": qtype, **{tag: runs[tag]["summary"]["accuracy_by_type"].get(qtype, {}).get("accuracy")
                       for tag in selected}}
    for qtype in latest["accuracy_by_type"]
])
st.dataframe(by_type, hide_index=True, width="stretch",
             column_config={
                 tag: st.column_config.ProgressColumn(tag, min_value=0, max_value=1, format="percent")
                 for tag in selected})

st.markdown(f"**Questions — {selected[-1]}**")
records = runs[selected[-1]]["records"]
table = pd.DataFrame([{
    "id": rec["id"], "type": rec["type"], "question": rec["question"],
    "correct": bool(rec.get("correct")), "cited": rec.get("citation_correct"),
    "time (s)": rec.get("generation_s"),
} for rec in records])
st.dataframe(table, hide_index=True, width="stretch")

failed = [rec for rec in records if not rec.get("correct")]
if failed:
    with st.expander(f"Failed cases ({len(failed)})"):
        for rec in failed:
            st.markdown(f"**{rec['id']}** — {rec['question']}")
            st.caption(rec.get("answer") or rec.get("error"))

st.caption("Reproduce: `python -m evaluation.run_rag --tag <name>` · "
           "3 random cases for a live demo: `python -m evaluation.run_rag --sample 3`")
