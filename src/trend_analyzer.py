"""
科室净贡献度排行系统 - 趋势分析模块

实现多期数据的趋势分析、预测和异常检测功能。
"""

from dataclasses import dataclass, field
from typing import Optional
import numpy as np


@dataclass
class PeriodData:
    """单期数据封装"""
    period: str                      # 期间标识（YYYY-MM）
    revenue: float = 0.0            # 收入
    cost: float = 0.0               # 成本
    net_contribution: float = 0.0   # 净贡献度
    gross_contribution: float = 0.0 # 毛贡献度
    gross_margin: float = 0.0        # 毛利率
    net_margin: float = 0.0          # 净利率


@dataclass
class TrendAnalysis:
    """趋势分析结果"""
    dept_id: str                    # 科室ID
    dept_name: str = ""             # 科室名称
    periods: list[PeriodData] = field(default_factory=list)  # 各期数据

    # 趋势方向
    trend_direction: str = ""        # 上升/下降/持平
    trend_change_pct: float = 0.0    # 趋势变化百分比

    # 环比分析
    sequential_change: float = 0.0   # 环比变化金额
    sequential_change_pct: float = 0.0  # 环比变化百分比

    # 同比分析（如果有历史数据）
    year_over_year_change: float = 0.0   # 同比变化金额
    year_over_year_change_pct: float = 0.0  # 同比变化百分比

    # 线性回归预测
    predicted_next_period: Optional[float] = None  # 预测下期净贡献度
    prediction_confidence: str = ""  # 预测置信度：高中低
    regression_slope: float = 0.0    # 回归斜率

    # 异常检测
    is_anomaly: bool = False        # 是否异常
    anomaly_type: str = ""           # 异常类型
    anomaly_description: str = ""     # 异常描述


@dataclass
class DepartmentTrendSummary:
    """科室趋势汇总"""
    dept_id: str
    dept_name: str
    total_periods: int = 0           # 期数
    avg_net_contribution: float = 0.0  # 平均净贡献度
    max_net_contribution: float = 0.0  # 最大净贡献度
    min_net_contribution: float = 0.0  # 最小净贡献度
    contribution_volatility: float = 0.0  # 波动性（标准差）
    overall_trend: str = ""          # 整体趋势


def parse_period(period_str: str) -> tuple[int, int]:
    """
    解析期间字符串为年/月

    Args:
        period_str: 期间字符串（YYYY-MM 或 YYYY-MM-DD）

    Returns:
        (年, 月) 元组
    """
    parts = period_str.split("-")
    year = int(parts[0])
    month = int(parts[1])
    return year, month


def get_previous_period(period_str: str) -> str:
    """
    获取上一个期间

    Args:
        period_str: 当前期间（YYYY-MM）

    Returns:
        上一个期间（YYYY-MM）
    """
    year, month = parse_period(period_str)
    if month == 1:
        return f"{year - 1}-12"
    else:
        return f"{year}-{month - 1:02d}"


def get_same_period_last_year(period_str: str) -> str:
    """
    获取去年同期

    Args:
        period_str: 当前期间（YYYY-MM）

    Returns:
        去年同期（YYYY-MM）
    """
    year, month = parse_period(period_str)
    return f"{year - 1}-{month:02d}"


def calculate_period_over_period_change(
    current: float,
    previous: float
) -> tuple[float, float]:
    """
    计算环比变化

    Args:
        current: 当前值
        previous: 上期值

    Returns:
        (变化金额, 变化百分比)
    """
    change_amount = current - previous
    if previous != 0:
        change_pct = (change_amount / abs(previous)) * 100
    else:
        change_pct = 0.0 if current == 0 else 100.0
    return change_amount, change_pct


def linear_regression_predict(values: list[float], periods: list[str]) -> tuple[Optional[float], float]:
    """
    简单线性回归预测下一期值

    Args:
        values: 历史数值列表
        periods: 对应的期间列表

    Returns:
        (预测值, 回归斜率)，如果数据不足返回 (None, 0)
    """
    if len(values) < 2:
        return None, 0.0

    # 使用简单线性回归 y = a*x + b
    n = len(values)
    x = np.arange(n)  # [0, 1, 2, ..., n-1]
    y = np.array(values)

    # 计算斜率和截距
    x_mean = np.mean(x)
    y_mean = np.mean(y)

    # 斜率 = Σ((x - x_mean)(y - y_mean)) / Σ((x - x_mean)²)
    numerator = np.sum((x - x_mean) * (y - y_mean))
    denominator = np.sum((x - x_mean) ** 2)

    if denominator == 0:
        slope = 0.0
    else:
        slope = numerator / denominator

    # 预测下一期（第 n 期）
    predicted = slope * n + y_mean

    return predicted, slope


