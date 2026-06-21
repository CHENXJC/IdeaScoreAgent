import pytest

from modules.report_builder import build_markdown_report
from modules.scoring import (
    DIMENSIONS,
    IdeaInput,
    opportunity_level_for_score,
    score_idea,
)


def make_idea(**overrides):
    data = {
        "idea_name": "评论洞察 Dashboard",
        "idea_description": "面向餐厅商家的中文评论分类、business analysis 与可解释报告工具",
        "target_user": "每天收到大量线上评论的中小企业餐厅商家",
        "pain_point": "商家每天反复手动阅读大量评论，效率低、浪费时间且容易错过高频客户痛点",
        "possible_solution": "文件上传 CSV，在 Streamlit Dashboard 中自动分类、data analysis 并完成 Markdown 报告生成",
        "monetization_path": "面向商家提供月度订阅、团队席位收费和单次咨询报告",
        "user_skill_fit": "符合商科、Marketing、Python、Streamlit 和 AI Agent workflow 能力",
        "risk_notes": "仅使用合法导出的公开评论",
    }
    data.update(overrides)
    return IdeaInput(**data)


def empty_idea():
    return IdeaInput("", "", "", "", "", "", "", "")


def test_regular_idea_can_be_scored():
    result = score_idea(make_idea())
    assert result.opportunity_level
    assert result.explanation
    assert len(result.next_steps) >= 5


def test_total_score_is_bounded():
    for idea in (make_idea(), empty_idea()):
        assert 0 <= score_idea(idea).total_score <= 100


def test_all_core_dimensions_are_present():
    result = score_idea(make_idea())
    assert list(result.dimension_scores) == DIMENSIONS
    assert all(0 <= score <= 10 for score in result.dimension_scores.values())


def test_high_risk_idea_receives_penalty():
    result = score_idea(
        make_idea(
            idea_description="自动提供医疗诊断、金融投资建议和自动交易",
            risk_notes="读取私人聊天记录、账号登录信息和支付数据",
        )
    )
    assert result.risk_penalty >= 10
    assert result.risk_level in {"High Risk", "Very High Risk"}


def test_prohibited_topic_is_very_high_risk():
    result = score_idea(make_idea(risk_notes="平台违规的赌博和灰产自动化"))
    assert result.risk_level == "Very High Risk"
    assert result.risk_penalty == 20


def test_high_quality_idea_scores_above_low_quality_idea():
    high_quality = score_idea(make_idea())
    low_quality = score_idea(
        IdeaInput(
            idea_name="一个工具",
            idea_description="可能有用",
            target_user="所有人",
            pain_point="有点麻烦",
            possible_solution="做个复杂平台",
            monetization_path="以后再说",
            user_skill_fit="不清楚",
            risk_notes="",
        )
    )
    assert high_quality.total_score > low_quality.total_score


def test_empty_or_short_input_does_not_crash():
    result = score_idea(empty_idea())
    assert result.total_score >= 0
    assert result.opportunity_level == "Weak Opportunity"
    assert len(result.dimension_scores) == 10


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (100, "Strong Opportunity"),
        (80, "Strong Opportunity"),
        (79.9, "Good Opportunity"),
        (65, "Good Opportunity"),
        (64.9, "Medium Opportunity"),
        (50, "Medium Opportunity"),
        (49.9, "Weak Opportunity"),
        (0, "Weak Opportunity"),
    ],
)
def test_opportunity_level_boundaries(score, expected):
    assert opportunity_level_for_score(score) == expected


def test_score_result_uses_documented_level_rule():
    result = score_idea(make_idea())
    assert result.opportunity_level == opportunity_level_for_score(result.total_score)


def test_report_contains_required_sections():
    idea = make_idea()
    report = build_markdown_report(idea, score_idea(idea))
    required_headings = [
        "# Idea Opportunity Report:",
        "## 1. Executive Summary",
        "## 3. Dimension Breakdown",
        "## 6. MVP Feasibility",
        "## 9. Risk Warning",
        "## 11. Next 7-Day Action Plan",
    ]
    assert all(heading in report for heading in required_headings)
    assert "| Dimension | Score | Interpretation |" in report
    assert "。。" not in report
    assert "。”。" not in report


def test_scoring_is_deterministic():
    idea = make_idea()
    assert score_idea(idea) == score_idea(idea)
