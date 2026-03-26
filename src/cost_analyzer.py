"""
科室净贡献度排行系统 - 成本分类分析模块

实现各科室成本结构分析、成本异常检测、成本效率比计算等功能。
"""

from dataclasses import dataclass, field
from typing import Optional

from .models import DepartmentCostSummary


@dataclass
class CostStructureAnalysis:
    """成本结构分析结果"""
    dept_id: str
    dept_name: str
    total_cost: float = 0.0
    category_breakdown: dict = field(default_factory=dict)  # 分类名称 -> (金额, 百分比)
    top_categories: list = field(default_factory=list)      # Top3分类 [(分类, 金额, 百分比)]
    concentration_ratio: float = 0.0  # 集中度（Top3占总成本比例）
    cost_per_bed: float = 0.0        # 每床位成本
    cost_per_staff: float = 0.0       # 每人成本


@dataclass
class CostGrowthAnalysis:
    """成本增长分析结果"""
    dept_id: str
    dept_name: str
    current_period: str = ""
    previous_period: str = ""
    current_cost: float = 0.0
    previous_cost: float = 0.0
    growth_amount: float = 0.0
    growth_rate: float = 0.0  # 百分比
    trend: str = ""  # 上升/下降/持平


@dataclass
class CostAnomaly:
    """成本异常信息"""
    dept_id: str
    dept_name: str
    anomaly_type: str = ""  # 异常类型：cost_spike/rapid_growth/high_cost
    description: str = ""
    current_cost: float = 0.0
    previous_cost: float = 0.0
    growth_rate: float = 0.0
    threshold: float = 0.0  # 触发异常的阈值
    severity: str = ""  # 严重程度：low/medium/high


@dataclass
class CostEfficiencyAnalysis:
    """成本效率分析结果"""
    dept_id: str
    dept_name: str
    cost_per_bed: float = 0.0
    cost_per_staff: float = 0.0
    cost_per_revenue: float = 0.0  # 成本收入比
    labor_cost_ratio: float = 0.0   # 人力成本占比
    material_cost_ratio: float = 0.0  # 耗材成本占比
    equipment_cost_ratio: float = 0.0  # 设备折旧占比
    is_high_efficiency: bool = False  # 是否高效科室


