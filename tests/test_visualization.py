"""
测试可视化图表生成模块
"""

import os
import sys
import tempfile

import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import NetContributionResult
from src.visualization import (
    generate_ranking_chart,
    generate_trend_chart,
    generate_cost_structure_chart,
    generate_revenue_structure_chart,
    generate_all_charts,
    format_currency
)
from src.cost_analyzer import CostStructureAnalysis
from src.revenue_analyzer import RevenueStructureAnalysis


class TestFormatCurrency:
    """测试货币格式化函数"""

    def test_small_number(self):
        assert format_currency(5000) == "5000"

    def test_large_number(self):
        assert format_currency(15000) == "1.5万"

    def test_zero(self):
        assert format_currency(0) == "0"


class TestGenerateRankingChart:
    """测试净贡献度排行图生成"""

    def test_generate_ranking_chart(self):
        """测试生成排行图"""
        # 创建模拟数据
        depts = [
            NetContributionResult(
                dept_id="D001",
                dept_name="心内科",
                net_contribution=500000,
                total_revenue=1000000,
                total_cost=500000
            ),
            NetContributionResult(
                dept_id="D002",
                dept_name="骨科",
                net_contribution=300000,
                total_revenue=800000,
                total_cost=500000
            ),
            NetContributionResult(
                dept_id="D003",
                dept_name="神经内科",
                net_contribution=-100000,
                total_revenue=400000,
                total_cost=500000
            ),
        ]

        # 创建临时目录用于输出
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'ranking.png')

            # 生成图表
            result_path = generate_ranking_chart(depts, output_path=output_path)

            # 验证文件已创建
            assert os.path.exists(result_path)
            assert result_path == output_path

    def test_empty_data_raises_error(self):
        """测试空数据抛出错误"""
        with pytest.raises(ValueError):
            generate_ranking_chart([])


class TestGenerateTrendChart:
    """测试趋势图生成"""

    def test_generate_trend_chart(self):
        """测试生成趋势图"""
        trend_data = [
            {
                'dept_name': '心内科',
                'periods': ['1月', '2月', '3月'],
                'values': [100000, 120000, 115000]
            },
            {
                'dept_name': '骨科',
                'periods': ['1月', '2月', '3月'],
                'values': [80000, 85000, 90000]
            }
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'trend.png')

            result_path = generate_trend_chart(trend_data, output_path=output_path)

            assert os.path.exists(result_path)

    def test_empty_trend_data_raises_error(self):
        """测试空趋势数据抛出错误"""
        with pytest.raises(ValueError):
            generate_trend_chart([])


class TestGenerateCostStructureChart:
    """测试成本结构饼图生成"""

    def test_generate_cost_structure_chart(self):
        """测试生成成本结构饼图"""
        cost_analysis = CostStructureAnalysis(
            dept_id="D001",
            dept_name="心内科",
            total_cost=500000,
            category_breakdown={
                "人力成本": (200000, 40.0),
                "耗材成本": (150000, 30.0),
                "设备折旧": (100000, 20.0),
                "其他": (50000, 10.0)
            }
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'cost.png')

            result_path = generate_cost_structure_chart(cost_analysis, output_path=output_path)

            assert os.path.exists(result_path)


class TestGenerateRevenueStructureChart:
    """测试收入结构饼图生成"""

    def test_generate_revenue_structure_chart(self):
        """测试生成收入结构饼图"""
        revenue_analysis = RevenueStructureAnalysis(
            dept_id="D001",
            dept_name="心内科",
            total_revenue=1000000,
            category_breakdown={
                "药品收入": (400000, 40.0),
                "检查收入": (300000, 30.0),
                "手术收入": (200000, 20.0),
                "其他": (100000, 10.0)
            }
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'revenue.png')

            result_path = generate_revenue_structure_chart(revenue_analysis, output_path=output_path)

            assert os.path.exists(result_path)


class TestGenerateAllCharts:
    """测试生成所有图表"""

    def test_generate_all_charts(self):
        """测试生成所有图表"""
        # 创建模拟净贡献度数据
        results = {
            "D001": NetContributionResult(
                dept_id="D001",
                dept_name="心内科",
                net_contribution=500000,
                total_revenue=1000000,
                total_cost=500000
            ),
            "D002": NetContributionResult(
                dept_id="D002",
                dept_name="骨科",
                net_contribution=300000,
                total_revenue=800000,
                total_cost=500000
            ),
        }

        # 创建模拟收入分析数据
        revenue_analyses = {
            "D001": RevenueStructureAnalysis(
                dept_id="D001",
                dept_name="心内科",
                total_revenue=1000000,
                category_breakdown={
                    "药品收入": (400000, 40.0),
                    "检查收入": (300000, 30.0),
                    "手术收入": (200000, 20.0),
                    "其他": (100000, 10.0)
                }
            )
        }

        # 创建模拟成本分析数据
        cost_analyses = {
            "D001": CostStructureAnalysis(
                dept_id="D001",
                dept_name="心内科",
                total_cost=500000,
                category_breakdown={
                    "人力成本": (200000, 40.0),
                    "耗材成本": (150000, 30.0),
                    "设备折旧": (100000, 20.0),
                    "其他": (50000, 10.0)
                }
            )
        }

        # 创建趋势数据
        trend_data = [
            {
                'dept_name': '心内科',
                'periods': ['1月', '2月', '3月'],
                'values': [100000, 120000, 115000]
            }
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            generated = generate_all_charts(
                results=results,
                revenue_analyses=revenue_analyses,
                cost_analyses=cost_analyses,
                output_dir=tmpdir,
                trend_data=trend_data
            )

            # 验证关键图表已生成
            assert 'ranking_chart' in generated
            assert 'trend_chart' in generated
            assert os.path.exists(generated['ranking_chart'])
            assert os.path.exists(generated['trend_chart'])


if __name__ == '__main__':
    pytest.main([__file__, '-v'])