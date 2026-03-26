"""
科室净贡献度排行系统 - 趋势分析模块单元测试
"""

from src.trend_analyzer import (
    parse_period,
    get_previous_period,
    get_same_period_last_year,
    calculate_period_over_period_change,
    linear_regression_predict,
    assess_prediction_confidence,
    detect_trend_anomaly,
    calculate_trend,
    calculate_department_trend_summary,
    analyze_all_departments_trends,
    identify_trend_anomalies,
    format_trend_analysis_text,
    format_anomaly_summary,
    PeriodData,
    TrendAnalysis,
)


class TestParsePeriod:
    """测试期间解析"""

    def test_parse_yyyy_mm_format(self):
        year, month = parse_period("2026-01")
        assert year == 2026
        assert month == 1

    def test_parse_yyyy_mm_with_leading_zero(self):
        year, month = parse_period("2026-05")
        assert year == 2026
        assert month == 5

    def test_parse_yyyy_mm_dd_format(self):
        year, month = parse_period("2026-12-15")
        assert year == 2026
        assert month == 12


class TestGetPreviousPeriod:
    """测试获取上一期间"""

    def test_get_previous_period_january(self):
        result = get_previous_period("2026-01")
        assert result == "2025-12"

    def test_get_previous_period_normal_month(self):
        result = get_previous_period("2026-06")
        assert result == "2026-05"

    def test_get_previous_period_december(self):
        result = get_previous_period("2025-12")
        assert result == "2025-11"


class TestGetSamePeriodLastYear:
    """测试获取去年同期"""

    def test_get_same_period_last_year(self):
        result = get_same_period_last_year("2026-03")
        assert result == "2025-03"


class TestCalculatePeriodOverPeriodChange:
    """测试环比变化计算"""

    def test_positive_change(self):
        change_amount, change_pct = calculate_period_over_period_change(1200, 1000)
        assert change_amount == 200
        assert change_pct == 20.0

    def test_negative_change(self):
        change_amount, change_pct = calculate_period_over_period_change(800, 1000)
        assert change_amount == -200
        assert change_pct == -20.0

    def test_zero_previous(self):
        change_amount, change_pct = calculate_period_over_period_change(1000, 0)
        assert change_amount == 1000
        assert change_pct == 100.0

    def test_zero_both(self):
        change_amount, change_pct = calculate_period_over_period_change(0, 0)
        assert change_amount == 0
        assert change_pct == 0.0

    def test_negative_to_positive(self):
        change_amount, change_pct = calculate_period_over_period_change(100, -100)
        assert change_amount == 200
        assert change_pct == 200.0


class TestLinearRegressionPredict:
    """测试线性回归预测"""

    def test_predict_with_two_points(self):
        values = [1000, 1200]
        pred, slope = linear_regression_predict(values, ["2026-01", "2026-02"])
        assert pred is not None
        assert slope > 0  # 上升趋势

    def test_predict_with_three_points_uptrend(self):
        values = [1000, 1200, 1400]
        pred, slope = linear_regression_predict(values, ["2026-01", "2026-02", "2026-03"])
        assert pred is not None
        assert slope > 0
        # 预测值应该大于最后一个值
        assert pred > values[-1]

    def test_predict_with_three_points_downtrend(self):
        values = [1400, 1200, 1000]
        pred, slope = linear_regression_predict(values, ["2026-01", "2026-02", "2026-03"])
        assert pred is not None
        assert slope < 0
        # 预测值应该小于最后一个值
        assert pred < values[-1]

    def test_predict_with_single_point(self):
        values = [1000]
        pred, slope = linear_regression_predict(values, ["2026-01"])
        assert pred is None
        assert slope == 0.0

    def test_predict_with_empty_list(self):
        values = []
        pred, slope = linear_regression_predict(values, [])
        assert pred is None
        assert slope == 0.0

    def test_predict_flat_line(self):
        values = [1000, 1000, 1000]
        pred, slope = linear_regression_predict(values, ["2026-01", "2026-02", "2026-03"])
        assert pred is not None
        assert abs(slope) < 0.01  # 斜率接近0


