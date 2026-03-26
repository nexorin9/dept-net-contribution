"""
revenue_analyzer 模块单元测试
"""

import pytest

from src.models import DepartmentRevenueSummary
from src.revenue_analyzer import (
    analyze_revenue_structure,
    calculate_revenue_growth,
    identify_high_value_projects,
    analyze_revenue_concentration,
    get_revenue_summary_stats,
    format_revenue_analysis_text,
)


# 测试数据：科室收入汇总
@pytest.fixture
def sample_dept_revenue_summary():
    """提供测试用的科室收入汇总数据"""
    summaries = {
        "D001": DepartmentRevenueSummary(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=5000000.0,
            revenue_by_category={
                "药品收入": 2000000.0,
                "检查收入": 1500000.0,
                "手术收入": 800000.0,
                "诊疗收入": 500000.0,
                "床位收入": 200000.0,
            },
            revenue_per_bed=50000.0,
            revenue_per_staff=100000.0,
            top_categories=[]
        ),
        "D002": DepartmentRevenueSummary(
            dept_id="D002",
            dept_name="ICU",
            total_revenue=3000000.0,
            revenue_by_category={
                "药品收入": 1200000.0,
                "检查收入": 800000.0,
                "护理收入": 600000.0,
                "诊疗收入": 400000.0,
            },
            revenue_per_bed=30000.0,
            revenue_per_staff=75000.0,
            top_categories=[]
        ),
        "D003": DepartmentRevenueSummary(
            dept_id="D003",
            dept_name="骨科",
            total_revenue=4000000.0,
            revenue_by_category={
                "手术收入": 2500000.0,
                "药品收入": 800000.0,
                "检查收入": 500000.0,
                "诊疗收入": 200000.0,
            },
            revenue_per_bed=40000.0,
            revenue_per_staff=80000.0,
            top_categories=[]
        ),
    }
    return summaries


@pytest.fixture
def previous_dept_revenue_summary():
    """提供上期科室收入汇总数据（用于趋势分析）"""
    summaries = {
        "D001": DepartmentRevenueSummary(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=4500000.0,
            revenue_by_category={
                "药品收入": 1900000.0,
                "检查收入": 1300000.0,
                "手术收入": 700000.0,
                "诊疗收入": 400000.0,
                "床位收入": 200000.0,
            },
            revenue_per_bed=45000.0,
            revenue_per_staff=90000.0,
            top_categories=[]
        ),
        "D002": DepartmentRevenueSummary(
            dept_id="D002",
            dept_name="ICU",
            total_revenue=3200000.0,
            revenue_by_category={
                "药品收入": 1300000.0,
                "检查收入": 850000.0,
                "护理收入": 650000.0,
                "诊疗收入": 400000.0,
            },
            revenue_per_bed=32000.0,
            revenue_per_staff=80000.0,
            top_categories=[]
        ),
        "D003": DepartmentRevenueSummary(
            dept_id="D003",
            dept_name="骨科",
            total_revenue=3800000.0,
            revenue_by_category={
                "手术收入": 2300000.0,
                "药品收入": 750000.0,
                "检查收入": 500000.0,
                "诊疗收入": 250000.0,
            },
            revenue_per_bed=38000.0,
            revenue_per_staff=76000.0,
            top_categories=[]
        ),
    }
    return summaries


