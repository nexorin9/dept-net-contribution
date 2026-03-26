"""
科室净贡献度排行系统 - LLM报告生成模块

实现用LLM生成科室经营叙述报告，支持流式输出和mock模式。
"""

import os
from dataclasses import dataclass, field
from typing import Optional, Callable, Any
from dotenv import load_dotenv

# 尝试加载 .env 文件
load_dotenv()


@dataclass
class LLMConfig:
    """LLM配置"""
    api_key: str = ""
    api_base: str = "https://api.openai.com/v1"
    model: str = "gpt-3.5-turbo"
    temperature: float = 0.7
    max_tokens: int = 2000
    mock_mode: bool = False

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """从环境变量加载配置"""
        api_key = os.getenv("OPENAI_API_KEY", "")
        mock_mode_str = os.getenv("MOCK_MODE", "").lower()
        mock_mode = mock_mode_str == "true" or mock_mode_str == "1"

        return cls(
            api_key=api_key,
            api_base=os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1"),
            model=os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
            temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("OPENAI_MAX_TOKENS", "2000")),
            mock_mode=mock_mode or not api_key,  # 无API KEY时自动启用mock
        )


@dataclass
class DepartmentReportData:
    """科室报告数据"""
    dept_id: str
    dept_name: str
    beds: int = 0
    staff_count: int = 0

    # 收入数据
    total_revenue: float = 0.0
    revenue_by_category: dict = field(default_factory=dict)

    # 成本数据
    total_cost: float = 0.0
    cost_by_category: dict = field(default_factory=dict)

    # 净贡献度
    net_contribution: float = 0.0
    gross_contribution: float = 0.0
    net_margin: float = 0.0
    gross_margin: float = 0.0

    # 排行
    rank: int = 0
    rank_by_per_bed: int = 0
    rank_by_per_staff: int = 0

    # 趋势
    trend: str = ""
    trend_change_pct: float = 0.0

    # 标杆对比数据（可选）
    benchmark_name: str = ""
    benchmark_comparison: Optional[dict] = None  # 标杆对比结果


@dataclass
class BenchmarkData:
    """标杆对比数据"""
    benchmark_name: str = ""
    overall_score: float = 0.0
    net_margin_status: str = ""  # above/below/at
    net_margin_diff: float = 0.0
    gross_margin_status: str = ""
    gross_margin_diff: float = 0.0
    net_per_bed_status: str = ""
    net_per_bed_diff: float = 0.0
    net_per_staff_status: str = ""
    net_per_staff_diff: float = 0.0
    cost_ratio_status: str = ""
    cost_ratio_diff: float = 0.0
    strengths: list = field(default_factory=list)
    weaknesses: list = field(default_factory=list)