def analyze_cost_structure(
    dept_cost_summary: dict[str, DepartmentCostSummary]
) -> dict[str, CostStructureAnalysis]:
    """
    分析各科室成本结构

    Args:
        dept_cost_summary: 科室成本汇总字典

    Returns:
        以 dept_id 为键的成本结构分析结果字典
    """
    results: dict[str, CostStructureAnalysis] = {}

    for dept_id, summary in dept_cost_summary.items():
        total = summary.total_cost
        if total <= 0:
            continue

        # 计算各分类占比
        category_breakdown: dict[str, tuple[float, float]] = {}
        for category, amount in summary.cost_by_category.items():
            percentage = (amount / total) * 100
            category_breakdown[category] = (amount, percentage)

        # 排序获取Top3
        sorted_categories = sorted(
            summary.cost_by_category.items(),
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

        # 计算集中度（Top3占总成本比例）
        top3_amount = sum(amt for _, amt in sorted_categories[:3])
        concentration_ratio = (top3_amount / total) * 100

        results[dept_id] = CostStructureAnalysis(
            dept_id=dept_id,
            dept_name=summary.dept_name,
            total_cost=total,
            category_breakdown=category_breakdown,
            top_categories=top_categories,
            concentration_ratio=concentration_ratio,
            cost_per_bed=summary.cost_per_bed,
            cost_per_staff=summary.cost_per_staff
        )

    return results


def calculate_cost_growth(
    dept_cost_summary: dict[str, DepartmentCostSummary],
    previous_summary: Optional[dict[str, DepartmentCostSummary]] = None
) -> dict[str, CostGrowthAnalysis]:
    """
    计算成本增长趋势

    Args:
        dept_cost_summary: 本期科室成本汇总字典
        previous_summary: 上期科室成本汇总字典（可选）

    Returns:
        以 dept_id 为键的成本增长分析结果字典
    """
    results: dict[str, CostGrowthAnalysis] = {}

    if previous_summary is None:
        return results

    for dept_id, summary in dept_cost_summary.items():
        prev_summary = previous_summary.get(dept_id)
        if prev_summary is None:
            continue

        current_cost = summary.total_cost
        previous_cost = prev_summary.total_cost
        growth_amount = current_cost - previous_cost

        growth_rate = 0.0
        if previous_cost > 0:
            growth_rate = (growth_amount / previous_cost) * 100

        # 判断趋势
        if growth_rate > 5:
            trend = "上升"
        elif growth_rate < -5:
            trend = "下降"
        else:
            trend = "持平"

        results[dept_id] = CostGrowthAnalysis(
            dept_id=dept_id,
            dept_name=summary.dept_name,
            current_period="本期",
            previous_period="上期",
            current_cost=current_cost,
            previous_cost=previous_cost,
            growth_amount=growth_amount,
            growth_rate=round(growth_rate, 2),
            trend=trend
        )

    return results


def detect_cost_anomalies(
    dept_cost_summary: dict[str, DepartmentCostSummary],
    previous_summary: Optional[dict[str, DepartmentCostSummary]] = None,
    threshold: float = 20.0
) -> dict[str, list[CostAnomaly]]:
    """
    检测成本异常科室（环比增幅超过阈值的科室）

    Args:
        dept_cost_summary: 本期科室成本汇总字典
        previous_summary: 上期科室成本汇总字典（可选）
        threshold: 增长阈值百分比，默认20%

    Returns:
        以 dept_id 为键的异常列表字典
    """
    results: dict[str, list[CostAnomaly]] = {}

    if previous_summary is None:
        return results

    for dept_id, summary in dept_cost_summary.items():
        prev_summary = previous_summary.get(dept_id)
        if prev_summary is None:
            continue

        anomalies: list[CostAnomaly] = []

        current_cost = summary.total_cost
        previous_cost = prev_summary.total_cost

        if previous_cost > 0:
            growth_rate = ((current_cost - previous_cost) / previous_cost) * 100

            # 检测成本快速增长
            if growth_rate > threshold:
                severity = "low"
                if growth_rate > threshold * 2:
                    severity = "high"
                elif growth_rate > threshold * 1.5:
                    severity = "medium"

                anomaly = CostAnomaly(
                    dept_id=dept_id,
                    dept_name=summary.dept_name,
                    anomaly_type="cost_spike",
                    description=f"成本环比增长 {growth_rate:.1f}%，超过 {threshold}% 阈值",
                    current_cost=current_cost,
                    previous_cost=previous_cost,
                    growth_rate=round(growth_rate, 2),
                    threshold=threshold,
                    severity=severity
                )
                anomalies.append(anomaly)

            # 检测单个成本分类异常
            for category, current_amount in summary.cost_by_category.items():
                prev_amount = prev_summary.cost_by_category.get(category, 0.0)
                if prev_amount > 0:
                    cat_growth = ((current_amount - prev_amount) / prev_amount) * 100
                    if cat_growth > threshold * 1.5:  # 单项增幅更敏感
                        severity = "medium" if cat_growth < threshold * 2 else "high"
                        anomaly = CostAnomaly(
                            dept_id=dept_id,
                            dept_name=summary.dept_name,
                            anomaly_type="rapid_growth",
                            description=f"【{category}】环比增长 {cat_growth:.1f}%，超过 {threshold * 1.5}% 阈值",
                            current_cost=current_amount,
                            previous_cost=prev_amount,
                            growth_rate=round(cat_growth, 2),
                            threshold=threshold * 1.5,
                            severity=severity
                        )
                        anomalies.append(anomaly)

        # 检测极高成本科室（全院平均的1.5倍以上）
        all_costs = [s.total_cost for s in dept_cost_summary.values()]
        if all_costs:
            avg_cost = sum(all_costs) / len(all_costs)
            if current_cost > avg_cost * 1.5:
                anomaly = CostAnomaly(
                    dept_id=dept_id,
                    dept_name=summary.dept_name,
                    anomaly_type="high_cost",
                    description=f"成本 {current_cost:.0f} 元，超过全院平均 {avg_cost:.0f} 元的1.5倍",
                    current_cost=current_cost,
                    previous_cost=previous_cost,
                    growth_rate=0.0,
                    threshold=avg_cost * 1.5,
                    severity="medium"
                )
                anomalies.append(anomaly)

        if anomalies:
            results[dept_id] = anomalies

    return results


def analyze_cost_efficiency(
    dept_cost_summary: dict[str, DepartmentCostSummary],
    dept_revenue: Optional[dict[str, float]] = None
) -> dict[str, CostEfficiencyAnalysis]:
    """
    分析成本效率（每床位成本、每人成本、成本收入比等）

    Args:
        dept_cost_summary: 科室成本汇总字典
        dept_revenue: 科室收入字典（可选），用于计算成本收入比

    Returns:
        以 dept_id 为键的成本效率分析结果字典
    """
    results: dict[str, CostEfficiencyAnalysis] = {}

    # 计算全院平均值（用于判断高效与否）
    # 使用简单平均：各科室 cost_per_bed / cost_per_staff 的平均
    cost_per_bed_values = [s.cost_per_bed for s in dept_cost_summary.values() if s.cost_per_bed > 0]
    cost_per_staff_values = [s.cost_per_staff for s in dept_cost_summary.values() if s.cost_per_staff > 0]

    avg_cost_per_bed = sum(cost_per_bed_values) / len(cost_per_bed_values) if cost_per_bed_values else 0.0
    avg_cost_per_staff = sum(cost_per_staff_values) / len(cost_per_staff_values) if cost_per_staff_values else 0.0

    for dept_id, summary in dept_cost_summary.items():
        total = summary.total_cost
        if total <= 0:
            continue

        # 人力成本占比
        labor_cost = summary.cost_by_category.get("人力成本", 0.0)
        labor_cost_ratio = (labor_cost / total) * 100 if total > 0 else 0.0

        # 耗材成本占比
        material_cost = summary.cost_by_category.get("药品耗材", 0.0)
        material_cost_ratio = (material_cost / total) * 100 if total > 0 else 0.0

        # 设备折旧占比
        equipment_cost = summary.cost_by_category.get("设备折旧", 0.0)
        equipment_cost_ratio = (equipment_cost / total) * 100 if total > 0 else 0.0

        # 成本收入比
        cost_per_revenue = 0.0
        if dept_revenue and dept_id in dept_revenue and dept_revenue[dept_id] > 0:
            cost_per_revenue = total / dept_revenue[dept_id]

        # 判断是否高效（成本低于平均）
        is_high_efficiency = (
            (summary.cost_per_bed > 0 and summary.cost_per_bed < avg_cost_per_bed) or
            (summary.cost_per_staff > 0 and summary.cost_per_staff < avg_cost_per_staff)
        )

        results[dept_id] = CostEfficiencyAnalysis(
            dept_id=dept_id,
            dept_name=summary.dept_name,
            cost_per_bed=summary.cost_per_bed,
            cost_per_staff=summary.cost_per_staff,
            cost_per_revenue=cost_per_revenue,
            labor_cost_ratio=labor_cost_ratio,
            material_cost_ratio=material_cost_ratio,
            equipment_cost_ratio=equipment_cost_ratio,
            is_high_efficiency=is_high_efficiency
        )

    return results


def get_cost_summary_stats(
    dept_cost_summary: dict[str, DepartmentCostSummary]
) -> dict[str, dict]:
    """
    获取成本汇总统计信息

    Args:
        dept_cost_summary: 科室成本汇总字典

    Returns:
        包含各项统计指标的字典
    """
    if not dept_cost_summary:
        return {}

    costs = [s.total_cost for s in dept_cost_summary.values()]

    total_cost = sum(costs)
    avg_cost = total_cost / len(costs) if costs else 0
    max_cost = max(costs) if costs else 0
    min_cost = min(costs) if costs else 0

    # 按成本排序
    sorted_by_cost = sorted(
        dept_cost_summary.items(),
        key=lambda x: x[1].total_cost,
        reverse=True
    )

    top_dept = sorted_by_cost[0][1].dept_name if sorted_by_cost else ""
    bottom_dept = sorted_by_cost[-1][1].dept_name if sorted_by_cost else ""

    # 各分类成本汇总
    category_totals: dict[str, float] = {}
    for summary in dept_cost_summary.values():
        for cat, amount in summary.cost_by_category.items():
            category_totals[cat] = category_totals.get(cat, 0.0) + amount

    return {
        "total_cost": total_cost,
        "avg_cost": avg_cost,
        "max_cost": max_cost,
        "min_cost": min_cost,
        "dept_count": len(dept_cost_summary),
        "top_department": top_dept,
        "bottom_department": bottom_dept,
        "cost_range": max_cost - min_cost,
        "category_totals": category_totals
    }


def format_cost_analysis_text(
    analysis: CostStructureAnalysis
) -> str:
    """
    格式化成本结构分析为文本

    Args:
        analysis: 成本结构分析结果

    Returns:
        格式化的文本描述
    """
    lines = [
        f"科室: {analysis.dept_name}",
        f"总成本: {analysis.total_cost:,.2f} 元",
        "",
        "成本结构:",
    ]

    for category, (amount, percentage) in sorted(
        analysis.category_breakdown.items(),
        key=lambda x: x[1][0],
        reverse=True
    ):
        lines.append(f"  {category}: {amount:,.2f} 元 ({percentage:.1f}%)")

    if analysis.top_categories:
        lines.append("")
        lines.append("Top3成本分类:")
        for i, cat_info in enumerate(analysis.top_categories, 1):
            lines.append(
                f"  {i}. {cat_info['category']}: "
                f"{cat_info['amount']:,.2f} 元 ({cat_info['percentage']:.1f}%)"
            )

    lines.append("")
    lines.append(f"集中度 (Top3): {analysis.concentration_ratio:.1f}%")
    lines.append(f"每床位成本: {analysis.cost_per_bed:,.2f} 元")
    lines.append(f"每人成本: {analysis.cost_per_staff:,.2f} 元")

    return "\n".join(lines)


def format_cost_anomaly_text(
    anomalies: list[CostAnomaly]
) -> str:
    """
    格式化成本异常信息为文本

    Args:
        anomalies: 成本异常列表

    Returns:
        格式化的文本描述
    """
    if not anomalies:
        return "未检测到成本异常"

    lines = ["成本异常预警:"]
    for anomaly in anomalies:
        severity_icon = {
            "low": "⚠️",
            "medium": "⚠️⚠️",
            "high": "🚨"
        }.get(anomaly.severity, "⚠️")

        lines.append("")
        lines.append(f"{severity_icon} {anomaly.dept_name}")
        lines.append(f"   类型: {anomaly.anomaly_type}")
        lines.append(f"   说明: {anomaly.description}")

    return "\n".join(lines)