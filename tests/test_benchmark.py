"""
科室净贡献度排行系统 - 标杆对比模块单元测试
"""

import sys
import os

# 确保可以导入 src 模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models import NetContributionResult
from src.benchmark import (
    load_benchmarks,
    get_benchmark_for_dept,
    compare_to_benchmark,
    format_benchmark_comparison_text,
    compare_all_departments,
    get_benchmark_summary,
    BenchmarkComparison,
)


# 临时标杆数据用于测试
TEST_BENCHMARKS = {
    "全院均值": {
        "net_margin": 10.0,
        "gross_margin": 25.0,
        "net_contribution_per_bed": 50000.0,
        "net_contribution_per_staff": 30000.0,
        "cost_to_revenue_ratio": 0.85,
        "personnel_cost_ratio": 0.35,
        "consumable_cost_ratio": 0.20,
    },
    "心内科": {
        "net_margin": 14.0,
        "gross_margin": 30.0,
        "net_contribution_per_bed": 70000.0,
        "net_contribution_per_staff": 40000.0,
        "cost_to_revenue_ratio": 0.80,
        "personnel_cost_ratio": 0.30,
        "consumable_cost_ratio": 0.24,
    },
}


class TestLoadBenchmarks:
    """测试加载标杆数据"""

    def test_load_benchmarks_success(self):
        """测试成功加载标杆数据"""
        benchmarks = load_benchmarks("templates/benchmarks.json")
        assert isinstance(benchmarks, dict)
        assert "全院均值" in benchmarks
        assert "心内科" in benchmarks

    def test_load_benchmarks_file_not_found(self):
        """测试文件不存在时返回空字典"""
        benchmarks = load_benchmarks("nonexistent.json")
        assert benchmarks == {}

    def test_benchmark_structure(self):
        """测试标杆数据结构"""
        benchmarks = load_benchmarks("templates/benchmarks.json")
        hospital_avg = benchmarks.get("全院均值", {})

        # 检查必需字段
        assert "net_margin" in hospital_avg
        assert "gross_margin" in hospital_avg
        assert "net_contribution_per_bed" in hospital_avg
        assert "cost_to_revenue_ratio" in hospital_avg


class TestGetBenchmarkForDept:
    """测试获取科室对应的标杆"""

    def test_exact_match(self):
        """测试精确匹配"""
        result = get_benchmark_for_dept(TEST_BENCHMARKS, "心内科")

        assert result is not None
        assert "net_margin" in result

    def test_partial_match(self):
        """测试部分匹配"""
        result = get_benchmark_for_dept(TEST_BENCHMARKS, "心内科病房")

        assert result is not None
        assert result == TEST_BENCHMARKS["心内科"]

    def test_fallback_to_hospital_avg(self):
        """测试回退到全院均值"""
        result = get_benchmark_for_dept(TEST_BENCHMARKS, "不存在的科室")

        assert result is not None
        assert result == TEST_BENCHMARKS["全院均值"]