class TestAssessPredictionConfidence:
    """测试预测置信度评估"""

    def test_low_confidence_single_point(self):
        confidence = assess_prediction_confidence([1000], 100)
        assert confidence == "低"

    def test_low_confidence_two_points(self):
        confidence = assess_prediction_confidence([1000, 1200], 200)
        assert confidence == "低"

    def test_confidence_with_perfect_fit(self):
        # 完美线性关系
        values = [1000, 1100, 1200]
        confidence = assess_prediction_confidence(values, 100)
        assert confidence == "高"


class TestDetectTrendAnomaly:
    """测试趋势异常检测"""

    def test_no_anomaly_normal_change(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=1000, cost=800, net_contribution=200),
            PeriodData(period="2026-02", revenue=1050, cost=850, net_contribution=200),
        ]
        is_anomaly, anomaly_type, desc = detect_trend_anomaly("D001", "测试科室", periods_data)
        assert is_anomaly is False

    def test_anomaly_sharp_increase(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=1000, cost=800, net_contribution=200),
            PeriodData(period="2026-02", revenue=1500, cost=900, net_contribution=600),
        ]
        is_anomaly, anomaly_type, desc = detect_trend_anomaly("D001", "测试科室", periods_data)
        assert is_anomaly is True
        assert anomaly_type == "sharp_increase"

    def test_anomaly_sharp_decrease(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=1000, cost=800, net_contribution=200),
            PeriodData(period="2026-02", revenue=900, cost=800, net_contribution=100),
        ]
        is_anomaly, anomaly_type, desc = detect_trend_anomaly("D001", "测试科室", periods_data, threshold_pct=40)
        assert is_anomaly is True
        assert anomaly_type == "sharp_decrease"

    def test_anomaly_profit_to_loss(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=1000, cost=800, net_contribution=200),
            PeriodData(period="2026-02", revenue=800, cost=1000, net_contribution=-200),
        ]
        is_anomaly, anomaly_type, desc = detect_trend_anomaly("D001", "测试科室", periods_data)
        assert is_anomaly is True
        assert anomaly_type == "profit_to_loss"

    def test_anomaly_loss_to_profit(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=800, cost=1000, net_contribution=-200),
            PeriodData(period="2026-02", revenue=1200, cost=1000, net_contribution=200),
        ]
        is_anomaly, anomaly_type, desc = detect_trend_anomaly("D001", "测试科室", periods_data)
        assert is_anomaly is True
        assert anomaly_type == "loss_to_profit"

    def test_anomaly_continuous_decline(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=1200, cost=900, net_contribution=300),
            PeriodData(period="2026-02", revenue=1100, cost=900, net_contribution=200),
            PeriodData(period="2026-03", revenue=1000, cost=900, net_contribution=100),
        ]
        is_anomaly, anomaly_type, desc = detect_trend_anomaly("D001", "测试科室", periods_data)
        assert is_anomaly is True
        assert anomaly_type == "continuous_decline"

    def test_anomaly_continuous_increase(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=1000, cost=900, net_contribution=100),
            PeriodData(period="2026-02", revenue=1100, cost=900, net_contribution=200),
            PeriodData(period="2026-03", revenue=1200, cost=900, net_contribution=300),
        ]
        is_anomaly, anomaly_type, desc = detect_trend_anomaly("D001", "测试科室", periods_data)
        assert is_anomaly is True
        assert anomaly_type == "continuous_increase"

    def test_no_anomaly_insufficient_data(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=1000, cost=800, net_contribution=200),
        ]
        is_anomaly, anomaly_type, desc = detect_trend_anomaly("D001", "测试科室", periods_data)
        assert is_anomaly is False


