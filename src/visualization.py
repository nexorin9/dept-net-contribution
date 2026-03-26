"""
科室净贡献度排行系统 - 可视化图表生成模块

使用 matplotlib 生成科室净贡献度相关可视化图表。
"""

import os
from typing import Optional

import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端，避免显示问题
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

from .models import NetContributionResult
from .revenue_analyzer import RevenueStructureAnalysis
from .cost_analyzer import CostStructureAnalysis

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

# 尝试查找系统中的中文字体
def setup_chinese_font():
    """设置中文字体"""
    # 常见中文字体路径
    font_paths = [
        'C:/Windows/Fonts/simhei.ttf',
        'C:/Windows/Fonts/msyh.ttc',
        'C:/Windows/Fonts/simsun.ttc',
        '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
        '/System/Library/Fonts/PingFang.ttc',
    ]

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                font_prop = fm.FontProperties(fname=font_path)
                plt.rcParams['font.sans-serif'] = [font_prop.get_name()]
                return font_prop
            except Exception:
                continue

    # 如果找不到中文字体，使用默认字体
    return None


def format_currency(value: float) -> str:
    """格式化货币数值"""
    if abs(value) >= 10000:
        return f'{value/10000:.1f}万'
    return f'{value:.0f}'


def generate_ranking_chart(
    all_depts: list[NetContributionResult],
    output_path: Optional[str] = None,
    title: str = "科室净贡献度排行榜",
    figsize: tuple = (12, 8)
) -> str:
    """
    生成科室净贡献度排行柱状图

    Args:
        all_depts: 所有科室的净贡献度结果列表
        output_path: 输出文件路径（可选）
        title: 图表标题
        figsize: 图表大小

    Returns:
        生成的图表文件路径
    """
    if not all_depts:
        raise ValueError("没有科室数据可供可视化")

    # 按净贡献度排序
    sorted_depts = sorted(all_depts, key=lambda x: x.net_contribution, reverse=True)

    dept_names = [d.dept_name for d in sorted_depts]
    net_contributions = [d.net_contribution / 10000 for d in sorted_depts]  # 转换为万元

    # 创建图表
    fig, ax = plt.subplots(figsize=figsize)

    # 设置颜色：正值绿色，负值红色
    colors = ['#2ecc71' if v >= 0 else '#e74c3c' for v in net_contributions]

    # 绘制水平柱状图
    bars = ax.barh(range(len(dept_names)), net_contributions, color=colors, edgecolor='white', height=0.7)

    # 设置y轴标签
    ax.set_yticks(range(len(dept_names)))
    ax.set_yticklabels(dept_names, fontsize=11)

    # 在柱状图上添加数值标签
    for i, (bar, value) in enumerate(zip(bars, net_contributions)):
        width = bar.get_width()
        label_x = width + 0.5 if width >= 0 else width - 0.5
        ha = 'left' if width >= 0 else 'right'
        ax.text(label_x, bar.get_y() + bar.get_height()/2,
                f'{value:.1f}万', va='center', ha=ha, fontsize=10, color='#333333')

    # 添加垂直参考线
    ax.axvline(x=0, color='#666666', linewidth=0.8, linestyle='-')

    # 设置标题和标签
    ax.set_xlabel('净贡献度（万元）', fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)

    # 反转y轴使排名第一的在顶部
    ax.invert_yaxis()

    # 添加网格线
    ax.grid(axis='x', linestyle='--', alpha=0.4)
    ax.set_axisbelow(True)

    # 调整布局
    plt.tight_layout()

    # 保存图表
    if output_path is None:
        output_path = os.path.join('output', 'ranking_chart.png')

    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()

    return output_path


