"""
科室净贡献度排行系统 - Markdown 报告生成模块测试

测试 Markdown 报告生成功能。
"""

import os
import sys
import tempfile

import pytest

# 确保可以导入 src 模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models import NetContributionResult
from src.revenue_analyzer import RevenueStructureAnalysis
from src.cost_analyzer import CostStructureAnalysis
from src.markdown_report import (
    MarkdownReportGenerator,
    MarkdownReportConfig,
    DepartmentDetailData,
    generate_department_markdown_report,
    generate_ranking_markdown_table,
)


@pytest.fixture
def sample_dept_result():
    """创建示例科室净贡献度结果"""
    return NetContributionResult(
        dept_id="D001",
        dept_name="心内科",
        beds=50,
        staff_count=30,
        total_revenue=5000000.0,
        revenue_drug=2000000.0,
        revenue_examination=1500000.0,
        revenue_treatment=1000000.0,
        revenue_surgery=500000.0,
        total_cost=4000000.0,
        direct_cost=3500000.0,
        cost_personnel=2000000.0,
        cost_consumable=1000000.0,
        cost_equipment=300000.0,
        cost_management=500000.0,
        gross_contribution=1500000.0,
        net_contribution=1000000.0,
        gross_margin=30.0,
        net_margin=20.0,
        net_contribution_per_bed=20000.0,
        net_contribution_per_staff=33333.33,
        rank=1,
        rank_by_per_bed=1,
        rank_by_per_staff=1,
        net_contribution_trend="上升",
        trend_change_pct=15.5,
    )


@pytest.fixture
def sample_loss_dept_result():
    """创建示例亏损科室净贡献度结果"""
    return NetContributionResult(
        dept_id="D002",
        dept_name="ICU",
        beds=20,
        staff_count=25,
        total_revenue=2000000.0,
        revenue_drug=500000.0,
        revenue_examination=600000.0,
        revenue_treatment=500000.0,
        revenue_surgery=400000.0,
        total_cost=2500000.0,
        direct_cost=2200000.0,
        cost_personnel=1500000.0,
        cost_consumable=500000.0,
        cost_equipment=200000.0,
        cost_management=300000.0,
        gross_contribution=-200000.0,
        net_contribution=-500000.0,
        gross_margin=-10.0,
        net_margin=-25.0,
        net_contribution_per_bed=-25000.0,
        net_contribution_per_staff=-20000.0,
        rank=8,
        rank_by_per_bed=8,
        rank_by_per_staff=8,
        net_contribution_trend="下降",
        trend_change_pct=-10.2,
    )


@pytest.fixture
def sample_dept_results(sample_dept_result, sample_loss_dept_result):
    """创建多个科室结果字典"""
    # 添加排行
    sample_loss_dept_result.rank = 8

    return {
        "D001": sample_dept_result,
        "D002": sample_loss_dept_result,
    }


@pytest.fixture
def sample_revenue_analysis():
    """创建示例收入结构分析"""
    return RevenueStructureAnalysis(
        dept_id="D001",
        dept_name="心内科",
        total_revenue=5000000.0,
        category_breakdown={
            "药品": (2000000.0, 40.0),
            "检查": (1500000.0, 30.0),
            "诊疗": (1000000.0, 20.0),
            "手术": (500000.0, 10.0),
        },
        top_categories=["药品", "检查", "诊疗"],
        concentration_ratio=70.0,
    )


@pytest.fixture
def sample_cost_analysis():
    """创建示例成本结构分析"""
    return CostStructureAnalysis(
        dept_id="D001",
        dept_name="心内科",
        total_cost=4000000.0,
        category_breakdown={
            "人力": (2000000.0, 50.0),
            "耗材": (1000000.0, 25.0),
            "设备折旧": (300000.0, 7.5),
            "管理分摊": (500000.0, 12.5),
            "能源": (200000.0, 5.0),
        },
        top_categories=["人力", "耗材", "管理分摊"],
        concentration_ratio=87.5,
        cost_per_bed=80000.0,
        cost_per_staff=133333.33,
    )


