"""
data_loader 模块单元测试
"""

import json
import tempfile
from pathlib import Path

import pytest

from src.data_loader import (
    DataValidationError,
    DataLoadError,
    validate_revenue_record,
    validate_revenue_data,
    load_revenue_data,
    aggregate_by_dept,
    aggregate_by_category,
    get_revenue_by_period,
    calculate_category_percentage,
    validate_cost_record,
    validate_cost_data,
    load_cost_data,
    aggregate_cost_by_dept,
    aggregate_cost_by_category,
    get_cost_by_period,
    calculate_cost_percentage,
    allocate_management_costs,
)


# 测试数据
SAMPLE_REVENUE_DATA = [
    {
        "record_id": "R001",
        "dept_id": "D001",
        "category": "药品收入",
        "amount": 2850000,
        "date": "2026-01"
    },
    {
        "record_id": "R002",
        "dept_id": "D001",
        "category": "检查收入",
        "amount": 860000,
        "date": "2026-01"
    },
    {
        "record_id": "R003",
        "dept_id": "D001",
        "category": "药品收入",
        "amount": 2950000,
        "date": "2026-02"
    },
    {
        "record_id": "R004",
        "dept_id": "D002",
        "category": "手术收入",
        "amount": 1850000,
        "date": "2026-01"
    },
]


class TestValidateRevenueRecord:
    """测试 validate_revenue_record 函数"""

    def test_valid_record(self):
        record = {
            "record_id": "R001",
            "dept_id": "D001",
            "category": "药品收入",
            "amount": 1000,
            "date": "2026-01"
        }
        errors = validate_revenue_record(record, 0)
        assert errors == []

    def test_missing_required_field(self):
        record = {
            "record_id": "R001",
            "dept_id": "D001",
            "category": "药品收入",
            "amount": 1000
            # 缺少 date
        }
        errors = validate_revenue_record(record, 0)
        assert len(errors) == 1
        assert "缺少必需字段 'date'" in errors[0]

    def test_negative_amount(self):
        record = {
            "record_id": "R001",
            "dept_id": "D001",
            "category": "药品收入",
            "amount": -100,
            "date": "2026-01"
        }
        errors = validate_revenue_record(record, 0)
        assert any("金额不能为负数" in e for e in errors)

    def test_invalid_date_format(self):
        record = {
            "record_id": "R001",
            "dept_id": "D001",
            "category": "药品收入",
            "amount": 1000,
            "date": "2026-1-15"  # 错误格式
        }
        errors = validate_revenue_record(record, 0)
        assert any("日期格式错误" in e for e in errors)

    def test_wrong_field_type(self):
        record = {
            "record_id": "R001",
            "dept_id": "D001",
            "category": "药品收入",
            "amount": "1000",  # 应该是数字
            "date": "2026-01"
        }
        errors = validate_revenue_record(record, 0)
        assert any("类型错误" in e for e in errors)


class TestValidateRevenueData:
    """测试 validate_revenue_data 函数"""

    def test_valid_data(self):
        errors = validate_revenue_data(SAMPLE_REVENUE_DATA)
        assert errors == []

    def test_empty_data(self):
        errors = validate_revenue_data([])
        assert any("数据为空" in e for e in errors)

    def test_not_a_list(self):
        errors = validate_revenue_data({"key": "value"})
        assert any("期望列表" in e for e in errors)


