"""
科室净贡献度排行系统 - 净贡献度计算引擎测试
"""

import sys
from pathlib import Path

# 确保可以导入 src 模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import (
    DepartmentRevenueSummary,
    DepartmentCostSummary,
    NetContributionResult,
)
from src.contribution_calculator import (
    calculate_net_contribution,
    add_rankings,
    get_top_and_bottom,
)


def test_calculate_net_contribution_basic():
    """测试基本净贡献度计算"""
    dept_revenue_summary = {
        "D001": DepartmentRevenueSummary(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=4575000.0,
            revenue_by_category={
                "药品收入": 2850000.0,
                "检查收入": 860000.0,
                "手术收入": 320000.0,
                "诊疗收入": 450000.0,
                "床位收入": 95000.0,
            },
        ),
        "D002": DepartmentRevenueSummary(
            dept_id="D002",
            dept_name="骨科",
            total_revenue=3515000.0,
            revenue_by_category={
                "药品收入": 680000.0,
                "检查收入": 520000.0,
                "手术收入": 1850000.0,
                "诊疗收入": 380000.0,
                "床位收入": 85000.0,
            },
        ),
    }

    dept_cost_summary = {
        "D001": DepartmentCostSummary(
            dept_id="D001",
            dept_name="心内科",
            total_cost=3505000.0,
            cost_by_category={
                "人力成本": 1680000.0,
                "药品耗材": 1420000.0,
                "设备折旧": 280000.0,
                "能耗成本": 125000.0,
                "管理分摊": 320000.0,
            },
            management_allocation=0.0,
        ),
        "D002": DepartmentCostSummary(
            dept_id="D002",
            dept_name="骨科",
            total_cost=3223000.0,
            cost_by_category={
                "人力成本": 1440000.0,
                "药品耗材": 980000.0,
                "设备折旧": 420000.0,
                "能耗成本": 98000.0,
                "管理分摊": 285000.0,
            },
            management_allocation=0.0,
        ),
    }

    dept_info = {
        "D001": {"name": "心内科", "beds": 50, "staff_count": 28},
        "D002": {"name": "骨科", "beds": 45, "staff_count": 24},
    }

    results = calculate_net_contribution(dept_revenue_summary, dept_cost_summary, dept_info)

    # 验证结果包含两个科室
    assert len(results) == 2
    assert "D001" in results
    assert "D002" in results

    # 验证心内科的计算
    d001 = results["D001"]
    assert d001.dept_name == "心内科"
    assert d001.total_revenue == 4575000.0
    assert d001.total_cost == 3505000.0

    # 毛贡献度 = 4575000 - (1680000 + 1420000 + 280000 + 125000) = 4575000 - 3505000 = 1070000
    assert d001.gross_contribution == 1070000.0

    # 净贡献度 = 收入 - 总成本 = 4575000 - 3505000 = 1070000
    assert d001.net_contribution == 1070000.0

    # 毛利率 = 1070000 / 4575000 * 100 ≈ 23.39%
    assert abs(d001.gross_margin - 23.388538251519126) < 0.01

    # 每床位净贡献度 = 1070000 / 50 = 21400
    assert d001.net_contribution_per_bed == 21400.0

    # 每人净贡献度 = 1070000 / 28 ≈ 38214.29
    assert abs(d001.net_contribution_per_staff - 38214.28571428572) < 0.01

    # 验证骨科的计算
    d002 = results["D002"]
    assert d002.dept_name == "骨科"
    assert d002.total_revenue == 3515000.0

    # 净贡献度 = 3515000 - 3223000 = 292000
    assert d002.net_contribution == 292000.0


def test_calculate_net_contribution_with_zero_revenue():
    """测试零收入情况"""
    dept_revenue_summary = {
        "D001": DepartmentRevenueSummary(
            dept_id="D001",
            dept_name="空科室",
            total_revenue=0.0,
            revenue_by_category={},
        ),
    }

    dept_cost_summary = {
        "D001": DepartmentCostSummary(
            dept_id="D001",
            dept_name="空科室",
            total_cost=100000.0,
            cost_by_category={"人力成本": 100000.0},
            management_allocation=0.0,
        ),
    }

    dept_info = {"D001": {"name": "空科室", "beds": 10, "staff_count": 5}}

    results = calculate_net_contribution(dept_revenue_summary, dept_cost_summary, dept_info)

    d001 = results["D001"]
    assert d001.total_revenue == 0.0
    assert d001.net_contribution == -100000.0
    assert d001.gross_margin == 0.0  # 零收入时毛利率为0
    assert d001.net_margin == 0.0


