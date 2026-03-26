# 科室净贡献度排行系统

## 项目简介

科室净贡献度排行系统是一款面向医院管理者的经营分析工具。系统汇总各科室收入成本数据，计算科室净贡献度（收入-成本）排行和趋势，生成类似上市公司财报的科室经营报告，帮助院长决策资源配置。

## 核心功能

- **科室净贡献度计算**：收入 - 成本 = 净贡献度
- **多维度排行**：按净贡献度、每床位贡献、每人贡献等维度排行
- **趋势分析**：支持月度/季度数据趋势分析
- **智能报告**：基于LLM生成科室经营叙述报告
- **可视化图表**：柱状图、折线图、饼图等多种图表
- **标杆对比**：与行业标准值对比分析
- **多格式导出**：支持 Text/Markdown/JSON 格式输出

## 技术栈

- **Python**：数据处理、LLM报告生成、可视化
- **TypeScript/Node.js**：CLI 界面
- **FastAPI**：Web API 服务

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 16+
- Docker (可选，用于容器化部署)

### 安装依赖

```bash
# 克隆项目
git clone <repository-url>
cd dept-net-contribution

# Python 依赖
pip install -r requirements.txt

# Node.js 依赖
npm install

# 编译 TypeScript
npx tsc
```

### 示例：使用示例数据运行

项目已包含模拟示例数据，可直接运行：

```bash
# Text 格式输出（终端）
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --format text

# Markdown 格式输出（生成报告文件）
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --format markdown \
  --output report.md

# JSON 格式输出（程序二次处理）
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --format json

# 指定单个科室分析
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --dept DEPT001 \
  --format markdown

# 禁用 LLM 报告（纯数据输出，加快速度）
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --no-llm

# 批量处理模式
node bin/cli.js --batch ./batch_data --batch-output ./reports --format markdown
```

### API 服务示例

```bash
# 启动 API 服务
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000

# 健康检查
curl http://localhost:8000/health

# 收入分析
curl -X POST http://localhost:8000/analyze/revenue \
  -H "Content-Type: application/json" \
  -d '{"revenue":[{"dept_id":"DEPT001","category":"药品收入","amount":1500000,"date":"2024-01"}]}'

# 净贡献度计算
curl -X POST http://localhost:8000/analyze/net-contribution \
  -H "Content-Type: application/json" \
  -d @data/request.json
```

### Docker 部署

```bash
# 构建镜像
docker build -t dept-net-contribution .

# 运行 CLI
docker run --rm dept-net-contribution \
  node bin/cli.js --revenue /data/sample_revenue.json --cost /data/sample_costs.json --format text

# 运行 API 服务
docker-compose up api
```

## 数据格式

### 科室信息 (departments)

```json
{
  "departments": [
    {
      "id": "DEPT001",
      "name": "心内科",
      "beds": 50,
      "staff_count": 25
    },
    {
      "id": "DEPT002",
      "name": "骨科",
      "beds": 40,
      "staff_count": 20
    }
  ]
}
```

**字段说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | string | 是 | 科室唯一标识 |
| name | string | 是 | 科室名称 |
| beds | integer | 是 | 床位数 |
| staff_count | integer | 是 | 员工人数 |

### 收入数据 (revenue)

```json
{
  "revenue": [
    {
      "record_id": "REV001",
      "dept_id": "DEPT001",
      "category": "药品收入",
      "amount": 1500000,
      "date": "2024-01"
    },
    {
      "record_id": "REV002",
      "dept_id": "DEPT001",
      "category": "检查收入",
      "amount": 850000,
      "date": "2024-01"
    },
    {
      "record_id": "REV003",
      "dept_id": "DEPT001",
      "category": "手术收入",
      "amount": 620000,
      "date": "2024-01"
    }
  ]
}
```

**收入分类：**
- `药品收入` - 药品销售收入
- `检查收入` - 各类检查检验收入
- `手术收入` - 手术操作收入
- `诊疗收入` - 诊疗服务收入
- `床位收入` - 床位使用收入