class TestAnalyzeRevenueStructure:
    """测试收入结构分析"""

    def test_analyze_basic_structure(self, sample_dept_revenue_summary):
        """测试基本收入结构分析"""
        results = analyze_revenue_structure(sample_dept_revenue_summary)

        assert "D001" in results
        assert "D002" in results
        assert "D003" in results

        # 验证心内科分析结果
        d001_result = results["D001"]
        assert d001_result.dept_name == "心内科"
        assert d001_result.total_revenue == 5000000.0
        assert d001_result.concentration_ratio > 0

    def test_category_breakdown_percentages(self, sample_dept_revenue_summary):
        """测试分类占比计算"""
        results = analyze_revenue_structure(sample_dept_revenue_summary)

        d001_result = results["D001"]
        # 药品收入占比应为 2000000/5000000 = 40%
        assert "药品收入" in d001_result.category_breakdown
        drug_amount, drug_pct = d001_result.category_breakdown["药品收入"]
        assert drug_amount == 2000000.0
        assert abs(drug_pct - 40.0) < 0.1

    def test_top_categories(self, sample_dept_revenue_summary):
        """测试Top3分类"""
        results = analyze_revenue_structure(sample_dept_revenue_summary)

        d001_result = results["D001"]
        assert len(d001_result.top_categories) == 3
        # 第一个应该是药品收入（200万）
        assert d001_result.top_categories[0]["category"] == "药品收入"
        assert d001_result.top_categories[0]["amount"] == 2000000.0

    def test_concentration_ratio(self, sample_dept_revenue_summary):
        """测试集中度计算"""
        results = analyze_revenue_structure(sample_dept_revenue_summary)

        d001_result = results["D001"]
        # Top3: 药品(200万) + 检查(150万) + 手术(80万) = 430万
        # 集中度 = 430/500 = 86%
        assert d001_result.concentration_ratio > 80.0
        assert d001_result.concentration_ratio <= 100.0

    def test_empty_summary(self):
        """测试空数据"""
        results = analyze_revenue_structure({})
        assert len(results) == 0


class TestCalculateRevenueGrowth:
    """测试收入增长分析"""

    def test_growth_calculation(self, sample_dept_revenue_summary, previous_dept_revenue_summary):
        """测试增长计算"""
        results = calculate_revenue_growth(sample_dept_revenue_summary, previous_dept_revenue_summary)

        assert "D001" in results
        d001_result = results["D001"]

        # 心内科：500万 - 450万 = 50万增长
        assert d001_result.growth_amount == 500000.0
        # 增长率：50/450 = 11.11%
        assert abs(d001_result.growth_rate - 11.11) < 0.1
        assert d001_result.trend == "上升"

    def test_decline_detection(self, sample_dept_revenue_summary, previous_dept_revenue_summary):
        """测试下降检测"""
        results = calculate_revenue_growth(sample_dept_revenue_summary, previous_dept_revenue_summary)

        # ICU：300万 - 320万 = -20万，下降
        d002_result = results["D002"]
        assert d002_result.growth_amount == -200000.0
        assert d002_result.trend == "下降"

    def test_no_previous_data(self, sample_dept_revenue_summary):
        """测试无上期数据"""
        results = calculate_revenue_growth(sample_dept_revenue_summary, None)
        assert len(results) == 0

    def test_flat_trend(self, sample_dept_revenue_summary, previous_dept_revenue_summary):
        """测试持平趋势（变化小于5%）"""
        # 创建一个变化在5%以内的科室
        prev_summary = {
            "D001": DepartmentRevenueSummary(
                dept_id="D001",
                dept_name="骨科",
                total_revenue=3820000.0,
                revenue_by_category={"手术收入": 3820000.0},
                revenue_per_bed=38200.0,
                revenue_per_staff=76400.0,
                top_categories=[]
            )
        }
        curr_summary = {
            "D001": DepartmentRevenueSummary(
                dept_id="D001",
                dept_name="骨科",
                total_revenue=3850000.0,
                revenue_by_category={"手术收入": 3850000.0},
                revenue_per_bed=38500.0,
                revenue_per_staff=77000.0,
                top_categories=[]
            )
        }

        results = calculate_revenue_growth(curr_summary, prev_summary)
        d001_result = results["D001"]
        # 增长率约 0.78%，应判定为持平
        assert d001_result.trend == "持平"


