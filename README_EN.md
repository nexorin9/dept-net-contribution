# Department Net Contribution Ranking System

## Project Overview

The Department Net Contribution Ranking System is a business analysis tool for hospital administrators. The system aggregates revenue and cost data from various departments, calculates department net contribution (revenue - cost) rankings and trends, and generates department business reports similar to publicly listed company financial reports to assist hospital directors in resource allocation decisions.

## Core Features

- **Department Net Contribution Calculation**: Revenue - Cost = Net Contribution
- **Multi-dimensional Rankings**: Ranked by net contribution, contribution per bed, contribution per staff member, and other dimensions
- **Trend Analysis**: Support for monthly/quarterly data trend analysis
- **Intelligent Reporting**: LLM-generated department business narrative reports
- **Visualization Charts**: Bar charts, line charts, pie charts, and more
- **Benchmark Comparison**: Comparative analysis against industry standard values
- **Multi-format Export**: Support for Text/Markdown/JSON output

## Tech Stack

- **Python**: Data processing, LLM report generation, visualization
- **TypeScript/Node.js**: CLI interface
- **FastAPI**: Web API service

## Quick Start

### Environment Requirements

- Python 3.10+
- Node.js 16+
- Docker (optional, for containerized deployment)

### Install Dependencies

```bash
# Clone the project
git clone <repository-url>
cd dept-net-contribution

# Python dependencies
pip install -r requirements.txt

# Node.js dependencies
npm install

# Compile TypeScript
npx tsc
```

### Example: Run with Sample Data

The project includes mock sample data and can be run directly:

```bash
# Text format output (terminal)
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --format text

# Markdown format output (generates report file)
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --format markdown \
  --output report.md

# JSON format output (for programmatic processing)
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --format json

# Analyze a single department
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --dept DEPT001 \
  --format markdown

# Disable LLM reporting (pure data output, faster)
node bin/cli.js \
  --revenue data/sample_revenue.json \
  --cost data/sample_costs.json \
  --departments data/sample_departments.json \
  --no-llm

# Batch processing mode
node bin/cli.js --batch ./batch_data --batch-output ./reports --format markdown
```

### API Service Examples

```bash
# Start API service
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000

# Health check
curl http://localhost:8000/health

# Revenue analysis
curl -X POST http://localhost:8000/analyze/revenue \
  -H "Content-Type: application/json" \
  -d '{"revenue":[{"dept_id":"DEPT001","category":"药品收入","amount":1500000,"date":"2024-01"}]}'

# Net contribution calculation
curl -X POST http://localhost:8000/analyze/net-contribution \
  -H "Content-Type: application/json" \
  -d @data/request.json
```

### Docker Deployment

```bash
# Build image
docker build -t dept-net-contribution .

# Run CLI
docker run --rm dept-net-contribution \
  node bin/cli.js --revenue /data/sample_revenue.json --cost /data/sample_costs.json --format text

# Run API service
docker-compose up api
```

## Data Format

### Department Information (departments)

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

**Field Description:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | string | Yes | Department unique identifier |
| name | string | Yes | Department name |
| beds | integer | Yes | Number of beds |
| staff_count | integer | Yes | Number of staff members |

### Revenue Data (revenue)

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

**Revenue Categories:**
- `药品收入` - Pharmaceutical sales revenue
- `检查收入` - Examination and inspection revenue
- `手术收入` - Surgical procedure revenue
- `诊疗收入` - Diagnosis and treatment service revenue
- `床位收入` - Bed usage revenue

**Field Description:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| record_id | string | Yes | Record unique identifier |
| dept_id | string | Yes | Department ID (links to departments.id) |
| category | string | Yes | Revenue category |
| amount | number | Yes | Amount (CNY), non-negative |
| date | string | Yes | Period (format: YYYY-MM) |

### Cost Data (costs)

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

**Cost Categories:**
- `人力成本` - Personnel wages, bonuses, social security
- `药品耗材` - Pharmaceutical and consumable procurement costs
- `设备折旧` - Medical equipment depreciation
- `能耗成本` - Water, electricity, gas and other energy costs
- `管理分摊` - Administrative management cost allocation

**Field Description:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| record_id | string | Yes | Record unique identifier |
| dept_id | string | Yes | Department ID (links to departments.id) |
| category | string | Yes | Cost category |
| amount | number | Yes | Amount (CNY), non-negative |
| period | string | Yes | Period (format: YYYY-MM) |

### Excel/CSV Import

The system supports importing data from Excel or CSV files with automatic column name recognition:

```bash
# Excel import
node bin/cli.js --revenue data/revenue.xlsx --cost data/costs.xlsx

# CSV import (auto-detects encoding)
node bin/cli.js --revenue data/revenue.csv --cost data/costs.csv
```

**Supported Column Name Mapping:**

| Standard Column Name | Aliases |
|----------------------|---------|
| dept_id | 科室ID、科室代码、部门ID |
| category | 分类、项目分类 |
| amount | 金额、数量 |
| date/period | 日期、期间 |

### Batch Data Format

Batch processing mode requires the following directory structure:

