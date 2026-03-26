"""
科室净贡献度排行系统 - Web API 服务

使用 FastAPI 实现 Web API 服务，支持 HTTP 请求调用分析功能。
"""

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .data_loader import (
    load_revenue_data,
    load_cost_data,
    load_department_info,
    aggregate_by_dept,
    aggregate_cost_by_dept,
    allocate_management_costs,
    DataLoadError,
    DataValidationError,
)
from .contribution_calculator import (
    calculate_net_contribution,
    add_rankings,
)


# ==================== Pydantic 请求/响应模型 ====================


class RevenueAnalysisRequest(BaseModel):
    """收入分析请求"""
    data: list[dict] = Field(..., description="收入记录列表")
    dept_info: Optional[dict[str, dict]] = Field(None, description="科室信息字典")


class CostAnalysisRequest(BaseModel):
    """成本分析请求"""
    data: list[dict] = Field(..., description="成本记录列表")
    dept_info: Optional[dict[str, dict]] = Field(None, description="科室信息字典")


class NetContributionRequest(BaseModel):
    """净贡献度计算请求"""
    revenue_data: list[dict] = Field(..., description="收入记录列表")
    cost_data: list[dict] = Field(..., description="成本记录列表")
    dept_info: Optional[dict[str, dict]] = Field(None, description="科室信息字典")


class RevenueAnalysisResponse(BaseModel):
    """收入分析响应"""
    total_revenue: float
    dept_count: int
    by_department: dict
    by_category: dict


class CostAnalysisResponse(BaseModel):
    """成本分析响应"""
    total_cost: float
    dept_count: int
    by_department: dict
    by_category: dict


class NetContributionResponse(BaseModel):
    """净贡献度响应"""
    total_revenue: float
    total_cost: float
    total_net_contribution: float
    net_margin: float
    dept_results: list
    ranking: list


# ==================== FastAPI 应用 ====================

app = FastAPI(
    title="科室净贡献度排行系统 API",
    description="""
## 科室净贡献度排行系统 - Web API 服务

提供科室经营数据分析的 RESTful API 接口。

### 主要功能
- 收入数据分析
- 成本数据分析
- 净贡献度计算
- 科室报告生成

### 使用说明
1. 所有请求的 data 字段接受标准格式的收入/成本记录列表
2. dept_info 为可选字段，提供科室基础信息（床位数、人员数等）
3. 返回格式为 JSON，便于程序调用
    """,
    version="1.0.0",
)

# 挂载静态文件目录（用于 API 文档）
current_dir = Path(__file__).parent.parent
templates_dir = current_dir / "templates"
if templates_dir.exists():
    app.mount("/static", StaticFiles(directory=str(templates_dir)), name="static")


# ==================== API 端点 ====================


@app.post("/analyze/revenue", response_model=RevenueAnalysisResponse)
async def analyze_revenue(request: RevenueAnalysisRequest):
    """
    分析收入数据

    接受收入记录列表，返回收入分析结果。

    **请求体**:
    - `data`: 收入记录列表，每条记录包含 dept_id, category, amount, date
    - `dept_info`: 可选的科室信息字典

    **返回**:
    - `total_revenue`: 总收入
    - `dept_count`: 科室数量
    - `by_department`: 各科室收入汇总
    - `by_category`: 各分类收入汇总
    """
    try:
        # 验证数据
        errors = []
        for i, record in enumerate(request.data):
            if "dept_id" not in record:
                errors.append(f"记录 {i}: 缺少 dept_id")
            if "category" not in record:
                errors.append(f"记录 {i}: 缺少 category")
            if "amount" not in record:
                errors.append(f"记录 {i}: 缺少 amount")
            if "date" not in record:
                errors.append(f"记录 {i}: 缺少 date")

        if errors:
            raise HTTPException(status_code=400, detail="\n".join(errors[:10]))

        # 转换数据
        from .models import RevenueRecord
        records = []
        for item in request.data:
            record = RevenueRecord(
                dept_id=str(item["dept_id"]),
                category=str(item["category"]),
                amount=float(item["amount"]),
                record_date=str(item["date"]),
                item_name=str(item.get("item_name", "")),
                quantity=int(item.get("quantity", 1)),
            )
            records.append(record)

        # 汇总
        dept_revenue = aggregate_by_dept(records, request.dept_info)

        # 计算总收入和分类汇总
        total_revenue = sum(r.total_revenue for r in dept_revenue.values())
        category_summary: dict[str, float] = {}
        for record in records:
            if record.category not in category_summary:
                category_summary[record.category] = 0.0
            category_summary[record.category] += record.amount

        # 按科室格式化
        by_department = {}
        for dept_id, summary in dept_revenue.items():
            by_department[dept_id] = {
                "dept_name": summary.dept_name,
                "total_revenue": summary.total_revenue,
                "revenue_by_category": summary.revenue_by_category,
                "revenue_per_bed": summary.revenue_per_bed,
                "revenue_per_staff": summary.revenue_per_staff,
            }

        return RevenueAnalysisResponse(
            total_revenue=total_revenue,
            dept_count=len(dept_revenue),
            by_department=by_department,
            by_category=category_summary,
        )

    except DataValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except DataLoadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@app.post("/analyze/cost", response_model=CostAnalysisResponse)