def assess_prediction_confidence(values: list[float], slope: float) -> str:
    """
    评估预测置信度

    Args:
        values: 历史数值列表
        slope: 回归斜率

    Returns:
        置信度：高中低
    """
    if len(values) < 3:
        return "低"

    # 计算残差标准差
    n = len(values)
    x = np.arange(n)
    y = np.array(values)
    y_mean = np.mean(y)

    # 斜率和截距
    x_mean = np.mean(x)
    numerator = np.sum((x - x_mean) * (y - y_mean))
    denominator = np.sum((x - x_mean) ** 2)

    if denominator == 0:
        return "低"

    slope_val = numerator / denominator
    intercept = y_mean - slope_val * x_mean

    # 预测值
    predictions = slope_val * x + intercept

    # 计算 R²（决定系数）
    ss_res = np.sum((y - predictions) ** 2)
    ss_tot = np.sum((y - y_mean) ** 2)

    if ss_tot == 0:
        r_squared = 0.0
    else:
        r_squared = 1 - (ss_res / ss_tot)

    # 根据 R² 评估置信度
    if r_squared >= 0.8:
        return "高"
    elif r_squared >= 0.5:
        return "中"
    else:
        return "低"


def detect_trend_anomaly(
    dept_id: str,
    dept_name: str,
    periods_data: list[PeriodData],
    threshold_pct: float = 20.0
) -> tuple[bool, str, str]:
    """
    检测趋势异常

    Args:
        dept_id: 科室ID
        dept_name: 科室名称
        periods_data: 各期数据列表
        threshold_pct: 异常阈值百分比

    Returns:
        (是否异常, 异常类型, 异常描述)
    """
    if len(periods_data) < 2:
        return False, "", ""

    # 按期间排序
    sorted_data = sorted(periods_data, key=lambda x: x.period)

    # 计算最近两期的变化
    last = sorted_data[-1]
    prev = sorted_data[-2]

    change_amount, change_pct = calculate_period_over_period_change(
        last.net_contribution,
        prev.net_contribution
    )

    # 检测由盈转亏或由亏转盈（优先级最高）
    if prev.net_contribution > 0 and last.net_contribution < 0:
        return True, "profit_to_loss", (
            f"{dept_name}由盈利转为亏损，"
            f"从 {prev.net_contribution:,.0f}元 变为 {last.net_contribution:,.0f}元"
        )
    elif prev.net_contribution < 0 and last.net_contribution > 0:
        return True, "loss_to_profit", (
            f"{dept_name}由亏损转为盈利，"
            f"从 {prev.net_contribution:,.0f}元 变为 {last.net_contribution:,.0f}元"
        )

    # 检测持续下降（如果有多期数据）
    # 下降意味着每个值都大于下一个值: p > q > r
    if len(sorted_data) >= 3:
        recent_3 = sorted_data[-3:]
        if all(p.net_contribution > q.net_contribution for p, q in zip(recent_3[:-1], recent_3[1:])):
            return True, "continuous_decline", (
                f"{dept_name}净贡献度连续下降，"
                f"从 {recent_3[0].period} 的 {recent_3[0].net_contribution:,.0f}元 "
                f"降至 {recent_3[-1].period} 的 {recent_3[-1].net_contribution:,.0f}元"
            )

    # 检测持续上升
    # 上升意味着每个值都小于下一个值: p < q < r
    if len(sorted_data) >= 3:
        recent_3 = sorted_data[-3:]
        if all(p.net_contribution < q.net_contribution for p, q in zip(recent_3[:-1], recent_3[1:])):
            return True, "continuous_increase", (
                f"{dept_name}净贡献度连续上升，"
                f"从 {recent_3[0].period} 的 {recent_3[0].net_contribution:,.0f}元 "
                f"增至 {recent_3[-1].period} 的 {recent_3[-1].net_contribution:,.0f}元"
            )

    # 检测突变（最后检查）
    if abs(change_pct) >= threshold_pct:
        if change_pct > 0:
            return True, "sharp_increase", (
                f"{dept_name}净贡献度环比突增 {change_pct:.1f}%，"
                f"从 {prev.net_contribution:,.0f}元 增至 {last.net_contribution:,.0f}元"
            )
        else:
            return True, "sharp_decrease", (
                f"{dept_name}净贡献度环比突降 {abs(change_pct):.1f}%，"
                f"从 {prev.net_contribution:,.0f}元 降至 {last.net_contribution:,.0f}元"
            )

    return False, "", ""


