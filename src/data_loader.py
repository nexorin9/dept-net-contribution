"""
科室净贡献度排行系统 - 数据加载模块

实现收入和成本数据的加载、解析和汇总功能。
支持 JSON、Excel 和 CSV 格式。
"""

import json
from pathlib import Path
from typing import Optional

import pandas as pd

from .models import RevenueRecord, DepartmentRevenueSummary, CostRecord, DepartmentCostSummary, Department


class DataValidationError(Exception):
    """数据验证错误"""
    pass


class DataLoadError(Exception):
    """数据加载错误"""
    pass


# ==================== 列名映射配置 ====================
# 支持不同 HIS 系统的列名差异

# 收入数据列名映射
REVENUE_COLUMN_MAPPING = {
    # 标准列名 -> 可能的别名
    "record_id": ["record_id", "记录ID", "记录编号", "ID", "序号", "id"],
    "dept_id": ["dept_id", "科室ID", "科室编号", "科室代码", "部门ID", "部门编号"],
    "category": ["category", "分类", "收费项目分类", "项目分类", "收入分类", "类别"],
    "amount": ["amount", "金额", "收入金额", "收费金额", "数额", "sum", "total"],
    "date": ["date", "日期", "记录日期", "结算日期", "发生日期", "时间"],
    "item_name": ["item_name", "项目名称", "收费项目名称", "项目名", "名称", "item"],
    "quantity": ["quantity", "数量", "数量", "qty", "count"],
}

# 成本数据列名映射
COST_COLUMN_MAPPING = {
    # 标准列名 -> 可能的别名
    "record_id": ["record_id", "记录ID", "记录编号", "ID", "序号", "id"],
    "dept_id": ["dept_id", "科室ID", "科室编号", "科室代码", "部门ID", "部门编号"],
    "category": ["category", "分类", "成本分类", "费用分类", "类别", "type"],
    "amount": ["amount", "金额", "成本金额", "支出金额", "数额", "sum", "total", "cost"],
    "date": ["date", "日期", "期间", "月份", "结算日期", "发生日期", "时间", "period"],
    "description": ["description", "描述", "说明", "备注", "remark", "note"],
}

# 科室信息列名映射
DEPT_COLUMN_MAPPING = {
    "dept_id": ["dept_id", "科室ID", "科室编号", "科室代码", "部门ID", "部门编号"],
    "name": ["name", "科室名称", "名称", "部门名称", "dept_name"],
    "beds": ["beds", "床位数", "床位", "beds_count", "bed_count"],
    "staff_count": ["staff_count", "员工人数", "人数", "人员数", "staff", "员工数"],
    "category": ["category", "科室类型", "类型", "dept_type", "type"],
}


def build_column_mapping(mapping_dict: dict[str, list[str]], available_columns: list[str]) -> dict[str, str]:
    """
    根据可用列名构建映射字典

    Args:
        mapping_dict: 标准列名到可能别名的映射
        available_columns: 实际文件中的列名列表

    Returns:
        标准列名到实际列名的映射
    """
    result = {}
    available_lower = {col.lower(): col for col in available_columns}

    for std_name, aliases in mapping_dict.items():
        for alias in aliases:
            alias_lower = alias.lower()
            if alias_lower in available_lower:
                result[std_name] = available_lower[alias_lower]
                break
    return result


