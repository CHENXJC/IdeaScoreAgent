"""Streamlit UI for IdeaScoreAgent."""

from __future__ import annotations

from pathlib import Path
import re

import pandas as pd
import streamlit as st

from modules.report_builder import (
    build_markdown_report,
    interpret_dimension_score,
    save_markdown_report,
)
from modules.sample_data import SAMPLE_IDEAS
from modules.scoring import IdeaInput, score_idea


PROJECT_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="IdeaScoreAgent",
    page_icon="💡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #f5f5f7; color: #1d1d1f; }
    [data-testid="stSidebar"] { background: rgba(255,255,255,.9); border-right: 1px solid #e5e5e7; }
    .block-container { max-width: 1180px; padding-top: 2.2rem; }
    h1, h2, h3 { letter-spacing: -0.025em; }
    .hero { background: linear-gradient(135deg,#fff 0%,#f0f4ff 100%); border:1px solid #e5e5e7;
            border-radius:24px; padding:30px 34px; margin-bottom:24px; box-shadow:0 10px 35px rgba(0,0,0,.04); }
    .hero h1 { margin:0; font-size:2.65rem; }
    .hero p { color:#6e6e73; font-size:1.05rem; margin:.45rem 0 0; }
    .hero .tagline { color:#1d1d1f; font-size:1.1rem; margin-top:1rem; }
    .score-card { background:#fff; border:1px solid #e5e5e7; border-radius:22px; padding:25px;
                  text-align:center; box-shadow:0 8px 24px rgba(0,0,0,.04); }
    .score-number { font-size:4rem; font-weight:750; line-height:1; color:#0066cc; }
    .score-label { color:#6e6e73; margin-top:8px; }
    .status-card { background:#fff; border:1px solid #e5e5e7; border-radius:16px; padding:17px;
                   min-height:118px; box-shadow:0 5px 18px rgba(0,0,0,.03); display:flex;
                   flex-direction:column; justify-content:center; }
    .status-label { color:#6e6e73; font-size:.86rem; }
    .status-value { color:#1d1d1f; font-size:1.45rem; font-weight:650; line-height:1.2;
                    margin-top:9px; overflow-wrap:anywhere; }
    .analysis-card { background:#fff; border:1px solid #e5e5e7; border-radius:18px;
                     padding:18px 20px; min-height:150px; margin-bottom:10px; }
    .analysis-card h4 { margin:0 0 9px; }
    div[data-testid="stMetric"] { background:#fff; border:1px solid #e5e5e7; padding:17px;
                                  border-radius:16px; box-shadow:0 5px 18px rgba(0,0,0,.03); }
    .stButton > button, .stDownloadButton > button { border-radius:12px; font-weight:600; }
    </style>
    """,
    unsafe_allow_html=True,
)


FIELD_LABELS = {
    "idea_name": "项目名称",
    "idea_description": "项目描述",
    "target_user": "目标用户",
    "pain_point": "用户痛点",
    "possible_solution": "解决方案",
    "monetization_path": "变现路径",
    "user_skill_fit": "当前能力匹配",
    "risk_notes": "风险备注",
}

for field in FIELD_LABELS:
    st.session_state.setdefault(field, "")
st.session_state.setdefault("sample_choice", 0)


def load_selected_sample() -> None:
    sample = SAMPLE_IDEAS[st.session_state.sample_choice]
    for key, value in sample.items():
        st.session_state[key] = value
    st.session_state.pop("result", None)
    st.session_state.pop("analyzed_idea", None)
    st.session_state.pop("report_path", None)


with st.sidebar:
    st.header("About")
    st.write("用透明的规则评分，筛选 AI Skill、AI Agent、内容选题与小型商业机会。")
    st.caption("不调用外部 API · 不需要 API Key · 数据留在本地会话")
    st.divider()
    st.subheader("评分公式")
    st.latex(r"Score = \overline{D_{1..10}} \times 10 - Risk\ Penalty")
    st.caption("Low 0 · Medium 5 · High 10 · Very High 20")
    st.divider()
    st.selectbox(
        "选择示例",
        options=range(len(SAMPLE_IDEAS)),
        format_func=lambda index: SAMPLE_IDEAS[index]["idea_name"],
        key="sample_choice",
    )
    if st.button("Load Sample Idea", width="stretch"):
        load_selected_sample()
        st.rerun()
    st.caption("选择并载入 5 个与商科、Marketing 和 AI Agent 学习相关的示例。")

st.markdown(
    """
    <div class="hero">
      <h1>IdeaScoreAgent</h1>
      <p>AI Skill &amp; Business Opportunity Scoring Dashboard</p>
      <p class="tagline">把 AI 项目想法转化为可评分、可比较、可执行的机会分析。</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.header("1. Idea Input")
with st.form("idea_form"):
    name_col, user_col = st.columns(2)
    with name_col:
        st.text_input(FIELD_LABELS["idea_name"], key="idea_name", placeholder="例如：餐厅评论自动分析工具")
    with user_col:
        st.text_input(FIELD_LABELS["target_user"], key="target_user", placeholder="越具体越好")

    st.text_area(FIELD_LABELS["idea_description"], key="idea_description", height=90)
    pain_col, solution_col = st.columns(2)
    with pain_col:
        st.text_area(FIELD_LABELS["pain_point"], key="pain_point", height=130)
        st.text_area(FIELD_LABELS["monetization_path"], key="monetization_path", height=105)
    with solution_col:
        st.text_area(FIELD_LABELS["possible_solution"], key="possible_solution", height=130)
        st.text_area(FIELD_LABELS["user_skill_fit"], key="user_skill_fit", height=105)
    st.text_area(FIELD_LABELS["risk_notes"], key="risk_notes", height=80)
    analyze = st.form_submit_button("Analyze Idea", type="primary", width="stretch")

if analyze:
    if not st.session_state.idea_name.strip():
        st.warning("请至少填写项目名称。")
    else:
        idea = IdeaInput(**{field: st.session_state[field] for field in FIELD_LABELS})
        result = score_idea(idea)
        report_path = save_markdown_report(idea, result, PROJECT_DIR / "outputs")
        st.session_state.result = result
        st.session_state.analyzed_idea = idea
        st.session_state.report_path = str(report_path.relative_to(PROJECT_DIR))

if "result" not in st.session_state:
    st.info("填写想法并点击 Analyze Idea，或从左侧加载示例。")
    st.stop()

result = st.session_state.result
idea = st.session_state.analyzed_idea

st.header("2. Scoring Result")
score_col, metrics_col = st.columns([1, 2])
with score_col:
    st.markdown(
        f"""<div class="score-card"><div class="score-number">{result.total_score:.1f}</div>
        <div class="score-label">Overall Opportunity Score / 100</div></div>""",
        unsafe_allow_html=True,
    )
with metrics_col:
    metric_a, metric_b, metric_c = st.columns([1.4, 1, 0.8])
    with metric_a:
        st.markdown(
            f'<div class="status-card"><div class="status-label">机会等级</div>'
            f'<div class="status-value">{result.opportunity_level}</div></div>',
            unsafe_allow_html=True,
        )
    with metric_b:
        st.markdown(
            f'<div class="status-card"><div class="status-label">风险等级</div>'
            f'<div class="status-value">{result.risk_level}</div></div>',
            unsafe_allow_html=True,
        )
    with metric_c:
        st.markdown(
            f'<div class="status-card"><div class="status-label">风险扣分</div>'
            f'<div class="status-value">-{result.risk_penalty}</div></div>',
            unsafe_allow_html=True,
        )
    st.write(result.explanation["summary"])

st.header("3. Dimension Breakdown")
display_frame = pd.DataFrame(
    {"Dimension": list(result.dimension_scores), "Score": list(result.dimension_scores.values())}
)
display_frame["Interpretation"] = [
    interpret_dimension_score(name, score)
    for name, score in result.dimension_scores.items()
]
st.dataframe(
    display_frame,
    hide_index=True,
    width="stretch",
    height=390,
    column_config={
        "Score": st.column_config.ProgressColumn(
            "Score", min_value=0, max_value=10, format="%.1f / 10"
        ),
        "Interpretation": st.column_config.TextColumn("Interpretation", width="large"),
    },
)

st.header("4. Business Analysis")
analysis_items = [
    ("🎯 Target User / 目标用户", result.explanation["target_user"]),
    ("🔥 Pain Point / 用户痛点", result.explanation["pain_point"]),
    ("💰 Monetization Potential", result.explanation["monetization"]),
    ("🖼️ Portfolio Value", result.explanation["portfolio"]),
]
for row_start in range(0, len(analysis_items), 2):
    cols = st.columns(2)
    for col, (title, body) in zip(cols, analysis_items[row_start : row_start + 2]):
        with col:
            with st.container(border=True):
                st.subheader(title)
                st.write(body)

st.header("5. Risk Warning")
if result.risk_penalty > 0:
    st.warning(result.explanation["risk"])
else:
    st.info(result.explanation["risk"])
st.caption("风险识别来自关键词规则，不替代法律、隐私、安全或行业专业审查。")

st.header("6. Next Action Plan")
for index, step in enumerate(result.next_steps, 1):
    st.markdown(f"{index}. {step}")

st.header("7. Export Report")
markdown_report = build_markdown_report(idea, result)
csv_rows = [
    {
        "idea_name": idea.idea_name,
        "total_score": result.total_score,
        "opportunity_level": result.opportunity_level,
        "risk_level": result.risk_level,
        "risk_penalty": result.risk_penalty,
        "dimension": dimension,
        "dimension_score": score,
        "interpretation": interpret_dimension_score(dimension, score),
    }
    for dimension, score in result.dimension_scores.items()
]
csv_data = pd.DataFrame(csv_rows).to_csv(index=False).encode("utf-8-sig")
download_stem = re.sub(r"[^\w\-\u4e00-\u9fff]+", "_", idea.idea_name.strip()) or "idea"
export_md, export_csv = st.columns(2)
with export_md:
    st.download_button(
        "Export Markdown Report",
        data=markdown_report.encode("utf-8"),
        file_name=f"{download_stem}_report.md",
        mime="text/markdown",
        width="stretch",
    )
with export_csv:
    st.download_button(
        "Export CSV Result",
        data=csv_data,
        file_name=f"{download_stem}_scores.csv",
        mime="text/csv",
        width="stretch",
    )
st.caption(f"Markdown 报告也已自动保存到：{st.session_state.report_path}")
