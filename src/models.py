"""
科室净贡献度排行系统 - 数据模型定义

定义科室、收入、成本、净贡献度等核心数据结构。
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class RevenueCategory(str, Enum):
    """收入分类枚举"""
    DRUG = "药品"           # 药品收入
    EXAMINATION = "检查"    # 检查收入
    TREATMENT = "诊疗"       # 诊疗收入
    SURGERY = "手术"        # 手术收入
    BED = "床位"            # 床位收入
    NURSING = "护理"        # 护理收入
    LAB = "检验"            # 检验收入
    IMAGING = "影像"        # 影像收入
    OTHER = "其他"          # 其他收入


class CostCategory(str, Enum):
    """成本分类枚举"""
    PERSONNEL = "人力"           # 人力成本
    CONSUMABLE = "耗材"          # 耗材成本
    EQUIPMENT = "设备折旧"       # 设备折旧
    MANAGEMENT = "管理分摊"      # 管理费用分摊
    ENERGY = "能源"              # 水电能耗
    MAINTENANCE = "维护"         # 设备维护
    OTHER = "其他"               # 其他成本


@dataclass
class Department:
    """科室基础信息"""
    dept_id: str                           # 科室ID
    name: str                              # 科室名称
    beds: int = 0                          # 床位数
    staff_count: int = 0                   # 员工人数
    dept_type: str = ""                    # 科室类型（临床/医技/行政）
    parent_dept: Optional[str] = None     # 上级科室


@dataclass
class RevenueRecord:
    """收入记录结构"""
    dept_id: str                           # 科室ID
    category: str                          # 收费项目分类
    amount: float                          # 金额（元）
    record_date: str                       # 记录日期（YYYY-MM-DD）
    item_name: str = ""                    # 具体收费项目名称
    quantity: int = 1                      # 数量


@dataclass
class CostRecord:
    """成本记录结构"""
    dept_id: str                           # 科室ID
    category: str                          # 成本分类
    amount: float                          # 金额（元）
    period: str = ""                       # 周期（月份：YYYY-MM）
    description: str = ""                  # 成本描述


@dataclass
class DepartmentRevenueSummary:
    """科室收入汇总"""
    dept_id: str                           # 科室ID
    dept_name: str = ""                    # 科室名称
    total_revenue: float = 0.0             # 总收入
    revenue_by_category: dict = field(default_factory=dict)  # 各分类收入
    revenue_per_bed: float = 0.0           # 每床位收入
    revenue_per_staff: float = 0.0         # 每人收入
    top_categories: list = field(default_factory=list)      # 收入前3分类


@dataclass
class DepartmentCostSummary:
    """科室成本汇总"""
    dept_id: str                           # 科室ID
    dept_name: str = ""                    # 科室名称
    total_cost: float = 0.0                # 总成本
    cost_by_category: dict = field(default_factory=dict)     # 各分类成本
    cost_per_bed: float = 0.0              # 每床位成本
    cost_per_staff: float = 0.0            # 每人成本
    management_allocation: float = 0.0     # 管理费用分摊


@dataclass
class NetContributionResult:
    """净贡献度结果结构"""
    dept_id: str                           # 科室ID
    dept_name: str = ""                    # 科室名称
    beds: int = 0                          # 床位数
    staff_count: int = 0                   # 员工人数

    # 收入数据
    total_revenue: float = 0.0             # 总收入
    revenue_drug: float = 0.0             # 药品收入
    revenue_examination: float = 0.0      # 检查收入
    revenue_treatment: float = 0.0        # 诊疗收入
    revenue_surgery: float = 0.0          # 手术收入
    revenue_other: float = 0.0             # 其他收入

    # 成本数据
    total_cost: float = 0.0                # 总成本（含分摊）
    direct_cost: float = 0.0               # 直接成本（不含分摊）
    cost_personnel: float = 0.0           # 人力成本
    cost_consumable: float = 0.0          # 耗材成本
    cost_equipment: float = 0.0            # 设备折旧
    cost_management: float = 0.0           # 管理分摊
    cost_other: float = 0.0                # 其他成本

    # 净贡献度指标
    gross_contribution: float = 0.0        # 毛贡献度（收入-直接成本）
    net_contribution: float = 0.0          # 净贡献度（收入-总成本）
    gross_margin: float = 0.0              # 毛利率
    net_margin: float = 0.0                # 净利率

    # 标准化指标
    net_contribution_per_bed: float = 0.0  # 每床位净贡献度
    net_contribution_per_staff: float = 0.0  # 每人净贡献度

    # 排行
    rank: int = 0                          # 净贡献度排行（1为最高）
    rank_by_per_bed: int = 0               # 每床位净贡献度排行
    rank_by_per_staff: int = 0             # 每人净贡献度排行

    # 趋势（多期数据时）
    net_contribution_trend: str = ""        # 趋势：上升/下降/持平
    trend_change_pct: float = 0.0          # 趋势变化百分比


@dataclass
class AnalysisReport:
    """分析报告结构"""
    generated_at: str = ""                  # 生成时间
    data_period: str = ""                   # 数据区间
    total_departments: int = 0             # 科室总数
    total_revenue: float = 0.0              # 全院总收入
    total_cost: float = 0.0                 # 全院总成本
    total_net_contribution: float = 0.0    # 全院净贡献度
    overall_margin: float = 0.0            # 全院净利率

    dept_results: list = field(default_factory=list)  # 各科室结果
    top_performer: str = ""                 # 最佳科室
    bottom_performer: str = ""              # 需关注科室
    report_text: str = ""                   # LLM生成的叙述报告