class TestCompareToBenchmark:
    """测试标杆对比功能"""

    def test_compare_above_benchmark(self):
        """测试优于标杆的情况"""
        benchmark = TEST_BENCHMARKS["全院均值"]

        # 创建一个表现优秀的科室
        dept = NetContributionResult(
            dept_id="test_001",
            dept_name="测试科室",
            beds=50,
            staff_count=30,
            total_revenue=6000000.0,
            total_cost=4800000.0,
            direct_cost=4500000.0,
            cost_personnel=1500000.0,
            cost_consumable=1200000.0,
            cost_equipment=800000.0,
            cost_management=300000.0,
            cost_other=100000.0,
            gross_contribution=1500000.0,
            net_contribution=1200000.0,
            gross_margin=25.0,
            net_margin=20.0,
            net_contribution_per_bed=24000.0,
            net_contribution_per_staff=40000.0,
        )

        comparison = compare_to_benchmark(dept, benchmark, "全院均值")

        assert comparison.dept_net_margin == 20.0
        # 20% > 10% by more than 5%, should be "above"
        assert comparison.net_margin_status == "above"
        assert len(comparison.strengths) > 0

    def test_compare_below_benchmark(self):
        """测试劣于标杆的情况"""
        benchmark = TEST_BENCHMARKS["全院均值"]

        # 创建一个表现较差的科室
        dept = NetContributionResult(
            dept_id="test_002",
            dept_name="测试科室2",
            beds=30,
            staff_count=20,
            total_revenue=2000000.0,
            total_cost=2100000.0,
            direct_cost=1900000.0,
            cost_personnel=800000.0,
            cost_consumable=600000.0,
            cost_equipment=300000.0,
            cost_management=200000.0,
            cost_other=0.0,
            gross_contribution=100000.0,
            net_contribution=-100000.0,
            gross_margin=5.0,
            net_margin=-5.0,
            net_contribution_per_bed=-3333.0,
            net_contribution_per_staff=-5000.0,
        )

        comparison = compare_to_benchmark(dept, benchmark, "全院均值")

        # -5% < 10% by more than 5%, should be "below"
        assert comparison.net_margin_status == "below"
        assert len(comparison.weaknesses) > 0

    def test_cost_ratio_lower_is_better(self):
        """测试成本收入比越低越好"""
        benchmark = TEST_BENCHMARKS["全院均值"]

        # 高成本收入比科室（差）- 95% > 85%
        dept_high = NetContributionResult(
            dept_id="test_003",
            dept_name="高成本科室",
            beds=20,
            staff_count=15,
            total_revenue=1000000.0,
            total_cost=950000.0,
            direct_cost=900000.0,
            cost_personnel=400000.0,
            cost_consumable=300000.0,
            cost_equipment=100000.0,
            cost_management=50000.0,
            cost_other=100000.0,
            gross_contribution=100000.0,
            net_contribution=50000.0,
            gross_margin=10.0,
            net_margin=5.0,
            net_contribution_per_bed=2500.0,
            net_contribution_per_staff=3333.0,
        )

        comparison = compare_to_benchmark(dept_high, benchmark, "全院均值")

        # 成本收入比95% > 标杆85%，状态应该是above（差，因为越低越好）
        assert comparison.cost_ratio_status == "above"

    def test_department_specific_benchmark(self):
        """测试使用科室特定标杆"""
        # 心内科
        dept = NetContributionResult(
            dept_id="dept_001",
            dept_name="心内科",
            beds=60,
            staff_count=35,
            total_revenue=36000000.0,
            total_cost=30000000.0,
            direct_cost=28000000.0,
            cost_personnel=9000000.0,
            cost_consumable=8000000.0,
            cost_equipment=5000000.0,
            cost_management=2000000.0,
            cost_other=6000000.0,
            gross_contribution=8000000.0,
            net_contribution=6000000.0,
            gross_margin=22.2,
            net_margin=16.7,
            net_contribution_per_bed=100000.0,
            net_contribution_per_staff=171428.0,
        )

        # 使用心内科的标杆
        xnk_benchmark = TEST_BENCHMARKS["心内科"]
        comparison = compare_to_benchmark(dept, xnk_benchmark, "心内科标杆")

        assert comparison.benchmark_name == "心内科标杆"
        assert comparison.net_margin_status in ["above", "below", "at"]


class TestFormatBenchmarkComparisonText:
    """测试格式化标杆对比文本"""

    def test_format_text_output(self):
        """测试格式化输出包含必要信息"""
        benchmark = TEST_BENCHMARKS["全院均值"]

        dept = NetContributionResult(
            dept_id="test_001",
            dept_name="测试科室",
            beds=50,
            staff_count=30,
            total_revenue=6000000.0,
            total_cost=4800000.0,
            direct_cost=4500000.0,
            cost_personnel=1500000.0,
            cost_consumable=1200000.0,
            cost_equipment=800000.0,
            cost_management=300000.0,
            cost_other=700000.0,
            gross_contribution=1500000.0,
            net_contribution=1200000.0,
            gross_margin=25.0,
            net_margin=20.0,
            net_contribution_per_bed=24000.0,
            net_contribution_per_staff=40000.0,
        )

        comparison = compare_to_benchmark(dept, benchmark, "全院均值")
        text = format_benchmark_comparison_text(comparison)

        assert "测试科室" in text
        assert "全院均值" in text
        assert "综合评分" in text
        assert "净利率" in text


