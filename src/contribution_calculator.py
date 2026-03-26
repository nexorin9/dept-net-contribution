"""
科室净贡献度排行系统 - 净贡献度计算引擎

实现科室净贡献度计算核心逻辑，包括毛利率、净贡献度、标准化指标和排行。
"""

from typing import Optional

from .models import (
    NetContributionResult,
    DepartmentRevenueSummary,
    DepartmentCostSummary,
    AnalysisReport,
)
from .data_loader import (
    load_revenue_data,
    load_cost_data,
    load_department_info,
    aggregate_by_dept as aggregate_revenue_by_dept,
    aggregate_cost_by_dept,
    allocate_management_costs,
)


def calculate_net_contribution(
    dept_revenue_summary: dict[str, DepartmentRevenueSummary],
    dept_cost_summary: dict[str, DepartmentCostSummary],
    dept_info: Optional[dict[str, dict]] = None,
) -> dict[str, NetContributionResult]:
    """
    计算科室净贡献度核心函数

    Args:
        dept_revenue_summary: 科室收入汇总字典
        dept_cost_summary: 科室成本汇总字典
        dept_info: 科室信息字典（可选），包含 beds 和 staff_count

    Returns:
        以 dept_id 为键的净贡献度结果字典
    """
    results: dict[str, NetContributionResult] = {}

    for dept_id in dept_revenue_summary:
        revenue_summary = dept_revenue_summary[dept_id]
        cost_summary = dept_cost_summary.get(
            dept_id,
            DepartmentCostSummary(
                dept_id=dept_id,
                dept_name=revenue_summary.dept_name,
                total_cost=0.0,
                cost_by_category={},
                cost_per_bed=0.0,
                cost_per_staff=0.0,
                management_allocation=0.0,
            ),
        )

        # 获取科室规模信息
        beds = 0
        staff_count = 0
        if dept_info and dept_id in dept_info:
            beds = dept_info[dept_id].get("beds", 0)
            staff_count = dept_info[dept_id].get("staff_count", 0)

        result = NetContributionResult(
            dept_id=dept_id,
            dept_name=revenue_summary.dept_name,
            beds=beds,
            staff_count=staff_count,
            total_revenue=revenue_summary.total_revenue,
            revenue_drug=revenue_summary.revenue_by_category.get("药品收入", 0.0),
            revenue_examination=revenue_summary.revenue_by_category.get("检查收入", 0.0),
            revenue_treatment=revenue_summary.revenue_by_category.get("诊疗收入", 0.0),
            revenue_surgery=revenue_summary.revenue_by_category.get("手术收入", 0.0),
            revenue_other=revenue_summary.revenue_by_category.get("床位收入", 0.0),
        )

        # 计算其他收入（床位收入以外的）
        other_revenue_keys = set(revenue_summary.revenue_by_category.keys()) - {
            "药品收入",
            "检查收入",
            "诊疗收入",
            "手术收入",
            "床位收入",
        }
        for key in other_revenue_keys:
            result.revenue_other += revenue_summary.revenue_by_category[key]

        # 成本数据
        result.total_cost = cost_summary.total_cost
        result.cost_personnel = cost_summary.cost_by_category.get("人力成本", 0.0)
        result.cost_consumable = cost_summary.cost_by_category.get("药品耗材", 0.0)
        result.cost_equipment = cost_summary.cost_by_category.get("设备折旧", 0.0)
        result.cost_management = cost_summary.management_allocation
        result.cost_other = cost_summary.total_cost - (
            result.cost_personnel
            + result.cost_consumable
            + result.cost_equipment
            + result.cost_management
        )

        # 直接成本（不含管理分摊）
        result.direct_cost = (
            result.cost_personnel
            + result.cost_consumable
            + result.cost_equipment
            + result.cost_other
        )

        # 毛贡献度 = 收入 - 直接成本
        result.gross_contribution = result.total_revenue - result.direct_cost

        # 净贡献度 = 收入 - 总成本（含管理分摊）
        result.net_contribution = result.total_revenue - result.total_cost

        # 毛利率 = 毛贡献度 / 收入
        if result.total_revenue > 0:
            result.gross_margin = (result.gross_contribution / result.total_revenue) * 100
            result.net_margin = (result.net_contribution / result.total_revenue) * 100
        else:
            result.gross_margin = 0.0
            result.net_margin = 0.0

        # 标准化指标（每床位/每人）
        if beds > 0:
            result.net_contribution_per_bed = result.net_contribution / beds
        if staff_count > 0:
            result.net_contribution_per_staff = result.net_contribution / staff_count

        results[dept_id] = result

    return results


def calculate_from_files(
    revenue_filepath: str,
    cost_filepath: str,
    department_filepath: str,
) -> dict[str, NetContributionResult]:
    """
    从文件计算净贡献度

    Args:
        revenue_filepath: 收入数据文件路径
        cost_filepath: 成本数据文件路径
        department_filepath: 科室信息文件路径

    Returns:
        以 dept_id 为键的净贡献度结果字典
    """
    # 加载科室信息
    dept_info = load_department_info(department_filepath)

    # 加载收入数据
    revenue_records = load_revenue_data(revenue_filepath)
    dept_revenue_summary = aggregate_revenue_by_dept(revenue_records, dept_info)

    # 加载成本数据
    cost_records = load_cost_data(cost_filepath)
    dept_cost_summary = aggregate_cost_by_dept(cost_records, dept_info)

    # 分摊管理费用（基于收入比例）
    dept_cost_summary = allocate_management_costs(dept_cost_summary, dept_revenue_summary)

    # 计算净贡献度
    return calculate_net_contribution(dept_revenue_summary, dept_cost_summary, dept_info)