def calculate_trend(
    dept_id: str,
    periods: list[tuple[str, float, float, float]],
    dept_name: str = ""
) -> TrendAnalysis:
    """
    计算科室趋势分析

    Args:
        dept_id: 科室ID
        periods: 各期数据列表，每项为 (期间, 收入, 成本, 净贡献度)
        dept_name: 科室名称

    Returns:
        趋势分析结果
    """
    if not periods:
        return TrendAnalysis(dept_id=dept_id, dept_name=dept_name)

    # 创建PeriodData列表
    periods_data = []
    for period, revenue, cost, net_contribution in periods:
        gross_contribution = revenue - cost
        gross_margin = (gross_contribution / revenue * 100) if revenue > 0 else 0.0
        net_margin = (net_contribution / revenue * 100) if revenue > 0 else 0.0

        periods_data.append(PeriodData(
            period=period,
            revenue=revenue,
            cost=cost,
            net_contribution=net_contribution,
            gross_contribution=gross_contribution,
            gross_margin=gross_margin,
            net_margin=net_margin
        ))

    # 按期间排序
    periods_data.sort(key=lambda x: x.period)

    result = TrendAnalysis(
        dept_id=dept_id,
        dept_name=dept_name,
        periods=periods_data
    )

    if len(periods_data) < 2:
        return result

    # 计算趋势方向（基于首尾比较）
    first = periods_data[0]
    last = periods_data[-1]

    if len(periods_data) >= 2:
        change_amount, change_pct = calculate_period_over_period_change(
            last.net_contribution,
            first.net_contribution
        )
        result.trend_change_pct = round(change_pct, 2)

        if change_pct > 5:
            result.trend_direction = "上升"
        elif change_pct < -5:
            result.trend_direction = "下降"
        else:
            result.trend_direction = "持平"

    # 计算环比（最近两期）
    if len(periods_data) >= 2:
        last = periods_data[-1]
        prev = periods_data[-2]
        seq_change, seq_pct = calculate_period_over_period_change(
            last.net_contribution,
            prev.net_contribution
        )
        result.sequential_change = round(seq_change, 2)
        result.sequential_change_pct = round(seq_pct, 2)

    # 计算同比（如果有去年同期数据）
    for i, pdata in enumerate(periods_data):
        last_year_period = get_same_period_last_year(pdata.period)
        for other in periods_data:
            if other.period == last_year_period:
                yoy_change, yoy_pct = calculate_period_over_period_change(
                    pdata.net_contribution,
                    other.net_contribution
                )
                result.year_over_year_change = round(yoy_change, 2)
                result.year_over_year_change_pct = round(yoy_pct, 2)
                break

    # 线性回归预测
    if len(periods_data) >= 2:
        values = [p.net_contribution for p in periods_data]
        pred, slope = linear_regression_predict(values, [p.period for p in periods_data])
        result.predicted_next_period = round(pred, 2) if pred is not None else None
        result.regression_slope = round(slope, 2)
        result.prediction_confidence = assess_prediction_confidence(values, slope)

    # 异常检测
    is_anomaly, anomaly_type, anomaly_desc = detect_trend_anomaly(
        dept_id, dept_name, periods_data
    )
    result.is_anomaly = is_anomaly
    result.anomaly_type = anomaly_type
    result.anomaly_description = anomaly_desc

    return result


def calculate_department_trend_summary(
    dept_id: str,
    dept_name: str,
    periods_data: list[PeriodData]
) -> DepartmentTrendSummary:
    """
    计算科室趋势汇总

    Args:
        dept_id: 科室ID
        dept_name: 科室名称
        periods_data: 各期数据列表

    Returns:
        科室趋势汇总
    """
    if not periods_data:
        return DepartmentTrendSummary(
            dept_id=dept_id,
            dept_name=dept_name,
            total_periods=0,
            avg_net_contribution=0.0,
            max_net_contribution=0.0,
            min_net_contribution=0.0,
            contribution_volatility=0.0,
            overall_trend="持平"
        )

    contributions = [p.net_contribution for p in periods_data]

    # 计算平均值、最大值、最小值
    avg_contribution = sum(contributions) / len(contributions)
    max_contribution = max(contributions)
    min_contribution = min(contributions)

    # 计算波动性（标准差）
    if len(contributions) >= 2:
        variance = sum((c - avg_contribution) ** 2 for c in contributions) / len(contributions)
        volatility = variance ** 0.5
    else:
        volatility = 0.0

    # 判断整体趋势
    if len(contributions) >= 2:
        first = contributions[0]
        last = contributions[-1]
        change_pct = ((last - first) / abs(first) * 100) if first != 0 else 0

        if change_pct > 5:
            overall_trend = "上升"
        elif change_pct < -5:
            overall_trend = "下降"
        else:
            overall_trend = "持平"
    else:
        overall_trend = "持平"

    return DepartmentTrendSummary(
        dept_id=dept_id,
        dept_name=dept_name,
        total_periods=len(periods_data),
        avg_net_contribution=round(avg_contribution, 2),
        max_net_contribution=max_contribution,
        min_net_contribution=min_contribution,
        contribution_volatility=round(volatility, 2),
        overall_trend=overall_trend
    )