async def analyze_cost(request: CostAnalysisRequest):
    """
    分析成本数据

    接受成本记录列表，返回成本分析结果。

    **请求体**:
    - `data`: 成本记录列表，每条记录包含 dept_id, category, amount, date
    - `dept_info`: 可选的科室信息字典

    **返回**:
    - `total_cost`: 总成本
    - `dept_count`: 科室数量
    - `by_department`: 各科室成本汇总
    - `by_category`: 各分类成本汇总
    """
    try:
        # 验证数据
        errors = []
        for i, record in enumerate(request.data):
            if "dept_id" not in record:
                errors.append(f"记录 {i}: 缺少 dept_id")
            if "category" not in record:
                errors.append(f"记录 {i}: 缺少 category")
            if "amount" not in record:
                errors.append(f"记录 {i}: 缺少 amount")
            if "date" not in record:
                errors.append(f"记录 {i}: 缺少 date")

        if errors:
            raise HTTPException(status_code=400, detail="\n".join(errors[:10]))

        # 转换数据
        from .models import CostRecord
        records = []
        for item in request.data:
            record = CostRecord(
                dept_id=str(item["dept_id"]),
                category=str(item["category"]),
                amount=float(item["amount"]),
                period=str(item["date"]),
                description=str(item.get("description", "")),
            )
            records.append(record)

        # 汇总
        dept_cost = aggregate_cost_by_dept(records, request.dept_info)

        # 计算总成本和分类汇总
        total_cost = sum(s.total_cost for s in dept_cost.values())
        category_summary: dict[str, float] = {}
        for record in records:
            if record.category not in category_summary:
                category_summary[record.category] = 0.0
            category_summary[record.category] += record.amount

        # 按科室格式化
        by_department = {}
        for dept_id, summary in dept_cost.items():
            by_department[dept_id] = {
                "dept_name": summary.dept_name,
                "total_cost": summary.total_cost,
                "cost_by_category": summary.cost_by_category,
                "cost_per_bed": summary.cost_per_bed,
                "cost_per_staff": summary.cost_per_staff,
                "management_allocation": summary.management_allocation,
            }

        return CostAnalysisResponse(
            total_cost=total_cost,
            dept_count=len(dept_cost),
            by_department=by_department,
            by_category=category_summary,
        )

    except DataValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except DataLoadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@app.post("/analyze/net-contribution", response_model=NetContributionResponse)