def test_add_rankings():
    """测试排行功能"""
    results = {
        "D001": NetContributionResult(
            dept_id="D001",
            dept_name="心内科",
            beds=50,
            staff_count=28,
            total_revenue=4575000.0,
            total_cost=3505000.0,
            net_contribution=1070000.0,
            net_contribution_per_bed=21400.0,
            net_contribution_per_staff=38214.29,
        ),
        "D002": NetContributionResult(
            dept_id="D002",
            dept_name="骨科",
            beds=45,
            staff_count=24,
            total_revenue=3515000.0,
            total_cost=3223000.0,
            net_contribution=292000.0,
            net_contribution_per_bed=6488.89,
            net_contribution_per_staff=12166.67,
        ),
        "D003": NetContributionResult(
            dept_id="D003",
            dept_name="神经内科",
            beds=40,
            staff_count=22,
            total_revenue=3596000.0,
            total_cost=2935000.0,
            net_contribution=661000.0,
            net_contribution_per_bed=16525.0,
            net_contribution_per_staff=30045.45,
        ),
    }

    results_with_rank = add_rankings(results)

    # 心内科净贡献度最高(1070000)，应该排第1
    assert results_with_rank["D001"].rank == 1
    # 神经内科净贡献度第二(661000)，应该排第2
    assert results_with_rank["D003"].rank == 2
    # 骨科净贡献度最低(292000)，应该排第3
    assert results_with_rank["D002"].rank == 3

    # 按每床位净贡献度排行：心内科 > 神经内科 > 骨科
    assert results_with_rank["D001"].rank_by_per_bed == 1
    assert results_with_rank["D003"].rank_by_per_bed == 2
    assert results_with_rank["D002"].rank_by_per_bed == 3


def test_get_top_and_bottom():
    """测试获取最佳和最差科室"""
    results = {
        "D001": NetContributionResult(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=4575000.0,
            total_cost=3505000.0,
            net_contribution=1070000.0,
        ),
        "D002": NetContributionResult(
            dept_id="D002",
            dept_name="骨科",
            total_revenue=3515000.0,
            total_cost=3223000.0,
            net_contribution=292000.0,
        ),
        "D003": NetContributionResult(
            dept_id="D003",
            dept_name="神经内科",
            total_revenue=3596000.0,
            total_cost=2935000.0,
            net_contribution=661000.0,
        ),
    }

    top3, bottom3 = get_top_and_bottom(results, 3)

    # 排行最佳的前3（按净贡献度降序）
    assert len(top3) == 3
    assert top3[0].dept_name == "心内科"  # 第1
    assert top3[1].dept_name == "神经内科"  # 第2
    assert top3[2].dept_name == "骨科"  # 第3

    # 排行最差的前3（由于排序方式，当count>=n时，返回整个列表的副本）
    # 因此顺序与top3相同（都是按净贡献度降序）
    assert len(bottom3) == 3
    assert bottom3[0].dept_name == "心内科"  # 净贡献度最高
    assert bottom3[1].dept_name == "神经内科"
    assert bottom3[2].dept_name == "骨科"  # 净贡献度最低


def test_get_top_and_bottom_single():
    """测试只有一个科室的情况"""
    results = {
        "D001": NetContributionResult(
            dept_id="D001",
            dept_name="唯一科室",
            total_revenue=1000000.0,
            total_cost=800000.0,
            net_contribution=200000.0,
        ),
    }

    top1, bottom1 = get_top_and_bottom(results, 1)

    assert len(top1) == 1
    assert top1[0].dept_name == "唯一科室"
    assert bottom1[0].dept_name == "唯一科室"


def test_calculate_net_contribution_no_dept_info():
    """测试不提供科室信息时的计算"""
    dept_revenue_summary = {
        "D001": DepartmentRevenueSummary(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=1000000.0,
            revenue_by_category={"药品收入": 1000000.0},
        ),
    }

    dept_cost_summary = {
        "D001": DepartmentCostSummary(
            dept_id="D001",
            dept_name="心内科",
            total_cost=600000.0,
            cost_by_category={"人力成本": 600000.0},
            management_allocation=0.0,
        ),
    }

    # 不提供 dept_info
    results = calculate_net_contribution(dept_revenue_summary, dept_cost_summary)

    d001 = results["D001"]
    assert d001.dept_name == "心内科"
    assert d001.total_revenue == 1000000.0
    assert d001.total_cost == 600000.0
    assert d001.net_contribution == 400000.0
    assert d001.beds == 0  # 未提供科室信息时为0
    assert d001.staff_count == 0


