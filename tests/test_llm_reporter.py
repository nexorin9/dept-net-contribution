"""
科室净贡献度排行系统 - LLM报告生成模块测试

测试LLM报告生成功能。
"""

import pytest
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 设置测试环境变量
os.environ["MOCK_MODE"] = "true"
os.environ["OPENAI_API_KEY"] = "test_key_for_testing"

from src.llm_reporter import (  # noqa: E402
    LLMConfig,
    DepartmentReportData,
    build_structured_prompt,
    generate_mock_response,
    generate_dept_report,
    format_llm_config_help,
)


class TestLLMConfig:
    """测试LLMConfig配置类"""

    def test_from_env_with_mock_mode(self):
        """测试从环境变量加载配置（mock模式）"""
        config = LLMConfig.from_env()
        assert config.mock_mode is True
        assert config.api_key == "test_key_for_testing"

    def test_default_values(self):
        """测试默认值"""
        config = LLMConfig()
        assert config.api_key == ""
        assert config.api_base == "https://api.openai.com/v1"
        assert config.model == "gpt-3.5-turbo"
        assert config.temperature == 0.7
        assert config.max_tokens == 2000
        assert config.mock_mode is False


class TestDepartmentReportData:
    """测试DepartmentReportData数据类"""

    def test_create_dept_report_data(self):
        """测试创建科室报告数据"""
        dept_data = DepartmentReportData(
            dept_id="D001",
            dept_name="心内科",
            beds=50,
            staff_count=20,
            total_revenue=5000000.0,
            revenue_by_category={"药品收入": 2000000.0, "检查收入": 1500000.0},
            total_cost=3500000.0,
            cost_by_category={"人力成本": 1500000.0, "药品耗材": 1000000.0},
            net_contribution=1500000.0,
            gross_contribution=1800000.0,
            net_margin=30.0,
            gross_margin=36.0,
            rank=1,
            rank_by_per_bed=1,
            rank_by_per_staff=1,
            trend="上升",
            trend_change_pct=10.5,
        )

        assert dept_data.dept_id == "D001"
        assert dept_data.dept_name == "心内科"
        assert dept_data.beds == 50
        assert dept_data.staff_count == 20
        assert dept_data.total_revenue == 5000000.0
        assert dept_data.net_contribution == 1500000.0
        assert dept_data.rank == 1


class TestBuildStructuredPrompt:
    """测试构建结构化prompt"""

    def test_build_prompt_basic(self):
        """测试构建基础prompt"""
        dept_data = DepartmentReportData(
            dept_id="D001",
            dept_name="心内科",
            beds=50,
            staff_count=20,
            total_revenue=5000000.0,
            revenue_by_category={"药品收入": 2000000.0, "检查收入": 1500000.0},
            total_cost=3500000.0,
            cost_by_category={"人力成本": 1500000.0, "药品耗材": 1000000.0},
            net_contribution=1500000.0,
            gross_contribution=1800000.0,
            net_margin=30.0,
            gross_margin=36.0,
            rank=1,
            rank_by_per_bed=1,
            rank_by_per_staff=1,
        )

        prompt = build_structured_prompt(dept_data)

        assert "心内科" in prompt
        assert "5000000.00元" in prompt or "5,000,000.00元" in prompt
        assert "第1名" in prompt
        assert "药品收入" in prompt

    def test_build_prompt_with_trend(self):
        """测试带趋势的prompt"""
        dept_data = DepartmentReportData(
            dept_id="D001",
            dept_name="骨科",
            beds=40,
            staff_count=15,
            total_revenue=3000000.0,
            revenue_by_category={},
            total_cost=3500000.0,
            cost_by_category={},
            net_contribution=-500000.0,
            gross_contribution=-300000.0,
            net_margin=-16.67,
            gross_margin=-10.0,
            rank=8,
            rank_by_per_bed=7,
            rank_by_per_staff=8,
            trend="下降",
            trend_change_pct=-15.5,
        )

        prompt = build_structured_prompt(dept_data)

        assert "骨科" in prompt
        assert "亏损科室" in prompt
        assert "下降" in prompt