async def analyze_net_contribution(request: NetContributionRequest):
    """
    计算科室净贡献度

    接受收入和成本记录列表，返回净贡献度计算结果。

    **请求体**:
    - `revenue_data`: 收入记录列表
    - `cost_data`: 成本记录列表
    - `dept_info`: 可选的科室信息字典

    **返回**:
    - `total_revenue`: 总收入
    - `total_cost`: 总成本
    - `total_net_contribution`: 总净贡献度
    - `net_margin`: 净利率
    - `dept_results`: 各科室详细结果
    - `ranking`: 净贡献度排行
    """
    try:
        # 验证收入数据
        revenue_errors = []
        for i, record in enumerate(request.revenue_data):
            if "dept_id" not in record:
                revenue_errors.append(f"收入记录 {i}: 缺少 dept_id")
            if "amount" not in record:
                revenue_errors.append(f"收入记录 {i}: 缺少 amount")

        if revenue_errors:
            raise HTTPException(status_code=400, detail="\n".join(revenue_errors[:10]))

        # 验证成本数据
        cost_errors = []
        for i, record in enumerate(request.cost_data):
            if "dept_id" not in record:
                cost_errors.append(f"成本记录 {i}: 缺少 dept_id")
            if "amount" not in record:
                cost_errors.append(f"成本记录 {i}: 缺少 amount")

        if cost_errors:
            raise HTTPException(status_code=400, detail="\n".join(cost_errors[:10]))

        # 转换收入数据
        from .models import RevenueRecord
        revenue_records = []
        for item in request.revenue_data:
            record = RevenueRecord(
                dept_id=str(item["dept_id"]),
                category=str(item.get("category", "其他")),
                amount=float(item["amount"]),
                record_date=str(item["date"]),
                item_name=str(item.get("item_name", "")),
                quantity=int(item.get("quantity", 1)),
            )
            revenue_records.append(record)

        # 转换成本数据
        from .models import CostRecord
        cost_records = []
        for item in request.cost_data:
            record = CostRecord(
                dept_id=str(item["dept_id"]),
                category=str(item.get("category", "其他")),
                amount=float(item["amount"]),
                period=str(item["date"]),
                description=str(item.get("description", "")),
            )
            cost_records.append(record)

        # 汇总
        dept_revenue_summary = aggregate_by_dept(revenue_records, request.dept_info)
        dept_cost_summary = aggregate_cost_by_dept(cost_records, request.dept_info)

        # 分摊管理费用
        dept_cost_summary = allocate_management_costs(dept_cost_summary, dept_revenue_summary)

        # 计算净贡献度
        results = calculate_net_contribution(
            dept_revenue_summary,
            dept_cost_summary,
            request.dept_info,
        )

        # 添加排行
        results = add_rankings(results)

        # 计算汇总
        total_revenue = sum(r.total_revenue for r in results.values())
        total_cost = sum(r.total_cost for r in results.values())
        total_net_contribution = sum(r.net_contribution for r in results.values())

        net_margin = 0.0
        if total_revenue > 0:
            net_margin = (total_net_contribution / total_revenue) * 100

        # 格式化科室结果
        dept_results = []
        for dept_id, result in results.items():
            dept_results.append({
                "dept_id": result.dept_id,
                "dept_name": result.dept_name,
                "beds": result.beds,
                "staff_count": result.staff_count,
                "total_revenue": result.total_revenue,
                "total_cost": result.total_cost,
                "direct_cost": result.direct_cost,
                "gross_contribution": result.gross_contribution,
                "net_contribution": result.net_contribution,
                "gross_margin": result.gross_margin,
                "net_margin": result.net_margin,
                "net_contribution_per_bed": result.net_contribution_per_bed,
                "net_contribution_per_staff": result.net_contribution_per_staff,
                "rank": result.rank,
                "rank_by_per_bed": result.rank_by_per_bed,
                "rank_by_per_staff": result.rank_by_per_staff,
                "trend": result.net_contribution_trend,
                "trend_change_pct": result.trend_change_pct,
            })

        # 排行列表（按净贡献度从高到低）
        ranking = sorted(dept_results, key=lambda x: x["net_contribution"], reverse=True)

        return NetContributionResponse(
            total_revenue=total_revenue,
            total_cost=total_cost,
            total_net_contribution=total_net_contribution,
            net_margin=net_margin,
            dept_results=dept_results,
            ranking=ranking,
        )

    except DataValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except DataLoadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"计算失败: {str(e)}")