def build_structured_prompt(dept_data: DepartmentReportData) -> str:
    """
    构建结构化prompt，用于LLM生成科室经营报告

    Args:
        dept_data: 科室报告数据

    Returns:
        结构化的prompt字符串
    """
    # 收入结构文本
    revenue_items = []
    for cat, amount in sorted(dept_data.revenue_by_category.items(), key=lambda x: x[1], reverse=True):
        pct = (amount / dept_data.total_revenue * 100) if dept_data.total_revenue > 0 else 0
        revenue_items.append(f"    - {cat}: {amount:,.2f}元 ({pct:.1f}%)")

    # 成本结构文本
    cost_items = []
    for cat, amount in sorted(dept_data.cost_by_category.items(), key=lambda x: x[1], reverse=True):
        pct = (amount / dept_data.total_cost * 100) if dept_data.total_cost > 0 else 0
        cost_items.append(f"    - {cat}: {amount:,.2f}元 ({pct:.1f}%)")

    # 格式化趋势变化
    trend_desc = "持平"
    if dept_data.trend_change_pct > 5:
        trend_desc = "上升"
    elif dept_data.trend_change_pct < -5:
        trend_desc = "下降"

    # 判断科室经营状态
    if dept_data.net_contribution > 0:
        status = "盈利科室"
        status_detail = "净贡献度为正，对医院整体经营有正向贡献"
    elif dept_data.net_contribution == 0:
        status = "盈亏平衡科室"
        status_detail = "净贡献度为零，需关注成本控制"
    else:
        status = "亏损科室"
        status_detail = "净贡献度为负，需重点关注降本增效"

    # 标杆对比信息
    benchmark_section = ""
    if dept_data.benchmark_name and dept_data.benchmark_comparison:
        bm = dept_data.benchmark_comparison
        score_desc = "优秀" if bm.get("overall_score", 0) >= 90 else \
                     "良好" if bm.get("overall_score", 0) >= 75 else \
                     "一般" if bm.get("overall_score", 0) >= 60 else "需改进"

        benchmark_items = []
        if bm.get("strengths"):
            benchmark_items.append("主要优势：" + "、".join(bm["strengths"][:3]))
        if bm.get("weaknesses"):
            benchmark_items.append("主要不足：" + "、".join(bm["weaknesses"][:3]))

        benchmark_section = f"""
## 标杆对比分析
- 对比标杆：{dept_data.benchmark_name}
- 综合评分：{bm.get("overall_score", 0):.1f}分（{score_desc}）
{chr(10).join(f"- {item}" for item in benchmark_items) if benchmark_items else ""}
"""

    prompt = f"""你是一位医院经营分析专家，请为以下科室生成一份专业的经营分析报告。

## 科室基本信息
- 科室名称：{dept_data.dept_name}
- 床位数：{dept_data.beds}张
- 员工人数：{dept_data.staff_count}人
- 当前净贡献度排行：第{dept_data.rank}名
- 每床位净贡献度排行：第{dept_data.rank_by_per_bed}名
- 每人净贡献度排行：第{dept_data.rank_by_per_staff}名

## 收入数据
- 总收入：{dept_data.total_revenue:,.2f}元
{chr(10).join(revenue_items) if revenue_items else "    （无收入数据）"}

## 成本数据
- 总成本：{dept_data.total_cost:,.2f}元
{chr(10).join(cost_items) if cost_items else "    （无成本数据）"}

## 净贡献度分析
- 毛贡献度：{dept_data.gross_contribution:,.2f}元（毛利率：{dept_data.gross_margin:.1f}%）
- 净贡献度：{dept_data.net_contribution:,.2f}元（净利率：{dept_data.net_margin:.1f}%）
- 每床位净贡献度：{dept_data.net_contribution / dept_data.beds if dept_data.beds > 0 else 0:,.2f}元
- 每人净贡献度：{dept_data.net_contribution / dept_data.staff_count if dept_data.staff_count > 0 else 0:,.2f}元

## 趋势分析
- 本期趋势：{trend_desc}
- 环比变化：{dept_data.trend_change_pct:+.1f}%
{benchmark_section}
## 经营状态
- 状态：{status}
- 说明：{status_detail}

请生成一份约200-400字的专业经营分析报告，包含：
1. 科室整体经营评价
2. 收入结构特点分析
3. 成本结构问题识别
4. 净贡献度解读
5. 改进建议（针对问题）

报告语言要求：
- 使用专业但易懂的中文
- 避免使用"法庭/审判/控方/辩方"等不符合医院实务的隐喻
- 重点关注数据呈现和客观分析
- 建议应具体、可操作

报告格式：
## {dept_data.dept_name} 经营分析报告

[正文...]
"""
    return prompt


