# IdeaScoreAgent Screenshots Guide

## 目标

截图用于在 GitHub README 中快速展示产品流程，而不是展示真实用户数据。所有截图均应使用项目内置的“AI 作品集项目评分器”等安全示例，并保存到 `portfolio/screenshots/`。截图前建议把浏览器宽度设为桌面尺寸、关闭个人通知，并检查画面中没有用户名、路径之外的个人文件或敏感信息。

## 截图清单

| # | 建议文件名 | 截图内容 | 展示用途 | 保存路径 |
|---:|---|---|---|---|
| 1 | `01_home_hero.png` | 顶部 Hero、产品名称、副标题和一句话价值主张 | README 首屏，建立产品定位 | `portfolio/screenshots/01_home_hero.png` |
| 2 | `02_idea_input.png` | Sidebar 示例选择和完整 Idea Input 表单 | 展示结构化需求输入与示例体验 | `portfolio/screenshots/02_idea_input.png` |
| 3 | `03_score_result.png` | Total Score 大卡片、Opportunity Level、Risk Level 和摘要 | 展示核心产品价值与结果层级 | `portfolio/screenshots/03_score_result.png` |
| 4 | `04_dimension_breakdown.png` | 10 个维度、Progress Score 和 Interpretation 表格 | 展示透明规则和可解释分析 | `portfolio/screenshots/04_dimension_breakdown.png` |
| 5 | `05_business_analysis.png` | Target User、Pain Point、Monetization、Portfolio Value 卡片 | 展示商科与 Marketing 分析能力 | `portfolio/screenshots/05_business_analysis.png` |
| 6 | `06_export_report.png` | Risk Warning、7-Day Plan、Markdown 与 CSV 下载按钮 | 展示从分析到执行和报告导出的闭环 | `portfolio/screenshots/06_export_report.png` |

## 截图步骤

1. 在项目根目录运行 `source .venv/bin/activate && streamlit run app.py`。
2. 打开 `http://localhost:8501`。
3. 选择“AI 作品集项目评分器”，点击 **Load Sample Idea**。
4. 点击 **Analyze Idea**，确认分数、表格和报告区正常。
5. 按上表依次截图，使用建议文件名保存。
6. 检查裁切、字号、空白、敏感信息和图片清晰度。
7. 截图完成并人工审核后，再把真实图片引用加入 README。

## 公开前检查

- 不包含真实客户、聊天、邮箱、支付、健康或账户数据；
- 不包含 API Key、终端历史、浏览器书签或个人通知；
- 示例分数与当前版本一致；
- 图片没有失真、遮挡或被截断的按钮；
- README 在图片不存在时不使用破损链接。