class TestMarkdownReportGenerator:
    """测试 MarkdownReportGenerator 类"""

    def test_init_default_config(self):
        """测试默认配置初始化"""
        generator = MarkdownReportGenerator()
        assert generator.config.include_header is True
        assert generator.config.include_summary is True
        assert generator.config.include_ranking_table is True
        assert generator.config.include_department_details is True
        assert generator.config.include_suggestions is True
        assert generator.config.include_chart_references is True

    def test_init_custom_config(self):
        """测试自定义配置初始化"""
        config = MarkdownReportConfig(
            include_header=False,
            include_summary=False,
            include_chart_references=False,
        )
        generator = MarkdownReportGenerator(config)
        assert generator.config.include_header is False
        assert generator.config.include_summary is False
        assert generator.config.include_chart_references is False

    def test_generate_report_empty(self):
        """测试空数据生成报告"""
        generator = MarkdownReportGenerator()
        report = generator.generate_report({})
        assert "# 科室净贡献度分析报告" in report
        assert "暂无科室数据" in report

    def test_generate_report_with_data(
        self,
        sample_dept_results,
        sample_revenue_analysis,
        sample_cost_analysis,
    ):
        """测试生成完整报告"""
        generator = MarkdownReportGenerator()

        # 创建科室详情
        dept_details = {
            "D001": DepartmentDetailData(
                result=sample_dept_results["D001"],
                revenue_analysis=sample_revenue_analysis,
                cost_analysis=sample_cost_analysis,
            )
        }

        report = generator.generate_report(
            all_depts_contribution=sample_dept_results,
            data_period="2026-01",
            department_details=dept_details,
        )

        # 验证报告包含各个部分
        assert "# 科室净贡献度分析报告" in report
        assert "2026-01" in report
        assert "全院经营概览" in report
        assert "心内科" in report
        assert "ICU" in report
        assert "科室净贡献度排行表" in report
        assert "科室详情分析" in report
        assert "趋势分析" in report
        assert "资源配置建议" in report

    def test_generate_report_to_file(
        self,
        sample_dept_results,
    ):
        """测试生成报告并保存到文件"""
        generator = MarkdownReportGenerator()

        with tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.md',
            delete=False,
            encoding='utf-8'
        ) as f:
            temp_path = f.name

        try:
            generator.generate_report_to_file(
                output_filepath=temp_path,
                all_depts_contribution=sample_dept_results,
                data_period="2026-01",
            )

            # 验证文件内容
            with open(temp_path, 'r', encoding='utf-8') as f:
                content = f.read()
            assert "# 科室净贡献度分析报告" in content
            assert "心内科" in content
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestDepartmentDetailData:
    """测试 DepartmentDetailData 类"""

    def test_init_default(self, sample_dept_result):
        """测试默认初始化"""
        detail = DepartmentDetailData(result=sample_dept_result)
        assert detail.result == sample_dept_result
        assert detail.revenue_analysis is None
        assert detail.cost_analysis is None
        assert detail.llm_report is None
        assert detail.chart_paths == {}

    def test_init_full(
        self,
        sample_dept_result,
        sample_revenue_analysis,
        sample_cost_analysis,
    ):
        """测试完整初始化"""
        chart_paths = {
            'revenue_structure': 'output/revenue_D001.png',
            'cost_structure': 'output/cost_D001.png',
        }
        detail = DepartmentDetailData(
            result=sample_dept_result,
            revenue_analysis=sample_revenue_analysis,
            cost_analysis=sample_cost_analysis,
            llm_report="这是一个测试报告",
            chart_paths=chart_paths,
        )
        assert detail.revenue_analysis == sample_revenue_analysis
        assert detail.cost_analysis == sample_cost_analysis
        assert detail.llm_report == "这是一个测试报告"
        assert detail.chart_paths == chart_paths


