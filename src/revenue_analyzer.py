"""
科室净贡献度排行系统 - 收入分类分析模块

实现各科室收入结构分析、高价值项目识别、收入集中度分析等功能。
"""

from dataclasses import dataclass, field
from typing import Optional

from .models import DepartmentRevenueSummary


@dataclass
class RevenueStructureAnalysis:
    """收入结构分析结果"""
    dept_id: str
    dept_name: str
    total_revenue: float = 0.0
    category_breakdown: dict = field(default_factory=dict)  # 分类名称 -> (金额, 百分比)
    top_categories: list = field(default_factory=list)      # Top3分类 [(分类, 金额, 百分比)]
    concentration_ratio: float = 0.0  # 集中度（Top3占总收入比例）


@dataclass
class RevenueGrowthAnalysis:
    """收入增长分析结果"""
    dept_id: str
    dept_name: str
    current_period: str = ""
    previous_period: str = ""
    current_revenue: float = 0.0
    previous_revenue: float = 0.0
    growth_amount: float = 0.0
    growth_rate: float = 0.0  # 百分比
    trend: str = ""  # 上升/下降/持平


@dataclass
class HighValueProject:
    """高价值收费项目"""
    dept_id: str
    dept_name: str
    category: str
    revenue: float
    margin_share: float  # 占科室总收入百分比
    gross_margin: float = 0.0  # 假设的毛利率（可从外部传入）


@dataclass
class RevenueConcentrationAnalysis:
    """收入集中度分析结果"""
    dept_id: str
    dept_name: str
    top1_category: str = ""
    top1_amount: float = 0.0
    top1_ratio: float = 0.0
    top3_categories: list = field(default_factory=list)  # [(分类, 金额, 百分比)]
    top3_ratio: float = 0.0  # Top3占总收入比例
    is_concentrated: bool = False  # 是否过度集中（Top1>50%或Top3>80%）


def analyze_revenue_structure(
    dept_revenue_summary: dict[str, DepartmentRevenueSummary]
) -> dict[str, RevenueStructureAnalysis]:
    """
    分析各科室收入结构

    Args:
        dept_revenue_summary: 科室收入汇总字典

    Returns:
        以 dept_id 为键的收入结构分析结果字典
    """
    results: dict[str, RevenueStructureAnalysis] = {}

    for dept_id, summary in dept_revenue_summary.items():
        total = summary.total_revenue
        if total <= 0:
            continue

        # 计算各分类占比
        category_breakdown: dict[str, tuple[float, float]] = {}
        for category, amount in summary.revenue_by_category.items():
            percentage = (amount / total) * 100
            category_breakdown[category] = (amount, percentage)

        # 排序获取Top3
        sorted_categories = sorted(
            summary.revenue_by_category.items(),
            key=lambda x: x[1],
            reverse=True
        )
        top_categories = [
            {
                "category": cat,
                "amount": amt,
                "percentage": (amt / total) * 100
            }
            for cat, amt in sorted_categories[:3]
        ]

        # 计算集中度（Top3占总收入比例）
        top3_amount = sum(amt for _, amt in sorted_categories[:3])
        concentration_ratio = (top3_amount / total) * 100

        results[dept_id] = RevenueStructureAnalysis(
            dept_id=dept_id,
            dept_name=summary.dept_name,
            total_revenue=total,
            category_breakdown=category_breakdown,
            top_categories=top_categories,
            concentration_ratio=concentration_ratio
        )

    return results


def calculate_revenue_growth(
    dept_revenue_summary: dict[str, DepartmentRevenueSummary],
    previous_summary: Optional[dict[str, DepartmentRevenueSummary]] = None
) -> dict[str, RevenueGrowthAnalysis]:
    """
    计算收入增长趋势

    Args:
        dept_revenue_summary: 本期科室收入汇总字典
        previous_summary: 上期科室收入汇总字典（可选）

    Returns:
        以 dept_id 为键的收入增长分析结果字典
    """
    results: dict[str, RevenueGrowthAnalysis] = {}

    if previous_summary is None:
        # 无上期数据，返回空结果
        return results

    for dept_id, summary in dept_revenue_summary.items():
        prev_summary = previous_summary.get(dept_id)
        if prev_summary is None:
            continue

        current_revenue = summary.total_revenue
        previous_revenue = prev_summary.total_revenue
        growth_amount = current_revenue - previous_revenue

        growth_rate = 0.0
        if previous_revenue > 0:
            growth_rate = (growth_amount / previous_revenue) * 100

        # 判断趋势
        if growth_rate > 5:
            trend = "上升"
        elif growth_rate < -5:
            trend = "下降"
        else:
            trend = "持平"

        results[dept_id] = RevenueGrowthAnalysis(
            dept_id=dept_id,
            dept_name=summary.dept_name,
            current_period="本期",
            previous_period="上期",
            current_revenue=current_revenue,
            previous_revenue=previous_revenue,
            growth_amount=growth_amount,
            growth_rate=round(growth_rate, 2),
            trend=trend
        )

    return results