**字段说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| record_id | string | 是 | 记录唯一标识 |
| dept_id | string | 是 | 科室ID（关联departments.id） |
| category | string | 是 | 收入分类 |
| amount | number | 是 | 金额（元），非负 |
| date | string | 是 | 期间（格式：YYYY-MM） |

### 成本数据 (costs)

```json
{
  "costs": [
    {
      "record_id": "COST001",
      "dept_id": "DEPT001",
      "category": "人力成本",
      "amount": 800000,
      "period": "2024-01"
    },
    {
      "record_id": "COST002",
      "dept_id": "DEPT001",
      "category": "药品耗材",
      "amount": 450000,
      "period": "2024-01"
    },
    {
      "record_id": "COST003",
      "dept_id": "DEPT001",
      "category": "设备折旧",
      "amount": 120000,
      "period": "2024-01"
    }
  ]
}
```

**成本分类：**
- `人力成本` - 人员工资、奖金、社保
- `药品耗材` - 药品、耗材采购成本
- `设备折旧` - 医疗设备折旧
- `能耗成本` - 水电气等能耗支出
- `管理分摊` - 行政管理费用分摊

**字段说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| record_id | string | 是 | 记录唯一标识 |
| dept_id | string | 是 | 科室ID（关联departments.id） |
| category | string | 是 | 成本分类 |
| amount | number | 是 | 金额（元），非负 |
| period | string | 是 | 期间（格式：YYYY-MM） |

### Excel/CSV 导入

系统支持从 Excel 或 CSV 文件导入数据，自动识别列名：

```bash
# Excel 导入
node bin/cli.js --revenue data/revenue.xlsx --cost data/costs.xlsx

# CSV 导入（自动检测编码）
node bin/cli.js --revenue data/revenue.csv --cost data/costs.csv
```

**支持的列名映射：**

| 标准列名 | 别名 |
|------|------|
| dept_id | 科室ID、科室代码、部门ID |
| category | 分类、项目分类 |
| amount | 金额、数量 |
| date/period | 日期、期间 |

### 批量数据格式

批量处理模式要求目录结构如下：

```
batch_data/
├── dataset1/
│   ├── revenue.json
│   ├── cost.json
│   └── departments.json (可选)
├── dataset2/
│   ├── revenue.json
│   ├── cost.json
│   └── departments.json (可选)
└── dataset3/
    └── ...
```

## 命令行参数

| 参数 | 说明 |
|------|------|
| `--revenue` | 收入数据文件路径 |
| `--cost` | 成本数据文件路径 |
| `--dept` | 指定单个科室分析 |
| `--format` | 输出格式：text/markdown/json |
| `--output` | 输出文件路径 |
| `--no-llm` | 禁用LLM，纯数据输出 |

## 项目结构

```
dept-net-contribution/
├── bin/
│   ├── cli.ts           # TypeScript CLI 入口（源码）
│   └── cli.js           # 编译后的 CLI 可执行文件
├── src/
│   ├── __init__.py
│   ├── models.py              # 数据模型定义
│   ├── data_loader.py         # 数据加载模块（支持 JSON/Excel/CSV）
│   ├── contribution_calculator.py  # 净贡献度计算引擎
│   ├── revenue_analyzer.py    # 收入分类分析
│   ├── cost_analyzer.py       # 成本分类分析
│   ├── trend_analyzer.py      # 趋势分析模块
│   ├── benchmark.py           # 标杆对比模块
│   ├── llm_reporter.py        # LLM 报告生成
│   ├── summary_reporter.py    # 汇总报告生成
│   ├── markdown_report.py     # Markdown 报告生成
│   ├── visualization.py       # 可视化图表生成
│   ├── main.py                # Python 主入口
│   └── api.py                 # FastAPI Web 服务
├── tests/
│   ├── conftest.py            # pytest 配置
│   ├── test_*.py              # 单元测试
│   └── __init__.py
├── data/
│   ├── sample_departments.json  # 示例科室数据
│   ├── sample_revenue.json      # 示例收入数据
│   └── sample_costs.json        # 示例成本数据
├── templates/
│   └── benchmarks.json         # 行业标杆数据
├── Dockerfile                  # 容器构建文件
├── docker-compose.yml          # 容器编排配置
├── pytest.ini                  # pytest 配置
├── tsconfig.json               # TypeScript 配置
├── package.json                # Node.js 依赖
├── requirements.txt             # Python 依赖
└── .env.example               # 环境变量示例
```

