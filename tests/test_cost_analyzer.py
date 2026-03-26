"""
cost_analyzer 模块单元测试
"""

import pytest

from src.models import DepartmentCostSummary
from src.cost_analyzer import (
    CostAnomaly,
    analyze_cost_structure,
    calculate_cost_growth,
    detect_cost_anomalies,
    analyze_cost_efficiency,
    get_cost_summary_stats,
    format_cost_analysis_text,
    format_cost_anomaly_text,
)


# 测试数据：科室成本汇总
@pytest.fixture
def sample_dept_cost_summary():
    """提供测试用的科室成本汇总数据"""
    summaries = {
        "D001": DepartmentCostSummary(
            dept_id="D001",
            dept_name="心内科",
            total_cost=3865000.0,
            cost_by_category={
                "人力成本": 1680000.0,
                "药品耗材": 1420000.0,
                "设备折旧": 280000.0,
                "能耗成本": 125000.0,
                "管理分摊": 320000.0,
            },
            cost_per_bed=77300.0,
            cost_per_staff=193250.0,
            management_allocation=320000.0
        ),
        "D002": DepartmentCostSummary(
            dept_id="D002",
            dept_name="ICU",
            total_cost=3225000.0,
            cost_by_category={
                "人力成本": 1440000.0,
                "药品耗材": 980000.0,
                "设备折旧": 420000.0,
                "能耗成本": 98000.0,
                "管理分摊": 285000.0,
            },
            cost_per_bed=80500.0,
            cost_per_staff=230357.0,
            management_allocation=285000.0
        ),
        "D003": DepartmentCostSummary(
            dept_id="D003",
            dept_name="骨科",
            total_cost=2945000.0,
            cost_by_category={
                "人力成本": 1320000.0,
                "药品耗材": 1050000.0,
                "设备折旧": 220000.0,
                "能耗成本": 88000.0,
                "管理分摊": 265000.0,
            },
            cost_per_bed=58900.0,
            cost_per_staff=168857.0,
            management_allocation=265000.0
        ),
    }
    return summaries


@pytest.fixture
def previous_dept_cost_summary():
    """提供上期科室成本汇总数据（用于趋势分析）"""
    summaries = {
        "D001": DepartmentCostSummary(
            dept_id="D001",
            dept_name="心内科",
            total_cost=3685000.0,
            cost_by_category={
                "人力成本": 1620000.0,
                "药品耗材": 1380000.0,
                "设备折旧": 280000.0,
                "能耗成本": 120000.0,
                "管理分摊": 285000.0,
            },
            cost_per_bed=73700.0,
            cost_per_staff=184250.0,
            management_allocation=285000.0
        ),
        "D002": DepartmentCostSummary(
            dept_id="D002",
            dept_name="ICU",
            total_cost=3125000.0,
            cost_by_category={
                "人力成本": 1400000.0,
                "药品耗材": 950000.0,
                "设备折旧": 420000.0,
                "能耗成本": 95000.0,
                "管理分摊": 260000.0,
            },
            cost_per_bed=78125.0,
            cost_per_staff=223214.0,
            management_allocation=260000.0
        ),
        "D003": DepartmentCostSummary(
            dept_id="D003",
            dept_name="骨科",
            total_cost=2900000.0,
            cost_by_category={
                "人力成本": 1300000.0,
                "药品耗材": 1030000.0,
                "设备折旧": 220000.0,
                "能耗成本": 85000.0,
                "管理分摊": 265000.0,
            },
            cost_per_bed=58000.0,
            cost_per_staff=165714.0,
            management_allocation=265000.0
        ),
    }
    return summaries


