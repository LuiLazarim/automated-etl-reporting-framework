"""Automated DataFrame quality diagnostics and anomaly reporting."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import pandas as pd


@dataclass
class QualityReport:
    """Structured summary of data quality checks performed on a DataFrame."""

    dataset_name: str
    total_rows: int
    issues: list[dict[str, object]] = field(default_factory=list)

    @property
    def total_issues(self) -> int:
        return sum(int(item["affected_rows"]) for item in self.issues)

    @property
    def is_clean(self) -> bool:
        return len(self.issues) == 0

    def to_dataframe(self) -> pd.DataFrame:
        if not self.issues:
            return pd.DataFrame(
                [{"dataset": self.dataset_name, "rule": "ALL_CHECKS_PASSED", "affected_rows": 0, "severity": "OK"}]
            )
        return pd.DataFrame(self.issues)


class DataQualityChecker:
    """Runs declarative data quality assertions without silently swallowing anomalies."""

    def __init__(self, dataset_name: str, df: pd.DataFrame) -> None:
        self.dataset_name = dataset_name
        self.df = df
        self.report = QualityReport(dataset_name=dataset_name, total_rows=len(df))

    def check_not_null(self, columns: Iterable[str], severity: str = "ERROR") -> "DataQualityChecker":
        for col in columns:
            if col not in self.df.columns:
                self.report.issues.append(
                    {
                        "dataset": self.dataset_name,
                        "rule": f"missing_column:{col}",
                        "affected_rows": len(self.df),
                        "severity": "CRITICAL",
                    }
                )
                continue
            null_count = int(self.df[col].isna().sum())
            if null_count > 0:
                self.report.issues.append(
                    {
                        "dataset": self.dataset_name,
                        "rule": f"null_values:{col}",
                        "affected_rows": null_count,
                        "severity": severity,
                    }
                )
        return self

    def check_unique(self, columns: list[str], severity: str = "ERROR") -> "DataQualityChecker":
        dup_count = int(self.df.duplicated(subset=columns, keep=False).sum())
        if dup_count > 0:
            self.report.issues.append(
                {
                    "dataset": self.dataset_name,
                    "rule": f"duplicate_key:{'+'.join(columns)}",
                    "affected_rows": dup_count,
                    "severity": severity,
                }
            )
        return self

    def check_non_negative(self, columns: Iterable[str], severity: str = "WARNING") -> "DataQualityChecker":
        for col in columns:
            if col in self.df.columns:
                neg_count = int((pd.to_numeric(self.df[col], errors="coerce") < 0).sum())
                if neg_count > 0:
                    self.report.issues.append(
                        {
                            "dataset": self.dataset_name,
                            "rule": f"negative_value:{col}",
                            "affected_rows": neg_count,
                            "severity": severity,
                        }
                    )
        return self
