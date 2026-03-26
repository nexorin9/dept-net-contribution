"""
科室净贡献度排行系统 - Markdown 报告生成模块

生成格式化的 Markdown 科室经营分析报告，包含数据汇总、科室排行、
详细分析和图表引用。
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from .models import NetContributionResult
from .revenue_analyzer import RevenueStructureAnalysis
from .cost_analyzer import CostStructureAnalysis
from .summary_reporter import (
    build_summary_data,
    generate_trend_analysis,
    format_trend_analysis_text,
    generate_investment_recommendation,
    format_investment_recommendation_text,
)


@dataclass
class MarkdownReportConfig:
    """Markdown 报告配置"""
    include_header: bool = True
    include_summary: bool = True
    include_ranking_table: bool = True
    include_department_details: bool = True
    include_suggestions: bool = True
    include_chart_references: bool = True
    chart_base_path: str = "output"  # 图表基础路径


@dataclass
class DepartmentDetailData:
    """科室详情数据"""
    result: NetContributionResult
    revenue_analysis: Optional[RevenueStructureAnalysis] = None
    cost_analysis: Optional[CostStructureAnalysis] = None
    llm_report: Optional[str] = None
    chart_paths: dict = None

    def __post_init__(self):
        if self.chart_paths is None:
            self.chart_paths = {}


class MarkdownReportGenerator:
    """Markdown 报告生成器"""

    def __init__(self, config: Optional[MarkdownReportConfig] = None):
        """
        初始化报告生成器

        Args:
            config: 报告配置（可选）
        """
        self.config = config or MarkdownReportConfig()

    def generate_report(
        self,
        all_depts_contribution: dict[str, NetContributionResult],
        data_period: str = "",
        department_details: Optional[dict[str, DepartmentDetailData]] = None,
    ) -> str:
        """
        生成完整的 Markdown 报告

        Args:
            all_depts_contribution: 科室净贡献度结果字典
            data_period: 数据区间说明
            department_details: 科室详情数据字典（可选）

        Returns:
            Markdown 格式的报告文本
        """
        if not all_depts_contribution:
            return "# 科室净贡献度分析报告\n\n暂无科室数据"

        lines = []

        # 1. 报告头部
        if self.config.include_header:
            lines.extend(self._generate_header(data_period))

        # 2. 全院经营概览
        if self.config.include_summary:
            lines.extend(self._generate_summary(all_depts_contribution))

        # 3. 科室净贡献度排行表
        if self.config.include_ranking_table:
            lines.extend(self._generate_ranking_table(all_depts_contribution))

        # 4. 科室详情
        if self.config.include_department_details and department_details:
            lines.extend(self._generate_department_details(department_details))

        # 5. 趋势分析
        lines.extend(self._generate_trend_section(all_depts_contribution))

        # 6. 资源配置建议
        if self.config.include_suggestions:
            lines.extend(self._generate_suggestions_section(all_depts_contribution))

        return "\n".join(lines)

    def _generate_header(self, data_period: str) -> list[str]:
        """生成报告头部"""
        lines = []
        lines.append("# 科室净贡献度分析报告")
        lines.append("")
        lines.append(f"**生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        if data_period:
            lines.append(f"**数据区间**：{data_period}")
        lines.append("")
        lines.append("---")
        lines.append("")
        return lines

    def _generate_summary(
        self,
        all_depts_contribution: dict[str, NetContributionResult]
    ) -> list[str]:
        """生成全院经营概览"""
        lines = []
        summary_data = build_summary_data(all_depts_contribution)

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

        # 盈亏统计
        if summary_data.total_departments > 0:
            profitable_pct = summary_data.profitable_dept_count / summary_data.total_departments * 100
            loss_pct = summary_data.loss_dept_count / summary_data.total_departments * 100
            lines.append(
                f"- 盈利科室：{summary_data.profitable_dept_count} 个 "
                f"（{profitable_pct:.1f}%）"
            )
            lines.append(
                f"- 亏损科室：{summary_data.loss_dept_count} 个 "
                f"（{loss_pct:.1f}%）"
            )
            if summary_data.break_even_dept_count > 0:
                lines.append(
                    f"- 盈亏平衡科室：{summary_data.break_even_dept_count} 个"
                )
        lines.append("")

        # TOP 科室表扬
        if summary_data.top_depts:
            lines.append("### 净贡献度 TOP 科室")
            lines.append("")
            for i, dept in enumerate(summary_data.top_depts, 1):
                margin_pct = f"{dept.net_margin:.1f}%" if dept.net_margin else "N/A"
                lines.append(
                    f"{i}. **{dept.dept_name}**：净贡献度 {dept.net_contribution:,.2f} 元，"
                    f"净利率 {margin_pct}"
                )
            lines.append("")

        # 需关注科室
        if summary_data.bottom_depts:
            lines.append("### 需重点关注科室")
            lines.append("")
            for i, dept in enumerate(summary_data.bottom_depts, 1):
                margin_pct = f"{dept.net_margin:.1f}%" if dept.net_margin else "N/A"
                lines.append(
                    f"{i}. **{dept.dept_name}**：净贡献度 {dept.net_contribution:,.2f} 元，"
                    f"净利率 {margin_pct}"
                )
            lines.append("")

        return lines

    def _generate_ranking_table(
        self,
        all_depts_contribution: dict[str, NetContributionResult]
    ) -> list[str]:
        """生成科室净贡献度排行表"""
        lines = []
        results = sorted(
            all_depts_contribution.values(),
            key=lambda x: x.net_contribution,
            reverse=True
        )

        lines.append("## 科室净贡献度排行表")
        lines.append("")
        lines.append("| 排行 | 科室 | 总收入 | 总成本 | 净贡献度 | 净利率 | 每床位 | 每人员 |")
        lines.append("|------|------|--------|--------|----------|--------|--------|--------|")

        for dept in results:
            per_bed = dept.net_contribution / dept.beds if dept.beds > 0 else 0
            per_staff = dept.net_contribution / dept.staff_count if dept.staff_count > 0 else 0
            margin_str = f"{dept.net_margin:.1f}%" if dept.net_margin else "N/A"
            lines.append(
                f"| {dept.rank} | {dept.dept_name} | "
                f"{dept.total_revenue:,.0f} | {dept.total_cost:,.0f} | "
                f"{dept.net_contribution:,.0f} | {margin_str} | "
                f"{per_bed:,.0f} | {per_staff:,.0f} |"
            )
        lines.append("")

        return lines

    def _generate_department_details(
        self,
        department_details: dict[str, DepartmentDetailData]
    ) -> list[str]:
        """生成科室详情章节"""
        lines = []

        lines.append("## 科室详情分析")
        lines.append("")

        for dept_id, detail in department_details.items():
            result = detail.result
            lines.append(f"### {result.dept_name}")
            lines.append("")

            # 基本信息
            lines.append("#### 基本信息")
            lines.append("")
            lines.append(f"- 科室ID：{result.dept_id}")
            lines.append(f"- 床位数：{result.beds}")
            lines.append(f"- 员工人数：{result.staff_count}")
            lines.append("")

            # 收支概况
            lines.append("#### 收支概况")
            lines.append("")
            lines.append(f"- 总收入：{result.total_revenue:,.2f} 元")
            lines.append(f"- 总成本：{result.total_cost:,.2f} 元")
            lines.append(f"- 净贡献度：{result.net_contribution:,.2f} 元")
            lines.append(f"- 毛利率：{result.gross_margin:.1f}%")
            lines.append(f"- 净利率：{result.net_margin:.1f}%")
            lines.append("")

            # 收入结构
            if detail.revenue_analysis:
                lines.append("#### 收入结构")
                lines.append("")
                lines.append("| 分类 | 金额 | 占比 |")
                lines.append("|------|------|------|")
                for cat, (amount, pct) in sorted(
                    detail.revenue_analysis.category_breakdown.items(),
                    key=lambda x: x[1][0],
                    reverse=True
                ):
                    lines.append(f"| {cat} | {amount:,.0f} | {pct:.1f}% |")
                lines.append("")

            # 成本结构
            if detail.cost_analysis:
                lines.append("#### 成本结构")
                lines.append("")
                lines.append("| 分类 | 金额 | 占比 |")
                lines.append("|------|------|------|")
                for cat, (amount, pct) in sorted(
                    detail.cost_analysis.category_breakdown.items(),
                    key=lambda x: x[1][0],
                    reverse=True
                ):
                    lines.append(f"| {cat} | {amount:,.0f} | {pct:.1f}% |")
                lines.append("")

            # 图表引用
            if self.config.include_chart_references and detail.chart_paths:
                lines.append("#### 图表")
                lines.append("")
                if detail.chart_paths.get('revenue_structure'):
                    lines.append(
                        f"![收入结构]({detail.chart_paths['revenue_structure']})"
                    )
                    lines.append("")
                if detail.chart_paths.get('cost_structure'):
                    lines.append(
                        f"![成本结构]({detail.chart_paths['cost_structure']})"
                    )
                    lines.append("")

            # LLM 报告
            if detail.llm_report:
                lines.append("#### AI 分析")
                lines.append("")
                lines.append(detail.llm_report)
                lines.append("")

            lines.append("---")
            lines.append("")

        return lines

    def _generate_trend_section(
        self,
        all_depts_contribution: dict[str, NetContributionResult]
    ) -> list[str]:
        """生成趋势分析章节"""
        lines = []
        trend_analysis = generate_trend_analysis(all_depts_contribution)
        trend_text = format_trend_analysis_text(trend_analysis)

        if trend_text.strip():
            lines.append("## 趋势分析")
            lines.append("")
            lines.append(trend_text)
            lines.append("")

        return lines

    def _generate_suggestions_section(
        self,
        all_depts_contribution: dict[str, NetContributionResult]
    ) -> list[str]:
        """生成资源配置建议章节"""
        lines = []
        recommendation = generate_investment_recommendation(all_depts_contribution)
        suggestions_text = format_investment_recommendation_text(recommendation)

        if suggestions_text.strip():
            lines.append("## 资源配置建议")
            lines.append("")
            lines.append(suggestions_text)
            lines.append("")

        return lines

    def generate_report_to_file(
        self,
        output_filepath: str,
        all_depts_contribution: dict[str, NetContributionResult],
        data_period: str = "",
        department_details: Optional[dict[str, DepartmentDetailData]] = None,
    ) -> None:
        """
        生成报告并保存到文件

        Args:
            output_filepath: 输出文件路径
            all_depts_contribution: 科室净贡献度结果字典
            data_period: 数据区间说明
            department_details: 科室详情数据字典（可选）
        """
        report = self.generate_report(
            all_depts_contribution=all_depts_contribution,
            data_period=data_period,
            department_details=department_details,
        )

        with open(output_filepath, "w", encoding="utf-8") as f:
            f.write(report)


def generate_department_markdown_report(
    dept_result: NetContributionResult,
    revenue_analysis: Optional[RevenueStructureAnalysis] = None,
    cost_analysis: Optional[CostStructureAnalysis] = None,
    llm_report: Optional[str] = None,
    chart_paths: Optional[dict] = None,
) -> str:
    """
    生成单个科室的 Markdown 报告

    Args:
        dept_result: 科室净贡献度结果
        revenue_analysis: 收入结构分析（可选）
        cost_analysis: 成本结构分析（可选）
        llm_report: LLM 生成的分析报告（可选）
        chart_paths: 图表路径字典（可选）

    Returns:
        Markdown 格式的科室报告
    """
    lines = []

    lines.append(f"# {dept_result.dept_name} 经营分析报告")
    lines.append("")
    lines.append(f"**生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")

    # 基本信息
    lines.append("## 基本信息")
    lines.append("")
    lines.append(f"- 科室ID：{dept_result.dept_id}")
    lines.append(f"- 床位数：{dept_result.beds}")
    lines.append(f"- 员工人数：{dept_result.staff_count}")
    lines.append("")

    # 收支概况
    lines.append("## 收支概况")
    lines.append("")
    lines.append(f"- 总收入：{dept_result.total_revenue:,.2f} 元")
    lines.append(f"- 总成本：{dept_result.total_cost:,.2f} 元")
    lines.append(f"- 净贡献度：{dept_result.net_contribution:,.2f} 元")
    lines.append(f"- 毛利率：{dept_result.gross_margin:.1f}%")
    lines.append(f"- 净利率：{dept_result.net_margin:.1f}%")
    lines.append("")
    lines.append(f"- 每床位净贡献度：{dept_result.net_contribution_per_bed:,.2f} 元")
    lines.append(f"- 每人净贡献度：{dept_result.net_contribution_per_staff:,.2f} 元")
    lines.append("")

    # 排行
    lines.append("## 排行")
    lines.append("")
    lines.append(f"- 净贡献度排行：第 {dept_result.rank} 名")
    if dept_result.rank_by_per_bed:
        lines.append(f"- 每床位净贡献度排行：第 {dept_result.rank_by_per_bed} 名")
    if dept_result.rank_by_per_staff:
        lines.append(f"- 每人净贡献度排行：第 {dept_result.rank_by_per_staff} 名")
    lines.append("")

    # 收入结构
    if revenue_analysis:
        lines.append("## 收入结构")
        lines.append("")
        lines.append("| 分类 | 金额 | 占比 |")
        lines.append("|------|------|------|")
        for cat, (amount, pct) in sorted(
            revenue_analysis.category_breakdown.items(),
            key=lambda x: x[1][0],
            reverse=True
        ):
            lines.append(f"| {cat} | {amount:,.0f} | {pct:.1f}% |")
        lines.append("")

    # 成本结构
    if cost_analysis:
        lines.append("## 成本结构")
        lines.append("")
        lines.append("| 分类 | 金额 | 占比 |")
        lines.append("|------|------|------|")
        for cat, (amount, pct) in sorted(
            cost_analysis.category_breakdown.items(),
            key=lambda x: x[1][0],
            reverse=True
        ):
            lines.append(f"| {cat} | {amount:,.0f} | {pct:.1f}% |")
        lines.append("")

    # 图表
    if chart_paths:
        lines.append("## 图表")
        lines.append("")
        if chart_paths.get('revenue_structure'):
            lines.append(f"![收入结构]({chart_paths['revenue_structure']})")
            lines.append("")
        if chart_paths.get('cost_structure'):
            lines.append(f"![成本结构]({chart_paths['cost_structure']})")
            lines.append("")

    # LLM 报告
    if llm_report:
        lines.append("## AI 分析")
        lines.append("")
        lines.append(llm_report)
        lines.append("")

    return "\n".join(lines)


def generate_ranking_markdown_table(
    all_depts_contribution: dict[str, NetContributionResult]
) -> str:
    """
    生成科室净贡献度排行的 Markdown 表格

    Args:
        all_depts_contribution: 科室净贡献度结果字典

    Returns:
        Markdown 格式的排行表格
    """
    results = sorted(
        all_depts_contribution.values(),
        key=lambda x: x.net_contribution,
        reverse=True
    )

    lines = []
    lines.append("| 排行 | 科室 | 总收入 | 总成本 | 净贡献度 | 净利率 | 趋势 |")
    lines.append("|------|------|--------|--------|----------|--------|------|")

    for dept in results:
        trend = ""
        if dept.net_contribution_trend:
            trend = f"{dept.net_contribution_trend} {dept.trend_change_pct:+.1f}%"
        margin_str = f"{dept.net_margin:.1f}%" if dept.net_margin else "N/A"
        lines.append(
            f"| {dept.rank} | {dept.dept_name} | "
            f"{dept.total_revenue:,.0f} | {dept.total_cost:,.0f} | "
            f"{dept.net_contribution:,.0f} | {margin_str} | {trend} |"
        )

    return "\n".join(lines)
