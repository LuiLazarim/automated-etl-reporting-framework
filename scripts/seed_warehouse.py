"""
Deterministic synthetic data warehouse generator (SQLite).

Populates 100% synthetic higher-education & operations tables so anyone can clone
and run every pipeline locally in seconds without external database credentials.
Also injects a small number of realistic anomalies to exercise the Data Quality engine.
"""

from __future__ import annotations

import random
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "warehouse.db"


def seed(db_path: Path = DEFAULT_DB_PATH, num_students: int = 250) -> Path:
    rng = random.Random(42)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    programs = [
        ("CS101", "Computer Science", "Bachelor", 980.0),
        ("DS201", "Data Science", "Technologist", 720.0),
        ("BA301", "Business Administration", "Bachelor", 850.0),
        ("ED401", "Physical Education", "Licentiate", 690.0),
        ("NU501", "Nursing", "Bachelor", 1120.0),
        ("MB601", "Analytics MBA", "Graduate", 1290.0),
    ]
    campuses = ["Central", "North", "West", "Online Hub"]
    terms = ["P2026_1", "O2026_1", "H2026_1", "G2026_1"]
    shifts = ["Morning", "Evening", "Flexible"]
    channels = ["Direct Web", "Partner Network", "Referral", "Transfer"]
    statuses = ["Active", "Active", "Active", "Confirmed", "Re-Enrolled", "Cancelled", "Deferred"]
    departments = ["Academic Registry", "Student Finance", "Curriculum Review", "Support Desk"]
    categories = ["Transcript Request", "Tuition Renegotiation", "Credit Transfer", "Enrollment Hold"]
    priorities = ["Low", "Medium", "High"]

    with closing(sqlite3.connect(db_path)) as conn:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE programs (
                program_code TEXT PRIMARY KEY,
                program_name TEXT NOT NULL,
                degree_type TEXT NOT NULL,
                monthly_tuition REAL NOT NULL
            );

            CREATE TABLE enrollments (
                enrollment_id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                program_code TEXT,
                term_code TEXT NOT NULL,
                campus TEXT NOT NULL,
                shift TEXT NOT NULL,
                entry_channel TEXT NOT NULL,
                student_type TEXT NOT NULL,
                enrollment_status TEXT NOT NULL,
                enrollment_date TEXT NOT NULL
            );

            CREATE TABLE receivables (
                invoice_id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                program_code TEXT NOT NULL,
                due_date TEXT NOT NULL,
                payment_date TEXT,
                gross_amount REAL NOT NULL,
                scholarship_discount REAL NOT NULL,
                net_amount REAL NOT NULL,
                payment_method TEXT NOT NULL,
                payment_status TEXT NOT NULL
            );

            CREATE TABLE service_tickets (
                ticket_id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                category TEXT NOT NULL,
                department TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL,
                opened_at TEXT NOT NULL,
                closed_at TEXT,
                sla_business_days INTEGER NOT NULL
            );
            """
        )

        cur.executemany("INSERT INTO programs VALUES (?, ?, ?, ?)", programs)

        base_date = date(2026, 1, 10)
        enrollments_rows = []
        receivables_rows = []
        ticket_rows = []

        for idx in range(1, num_students + 1):
            student_id = f"STU-{idx:05d}"
            prog_code, _, _, tuition = rng.choice(programs)
            term = rng.choice(terms)
            campus = "Online Hub" if term.startswith("O") else rng.choice(campuses[:3])
            shift = "Flexible" if term.startswith("O") else rng.choice(shifts[:2])
            enroll_date = base_date + timedelta(days=rng.randint(0, 120))

            # Inject 2 synthetic missing-program anomalies for data quality demonstration
            row_prog = None if idx in (17, 142) else prog_code
            enrollments_rows.append(
                (
                    f"ENR-{idx:05d}",
                    student_id,
                    row_prog,
                    term,
                    campus,
                    shift,
                    rng.choice(channels),
                    rng.choice(["New", "Returning"]),
                    rng.choice(statuses),
                    enroll_date.isoformat(),
                )
            )

            # Generate 2 invoices per student
            for m in range(1, 3):
                due = date(2026, m + 1, 10) + timedelta(days=rng.randint(0, 60))
                disc_pct = rng.choice([0.0, 0.1, 0.2, 0.35, 0.5])
                discount = round(tuition * disc_pct, 2)
                net = round(tuition - discount, 2)
                is_paid = rng.random() < 0.68
                pay_date = (due - timedelta(days=rng.randint(0, 5))).isoformat() if is_paid else None
                pay_status = "Paid" if is_paid else "Open"
                receivables_rows.append(
                    (
                        f"INV-{idx:05d}-{m}",
                        student_id,
                        prog_code,
                        due.isoformat(),
                        pay_date,
                        tuition,
                        discount,
                        net,
                        rng.choice(["PIX", "Bank Slip", "Credit Card"]),
                        pay_status,
                    )
                )

            # Generate service tickets for ~60% of students
            if rng.random() < 0.60:
                opened = date(2026, 4, 1) + timedelta(days=rng.randint(0, 70))
                sla_days = rng.choice([3, 5, 7, 10])
                is_closed = rng.random() < 0.55
                closed = (opened + timedelta(days=rng.randint(1, 18))).isoformat() if is_closed else None
                ticket_rows.append(
                    (
                        f"TKT-{idx:05d}",
                        student_id,
                        rng.choice(categories),
                        rng.choice(departments),
                        rng.choice(priorities),
                        "Closed" if is_closed else "Open",
                        opened.isoformat(),
                        closed,
                        sla_days,
                    )
                )

        cur.executemany("INSERT INTO enrollments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", enrollments_rows)
        cur.executemany("INSERT INTO receivables VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", receivables_rows)
        cur.executemany("INSERT INTO service_tickets VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", ticket_rows)
        conn.commit()

    print(
        f"Seeded synthetic warehouse at {db_path} | "
        f"enrollments={len(enrollments_rows)}, receivables={len(receivables_rows)}, tickets={len(ticket_rows)}"
    )
    return db_path


if __name__ == "__main__":
    seed()
