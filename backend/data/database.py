"""Database abstraction layer (SQLite for local dev, designed for PostgreSQL portability)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from backend.config import get_settings


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS merchants (
    merchant_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    city TEXT NOT NULL,
    gross_margin_rate REAL NOT NULL,
    refund_processing_fee REAL NOT NULL,
    description TEXT NOT NULL,
    is_synthetic INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id TEXT PRIMARY KEY,
    merchant_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    merchant_category TEXT NOT NULL,
    payment_method TEXT NOT NULL,
    transaction_amount REAL NOT NULL,
    checkout_attempted INTEGER NOT NULL,
    payment_success INTEGER NOT NULL,
    payment_failure_reason TEXT,
    customer_segment TEXT NOT NULL,
    offer_applied TEXT NOT NULL,
    discount_amount REAL NOT NULL,
    applicable_payment_cost REAL NOT NULL,
    refund_status TEXT NOT NULL,
    order_completed INTEGER NOT NULL,
    device_type TEXT NOT NULL,
    experiment_group TEXT NOT NULL DEFAULT 'unassigned',
    is_synthetic INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (merchant_id) REFERENCES merchants(merchant_id)
);

CREATE INDEX IF NOT EXISTS idx_tx_merchant_ts ON transactions (merchant_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_tx_merchant_method ON transactions (merchant_id, payment_method);
CREATE INDEX IF NOT EXISTS idx_tx_merchant_seg ON transactions (merchant_id, customer_segment);

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id TEXT PRIMARY KEY,
    merchant_id TEXT NOT NULL,
    opportunity_id TEXT,
    name TEXT NOT NULL,
    hypothesis TEXT NOT NULL,
    intervention_type TEXT NOT NULL,
    target_segment TEXT NOT NULL,
    min_amount REAL NOT NULL,
    max_amount REAL NOT NULL,
    treatment_allocation_pct REAL NOT NULL,
    primary_metric TEXT NOT NULL,
    guardrail_metrics_json TEXT NOT NULL,
    sample_size INTEGER NOT NULL,
    random_seed INTEGER NOT NULL,
    simulated_uplift_pp REAL,
    offer_cost_per_treated_order REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    started_at TEXT,
    completed_at TEXT,
    progress_pct REAL NOT NULL DEFAULT 0.0,
    report_json TEXT,
    FOREIGN KEY (merchant_id) REFERENCES merchants(merchant_id)
);

CREATE TABLE IF NOT EXISTS experiment_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment_id TEXT NOT NULL,
    transaction_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    assigned_group TEXT NOT NULL,
    baseline_amount REAL NOT NULL,
    payment_method TEXT NOT NULL,
    payment_success INTEGER NOT NULL,
    order_completed INTEGER NOT NULL,
    refund_status TEXT NOT NULL,
    applicable_payment_cost REAL NOT NULL,
    offer_cost REAL NOT NULL,
    net_contribution REAL NOT NULL,
    FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id)
);

CREATE INDEX IF NOT EXISTS idx_exp_assign_exp ON experiment_assignments (experiment_id);
"""


