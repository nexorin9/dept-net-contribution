"""
科室净贡献度排行系统 - 汇总报告模块测试
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.summary_reporter import (
    build_summary_data,
    generate_ranking_explanation,
    generate_trend_analysis,
    format_trend_analysis_text,
    generate_investment_recommendation,
    format_investment_recommendation_text,
    generate_summary_report,
    get_summary_statistics,
)
from src.models import NetContributionResult


def create_mock_result(
    dept_id: str,
    dept_name: str,
    total_revenue: float,
    total_cost: float,
    net_margin: float = 10.0,
    trend: str = "上升",
    trend_change: float = 5.0,
    beds: int = 50,
    staff_count: int = 20,
    rank: int = 1,
) -> NetContributionResult:
    """创建模拟的净贡献度结果"""
    net_contribution = total_revenue - total_cost
    return NetContributionResult(
        dept_id=dept_id,
        dept_name=dept_name,
        beds=beds,
        staff_count=staff_count,
        total_revenue=total_revenue,
        revenue_drug=total_revenue * 0.3,
        revenue_examination=total_revenue * 0.25,
        revenue_treatment=total_revenue * 0.2,
        revenue_surgery=total_revenue * 0.15,
        revenue_other=total_revenue * 0.1,
        total_cost=total_cost,
        direct_cost=total_cost * 0.8,
        cost_personnel=total_cost * 0.4,
        cost_consumable=total_cost * 0.3,
        cost_equipment=total_cost * 0.1,
        cost_management=total_cost * 0.1,
        cost_other=total_cost * 0.1,
        gross_contribution=total_revenue * 0.4,
        net_contribution=net_contribution,
        gross_margin=40.0,
        net_margin=net_margin,
        net_contribution_per_bed=net_contribution / beds if beds > 0 else 0,
        net_contribution_per_staff=net_contribution / staff_count if staff_count > 0 else 0,
        rank=rank,
        rank_by_per_bed=rank,
        rank_by_per_staff=rank,
        net_contribution_trend=trend,
        trend_change_pct=trend_change,
    )


def test_build_summary_data():
    """测试构建汇总数据"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000, net_margin=20.0, rank=1),
        "dept2": create_mock_result("dept2", "骨科", 800000, 700000, net_margin=12.5, rank=2),
        "dept3": create_mock_result("dept3", "ICU", 500000, 600000, net_margin=-20.0, rank=3),
    }

    summary = build_summary_data(results)

    assert summary.total_departments == 3
    assert summary.total_revenue == 2300000
    assert summary.total_cost == 2100000
    assert summary.total_net_contribution == 200000
    assert summary.profitable_dept_count == 2
    assert summary.loss_dept_count == 1
    assert len(summary.top_depts) == 3  # 默认返回前3
    assert len(summary.bottom_depts) == 3
    assert summary.top_depts[0].dept_name == "心内科"
    assert summary.bottom_depts[-1].dept_name == "ICU"


def test_build_summary_data_empty():
    """测试空数据"""
    summary = build_summary_data({})
    assert summary.total_departments == 0
    assert summary.total_revenue == 0.0


def test_generate_ranking_explanation():
    """测试排行说明生成"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000, net_margin=20.0, rank=1),
        "dept2": create_mock_result("dept2", "骨科", 800000, 700000, net_margin=12.5, rank=2),
        "dept3": create_mock_result("dept3", "ICU", 500000, 600000, net_margin=-20.0, rank=3),
    }
    summary = build_summary_data(results)

    ranking = generate_ranking_explanation(summary)

    assert ranking.title == "科室净贡献度排行"
    assert "心内科" in ranking.content
    assert "ICU" in ranking.content
    assert "盈利科室" in ranking.content
    assert "亏损科室" in ranking.content


def test_generate_trend_analysis():
    """测试趋势分析"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000, trend="上升", trend_change=15.0),
        "dept2": create_mock_result("dept2", "骨科", 800000, 700000, trend="下降", trend_change=-10.0),
        "dept3": create_mock_result("dept3", "神经内科", 600000, 600000, trend="持平", trend_change=0.0),
    }

    trend = generate_trend_analysis(results)

    assert len(trend.improving_depts) == 1
    assert len(trend.declining_depts) == 1
    assert len(trend.stable_depts) == 1
    assert trend.improving_depts[0].dept_name == "心内科"
    assert trend.declining_depts[0].dept_name == "骨科"


def test_format_trend_analysis_text():
    """测试趋势分析文本格式化"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000, trend="上升", trend_change=15.0),
        "dept2": create_mock_result("dept2", "骨科", 800000, 700000, trend="下降", trend_change=-10.0),
    }
    trend = generate_trend_analysis(results)

    text = format_trend_analysis_text(trend)

    assert "趋势分析" in text
    assert "心内科" in text
    assert "骨科" in text
    assert "+15.0%" in text
    assert "-10.0%" in text


def test_generate_investment_recommendation():
    """测试投资建议生成"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000, net_margin=25.0, trend="上升"),
        "dept2": create_mock_result("dept2", "骨科", 800000, 700000, net_margin=12.5, trend="下降"),
        "dept3": create_mock_result("dept3", "ICU", 500000, 600000, net_margin=-20.0, trend="下降"),
        "dept4": create_mock_result("dept4", "神经内科", 600000, 595000, net_margin=0.8, trend="持平"),
    }

    recommendation = generate_investment_recommendation(results)

    # 心内科应该被推荐加大投入（高利润率、趋势上升）
    invest_names = [d.dept_name for d in recommendation.invest_recommendations]
    assert "心内科" in invest_names

    # ICU应该被建议降本增效（亏损）
    optimize_names = [d.dept_name for d in recommendation.optimize_recommendations]
    assert "ICU" in optimize_names


