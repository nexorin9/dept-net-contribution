"""
科室净贡献度排行系统 - 汇总报告生成模块

实现全院科室横向对比汇总报告，包含排行说明、趋势分析、建议生成。
"""

from dataclasses import dataclass, field
from typing import Optional, Callable
from datetime import datetime

from .models import NetContributionResult


@dataclass
class SummaryReportData:
    """汇总报告数据"""
    total_departments: int = 0
    total_revenue: float = 0.0
    total_cost: float = 0.0
    total_net_contribution: float = 0.0
    overall_margin: float = 0.0
    profitable_dept_count: int = 0
    loss_dept_count: int = 0
    break_even_dept_count: int = 0

    # TOP 和 Bottom 科室
    top_depts: list = field(default_factory=list)  # NetContributionResult 列表
    bottom_depts: list = field(default_factory=list)

    # 全科室结果
    all_results: list = field(default_factory=list)


@dataclass
class RankingExplanation:
    """排行说明"""
    title: str
    content: str
    depts: list


@dataclass
class TrendAnalysis:
    """趋势分析"""
    improving_depts: list  # 趋势上升的科室
    declining_depts: list  # 趋势下降的科室
    stable_depts: list  # 趋势持平的科室
    overall_trend: str  # 整体趋势


@dataclass
class InvestmentRecommendation:
    """投资建议"""
    invest_recommendations: list  # 建议加大投入的科室
    optimize_recommendations: list  # 建议降本增效的科室
    watch_recommendations: list  # 需要关注的科室


def build_summary_data(
    all_depts_contribution: dict[str, NetContributionResult],
) -> SummaryReportData:
    """
    构建汇总报告数据

    Args:
        all_depts_contribution: 科室净贡献度结果字典

    Returns:
        SummaryReportData 对象
    """
    if not all_depts_contribution:
        return SummaryReportData()

    results = list(all_depts_contribution.values())

    # 基础汇总
    total_revenue = sum(r.total_revenue for r in results)
    total_cost = sum(r.total_cost for r in results)
    total_net_contribution = sum(r.net_contribution for r in results)

    # 统计盈亏科室数量
    profitable_count = sum(1 for r in results if r.net_contribution > 0)
    loss_count = sum(1 for r in results if r.net_contribution < 0)
    break_even_count = sum(1 for r in results if r.net_contribution == 0)

    # 全院净利率
    overall_margin = 0.0
    if total_revenue > 0:
        overall_margin = (total_net_contribution / total_revenue) * 100

    # 排行
    sorted_by_net = sorted(results, key=lambda x: x.net_contribution, reverse=True)
    top_depts = sorted_by_net[:3]
    bottom_depts = sorted_by_net[-3:] if len(sorted_by_net) > 3 else sorted_by_net

    return SummaryReportData(
        total_departments=len(results),
        total_revenue=total_revenue,
        total_cost=total_cost,
        total_net_contribution=total_net_contribution,
        overall_margin=overall_margin,
        profitable_dept_count=profitable_count,
        loss_dept_count=loss_count,
        break_even_dept_count=break_even_count,
        top_depts=top_depts,
        bottom_depts=bottom_depts,
        all_results=sorted_by_net,
    )


