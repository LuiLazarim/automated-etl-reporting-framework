"""Vectorized pandas/NumPy business classifiers and schema validation helpers."""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


def validate_columns(df: pd.DataFrame, required_columns: Iterable[str]) -> None:
    """Fail fast with a descriptive KeyError if expected contract columns are missing."""
    missing = sorted(set(required_columns) - set(df.columns))
    if missing:
        raise KeyError(f"Missing required DataFrame column(s): {missing}")


class AcademicTransformer:
    """Vectorized business rules for higher-education enrollment analytics."""

    _MODALITY_PREFIX = {
        "P": "On-Campus",
        "O": "Online",
        "H": "Hybrid",
        "G": "Graduate",
    }

    _DEGREE_SUFFIX = {
        "Bachelor": "B",
        "Licentiate": "L",
        "Technologist": "T",
        "Graduate": "G",
    }

    @classmethod
    def derive_modality(cls, df: pd.DataFrame, term_col: str = "term_code") -> pd.Series:
        validate_columns(df, [term_col])
        prefix = df[term_col].astype(str).str.strip().str[:1].str.upper()
        return prefix.map(cls._MODALITY_PREFIX).fillna("Other")

    @classmethod
    def normalize_program_code(
        cls,
        df: pd.DataFrame,
        code_col: str = "program_code",
        degree_col: str = "degree_type",
    ) -> pd.Series:
        validate_columns(df, [code_col, degree_col])
        suffix = df[degree_col].map(cls._DEGREE_SUFFIX).fillna("X")
        clean_code = df[code_col].fillna("UNKNOWN").astype(str).str.upper().str.strip()
        return clean_code + "_" + suffix

    @classmethod
    def build_offer_sku(
        cls,
        df: pd.DataFrame,
        campus_col: str = "campus",
        modality_col: str = "modality",
        shift_col: str = "shift",
        norm_code_col: str = "program_code_norm",
    ) -> pd.Series:
        validate_columns(df, [campus_col, modality_col, shift_col, norm_code_col])
        return (
            df[campus_col].fillna("NA").astype(str).str[:3].str.upper()
            + "-"
            + df[modality_col].fillna("NA").astype(str).str[:3].str.upper()
            + "-"
            + df[shift_col].fillna("NA").astype(str).str[:3].str.upper()
            + "-"
            + df[norm_code_col].astype(str)
        )

    @classmethod
    def classify_active_status(cls, df: pd.DataFrame, status_col: str = "enrollment_status") -> pd.Series:
        validate_columns(df, [status_col])
        active_values = {"Active", "Confirmed", "Re-Enrolled"}
        return pd.Series(
            np.where(df[status_col].isin(active_values), "Active", "Inactive"),
            index=df.index,
        )


class FinancialTransformer:
    """Vectorized business rules for tuition receivables and delinquency aging."""

    @staticmethod
    def classify_aging_bucket(
        df: pd.DataFrame,
        reference_date: pd.Timestamp,
        due_date_col: str = "due_date",
        status_col: str = "payment_status",
    ) -> pd.DataFrame:
        validate_columns(df, [due_date_col, status_col])
        out = df.copy()
        due_dt = pd.to_datetime(out[due_date_col], errors="coerce")
        days_past_due = (reference_date - due_dt).dt.days.fillna(0).astype(int)

        is_paid = out[status_col].eq("Paid")
        conditions = [
            is_paid,
            days_past_due <= 0,
            days_past_due <= 30,
            days_past_due <= 60,
            days_past_due <= 90,
        ]
        choices = [
            "Paid",
            "Current (Not Due)",
            "1-30 Days Overdue",
            "31-60 Days Overdue",
            "61-90 Days Overdue",
        ]
        out["days_past_due"] = np.where(is_paid, 0, np.maximum(days_past_due, 0))
        out["aging_bucket"] = np.select(conditions, choices, default="90+ Days Overdue")
        return out

    @staticmethod
    def calculate_discount_rate(
        df: pd.DataFrame,
        gross_col: str = "gross_amount",
        discount_col: str = "scholarship_discount",
    ) -> pd.Series:
        validate_columns(df, [gross_col, discount_col])
        gross = df[gross_col].replace(0, np.nan)
        return (df[discount_col] / gross).fillna(0.0).round(4)
