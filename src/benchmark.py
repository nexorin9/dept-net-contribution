"""
科室净贡献度排行系统 - 标杆对比模块

实现与行业标杆/标准值的对比功能，帮助评估科室相对表现。
"""

import json
from dataclasses import dataclass, field
from typing import Optional, Literal, Any


@dataclass
class BenchmarkComparison:
    """标杆对比结果"""
    dept_id: str
    dept_name: str
    benchmark_name: str
    dept_type: str = ""

    # 净利率对比
    dept_net_margin: float = 0.0
    benchmark_net_margin: float = 0.0
    net_margin_diff: float = 0.0
    net_margin_status: Literal["above", "below", "at"] = "at"

    # 毛利率对比
    dept_gross_margin: float = 0.0
    benchmark_gross_margin: float = 0.0
    gross_margin_diff: float = 0.0
    gross_margin_status: Literal["above", "below", "at"] = "at"

    # 每床位净贡献度对比
    dept_net_per_bed: float = 0.0
    benchmark_net_per_bed: float = 0.0
    net_per_bed_diff: float = 0.0
    net_per_bed_status: Literal["above", "below", "at"] = "at"

    # 每人净贡献度对比
    dept_net_per_staff: float = 0.0
    benchmark_net_per_staff: float = 0.0
    net_per_staff_diff: float = 0.0
    net_per_staff_status: Literal["above", "below", "at"] = "at"

    # 成本收入比对比
    dept_cost_ratio: float = 0.0
    benchmark_cost_ratio: float = 0.0
    cost_ratio_diff: float = 0.0
    cost_ratio_status: Literal["above", "below", "at"] = "at"

    # 人力成本占比对比
    dept_personnel_ratio: float = 0.0
    benchmark_personnel_ratio: float = 0.0
    personnel_ratio_diff: float = 0.0
    personnel_ratio_status: Literal["above", "below", "at"] = "at"

    # 耗材成本占比对比
    dept_consumable_ratio: float = 0.0
    benchmark_consumable_ratio: float = 0.0
    consumable_ratio_diff: float = 0.0
    consumable_ratio_status: Literal["above", "below", "at"] = "at"

    # 综合评价
    overall_score: float = 0.0  # 0-100分
    strengths: list = field(default_factory=list)
    weaknesses: list = field(default_factory=list)


