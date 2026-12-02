"""P01 — Student Enrollments Analytics & Executive Report Pipeline."""

from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from etl_framework import (
    AcademicTransformer,
    DataQualityChecker,
    PipelineRun,
    WarehouseClient,
    export_excel_workbook,
    render_html_report,
)


def run(db_path: str | Path | None = None, output_dir: str | Path | None = None) -> dict[str, Path]:
    warehouse = WarehouseClient(db_path=db_path)
    out_root = Path(output_dir or os.getenv("OUTPUT_DIR") or (PROJECT_ROOT / "outputs"))

    with PipelineRun("P01", warehouse) as ctx:
        df = warehouse.query_file("enrollments_summary.sql")

        # 1. Vectorized business rules
        df["modality"] = AcademicTransformer.derive_modality(df)
        df["program_code_norm"] = AcademicTransformer.normalize_program_code(df)
        df["offer_sku"] = AcademicTransformer.build_offer_sku(df)
        df["status_group"] = AcademicTransformer.classify_active_status(df)

        # 2. Data quality diagnostics
        dq = (
            DataQualityChecker("enrollments", df)
            .check_not_null(["enrollment_id", "student_id", "program_code", "monthly_tuition"])
            .check_unique(["enrollment_id"])
            .check_non_negative(["monthly_tuition"])
            .report
        )

        ctx.rows_processed = len(df)
        ctx.quality_issues = dq.total_issues

        # 3. Analytical aggregations
        by_modality = (
            df.groupby(["modality", "status_group"], as_index=False)
            .agg(enrollments=("enrollment_id", "count"), avg_tuition=("monthly_tuition", "mean"))
            .round({"avg_tuition": 2})
        )
        by_campus = (
            df.groupby("campus", as_index=False)
            .agg(total=("enrollment_id", "count"), active=("status_group", lambda s: (s == "Active").sum()))
        )
        by_campus["active_rate_pct"] = (by_campus["active"] / by_campus["total"] * 100).round(1)

        # 4. Deliver outputs (Excel workbook + HTML executive report)
        excel_path = export_excel_workbook(
            {
                "Summary_Modality": by_modality,
                "Summary_Campus": by_campus,
                "Enrollments_Detail": df,
                "Data_Quality": dq.to_dataframe(),
            },
            out_root / "P01_enrollments_report.xlsx",
        )

        active_count = int((df["status_group"] == "Active").sum())
        html_path = render_html_report(
            title="P01 — Enrollments Executive Report",
            subtitle="Automated extraction, vectorized classification, and data quality summary",
            kpis={
                "Total Enrollments": f"{len(df):,}",
                "Active Students": f"{active_count:,}",
                "Active Rate": f"{(active_count / max(len(df), 1) * 100):.1f}%",
                "Quality Flags": str(dq.total_issues),
            },
            tables={
                "Breakdown by Modality & Status": by_modality,
                "Campus Retention Snapshot": by_campus,
                "Data Quality Diagnostics": dq.to_dataframe(),
            },
            output_path=out_root / "P01_enrollments_report.html",
        )

        return {"excel": excel_path, "html": html_path}


if __name__ == "__main__":
    outputs = run()
    print(f"Generated outputs: {outputs}")