```
batch_data/
├── dataset1/
│   ├── revenue.json
│   ├── cost.json
│   └── departments.json (optional)
├── dataset2/
│   ├── revenue.json
│   ├── cost.json
│   └── departments.json (optional)
└── dataset3/
    └── ...
```

## CLI Arguments

| Argument | Description |
|----------|-------------|
| `--revenue` | Revenue data file path |
| `--cost` | Cost data file path |
| `--dept` | Analyze a single department |
| `--format` | Output format: text/markdown/json |
| `--output` | Output file path |
| `--no-llm` | Disable LLM, pure data output |

## Project Structure

```
dept-net-contribution/
├── bin/
│   ├── cli.ts           # TypeScript CLI entry (source)
│   └── cli.js           # Compiled CLI executable
├── src/
│   ├── __init__.py
│   ├── models.py              # Data model definitions
│   ├── data_loader.py         # Data loading module (supports JSON/Excel/CSV)
│   ├── contribution_calculator.py  # Net contribution calculation engine
│   ├── revenue_analyzer.py    # Revenue category analysis
│   ├── cost_analyzer.py       # Cost category analysis
│   ├── trend_analyzer.py      # Trend analysis module
│   ├── benchmark.py           # Benchmark comparison module
│   ├── llm_reporter.py        # LLM report generation
│   ├── summary_reporter.py    # Summary report generation
│   ├── markdown_report.py     # Markdown report generation
│   ├── visualization.py       # Visualization chart generation
│   ├── main.py                # Python main entry
│   └── api.py                 # FastAPI Web service
├── tests/
│   ├── conftest.py            # pytest configuration
│   ├── test_*.py              # Unit tests
│   └── __init__.py
├── data/
│   ├── sample_departments.json  # Sample department data
│   ├── sample_revenue.json      # Sample revenue data
│   └── sample_costs.json        # Sample cost data
├── templates/
│   └── benchmarks.json         # Industry benchmark data
├── Dockerfile                  # Container build file
├── docker-compose.yml          # Container orchestration config
├── pytest.ini                  # pytest configuration
├── tsconfig.json               # TypeScript configuration
├── package.json                # Node.js dependencies
├── requirements.txt             # Python dependencies
└── .env.example               # Environment variable example
```

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Department Net Contribution Ranking System         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐       │
│  │   CLI        │     │   Web API    │     │  Visualization│       │
│  │(TypeScript)  │     │   (FastAPI)  │     │  (matplotlib) │       │
│  └──────┬───────┘     └──────┬───────┘     └──────┬───────┘       │
│         │                     │                     │               │
│         └──────────────────┬──┴─────────────────────┘               │
│                            │                                        │
│                     ┌──────▼───────┐                               │
│                     │ Data Processing │                             │
│                     │    Layer       │                             │
│                     │  (Python)     │                               │
│                     ├───────────────┤                               │
│                     │ data_loader   │  Data loading (JSON/Excel/CSV)│
│                     │ contribution_ │  Net contribution calculation  │
│                     │ revenue_analy │  Revenue analysis             │
│                     │ cost_analyzer │  Cost analysis                │
│                     │ trend_analyzer│  Trend analysis              │
│                     │ benchmark     │  Benchmark comparison         │
│                     └───────────────┘                               │
│                            │                                        │
│                     ┌──────▼───────┐                               │
│                     │ Report Gen    │                               │
│                     │    Layer      │                               │
│                     ├───────────────┤                               │
│                     │ llm_reporter  │  LLM intelligent report        │
│                     │ summary_repot  │  Summary report              │
│                     │ markdown_rpt  │  Markdown report             │
│                     └───────────────┘                               │
│                                                                     │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐       │
│  │  JSON/Excel  │     │   SQLite/    │     │   OpenAI     │       │
│  │  Raw Data    │     │   PostgreSQL │     │   API        │       │
│  └──────────────┘     └──────────────┘     └──────────────┘       │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## API Endpoints

### Start API Service

```bash
# Development mode
uvicorn src.api:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn src.api:app --host 0.0.0.0 --port 8000 --workers 4
```

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API documentation homepage |
| GET | `/health` | Health check |
| POST | `/analyze/revenue` | Analyze revenue data |
| POST | `/analyze/cost` | Analyze cost data |
| POST | `/analyze/net-contribution` | Calculate net contribution |
| GET | `/report/{dept_id}` | Generate department report |

### Endpoint Details

#### Health Check

```bash
GET /health
```

Response:
```json
{
  "status": "healthy",
  "service": "dept-net-contribution-api"
}
```

#### Revenue Analysis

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

#### Cost Analysis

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

#### Net Contribution Calculation

```bash
POST /analyze/net-contribution
Content-Type: application/json

{
  "departments": [...],
  "revenue": [...],
  "costs": [...]
}
```

Response:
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

#### Department Report Generation

```bash
GET /report/DEPT001?revenue_path=data/sample_revenue.json&cost_path=data/sample_costs.json&dept_path=data/sample_departments.json
```

### API Documentation

After starting the service, access:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Environment Variables

```bash
# .env file
OPENAI_API_KEY=your_api_key_here
```

## License

MIT

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