def test_format_investment_recommendation_text():
    """测试投资建议文本格式化"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000, net_margin=25.0),
        "dept2": create_mock_result("dept2", "ICU", 500000, 600000, net_margin=-20.0),
    }
    recommendation = generate_investment_recommendation(results)

    text = format_investment_recommendation_text(recommendation)

    assert "资源配置建议" in text
    assert "建议加大投入科室" in text
    assert "建议降本增效科室" in text
    assert "心内科" in text
    assert "ICU" in text


def test_generate_summary_report():
    """测试汇总报告生成"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000, net_margin=20.0, trend="上升", trend_change=15.0, rank=1),
        "dept2": create_mock_result("dept2", "骨科", 800000, 700000, net_margin=12.5, trend="下降", trend_change=-5.0, rank=2),
        "dept3": create_mock_result("dept3", "ICU", 500000, 600000, net_margin=-20.0, trend="下降", trend_change=-10.0, rank=3),
    }

    report = generate_summary_report(results, data_period="2026年1月")

    assert "科室净贡献度汇总报告" in report
    assert "2026年1月" in report
    assert "心内科" in report
    assert "骨科" in report
    assert "ICU" in report
    assert "全院总收入" in report
    assert "净贡献度" in report
    assert "趋势分析" in report
    assert "资源配置建议" in report


def test_generate_summary_report_with_llm():
    """测试包含LLM文本的汇总报告"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000, net_margin=20.0, trend="上升", rank=1),
    }

    report = generate_summary_report(results, include_llm_text=True)

    assert "AI 经营分析总结" in report
    assert "整体经营评价" in report


def test_get_summary_statistics():
    """测试汇总统计"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 800000),
        "dept2": create_mock_result("dept2", "骨科", 800000, 700000),
        "dept3": create_mock_result("dept3", "ICU", 500000, 600000),
    }

    stats = get_summary_statistics(results)

    assert stats["total_departments"] == 3
    assert stats["total_revenue"] == 2300000.0
    assert stats["total_cost"] == 2100000.0
    assert stats["total_net_contribution"] == 200000.0
    assert stats["profitable_count"] == 2
    assert stats["loss_count"] == 1
    assert stats["break_even_count"] == 0


def test_get_summary_statistics_empty():
    """测试空数据的统计"""
    stats = get_summary_statistics({})

    assert stats["total_departments"] == 0
    assert stats["total_revenue"] == 0.0


def test_overall_margin_calculation():
    """测试全院净利率计算"""
    results = {
        "dept1": create_mock_result("dept1", "心内科", 1000000, 900000, net_margin=10.0),
    }

    summary = build_summary_data(results)

    expected_margin = (summary.total_net_contribution / summary.total_revenue) * 100
    assert abs(summary.overall_margin - expected_margin) < 0.01


def test_profitable_loss_break_even_counting():
    """测试盈利/亏损/平衡计数"""
    results = {
        "dept1": create_mock_result("dept1", "盈利科室", 1000000, 800000, net_margin=20.0),
        "dept2": create_mock_result("dept2", "亏损科室", 500000, 600000, net_margin=-20.0),
        "dept3": create_mock_result("dept3", "平衡科室", 1000000, 1000000, net_margin=0.0),
    }

    summary = build_summary_data(results)

    assert summary.profitable_dept_count == 1
    assert summary.loss_dept_count == 1
    assert summary.break_even_dept_count == 1


def test_trend_analysis_overall():
    """测试趋势分析整体判断"""
    # 大部分科室趋势上升（5个上升，1个下降 -> 超过2倍，触发"整体向好"）
    results = {
        f"dept{i}": create_mock_result(f"dept{i}", f"科室{i}", 1000000, 800000, trend="上升" if i < 5 else "下降")
        for i in range(6)
    }

    trend = generate_trend_analysis(results)
    assert trend.overall_trend == "整体向好"

    # 大部分科室趋势下降（5个下降，1个上升 -> 超过2倍，触发"整体下滑"）
    results2 = {
        f"dept{i}": create_mock_result(f"dept{i}", f"科室{i}", 1000000, 800000, trend="下降" if i < 5 else "上升")
        for i in range(6)
    }

    trend2 = generate_trend_analysis(results2)
    assert trend2.overall_trend == "整体下滑"


if __name__ == "__main__":
    # 运行测试
    test_build_summary_data()
    test_build_summary_data_empty()
    test_generate_ranking_explanation()
    test_generate_trend_analysis()
    test_format_trend_analysis_text()
    test_generate_investment_recommendation()
    test_format_investment_recommendation_text()
    test_generate_summary_report()
    test_generate_summary_report_with_llm()
    test_get_summary_statistics()
    test_get_summary_statistics_empty()
    test_overall_margin_calculation()
    test_profitable_loss_break_even_counting()
    test_trend_analysis_overall()

    print("所有汇总报告模块测试通过!")