class TestLoadRevenueData:
    """测试 load_revenue_data 函数"""

    def test_load_valid_file(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(SAMPLE_REVENUE_DATA, f)
            temp_path = f.name

        try:
            records = load_revenue_data(temp_path)
            assert len(records) == 4
            assert records[0].dept_id == "D001"
            assert records[0].amount == 2850000.0
        finally:
            Path(temp_path).unlink()

    def test_file_not_found(self):
        with pytest.raises(DataLoadError) as exc_info:
            load_revenue_data("nonexistent_file.json")
        assert "文件不存在" in str(exc_info.value)

    def test_invalid_json(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            f.write("{ invalid json }")
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError) as exc_info:
                load_revenue_data(temp_path)
            assert "JSON 解析错误" in str(exc_info.value)
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_validation_error(self):
        invalid_data = [
            {
                "record_id": "R001",
                "dept_id": "D001",
                "category": "药品收入",
                "amount": -100,  # 负数金额
                "date": "2026-01"
            }
        ]
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(invalid_data, f)
            temp_path = f.name

        try:
            with pytest.raises(DataValidationError) as exc_info:
                load_revenue_data(temp_path)
            assert "数据验证失败" in str(exc_info.value)
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestAggregateByDept:
    """测试 aggregate_by_dept 函数"""

    def test_aggregate_single_dept(self):
        from src.models import RevenueRecord
        test_records = [
            RevenueRecord(
                dept_id="D001",
                category="药品收入",
                amount=2850000.0,
                record_date="2026-01"
            ),
            RevenueRecord(
                dept_id="D001",
                category="检查收入",
                amount=860000.0,
                record_date="2026-01"
            ),
        ]

        dept_info = {
            "D001": {"name": "心内科", "beds": 50, "staff_count": 20}
        }

        result = aggregate_by_dept(test_records, dept_info)

        assert "D001" in result
        assert result["D001"].total_revenue == 3710000.0
        assert result["D001"].dept_name == "心内科"
        assert result["D001"].revenue_by_category["药品收入"] == 2850000.0
        assert result["D001"].revenue_by_category["检查收入"] == 860000.0
        assert result["D001"].revenue_per_bed == 74200.0
        assert result["D001"].revenue_per_staff == 185500.0

    def test_aggregate_multiple_depts(self):
        from src.models import RevenueRecord
        test_records = [
            RevenueRecord(
                dept_id="D001",
                category="药品收入",
                amount=1000.0,
                record_date="2026-01"
            ),
            RevenueRecord(
                dept_id="D002",
                category="手术收入",
                amount=2000.0,
                record_date="2026-01"
            ),
        ]

        result = aggregate_by_dept(test_records)

        assert len(result) == 2
        assert result["D001"].total_revenue == 1000.0
        assert result["D002"].total_revenue == 2000.0

    def test_top_categories(self):
        from src.models import RevenueRecord
        test_records = [
            RevenueRecord(dept_id="D001", category="药品收入", amount=5000.0, record_date="2026-01"),
            RevenueRecord(dept_id="D001", category="检查收入", amount=3000.0, record_date="2026-01"),
            RevenueRecord(dept_id="D001", category="手术收入", amount=1000.0, record_date="2026-01"),
            RevenueRecord(dept_id="D001", category="床位收入", amount=500.0, record_date="2026-01"),
        ]

        result = aggregate_by_dept(test_records)

        assert len(result["D001"].top_categories) == 3
        assert result["D001"].top_categories[0]["category"] == "药品收入"
        assert result["D001"].top_categories[0]["amount"] == 5000.0


class TestAggregateByCategory:
    """测试 aggregate_by_category 函数"""

    def test_aggregate_categories(self):
        from src.models import RevenueRecord
        test_records = [
            RevenueRecord(dept_id="D001", category="药品收入", amount=1000.0, record_date="2026-01"),
            RevenueRecord(dept_id="D002", category="药品收入", amount=2000.0, record_date="2026-01"),
            RevenueRecord(dept_id="D001", category="检查收入", amount=500.0, record_date="2026-01"),
        ]

        result = aggregate_by_category(test_records)

        assert result["药品收入"] == 3000.0
        assert result["检查收入"] == 500.0


class TestGetRevenueByPeriod:
    """测试 get_revenue_by_period 函数"""

    def test_group_by_period(self):
        from src.models import RevenueRecord
        test_records = [
            RevenueRecord(dept_id="D001", category="药品收入", amount=1000.0, record_date="2026-01"),
            RevenueRecord(dept_id="D001", category="检查收入", amount=500.0, record_date="2026-01"),
            RevenueRecord(dept_id="D001", category="药品收入", amount=2000.0, record_date="2026-02"),
        ]

        result = get_revenue_by_period(test_records)

        assert "2026-01" in result
        assert "2026-02" in result
        assert result["2026-01"]["D001"] == 1500.0
        assert result["2026-02"]["D001"] == 2000.0


class TestCalculateCategoryPercentage:
    """测试 calculate_category_percentage 函数"""

    def test_calculate_percentage(self):
        category_summary = {
            "药品收入": 5000.0,
            "检查收入": 3000.0,
            "手术收入": 2000.0
        }

        result = calculate_category_percentage(category_summary)

        assert result["药品收入"] == 50.0
        assert result["检查收入"] == 30.0
        assert result["手术收入"] == 20.0
        # 验证总和为 100
        assert sum(result.values()) == 100.0

    def test_empty_input(self):
        result = calculate_category_percentage({})
        assert result == {}


# ==================== 成本数据加载和汇总测试 ====================


SAMPLE_COST_DATA = [
    {
        "record_id": "C001",
        "dept_id": "D001",
        "category": "人力成本",
        "amount": 1680000,
        "date": "2026-01"
    },
    {
        "record_id": "C002",
        "dept_id": "D001",
        "category": "药品耗材",
        "amount": 1420000,
        "date": "2026-01"
    },
    {
        "record_id": "C003",
        "dept_id": "D001",
        "category": "管理分摊",
        "amount": 320000,
        "date": "2026-01"
    },
    {
        "record_id": "C004",
        "dept_id": "D002",
        "category": "人力成本",
        "amount": 1440000,
        "date": "2026-01"
    },
]


class TestValidateCostRecord:
    """测试 validate_cost_record 函数"""

    def test_valid_record(self):
        record = {
            "record_id": "C001",
            "dept_id": "D001",
            "category": "人力成本",
            "amount": 1680000,
            "date": "2026-01"
        }
        errors = validate_cost_record(record, 0)
        assert errors == []

    def test_missing_required_field(self):
        record = {
            "record_id": "C001",
            "dept_id": "D001",
            "category": "人力成本",
            "amount": 1680000
            # 缺少 date
        }
        errors = validate_cost_record(record, 0)
        assert len(errors) == 1
        assert "缺少必需字段 'date'" in errors[0]

    def test_negative_amount(self):
        record = {
            "record_id": "C001",
            "dept_id": "D001",
            "category": "人力成本",
            "amount": -100,
            "date": "2026-01"
        }
        errors = validate_cost_record(record, 0)
        assert any("金额不能为负数" in e for e in errors)

    def test_invalid_date_format(self):
        record = {
            "record_id": "C001",
            "dept_id": "D001",
            "category": "人力成本",
            "amount": 1680000,
            "date": "2026-1"  # 错误格式
        }
        errors = validate_cost_record(record, 0)
        assert any("日期格式错误" in e for e in errors)

    def test_wrong_field_type(self):
        record = {
            "record_id": "C001",
            "dept_id": "D001",
            "category": "人力成本",
            "amount": "1680000",  # 应该是数字
            "date": "2026-01"
        }
        errors = validate_cost_record(record, 0)
        assert any("类型错误" in e for e in errors)


class TestValidateCostData:
    """测试 validate_cost_data 函数"""

    def test_valid_data(self):
        errors = validate_cost_data(SAMPLE_COST_DATA)
        assert errors == []

    def test_empty_data(self):
        errors = validate_cost_data([])
        assert any("数据为空" in e for e in errors)

    def test_not_a_list(self):
        errors = validate_cost_data({"key": "value"})
        assert any("期望列表" in e for e in errors)


class TestLoadCostData:
    """测试 load_cost_data 函数"""

    def test_load_valid_file(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(SAMPLE_COST_DATA, f)
            temp_path = f.name

        try:
            records = load_cost_data(temp_path)
            assert len(records) == 4
            assert records[0].dept_id == "D001"
            assert records[0].amount == 1680000.0
            assert records[0].category == "人力成本"
        finally:
            Path(temp_path).unlink()

    def test_file_not_found(self):
        with pytest.raises(DataLoadError) as exc_info:
            load_cost_data("nonexistent_file.json")
        assert "文件不存在" in str(exc_info.value)

    def test_invalid_json(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            f.write("{ invalid json }")
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError) as exc_info:
                load_cost_data(temp_path)
            assert "JSON 解析错误" in str(exc_info.value)
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_validation_error(self):
        invalid_data = [
            {
                "record_id": "C001",
                "dept_id": "D001",
                "category": "人力成本",
                "amount": -100,  # 负数金额
                "date": "2026-01"
            }
        ]
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(invalid_data, f)
            temp_path = f.name

        try:
            with pytest.raises(DataValidationError) as exc_info:
                load_cost_data(temp_path)
            assert "数据验证失败" in str(exc_info.value)
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestAggregateCostByDept:
    """测试 aggregate_cost_by_dept 函数"""

    def test_aggregate_single_dept(self):
        from src.models import CostRecord
        test_records = [
            CostRecord(
                dept_id="D001",
                category="人力成本",
                amount=1680000.0,
                period="2026-01"
            ),
            CostRecord(
                dept_id="D001",
                category="药品耗材",
                amount=1420000.0,
                period="2026-01"
            ),
        ]

        dept_info = {
            "D001": {"name": "心内科", "beds": 50, "staff_count": 20}
        }

        result = aggregate_cost_by_dept(test_records, dept_info)

        assert "D001" in result
        assert result["D001"].total_cost == 3100000.0
        assert result["D001"].dept_name == "心内科"
        assert result["D001"].cost_by_category["人力成本"] == 1680000.0
        assert result["D001"].cost_by_category["药品耗材"] == 1420000.0
        assert result["D001"].cost_per_bed == 62000.0
        assert result["D001"].cost_per_staff == 155000.0

    def test_aggregate_multiple_depts(self):
        from src.models import CostRecord
        test_records = [
            CostRecord(
                dept_id="D001",
                category="人力成本",
                amount=1680000.0,
                period="2026-01"
            ),
            CostRecord(
                dept_id="D002",
                category="人力成本",
                amount=1440000.0,
                period="2026-01"
            ),
        ]

        result = aggregate_cost_by_dept(test_records)

        assert len(result) == 2
        assert result["D001"].total_cost == 1680000.0
        assert result["D002"].total_cost == 1440000.0


class TestAggregateCostByCategory:
    """测试 aggregate_cost_by_category 函数"""

    def test_aggregate_categories(self):
        from src.models import CostRecord
        test_records = [
            CostRecord(dept_id="D001", category="人力成本", amount=1680000.0, period="2026-01"),
            CostRecord(dept_id="D002", category="人力成本", amount=1440000.0, period="2026-01"),
            CostRecord(dept_id="D001", category="药品耗材", amount=1420000.0, period="2026-01"),
        ]

        result = aggregate_cost_by_category(test_records)

        assert result["人力成本"] == 3120000.0
        assert result["药品耗材"] == 1420000.0


class TestGetCostByPeriod:
    """测试 get_cost_by_period 函数"""

    def test_group_by_period(self):
        from src.models import CostRecord
        test_records = [
            CostRecord(dept_id="D001", category="人力成本", amount=1680000.0, period="2026-01"),
            CostRecord(dept_id="D001", category="药品耗材", amount=1420000.0, period="2026-01"),
            CostRecord(dept_id="D001", category="人力成本", amount=1720000.0, period="2026-02"),
        ]

        result = get_cost_by_period(test_records)

        assert "2026-01" in result
        assert "2026-02" in result
        assert result["2026-01"]["D001"] == 3100000.0
        assert result["2026-02"]["D001"] == 1720000.0


class TestCalculateCostPercentage:
    """测试 calculate_cost_percentage 函数"""

    def test_calculate_percentage(self):
        category_summary = {
            "人力成本": 5000000.0,
            "药品耗材": 3000000.0,
            "设备折旧": 2000000.0
        }

        result = calculate_cost_percentage(category_summary)

        assert result["人力成本"] == 50.0
        assert result["药品耗材"] == 30.0
        assert result["设备折旧"] == 20.0
        # 验证总和为 100
        assert sum(result.values()) == 100.0

    def test_empty_input(self):
        result = calculate_cost_percentage({})
        assert result == {}


class TestAllocateManagementCosts:
    """测试 allocate_management_costs 函数"""

    def test_allocate_by_revenue_ratio(self):
        from src.models import DepartmentCostSummary, DepartmentRevenueSummary

        # 创建成本汇总
        dept_cost_summary = {
            "D001": DepartmentCostSummary(
                dept_id="D001",
                dept_name="心内科",
                total_cost=3845000.0,
                cost_by_category={"人力成本": 1680000.0, "药品耗材": 1420000.0, "管理分摊": 320000.0, "设备折旧": 280000.0, "能耗成本": 125000.0}
            ),
            "D002": DepartmentCostSummary(
                dept_id="D002",
                dept_name="骨科",
                total_cost=3225000.0,
                cost_by_category={"人力成本": 1440000.0, "药品耗材": 980000.0, "管理分摊": 285000.0, "设备折旧": 420000.0, "能耗成本": 98000.0}
            ),
        }

        # 创建收入汇总
        dept_revenue_summary = {
            "D001": DepartmentRevenueSummary(
                dept_id="D001",
                dept_name="心内科",
                total_revenue=8500000.0,
                revenue_by_category={"药品收入": 5000000.0, "检查收入": 2000000.0, "诊疗收入": 1500000.0}
            ),
            "D002": DepartmentRevenueSummary(
                dept_id="D002",
                dept_name="骨科",
                total_revenue=6200000.0,
                revenue_by_category={"手术收入": 3500000.0, "药品收入": 1500000.0, "检查收入": 1200000.0}
            ),
        }

        result = allocate_management_costs(dept_cost_summary, dept_revenue_summary)

        # 验证分摊逻辑
        # 全院总收入 = 8500000 + 6200000 = 14700000
        # D001收入占比 = 8500000 / 14700000 ≈ 57.82%
        # D002收入占比 = 6200000 / 14700000 ≈ 42.18%
        # 全院管理分摊总额 = 320000 + 285000 = 605000

        # 验证D001有分摊值
        assert result["D001"].management_allocation > 0
        # 验证D002有分摊值
        assert result["D002"].management_allocation > 0
        # 验证总管理分摊不变
        total_mgmt = result["D001"].management_allocation + result["D002"].management_allocation
        assert abs(total_mgmt - 605000.0) < 0.01


# ==================== Excel/CSV 导入测试 ====================


class TestBuildColumnMapping:
    """测试列名映射构建"""

    def test_build_mapping_with_exact_match(self):
        from src.data_loader import build_column_mapping

        mapping_dict = {
            "dept_id": ["dept_id", "科室ID"],
            "amount": ["amount", "金额"]
        }
        available_columns = ["dept_id", "amount", "category"]
        result = build_column_mapping(mapping_dict, available_columns)
        assert result["dept_id"] == "dept_id"
        assert result["amount"] == "amount"

    def test_build_mapping_with_alias(self):
        from src.data_loader import build_column_mapping

        mapping_dict = {
            "dept_id": ["dept_id", "科室ID"],
            "amount": ["amount", "金额"]
        }
        available_columns = ["科室ID", "金额", "category"]
        result = build_column_mapping(mapping_dict, available_columns)
        assert result["dept_id"] == "科室ID"
        assert result["amount"] == "金额"

    def test_build_mapping_case_insensitive(self):
        from src.data_loader import build_column_mapping

        mapping_dict = {
            "dept_id": ["dept_id", "科室ID"]
        }
        available_columns = ["DEPT_ID", "科室ID"]
        result = build_column_mapping(mapping_dict, available_columns)
        assert result["dept_id"] == "DEPT_ID"


class TestRemapDataframeColumns:
    """测试 DataFrame 列名重映射"""

    def test_remap_columns(self):
        from src.data_loader import remap_dataframe_columns
        import pandas as pd

        df = pd.DataFrame({
            "科室ID": ["D001", "D002"],
            "金额": [1000, 2000]
        })
        mapping = {"dept_id": "科室ID", "amount": "金额"}
        result = remap_dataframe_columns(df, mapping)
        assert "dept_id" in result.columns
        assert "amount" in result.columns


class TestLoadRevenueFromExcel:
    """测试从 Excel 加载收入数据"""

    def test_load_from_excel_basic(self):
        from src.data_loader import load_revenue_from_excel
        import pandas as pd

        # 创建测试 Excel 文件
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            temp_path = f.name

        try:
            # 写入 Excel 文件
            df = pd.DataFrame({
                "dept_id": ["D001", "D002"],
                "category": ["药品收入", "检查收入"],
                "amount": [1000.0, 2000.0],
                "date": ["2026-01", "2026-01"]
            })
            df.to_excel(temp_path, index=False, engine="openpyxl")

            # 加载数据
            records = load_revenue_from_excel(temp_path)
            assert len(records) == 2
            assert records[0].dept_id == "D001"
            assert records[0].amount == 1000.0
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_load_from_excel_with_alias_columns(self):
        from src.data_loader import load_revenue_from_excel
        import pandas as pd

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            temp_path = f.name

        try:
            # 使用别名列名
            df = pd.DataFrame({
                "科室ID": ["D001"],
                "分类": ["药品收入"],
                "数额": [5000.0],
                "记录日期": ["2026-01"]
            })
            df.to_excel(temp_path, index=False, engine="openpyxl")

            records = load_revenue_from_excel(temp_path)
            assert len(records) == 1
            assert records[0].dept_id == "D001"
            assert records[0].amount == 5000.0
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_load_from_excel_file_not_found(self):
        from src.data_loader import load_revenue_from_excel, DataLoadError

        with pytest.raises(DataLoadError) as exc_info:
            load_revenue_from_excel("nonexistent.xlsx")
        assert "文件不存在" in str(exc_info.value)

    def test_load_from_excel_invalid_file_type(self):
        from src.data_loader import load_revenue_from_excel, DataLoadError

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError) as exc_info:
                load_revenue_from_excel(temp_path)
            assert "仅支持 Excel 文件" in str(exc_info.value)
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestLoadRevenueFromCSV:
    """测试从 CSV 加载收入数据"""

    def test_load_from_csv_basic(self):
        from src.data_loader import load_revenue_from_csv

        with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False, encoding="utf-8") as f:
            f.write("dept_id,category,amount,date\n")
            f.write("D001,药品收入,1000.0,2026-01\n")
            f.write("D002,检查收入,2000.0,2026-01\n")
            temp_path = f.name

        try:
            records = load_revenue_from_csv(temp_path)
            assert len(records) == 2
            assert records[0].dept_id == "D001"
            assert records[0].amount == 1000.0
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_load_from_csv_with_alias_columns(self):
        from src.data_loader import load_revenue_from_csv

        with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False, encoding="utf-8") as f:
            f.write("科室ID,分类,数额,记录日期\n")
            f.write("D001,药品收入,5000.0,2026-01\n")
            temp_path = f.name

        try:
            records = load_revenue_from_csv(temp_path)
            assert len(records) == 1
            assert records[0].dept_id == "D001"
            assert records[0].amount == 5000.0
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_load_from_csv_gbk_encoding(self):
        from src.data_loader import load_revenue_from_csv

        with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False, encoding="gbk") as f:
            f.write("dept_id,category,amount,date\n")
            f.write("D001,药品收入,3000.0,2026-01\n")
            temp_path = f.name

        try:
            records = load_revenue_from_csv(temp_path)
            assert len(records) == 1
            assert records[0].dept_id == "D001"
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestLoadRevenueAuto:
    """测试自动检测文件类型加载收入数据"""

    def test_load_auto_excel(self):
        from src.data_loader import load_revenue_auto
        import pandas as pd

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            temp_path = f.name

        try:
            df = pd.DataFrame({
                "dept_id": ["D001"],
                "category": ["药品收入"],
                "amount": [1500.0],
                "date": ["2026-01"]
            })
            df.to_excel(temp_path, index=False, engine="openpyxl")

            records = load_revenue_auto(temp_path)
            assert len(records) == 1
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_load_auto_csv(self):
        from src.data_loader import load_revenue_auto

        with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False, encoding="utf-8") as f:
            f.write("dept_id,category,amount,date\n")
            f.write("D001,药品收入,1500.0,2026-01\n")
            temp_path = f.name

        try:
            records = load_revenue_auto(temp_path)
            assert len(records) == 1
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_load_auto_unsupported_type(self):
        from src.data_loader import load_revenue_auto, DataLoadError

        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError) as exc_info:
                load_revenue_auto(temp_path)
            assert "不支持的文件类型" in str(exc_info.value)
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestLoadCostFromExcel:
    """测试从 Excel 加载成本数据"""

    def test_load_from_excel_basic(self):
        from src.data_loader import load_cost_from_excel
        import pandas as pd

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            temp_path = f.name

        try:
            df = pd.DataFrame({
                "dept_id": ["D001", "D002"],
                "category": ["人力成本", "耗材"],
                "amount": [5000.0, 3000.0],
                "date": ["2026-01", "2026-01"]
            })
            df.to_excel(temp_path, index=False, engine="openpyxl")

            records = load_cost_from_excel(temp_path)
            assert len(records) == 2
            assert records[0].dept_id == "D001"
            assert records[0].amount == 5000.0
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_load_from_excel_with_alias_columns(self):
        from src.data_loader import load_cost_from_excel
        import pandas as pd

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            temp_path = f.name

        try:
            df = pd.DataFrame({
                "科室ID": ["D001"],
                "分类": ["人力成本"],
                "数额": [8000.0],
                "日期": ["2026-01"]
            })
            df.to_excel(temp_path, index=False, engine="openpyxl")

            records = load_cost_from_excel(temp_path)
            assert len(records) == 1
            assert records[0].dept_id == "D001"
            assert records[0].amount == 8000.0
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestLoadCostFromCSV:
    """测试从 CSV 加载成本数据"""

    def test_load_from_csv_basic(self):
        from src.data_loader import load_cost_from_csv

        with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False, encoding="utf-8") as f:
            f.write("dept_id,category,amount,date\n")
            f.write("D001,人力成本,6000.0,2026-01\n")
            f.write("D002,耗材,4000.0,2026-01\n")
            temp_path = f.name

        try:
            records = load_cost_from_csv(temp_path)
            assert len(records) == 2
            assert records[0].dept_id == "D001"
            assert records[0].amount == 6000.0
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestLoadCostAuto:
    """测试自动检测文件类型加载成本数据"""

    def test_load_auto_excel(self):
        from src.data_loader import load_cost_auto
        import pandas as pd

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            temp_path = f.name

        try:
            df = pd.DataFrame({
                "dept_id": ["D001"],
                "category": ["人力成本"],
                "amount": [7000.0],
                "date": ["2026-01"]
            })
            df.to_excel(temp_path, index=False, engine="openpyxl")

            records = load_cost_auto(temp_path)
            assert len(records) == 1
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_load_auto_csv(self):
        from src.data_loader import load_cost_auto

        with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False, encoding="utf-8") as f:
            f.write("dept_id,category,amount,date\n")
            f.write("D001,人力成本,7000.0,2026-01\n")
            temp_path = f.name

        try:
            records = load_cost_auto(temp_path)
            assert len(records) == 1
        finally:
            Path(temp_path).unlink(missing_ok=True)


class TestDetectAndLoadFile:
    """测试自动检测文件类型加载"""

    def test_detect_excel(self):
        from src.data_loader import detect_and_load_file
        import pandas as pd

        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            temp_path = f.name

        try:
            df = pd.DataFrame({"col1": [1, 2, 3]})
            df.to_excel(temp_path, index=False, engine="openpyxl")

            result = detect_and_load_file(temp_path)
            assert len(result) == 3
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_detect_csv(self):
        from src.data_loader import detect_and_load_file

        with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False, encoding="utf-8") as f:
            f.write("col1,col2\n1,2\n3,4\n")
            temp_path = f.name

        try:
            result = detect_and_load_file(temp_path)
            assert len(result) == 2
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_unsupported_type(self):
        from src.data_loader import detect_and_load_file, DataLoadError

        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            temp_path = f.name

        try:
            with pytest.raises(DataLoadError) as exc_info:
                detect_and_load_file(temp_path)
            assert "不支持的文件类型" in str(exc_info.value)
        finally:
            Path(temp_path).unlink(missing_ok=True)