class TestCalculateTrend:
    """测试趋势计算"""

    def test_calculate_trend_single_period(self):
        periods = [("2026-01", 1000, 800, 200)]
        trend = calculate_trend("D001", periods, "测试科室")

        assert trend.dept_id == "D001"
        assert trend.dept_name == "测试科室"
        assert len(trend.periods) == 1
        assert trend.trend_direction == ""

    def test_calculate_trend_uptrend(self):
        periods = [
            ("2026-01", 1000, 800, 200),
            ("2026-02", 1100, 850, 250),
            ("2026-03", 1200, 900, 300),
        ]
        trend = calculate_trend("D001", periods, "测试科室")

        assert trend.trend_direction == "上升"
        assert trend.trend_change_pct > 0

    def test_calculate_trend_downtrend(self):
        periods = [
            ("2026-01", 1200, 900, 300),
            ("2026-02", 1100, 850, 250),
            ("2026-03", 1000, 800, 200),
        ]
        trend = calculate_trend("D001", periods, "测试科室")

        assert trend.trend_direction == "下降"
        assert trend.trend_change_pct < 0

    def test_calculate_trend_with_prediction(self):
        periods = [
            ("2026-01", 1000, 800, 200),
            ("2026-02", 1100, 850, 250),
        ]
        trend = calculate_trend("D001", periods, "测试科室")

        assert trend.predicted_next_period is not None
        assert trend.prediction_confidence in ["高", "中", "低"]

    def test_calculate_trend_empty_periods(self):
        trend = calculate_trend("D001", [], "测试科室")
        assert trend.dept_id == "D001"
        assert len(trend.periods) == 0


class TestCalculateDepartmentTrendSummary:
    """测试科室趋势汇总"""

    def test_calculate_summary_normal(self):
        periods_data = [
            PeriodData(period="2026-01", revenue=1000, cost=800, net_contribution=200),
            PeriodData(period="2026-02", revenue=1100, cost=850, net_contribution=250),
            PeriodData(period="2026-03", revenue=1200, cost=900, net_contribution=300),
        ]
        summary = calculate_department_trend_summary("D001", "测试科室", periods_data)

        assert summary.dept_id == "D001"
        assert summary.dept_name == "测试科室"
        assert summary.total_periods == 3
        assert summary.avg_net_contribution == 250
        assert summary.max_net_contribution == 300
        assert summary.min_net_contribution == 200
        assert summary.overall_trend == "上升"

    def test_calculate_summary_empty(self):
        summary = calculate_department_trend_summary("D001", "测试科室", [])
        assert summary.total_periods == 0
        assert summary.overall_trend == "持平"


class TestAnalyzeAllDepartmentsTrends:
    """测试批量趋势分析"""

    def test_analyze_all_departments(self):
        department_periods = {
            "D001": [
                ("2026-01", 1000, 800, 200),
                ("2026-02", 1100, 850, 250),
            ],
            "D002": [
                ("2026-01", 1200, 900, 300),
                ("2026-02", 1100, 850, 250),
            ],
        }
        dept_info = {
            "D001": {"name": "科室一"},
            "D002": {"name": "科室二"},
        }

        trends = analyze_all_departments_trends(department_periods, dept_info)

        assert "D001" in trends
        assert "D002" in trends
        assert trends["D001"].dept_name == "科室一"
        assert trends["D002"].dept_name == "科室二"


class TestIdentifyTrendAnomalies:
    """测试异常识别"""

    def test_identify_anomalies(self):
        trends = {
            "D001": TrendAnalysis(
                dept_id="D001",
                dept_name="科室一",
                periods=[
                    PeriodData(period="2026-01", net_contribution=200),
                    PeriodData(period="2026-02", net_contribution=-100),
                ],
                is_anomaly=True,
                anomaly_type="profit_to_loss"
            ),
            "D002": TrendAnalysis(
                dept_id="D002",
                dept_name="科室二",
                periods=[
                    PeriodData(period="2026-01", net_contribution=200),
                    PeriodData(period="2026-02", net_contribution=220),
                ],
                is_anomaly=False
            ),
        }

        anomalies = identify_trend_anomalies(trends)

        assert len(anomalies) == 1
        assert anomalies[0].dept_id == "D001"

    def test_no_anomalies(self):
        trends = {
            "D001": TrendAnalysis(
                dept_id="D001",
                dept_name="科室一",
                periods=[
                    PeriodData(period="2026-01", net_contribution=200),
                    PeriodData(period="2026-02", net_contribution=210),
                ],
                is_anomaly=False
            ),
        }

        anomalies = identify_trend_anomalies(trends)
        assert len(anomalies) == 0