class TestAnalyzeCostStructure:
    """测试成本结构分析"""

    def test_analyze_basic_structure(self, sample_dept_cost_summary):
        """测试基本成本结构分析"""
        results = analyze_cost_structure(sample_dept_cost_summary)

        assert "D001" in results
        assert "D002" in results
        assert "D003" in results

        # 验证心内科分析结果
        d001_result = results["D001"]
        assert d001_result.dept_name == "心内科"
        assert d001_result.total_cost == 3865000.0
        assert d001_result.concentration_ratio > 0

    def test_category_breakdown_percentages(self, sample_dept_cost_summary):
        """测试分类占比计算"""
        results = analyze_cost_structure(sample_dept_cost_summary)

        d001_result = results["D001"]
        # 人力成本占比应为 1680000/3865000 ≈ 43.47%
        assert "人力成本" in d001_result.category_breakdown
        labor_amount, labor_pct = d001_result.category_breakdown["人力成本"]
        assert labor_amount == 1680000.0
        assert abs(labor_pct - 43.47) < 0.1

    def test_top_categories(self, sample_dept_cost_summary):
        """测试Top3分类"""
        results = analyze_cost_structure(sample_dept_cost_summary)

        d001_result = results["D001"]
        assert len(d001_result.top_categories) == 3
        # 第一个应该是人力成本（168万）
        assert d001_result.top_categories[0]["category"] == "人力成本"
        assert d001_result.top_categories[0]["amount"] == 1680000.0

    def test_concentration_ratio(self, sample_dept_cost_summary):
        """测试集中度计算"""
        results = analyze_cost_structure(sample_dept_cost_summary)

        d001_result = results["D001"]
        # Top3: 人力(168万) + 药品耗材(142万) + 管理分摊(32万) = 342万
        # 集中度 ≈ 342/386.5 ≈ 88.5%
        assert d001_result.concentration_ratio > 85.0
        assert d001_result.concentration_ratio <= 100.0

    def test_empty_summary(self):
        """测试空数据"""
        results = analyze_cost_structure({})
        assert len(results) == 0

    def test_cost_efficiency_metrics(self, sample_dept_cost_summary):
        """测试成本效率指标"""
        results = analyze_cost_structure(sample_dept_cost_summary)

        d001_result = results["D001"]
        assert d001_result.cost_per_bed == 77300.0
        assert d001_result.cost_per_staff == 193250.0


class TestCalculateCostGrowth:
    """测试成本增长分析"""

    def test_growth_calculation(self, sample_dept_cost_summary, previous_dept_cost_summary):
        """测试增长计算"""
        results = calculate_cost_growth(sample_dept_cost_summary, previous_dept_cost_summary)

        assert "D001" in results
        d001_result = results["D001"]

        # 心内科：3865000 - 3685000 = 180000增长
        assert d001_result.growth_amount == 180000.0
        # 增长率：180000/3685000 ≈ 4.88%
        assert abs(d001_result.growth_rate - 4.88) < 0.1
        assert d001_result.trend == "持平"  # 小于5%

    def test_decline_detection(self, sample_dept_cost_summary, previous_dept_cost_summary):
        """测试下降检测（通过构造数据）"""
        # 创建一个成本下降的科室
        curr_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=3500000.0,
                cost_by_category={"人力成本": 1500000.0, "药品耗材": 1300000.0},
                cost_per_bed=70000.0,
                cost_per_staff=175000.0,
                management_allocation=0.0
            )
        }
        prev_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=3800000.0,
                cost_by_category={"人力成本": 1600000.0, "药品耗材": 1400000.0},
                cost_per_bed=76000.0,
                cost_per_staff=190000.0,
                management_allocation=0.0
            )
        }

        results = calculate_cost_growth(curr_summary, prev_summary)
        d001_result = results["D001"]
        assert d001_result.growth_amount == -300000.0
        assert d001_result.trend == "下降"

    def test_no_previous_data(self, sample_dept_cost_summary):
        """测试无上期数据"""
        results = calculate_cost_growth(sample_dept_cost_summary, None)
        assert len(results) == 0

    def test_rising_trend(self):
        """测试上升趋势"""
        curr_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=4500000.0,
                cost_by_category={"人力成本": 2000000.0},
                cost_per_bed=90000.0,
                cost_per_staff=225000.0,
                management_allocation=0.0
            )
        }
        prev_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=3600000.0,
                cost_by_category={"人力成本": 1600000.0},
                cost_per_bed=72000.0,
                cost_per_staff=180000.0,
                management_allocation=0.0
            )
        }

        results = calculate_cost_growth(curr_summary, prev_summary)
        d001_result = results["D001"]
        # 增长25%，应判定为上升
        assert d001_result.growth_rate == 25.0
        assert d001_result.trend == "上升"