def generate_trend_chart(
    dept_data: list[dict],
    output_path: Optional[str] = None,
    title: str = "科室净贡献度趋势",
    figsize: tuple = (10, 6)
) -> str:
    """
    生成科室净贡献度趋势折线图

    Args:
        dept_data: 科室趋势数据列表，每个元素包含 'dept_name', 'periods', 'values'
                   例如: [{'dept_name': '心内科', 'periods': ['1月', '2月', '3月'], 'values': [100, 120, 115]}]
        output_path: 输出文件路径（可选）
        title: 图表标题
        figsize: 图表大小

    Returns:
        生成的图表文件路径
    """
    if not dept_data:
        raise ValueError("没有趋势数据可供可视化")

    fig, ax = plt.subplots(figsize=figsize)

    # 颜色列表
    colors = ['#3498db', '#2ecc71', '#e74c3c', '#9b59b6', '#f39c12', '#1abc9c', '#e67e22', '#34495e']

    for i, dept in enumerate(dept_data):
        dept_name = dept.get('dept_name', f'科室{i+1}')
        periods = dept.get('periods', [])
        values = dept.get('values', [])

        if not periods or not values:
            continue

        # 转换为万元
        values_wan = [v / 10000 for v in values]

        color = colors[i % len(colors)]
        ax.plot(periods, values_wan, marker='o', markersize=8, linewidth=2.5,
                label=dept_name, color=color)

        # 在数据点上添加数值标签
        for x, y in zip(periods, values_wan):
            ax.annotate(f'{y:.1f}万', (x, y), textcoords="offset points",
                       xytext=(0, 10), ha='center', fontsize=9, color=color)

    # 设置标题和标签
    ax.set_xlabel('期间', fontsize=12)
    ax.set_ylabel('净贡献度（万元）', fontsize=12)
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)

    # 添加图例
    ax.legend(loc='upper left', framealpha=0.9, fontsize=10)

    # 添加网格线
    ax.grid(linestyle='--', alpha=0.4)
    ax.set_axisbelow(True)

    # 调整布局
    plt.tight_layout()

    # 保存图表
    if output_path is None:
        output_path = os.path.join('output', 'trend_chart.png')

    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()

    return output_path


def generate_cost_structure_chart(
    cost_analysis: CostStructureAnalysis,
    output_path: Optional[str] = None,
    title: Optional[str] = None,
    figsize: tuple = (8, 8)
) -> str:
    """
    生成科室成本结构饼图

    Args:
        cost_analysis: 成本结构分析结果
        output_path: 输出文件路径（可选）
        title: 图表标题（可选）
        figsize: 图表大小

    Returns:
        生成的图表文件路径
    """
    if not cost_analysis or not cost_analysis.category_breakdown:
        raise ValueError("没有成本数据可供可视化")

    # 准备数据
    categories = []
    amounts = []
    percentages = []

    for cat, (amount, pct) in sorted(
        cost_analysis.category_breakdown.items(),
        key=lambda x: x[1][0],
        reverse=True
    ):
        categories.append(cat)
        amounts.append(amount)
        percentages.append(pct)

    # 创建图表
    fig, ax = plt.subplots(figsize=figsize)

    # 颜色列表
    colors = ['#e74c3c', '#3498db', '#2ecc71', '#f39c12', '#9b59b6', '#1abc9c', '#e67e22', '#34495e']

    # 绘制饼图
    wedges, texts, autotexts = ax.pie(
        amounts,
        labels=None,
        autopct=lambda pct: f'{pct:.1f}%' if pct > 5 else '',
        colors=colors[:len(amounts)],
        startangle=90,
        wedgeprops={'edgecolor': 'white', 'linewidth': 2},
        pctdistance=0.75
    )

    # 设置百分比文字样式
    for autotext in autotexts:
        autotext.set_fontsize(10)
        autotext.set_color('white')
        autotext.set_fontweight('bold')

    # 添加图例
    legend_labels = [f'{cat} ({format_currency(amt)})' for cat, amt in zip(categories, amounts)]
    ax.legend(wedges, legend_labels, title="成本分类", loc="center left",
              bbox_to_anchor=(1, 0, 0.5, 1), fontsize=10)

    # 设置标题
    chart_title = title or f"{cost_analysis.dept_name} - 成本结构分析"
    ax.set_title(chart_title, fontsize=14, fontweight='bold', pad=20)

    # 添加总成本标签
    ax.text(0, -1.3, f'总成本: {format_currency(cost_analysis.total_cost)} 元',
            ha='center', fontsize=12, color='#333333')

    # 调整布局
    plt.tight_layout()

    # 保存图表
    if output_path is None:
        output_path = os.path.join('output', f'cost_structure_{cost_analysis.dept_id}.png')

    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()

    return output_path


