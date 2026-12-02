"""Unit and end-to-end integration tests for automated-etl-reporting-framework."""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import seed_warehouse
from etl_framework import AcademicTransformer, DataQualityChecker, FinancialTransformer, WarehouseClient
from pipelines import P01_enrollments_report, P02_financial_receivables, P03_service_sla_monitor


class TestTransformersAndQuality(unittest.TestCase):
    def test_academic_transformers_vectorized_rules(self) -> None:
        df = pd.DataFrame(
            {
                "term_code": ["P2026_1", "O2026_1", "H2026_1", "G2026_1"],
                "program_code": ["cs101", "ds201", "ed401", "mb601"],
                "degree_type": ["Bachelor", "Technologist", "Licentiate", "Graduate"],
                "campus": ["Central", "Online Hub", "North", "West"],
                "shift": ["Evening", "Flexible", "Morning", "Evening"],
                "enrollment_status": ["Active", "Confirmed", "Cancelled", "Re-Enrolled"],
            }
        )
        df["modality"] = AcademicTransformer.derive_modality(df)
        df["program_code_norm"] = AcademicTransformer.normalize_program_code(df)
        df["offer_sku"] = AcademicTransformer.build_offer_sku(df)
        df["status_group"] = AcademicTransformer.classify_active_status(df)

        self.assertEqual(df["modality"].tolist(), ["On-Campus", "Online", "Hybrid", "Graduate"])
        self.assertEqual(df["program_code_norm"].tolist(), ["CS101_B", "DS201_T", "ED401_L", "MB601_G"])
        self.assertEqual(df["offer_sku"].iloc[0], "CEN-ON--EVE-CS101_B")
        self.assertEqual(df["status_group"].tolist(), ["Active", "Active", "Inactive", "Active"])

    def test_financial_aging_buckets(self) -> None:
        df = pd.DataFrame(
            {
                "due_date": ["2026-06-01", "2026-04-01", "2026-07-01", "2026-01-01"],
                "payment_status": ["Open", "Open", "Open", "Paid"],
                "gross_amount": [1000.0, 1000.0, 1000.0, 1000.0],
                "scholarship_discount": [200.0, 0.0, 100.0, 500.0],
            }
        )
        out = FinancialTransformer.classify_aging_bucket(df, reference_date=pd.Timestamp("2026-06-15"))
        rates = FinancialTransformer.calculate_discount_rate(df)

        self.assertEqual(
            out["aging_bucket"].tolist(),
            ["1-30 Days Overdue", "61-90 Days Overdue", "Current (Not Due)", "Paid"],
        )
        self.assertEqual(rates.tolist(), [0.2, 0.0, 0.1, 0.5])

    def test_data_quality_checker_detects_nulls_duplicates_and_negatives(self) -> None:
        df = pd.DataFrame(
            {
                "id": [1, 1, 2],
                "code": ["A", None, "B"],
                "amount": [100.0, -5.0, 50.0],
            }
        )
        report = (
            DataQualityChecker("sample", df)
            .check_not_null(["code"])
            .check_unique(["id"])
            .check_non_negative(["amount"])
            .report
        )
        self.assertFalse(report.is_clean)
        self.assertEqual(report.total_issues, 4)  # 1 null + 2 dup rows + 1 negative


class TestEndToEndPipelines(unittest.TestCase):
    def test_all_three_pipelines_end_to_end_and_audit_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = seed_warehouse.seed(db_path=tmp_dir / "warehouse.db", num_students=60)
            out_dir = tmp_dir / "outputs"

            res1 = P01_enrollments_report.run(db_path=db_path, output_dir=out_dir)
            res2 = P02_financial_receivables.run(db_path=db_path, output_dir=out_dir)
            res3 = P03_service_sla_monitor.run(db_path=db_path, output_dir=out_dir)

            for res in (res1, res2, res3):
                self.assertTrue(res["excel"].is_file())
                self.assertTrue(res["html"].is_file())

            wh = WarehouseClient(db_path=db_path)
            with wh.connect() as conn:
                logs = pd.read_sql_query("SELECT * FROM etl_execution_logs ORDER BY log_id", conn)

            self.assertEqual(logs["pipeline_code"].tolist(), ["P01", "P02", "P03"])
            self.assertTrue((logs["status"] == "SUCCESS").all())
            self.assertGreater(int(logs["rows_processed"].iloc[0]), 0)
            # P01 must catch the synthetic missing-program anomalies injected by seed_warehouse
            self.assertGreater(int(logs["quality_issues"].iloc[0]), 0)

    def test_failed_pipeline_records_failure_in_audit_table(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "empty.db"
            wh = WarehouseClient(db_path=db_path)
            with self.assertRaises(Exception):
                P01_enrollments_report.run(db_path=db_path, output_dir=Path(tmp) / "out")

            with wh.connect() as conn:
                logs = pd.read_sql_query("SELECT * FROM etl_execution_logs", conn)
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs["status"].iloc[0], "FAILED")
            self.assertTrue(bool(logs["error_message"].iloc[0]))


if __name__ == "__main__":
    unittest.main()