def generate_mock_response(dept_data: DepartmentReportData) -> str:
    """
    生成mock响应（用于无API KEY或测试模式）

    Args:
        dept_data: 科室报告数据

    Returns:
        模拟的LLM响应文本
    """
    # 判断科室经营状态
    if dept_data.net_contribution > 0:
        status = "盈利科室"
        overall = "整体经营状况良好，净贡献度为正"
    elif dept_data.net_contribution == 0:
        status = "盈亏平衡科室"
        overall = "整体经营状况持平，需关注成本控制"
    else:
        status = "亏损科室"
        overall = "整体经营状况需改善，净贡献度为负"

    # 获取收入最高的分类
    top_revenue_cat = ""
    if dept_data.revenue_by_category:
        top_revenue_cat = max(dept_data.revenue_by_category.items(), key=lambda x: x[1])[0]

    # 获取成本最高的分类
    top_cost_cat = ""
    if dept_data.cost_by_category:
        top_cost_cat = max(dept_data.cost_by_category.items(), key=lambda x: x[1])[0]

    revenue_structure_desc = '较为均衡' if len(dept_data.revenue_by_category) > 3 else '相对集中'
    revenue_ability_desc = '较强的创收能力' if dept_data.total_revenue > 0 else '收入增长潜力'

    return f"""## {dept_data.dept_name} 经营分析报告

### 一、科室整体经营评价

{dept_data.dept_name}为{status}，{overall}。本期总收入{dept_data.total_revenue:,.2f}元，总成本{dept_data.total_cost:,.2f}元，实现净贡献度{dept_data.net_contribution:,.2f}元，净利率{dept_data.net_margin:.1f}%。在全部科室中，净贡献度排名第{dept_data.rank}位。

### 二、收入结构特点分析

本期收入中，{top_revenue_cat if top_revenue_cat else '各类收入'}占比最高。科室收入结构{revenue_structure_desc}，体现了{revenue_ability_desc}。

### 三、成本结构问题识别

成本方面，{top_cost_cat if top_cost_cat else '各项成本'}占比最高。建议关注成本控制，优化资源配置，降低不必要支出。

### 四、净贡献度解读

科室毛贡献度{dept_data.gross_contribution:,.2f}元（毛利率{dept_data.gross_margin:.1f}%），净贡献度{dept_data.net_contribution:,.2f}元（净利率{dept_data.net_margin:.1f}%。科室成本控制{'良好，具有可持续性' if dept_data.net_margin > 10 else '需要进一步控制，提升效益'}。

### 五、改进建议

1. 加强{top_revenue_cat if top_revenue_cat else '主营业务'}的增收能力
2. 重点关注{top_cost_cat if top_cost_cat else '成本'}的控制和优化
3. 持续监控净贡献度变化，及时调整经营策略
4. 提高床位利用率和人均效益

（注：此为模拟报告，仅供测试使用。配置真实的OPENAI_API_KEY后可生成真实AI报告）

---
报告生成时间：2026-03-27
"""
    return ""