class TestDetectCostAnomalies:
    """测试成本异常检测"""

    def test_anomaly_detection_high_growth(self):
        """测试高增长异常检测"""
        curr_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=4800000.0,
                cost_by_category={"人力成本": 2000000.0, "药品耗材": 1800000.0},
                cost_per_bed=96000.0,
                cost_per_staff=240000.0,
                management_allocation=0.0
            )
        }
        prev_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=3600000.0,
                cost_by_category={"人力成本": 1600000.0, "药品耗材": 1300000.0},
                cost_per_bed=72000.0,
                cost_per_staff=180000.0,
                management_allocation=0.0
            )
        }

        results = detect_cost_anomalies(curr_summary, prev_summary, threshold=20.0)

        assert "D001" in results
        d001_anomalies = results["D001"]
        assert len(d001_anomalies) > 0
        # 增长率33.3% > 20%，应检测到异常
        assert any(a.anomaly_type == "cost_spike" for a in d001_anomalies)

    def test_no_anomaly_when_normal(self, sample_dept_cost_summary, previous_dept_cost_summary):
        """测试正常情况无异常"""
        results = detect_cost_anomalies(sample_dept_cost_summary, previous_dept_cost_summary, threshold=20.0)
        # 所有科室增长率都小于5%，不应有cost_spike异常
        for dept_anomalies in results.values():
            assert not any(a.anomaly_type == "cost_spike" for a in dept_anomalies)

    def test_category_anomaly_detection(self):
        """测试单项成本异常检测"""
        curr_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=4000000.0,
                cost_by_category={"人力成本": 1600000.0, "药品耗材": 1600000.0},
                cost_per_bed=80000.0,
                cost_per_staff=200000.0,
                management_allocation=0.0
            )
        }
        prev_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=3200000.0,
                cost_by_category={"人力成本": 1600000.0, "药品耗材": 1000000.0},
                cost_per_bed=64000.0,
                cost_per_staff=160000.0,
                management_allocation=0.0
            )
        }

        results = detect_cost_anomalies(curr_summary, prev_summary, threshold=20.0)

        assert "D001" in results
        d001_anomalies = results["D001"]
        # 药品耗材增长60%，应检测到单项异常
        assert any(a.anomaly_type == "rapid_growth" and "药品耗材" in a.description for a in d001_anomalies)

    def test_no_previous_data(self, sample_dept_cost_summary):
        """测试无上期数据"""
        results = detect_cost_anomalies(sample_dept_cost_summary, None)
        assert len(results) == 0


class TestAnalyzeCostEfficiency:
    """测试成本效率分析"""

    def test_efficiency_analysis_basic(self, sample_dept_cost_summary):
        """测试基本效率分析"""
        results = analyze_cost_efficiency(sample_dept_cost_summary)

        assert "D001" in results
        d001_result = results["D001"]

        assert d001_result.dept_name == "心内科"
        assert d001_result.cost_per_bed == 77300.0
        assert d001_result.cost_per_staff == 193250.0

    def test_cost_ratio_calculation(self, sample_dept_cost_summary):
        """测试成本占比计算"""
        results = analyze_cost_efficiency(sample_dept_cost_summary)

        d001_result = results["D001"]
        # 人力成本占比：1680000/3865000 ≈ 43.47%
        assert abs(d001_result.labor_cost_ratio - 43.47) < 0.1
        # 耗材成本占比：1420000/3865000 ≈ 36.74%
        assert abs(d001_result.material_cost_ratio - 36.74) < 0.1
        # 设备折旧占比：280000/3865000 ≈ 7.24%
        assert abs(d001_result.equipment_cost_ratio - 7.24) < 0.1

    def test_cost_per_revenue_ratio(self, sample_dept_cost_summary):
        """测试成本收入比计算"""
        dept_revenue = {
            "D001": 5000000.0,
            "D002": 3000000.0,
            "D003": 4000000.0,
        }

        results = analyze_cost_efficiency(sample_dept_cost_summary, dept_revenue)

        d001_result = results["D001"]
        # 成本收入比：3865000/5000000 = 0.773
        assert abs(d001_result.cost_per_revenue - 0.773) < 0.01

    def test_high_efficiency_flag(self):
        """测试高效科室标记"""
        # D001成本低于D002
        dept_cost_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=3000000.0,
                cost_by_category={"人力成本": 1500000.0},
                cost_per_bed=50000.0,
                cost_per_staff=150000.0,
                management_allocation=0.0
            ),
            "D002": DepartmentCostSummary(
                dept_id="D002",
                dept_name="ICU",
                total_cost=5000000.0,
                cost_by_category={"人力成本": 2500000.0},
                cost_per_bed=100000.0,
                cost_per_staff=300000.0,
                management_allocation=0.0
            ),
        }

        results = analyze_cost_efficiency(dept_cost_summary)

        # D001的cost_per_bed和cost_per_staff都低于D002的平均值
        assert results["D001"].is_high_efficiency is True
        assert results["D002"].is_high_efficiency is False