def generate_ranking_explanation(summary_data: SummaryReportData) -> RankingExplanation:
    """
    生成排行说明文字

    Args:
        summary_data: 汇总报告数据

    Returns:
        RankingExplanation 对象
    """
    if not summary_data.all_results:
        return RankingExplanation(
            title="科室净贡献度排行",
            content="暂无科室数据",
            depts=[]
        )

    lines = []

    # TOP 科室表扬
    if summary_data.top_depts:
        lines.append("### 净贡献度 TOP 科室表扬")
        lines.append("")
        for i, dept in enumerate(summary_data.top_depts, 1):
            margin_pct = f"{dept.net_margin:.1f}%" if dept.net_margin else "N/A"
            lines.append(
                f"{i}. **{dept.dept_name}**：净贡献度 {dept.net_contribution:,.2f} 元，"
                f"净利率 {margin_pct}，总收入 {dept.total_revenue:,.2f} 元"
            )
        lines.append("")

    # 末尾科室关注
    if summary_data.bottom_depts:
        lines.append("### 需重点关注科室")
        lines.append("")
        for i, dept in enumerate(summary_data.bottom_depts, 1):
            margin_pct = f"{dept.net_margin:.1f}%" if dept.net_margin else "N/A"
            trend_desc = ""
            if dept.net_contribution_trend:
                trend_desc = f"（趋势：{dept.net_contribution_trend} {dept.trend_change_pct:+.1f}%）"

            lines.append(
                f"{i}. **{dept.dept_name}**：净贡献度 {dept.net_contribution:,.2f} 元，"
                f"净利率 {margin_pct}{trend_desc}，总收入 {dept.total_revenue:,.2f} 元"
            )
        lines.append("")

    # 全院汇总
    lines.append("### 全院经营概览")
    lines.append("")
    lines.append(
        f"- 参与统计科室：{summary_data.total_departments} 个"
    )
    lines.append(
        f"- 盈利科室：{summary_data.profitable_dept_count} 个"
    )
    lines.append(
        f"- 亏损科室：{summary_data.loss_dept_count} 个"
    )
    lines.append(
        f"- 盈亏平衡科室：{summary_data.break_even_dept_count} 个"
    )
    lines.append("")

    return RankingExplanation(
        title="科室净贡献度排行",
        content="\n".join(lines),
        depts=summary_data.top_depts + summary_data.bottom_depts
    )


def generate_trend_analysis(
    all_depts_contribution: dict[str, NetContributionResult]
) -> TrendAnalysis:
    """
    生成趋势分析文字

    Args:
        all_depts_contribution: 科室净贡献度结果字典

    Returns:
        TrendAnalysis 对象
    """
    if not all_depts_contribution:
        return TrendAnalysis(
            improving_depts=[],
            declining_depts=[],
            stable_depts=[],
            overall_trend="暂无数据"
        )

    results = list(all_depts_contribution.values())

    # 分类
    improving = [r for r in results if r.net_contribution_trend == "上升"]
    declining = [r for r in results if r.net_contribution_trend == "下降"]
    stable = [r for r in results if r.net_contribution_trend == "持平"]

    # 判断整体趋势
    if not improving and not declining and not stable:
        overall_trend = "暂无趋势数据"
    elif len(improving) > len(declining) * 2:
        overall_trend = "整体向好"
    elif len(declining) > len(improving) * 2:
        overall_trend = "整体下滑"
    elif len(improving) > len(declining):
        overall_trend = "稳中有升"
    elif len(declining) > len(improving):
        overall_trend = "稳中有降"
    else:
        overall_trend = "整体平稳"

    return TrendAnalysis(
        improving_depts=improving,
        declining_depts=declining,
        stable_depts=stable,
        overall_trend=overall_trend
    )


def format_trend_analysis_text(trend_analysis: TrendAnalysis) -> str:
    """
    格式化趋势分析为文本

    Args:
        trend_analysis: 趋势分析对象

    Returns:
        格式化后的文本
    """
    lines = []

    lines.append("### 趋势分析")
    lines.append("")
    lines.append(f"**整体趋势**：{trend_analysis.overall_trend}")
    lines.append("")

    if trend_analysis.improving_depts:
        lines.append("#### 趋势上升科室")
        lines.append("")
        for dept in trend_analysis.improving_depts:
            lines.append(
                f"- {dept.dept_name}：{dept.trend_change_pct:+.1f}%"
            )
        lines.append("")

    if trend_analysis.declining_depts:
        lines.append("#### 趋势下降科室")
        lines.append("")
        for dept in trend_analysis.declining_depts:
            lines.append(
                f"- {dept.dept_name}：{dept.trend_change_pct:+.1f}%"
            )
        lines.append("")

    if trend_analysis.stable_depts:
        lines.append("#### 趋势持平科室")
        lines.append("")
        for dept in trend_analysis.stable_depts:
            lines.append(
                f"- {dept.dept_name}"
            )
        lines.append("")

    return "\n".join(lines)


