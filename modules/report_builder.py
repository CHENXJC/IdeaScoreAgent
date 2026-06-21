"""Build and save formal Markdown opportunity reports."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re

from .scoring import IdeaInput, ScoreResult


DIMENSION_ACTIONS = {
    "Pain Intensity": "用近期真实案例、耗时和损失验证痛点",
    "Frequency": "记录一周内实际发生次数与批量规模",
    "Willingness to Pay": "测试预算拥有者、购买触发点和价格区间",
    "MVP Feasibility": "压缩为单一输入、核心处理和一个结果页",
    "Data Availability": "优先使用授权、匿名、本地或公开样本",
    "Differentiation": "明确相对通用 Prompt 的垂直工作流优势",
    "Portfolio Value": "补充截图、测试、案例和可解释规则",
    "Monetization Potential": "选择一种主收费模式并进行价格访谈",
    "User Clarity": "收窄到身份、场景和频率均明确的用户群",
    "Execution Fit": "拆除复杂集成，保留当前能力可完成的闭环",
}


def _without_terminal_punctuation(value: str) -> str:
    return value.strip().rstrip("。.!！?？；;，,")


def interpret_dimension_score(dimension: str, score: float) -> str:
    """Return a concise, dimension-specific interpretation for UI and reports."""

    if score >= 8:
        status = "优势明显"
    elif score >= 6.5:
        status = "基础良好"
    elif score >= 5:
        status = "需要验证"
    else:
        status = "证据薄弱"
    english_name = dimension.split(" / ")[0]
    action = DIMENSION_ACTIONS.get(english_name, "补充真实用户和业务证据")
    return f"{status}；{action}。"


def build_markdown_report(idea: IdeaInput, result: ScoreResult) -> str:
    """Create a Chinese-first, decision-oriented Markdown report."""

    rows = "\n".join(
        f"| {name} | {score:.1f} / 10 | {interpret_dimension_score(name, score)} |"
        for name, score in result.dimension_scores.items()
    )
    actions = "\n".join(
        f"{index}. {step}" for index, step in enumerate(result.next_steps, 1)
    )

    return f"""# Idea Opportunity Report: {idea.idea_name or '未命名项目'}

_由 IdeaScoreAgent 于 {datetime.now().strftime('%Y-%m-%d %H:%M')} 生成_

## 1. Executive Summary

{result.explanation['summary']}

本报告是规则型机会初筛结果，适合用于决定下一步验证重点，不等同于市场需求证明或专业意见。

## 2. Score Overview

- **Total Score:** {result.total_score:.1f} / 100
- **Opportunity Level:** {result.opportunity_level}
- **Risk Level:** {result.risk_level}
- **Risk Penalty:** -{result.risk_penalty}

评分公式：10 个维度平均分 × 10 − 风险扣分，最终限制在 0–100 分。

## 3. Dimension Breakdown

| Dimension | Score | Interpretation |
|---|---:|---|
{rows}

## 4. Target User Analysis

**用户描述：** {idea.target_user or '尚未填写'}

{result.explanation['target_user']}

## 5. Pain Point Analysis

**问题描述：** {idea.pain_point or '尚未填写'}

{result.explanation['pain_point']}

## 6. MVP Feasibility

{result.explanation['mvp']}

## 7. Monetization Potential

{result.explanation['monetization']}

## 8. Portfolio Value

{result.explanation['portfolio']}

## 9. Risk Warning

**用户风险备注：** {idea.risk_notes or '未提供'}

{result.explanation['risk']}

安全边界：不自动替用户作医疗、法律、投资或其他高风险决策；不抓取私人数据；不绕过平台规则；敏感结果必须由人确认。

## 10. Recommended MVP Scope

### 第一版应该做

- 使用一份用户授权、匿名化或公开的样本作为输入。
- 聚焦一个核心任务：{_without_terminal_punctuation(idea.possible_solution) or '把输入转换为一个可验证的结构化结果'}。
- 展示可解释结果，并支持 Markdown / CSV 导出。
- 记录规则、限制、失败案例和人工确认节点。

### 第一版暂时不做

- 不做多平台实时同步、复杂账号权限或大规模基础设施。
- 不做未经授权的爬取、私人数据收集或自动发布。
- 不自动执行支付、交易、医疗、法律或其他高风险决定。
- 不在核心价值尚未验证前扩展大量次要功能。

## 11. Next 7-Day Action Plan

{actions}

---

> 本报告仅用于项目筛选、学习、作品集与商业分析参考，不构成投资、法律、医疗或其他专业建议。
"""


def save_markdown_report(
    idea: IdeaInput,
    result: ScoreResult,
    output_dir: str | Path = "outputs",
) -> Path:
    """Save a report with a filesystem-safe, timestamped filename."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^\w\-\u4e00-\u9fff]+", "_", idea.idea_name.strip()) or "idea_report"
    report_path = output_path / f"{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    report_path.write_text(build_markdown_report(idea, result), encoding="utf-8")
    return report_path