class TestGetCostSummaryStats:
    """测试成本汇总统计"""

    def test_summary_stats(self, sample_dept_cost_summary):
        """测试汇总统计"""
        stats = get_cost_summary_stats(sample_dept_cost_summary)

        # 总成本：3865000 + 3225000 + 2945000 = 10035000
        assert stats["total_cost"] == 10035000.0

        # 平均成本：10035000 / 3 ≈ 3345000
        assert abs(stats["avg_cost"] - 3345000.0) < 1.0

        # 最高：3865000（心内科）
        assert stats["max_cost"] == 3865000.0
        assert stats["top_department"] == "心内科"

        # 最低：2945000（骨科）
        assert stats["min_cost"] == 2945000.0
        assert stats["bottom_department"] == "骨科"

        assert stats["dept_count"] == 3
        assert stats["cost_range"] == 920000.0

    def test_category_totals(self, sample_dept_cost_summary):
        """测试分类汇总"""
        stats = get_cost_summary_stats(sample_dept_cost_summary)

        # 人力成本汇总：1680000 + 1440000 + 1320000 = 4440000
        assert stats["category_totals"]["人力成本"] == 4440000.0

        # 药品耗材汇总：1420000 + 980000 + 1050000 = 3450000
        assert stats["category_totals"]["药品耗材"] == 3450000.0

    def test_empty_stats(self):
        """测试空数据统计"""
        stats = get_cost_summary_stats({})
        assert len(stats) == 0


class TestFormatCostAnalysisText:
    """测试文本格式化"""

    def test_format_text(self, sample_dept_cost_summary):
        """测试格式化输出"""
        results = analyze_cost_structure(sample_dept_cost_summary)
        d001_result = results["D001"]

        text = format_cost_analysis_text(d001_result)

        assert "心内科" in text
        assert "总成本: 3,865,000.00 元" in text
        assert "人力成本" in text
        assert "Top3" in text
        assert "集中度" in text
        assert "每床位成本" in text
        assert "每人成本" in text


class TestFormatCostAnomalyText:
    """测试异常信息文本格式化"""

    def test_format_anomaly(self):
        """测试异常格式化"""
        anomalies = [
            CostAnomaly(
                dept_id="D001",
                dept_name="心内科",
                anomaly_type="cost_spike",
                description="成本环比增长30%，超过20%阈值",
                current_cost=4800000.0,
                previous_cost=3600000.0,
                growth_rate=30.0,
                threshold=20.0,
                severity="high"
            )
        ]

        text = format_cost_anomaly_text(anomalies)

        assert "成本异常预警" in text
        assert "心内科" in text
        assert "cost_spike" in text
        assert "30%" in text

    def test_format_no_anomaly(self):
        """测试无异常情况"""
        text = format_cost_anomaly_text([])
        assert "未检测到成本异常" in text