class TestGenerateMockResponse:
    """测试生成模拟响应"""

    def test_mock_response_profitable(self):
        """测试盈利科室的mock响应"""
        dept_data = DepartmentReportData(
            dept_id="D001",
            dept_name="心内科",
            beds=50,
            staff_count=20,
            total_revenue=5000000.0,
            revenue_by_category={"药品收入": 2000000.0},
            total_cost=3500000.0,
            cost_by_category={"人力成本": 1500000.0},
            net_contribution=1500000.0,
            gross_contribution=1800000.0,
            net_margin=30.0,
            gross_margin=36.0,
            rank=1,
            rank_by_per_bed=1,
            rank_by_per_staff=1,
        )

        response = generate_mock_response(dept_data)

        assert "心内科" in response
        assert "盈利科室" in response
        assert "经营分析报告" in response
        assert "改进建议" in response

    def test_mock_response_loss(self):
        """测试亏损科室的mock响应"""
        dept_data = DepartmentReportData(
            dept_id="D008",
            dept_name="ICU",
            beds=20,
            staff_count=30,
            total_revenue=2000000.0,
            revenue_by_category={"诊疗收入": 800000.0},
            total_cost=2500000.0,
            cost_by_category={"人力成本": 1200000.0},
            net_contribution=-500000.0,
            gross_contribution=-300000.0,
            net_margin=-25.0,
            gross_margin=-15.0,
            rank=8,
            rank_by_per_bed=8,
            rank_by_per_staff=8,
        )

        response = generate_mock_response(dept_data)

        assert "ICU" in response
        assert "亏损科室" in response


class TestGenerateDeptReport:
    """测试生成科室报告"""

    def test_generate_report_mock_mode(self):
        """测试在mock模式下生成报告"""
        revenue_data = {
            "total_revenue": 5000000.0,
            "revenue_by_category": {"药品收入": 2000000.0, "检查收入": 1500000.0},
        }

        cost_data = {
            "total_cost": 3500000.0,
            "cost_by_category": {"人力成本": 1500000.0, "药品耗材": 1000000.0},
        }

        net_contribution = {
            "dept_id": "D001",
            "dept_name": "心内科",
            "beds": 50,
            "staff_count": 20,
            "net_contribution": 1500000.0,
            "gross_contribution": 1800000.0,
            "net_margin": 30.0,
            "gross_margin": 36.0,
            "rank": 1,
            "rank_by_per_bed": 1,
            "rank_by_per_staff": 1,
        }

        config = LLMConfig(mock_mode=True)
        report = generate_dept_report(
            dept_name="心内科",
            revenue_data=revenue_data,
            cost_data=cost_data,
            net_contribution=net_contribution,
            config=config,
        )

        assert "心内科" in report
        assert "经营分析报告" in report
        assert "模拟报告" in report or "mock" in report.lower()

    def test_generate_report_with_callback(self):
        """测试带回调的报告生成"""
        revenue_data = {
            "total_revenue": 3000000.0,
            "revenue_by_category": {"手术收入": 1000000.0},
        }

        cost_data = {
            "total_cost": 2000000.0,
            "cost_by_category": {"人力成本": 800000.0},
        }

        net_contribution = {
            "dept_id": "D002",
            "dept_name": "骨科",
            "beds": 40,
            "staff_count": 15,
            "net_contribution": 1000000.0,
            "gross_contribution": 1200000.0,
            "net_margin": 33.3,
            "gross_margin": 40.0,
            "rank": 2,
            "rank_by_per_bed": 2,
            "rank_by_per_staff": 3,
        }

        collected_output = []

        def stream_callback(chunk: str):
            collected_output.append(chunk)

        config = LLMConfig(mock_mode=True)
        report = generate_dept_report(
            dept_name="骨科",
            revenue_data=revenue_data,
            cost_data=cost_data,
            net_contribution=net_contribution,
            config=config,
            stream_callback=stream_callback,
        )

        # Mock模式不支持流式回调，应该返回完整响应
        assert "骨科" in report


class TestFormatLLMConfigHelp:
    """测试格式化LLM配置帮助信息"""

    def test_format_help(self):
        """测试格式化帮助信息"""
        help_text = format_llm_config_help()

        assert "LLM" in help_text or "API" in help_text
        assert "OPENAI_API_KEY" in help_text
        assert "MOCK_MODE" in help_text


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
