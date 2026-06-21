"""Transparent rule-based opportunity scoring for IdeaScoreAgent.

The engine intentionally uses visible keyword, completeness, specificity, and
complexity rules. It does not call an LLM or any external API.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Dict, List


DIMENSIONS = [
    "Pain Intensity / 痛点强度",
    "Frequency / 使用频率",
    "Willingness to Pay / 付费意愿",
    "MVP Feasibility / MVP 可行性",
    "Data Availability / 数据可获得性",
    "Differentiation / 差异化",
    "Portfolio Value / 作品集价值",
    "Monetization Potential / 变现潜力",
    "User Clarity / 目标用户清晰度",
    "Execution Fit / 当前能力匹配度",
]


PAIN_KEYWORDS = (
    "重复", "浪费时间", "手动", "效率低", "信息混乱", "难整理", "痛点", "焦虑",
    "成本高", "容易出错", "没时间", "麻烦", "低效", "耗时", "遗漏", "painful",
    "repetitive", "time-consuming", "inefficient",
)
FREQUENCY_KEYWORDS = (
    "每天", "每周", "高频", "经常", "批量", "大量", "反复", "持续", "每次", "日常",
    "daily", "weekly", "frequent", "recurring",
)
PAYMENT_KEYWORDS = (
    "订阅", "会员", "付费", "收费", "按次", "套餐", "saas", "咨询", "服务费", "企业版",
    "席位", "佣金", "一次性购买", "subscription", "pricing",
)
PAYING_USER_KEYWORDS = (
    "中小企业", "商家", "留学生", "内容创作者", "销售团队", "求职者", "教育机构",
    "课程卖家", "freelancer", "agency",
)
MVP_KEYWORDS = (
    "streamlit", "dashboard", "文件上传", "上传文件", "报告生成", "ocr", "文本分析",
    "自动分类", "csv 导出", "markdown 导出", "本地自动化", "本地文件", "csv", "excel",
    "仪表盘", "分类", "摘要", "自动化", "文本", "report generation",
)
PORTFOLIO_KEYWORDS = (
    "ai agent", "dashboard", "workflow", "automation", "report generation",
    "business analysis", "scoring engine", "data analysis", "github showcase", "github",
    "streamlit", "可视化", "评分引擎", "商业分析", "数据分析", "工作流", "作品集",
)
DATA_AVAILABLE_KEYWORDS = (
    "本地文件", "文件上传", "用户上传", "csv", "excel", "公开数据", "匿名样本", "样本",
    "手动输入", "文本", "合法导出", "评论导出", "用户提供",
)
DATA_CONSTRAINT_KEYWORDS = (
    "爬虫", "抓取", "私人聊天记录", "私人数据", "账号登录", "平台接口", "实时数据",
    "scraping", "login",
)
DIFFERENTIATION_KEYWORDS = (
    "垂直", "特定", "专为", "行业", "细分", "工作流", "评分", "可解释", "模板", "中文",
    "双语", "人工确认", "结构化", "差异化", "niche",
)
COMPLEXITY_KEYWORDS = (
    "实时视频", "自研大模型", "硬件", "机器人", "区块链", "大规模训练", "原生app",
    "多平台实时", "自动交易", "全自动决策",
)


@dataclass(frozen=True)
class IdeaInput:
    idea_name: str
    idea_description: str
    target_user: str
    pain_point: str
    possible_solution: str
    monetization_path: str
    user_skill_fit: str
    risk_notes: str = ""


@dataclass(frozen=True)
class ScoreResult:
    total_score: float
    opportunity_level: str
    dimension_scores: Dict[str, float]
    risk_level: str
    risk_penalty: int
    explanation: Dict[str, str]
    next_steps: List[str]


def _clean(value: str | None) -> str:
    return (value or "").strip()


def _without_terminal_punctuation(value: str) -> str:
    return value.rstrip("。.!！?？；;，,")


def _hits(text: str, keywords: tuple[str, ...]) -> int:
    lowered = text.lower()
    return sum(1 for keyword in keywords if keyword.lower() in lowered)


def _matched(text: str, keywords: tuple[str, ...]) -> list[str]:
    lowered = text.lower()
    return [keyword for keyword in keywords if keyword.lower() in lowered]


def _clamp(value: float) -> float:
    return round(max(0.0, min(10.0, value)), 1)


def opportunity_level_for_score(score: float) -> str:
    """Map a 0–100 score to the documented opportunity level."""

    if score >= 80:
        return "Strong Opportunity"
    if score >= 65:
        return "Good Opportunity"
    if score >= 50:
        return "Medium Opportunity"
    return "Weak Opportunity"


def _risk(text: str) -> tuple[str, int, list[str]]:
    critical = (
        "医疗", "诊断", "处方", "法律", "金融投资建议", "投资建议", "自动交易", "证券",
        "贷款审批", "medical diagnosis", "legal advice", "investment advice", "automated trading",
    )
    elevated = (
        "爬虫", "抓取", "账号登录", "私人聊天记录", "私人数据", "个人隐私", "个人信息",
        "隐私", "人脸", "录音", "密码", "支付", "银行卡", "微信登录", "自动发布",
        "未成年人", "版权", "privacy", "scraping", "login", "payment", "financial",
    )
    prohibited = (
        "平台违规", "成人内容", "赌博", "灰产", "黑产", "违法", "绕过平台", "绕过风控",
        "adult content", "gambling",
    )
    prohibited_hits = _matched(text, prohibited)
    critical_hits = _matched(text, critical)
    elevated_hits = _matched(text, elevated)
    matches = list(dict.fromkeys(prohibited_hits + critical_hits + elevated_hits))

    if prohibited_hits or len(critical_hits) >= 2:
        return "Very High Risk", 20, matches
    if critical_hits or len(elevated_hits) >= 3:
        return "High Risk", 10, matches
    if elevated_hits:
        return "Medium Risk", 5, matches
    return "Low Risk", 0, []


def score_idea(idea: IdeaInput) -> ScoreResult:
    """Score one project idea with deterministic, explainable business rules.

    The ten positive dimensions are scored from 0 to 10. Their mean is scaled
    to 100, the risk penalty is subtracted, and the result is clamped to 0–100.
    """

    values = {
        field: _clean(getattr(idea, field))
        for field in (
            "idea_name", "idea_description", "target_user", "pain_point",
            "possible_solution", "monetization_path", "user_skill_fit", "risk_notes",
        )
    }
    all_text = " ".join(values.values())
    pain_text = f"{values['idea_description']} {values['pain_point']}"
    solution_text = f"{values['idea_description']} {values['possible_solution']}"
    target_text = values["target_user"]
    monetization_text = values["monetization_path"]

    pain_hits = _hits(pain_text, PAIN_KEYWORDS)
    pain_score = 1.0 + (2.0 if values["pain_point"] else 0.0)
    pain_score += min(5.0, pain_hits * 0.9)
    pain_score += 1.0 if len(values["pain_point"]) >= 20 else 0.0
    pain_score += 0.5 if len(values["pain_point"]) >= 60 else 0.0

    frequency_hits = _hits(pain_text, FREQUENCY_KEYWORDS)
    frequency_score = 1.0 + (1.0 if values["pain_point"] else 0.0)
    frequency_score += min(6.0, frequency_hits * 1.3)
    frequency_score += 1.5 if re.search(r"\d+\s*(次|封|条|小时|份|个)", pain_text) else 0.0
    frequency_score += 0.5 if len(values["pain_point"]) >= 30 else 0.0

    monetization_hits = _hits(monetization_text, PAYMENT_KEYWORDS)
    paying_user_hits = _hits(target_text, PAYING_USER_KEYWORDS)
    commercial_pain_hits = _hits(pain_text, ("成本", "收入", "客户", "订单", "节省", "效率", "流失"))
    wtp_score = 1.0 + (1.5 if monetization_text else 0.0)
    wtp_score += min(4.0, monetization_hits * 1.2)
    wtp_score += 1.5 if paying_user_hits and monetization_hits else 0.0
    wtp_score += min(1.5, commercial_pain_hits * 0.75)
    wtp_score += 0.5 if len(monetization_text) >= 20 else 0.0

    mvp_hits = _hits(solution_text, MVP_KEYWORDS)
    complexity_hits = _hits(solution_text, COMPLEXITY_KEYWORDS)
    mvp_score = 2.0 + (1.5 if values["possible_solution"] else 0.0)
    mvp_score += min(5.0, mvp_hits * 0.75)
    mvp_score += 0.5 if len(values["possible_solution"]) >= 30 else 0.0
    mvp_score -= min(5.0, complexity_hits * 1.5)

    data_score = 2.0 + (1.0 if values["possible_solution"] else 0.0)
    data_score += min(4.0, _hits(solution_text, DATA_AVAILABLE_KEYWORDS) * 1.0)
    data_score += 1.0 if _hits(solution_text, ("上传", "输入", "导入")) else 0.0
    data_score -= min(5.0, _hits(all_text, DATA_CONSTRAINT_KEYWORDS) * 1.3)

    differentiation_score = 2.0 + min(4.5, _hits(all_text, DIFFERENTIATION_KEYWORDS) * 0.9)
    differentiation_score += 1.0 if len(values["idea_description"]) >= 50 else 0.0
    differentiation_score += 1.0 if len(values["possible_solution"]) >= 50 else 0.0
    differentiation_score += 0.5 if target_text and values["pain_point"] else 0.0

    portfolio_hits = _hits(all_text, PORTFOLIO_KEYWORDS)
    portfolio_score = 2.0 + (1.0 if values["possible_solution"] else 0.0)
    portfolio_score += min(5.0, portfolio_hits * 0.85)
    portfolio_score += 1.0 if target_text and values["pain_point"] else 0.0
    portfolio_score += 0.5 if monetization_text else 0.0

    monetization_score = 1.0 + (1.5 if monetization_text else 0.0)
    monetization_score += min(5.0, monetization_hits * 1.3)
    monetization_score += 1.0 if paying_user_hits and monetization_hits else 0.0
    monetization_score += 0.5 if len(monetization_text) >= 25 else 0.0

    generic_users = ("所有人", "大家", "任何人", "用户", "people", "everyone")
    user_clarity_score = 1.0 + (2.0 if target_text else 0.0)
    user_clarity_score += 2.0 if len(target_text) >= 8 else 0.0
    user_clarity_score += 1.5 if len(target_text) >= 20 else 0.0
    user_clarity_score += min(2.0, paying_user_hits * 1.0)
    user_clarity_score += 1.0 if re.search(r"每天|每周|\d+", target_text.lower()) else 0.0
    user_clarity_score -= 2.0 if target_text.lower() in generic_users else 0.0

    skill_text = values["user_skill_fit"]
    skill_hits = _hits(skill_text, ("商科", "marketing", "营销", "streamlit", "python", "ai agent", "分析", "自动化"))
    execution_score = 2.0 + (2.0 if skill_text else 0.0)
    execution_score += min(2.0, skill_hits * 0.6)
    execution_score += min(3.0, mvp_hits * 0.45)
    execution_score += 0.5 if len(skill_text) >= 20 else 0.0
    execution_score -= min(4.0, complexity_hits * 1.2)

    scores = {
        DIMENSIONS[0]: _clamp(pain_score),
        DIMENSIONS[1]: _clamp(frequency_score),
        DIMENSIONS[2]: _clamp(wtp_score),
        DIMENSIONS[3]: _clamp(mvp_score),
        DIMENSIONS[4]: _clamp(data_score),
        DIMENSIONS[5]: _clamp(differentiation_score),
        DIMENSIONS[6]: _clamp(portfolio_score),
        DIMENSIONS[7]: _clamp(monetization_score),
        DIMENSIONS[8]: _clamp(user_clarity_score),
        DIMENSIONS[9]: _clamp(execution_score),
    }

    risk_level, risk_penalty, risk_matches = _risk(all_text)
    base_score = round(sum(scores.values()) / len(scores) * 10, 1)
    total_score = round(max(0.0, min(100.0, base_score - risk_penalty)), 1)
    level = opportunity_level_for_score(total_score)

    strongest = max(scores, key=scores.get)
    weakest = min(scores, key=scores.get)
    target_label = target_text or "尚未明确的潜在用户"
    risk_detail = (
        "未检测到明显的受监管、高隐私或平台违规关键词。"
        if not risk_matches
        else f"检测到的风险信号包括：{', '.join(risk_matches)}。MVP 应采用最小化数据、明确授权、人工确认和平台规则检查。"
    )
    user_clarity_label = "清晰" if scores[DIMENSIONS[8]] >= 7 else "仍需收窄"
    pain_strength_label = "强" if scores[DIMENSIONS[0]] >= 7 else "中等或证据不足"
    frequency_label = "高频" if scores[DIMENSIONS[1]] >= 7 else "频率仍需验证"
    mvp_label = "适合快速 Demo" if scores[DIMENSIONS[3]] >= 7 else "需要进一步缩小范围"
    monetization_label = "已有较清晰收费假设" if scores[DIMENSIONS[7]] >= 7 else "收费路径仍需访谈验证"

    explanation = {
        "summary": (
            f"该想法获得 {total_score}/100，机会等级为 {level}。"
            f"风险扣分前的业务基础分为 {base_score}/100，风险等级为 {risk_level}，扣除 {risk_penalty} 分。"
            f"当前最强维度是“{strongest}”（{scores[strongest]}/10），说明它具备可利用的项目优势。"
            f"最弱维度是“{weakest}”（{scores[weakest]}/10），下一轮验证应优先补齐这项证据，而不是直接扩大功能。"
        ),
        "target_user": (
            f"目标用户为“{target_label}”，清晰度得分 {scores[DIMENSIONS[8]]}/10，判断为{user_clarity_label}。"
            "清晰用户应同时包含身份、典型场景和可观察的使用频率；若缺少其中一项，应先收窄人群再测试渠道和价格。"
        ),
        "pain_point": (
            f"痛点强度 {scores[DIMENSIONS[0]]}/10（{pain_strength_label}），使用频率 {scores[DIMENSIONS[1]]}/10（{frequency_label}）。"
            f"当前问题陈述为“{_without_terminal_punctuation(values['pain_point']) or '尚未填写'}”。需要通过访谈、现有替代方案和耗时/成本数据验证，而不能只依赖关键词评分。"
        ),
        "mvp": (
            f"MVP 可行性 {scores[DIMENSIONS[3]]}/10，数据可获得性 {scores[DIMENSIONS[4]]}/10，判断为{mvp_label}。"
            f"第一版只实现“输入一份样本 → 完成核心分析 → 展示结构化结果 → 导出报告”的闭环；建议方案为：{_without_terminal_punctuation(values['possible_solution']) or '先定义一个可手工测试的核心输出'}。"
            "暂不做多平台实时同步、全自动高风险决策或复杂权限系统。"
        ),
        "monetization": (
            f"付费意愿 {scores[DIMENSIONS[2]]}/10，变现潜力 {scores[DIMENSIONS[7]]}/10，判断为{monetization_label}。"
            f"当前收费假设为“{_without_terminal_punctuation(monetization_text) or '尚未明确'}”。下一步应向真实用户测试价格、购买触发点和谁拥有预算。"
        ),
        "portfolio": (
            f"作品集价值 {scores[DIMENSIONS[6]]}/10。该分数综合考虑可视化 Dashboard、可解释评分、工作流、数据分析和报告生成等展示信号。"
            "GitHub 展示应保留规则说明、自动测试、样例输入、前后对比截图和一份完整案例报告；低分项目应先补足可演示的业务闭环。"
        ),
        "risk": f"风险等级为 {risk_level}，风险扣分 {risk_penalty}。{risk_detail}",
    }

    next_steps = [
        f"Day 1：访谈 3 位“{target_label}”，记录最近一次发生问题的真实过程、频率和损失。",
        "Day 2：收集 5–10 份已获授权或匿名化样本，明确哪些数据不能进入 MVP。",
        "Day 3：写出一个核心 Job-to-be-Done，并画出输入、处理、结果、导出的最短流程。",
        "Day 4：完成单一输入方式和核心评分/分析逻辑，不增加账号系统或多平台集成。",
        "Day 5：完成 Dashboard 结果页和 Markdown/CSV 报告导出，加入风险边界说明。",
        "Day 6：让 3 位测试用户独立完成任务，记录完成率、耗时、困惑点和愿付价格。",
        "Day 7：根据证据更新评分、MVP 范围、README、截图和下一轮继续/停止判断。",
    ]

    return ScoreResult(
        total_score=total_score,
        opportunity_level=level,
        dimension_scores=scores,
        risk_level=risk_level,
        risk_penalty=risk_penalty,
        explanation=explanation,
        next_steps=next_steps,
    )