def generate_revenue_structure_chart(
    revenue_analysis: RevenueStructureAnalysis,
    output_path: Optional[str] = None,
    title: Optional[str] = None,
    figsize: tuple = (8, 8)
) -> str:
    """
    生成科室收入结构饼图

    Args:
        revenue_analysis: 收入结构分析结果
        output_path: 输出文件路径（可选）
        title: 图表标题（可选）
        figsize: 图表大小

    Returns:
        生成的图表文件路径
    """
    if not revenue_analysis or not revenue_analysis.category_breakdown:
        raise ValueError("没有收入数据可供可视化")

    # 准备数据
    categories = []
    amounts = []
    percentages = []

    for cat, (amount, pct) in sorted(
        revenue_analysis.category_breakdown.items(),
        key=lambda x: x[1][0],
        reverse=True
    ):
        categories.append(cat)
        amounts.append(amount)
        percentages.append(pct)

    # 创建图表
    fig, ax = plt.subplots(figsize=figsize)

    # 颜色列表
    colors = ['#2ecc71', '#3498db', '#9b59b6', '#f39c12', '#e74c3c', '#1abc9c', '#e67e22', '#34495e']

    # 绘制饼图
    wedges, texts, autotexts = ax.pie(
        amounts,
        labels=None,
        autopct=lambda pct: f'{pct:.1f}%' if pct > 5 else '',
        colors=colors[:len(amounts)],
        startangle=90,
        wedgeprops={'edgecolor': 'white', 'linewidth': 2},
        pctdistance=0.75
    )

    # 设置百分比文字样式
    for autotext in autotexts:
        autotext.set_fontsize(10)
        autotext.set_color('white')
        autotext.set_fontweight('bold')

    # 添加图例
    legend_labels = [f'{cat} ({format_currency(amt)})' for cat, amt in zip(categories, amounts)]
    ax.legend(wedges, legend_labels, title="收入分类", loc="center left",
              bbox_to_anchor=(1, 0, 0.5, 1), fontsize=10)

    # 设置标题
    chart_title = title or f"{revenue_analysis.dept_name} - 收入结构分析"
    ax.set_title(chart_title, fontsize=14, fontweight='bold', pad=20)

    # 添加总收入标签
    ax.text(0, -1.3, f'总收入: {format_currency(revenue_analysis.total_revenue)} 元',
            ha='center', fontsize=12, color='#333333')

    # 调整布局
    plt.tight_layout()

    # 保存图表
    if output_path is None:
        output_path = os.path.join('output', f'revenue_structure_{revenue_analysis.dept_id}.png')

    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()

    return output_path


def generate_all_charts(
    results: dict[str, NetContributionResult],
    revenue_analyses: dict[str, RevenueStructureAnalysis],
    cost_analyses: dict[str, CostStructureAnalysis],
    output_dir: str = "output",
    trend_data: Optional[list[dict]] = None
) -> dict[str, str]:
    """
    生成所有可视化图表

    Args:
        results: 净贡献度结果字典
        revenue_analyses: 收入结构分析结果字典
        cost_analyses: 成本结构分析结果字典
        output_dir: 输出目录
        trend_data: 趋势数据（可选）

    Returns:
        生成的图表文件路径字典
    """
    generated_files = {}

    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)

    # 1. 生成净贡献度排行图
    try:
        ranking_path = os.path.join(output_dir, 'ranking_chart.png')
        generate_ranking_chart(
            list(results.values()),
            output_path=ranking_path,
            title="科室净贡献度排行榜"
        )
        generated_files['ranking_chart'] = ranking_path
    except Exception as e:
        print(f"生成排行图失败: {e}")

    # 2. 生成趋势图（如果有趋势数据）
    if trend_data:
        try:
            trend_path = os.path.join(output_dir, 'trend_chart.png')
            generate_trend_chart(
                trend_data,
                output_path=trend_path,
                title="科室净贡献度趋势分析"
            )
            generated_files['trend_chart'] = trend_path
        except Exception as e:
            print(f"生成趋势图失败: {e}")

    # 3. 生成各科室的收入结构饼图
    for dept_id, revenue_analysis in revenue_analyses.items():
        try:
            revenue_path = os.path.join(output_dir, f'revenue_structure_{dept_id}.png')
            generate_revenue_structure_chart(
                revenue_analysis,
                output_path=revenue_path
            )
            generated_files[f'revenue_structure_{dept_id}'] = revenue_path
        except Exception as e:
            print(f"生成 {dept_id} 收入结构图失败: {e}")

    # 4. 生成各科室的成本结构饼图
    for dept_id, cost_analysis in cost_analyses.items():
        try:
            cost_path = os.path.join(output_dir, f'cost_structure_{dept_id}.png')
            generate_cost_structure_chart(
                cost_analysis,
                output_path=cost_path
            )
            generated_files[f'cost_structure_{dept_id}'] = cost_path
        except Exception as e:
            print(f"生成 {dept_id} 成本结构图失败: {e}")

    return generated_files