def analyze_all_departments_trends(
    department_periods: dict[str, list[tuple[str, float, float, float]]],
    dept_info: Optional[dict[str, dict]] = None
) -> dict[str, TrendAnalysis]:
    """
    分析所有科室的趋势

    Args:
        department_periods: 科室多期数据，key 为 dept_id，value 为 [(期间, 收入, 成本, 净贡献度), ...]
        dept_info: 科室信息字典

    Returns:
        各科室的趋势分析结果字典
    """
    results = {}

    for dept_id, periods in department_periods.items():
        # 获取科室名称
        dept_name = ""
        if dept_info and dept_id in dept_info:
            dept_name = dept_info[dept_id].get("name", "")

        results[dept_id] = calculate_trend(dept_id, periods, dept_name)

    return results


def identify_trend_anomalies(
    trends: dict[str, TrendAnalysis]
) -> list[TrendAnalysis]:
    """
    识别所有趋势异常的科室

    Args:
        trends: 各科室的趋势分析结果

    Returns:
        异常科室列表
    """
    anomalies = []

    for dept_id, trend in trends.items():
        if trend.is_anomaly:
            anomalies.append(trend)

    # 按异常类型排序
    def anomaly_priority(t: TrendAnalysis) -> int:
        priority_map = {
            "profit_to_loss": 0,
            "loss_to_profit": 1,
            "sharp_decrease": 2,
            "sharp_increase": 3,
            "continuous_decline": 4,
            "continuous_increase": 5
        }
        return priority_map.get(t.anomaly_type, 99)

    anomalies.sort(key=anomaly_priority)

    return anomalies


def format_trend_analysis_text(trend: TrendAnalysis) -> str:
    """
    格式化趋势分析结果为文本

    Args:
        trend: 趋势分析结果

    Returns:
        格式化的文本描述
    """
    lines = []
    lines.append(f"=== {trend.dept_name} 趋势分析 ===")
    lines.append(f"分析期数: {len(trend.periods)} 期")

    if trend.periods:
        periods_str = ", ".join([p.period for p in trend.periods])
        lines.append(f"数据区间: {periods_str}")

    if trend.trend_direction:
        lines.append(f"整体趋势: {trend.trend_direction} ({trend.trend_change_pct:+.1f}%)")

    if trend.sequential_change_pct != 0:
        lines.append(f"环比变化: {trend.sequential_change_pct:+.1f}% "
                    f"({trend.sequential_change:+,.0f}元)")

    if trend.year_over_year_change_pct != 0:
        lines.append(f"同比变化: {trend.year_over_year_change_pct:+.1f}% "
                    f"({trend.year_over_year_change:+,.0f}元)")

    if trend.predicted_next_period is not None:
        pred_str = f"{trend.predicted_next_period:,.0f}元"
        lines.append(f"下期预测: {pred_str} (置信度: {trend.prediction_confidence})")

    if trend.is_anomaly:
        lines.append(f"⚠️ 异常: {trend.anomaly_description}")
    else:
        lines.append("未检测到异常")

    return "\n".join(lines)


def format_anomaly_summary(anomalies: list[TrendAnalysis]) -> str:
    """
    格式化异常汇总为文本

    Args:
        anomalies: 异常科室列表

    Returns:
        格式化的文本描述
    """
    if not anomalies:
        return "本期未检测到科室趋势异常"

    lines = ["=== 趋势异常科室汇总 ==="]
    lines.append(f"共检测到 {len(anomalies)} 个异常")

    type_labels = {
        "profit_to_loss": "由盈转亏",
        "loss_to_profit": "由亏转盈",
        "sharp_decrease": "环比突降",
        "sharp_increase": "环比突增",
        "continuous_decline": "持续下降",
        "continuous_increase": "持续上升"
    }

    for i, anomaly in enumerate(anomalies, 1):
        type_label = type_labels.get(anomaly.anomaly_type, anomaly.anomaly_type)
        lines.append(f"\n{i}. {anomaly.dept_name} ({type_label})")
        lines.append(f"   {anomaly.anomaly_description}")

    return "\n".join(lines)