class TestGenerateDepartmentMarkdownReport:
    """测试 generate_department_markdown_report 函数"""

    def test_basic_report(self, sample_dept_result):
        """测试生成基本科室报告"""
        report = generate_department_markdown_report(sample_dept_result)

        assert "# 心内科 经营分析报告" in report
        assert "生成时间" in report
        assert "基本信息" in report
        assert "收支概况" in report
        assert "排行" in report
        assert "心内科" in report
        assert "5,000,000" in report  # 总收入（带逗号格式化）
        assert "4,000,000" in report  # 总成本（带逗号格式化）

    def test_report_with_analyses(
        self,
        sample_dept_result,
        sample_revenue_analysis,
        sample_cost_analysis,
    ):
        """测试带分析的科室报告"""
        report = generate_department_markdown_report(
            dept_result=sample_dept_result,
            revenue_analysis=sample_revenue_analysis,
            cost_analysis=sample_cost_analysis,
        )

        assert "收入结构" in report
        assert "成本结构" in report
        assert "药品" in report
        assert "人力" in report

    def test_report_with_llm(
        self,
        sample_dept_result,
    ):
        """测试带 LLM 报告的科室报告"""
        llm_text = "心内科整体经营状况良好..."
        report = generate_department_markdown_report(
            dept_result=sample_dept_result,
            llm_report=llm_text,
        )

        assert "AI 分析" in report
        assert llm_text in report

    def test_report_with_charts(
        self,
        sample_dept_result,
    ):
        """测试带图表的科室报告"""
        chart_paths = {
            'revenue_structure': 'output/revenue_D001.png',
            'cost_structure': 'output/cost_D001.png',
        }
        report = generate_department_markdown_report(
            dept_result=sample_dept_result,
            chart_paths=chart_paths,
        )

        assert "图表" in report
        assert "revenue_D001.png" in report
        assert "cost_D001.png" in report


class TestGenerateRankingMarkdownTable:
    """测试 generate_ranking_markdown_table 函数"""

    def test_basic_table(self, sample_dept_results):
        """测试生成基本排行表"""
        table = generate_ranking_markdown_table(sample_dept_results)

        assert "| 排行 |" in table
        assert "| 科室 |" in table
        assert "| 总收入 |" in table
        assert "| 净贡献度 |" in table
        assert "心内科" in table
        assert "ICU" in table

    def test_sorted_by_net_contribution(self, sample_dept_results):
        """测试按净贡献度排序"""
        table = generate_ranking_markdown_table(sample_dept_results)
        lines = table.split('\n')

        # 找到心内科和ICU在表中的位置
        xin_index = None
        icu_index = None
        for i, line in enumerate(lines):
            if "心内科" in line:
                xin_index = i
            if "ICU" in line:
                icu_index = i

        # 心内科净贡献度为正，应该排在前面
        assert xin_index is not None
        assert icu_index is not None
        # 心内科排在ICU前面（净贡献度更高的排前面）
        assert xin_index < icu_index, "心内科应该排在ICU前面"

    def test_empty_data(self):
        """测试空数据"""
        table = generate_ranking_markdown_table({})
        lines = table.split('\n')
        # 表头应该存在
        assert "| 排行 |" in lines[0]


class TestMarkdownReportConfig:
    """测试 MarkdownReportConfig 类"""

    def test_default_values(self):
        """测试默认配置值"""
        config = MarkdownReportConfig()
        assert config.include_header is True
        assert config.include_summary is True
        assert config.include_ranking_table is True
        assert config.include_department_details is True
        assert config.include_suggestions is True
        assert config.include_chart_references is True
        assert config.chart_base_path == "output"

    def test_custom_values(self):
        """测试自定义配置值"""
        config = MarkdownReportConfig(
            include_header=False,
            include_summary=True,
            include_ranking_table=False,
            include_department_details=False,
            include_suggestions=False,
            include_chart_references=False,
            chart_base_path="charts",
        )
        assert config.include_header is False
        assert config.include_summary is True
        assert config.include_ranking_table is False
        assert config.include_department_details is False
        assert config.include_suggestions is False
        assert config.include_chart_references is False
        assert config.chart_base_path == "charts"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
