# automated-etl-reporting-framework

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)](.github/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Language:** English | [Português (PT-BR)](README.pt-br.md)

End-to-end **SQL + Python ETL, Data Quality, Executive Reporting, and Orchestration** framework designed around real-world BI production patterns (modeled after an enterprise ecosystem of 60+ scheduled operational pipelines), packaged with a **100% synthetic, zero-setup SQLite data warehouse** so anyone can clone and run every pipeline locally in seconds.

---

## Architecture

```mermaid
flowchart LR
    SEED["scripts/seed_warehouse.py<br/>(100% synthetic data)"] --> DB["SQLite Warehouse<br/>(data/warehouse.db)"]
    SQL["sql/*.sql<br/>(Modular SQL queries)"] --> PIPE
    DB --> PIPE["Pipelines (P01 / P02 / P03)<br/>wrapped in PipelineRun"]
    PIPE --> TRANS["Vectorized Transformers<br/>(pandas + NumPy)"]
    TRANS --> DQ["DataQualityChecker<br/>(nulls, keys, negatives)"]
    DQ --> OUT_XLS["Styled Multi-Sheet Excel<br/>(outputs/*.xlsx)"]
    DQ --> OUT_HTML["Executive KPI HTML Report<br/>(outputs/*.html)"]
    PIPE --> AUDIT["Audit Table<br/>(etl_execution_logs)"]
    RUNNER["CLI & Windows .bat Runner<br/>(scripts/runner.py + bats/)"] --> PIPE
    RUNNER --> LOGS["Timestamped File Logs<br/>(logs/*.log)"]
```

## Key Engineering Highlights

- **Decoupled SQL Layer (`sql/`):** Analytical queries live in dedicated `.sql` files instead of inline strings, simplifying review, version control, and reuse across BI tools.
- **Zero-Boilerplate Execution Auditing (`PipelineRun`):** Every pipeline runs inside a context manager that guarantees structured logging, duration tracking, row/anomaly metrics, and `SUCCESS`/`FAILED` persistence to `etl_execution_logs`.
- **Vectorized Business Logic (`transformers.py`):** Uses `pandas` and `numpy.select` / `numpy.busday_count` for fast, testable classification rules (modalities, normalized SKUs, delinquency aging buckets, business-day SLA compliance).
- **Built-in Data Quality Diagnostics (`quality.py`):** Declarative checks (`check_not_null`, `check_unique`, `check_non_negative`) surface anomalies explicitly in both Excel tabs and HTML executive reports.
- **Automated Executive Delivery (`reporting.py`):** Produces auto-fitted multi-sheet Excel workbooks (`xlsxwriter`) and email-ready HTML KPI summaries (integrates cleanly with [msgraph-data-connectors](https://github.com/LuiLazarim/msgraph-data-connectors)).
- **Local & Scheduler-Ready Orchestration (`scripts/runner.py` + `bats/`):** Run pipelines by code (`P01`, `--all`, `--list`) or generate Windows Task Scheduler `.bat` launchers automatically via `scripts/generate_bats.py`.

---

## Included Pipelines (Synthetic Higher-Education & Operations Domain)

| Code | Pipeline | SQL Source | Outputs |
|---|---|---|---|
| `P01` | Enrollments Analytics & Retention | `sql/enrollments_summary.sql` | `P01_enrollments_report.xlsx` + `.html` |
| `P02` | Financial Receivables & Delinquency Aging | `sql/financial_receivables.sql` | `P02_financial_receivables.xlsx` + `.html` |
| `P03` | Service Desk Business-Day SLA Monitor | `sql/service_tickets_sla.sql` | `P03_service_sla_monitor.xlsx` + `.html` |

---

## Quickstart (Runs Locally in 3 Commands)

```bash
git clone https://github.com/LuiLazarim/automated-etl-reporting-framework.git
cd automated-etl-reporting-framework
pip install -e ".[dev]"

# 1. Generate synthetic warehouse (250 students, 500 invoices, ~150 tickets + intentional DQ anomalies)
python scripts/seed_warehouse.py

# 2. Run all pipelines via CLI runner (outputs saved to outputs/, logs to logs/)
python scripts/runner.py --all

# 3. Run unit & end-to-end integration tests
python -m unittest discover -s tests -v
```

### Windows Task Scheduler Launchers
```cmd
python scripts/generate_bats.py
bats\run_pipeline.bat P01
```

---

## Project Structure

```text
automated-etl-reporting-framework/
├── .github/workflows/ci.yml   # Automated CI: seed -> run all pipelines -> pytest
├── bats/                      # Windows Task Scheduler .bat launchers
├── scripts/                   # seed_warehouse.py, runner.py, generate_bats.py
├── sql/                       # Decoupled analytical SQL queries
├── src/
│   ├── etl_framework/         # database, runtime, transformers, quality, reporting
│   └── pipelines/             # P01, P02, P03 runnable pipelines
├── tests/                     # Unit & end-to-end integration tests
├── outputs/                   # Generated Excel & HTML reports (gitignored)
└── logs/                      # Timestamped execution logs (gitignored)
```