class TestIdentifyHighValueProjects:
    """测试高价值项目识别"""

    def test_high_value_identification(self, sample_dept_revenue_summary):
        """测试高价值项目识别"""
        results = identify_high_value_projects(sample_dept_revenue_summary)

        assert "D001" in results
        d001_projects = results["D001"]
        assert len(d001_projects) > 0

        # 第一个应该是毛利率最高的
        first_project = d001_projects[0]
        assert hasattr(first_project, 'category')
        assert hasattr(first_project, 'gross_margin')
        assert hasattr(first_project, 'revenue')
        assert hasattr(first_project, 'margin_share')

    def test_custom_margins(self, sample_dept_revenue_summary):
        """测试自定义毛利率"""
        custom_margins = {
            "手术收入": 0.70,
            "药品收入": 0.10,
            "床位收入": 0.30,  # 降低床位收入毛利率，使其排在手术收入之后
        }
        results = identify_high_value_projects(sample_dept_revenue_summary, custom_margins)

        d001_projects = results["D001"]
        # 手术收入毛利率最高（0.7），应该排第一
        assert d001_projects[0].category == "手术收入"
        assert d001_projects[0].gross_margin == 0.70

    def test_default_margins(self, sample_dept_revenue_summary):
        """测试默认毛利率"""
        results = identify_high_value_projects(sample_dept_revenue_summary)

        d003_projects = results["D003"]
        # 骨科Top1是手术收入，默认毛利率0.6
        assert d003_projects[0].category == "手术收入"
        assert d003_projects[0].gross_margin == 0.60


class TestAnalyzeRevenueConcentration:
    """测试收入集中度分析"""

    def test_concentration_analysis(self, sample_dept_revenue_summary):
        """测试集中度分析"""
        results = analyze_revenue_concentration(sample_dept_revenue_summary)

        assert "D001" in results
        d001_result = results["D001"]

        # Top1 应该是药品收入（200万，占40%）
        assert d001_result.top1_category == "药品收入"
        assert d001_result.top1_amount == 2000000.0
        assert abs(d001_result.top1_ratio - 40.0) < 0.1

        # Top3 应该包含 药品、检查、手术
        assert len(d001_result.top3_categories) == 3

        # Top3占比：(200+150+80)/500 = 86%
        assert d001_result.top3_ratio > 80.0

    def test_concentration_flag(self, sample_dept_revenue_summary):
        """测试集中度标志"""
        results = analyze_revenue_concentration(sample_dept_revenue_summary)

        d001_result = results["D001"]
        # 心内科 Top1=40% (<50%), Top3=86% (>80%)，应标记为集中
        assert d001_result.is_concentrated is True

    def test_high_concentration_flag(self):
        """测试高度集中标志"""
        # 创建一个 Top1 占 60% 的科室
        summary = {
            "D001": DepartmentRevenueSummary(
                dept_id="D001",
                dept_name="某专科",
                total_revenue=1000000.0,
                revenue_by_category={
                    "手术收入": 600000.0,  # 60%
                    "药品收入": 200000.0,
                    "检查收入": 200000.0,
                },
                revenue_per_bed=10000.0,
                revenue_per_staff=20000.0,
                top_categories=[]
            )
        }

        results = analyze_revenue_concentration(summary)
        d001_result = results["D001"]

        # Top1=60% > 50%，应标记为集中
        assert d001_result.top1_ratio == 60.0
        assert d001_result.is_concentrated is True


class TestGetRevenueSummaryStats:
    """测试收入汇总统计"""

    def test_summary_stats(self, sample_dept_revenue_summary):
        """测试汇总统计"""
        stats = get_revenue_summary_stats(sample_dept_revenue_summary)

        # 总收入：500万 + 300万 + 400万 = 1200万
        assert stats["total_revenue"] == 12000000.0

        # 平均收入：1200万 / 3 = 400万
        assert stats["avg_revenue"] == 4000000.0

        # 最高：500万（心内科）
        assert stats["max_revenue"] == 5000000.0
        assert stats["top_department"] == "心内科"

        # 最低：300万（ICU）
        assert stats["min_revenue"] == 3000000.0
        assert stats["bottom_department"] == "ICU"

        assert stats["dept_count"] == 3
        assert stats["revenue_range"] == 2000000.0

    def test_empty_stats(self):
        """测试空数据统计"""
        stats = get_revenue_summary_stats({})
        assert len(stats) == 0


class TestFormatRevenueAnalysisText:
    """测试文本格式化"""

    def test_format_text(self, sample_dept_revenue_summary):
        """测试格式化输出"""
        results = analyze_revenue_structure(sample_dept_revenue_summary)
        d001_result = results["D001"]

        text = format_revenue_analysis_text(d001_result)

        assert "心内科" in text
        assert "总收入: 5,000,000.00 元" in text
        assert "药品收入" in text
        assert "Top3" in text
        assert "集中度" in text