def call_llm(
    prompt: str,
    config: LLMConfig,
    stream_callback: Optional[Callable[[str], None]] = None,
    dept_data: Optional[DepartmentReportData] = None
) -> str:
    """
    调用LLM API生成报告

    Args:
        prompt: 结构化prompt
        config: LLM配置
        stream_callback: 流式输出回调函数
        dept_data: 科室报告数据（用于mock模式）

    Returns:
        LLM生成的报告文本
    """
    if config.mock_mode:
        # Mock模式返回模拟响应
        if dept_data is None:
            dept_data = DepartmentReportData(
                dept_id="mock",
                dept_name="模拟科室"
            )
        return generate_mock_response(dept_data)

    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=config.api_key,
            base_url=config.api_base if config.api_base != "https://api.openai.com/v1" else None,
        )

        if stream_callback:
            # 流式输出
            full_response = ""
            stream = client.chat.completions.create(
                model=config.model,
                messages=[
                    {"role": "system", "content": "你是一位专业的医院经营分析专家，擅长数据分析和经营管理建议。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                stream=True,
            )

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_response += content
                    stream_callback(content)

            return full_response
        else:
            # 非流式输出
            response = client.chat.completions.create(
                model=config.model,
                messages=[
                    {"role": "system", "content": "你是一位专业的医院经营分析专家，擅长数据分析和经营管理建议。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=config.temperature,
                max_tokens=config.max_tokens,
            )

            return response.choices[0].message.content or ""

    except ImportError:
        raise ImportError("请安装 openai 包：pip install openai")
    except Exception as e:
        raise RuntimeError(f"LLM调用失败：{str(e)}")


def generate_dept_report(
    dept_name: str,
    revenue_data: dict,
    cost_data: dict,
    net_contribution: dict,
    config: Optional[LLMConfig] = None,
    stream_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    生成科室经营报告

    Args:
        dept_name: 科室名称
        revenue_data: 收入数据字典，包含 total_revenue, revenue_by_category 等
        cost_data: 成本数据字典，包含 total_cost, cost_by_category 等
        net_contribution: 净贡献度数据字典，包含 net_contribution, gross_contribution 等
        config: LLM配置（可选，默认从环境变量加载）
        stream_callback: 流式输出回调函数

    Returns:
        生成的科室经营报告文本
    """
    if config is None:
        config = LLMConfig.from_env()

    # 构建科室报告数据
    dept_data = DepartmentReportData(
        dept_id=net_contribution.get("dept_id", ""),
        dept_name=dept_name,
        beds=net_contribution.get("beds", 0),
        staff_count=net_contribution.get("staff_count", 0),
        total_revenue=revenue_data.get("total_revenue", 0.0),
        revenue_by_category=revenue_data.get("revenue_by_category", {}),
        total_cost=cost_data.get("total_cost", 0.0),
        cost_by_category=cost_data.get("cost_by_category", {}),
        net_contribution=net_contribution.get("net_contribution", 0.0),
        gross_contribution=net_contribution.get("gross_contribution", 0.0),
        net_margin=net_contribution.get("net_margin", 0.0),
        gross_margin=net_contribution.get("gross_margin", 0.0),
        rank=net_contribution.get("rank", 0),
        rank_by_per_bed=net_contribution.get("rank_by_per_bed", 0),
        rank_by_per_staff=net_contribution.get("rank_by_per_staff", 0),
        trend=net_contribution.get("trend", ""),
        trend_change_pct=net_contribution.get("trend_change_pct", 0.0),
    )

    # 构建prompt
    prompt = build_structured_prompt(dept_data)

    # 调用LLM生成报告
    return call_llm(prompt, config, stream_callback, dept_data)


def generate_dept_report_from_result(
    dept_result: Any,
    config: Optional[LLMConfig] = None,
    stream_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    从NetContributionResult对象生成科室经营报告

    Args:
        dept_result: NetContributionResult对象
        config: LLM配置（可选，默认从环境变量加载）
        stream_callback: 流式输出回调函数

    Returns:
        生成的科室经营报告文本
    """
    # 从结果对象提取数据
    revenue_data = {
        "total_revenue": dept_result.total_revenue,
        "revenue_by_category": {
            "药品收入": dept_result.revenue_drug,
            "检查收入": dept_result.revenue_examination,
            "诊疗收入": dept_result.revenue_treatment,
            "手术收入": dept_result.revenue_surgery,
            "其他收入": dept_result.revenue_other,
        },
    }

    cost_data = {
        "total_cost": dept_result.total_cost,
        "cost_by_category": {
            "人力成本": dept_result.cost_personnel,
            "药品耗材": dept_result.cost_consumable,
            "设备折旧": dept_result.cost_equipment,
            "管理分摊": dept_result.cost_management,
            "其他成本": dept_result.cost_other,
        },
    }

    net_contribution = {
        "dept_id": dept_result.dept_id,
        "net_contribution": dept_result.net_contribution,
        "gross_contribution": dept_result.gross_contribution,
        "net_margin": dept_result.net_margin,
        "gross_margin": dept_result.gross_margin,
        "beds": dept_result.beds,
        "staff_count": dept_result.staff_count,
        "rank": dept_result.rank,
        "rank_by_per_bed": dept_result.rank_by_per_bed,
        "rank_by_per_staff": dept_result.rank_by_per_staff,
        "trend": dept_result.net_contribution_trend,
        "trend_change_pct": dept_result.trend_change_pct,
    }

    return generate_dept_report(
        dept_name=dept_result.dept_name,
        revenue_data=revenue_data,
        cost_data=cost_data,
        net_contribution=net_contribution,
        config=config,
        stream_callback=stream_callback,
    )


def generate_dept_report_with_benchmark(
    dept_result: Any,
    benchmark_comparison: Any,
    config: Optional[LLMConfig] = None,
    stream_callback: Optional[Callable[[str], None]] = None,
) -> str:
    """
    从NetContributionResult对象和BenchmarkComparison对象生成带标杆对比的科室经营报告

    Args:
        dept_result: NetContributionResult对象
        benchmark_comparison: BenchmarkComparison对象
        config: LLM配置（可选，默认从环境变量加载）
        stream_callback: 流式输出回调函数

    Returns:
        生成的科室经营报告文本
    """
    # 从结果对象提取数据
    revenue_data = {
        "total_revenue": dept_result.total_revenue,
        "revenue_by_category": {
            "药品收入": dept_result.revenue_drug,
            "检查收入": dept_result.revenue_examination,
            "诊疗收入": dept_result.revenue_treatment,
            "手术收入": dept_result.revenue_surgery,
            "其他收入": dept_result.revenue_other,
        },
    }

    cost_data = {
        "total_cost": dept_result.total_cost,
        "cost_by_category": {
            "人力成本": dept_result.cost_personnel,
            "药品耗材": dept_result.cost_consumable,
            "设备折旧": dept_result.cost_equipment,
            "管理分摊": dept_result.cost_management,
            "其他成本": dept_result.cost_other,
        },
    }

    net_contribution = {
        "dept_id": dept_result.dept_id,
        "net_contribution": dept_result.net_contribution,
        "gross_contribution": dept_result.gross_contribution,
        "net_margin": dept_result.net_margin,
        "gross_margin": dept_result.gross_margin,
        "beds": dept_result.beds,
        "staff_count": dept_result.staff_count,
        "rank": dept_result.rank,
        "rank_by_per_bed": dept_result.rank_by_per_bed,
        "rank_by_per_staff": dept_result.rank_by_per_staff,
        "trend": dept_result.net_contribution_trend,
        "trend_change_pct": dept_result.trend_change_pct,
    }

    if config is None:
        config = LLMConfig.from_env()

    # 构建科室报告数据
    dept_data = DepartmentReportData(
        dept_id=net_contribution.get("dept_id", ""),
        dept_name=dept_result.dept_name,
        beds=net_contribution.get("beds", 0),
        staff_count=net_contribution.get("staff_count", 0),
        total_revenue=revenue_data.get("total_revenue", 0.0),
        revenue_by_category=revenue_data.get("revenue_by_category", {}),
        total_cost=cost_data.get("total_cost", 0.0),
        cost_by_category=cost_data.get("cost_by_category", {}),
        net_contribution=net_contribution.get("net_contribution", 0.0),
        gross_contribution=net_contribution.get("gross_contribution", 0.0),
        net_margin=net_contribution.get("net_margin", 0.0),
        gross_margin=net_contribution.get("gross_margin", 0.0),
        rank=net_contribution.get("rank", 0),
        rank_by_per_bed=net_contribution.get("rank_by_per_bed", 0),
        rank_by_per_staff=net_contribution.get("rank_by_per_staff", 0),
        trend=net_contribution.get("trend", ""),
        trend_change_pct=net_contribution.get("trend_change_pct", 0.0),
        benchmark_name=benchmark_comparison.benchmark_name,
        benchmark_comparison={
            "overall_score": benchmark_comparison.overall_score,
            "strengths": benchmark_comparison.strengths,
            "weaknesses": benchmark_comparison.weaknesses,
        },
    )

    # 构建prompt
    prompt = build_structured_prompt(dept_data)

    # 调用LLM生成报告
    return call_llm(prompt, config, stream_callback, dept_data)


def format_llm_config_help() -> str:
    """
    格式化LLM配置帮助信息

    Returns:
        帮助文本
    """
    return """
## LLM报告生成配置说明

### 环境变量配置

在 .env 文件中设置以下环境变量：

```bash
# OpenAI API配置（必需）
OPENAI_API_KEY=your_api_key_here

# API地址（可选，默认使用官方API）
OPENAI_API_BASE=https://api.openai.com/v1

# 模型名称（可选，默认gpt-3.5-turbo）
OPENAI_MODEL=gpt-3.5-turbo

# 温度参数（可选，0-1，越高越有创意，默认0.7）
OPENAI_TEMPERATURE=0.7

# 最大token数（可选，默认2000）
OPENAI_MAX_TOKENS=2000

# Mock模式（设为true时不调用API，返回模拟数据）
MOCK_MODE=true
```

### 使用Mock模式

如果不希望调用真实的OpenAI API，可以设置：
```bash
MOCK_MODE=true
```
或直接不设置 OPENAI_API_KEY，系统会自动启用mock模式。

### 使用代理/自定义API

如果需要使用代理或其他兼容的API服务：
```bash
OPENAI_API_BASE=http://your-proxy-url/v1
OPENAI_API_KEY=your_api_key
```
"""
