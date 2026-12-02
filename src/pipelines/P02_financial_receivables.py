"""P02 — Financial Receivables & Delinquency Aging Pipeline."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from etl_framework import (
    DataQualityChecker,
    FinancialTransformer,
    PipelineRun,
    WarehouseClient,
    export_excel_workbook,
    render_html_report,
)


def run(db_path: str | Path | None = None, output_dir: str | Path | None = None) -> dict[str, Path]:
    warehouse = WarehouseClient(db_path=db_path)
    out_root = Path(output_dir or os.getenv("OUTPUT_DIR") or (PROJECT_ROOT / "outputs"))

    with PipelineRun("P02", warehouse) as ctx:
        df = warehouse.query_file("financial_receivables.sql")

        reference_date = pd.Timestamp("2026-06-15")
        df = FinancialTransformer.classify_aging_bucket(df, reference_date=reference_date)
        df["discount_rate"] = FinancialTransformer.calculate_discount_rate(df)

        dq = (
            DataQualityChecker("receivables", df)
            .check_not_null(["invoice_id", "student_id", "due_date", "net_amount"])
            .check_unique(["invoice_id"])
            .check_non_negative(["gross_amount", "scholarship_discount", "net_amount"])
            .report
        )

        ctx.rows_processed = len(df)
        ctx.quality_issues = dq.total_issues

        aging_summary = (
            df.groupby("aging_bucket", as_index=False)
            .agg(
                invoices=("invoice_id", "count"),
                gross_total=("gross_amount", "sum"),
                net_total=("net_amount", "sum"),
            )
            .round(2)
        )

        overdue_mask = df["aging_bucket"].str.contains("Overdue", na=False)
        overdue_total = float(df.loc[overdue_mask, "net_amount"].sum())
        net_total = float(df["net_amount"].sum())
        delinquency_rate = (overdue_total / max(net_total, 1.0)) * 100

        excel_path = export_excel_workbook(
            {
                "Aging_Summary": aging_summary,
                "Receivables_Detail": df,
                "Data_Quality": dq.to_dataframe(),
            },
            out_root / "P02_financial_receivables.xlsx",
        )

        html_path = render_html_report(
            title="P02 — Financial Receivables & Aging Snapshot",
            subtitle=f"Reference cutoff date: {reference_date.strftime('%Y-%m-%d')}",
            kpis={
                "Total Invoices": f"{len(df):,}",
                "Total Net Billed": f"${net_total:,.2f}",
                "Overdue Balance": f"${overdue_total:,.2f}",
                "Delinquency Rate": f"{delinquency_rate:.1f}%",
            },
            tables={
                "Aging Buckets": aging_summary,
                "Data Quality Diagnostics": dq.to_dataframe(),
            },
            output_path=out_root / "P02_financial_receivables.html",
        )

        return {"excel": excel_path, "html": html_path}


if __name__ == "__main__":
    outputs = run()
    print(f"Generated outputs: {outputs}")