def generate_investment_recommendation(
    all_depts_contribution: dict[str, NetContributionResult]
) -> InvestmentRecommendation:
    """
    生成投资建议

    Args:
        all_depts_contribution: 科室净贡献度结果字典

    Returns:
        InvestmentRecommendation 对象
    """
    if not all_depts_contribution:
        return InvestmentRecommendation(
            invest_recommendations=[],
            optimize_recommendations=[],
            watch_recommendations=[]
        )

    results = list(all_depts_contribution.values())

    # 建议加大投入的科室：净贡献度高、趋势上升、毛利率高
    invest_candidates = [
        r for r in results
        if r.net_contribution > 0
        and r.net_margin > 10
        and r.net_contribution_trend in ("上升", "")
    ]

    # 建议降本增效的科室：净贡献度为负或很低、趋势下降
    optimize_candidates = [
        r for r in results
        if r.net_contribution < 0
        or (r.net_margin < 5 and r.net_contribution_trend == "下降")
    ]

    # 需要关注的科室：盈亏平衡附近徘徊
    watch_candidates = [
        r for r in results
        if -10000 <= r.net_contribution <= 10000
        and r.net_contribution != 0
    ]

    # 按净贡献度排序
    invest_recommendations = sorted(
        invest_candidates,
        key=lambda x: x.net_contribution,
        reverse=True
    )[:5]

    optimize_recommendations = sorted(
        optimize_candidates,
        key=lambda x: x.net_contribution
    )[:5]

    watch_recommendations = sorted(
        watch_candidates,
        key=lambda x: abs(x.net_contribution)
    )[:5]

    return InvestmentRecommendation(
        invest_recommendations=invest_recommendations,
        optimize_recommendations=optimize_recommendations,
        watch_recommendations=watch_recommendations
    )


def format_investment_recommendation_text(
    recommendation: InvestmentRecommendation
) -> str:
    """
    格式化投资建议为文本

    Args:
        recommendation: 投资建议对象

    Returns:
        格式化后的文本
    """
    lines = []

    lines.append("### 资源配置建议")
    lines.append("")

    if recommendation.invest_recommendations:
        lines.append("#### 建议加大投入科室")
        lines.append("")
        lines.append("以下科室经营状况良好，建议适度增加资源配置：")
        lines.append("")
        for dept in recommendation.invest_recommendations:
            per_bed = dept.net_contribution / dept.beds if dept.beds > 0 else 0
            per_staff = dept.net_contribution / dept.staff_count if dept.staff_count > 0 else 0
            lines.append(
                f"- **{dept.dept_name}**：净贡献度 {dept.net_contribution:,.2f} 元，"
                f"每床位 {per_bed:,.2f} 元，每人 {per_staff:,.2f} 元"
            )
        lines.append("")

    if recommendation.optimize_recommendations:
        lines.append("#### 建议降本增效科室")
        lines.append("")
        lines.append("以下科室需要加强成本控制，优化经营：")
        lines.append("")
        for dept in recommendation.optimize_recommendations:
            lines.append(
                f"- **{dept.dept_name}**：净贡献度 {dept.net_contribution:,.2f} 元，"
                f"净利率 {dept.net_margin:.1f}%"
            )
        lines.append("")

    if recommendation.watch_recommendations:
        lines.append("#### 需要持续关注科室")
        lines.append("")
        lines.append("以下科室处于盈亏平衡附近，需持续监控：")
        lines.append("")
        for dept in recommendation.watch_recommendations:
            lines.append(
                f"- **{dept.dept_name}**：净贡献度 {dept.net_contribution:,.2f} 元"
            )
        lines.append("")

    return "\n".join(lines)