class DatabaseManager:
    """Thin SQLite repository wrapper structured so a PostgreSQL adapter can swap in cleanly."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        settings = get_settings()
        self.db_path = db_path or settings.sqlite_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connection() as conn:
            conn.executescript(SCHEMA_SQL)

    def has_data(self) -> bool:
        with self.connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM transactions").fetchone()
            return bool(row and row["cnt"] > 0)

    def clear_all_data(self) -> None:
        with self.connection() as conn:
            conn.execute("DELETE FROM experiment_assignments")
            conn.execute("DELETE FROM experiments")
            conn.execute("DELETE FROM transactions")
            conn.execute("DELETE FROM merchants")

    def insert_merchants(self, merchants: List[Dict[str, Any]]) -> None:
        with self.connection() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO merchants (
                    merchant_id, name, category, city, gross_margin_rate,
                    refund_processing_fee, description, is_synthetic
                ) VALUES (
                    :merchant_id, :name, :category, :city, :gross_margin_rate,
                    :refund_processing_fee, :description, :is_synthetic
                )
                """,
                merchants,
            )

    def insert_transactions(self, rows: List[Dict[str, Any]]) -> None:
        with self.connection() as conn:
            conn.executemany(
                """
                INSERT INTO transactions (
                    transaction_id, merchant_id, customer_id, timestamp,
                    merchant_category, payment_method, transaction_amount,
                    checkout_attempted, payment_success, payment_failure_reason,
                    customer_segment, offer_applied, discount_amount,
                    applicable_payment_cost, refund_status, order_completed,
                    device_type, experiment_group, is_synthetic
                ) VALUES (
                    :transaction_id, :merchant_id, :customer_id, :timestamp,
                    :merchant_category, :payment_method, :transaction_amount,
                    :checkout_attempted, :payment_success, :payment_failure_reason,
                    :customer_segment, :offer_applied, :discount_amount,
                    :applicable_payment_cost, :refund_status, :order_completed,
                    :device_type, :experiment_group, :is_synthetic
                )
                """,
                rows,
            )

    def fetch_merchants(self) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT m.*, COUNT(t.transaction_id) AS total_attempts
                FROM merchants m
                LEFT JOIN transactions t ON m.merchant_id = t.merchant_id
                GROUP BY m.merchant_id
                ORDER BY
                    CASE m.category
                        WHEN 'electronics' THEN 1
                        WHEN 'fashion' THEN 2
                        ELSE 3
                    END
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def fetch_merchant(self, merchant_id: str) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT m.*, COUNT(t.transaction_id) AS total_attempts
                FROM merchants m
                LEFT JOIN transactions t ON m.merchant_id = t.merchant_id
                WHERE m.merchant_id = ?
                GROUP BY m.merchant_id
                """,
                (merchant_id,),
            ).fetchone()
            return dict(row) if row else None

    def fetch_transactions(
        self,
        merchant_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        category: Optional[str] = None,
        payment_method: Optional[str] = None,
        min_amount: Optional[float] = None,
        max_amount: Optional[float] = None,
        customer_segment: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        clauses = ["merchant_id = ?"]
        params: List[Any] = [merchant_id]
        if start_date:
            clauses.append("substr(timestamp, 1, 10) >= ?")
            params.append(start_date[:10])
        if end_date:
            clauses.append("substr(timestamp, 1, 10) <= ?")
            params.append(end_date[:10])
        if category and category != "All":
            clauses.append("merchant_category = ?")
            params.append(category)
        if payment_method and payment_method != "All":
            clauses.append("payment_method = ?")
            params.append(payment_method)
        if min_amount is not None:
            clauses.append("transaction_amount >= ?")
            params.append(float(min_amount))
        if max_amount is not None:
            clauses.append("transaction_amount <= ?")
            params.append(float(max_amount))
        if customer_segment and customer_segment != "All":
            clauses.append("customer_segment = ?")
            params.append(customer_segment)

        sql = f"SELECT * FROM transactions WHERE {' AND '.join(clauses)} ORDER BY timestamp ASC"
        with self.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def save_experiment(self, exp: Dict[str, Any]) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO experiments (
                    experiment_id, merchant_id, opportunity_id, name, hypothesis,
                    intervention_type, target_segment, min_amount, max_amount,
                    treatment_allocation_pct, primary_metric, guardrail_metrics_json,
                    sample_size, random_seed, simulated_uplift_pp,
                    offer_cost_per_treated_order, status, created_at, started_at,
                    completed_at, progress_pct, report_json
                ) VALUES (
                    :experiment_id, :merchant_id, :opportunity_id, :name, :hypothesis,
                    :intervention_type, :target_segment, :min_amount, :max_amount,
                    :treatment_allocation_pct, :primary_metric, :guardrail_metrics_json,
                    :sample_size, :random_seed, :simulated_uplift_pp,
                    :offer_cost_per_treated_order, :status, :created_at, :started_at,
                    :completed_at, :progress_pct, :report_json
                )
                """,
                exp,
            )

    def fetch_experiments(self, merchant_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            if merchant_id:
                rows = conn.execute(
                    "SELECT * FROM experiments WHERE merchant_id = ? ORDER BY created_at DESC",
                    (merchant_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM experiments ORDER BY created_at DESC"
                ).fetchall()
            return [self._deserialize_experiment(dict(r)) for r in rows]

    def fetch_experiment(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM experiments WHERE experiment_id = ?",
                (experiment_id,),
            ).fetchone()
            return self._deserialize_experiment(dict(row)) if row else None

    def replace_experiment_assignments(
        self, experiment_id: str, assignments: List[Dict[str, Any]]
    ) -> None:
        with self.connection() as conn:
            conn.execute(
                "DELETE FROM experiment_assignments WHERE experiment_id = ?",
                (experiment_id,),
            )
            conn.executemany(
                """
                INSERT INTO experiment_assignments (
                    experiment_id, transaction_id, customer_id, assigned_group,
                    baseline_amount, payment_method, payment_success,
                    order_completed, refund_status, applicable_payment_cost,
                    offer_cost, net_contribution
                ) VALUES (
                    :experiment_id, :transaction_id, :customer_id, :assigned_group,
                    :baseline_amount, :payment_method, :payment_success,
                    :order_completed, :refund_status, :applicable_payment_cost,
                    :offer_cost, :net_contribution
                )
                """,
                assignments,
            )

    def fetch_experiment_assignments(self, experiment_id: str) -> List[Dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM experiment_assignments WHERE experiment_id = ?",
                (experiment_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def _deserialize_experiment(row: Dict[str, Any]) -> Dict[str, Any]:
        row["guardrail_metrics"] = json.loads(row.pop("guardrail_metrics_json", "[]"))
        report_raw = row.pop("report_json", None)
        row["report"] = json.loads(report_raw) if report_raw else None
        return row