def load_benchmarks(filepath: str = "templates/benchmarks.json") -> dict:
    """
    加载标杆数据

    Args:
        filepath: 标杆数据文件路径

    Returns:
        标杆数据字典
    """
    import os

    # 如果是相对路径，尝试相对于当前工作目录解析
    if not os.path.isabs(filepath):
        # 尝试直接打开（相对于当前工作目录）
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("benchmarks", {})

        # 尝试相对于 src 目录的父目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(current_dir)
        alt_path = os.path.join(parent_dir, filepath)
        if os.path.exists(alt_path):
            with open(alt_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("benchmarks", {})
    else:
        # 绝对路径
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("benchmarks", {})

    return {}


def get_benchmark_for_dept(
    benchmarks: dict,
    dept_name: str,
    dept_type: str = ""
) -> Optional[dict]:
    """
    获取科室对应的标杆数据

    Args:
        benchmarks: 标杆数据字典
        dept_name: 科室名称
        dept_type: 科室类型（临床/医技/行政）

    Returns:
        匹配的标杆数据，如果没有精确匹配则返回科室类型对应的标杆或全院均值
    """
    # 1. 精确匹配科室名称
    if dept_name in benchmarks:
        return benchmarks[dept_name]

    # 2. 按科室名称模糊匹配
    for name, benchmark in benchmarks.items():
        if name in dept_name or dept_name in name:
            return benchmark

    # 3. 按科室类型匹配
    if dept_type:
        type_key = f"{dept_type}科室"
        if type_key in benchmarks:
            return benchmarks[type_key]

    # 4. 返回全院均值
    if "全院均值" in benchmarks:
        return benchmarks["全院均值"]

    return None


def _get_dept_type_from_benchmark(benchmark: dict) -> str:
    """从标杆数据推断科室类型"""
    return benchmark.get("dept_type", "")


def compare_to_benchmark(
    dept_result: Any,
    benchmark: dict,
    benchmark_name: str = "全院均值"
) -> BenchmarkComparison:
    """
    将科室数据与标杆进行对比

    Args:
        dept_result: 科室净贡献度结果（NetContributionResult对象）
        benchmark: 标杆数据字典
        benchmark_name: 标杆名称

    Returns:
        标杆对比结果
    """
    comparison = BenchmarkComparison(
        dept_id=dept_result.dept_id,
        dept_name=dept_result.dept_name,
        benchmark_name=benchmark_name,
        dept_type=_get_dept_type_from_benchmark(benchmark),
    )

    # 净利率对比
    comparison.dept_net_margin = dept_result.net_margin
    comparison.benchmark_net_margin = benchmark.get("net_margin", 0.0)
    comparison.net_margin_diff = comparison.dept_net_margin - comparison.benchmark_net_margin
    comparison.net_margin_status = _get_status(
        comparison.dept_net_margin,
        comparison.benchmark_net_margin,
        lower_is_better=False
    )

    # 毛利率对比
    comparison.dept_gross_margin = dept_result.gross_margin
    comparison.benchmark_gross_margin = benchmark.get("gross_margin", 0.0)
    comparison.gross_margin_diff = comparison.dept_gross_margin - comparison.benchmark_gross_margin
    comparison.gross_margin_status = _get_status(
        comparison.dept_gross_margin,
        comparison.benchmark_gross_margin,
        lower_is_better=False
    )

    # 每床位净贡献度对比
    comparison.dept_net_per_bed = dept_result.net_contribution_per_bed
    comparison.benchmark_net_per_bed = benchmark.get("net_contribution_per_bed", 0.0)
    if comparison.benchmark_net_per_bed > 0:
        comparison.net_per_bed_diff = (
            (comparison.dept_net_per_bed - comparison.benchmark_net_per_bed)
            / comparison.benchmark_net_per_bed * 100
        )
    comparison.net_per_bed_status = _get_status(
        comparison.dept_net_per_bed,
        comparison.benchmark_net_per_bed,
        lower_is_better=False
    )

    # 每人净贡献度对比
    comparison.dept_net_per_staff = dept_result.net_contribution_per_staff
    comparison.benchmark_net_per_staff = benchmark.get("net_contribution_per_staff", 0.0)
    if comparison.benchmark_net_per_staff > 0:
        comparison.net_per_staff_diff = (
            (comparison.dept_net_per_staff - comparison.benchmark_net_per_staff)
            / comparison.benchmark_net_per_staff * 100
        )
    comparison.net_per_staff_status = _get_status(
        comparison.dept_net_per_staff,
        comparison.benchmark_net_per_staff,
        lower_is_better=False
    )

    # 成本收入比对比（越低越好）
    if dept_result.total_revenue > 0:
        comparison.dept_cost_ratio = (dept_result.total_cost / dept_result.total_revenue) * 100
    comparison.benchmark_cost_ratio = benchmark.get("cost_to_revenue_ratio", 0.85) * 100
    comparison.cost_ratio_diff = comparison.dept_cost_ratio - comparison.benchmark_cost_ratio
    comparison.cost_ratio_status = _get_status(
        comparison.dept_cost_ratio,
        comparison.benchmark_cost_ratio,
        lower_is_better=True  # 成本收入比越低越好
    )

    # 人力成本占比对比（越低越好）
    if dept_result.total_cost > 0:
        comparison.dept_personnel_ratio = (dept_result.cost_personnel / dept_result.total_cost) * 100
    comparison.benchmark_personnel_ratio = benchmark.get("personnel_cost_ratio", 0.35) * 100
    comparison.personnel_ratio_diff = (
        comparison.dept_personnel_ratio - comparison.benchmark_personnel_ratio
    )
    comparison.personnel_ratio_status = _get_status(
        comparison.dept_personnel_ratio,
        comparison.benchmark_personnel_ratio,
        lower_is_better=True
    )

    # 耗材成本占比对比（越低越好）
    if dept_result.total_cost > 0:
        comparison.dept_consumable_ratio = (dept_result.cost_consumable / dept_result.total_cost) * 100
    comparison.benchmark_consumable_ratio = benchmark.get("consumable_cost_ratio", 0.20) * 100
    comparison.consumable_ratio_diff = (
        comparison.dept_consumable_ratio - comparison.benchmark_consumable_ratio
    )
    comparison.consumable_ratio_status = _get_status(
        comparison.dept_consumable_ratio,
        comparison.benchmark_consumable_ratio,
        lower_is_better=True
    )

    # 计算综合评价
    _calculate_overall_assessment(comparison)

    return comparison


def _get_status(
    value: float,
    benchmark: float,
    lower_is_better: bool = False,
    threshold: float = 5.0
) -> Literal["above", "below", "at"]:
    """
    判断指标相对于标杆的状态

    Args:
        value: 实际值
        benchmark: 标杆值
        lower_is_better: 是否越低越好
        threshold: 差异阈值（百分比）

    Returns:
        "above" / "below" / "at"
    """
    if benchmark == 0:
        return "at"

    diff_pct = (value - benchmark) / abs(benchmark) * 100

    if abs(diff_pct) < threshold:
        return "at"

    if lower_is_better:
        return "below" if value < benchmark else "above"
    else:
        return "above" if value > benchmark else "below"


def _calculate_overall_assessment(comparison: BenchmarkComparison) -> None:
    """
    计算综合评价

    Args:
        comparison: 标杆对比结果
    """
    score = 100.0
    strengths = []
    weaknesses = []

    # 净利率评价（权重30%）
    if comparison.net_margin_status == "above":
        score += 10
        strengths.append("净利率高于标杆")
    elif comparison.net_margin_status == "below":
        score -= 10
        weaknesses.append("净利率低于标杆")

    # 毛利率评价（权重20%）
    if comparison.gross_margin_status == "above":
        score += 7
        strengths.append("毛利率高于标杆")
    elif comparison.gross_margin_status == "below":
        score -= 7
        weaknesses.append("毛利率低于标杆")

    # 每床位净贡献度评价（权重15%）
    if comparison.net_per_bed_status == "above":
        score += 5
        strengths.append("每床位净贡献度高于标杆")
    elif comparison.net_per_bed_status == "below":
        score -= 5
        weaknesses.append("每床位净贡献度低于标杆")

    # 每人净贡献度评价（权重15%）
    if comparison.net_per_staff_status == "above":
        score += 5
        strengths.append("每人净贡献度高于标杆")
    elif comparison.net_per_staff_status == "below":
        score -= 5
        weaknesses.append("每人净贡献度低于标杆")

    # 成本收入比评价（权重10%）
    if comparison.cost_ratio_status == "below":
        score += 5
        strengths.append("成本收入比低于标杆")
    elif comparison.cost_ratio_status == "above":
        score -= 5
        weaknesses.append("成本收入比高于标杆")

    # 人力成本占比评价（权重5%）
    if comparison.personnel_ratio_status == "below":
        score += 2
        strengths.append("人力成本占比低于标杆")
    elif comparison.personnel_ratio_status == "above":
        score -= 2
        weaknesses.append("人力成本占比高于标杆")

    # 耗材成本占比评价（权重5%）
    if comparison.consumable_ratio_status == "below":
        score += 2
        strengths.append("耗材成本占比低于标杆")
    elif comparison.consumable_ratio_status == "above":
        score -= 2
        weaknesses.append("耗材成本占比高于标杆")

    # 确保分数在0-100范围内
    comparison.overall_score = max(0.0, min(100.0, score))
    comparison.strengths = strengths
    comparison.weaknesses = weaknesses


def format_benchmark_comparison_text(comparison: BenchmarkComparison) -> str:
    """
    格式化标杆对比结果为文本

    Args:
        comparison: 标杆对比结果

    Returns:
        格式化的文本描述
    """
    lines = []

    # 标题
    lines.append(f"## {comparison.dept_name} 标杆对比报告")
    lines.append("")
    lines.append(f"对比标杆：{comparison.benchmark_name}")
    lines.append("")

    # 综合评分
    score_desc = "优秀" if comparison.overall_score >= 90 else \
                 "良好" if comparison.overall_score >= 75 else \
                 "一般" if comparison.overall_score >= 60 else "需改进"
    lines.append(f"**综合评分**：{comparison.overall_score:.1f} 分（{score_desc}）")
    lines.append("")

    # 主要指标对比表格
    lines.append("| 指标 | 科室实际值 | 标杆值 | 差异 | 状态 |")
    lines.append("|------|-----------|--------|------|------|")

    # 净利率
    status_icon = "✓" if comparison.net_margin_status == "above" else \
                  "✗" if comparison.net_margin_status == "below" else "○"
    lines.append(f"| 净利率 | {comparison.dept_net_margin:.1f}% | {comparison.benchmark_net_margin:.1f}% | {comparison.net_margin_diff:+.1f}% | {status_icon} |")

    # 毛利率
    status_icon = "✓" if comparison.gross_margin_status == "above" else \
                  "✗" if comparison.gross_margin_status == "below" else "○"
    lines.append(f"| 毛利率 | {comparison.dept_gross_margin:.1f}% | {comparison.benchmark_gross_margin:.1f}% | {comparison.gross_margin_diff:+.1f}% | {status_icon} |")

    # 每床位净贡献度
    if comparison.benchmark_net_per_bed > 0:
        status_icon = "✓" if comparison.net_per_bed_status == "above" else \
                      "✗" if comparison.net_per_bed_status == "below" else "○"
        lines.append(f"| 每床位净贡献度 | {comparison.dept_net_per_bed:,.0f}元 | {comparison.benchmark_net_per_bed:,.0f}元 | {comparison.net_per_bed_diff:+.1f}% | {status_icon} |")

    # 每人净贡献度
    if comparison.benchmark_net_per_staff > 0:
        status_icon = "✓" if comparison.net_per_staff_status == "above" else \
                      "✗" if comparison.net_per_staff_status == "below" else "○"
        lines.append(f"| 每人净贡献度 | {comparison.dept_net_per_staff:,.0f}元 | {comparison.benchmark_net_per_staff:,.0f}元 | {comparison.net_per_staff_diff:+.1f}% | {status_icon} |")

    # 成本收入比
    status_icon = "✓" if comparison.cost_ratio_status == "below" else \
                  "✗" if comparison.cost_ratio_status == "above" else "○"
    lines.append(f"| 成本收入比 | {comparison.dept_cost_ratio:.1f}% | {comparison.benchmark_cost_ratio:.1f}% | {comparison.cost_ratio_diff:+.1f}% | {status_icon} |")

    lines.append("")
    lines.append("**说明**：✓ 表示优于标杆，✗ 表示劣于标杆，○ 表示接近标杆")
    lines.append("")

    # 优势与不足
    if comparison.strengths:
        lines.append("### 主要优势")
        for s in comparison.strengths:
            lines.append(f"- {s}")
        lines.append("")

    if comparison.weaknesses:
        lines.append("### 主要不足")
        for w in comparison.weaknesses:
            lines.append(f"- {w}")
        lines.append("")

    return "\n".join(lines)


def compare_all_departments(
    results: dict,
    benchmarks: dict = None,
    benchmark_source: str = "templates/benchmarks.json"
) -> dict[str, BenchmarkComparison]:
    """
    对所有科室进行标杆对比

    Args:
        results: 净贡献度结果字典
        benchmarks: 标杆数据（可选）
        benchmark_source: 标杆数据文件路径

    Returns:
        以 dept_id 为键的标杆对比结果字典
    """
    if benchmarks is None:
        benchmarks = load_benchmarks(benchmark_source)

    comparisons = {}

    for dept_id, dept_result in results.items():
        # 获取科室对应的标杆
        dept_type = ""
        benchmark = get_benchmark_for_dept(benchmarks, dept_result.dept_name, dept_type)

        if benchmark:
            benchmark_name = _get_benchmark_display_name(benchmark, benchmarks, dept_result.dept_name)
            comparison = compare_to_benchmark(dept_result, benchmark, benchmark_name)
            comparisons[dept_id] = comparison

    return comparisons


def _get_benchmark_display_name(benchmark: dict, benchmarks: dict, dept_name: str) -> str:
    """获取标杆的显示名称"""
    for name, bm in benchmarks.items():
        if bm == benchmark:
            return name
    return "全院均值"


def get_benchmark_summary(comparisons: dict[str, BenchmarkComparison]) -> dict:
    """
    获取标杆对比汇总信息

    Args:
        comparisons: 标杆对比结果字典

    Returns:
        汇总信息字典
    """
    if not comparisons:
        return {}

    scores = [c.overall_score for c in comparisons.values()]
    avg_score = sum(scores) / len(scores) if scores else 0

    above_avg_count = sum(1 for c in comparisons.values() if c.overall_score >= avg_score)
    below_avg_count = len(comparisons) - above_avg_count

    return {
        "total_departments": len(comparisons),
        "average_score": avg_score,
        "departments_above_avg": above_avg_count,
        "departments_below_avg": below_avg_count,
        "best_dept": max(comparisons.values(), key=lambda c: c.overall_score).dept_name if comparisons else "",
        "worst_dept": min(comparisons.values(), key=lambda c: c.overall_score).dept_name if comparisons else "",
    }