def remap_dataframe_columns(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    """
    根据映射重命名 DataFrame 列名

    Args:
        df: 原始 DataFrame
        mapping: 标准列名到实际列名的映射

    Returns:
        重命名后的 DataFrame
    """
    df = df.copy()
    # mapping: k = 标准列名, v = 实际列名
    # 需要将实际列名重命名为标准列名
    rename_dict = {v: k for k, v in mapping.items() if v in df.columns}
    return df.rename(columns=rename_dict)


def detect_and_load_file(filepath: str | Path, file_type: str = "auto") -> pd.DataFrame:
    """
    自动检测文件类型并加载

    Args:
        filepath: 文件路径
        file_type: 文件类型，"auto"、"csv"、"excel"、"json"

    Returns:
        pandas DataFrame
    """
    path = Path(filepath)

    if not path.exists():
        raise DataLoadError(f"文件不存在: {filepath}")

    if file_type == "auto":
        suffix = path.suffix.lower()
        if suffix in [".xlsx", ".xls"]:
            file_type = "excel"
        elif suffix == ".csv":
            file_type = "csv"
        elif suffix == ".json":
            file_type = "json"
        else:
            raise DataLoadError(f"不支持的文件类型: {suffix}")

    if file_type == "excel":
        try:
            return pd.read_excel(filepath, engine="openpyxl")
        except Exception as e:
            raise DataLoadError(f"Excel 文件读取失败: {e}")
    elif file_type == "csv":
        try:
            # 尝试不同编码
            for encoding in ["utf-8", "gbk", "gb2312", "gb18030"]:
                try:
                    return pd.read_csv(filepath, encoding=encoding)
                except UnicodeDecodeError:
                    continue
            raise DataLoadError("CSV 文件编码不支持（已尝试 UTF-8、GBK、GB2312、GB18030）")
        except Exception as e:
            raise DataLoadError(f"CSV 文件读取失败: {e}")
    elif file_type == "json":
        try:
            return pd.read_json(filepath, encoding="utf-8")
        except Exception as e:
            raise DataLoadError(f"JSON 文件读取失败: {e}")
    else:
        raise DataLoadError(f"不支持的文件类型: {file_type}")


def validate_revenue_record(record: dict, index: int) -> list[str]:
    """
    验证单条收入记录

    Args:
        record: 收入记录字典
        index: 记录索引

    Returns:
        错误信息列表，空列表表示验证通过
    """
    errors = []
    required_fields = ["record_id", "dept_id", "category", "amount", "date"]
    field_types = {
        "record_id": str,
        "dept_id": str,
        "category": str,
        "amount": (int, float),
        "date": str
    }

    for field in required_fields:
        if field not in record:
            errors.append(f"记录 {index}: 缺少必需字段 '{field}'")
        elif field in field_types:
            expected_types = field_types[field] if isinstance(field_types[field], tuple) else (field_types[field],)
            if not isinstance(record[field], expected_types):
                errors.append(
                    f"记录 {index}: 字段 '{field}' 类型错误，"
                    f"期望 {expected_types[0].__name__}，实际 {type(record[field]).__name__}"
                )

    # 验证金额不为负
    if "amount" in record and isinstance(record["amount"], (int, float)):
        if record["amount"] < 0:
            errors.append(f"记录 {index}: 金额不能为负数")

    # 验证日期格式
    if "date" in record and isinstance(record["date"], str):
        if not _is_valid_date_format(record["date"]):
            errors.append(f"记录 {index}: 日期格式错误，期望 YYYY-MM 或 YYYY-MM-DD，实际 '{record['date']}'")

    return errors


def _is_valid_date_format(date_str: str) -> bool:
    """检查日期格式是否有效"""
    if len(date_str) == 7:  # YYYY-MM
        parts = date_str.split("-")
        return len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit()
    elif len(date_str) == 10:  # YYYY-MM-DD
        parts = date_str.split("-")
        return len(parts) == 3 and all(p.isdigit() for p in parts)
    return False


def validate_revenue_data(data: list[dict]) -> list[str]:
    """
    验证收入数据集

    Args:
        data: 收入记录列表

    Returns:
        错误信息列表，空列表表示验证通过
    """
    if not isinstance(data, list):
        return ["数据格式错误：期望列表，实际为 " + type(data).__name__]

    if len(data) == 0:
        return ["数据为空"]

    all_errors = []
    for i, record in enumerate(data):
        errors = validate_revenue_record(record, i)
        all_errors.extend(errors)

    return all_errors


def load_revenue_data(filepath: str | Path) -> list[RevenueRecord]:
    """
    加载收入JSON数据

    Args:
        filepath: JSON文件路径

    Returns:
        RevenueRecord 对象列表

    Raises:
        DataLoadError: 文件不存在或格式错误
        DataValidationError: 数据验证失败
    """
    path = Path(filepath)

    if not path.exists():
        raise DataLoadError(f"文件不存在: {filepath}")

    if not path.suffix.lower() == ".json":
        raise DataLoadError(f"仅支持 JSON 格式文件: {filepath}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise DataLoadError(f"JSON 解析错误: {e}")
    except Exception as e:
        raise DataLoadError(f"读取文件失败: {e}")

    # 验证数据
    errors = validate_revenue_data(data)
    if errors:
        raise DataValidationError("数据验证失败:\n" + "\n".join(errors))

    # 转换为 RevenueRecord 对象
    records = []
    for item in data:
        record = RevenueRecord(
            dept_id=item["dept_id"],
            category=item["category"],
            amount=float(item["amount"]),
            record_date=item["date"],
            item_name=item.get("item_name", ""),
            quantity=item.get("quantity", 1)
        )
        records.append(record)

    return records


def load_revenue_to_dataframe(filepath: str | Path) -> pd.DataFrame:
    """
    加载收入数据到 pandas DataFrame

    Args:
        filepath: JSON文件路径

    Returns:
        pandas DataFrame
    """
    records = load_revenue_data(filepath)
    data = [
        {
            "record_id": getattr(r, 'record_id', None),
            "dept_id": r.dept_id,
            "category": r.category,
            "amount": r.amount,
            "date": r.record_date,
            "item_name": r.item_name,
            "quantity": r.quantity
        }
        for r in records
    ]
    return pd.DataFrame(data)


# ==================== Excel/CSV 收入数据导入 ====================


def load_revenue_from_excel(
    filepath: str | Path,
    column_mapping: Optional[dict[str, str]] = None,
    sheet_name: Optional[str] = 0
) -> list[RevenueRecord]:
    """
    从 Excel 文件加载收入数据

    Args:
        filepath: Excel 文件路径
        column_mapping: 可选的列名映射，如 {"科室ID": "dept_id", "金额": "amount"}
        sheet_name: 工作表名称或索引，默认为第一个

    Returns:
        RevenueRecord 对象列表

    Raises:
        DataLoadError: 文件不存在或格式错误
        DataValidationError: 数据验证失败
    """
    path = Path(filepath)

    if not path.exists():
        raise DataLoadError(f"文件不存在: {filepath}")

    if path.suffix.lower() not in [".xlsx", ".xls"]:
        raise DataLoadError(f"仅支持 Excel 文件: {filepath}")

    try:
        df = pd.read_excel(filepath, sheet_name=sheet_name, engine="openpyxl")
    except Exception as e:
        raise DataLoadError(f"Excel 文件读取失败: {e}")

    # 清理列名（去除空格、换行等）
    df.columns = df.columns.astype(str).str.strip()

    # 如果没有提供映射，则自动检测
    if column_mapping is None:
        column_mapping = build_column_mapping(REVENUE_COLUMN_MAPPING, list(df.columns))

    # 重命名列
    df = remap_dataframe_columns(df, column_mapping)

    # 确保金额列为数值类型
    if "amount" in df.columns:
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

    # 生成记录ID（如果不存在）
    if "record_id" not in df.columns:
        df["record_id"] = [f"R{i:05d}" for i in range(len(df))]

    # 转换为字典列表
    data = df.to_dict(orient="records")

    # 验证并转换
    errors = validate_revenue_data(data)
    if errors:
        raise DataValidationError("数据验证失败:\n" + "\n".join(errors))

    # 转换为 RevenueRecord 对象
    records = []
    for item in data:
        record = RevenueRecord(
            dept_id=str(item["dept_id"]),
            category=str(item["category"]),
            amount=float(item["amount"]),
            record_date=str(item["date"]),
            item_name=str(item.get("item_name", "")),
            quantity=int(item.get("quantity", 1))
        )
        records.append(record)

    return records


def load_revenue_from_csv(
    filepath: str | Path,
    column_mapping: Optional[dict[str, str]] = None,
    encoding: str = "auto"
) -> list[RevenueRecord]:
    """
    从 CSV 文件加载收入数据

    Args:
        filepath: CSV 文件路径
        column_mapping: 可选的列名映射
        encoding: 文件编码，"auto" 表示自动检测

    Returns:
        RevenueRecord 对象列表

    Raises:
        DataLoadError: 文件不存在或格式错误
        DataValidationError: 数据验证失败
    """
    path = Path(filepath)

    if not path.exists():
        raise DataLoadError(f"文件不存在: {filepath}")

    if path.suffix.lower() != ".csv":
        raise DataLoadError(f"仅支持 CSV 文件: {filepath}")

    # 自动检测编码
    if encoding == "auto":
        encodings_to_try = ["utf-8", "gbk", "gb2312", "gb18030"]
    else:
        encodings_to_try = [encoding]

    df = None
    last_error = None
    for enc in encodings_to_try:
        try:
            df = pd.read_csv(filepath, encoding=enc)
            break
        except UnicodeDecodeError:
            last_error = f"编码 {enc} 不支持"
            continue
        except Exception as e:
            last_error = str(e)
            continue

    if df is None:
        raise DataLoadError(f"CSV 文件读取失败: {last_error}")

    # 清理列名
    df.columns = df.columns.astype(str).str.strip()

    # 如果没有提供映射，则自动检测
    if column_mapping is None:
        column_mapping = build_column_mapping(REVENUE_COLUMN_MAPPING, list(df.columns))

    # 重命名列
    df = remap_dataframe_columns(df, column_mapping)

    # 确保金额列为数值类型
    if "amount" in df.columns:
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

    # 生成记录ID
    if "record_id" not in df.columns:
        df["record_id"] = [f"R{i:05d}" for i in range(len(df))]

    # 转换为字典列表
    data = df.to_dict(orient="records")

    # 验证并转换
    errors = validate_revenue_data(data)
    if errors:
        raise DataValidationError("数据验证失败:\n" + "\n".join(errors))

    # 转换为 RevenueRecord 对象
    records = []
    for item in data:
        record = RevenueRecord(
            dept_id=str(item["dept_id"]),
            category=str(item["category"]),
            amount=float(item["amount"]),
            record_date=str(item["date"]),
            item_name=str(item.get("item_name", "")),
            quantity=int(item.get("quantity", 1))
        )
        records.append(record)

    return records


def load_revenue_auto(
    filepath: str | Path,
    column_mapping: Optional[dict[str, str]] = None
) -> list[RevenueRecord]:
    """
    自动检测文件类型并加载收入数据

    Args:
        filepath: 文件路径（Excel 或 CSV）
        column_mapping: 可选的列名映射

    Returns:
        RevenueRecord 对象列表

    Raises:
        DataLoadError: 文件不存在或格式错误
        DataValidationError: 数据验证失败
    """
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix in [".xlsx", ".xls"]:
        return load_revenue_from_excel(filepath, column_mapping)
    elif suffix == ".csv":
        return load_revenue_from_csv(filepath, column_mapping)
    else:
        raise DataLoadError(f"不支持的文件类型: {suffix}，仅支持 .xlsx, .xls, .csv")


def aggregate_by_dept(
    revenue_records: list[RevenueRecord],
    dept_info: Optional[dict[str, dict]] = None
) -> dict[str, DepartmentRevenueSummary]:
    """
    按科室汇总收入

    Args:
        revenue_records: 收入记录列表
        dept_info: 科室信息字典，key 为 dept_id，value 包含 name, beds, staff_count

    Returns:
        以 dept_id 为键的科室收入汇总字典
    """
    dept_summary: dict[str, DepartmentRevenueSummary] = {}
    # 跟踪每个科室的床位数和人员数（用于计算人均指标）
    dept_metrics: dict[str, dict] = {}

    for record in revenue_records:
        if record.dept_id not in dept_summary:
            dept_name = ""
            beds = 0
            staff_count = 0
            if dept_info and record.dept_id in dept_info:
                dept_name = dept_info[record.dept_id].get("name", "")
                beds = dept_info[record.dept_id].get("beds", 0)
                staff_count = dept_info[record.dept_id].get("staff_count", 0)

            dept_summary[record.dept_id] = DepartmentRevenueSummary(
                dept_id=record.dept_id,
                dept_name=dept_name,
                total_revenue=0.0,
                revenue_by_category={},
                revenue_per_bed=0.0,
                revenue_per_staff=0.0,
                top_categories=[]
            )
            dept_metrics[record.dept_id] = {"beds": beds, "staff_count": staff_count}

        summary = dept_summary[record.dept_id]
        summary.total_revenue += record.amount

        # 按分类汇总
        if record.category not in summary.revenue_by_category:
            summary.revenue_by_category[record.category] = 0.0
        summary.revenue_by_category[record.category] += record.amount

    # 计算每床位/每人收入和Top3分类
    for dept_id, summary in dept_summary.items():
        beds = dept_metrics[dept_id].get("beds", 0)
        staff_count = dept_metrics[dept_id].get("staff_count", 0)
        if beds > 0:
            summary.revenue_per_bed = summary.total_revenue / beds
        if staff_count > 0:
            summary.revenue_per_staff = summary.total_revenue / staff_count

        # 排序获取Top3分类
        sorted_categories = sorted(
            summary.revenue_by_category.items(),
            key=lambda x: x[1],
            reverse=True
        )
        summary.top_categories = [
            {"category": cat, "amount": amt}
            for cat, amt in sorted_categories[:3]
        ]

    return dept_summary


def aggregate_by_category(
    revenue_records: list[RevenueRecord]
) -> dict[str, float]:
    """
    按收费项目分类汇总收入

    Args:
        revenue_records: 收入记录列表

    Returns:
        以分类为键的收入汇总字典
    """
    category_summary: dict[str, float] = {}

    for record in revenue_records:
        if record.category not in category_summary:
            category_summary[record.category] = 0.0
        category_summary[record.category] += record.amount

    return category_summary


def get_revenue_by_period(
    revenue_records: list[RevenueRecord]
) -> dict[str, dict[str, float]]:
    """
    按时间段分组统计收入

    Args:
        revenue_records: 收入记录列表

    Returns:
        以时间段为键，以科室为子键的收入字典
    """
    period_summary: dict[str, dict[str, float]] = {}

    for record in revenue_records:
        period = record.record_date[:7]  # 取 YYYY-MM

        if period not in period_summary:
            period_summary[period] = {}

        if record.dept_id not in period_summary[period]:
            period_summary[period][record.dept_id] = 0.0

        period_summary[period][record.dept_id] += record.amount

    return period_summary


def calculate_category_percentage(
    category_summary: dict[str, float]
) -> dict[str, float]:
    """
    计算各分类收入的百分比

    Args:
        category_summary: 按分类汇总的收入字典

    Returns:
        以分类为键，百分比为值的字典
    """
    total = sum(category_summary.values())
    if total == 0:
        return {cat: 0.0 for cat in category_summary}

    return {
        cat: (amount / total) * 100
        for cat, amount in category_summary.items()
    }


# ==================== 成本数据加载和汇总 ====================


def validate_cost_record(record: dict, index: int) -> list[str]:
    """
    验证单条成本记录

    Args:
        record: 成本记录字典
        index: 记录索引

    Returns:
        错误信息列表，空列表表示验证通过
    """
    errors = []
    required_fields = ["record_id", "dept_id", "category", "amount", "date"]
    field_types = {
        "record_id": str,
        "dept_id": str,
        "category": str,
        "amount": (int, float),
        "date": str
    }

    for field in required_fields:
        if field not in record:
            errors.append(f"记录 {index}: 缺少必需字段 '{field}'")
        elif field in field_types:
            expected_types = field_types[field] if isinstance(field_types[field], tuple) else (field_types[field],)
            if not isinstance(record[field], expected_types):
                errors.append(
                    f"记录 {index}: 字段 '{field}' 类型错误，"
                    f"期望 {expected_types[0].__name__}，实际 {type(record[field]).__name__}"
                )

    # 验证金额不为负
    if "amount" in record and isinstance(record["amount"], (int, float)):
        if record["amount"] < 0:
            errors.append(f"记录 {index}: 金额不能为负数")

    # 验证日期格式（YYYY-MM）
    if "date" in record and isinstance(record["date"], str):
        if not _is_valid_date_format(record["date"]):
            errors.append(f"记录 {index}: 日期格式错误，期望 YYYY-MM 或 YYYY-MM-DD，实际 '{record['date']}'")

    return errors


def validate_cost_data(data: list[dict]) -> list[str]:
    """
    验证成本数据集

    Args:
        data: 成本记录列表

    Returns:
        错误信息列表，空列表表示验证通过
    """
    if not isinstance(data, list):
        return ["数据格式错误：期望列表，实际为 " + type(data).__name__]

    if len(data) == 0:
        return ["数据为空"]

    all_errors = []
    for i, record in enumerate(data):
        errors = validate_cost_record(record, i)
        all_errors.extend(errors)

    return all_errors


def load_cost_data(filepath: str | Path) -> list[CostRecord]:
    """
    加载成本JSON数据

    Args:
        filepath: JSON文件路径

    Returns:
        CostRecord 对象列表

    Raises:
        DataLoadError: 文件不存在或格式错误
        DataValidationError: 数据验证失败
    """
    path = Path(filepath)

    if not path.exists():
        raise DataLoadError(f"文件不存在: {filepath}")

    if not path.suffix.lower() == ".json":
        raise DataLoadError(f"仅支持 JSON 格式文件: {filepath}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise DataLoadError(f"JSON 解析错误: {e}")
    except Exception as e:
        raise DataLoadError(f"读取文件失败: {e}")

    # 验证数据
    errors = validate_cost_data(data)
    if errors:
        raise DataValidationError("数据验证失败:\n" + "\n".join(errors))

    # 转换为 CostRecord 对象
    records = []
    for item in data:
        record = CostRecord(
            dept_id=item["dept_id"],
            category=item["category"],
            amount=float(item["amount"]),
            period=item["date"],
            description=item.get("description", "")
        )
        records.append(record)

    return records


def load_cost_to_dataframe(filepath: str | Path) -> pd.DataFrame:
    """
    加载成本数据到 pandas DataFrame

    Args:
        filepath: JSON文件路径

    Returns:
        pandas DataFrame
    """
    records = load_cost_data(filepath)
    data = [
        {
            "dept_id": r.dept_id,
            "category": r.category,
            "amount": r.amount,
            "date": r.period,
            "description": r.description
        }
        for r in records
    ]
    return pd.DataFrame(data)


# ==================== Excel/CSV 成本数据导入 ====================


def load_cost_from_excel(
    filepath: str | Path,
    column_mapping: Optional[dict[str, str]] = None,
    sheet_name: Optional[str] = 0
) -> list[CostRecord]:
    """
    从 Excel 文件加载成本数据

    Args:
        filepath: Excel 文件路径
        column_mapping: 可选的列名映射
        sheet_name: 工作表名称或索引，默认为第一个

    Returns:
        CostRecord 对象列表

    Raises:
        DataLoadError: 文件不存在或格式错误
        DataValidationError: 数据验证失败
    """
    path = Path(filepath)

    if not path.exists():
        raise DataLoadError(f"文件不存在: {filepath}")

    if path.suffix.lower() not in [".xlsx", ".xls"]:
        raise DataLoadError(f"仅支持 Excel 文件: {filepath}")

    try:
        df = pd.read_excel(filepath, sheet_name=sheet_name, engine="openpyxl")
    except Exception as e:
        raise DataLoadError(f"Excel 文件读取失败: {e}")

    # 清理列名
    df.columns = df.columns.astype(str).str.strip()

    # 如果没有提供映射，则自动检测
    if column_mapping is None:
        column_mapping = build_column_mapping(COST_COLUMN_MAPPING, list(df.columns))

    # 重命名列
    df = remap_dataframe_columns(df, column_mapping)

    # 确保金额列为数值类型
    if "amount" in df.columns:
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

    # 生成记录ID
    if "record_id" not in df.columns:
        df["record_id"] = [f"C{i:05d}" for i in range(len(df))]

    # 转换为字典列表
    data = df.to_dict(orient="records")

    # 验证并转换
    errors = validate_cost_data(data)
    if errors:
        raise DataValidationError("数据验证失败:\n" + "\n".join(errors))

    # 转换为 CostRecord 对象
    records = []
    for item in data:
        record = CostRecord(
            dept_id=str(item["dept_id"]),
            category=str(item["category"]),
            amount=float(item["amount"]),
            period=str(item.get("date", "")),
            description=str(item.get("description", ""))
        )
        records.append(record)

    return records


def load_cost_from_csv(
    filepath: str | Path,
    column_mapping: Optional[dict[str, str]] = None,
    encoding: str = "auto"
) -> list[CostRecord]:
    """
    从 CSV 文件加载成本数据

    Args:
        filepath: CSV 文件路径
        column_mapping: 可选的列名映射
        encoding: 文件编码，"auto" 表示自动检测

    Returns:
        CostRecord 对象列表

    Raises:
        DataLoadError: 文件不存在或格式错误
        DataValidationError: 数据验证失败
    """
    path = Path(filepath)

    if not path.exists():
        raise DataLoadError(f"文件不存在: {filepath}")

    if path.suffix.lower() != ".csv":
        raise DataLoadError(f"仅支持 CSV 文件: {filepath}")

    # 自动检测编码
    if encoding == "auto":
        encodings_to_try = ["utf-8", "gbk", "gb2312", "gb18030"]
    else:
        encodings_to_try = [encoding]

    df = None
    last_error = None
    for enc in encodings_to_try:
        try:
            df = pd.read_csv(filepath, encoding=enc)
            break
        except UnicodeDecodeError:
            last_error = f"编码 {enc} 不支持"
            continue
        except Exception as e:
            last_error = str(e)
            continue

    if df is None:
        raise DataLoadError(f"CSV 文件读取失败: {last_error}")

    # 清理列名
    df.columns = df.columns.astype(str).str.strip()

    # 如果没有提供映射，则自动检测
    if column_mapping is None:
        column_mapping = build_column_mapping(COST_COLUMN_MAPPING, list(df.columns))

    # 重命名列
    df = remap_dataframe_columns(df, column_mapping)

    # 确保金额列为数值类型
    if "amount" in df.columns:
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

    # 生成记录ID
    if "record_id" not in df.columns:
        df["record_id"] = [f"C{i:05d}" for i in range(len(df))]

    # 转换为字典列表
    data = df.to_dict(orient="records")

    # 验证并转换
    errors = validate_cost_data(data)
    if errors:
        raise DataValidationError("数据验证失败:\n" + "\n".join(errors))

    # 转换为 CostRecord 对象
    records = []
    for item in data:
        record = CostRecord(
            dept_id=str(item["dept_id"]),
            category=str(item["category"]),
            amount=float(item["amount"]),
            period=str(item.get("date", "")),
            description=str(item.get("description", ""))
        )
        records.append(record)

    return records


def load_cost_auto(
    filepath: str | Path,
    column_mapping: Optional[dict[str, str]] = None
) -> list[CostRecord]:
    """
    自动检测文件类型并加载成本数据

    Args:
        filepath: 文件路径（Excel 或 CSV）
        column_mapping: 可选的列名映射

    Returns:
        CostRecord 对象列表

    Raises:
        DataLoadError: 文件不存在或格式错误
        DataValidationError: 数据验证失败
    """
    path = Path(filepath)
    suffix = path.suffix.lower()

    if suffix in [".xlsx", ".xls"]:
        return load_cost_from_excel(filepath, column_mapping)
    elif suffix == ".csv":
        return load_cost_from_csv(filepath, column_mapping)
    else:
        raise DataLoadError(f"不支持的文件类型: {suffix}，仅支持 .xlsx, .xls, .csv")


def aggregate_cost_by_dept(
    cost_records: list[CostRecord],
    dept_info: Optional[dict[str, dict]] = None
) -> dict[str, DepartmentCostSummary]:
    """
    按科室汇总成本

    Args:
        cost_records: 成本记录列表
        dept_info: 科室信息字典，key 为 dept_id，value 包含 name, beds, staff_count

    Returns:
        以 dept_id 为键的科室成本汇总字典
    """
    dept_summary: dict[str, DepartmentCostSummary] = {}
    dept_metrics: dict[str, dict] = {}

    for record in cost_records:
        if record.dept_id not in dept_summary:
            dept_name = ""
            beds = 0
            staff_count = 0
            if dept_info and record.dept_id in dept_info:
                dept_name = dept_info[record.dept_id].get("name", "")
                beds = dept_info[record.dept_id].get("beds", 0)
                staff_count = dept_info[record.dept_id].get("staff_count", 0)

            dept_summary[record.dept_id] = DepartmentCostSummary(
                dept_id=record.dept_id,
                dept_name=dept_name,
                total_cost=0.0,
                cost_by_category={},
                cost_per_bed=0.0,
                cost_per_staff=0.0,
                management_allocation=0.0
            )
            dept_metrics[record.dept_id] = {"beds": beds, "staff_count": staff_count}

        summary = dept_summary[record.dept_id]
        summary.total_cost += record.amount

        # 按分类汇总
        if record.category not in summary.cost_by_category:
            summary.cost_by_category[record.category] = 0.0
        summary.cost_by_category[record.category] += record.amount

    # 计算每床位/每人成本
    for dept_id, summary in dept_summary.items():
        beds = dept_metrics[dept_id].get("beds", 0)
        staff_count = dept_metrics[dept_id].get("staff_count", 0)
        if beds > 0:
            summary.cost_per_bed = summary.total_cost / beds
        if staff_count > 0:
            summary.cost_per_staff = summary.total_cost / staff_count

    return dept_summary


def aggregate_cost_by_category(
    cost_records: list[CostRecord]
) -> dict[str, float]:
    """
    按成本分类汇总

    Args:
        cost_records: 成本记录列表

    Returns:
        以分类为键的成本汇总字典
    """
    category_summary: dict[str, float] = {}

    for record in cost_records:
        if record.category not in category_summary:
            category_summary[record.category] = 0.0
        category_summary[record.category] += record.amount

    return category_summary


def get_cost_by_period(
    cost_records: list[CostRecord]
) -> dict[str, dict[str, float]]:
    """
    按时间段分组统计成本

    Args:
        cost_records: 成本记录列表

    Returns:
        以时间段为键，以科室为子键的成本字典
    """
    period_summary: dict[str, dict[str, float]] = {}

    for record in cost_records:
        period = record.period[:7]  # 取 YYYY-MM

        if period not in period_summary:
            period_summary[period] = {}

        if record.dept_id not in period_summary[period]:
            period_summary[period][record.dept_id] = 0.0

        period_summary[period][record.dept_id] += record.amount

    return period_summary


def calculate_cost_percentage(
    category_summary: dict[str, float]
) -> dict[str, float]:
    """
    计算各分类成本的百分比

    Args:
        category_summary: 按分类汇总的成本字典

    Returns:
        以分类为键，百分比为值的字典
    """
    total = sum(category_summary.values())
    if total == 0:
        return {cat: 0.0 for cat in category_summary}

    return {
        cat: (amount / total) * 100
        for cat, amount in category_summary.items()
    }


def allocate_management_costs(
    dept_cost_summary: dict[str, DepartmentCostSummary],
    dept_revenue_summary: dict[str, DepartmentRevenueSummary]
) -> dict[str, DepartmentCostSummary]:
    """
    按收入比例分摊管理费用

    管理费用（管理分摊）按各科室收入占全院总收入的比例分摊。

    Args:
        dept_cost_summary: 科室成本汇总字典
        dept_revenue_summary: 科室收入汇总字典

    Returns:
        分摊后的科室成本汇总字典
    """
    # 计算全院总收入
    total_hospital_revenue = sum(s.total_revenue for s in dept_revenue_summary.values())

    if total_hospital_revenue == 0:
        # 无法分摊，返回原始成本
        return dept_cost_summary

    # 获取管理费用总额（从各科室成本中汇总）
    # 管理费用已经存在于 dept_cost_summary 中，这里重新计算分摊比例
    # 每个科室的管理分摊 = 科室收入占比 × 全院管理费用总额

    # 先计算各科室的直接成本（不含管理分摊）
    dept_direct_cost: dict[str, float] = {}
    total_management_cost = 0.0

    for dept_id, summary in dept_cost_summary.items():
        # 直接成本 = 总成本 - 管理分摊（如果有的话）
        management = summary.cost_by_category.get("管理分摊", 0.0)
        dept_direct_cost[dept_id] = summary.total_cost - management
        total_management_cost += management

    # 按收入比例重新分摊管理费用
    for dept_id, revenue_summary in dept_revenue_summary.items():
        if dept_id in dept_cost_summary:
            # 科室收入占比
            revenue_ratio = revenue_summary.total_revenue / total_hospital_revenue

            # 计算应分摊的管理费用
            allocated_management = total_management_cost * revenue_ratio

            # 更新成本汇总
            summary = dept_cost_summary[dept_id]
            # 保持原有管理分摊加上新分摊的
            summary.management_allocation = allocated_management

            # 重新计算总成本（直接成本 + 分摊的管理费用）
            summary.total_cost = dept_direct_cost[dept_id] + allocated_management

            # 更新成本分类中的管理分摊
            summary.cost_by_category["管理分摊"] = allocated_management

    return dept_cost_summary


def load_department_info(filepath: str | Path) -> dict[str, dict]:
    """
    加载科室信息JSON数据

    Args:
        filepath: JSON文件路径

    Returns:
        以 dept_id 为键的科室信息字典

    Raises:
        DataLoadError: 文件不存在或格式错误
    """
    path = Path(filepath)

    if not path.exists():
        raise DataLoadError(f"文件不存在: {filepath}")

    if not path.suffix.lower() == ".json":
        raise DataLoadError(f"仅支持 JSON 格式文件: {filepath}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise DataLoadError(f"JSON 解析错误: {e}")
    except Exception as e:
        raise DataLoadError(f"读取文件失败: {e}")

    if not isinstance(data, list):
        raise DataLoadError("数据格式错误：期望列表，实际为 " + type(data).__name__)

    dept_info: dict[str, dict] = {}
    for item in data:
        if "dept_id" not in item:
            continue
        dept_id = item["dept_id"]
        dept_info[dept_id] = {
            "name": item.get("name", ""),
            "beds": item.get("beds", 0),
            "staff_count": item.get("staff_count", 0),
            "category": item.get("category", ""),
        }

    return dept_info


def load_departments(filepath: str | Path) -> list[Department]:
    """
    加载科室信息为 Department 对象列表

    Args:
        filepath: JSON文件路径

    Returns:
        Department 对象列表
    """
    dept_info = load_department_info(filepath)
    departments: list[Department] = []

    for dept_id, info in dept_info.items():
        dept = Department(
            dept_id=dept_id,
            name=info["name"],
            beds=info["beds"],
            staff_count=info["staff_count"],
            dept_type=info.get("category", ""),
        )
        departments.append(dept)

    return departments