## 系统架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                        科室净贡献度排行系统                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐       │
│  │   CLI 界面   │     │   Web API    │     │  可视化模块   │       │
│  │ (TypeScript) │     │   (FastAPI)  │     │  (matplotlib)│       │
│  └──────┬───────┘     └──────┬───────┘     └──────┬───────┘       │
│         │                     │                     │               │
│         └──────────────────┬──┴─────────────────────┘               │
│                            │                                        │
│                     ┌──────▼───────┐                               │
│                     │   数据处理层   │                               │
│                     │  (Python)     │                               │
│                     ├───────────────┤                               │
│                     │ data_loader   │  数据加载（JSON/Excel/CSV）   │
│                     │ contribution_ │  净贡献度计算                  │
│                     │ revenue_analy  │  收入分析                     │
│                     │ cost_analyzer  │  成本分析                     │
│                     │ trend_analyzer │  趋势分析                     │
│                     │ benchmark      │  标杆对比                    │
│                     └───────────────┘                               │
│                            │                                        │
│                     ┌──────▼───────┐                               │
│                     │   报告生成层   │                               │
│                     ├───────────────┤                               │
│                     │ llm_reporter  │  LLM 智能报告                  │
│                     │ summary_repot  │  汇总报告                     │
│                     │ markdown_rpt   │  Markdown 报告               │
│                     └───────────────┘                               │
│                                                                     │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐       │
│  │  JSON/Excel  │     │   SQLite/    │     │   OpenAI     │       │
│  │  原始数据     │     │   PostgreSQL │     │   API        │       │
│  └──────────────┘     └──────────────┘     └──────────────┘       │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## API 接口

### 启动 API 服务

```bash
# 开发模式
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000

# 生产模式
uvicorn src.api:app --host 0.0.0.0 --port 8000 --workers 4
```

### API 端点

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/` | API 文档首页 |
| GET | `/health` | 健康检查 |
| POST | `/analyze/revenue` | 分析收入数据 |
| POST | `/analyze/cost` | 分析成本数据 |
| POST | `/analyze/net-contribution` | 计算净贡献度 |
| GET | `/report/{dept_id}` | 生成科室报告 |

### 接口详情

#### 健康检查

```bash
GET /health
```

响应：
```json
{
  "status": "healthy",
  "service": "dept-net-contribution-api"
}
```

#### 收入分析

```bash
POST /analyze/revenue
Content-Type: application/json

{
  "revenue": [
    {
      "dept_id": "DEPT001",
      "category": "药品收入",
      "amount": 1500000,
      "date": "2024-01"
    }
  ]
}
```

#### 成本分析

```bash
POST /analyze/cost
Content-Type: application/json

{
  "costs": [
    {
      "dept_id": "DEPT001",
      "category": "人力成本",
      "amount": 800000
    }
  ]
}
```

#### 净贡献度计算

```bash
POST /analyze/net-contribution
Content-Type: application/json

{
  "departments": [...],
  "revenue": [...],
  "costs": [...]
}
```

响应：
```json
{
  "rankings": [
    {
      "dept_id": "DEPT001",
      "dept_name": "心内科",
      "total_revenue": 9375000,
      "total_cost": 7846325,
      "net_contribution": 1528675,
      "net_margin": 16.3,
      "rank": 1
    }
  ]
}
```

#### 科室报告生成

```bash
GET /report/DEPT001?revenue_path=data/sample_revenue.json&cost_path=data/sample_costs.json&dept_path=data/sample_departments.json
```

### API 文档

启动服务后访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 环境变量

```bash
# .env 文件
OPENAI_API_KEY=your_api_key_here
```

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