def calculate_net_contribution_with_trend(
    dept_revenue_summary: dict[str, DepartmentRevenueSummary],
    dept_cost_summary: dict[str, DepartmentCostSummary],
    previous_results: Optional[dict[str, NetContributionResult]] = None,
    dept_info: Optional[dict[str, dict]] = None,
) -> dict[str, NetContributionResult]:
    """
    计算净贡献度（带趋势分析）

    Args:
        dept_revenue_summary: 科室收入汇总字典
        dept_cost_summary: 科室成本汇总字典
        previous_results: 上一期的净贡献度结果（用于计算趋势）
        dept_info: 科室信息字典

    Returns:
        以 dept_id 为键的净贡献度结果字典
    """
    results = calculate_net_contribution(dept_revenue_summary, dept_cost_summary, dept_info)

    if previous_results:
        for dept_id, result in results.items():
            if dept_id in previous_results:
                prev = previous_results[dept_id]
                if prev.net_contribution != 0:
                    change_pct = (
                        (result.net_contribution - prev.net_contribution)
                        / abs(prev.net_contribution)
                        * 100
                    )
                    result.trend_change_pct = round(change_pct, 2)

                    if change_pct > 5:
                        result.net_contribution_trend = "上升"
                    elif change_pct < -5:
                        result.net_contribution_trend = "下降"
                    else:
                        result.net_contribution_trend = "持平"
                else:
                    result.net_contribution_trend = "持平"
                    result.trend_change_pct = 0.0

    return results


def add_rankings(results: dict[str, NetContributionResult]) -> dict[str, NetContributionResult]:
    """
    为净贡献度结果添加排行

    Args:
        results: 净贡献度结果字典

    Returns:
        添加排行后的净贡献度结果字典
    """
    # 按净贡献度排行
    sorted_by_net = sorted(
        results.values(),
        key=lambda x: x.net_contribution,
        reverse=True,
    )
    for rank, result in enumerate(sorted_by_net, 1):
        result.rank = rank

    # 按每床位净贡献度排行
    sorted_by_per_bed = sorted(
        results.values(),
        key=lambda x: x.net_contribution_per_bed,
        reverse=True,
    )
    for rank, result in enumerate(sorted_by_per_bed, 1):
        result.rank_by_per_bed = rank

    # 按每人净贡献度排行
    sorted_by_per_staff = sorted(
        results.values(),
        key=lambda x: x.net_contribution_per_staff,
        reverse=True,
    )
    for rank, result in enumerate(sorted_by_per_staff, 1):
        result.rank_by_per_staff = rank

    return results


def get_top_and_bottom(
    results: dict[str, NetContributionResult], count: int = 3
) -> tuple[list[NetContributionResult], list[NetContributionResult]]:
    """
    获取排行最高和最低的科室

    Args:
        results: 净贡献度结果字典
        count: 返回的数量

    Returns:
        (最佳科室列表, 需关注科室列表)
    """
    sorted_results = sorted(
        results.values(),
        key=lambda x: x.net_contribution,
        reverse=True,
    )

    return sorted_results[:count], sorted_results[-count:]


def generate_analysis_report(
    results: dict[str, NetContributionResult],
    data_period: str = "",
) -> AnalysisReport:
    """
    生成分析报告

    Args:
        results: 净贡献度结果字典
        data_period: 数据区间

    Returns:
        分析报告对象
    """
    from datetime import datetime

    total_revenue = sum(r.total_revenue for r in results.values())
    total_cost = sum(r.total_cost for r in results.values())
    total_net_contribution = sum(r.net_contribution for r in results.values())

    top_performers, bottom_performers = get_top_and_bottom(results, 3)
    top_performer = top_performers[0].dept_name if top_performers else ""
    bottom_performer = bottom_performers[0].dept_name if bottom_performers else ""

    overall_margin = 0.0
    if total_revenue > 0:
        overall_margin = (total_net_contribution / total_revenue) * 100

    # 添加排行
    results_with_rank = add_rankings(results)

    return AnalysisReport(
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        data_period=data_period,
        total_departments=len(results),
        total_revenue=total_revenue,
        total_cost=total_cost,
        total_net_contribution=total_net_contribution,
        overall_margin=overall_margin,
        dept_results=list(results_with_rank.values()),
        top_performer=top_performer,
        bottom_performer=bottom_performer,
    )


def calculate_standardized_metrics(
    results: dict[str, NetContributionResult],
) -> dict[str, NetContributionResult]:
    """
    计算标准化后的科室规模指标

    基于科室规模（床位数、员工数）计算标准化后的净贡献度。

    Args:
        results: 净贡献度结果字典

    Returns:
        更新后的净贡献度结果字典
    """
    return results