def generate_summary_report(
    all_depts_contribution: dict[str, NetContributionResult],
    data_period: str = "",
    include_llm_text: bool = False,
    stream_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    生成全院科室横向对比汇总报告

    Args:
        all_depts_contribution: 科室净贡献度结果字典
        data_period: 数据区间说明
        include_llm_text: 是否包含LLM生成的叙述文本
        stream_callback: 流式输出回调函数（LLM文本输出时调用）

    Returns:
        汇总报告文本
    """
    # 构建汇总数据
    summary_data = build_summary_data(all_depts_contribution)

    if not summary_data.all_results:
        return "# 科室净贡献度汇总报告\n\n暂无科室数据"

    lines = []

    # 标题
    lines.append("# 科室净贡献度汇总报告")
    lines.append("")
    lines.append(f"**生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    if data_period:
        lines.append(f"**数据区间**：{data_period}")
    lines.append("")

    # 全院经营概览
    lines.append("## 全院经营概览")
    lines.append("")
    lines.append(
        f"- 参与统计科室：{summary_data.total_departments} 个"
    )
    lines.append(
        f"- 全院总收入：{summary_data.total_revenue:,.2f} 元"
    )
    lines.append(
        f"- 全院总成本：{summary_data.total_cost:,.2f} 元"
    )
    lines.append(
        f"- 全院净贡献度：{summary_data.total_net_contribution:,.2f} 元"
    )
    lines.append(
        f"- 全院净利率：{summary_data.overall_margin:.1f}%"
    )
    lines.append("")
    lines.append(
        f"- 盈利科室：{summary_data.profitable_dept_count} 个 "
        f"（{(summary_data.profitable_dept_count / summary_data.total_departments * 100):.1f}%）"
    )
    lines.append(
        f"- 亏损科室：{summary_data.loss_dept_count} 个 "
        f"（{(summary_data.loss_dept_count / summary_data.total_departments * 100):.1f}%）"
    )
    lines.append(
        f"- 盈亏平衡科室：{summary_data.break_even_dept_count} 个"
    )
    lines.append("")

    # 排行说明
    ranking_explanation = generate_ranking_explanation(summary_data)
    lines.append(f"## {ranking_explanation.title}")
    lines.append("")
    lines.append(ranking_explanation.content)

    # 趋势分析
    trend_analysis = generate_trend_analysis(all_depts_contribution)
    lines.append(format_trend_analysis_text(trend_analysis))

    # 投资建议
    recommendation = generate_investment_recommendation(all_depts_contribution)
    lines.append(format_investment_recommendation_text(recommendation))

    # 汇总排行表
    lines.append("## 科室净贡献度排行汇总表")
    lines.append("")
    lines.append("| 排行 | 科室 | 总收入 | 总成本 | 净贡献度 | 净利率 | 趋势 |")
    lines.append("|------|------|--------|--------|----------|--------|------|")
    for dept in summary_data.all_results:
        trend = f"{dept.net_contribution_trend} {dept.trend_change_pct:+.1f}%" if dept.net_contribution_trend else "-"
        lines.append(
            f"| {dept.rank} | {dept.dept_name} | "
            f"{dept.total_revenue:,.0f} | {dept.total_cost:,.0f} | "
            f"{dept.net_contribution:,.0f} | {dept.net_margin:.1f}% | {trend} |"
        )
    lines.append("")

    # LLM叙述文本（可选）
    if include_llm_text:
        lines.append("---")
        lines.append("")
        lines.append("## AI 经营分析总结")
        lines.append("")

        # 构建LLM prompt
        llm_prompt = _build_summary_llm_prompt(summary_data, trend_analysis, recommendation)

        # 如果有stream_callback，使用它输出
        if stream_callback:
            stream_callback(llm_prompt)
        else:
            # 生成模拟文本
            mock_text = _generate_mock_summary_text(summary_data, trend_analysis, recommendation)
            lines.append(mock_text)

    return "\n".join(lines)


def _build_summary_llm_prompt(
    summary_data: SummaryReportData,
    trend_analysis: TrendAnalysis,
    recommendation: InvestmentRecommendation,
) -> str:
    """
    构建LLM汇总报告prompt

    Args:
        summary_data: 汇总报告数据
        trend_analysis: 趋势分析
        recommendation: 投资建议

    Returns:
        prompt字符串
    """
    # 获取TOP3和BOTTOM3科室信息
    top_info = []
    for dept in summary_data.top_depts[:3]:
        top_info.append(
            f"- {dept.dept_name}：净贡献度{dept.net_contribution:,.0f}元，净利率{dept.net_margin:.1f}%"
        )

    bottom_info = []
    for dept in summary_data.bottom_depts[:3]:
        bottom_info.append(
            f"- {dept.dept_name}：净贡献度{dept.net_contribution:,.0f}元，净利率{dept.net_margin:.1f}%"
        )

    improving_info = [d.dept_name for d in trend_analysis.improving_depts]
    declining_info = [d.dept_name for d in trend_analysis.declining_depts]

    prompt = f"""请为这家医院生成一份全院科室经营分析的AI总结报告。

## 全院经营数据
- 参与统计科室：{summary_data.total_departments}个
- 全院总收入：{summary_data.total_revenue:,.0f}元
- 全院总成本：{summary_data.total_cost:,.0f}元
- 全院净贡献度：{summary_data.total_net_contribution:,.0f}元
- 全院净利率：{summary_data.overall_margin:.1f}%
- 盈利科室：{summary_data.profitable_dept_count}个
- 亏损科室：{summary_data.loss_dept_count}个

## TOP3科室（净贡献度最高）
{chr(10).join(top_info)}

## 需关注科室（净贡献度最低）
{chr(10).join(bottom_info)}

## 趋势分析
- 整体趋势：{trend_analysis.overall_trend}
- 趋势上升科室：{', '.join(improving_info) if improving_info else '无'}
- 趋势下降科室：{', '.join(declining_info) if declining_info else '无'}

## 投资建议
建议加大投入：{', '.join([d.dept_name for d in recommendation.invest_recommendations]) if recommendation.invest_recommendations else '无'}
建议降本增效：{', '.join([d.dept_name for d in recommendation.optimize_recommendations]) if recommendation.optimize_recommendations else '无'}

请生成约300字的专业分析报告，包含：
1. 全院整体经营评价
2. 主要成绩和问题
3. 重点科室分析
4. 改进建议

报告语言要求：
- 使用专业但易懂的中文
- 避免使用"法庭/审判/控方/辩方"等不符合医院实务的隐喻
- 重点关注数据呈现和客观分析
"""
    return prompt


def _generate_mock_summary_text(
    summary_data: SummaryReportData,
    trend_analysis: TrendAnalysis,
    recommendation: InvestmentRecommendation,
) -> str:
    """
    生成模拟的汇总报告文本（用于无API KEY或测试模式）

    Args:
        summary_data: 汇总报告数据
        trend_analysis: 趋势分析
        recommendation: 投资建议

    Returns:
        模拟文本
    """
    lines = []

    # 整体评价
    if summary_data.overall_margin > 10:
        overall_status = "整体经营状况良好"
    elif summary_data.overall_margin > 0:
        overall_status = "整体经营处于盈利状态"
    elif summary_data.overall_margin == 0:
        overall_status = "整体经营处于盈亏平衡"
    else:
        overall_status = "整体经营面临挑战，需要重点关注"

    lines.append("### 一、全院整体经营评价")
    lines.append("")
    lines.append(
        f"本期全院{summary_data.total_departments}个科室合计实现总收入"
        f"{summary_data.total_revenue:,.0f}元，总成本{summary_data.total_cost:,.0f}元，"
        f"净贡献度{summary_data.total_net_contribution:,.0f}元，净利率{summary_data.overall_margin:.1f}%。"
        f"{overall_status}。"
    )
    lines.append("")

    # 主要成绩
    lines.append("### 二、主要成绩")
    lines.append("")
    if summary_data.top_depts:
        top_dept = summary_data.top_depts[0]
        lines.append(
            f"1. {top_dept.dept_name}表现突出，净贡献度达{top_dept.net_contribution:,.0f}元，"
            f"净利率{top_dept.net_margin:.1f}%，为全院经营做出重要贡献"
        )
    lines.append(
        f"2. 全院{summary_data.profitable_dept_count}个科室保持盈利，占比"
        f"{(summary_data.profitable_dept_count / summary_data.total_departments * 100):.1f}%"
    )
    if trend_analysis.improving_depts:
        lines.append(
            f"3. {len(trend_analysis.improving_depts)}个科室趋势向好："
            f"{', '.join([d.dept_name for d in trend_analysis.improving_depts[:3]])}"
        )
    lines.append("")

    # 主要问题
    lines.append("### 三、主要问题")
    lines.append("")
    if summary_data.loss_dept_count > 0:
        lines.append(
            f"1. 全院{summary_data.loss_dept_count}个科室处于亏损状态，需重点关注降本增效"
        )
    if summary_data.bottom_depts:
        bottom_dept = summary_data.bottom_depts[0]
        lines.append(
            f"2. {bottom_dept.dept_name}净贡献度为{bottom_dept.net_contribution:,.0f}元，"
            f"净利率{bottom_dept.net_margin:.1f}%，经营压力较大"
        )
    if trend_analysis.declining_depts:
        lines.append(
            f"3. {len(trend_analysis.declining_depts)}个科室趋势下滑："
            f"{', '.join([d.dept_name for d in trend_analysis.declining_depts[:3]])}"
        )
    lines.append("")

    # 改进建议
    lines.append("### 四、改进建议")
    lines.append("")
    if recommendation.invest_recommendations:
        lines.append(
            f"1. 建议对{', '.join([d.dept_name for d in recommendation.invest_recommendations[:3]])}等科室"
            f"适度加大资源投入，发挥其优势"
        )
    if recommendation.optimize_recommendations:
        lines.append(
            f"2. 建议对{', '.join([d.dept_name for d in recommendation.optimize_recommendations[:3]])}等科室"
            f"加强成本控制，优化经营"
        )
    lines.append("3. 持续监控科室净贡献度变化，及时调整资源配置策略")
    lines.append("")

    lines.append("---")
    lines.append("（注：此为AI模拟报告，仅供测试使用。配置真实的OPENAI_API_KEY后可生成真实AI报告）")

    return "\n".join(lines)


def generate_summary_report_to_file(
    all_depts_contribution: dict[str, NetContributionResult],
    output_filepath: str,
    data_period: str = "",
    include_llm_text: bool = False,
) -> None:
    """
    生成汇总报告并保存到文件

    Args:
        all_depts_contribution: 科室净贡献度结果字典
        output_filepath: 输出文件路径
        data_period: 数据区间说明
        include_llm_text: 是否包含LLM生成的叙述文本
    """
    report = generate_summary_report(
        all_depts_contribution=all_depts_contribution,
        data_period=data_period,
        include_llm_text=include_llm_text,
    )

    with open(output_filepath, "w", encoding="utf-8") as f:
        f.write(report)


def get_summary_statistics(
    all_depts_contribution: dict[str, NetContributionResult]
) -> dict:
    """
    获取汇总统计数据（用于API返回）

    Args:
        all_depts_contribution: 科室净贡献度结果字典

    Returns:
        统计信息字典
    """
    if not all_depts_contribution:
        return {
            "total_departments": 0,
            "total_revenue": 0.0,
            "total_cost": 0.0,
            "total_net_contribution": 0.0,
            "overall_margin": 0.0,
            "profitable_count": 0,
            "loss_count": 0,
        }

    results = list(all_depts_contribution.values())
    total_revenue = sum(r.total_revenue for r in results)
    total_cost = sum(r.total_cost for r in results)
    total_net_contribution = sum(r.net_contribution for r in results)

    overall_margin = 0.0
    if total_revenue > 0:
        overall_margin = (total_net_contribution / total_revenue) * 100

    return {
        "total_departments": len(results),
        "total_revenue": round(total_revenue, 2),
        "total_cost": round(total_cost, 2),
        "total_net_contribution": round(total_net_contribution, 2),
        "overall_margin": round(overall_margin, 2),
        "profitable_count": sum(1 for r in results if r.net_contribution > 0),
        "loss_count": sum(1 for r in results if r.net_contribution < 0),
        "break_even_count": sum(1 for r in results if r.net_contribution == 0),
    }
