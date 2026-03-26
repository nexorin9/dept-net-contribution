"""
科室净贡献度排行系统 - 主入口模块

提供命令行接口，支持 JSON 输出便于外部调用。
"""

import argparse
import json
import sys

from .contribution_calculator import calculate_from_files, generate_analysis_report, add_rankings
from .llm_reporter import LLMConfig, generate_dept_report_from_result


def parse_args(args=None):
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="科室净贡献度排行系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--revenue", "-r",
        required=True,
        help="收入数据文件路径 (JSON)"
    )
    parser.add_argument(
        "--cost", "-c",
        required=True,
        help="成本数据文件路径 (JSON)"
    )
    parser.add_argument(
        "--departments", "-d",
        required=True,
        help="科室信息文件路径 (JSON)"
    )
    parser.add_argument(
        "--dept",
        help="指定科室ID，只分析单个科室（可选）"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["text", "markdown", "json"],
        default="text",
        help="输出格式 (默认: text)"
    )
    parser.add_argument(
        "--output", "-o",
        help="输出文件路径（可选）"
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="禁用LLM报告生成"
    )
    parser.add_argument(
        "--action",
        choices=["analyze", "report", "summary"],
        default="analyze",
        help="执行动作 (默认: analyze)"
    )
    return parser.parse_args(args)


def result_to_dict(result):
    """将 NetContributionResult 转换为字典"""
    return {
        "dept_id": result.dept_id,
        "dept_name": result.dept_name,
        "beds": result.beds,
        "staff_count": result.staff_count,
        "total_revenue": round(result.total_revenue, 2),
        "revenue_drug": round(result.revenue_drug, 2),
        "revenue_examination": round(result.revenue_examination, 2),
        "revenue_treatment": round(result.revenue_treatment, 2),
        "revenue_surgery": round(result.revenue_surgery, 2),
        "revenue_other": round(result.revenue_other, 2),
        "total_cost": round(result.total_cost, 2),
        "direct_cost": round(result.direct_cost, 2),
        "cost_personnel": round(result.cost_personnel, 2),
        "cost_consumable": round(result.cost_consumable, 2),
        "cost_equipment": round(result.cost_equipment, 2),
        "cost_management": round(result.cost_management, 2),
        "cost_other": round(result.cost_other, 2),
        "gross_contribution": round(result.gross_contribution, 2),
        "net_contribution": round(result.net_contribution, 2),
        "gross_margin": round(result.gross_margin, 2),
        "net_margin": round(result.net_margin, 2),
        "net_contribution_per_bed": round(result.net_contribution_per_bed, 2),
        "net_contribution_per_staff": round(result.net_contribution_per_staff, 2),
        "rank": result.rank,
        "rank_by_per_bed": result.rank_by_per_bed,
        "rank_by_per_staff": result.rank_by_per_staff,
        "net_contribution_trend": result.net_contribution_trend,
        "trend_change_pct": round(result.trend_change_pct, 2),
    }


def analyze_json(revenue_file, cost_file, dept_file, dept_filter=None, use_llm=True):
    """执行分析并返回 JSON 结果"""
    results = calculate_from_files(revenue_file, cost_file, dept_file)
    results_with_rank = add_rankings(results)

    # 如果指定了科室过滤
    if dept_filter:
        if dept_filter in results_with_rank:
            filtered_results = {dept_filter: results_with_rank[dept_filter]}
        else:
            return {"error": f"科室 {dept_filter} 不存在"}
    else:
        filtered_results = results_with_rank

    # 生成分析报告
    analysis_report = generate_analysis_report(filtered_results)

    # 构建返回数据
    output = {
        "success": True,
        "data": {
            "total_departments": len(filtered_results),
            "departments": [result_to_dict(r) for r in filtered_results.values()],
            "summary": {
                "total_revenue": round(analysis_report.total_revenue, 2),
                "total_cost": round(analysis_report.total_cost, 2),
                "total_net_contribution": round(analysis_report.total_net_contribution, 2),
                "overall_margin": round(analysis_report.overall_margin, 2),
                "top_performer": analysis_report.top_performer,
                "bottom_performer": analysis_report.bottom_performer,
            }
        }
    }

    # 添加 LLM 报告
    if use_llm:
        try:
            llm_config = LLMConfig.from_env()
            if not llm_config.mock_mode:
                dept_reports = []
                for dept_result in filtered_results.values():
                    report = generate_dept_report_from_result(dept_result, llm_config)
                    dept_reports.append({
                        "dept_id": dept_result.dept_id,
                        "dept_name": dept_result.dept_name,
                        "report": report
                    })
                output["data"]["dept_reports"] = dept_reports
        except Exception:
            # LLM 失败不影响主流程
            pass

    return output


def main(args=None):
    """主入口函数"""
    parsed_args = parse_args(args)

    # 执行分析
    result = analyze_json(
        parsed_args.revenue,
        parsed_args.cost,
        parsed_args.departments,
        dept_filter=parsed_args.dept,
        use_llm=not parsed_args.no_llm
    )

    # 输出结果
    output_json = json.dumps(result, ensure_ascii=False, indent=2)

    if parsed_args.output:
        with open(parsed_args.output, "w", encoding="utf-8") as f:
            f.write(output_json)
    else:
        print(output_json)

    return 0


if __name__ == "__main__":
    sys.exit(main())