def identify_high_value_projects(
    dept_revenue_summary: dict[str, DepartmentRevenueSummary],
    category_margins: Optional[dict[str, float]] = None
) -> dict[str, list[HighValueProject]]:
    """
    识别高价值收费项目（毛利率最高的收费项目）

    Args:
        dept_revenue_summary: 科室收入汇总字典
        category_margins: 各收费项目分类的毛利率字典（可选）
                         如果不提供，使用默认估计值

    Returns:
        以 dept_id 为键的高价值项目列表字典
    """
    # 默认毛利率（根据经验估计）
    default_margins: dict[str, float] = {
        "药品收入": 0.15,      # 药品毛利率较低
        "检查收入": 0.40,      # 检查毛利率中等
        "诊疗收入": 0.55,      # 诊疗毛利率较高
        "手术收入": 0.60,      # 手术毛利率高
        "床位收入": 0.80,      # 床位毛利率很高
        "护理收入": 0.50,      # 护理毛利率中等
        "检验收入": 0.45,      # 检验毛利率中等
        "影像收入": 0.50,      # 影像毛利率中等
        "其他收入": 0.30,      # 其他毛利率一般
    }

    if category_margins is not None:
        default_margins.update(category_margins)

    results: dict[str, list[HighValueProject]] = {}

    for dept_id, summary in dept_revenue_summary.items():
        total = summary.total_revenue
        if total <= 0:
            continue

        high_value_projects: list[HighValueProject] = []

        for category, amount in summary.revenue_by_category.items():
            margin = default_margins.get(category, 0.30)  # 默认30%毛利率
            margin_share = (amount / total) * 100

            high_value_projects.append(HighValueProject(
                dept_id=dept_id,
                dept_name=summary.dept_name,
                category=category,
                revenue=amount,
                margin_share=margin_share,
                gross_margin=margin
            ))

        # 按毛利率排序
        high_value_projects.sort(key=lambda x: x.gross_margin, reverse=True)

        # 只返回毛利率最高的3个
        results[dept_id] = high_value_projects[:3]

    return results


def analyze_revenue_concentration(
    dept_revenue_summary: dict[str, DepartmentRevenueSummary]
) -> dict[str, RevenueConcentrationAnalysis]:
    """
    分析收入集中度

    Args:
        dept_revenue_summary: 科室收入汇总字典

    Returns:
        以 dept_id 为键的收入集中度分析结果字典
    """
    results: dict[str, RevenueConcentrationAnalysis] = {}

    for dept_id, summary in dept_revenue_summary.items():
        total = summary.total_revenue
        if total <= 0:
            continue

        # 排序获取各分类
        sorted_categories = sorted(
            summary.revenue_by_category.items(),
            key=lambda x: x[1],
            reverse=True
        )

        if not sorted_categories:
            continue

        # Top1
        top1_cat, top1_amt = sorted_categories[0]
        top1_ratio = (top1_amt / total) * 100

        # Top3
        top3_categories = []
        top3_amount = 0.0
        for cat, amt in sorted_categories[:3]:
            percentage = (amt / total) * 100
            top3_categories.append({
                "category": cat,
                "amount": amt,
                "percentage": percentage
            })
            top3_amount += amt

        top3_ratio = (top3_amount / total) * 100

        # 判断是否过度集中
        is_concentrated = top1_ratio > 50 or top3_ratio > 80

        results[dept_id] = RevenueConcentrationAnalysis(
            dept_id=dept_id,
            dept_name=summary.dept_name,
            top1_category=top1_cat,
            top1_amount=top1_amt,
            top1_ratio=top1_ratio,
            top3_categories=top3_categories,
            top3_ratio=top3_ratio,
            is_concentrated=is_concentrated
        )

    return results


def get_revenue_summary_stats(
    dept_revenue_summary: dict[str, DepartmentRevenueSummary]
) -> dict[str, dict]:
    """
    获取收入汇总统计信息

    Args:
        dept_revenue_summary: 科室收入汇总字典

    Returns:
        包含各项统计指标的字典
    """
    if not dept_revenue_summary:
        return {}

    revenues = [s.total_revenue for s in dept_revenue_summary.values()]

    total_revenue = sum(revenues)
    avg_revenue = total_revenue / len(revenues) if revenues else 0
    max_revenue = max(revenues) if revenues else 0
    min_revenue = min(revenues) if revenues else 0

    # 按收入排序
    sorted_by_revenue = sorted(
        dept_revenue_summary.items(),
        key=lambda x: x[1].total_revenue,
        reverse=True
    )

    top_dept = sorted_by_revenue[0][1].dept_name if sorted_by_revenue else ""
    bottom_dept = sorted_by_revenue[-1][1].dept_name if sorted_by_revenue else ""

    return {
        "total_revenue": total_revenue,
        "avg_revenue": avg_revenue,
        "max_revenue": max_revenue,
        "min_revenue": min_revenue,
        "dept_count": len(dept_revenue_summary),
        "top_department": top_dept,
        "bottom_department": bottom_dept,
        "revenue_range": max_revenue - min_revenue
    }


def format_revenue_analysis_text(
    analysis: RevenueStructureAnalysis
) -> str:
    """
    格式化收入结构分析为文本

    Args:
        analysis: 收入结构分析结果

    Returns:
        格式化的文本描述
    """
    lines = [
        f"科室: {analysis.dept_name}",
        f"总收入: {analysis.total_revenue:,.2f} 元",
        "",
        "收入结构:",
    ]

    for category, (amount, percentage) in sorted(
        analysis.category_breakdown.items(),
        key=lambda x: x[1][0],
        reverse=True
    ):
        lines.append(f"  {category}: {amount:,.2f} 元 ({percentage:.1f}%)")

    if analysis.top_categories:
        lines.append("")
        lines.append("Top3收入分类:")
        for i, cat_info in enumerate(analysis.top_categories, 1):
            lines.append(
                f"  {i}. {cat_info['category']}: "
                f"{cat_info['amount']:,.2f} 元 ({cat_info['percentage']:.1f}%)"
            )

    lines.append("")
    lines.append(f"集中度 (Top3): {analysis.concentration_ratio:.1f}%")

    return "\n".join(lines)
