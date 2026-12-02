"""P03 — Student Service Tickets & Business-Day SLA Monitor Pipeline."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from etl_framework import (
    DataQualityChecker,
    PipelineRun,
    WarehouseClient,
    export_excel_workbook,
    render_html_report,
)


def _business_days_between(start_series: pd.Series, end_series: pd.Series) -> pd.Series:
    starts = pd.to_datetime(start_series).values.astype("datetime64[D]")
    ends = pd.to_datetime(end_series).values.astype("datetime64[D]")
    return pd.Series(np.busday_count(starts, ends), index=start_series.index)


def run(db_path: str | Path | None = None, output_dir: str | Path | None = None) -> dict[str, Path]:
    warehouse = WarehouseClient(db_path=db_path)
    out_root = Path(output_dir or os.getenv("OUTPUT_DIR") or (PROJECT_ROOT / "outputs"))

    with PipelineRun("P03", warehouse) as ctx:
        df = warehouse.query_file("service_tickets_sla.sql")

        reference_date = pd.Timestamp("2026-06-15")
        effective_end = pd.to_datetime(df["closed_at"], errors="coerce").fillna(reference_date)
        df["elapsed_business_days"] = _business_days_between(df["opened_at"], effective_end).clip(lower=0)
        df["sla_status"] = np.where(
            df["elapsed_business_days"] > df["sla_business_days"],
            "Breached",
            "Within SLA",
        )

        dq = (
            DataQualityChecker("service_tickets", df)
            .check_not_null(["ticket_id", "department", "opened_at", "sla_business_days"])
            .check_unique(["ticket_id"])
            .check_non_negative(["sla_business_days"])
            .report
        )

        ctx.rows_processed = len(df)
        ctx.quality_issues = dq.total_issues

        dept_summary = (
            df.groupby(["department", "sla_status"], as_index=False)
            .agg(tickets=("ticket_id", "count"), avg_days=("elapsed_business_days", "mean"))
            .round({"avg_days": 1})
        )

        open_breached = df[(df["status"] == "Open") & (df["sla_status"] == "Breached")]

        excel_path = export_excel_workbook(
            {
                "Department_SLA": dept_summary,
                "Open_Breached_Alerts": open_breached,
                "All_Tickets": df,
                "Data_Quality": dq.to_dataframe(),
            },
            out_root / "P03_service_sla_monitor.xlsx",
        )

        breach_rate = (df["sla_status"].eq("Breached").sum() / max(len(df), 1)) * 100
        html_path = render_html_report(
            title="P03 — Service Desk SLA Monitor",
            subtitle=f"Business-day SLA compliance report (cutoff: {reference_date.strftime('%Y-%m-%d')})",
            kpis={
                "Total Tickets": f"{len(df):,}",
                "Open & Breached": f"{len(open_breached):,}",
                "Overall Breach Rate": f"{breach_rate:.1f}%",
                "Quality Flags": str(dq.total_issues),
            },
            tables={
                "SLA Performance by Department": dept_summary,
                "Top 10 Open Overdue Tickets": open_breached.head(10)[
                    ["ticket_id", "department", "category", "priority", "opened_at", "elapsed_business_days", "sla_business_days"]
                ],
            },
            output_path=out_root / "P03_service_sla_monitor.html",
        )

        return {"excel": excel_path, "html": html_path}


if __name__ == "__main__":
    outputs = run()
    print(f"Generated outputs: {outputs}")