@app.get("/report/{dept_id}")
async def get_department_report(
    dept_id: str,
    revenue_file: str = Query(None, description="收入数据文件路径"),
    cost_file: str = Query(None, description="成本数据文件路径"),
    dept_file: str = Query(None, description="科室信息文件路径"),
):
    """
    生成科室报告

    根据指定科室ID，从数据文件加载数据并生成该科室的经营分析报告。

    **路径参数**:
    - `dept_id`: 科室ID

    **查询参数**:
    - `revenue_file`: 收入数据文件路径（JSON格式）
    - `cost_file`: 成本数据文件路径（JSON格式）
    - `dept_file`: 科室信息文件路径（JSON格式）

    **返回**:
    科室经营分析报告，包含收入结构、成本结构、净贡献度分析等
    """
    try:
        # 检查文件路径
        if not revenue_file or not cost_file or not dept_file:
            raise HTTPException(
                status_code=400,
                detail="请提供 revenue_file、cost_file 和 dept_file 参数"
            )

        # 加载数据
        revenue_path = Path(revenue_file)
        cost_path = Path(cost_file)
        dept_path = Path(dept_file)

        if not revenue_path.exists():
            raise HTTPException(status_code=400, detail=f"收入数据文件不存在: {revenue_file}")
        if not cost_path.exists():
            raise HTTPException(status_code=400, detail=f"成本数据文件不存在: {cost_file}")
        if not dept_path.exists():
            raise HTTPException(status_code=400, detail=f"科室信息文件不存在: {dept_file}")

        # 加载科室信息
        dept_info = load_department_info(dept_path)

        if dept_id not in dept_info:
            available = list(dept_info.keys())
            raise HTTPException(
                status_code=404,
                detail=f"科室 {dept_id} 不存在，可用科室: {available}"
            )

        # 加载收入数据
        revenue_records = load_revenue_data(revenue_path)
        dept_revenue_summary = aggregate_by_dept(revenue_records, dept_info)

        # 加载成本数据
        cost_records = load_cost_data(cost_path)
        dept_cost_summary = aggregate_cost_by_dept(cost_records, dept_info)

        # 分摊管理费用
        dept_cost_summary = allocate_management_costs(dept_cost_summary, dept_revenue_summary)

        # 计算净贡献度
        results = calculate_net_contribution(
            dept_revenue_summary,
            dept_cost_summary,
            dept_info,
        )

        # 添加排行
        results = add_rankings(results)

        if dept_id not in results:
            raise HTTPException(status_code=404, detail=f"科室 {dept_id} 无数据")

        result = results[dept_id]

        # 收入结构分析
        revenue_structure = {}
        if dept_id in dept_revenue_summary:
            summary = dept_revenue_summary[dept_id]
            total = summary.total_revenue
            revenue_structure = {
                "total_revenue": total,
                "by_category": summary.revenue_by_category,
                "top_categories": summary.top_categories,
            }

        # 成本结构分析
        cost_structure = {}
        if dept_id in dept_cost_summary:
            summary = dept_cost_summary[dept_id]
            cost_structure = {
                "total_cost": summary.total_cost,
                "by_category": summary.cost_by_category,
                "management_allocation": summary.management_allocation,
            }

        # 生成报告
        report = {
            "dept_id": dept_id,
            "dept_name": result.dept_name,
            "beds": result.beds,
            "staff_count": result.staff_count,
            "revenue": {
                "total": result.total_revenue,
                "drug": result.revenue_drug,
                "examination": result.revenue_examination,
                "treatment": result.revenue_treatment,
                "surgery": result.revenue_surgery,
                "other": result.revenue_other,
            },
            "cost": {
                "total": result.total_cost,
                "direct": result.direct_cost,
                "personnel": result.cost_personnel,
                "consumable": result.cost_consumable,
                "equipment": result.cost_equipment,
                "management": result.cost_management,
                "other": result.cost_other,
            },
            "contribution": {
                "gross": result.gross_contribution,
                "net": result.net_contribution,
                "gross_margin": result.gross_margin,
                "net_margin": result.net_margin,
            },
            "standardized": {
                "per_bed": result.net_contribution_per_bed,
                "per_staff": result.net_contribution_per_staff,
            },
            "ranking": {
                "net_contribution": result.rank,
                "per_bed": result.rank_by_per_bed,
                "per_staff": result.rank_by_per_staff,
            },
            "revenue_structure": revenue_structure,
            "cost_structure": cost_structure,
            "trend": {
                "direction": result.net_contribution_trend,
                "change_pct": result.trend_change_pct,
            },
        }

        return JSONResponse(content=report)

    except DataLoadError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except DataValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成报告失败: {str(e)}")


@app.get("/", response_class=HTMLResponse)
async def root():
    """API 文档首页"""
    html_path = templates_dir / "api_response.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text(encoding="utf-8"), status_code=200)
    else:
        return HTMLResponse(
            content=f"""
            <html>
            <head><title>科室净贡献度排行系统 API</title></head>
            <body>
            <h1>科室净贡献度排行系统 API</h1>
            <p>API 文档页面不存在: {html_path}</p>
            <h2>可用端点</h2>
            <ul>
                <li>POST /analyze/revenue - 分析收入数据</li>
                <li>POST /analyze/cost - 分析成本数据</li>
                <li>POST /analyze/net-contribution - 计算净贡献度</li>
                <li>GET /report/{{dept_id}} - 生成科室报告</li>
                <li>GET /docs - API 文档 (Swagger UI)</li>
            </ul>
            </body>
            </html>
            """,
            status_code=200,
        )


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "service": "dept-net-contribution-api"}


# ==================== 辅助函数 ====================


def run_server(host: str = "0.0.0.0", port: int = 8000):
    """运行 API 服务器（用于开发调试）"""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