class TestCompareAllDepartments:
    """测试批量科室标杆对比"""

    def test_compare_multiple_departments(self):
        """测试多个科室的批量对比"""
        results = {
            "dept_001": NetContributionResult(
                dept_id="dept_001",
                dept_name="心内科",
                beds=60,
                staff_count=35,
                total_revenue=36000000.0,
                total_cost=30000000.0,
                direct_cost=28000000.0,
                cost_personnel=9000000.0,
                cost_consumable=8000000.0,
                cost_equipment=5000000.0,
                cost_management=2000000.0,
                cost_other=6000000.0,
                gross_contribution=8000000.0,
                net_contribution=6000000.0,
                gross_margin=22.2,
                net_margin=16.7,
                net_contribution_per_bed=100000.0,
                net_contribution_per_staff=171428.0,
            ),
            "dept_002": NetContributionResult(
                dept_id="dept_002",
                dept_name="ICU",
                beds=20,
                staff_count=40,
                total_revenue=9000000.0,
                total_cost=11000000.0,
                direct_cost=10200000.0,
                cost_personnel=5000000.0,
                cost_consumable=3200000.0,
                cost_equipment=1200000.0,
                cost_management=800000.0,
                cost_other=0.0,
                gross_contribution=-1200000.0,
                net_contribution=-2000000.0,
                gross_margin=-13.3,
                net_margin=-22.2,
                net_contribution_per_bed=-100000.0,
                net_contribution_per_staff=-50000.0,
            ),
        }

        comparisons = compare_all_departments(results, TEST_BENCHMARKS)

        assert len(comparisons) == 2
        assert "dept_001" in comparisons
        assert "dept_002" in comparisons


class TestGetBenchmarkSummary:
    """测试标杆对比汇总"""

    def test_summary_statistics(self):
        """测试汇总统计"""
        comparisons = {
            "dept_001": BenchmarkComparison(
                dept_id="dept_001",
                dept_name="科室1",
                benchmark_name="全院均值",
                overall_score=85.0,
            ),
            "dept_002": BenchmarkComparison(
                dept_id="dept_002",
                dept_name="科室2",
                benchmark_name="全院均值",
                overall_score=70.0,
            ),
            "dept_003": BenchmarkComparison(
                dept_id="dept_003",
                dept_name="科室3",
                benchmark_name="全院均值",
                overall_score=90.0,
            ),
        }

        summary = get_benchmark_summary(comparisons)

        assert summary["total_departments"] == 3
        assert abs(summary["average_score"] - 81.67) < 0.01  # (85+70+90)/3
        assert summary["best_dept"] == "科室3"
        assert summary["worst_dept"] == "科室2"

    def test_empty_comparisons(self):
        """测试空对比结果"""
        summary = get_benchmark_summary({})

        assert summary == {}


class TestBenchmarkComparisonDataclass:
    """测试 BenchmarkComparison 数据类"""

    def test_create_comparison(self):
        """测试创建对比结果"""
        comparison = BenchmarkComparison(
            dept_id="test",
            dept_name="测试科室",
            benchmark_name="全院均值",
            dept_net_margin=15.0,
            benchmark_net_margin=10.0,
            net_margin_diff=5.0,
            net_margin_status="above",
        )

        assert comparison.dept_net_margin == 15.0
        assert comparison.net_margin_status == "above"
        assert comparison.overall_score == 0.0  # 默认值


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