class TestFormatTrendAnalysisText:
    """测试趋势分析文本格式化"""

    def test_format_with_data(self):
        trend = TrendAnalysis(
            dept_id="D001",
            dept_name="测试科室",
            periods=[
                PeriodData(period="2026-01", net_contribution=200),
                PeriodData(period="2026-02", net_contribution=250),
            ],
            trend_direction="上升",
            trend_change_pct=25.0,
            sequential_change=50,
            sequential_change_pct=25.0,
            predicted_next_period=300,
            prediction_confidence="中",
            is_anomaly=False
        )

        text = format_trend_analysis_text(trend)

        assert "测试科室" in text
        assert "上升" in text
        assert "25" in text
        assert "300" in text
        assert "中" in text

    def test_format_with_anomaly(self):
        trend = TrendAnalysis(
            dept_id="D001",
            dept_name="测试科室",
            periods=[
                PeriodData(period="2026-01", net_contribution=200),
                PeriodData(period="2026-02", net_contribution=-100),
            ],
            is_anomaly=True,
            anomaly_type="profit_to_loss",
            anomaly_description="由盈转亏"
        )

        text = format_trend_analysis_text(trend)

        assert "异常" in text
        assert "由盈转亏" in text


class TestFormatAnomalySummary:
    """测试异常汇总格式化"""

    def test_format_anomaly_summary(self):
        anomalies = [
            TrendAnalysis(
                dept_id="D001",
                dept_name="科室一",
                is_anomaly=True,
                anomaly_type="profit_to_loss",
                anomaly_description="从200元变为-100元"
            ),
            TrendAnalysis(
                dept_id="D002",
                dept_name="科室二",
                is_anomaly=True,
                anomaly_type="sharp_decrease",
                anomaly_description="环比下降50%"
            ),
        ]

        text = format_anomaly_summary(anomalies)

        assert "2" in text  # 2个异常
        assert "科室一" in text
        assert "科室二" in text
        assert "由盈转亏" in text
        assert "突降" in text

    def test_format_no_anomalies(self):
        text = format_anomaly_summary([])
        assert "未检测到" in text


class TestIntegration:
    """集成测试"""

    def test_full_trend_analysis_workflow(self):
        """完整趋势分析工作流测试"""
        # 准备多科室多期数据
        department_periods = {
            "D001": [
                ("2026-01", 1000000, 800000, 200000),
                ("2026-02", 1100000, 850000, 250000),
                ("2026-03", 1200000, 900000, 300000),
            ],
            "D002": [
                ("2026-01", 1200000, 900000, 300000),
                ("2026-02", 1100000, 950000, 150000),  # 异常：下降
                ("2026-03", 1000000, 1100000, -100000),  # 异常：由盈转亏（净贡献度为负）
            ],
        }

        dept_info = {
            "D001": {"name": "心内科"},
            "D002": {"name": "ICU"},
        }

        # 分析所有科室趋势
        trends = analyze_all_departments_trends(department_periods, dept_info)

        # 验证D001趋势向上
        assert trends["D001"].trend_direction == "上升"
        assert trends["D001"].trend_change_pct > 0

        # 验证D002趋势向下
        assert trends["D002"].trend_direction == "下降"
        assert trends["D002"].trend_change_pct < 0

        # 识别异常科室
        anomalies = identify_trend_anomalies(trends)
        assert len(anomalies) >= 1

        # D002应该有profit_to_loss异常
        loss_profit_anomalies = [a for a in anomalies if a.anomaly_type == "profit_to_loss"]
        assert len(loss_profit_anomalies) >= 1
        assert loss_profit_anomalies[0].dept_name == "ICU"

        # 格式化输出
        summary_text = format_anomaly_summary(anomalies)
        assert "ICU" in summary_text
