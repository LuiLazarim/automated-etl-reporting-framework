# automated-etl-reporting-framework

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)](.github/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Idioma:** [English](README.md) | Português (PT-BR)

Framework modular de **SQL + Python para ETL, Qualidade de Dados, Relatórios Executivos e Orquestração**, inspirado em padrões reais de produção com +60 rotinas automatizadas de BI e Gestão da Informação — empacotado com um **Data Warehouse sintético em SQLite** para que qualquer pessoa possa clonar e executar todos os pipelines localmente em segundos, sem credenciais externas.

---

## Arquitetura

```mermaid
flowchart LR
    SEED["scripts/seed_warehouse.py<br/>(Dados 100% sintéticos)"] --> DB["Warehouse SQLite<br/>(data/warehouse.db)"]
    SQL["sql/*.sql<br/>(Queries SQL desacopladas)"] --> PIPE
    DB --> PIPE["Pipelines (P01 / P02 / P03)<br/>gerenciados por PipelineRun"]
    PIPE --> TRANS["Transformadores Vetorizados<br/>(pandas + NumPy)"]
    TRANS --> DQ["DataQualityChecker<br/>(nulos, duplicatas, negativos)"]
    DQ --> OUT_XLS["Excel Multi-Abas Formatado<br/>(outputs/*.xlsx)"]
    DQ --> OUT_HTML["Relatório Executivo HTML<br/>(outputs/*.html)"]
    PIPE --> AUDIT["Tabela de Auditoria<br/>(etl_execution_logs)"]
    RUNNER["Runner CLI e .bat Windows<br/>(scripts/runner.py + bats/)"] --> PIPE
    RUNNER --> LOGS["Logs com Timestamp<br/>(logs/*.log)"]
```

## Destaques de Engenharia

- **Camada SQL desacoplada (`sql/`):** queries analíticas versionadas em arquivos `.sql` dedicados, separadas do código Python.
- **Auditoria automática de execução (`PipelineRun`):** context manager que centraliza logs estruturados, tempo de execução, volumetria, contagem de anomalias e gravação garantida (`SUCCESS` ou `FAILED`) na tabela `etl_execution_logs`.
- **Regras de negócio vetorizadas (`transformers.py`):** classificações rápidas e testáveis com `pandas` e `numpy` (modalidades, geração de SKU, faixas de inadimplência/aging e cálculo de SLA em dias úteis com `np.busday_count`).
- **Diagnóstico de qualidade de dados (`quality.py`):** checagens declarativas (`check_not_null`, `check_unique`, `check_non_negative`) exportadas automaticamente junto com os relatórios.
- **Entrega executiva (`reporting.py`):** geração de planilhas Excel multi-abas com cabeçalho estilizado e largura automática (`xlsxwriter`) + relatórios HTML responsivos prontos para disparo por e-mail (integrável com [msgraph-data-connectors](https://github.com/LuiLazarim/msgraph-data-connectors)).
- **Orquestração local e Agendador de Tarefas (`scripts/runner.py` + `bats/`):** execução por código (`P01`, `--all`, `--list`) e geração incremental de arquivos `.bat` via `scripts/generate_bats.py`.

---

## Pipelines Demonstrativos (Domínio Acadêmico e Operacional Sintético)

| Código | Pipeline | Origem SQL | Entregas |
|---|---|---|---|
| `P01` | Análise de Matrículas e Retenção | `sql/enrollments_summary.sql` | `P01_enrollments_report.xlsx` + `.html` |
| `P02` | Recebíveis Financeiros e Faixas de Atraso | `sql/financial_receivables.sql` | `P02_financial_receivables.xlsx` + `.html` |
| `P03` | Monitor de SLA de Atendimentos (Dias Úteis) | `sql/service_tickets_sla.sql` | `P03_service_sla_monitor.xlsx` + `.html` |

---

## Como Executar Localmente (3 Comandos)

```bash
git clone https://github.com/LuiLazarim/automated-etl-reporting-framework.git
cd automated-etl-reporting-framework
pip install -e ".[dev]"

# 1. Gerar o banco sintético (250 alunos, 500 faturas, ~150 chamados + anomalias propositais p/ teste de DQ)
python scripts/seed_warehouse.py

# 2. Executar todos os pipelines (saídas em outputs/ e logs em logs/)
python scripts/runner.py --all

# 3. Rodar testes unitários e de integração ponta a ponta
python -m unittest discover -s tests -v
```

### Executores `.bat` para Agendador de Tarefas (Windows)
```cmd
python scripts/generate_bats.py
bats\run_pipeline.bat P01
```