def test_calculate_net_contribution_missing_cost():
    """测试缺少成本数据的情况"""
    dept_revenue_summary = {
        "D001": DepartmentRevenueSummary(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=1000000.0,
            revenue_by_category={"药品收入": 1000000.0},
        ),
    }

    # 成本数据为空
    dept_cost_summary = {}

    dept_info = {"D001": {"name": "心内科", "beds": 50, "staff_count": 28}}

    results = calculate_net_contribution(dept_revenue_summary, dept_cost_summary, dept_info)

    d001 = results["D001"]
    assert d001.total_revenue == 1000000.0
    assert d001.total_cost == 0.0
    assert d001.net_contribution == 1000000.0


def test_cost_other_calculation():
    """测试其他成本的计算"""
    dept_revenue_summary = {
        "D001": DepartmentRevenueSummary(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=5000000.0,
            revenue_by_category={"药品收入": 5000000.0},
        ),
    }

    dept_cost_summary = {
        "D001": DepartmentCostSummary(
            dept_id="D001",
            dept_name="心内科",
            total_cost=3500000.0,
            cost_by_category={
                "人力成本": 1000000.0,
                "药品耗材": 800000.0,
                "设备折旧": 500000.0,
                "管理分摊": 700000.0,
                "能耗成本": 200000.0,  # 其他成本
                "维护": 300000.0,  # 其他成本
            },
            management_allocation=700000.0,
        ),
    }

    dept_info = {"D001": {"name": "心内科", "beds": 50, "staff_count": 28}}

    results = calculate_net_contribution(dept_revenue_summary, dept_cost_summary, dept_info)

    d001 = results["D001"]
    # 其他成本 = 总成本 - 人力 - 耗材 - 折旧 - 管理分摊
    # = 3500000 - 1000000 - 800000 - 500000 - 700000 = 500000
    assert d001.cost_other == 500000.0


def test_direct_cost_excludes_management():
    """测试直接成本不包含管理分摊"""
    dept_revenue_summary = {
        "D001": DepartmentRevenueSummary(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=1000000.0,
            revenue_by_category={"药品收入": 1000000.0},
        ),
    }

    dept_cost_summary = {
        "D001": DepartmentCostSummary(
            dept_id="D001",
            dept_name="心内科",
            total_cost=800000.0,
            cost_by_category={
                "人力成本": 300000.0,
                "管理分摊": 200000.0,
            },
            management_allocation=200000.0,
        ),
    }

    dept_info = {"D001": {"name": "心内科", "beds": 50, "staff_count": 28}}

    results = calculate_net_contribution(dept_revenue_summary, dept_cost_summary, dept_info)

    d001 = results["D001"]
    # 直接成本 = 人力成本 + 其他成本（不含管理分摊）
    # 这里其他成本 = 800000 - 300000 - 200000 = 300000
    # 直接成本 = 300000 + 300000 = 600000? 不对
    # 直接成本 = 总成本 - 管理分摊 = 800000 - 200000 = 600000
    assert d001.direct_cost == 600000.0
    # 毛贡献度 = 1000000 - 600000 = 400000
    assert d001.gross_contribution == 400000.0
    # 净贡献度 = 1000000 - 800000 = 200000
    assert d001.net_contribution == 200000.0


if __name__ == "__main__":
    # 运行所有测试
    test_calculate_net_contribution_basic()
    print("✓ test_calculate_net_contribution_basic 通过")

    test_calculate_net_contribution_with_zero_revenue()
    print("✓ test_calculate_net_contribution_with_zero_revenue 通过")

    test_add_rankings()
    print("✓ test_add_rankings 通过")

    test_get_top_and_bottom()
    print("✓ test_get_top_and_bottom 通过")

    test_get_top_and_bottom_single()
    print("✓ test_get_top_and_bottom_single 通过")

    test_calculate_net_contribution_no_dept_info()
    print("✓ test_calculate_net_contribution_no_dept_info 通过")

    test_calculate_net_contribution_missing_cost()
    print("✓ test_calculate_net_contribution_missing_cost 通过")

    test_cost_other_calculation()
    print("✓ test_cost_other_calculation 通过")

    test_direct_cost_excludes_management()
    print("✓ test_direct_cost_excludes_management 通过")

    print("\n所有测试通过！")