"""Deterministic analytics service for Module A (Merchant Intelligence Dashboard)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import pandas as pd

from backend.data.database import DatabaseManager
from backend.data.generator import compute_transaction_contribution
from backend.models.schemas import (
    DailyTrendPoint,
    DashboardResponse,
    FailureReasonMetric,
    KPIOverview,
    MerchantProfile,
    PaymentMethodMetric,
    SegmentMetric,
)


def _enrich_dataframe(rows: List[Dict[str, Any]], merchant: Dict[str, Any]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    margin = float(merchant["gross_margin_rate"])
    refund_fee = float(merchant["refund_processing_fee"])
    df["date"] = df["timestamp"].str.slice(0, 10)
    df["is_refunded"] = df["refund_status"].isin(["refunded", "partial_refund"]).astype(int)
    df["net_contribution"] = [
        compute_transaction_contribution(
            float(amt),
            int(comp),
            str(ref),
            float(disc),
            float(cost),
            margin,
            refund_fee,
        )
        for amt, comp, ref, disc, cost in zip(
            df["transaction_amount"],
            df["order_completed"],
            df["refund_status"],
            df["discount_amount"],
            df["applicable_payment_cost"],
        )
    ]
    return df


def build_dashboard(
    db: DatabaseManager,
    merchant_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    category: Optional[str] = None,
    payment_method: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    customer_segment: Optional[str] = None,
) -> DashboardResponse:
    merchant_row = db.fetch_merchant(merchant_id)
    if not merchant_row:
        raise ValueError(f"Merchant '{merchant_id}' not found")

    # Fetch unfiltered merchant data for filter option lists and date bounds
    all_rows = db.fetch_transactions(merchant_id=merchant_id)
    all_df = pd.DataFrame(all_rows) if all_rows else pd.DataFrame()
    available_segments = sorted(all_df["customer_segment"].unique().tolist()) if not all_df.empty else []
    available_methods = sorted(all_df["payment_method"].unique().tolist()) if not all_df.empty else []
    date_bounds = {
        "min_date": str(all_df["timestamp"].min())[:10] if not all_df.empty else "",
        "max_date": str(all_df["timestamp"].max())[:10] if not all_df.empty else "",
    }

    filtered_rows = db.fetch_transactions(
        merchant_id=merchant_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        payment_method=payment_method,
        min_amount=min_amount,
        max_amount=max_amount,
        customer_segment=customer_segment,
    )
    df = _enrich_dataframe(filtered_rows, merchant_row)

    merchant_profile = MerchantProfile(
        merchant_id=merchant_row["merchant_id"],
        name=merchant_row["name"],
        category=merchant_row["category"],
        city=merchant_row["city"],
        gross_margin_rate=float(merchant_row["gross_margin_rate"]),
        refund_processing_fee=float(merchant_row["refund_processing_fee"]),
        description=merchant_row["description"],
        total_attempts=int(merchant_row["total_attempts"]),
        is_synthetic=bool(merchant_row["is_synthetic"]),
    )

    if df.empty:
        empty_kpis = KPIOverview(
            total_payment_attempts=0,
            successful_transactions=0,
            failed_transactions=0,
            completed_orders=0,
            checkout_conversion_rate=0.0,
            payment_success_rate=0.0,
            total_transaction_value=0.0,
            average_order_value=0.0,
            refund_rate=0.0,
            refund_count=0,
            total_payment_cost=0.0,
            total_discount_cost=0.0,
            merchant_net_contribution=0.0,
            contribution_margin_pct=0.0,
        )
        return DashboardResponse(
            merchant=merchant_profile,
            kpis=empty_kpis,
            payment_method_metrics=[],
            daily_trends=[],
            failure_reasons=[],
            segment_metrics=[],
            available_segments=available_segments,
            available_payment_methods=available_methods,
            date_bounds=date_bounds,
        )

    attempts = int(len(df))
    successes = int(df["payment_success"].sum())
    failed = attempts - successes
    completed = int(df["order_completed"].sum())
    completed_df = df[df["order_completed"] == 1]

    ttv = float(completed_df["transaction_amount"].sum()) if not completed_df.empty else 0.0
    aov = float(completed_df["transaction_amount"].mean()) if not completed_df.empty else 0.0
    refund_cnt = int(completed_df["is_refunded"].sum()) if not completed_df.empty else 0
    refund_rate = (refund_cnt / completed * 100.0) if completed > 0 else 0.0
    pay_cost = float(df["applicable_payment_cost"].sum())
    disc_cost = float(df["discount_amount"].sum())
    net_contrib = float(df["net_contribution"].sum())
    contrib_pct = (net_contrib / ttv * 100.0) if ttv > 0 else 0.0

    kpis = KPIOverview(
        total_payment_attempts=attempts,
        successful_transactions=successes,
        failed_transactions=failed,
        completed_orders=completed,
        checkout_conversion_rate=round(completed / attempts * 100.0, 2),
        payment_success_rate=round(successes / attempts * 100.0, 2),
        total_transaction_value=round(ttv, 2),
        average_order_value=round(aov, 2),
        refund_rate=round(refund_rate, 2),
        refund_count=refund_cnt,
        total_payment_cost=round(pay_cost, 2),
        total_discount_cost=round(disc_cost, 2),
        merchant_net_contribution=round(net_contrib, 2),
        contribution_margin_pct=round(contrib_pct, 2),
    )

    # Payment method breakdown
    pm_metrics: List[PaymentMethodMetric] = []
    for method, grp in df.groupby("payment_method"):
        m_attempts = int(len(grp))
        m_succ = int(grp["payment_success"].sum())
        m_comp = int(grp["order_completed"].sum())
        m_comp_df = grp[grp["order_completed"] == 1]
        m_ttv = float(m_comp_df["transaction_amount"].sum()) if not m_comp_df.empty else 0.0
        m_atv = float(m_comp_df["transaction_amount"].mean()) if not m_comp_df.empty else 0.0
        m_ref = int(m_comp_df["is_refunded"].sum()) if not m_comp_df.empty else 0
        pm_metrics.append(
            PaymentMethodMetric(
                payment_method=str(method),
                attempts=m_attempts,
                attempt_share_pct=round(m_attempts / attempts * 100.0, 2),
                successful_transactions=m_succ,
                completed_orders=m_comp,
                conversion_rate=round(m_comp / m_attempts * 100.0, 2),
                total_transaction_value=round(m_ttv, 2),
                average_transaction_value=round(m_atv, 2),
                applicable_payment_cost=round(float(grp["applicable_payment_cost"].sum()), 2),
                discount_amount=round(float(grp["discount_amount"].sum()), 2),
                refund_rate=round((m_ref / m_comp * 100.0) if m_comp > 0 else 0.0, 2),
                merchant_contribution=round(float(grp["net_contribution"].sum()), 2),
            )
        )
    pm_metrics.sort(key=lambda x: x.attempts, reverse=True)

    # Daily trends
    daily_trends: List[DailyTrendPoint] = []
    for dt, grp in df.groupby("date"):
        d_att = int(len(grp))
        d_succ = int(grp["payment_success"].sum())
        d_comp = int(grp["order_completed"].sum())
        d_comp_df = grp[grp["order_completed"] == 1]
        d_ttv = float(d_comp_df["transaction_amount"].sum()) if not d_comp_df.empty else 0.0
        daily_trends.append(
            DailyTrendPoint(
                date=str(dt),
                attempts=d_att,
                successful_transactions=d_succ,
                failed_transactions=d_att - d_succ,
                completed_orders=d_comp,
                conversion_rate=round(d_comp / d_att * 100.0, 2),
                transaction_value=round(d_ttv, 2),
                merchant_contribution=round(float(grp["net_contribution"].sum()), 2),
            )
        )
    daily_trends.sort(key=lambda x: x.date)

    # Failure reasons
    failed_df = df[df["payment_failure_reason"].notna()]
    failure_reasons: List[FailureReasonMetric] = []
    total_fail_rows = int(len(failed_df))
    if total_fail_rows > 0:
        for reason, cnt in failed_df["payment_failure_reason"].value_counts().items():
            failure_reasons.append(
                FailureReasonMetric(
                    reason=str(reason),
                    count=int(cnt),
                    share_pct=round(int(cnt) / total_fail_rows * 100.0, 2),
                )
            )

    # Segment metrics
    seg_metrics: List[SegmentMetric] = []
    for seg, grp in df.groupby("customer_segment"):
        s_att = int(len(grp))
        s_comp = int(grp["order_completed"].sum())
        s_comp_df = grp[grp["order_completed"] == 1]
        s_aov = float(s_comp_df["transaction_amount"].mean()) if not s_comp_df.empty else 0.0
        s_ref = int(s_comp_df["is_refunded"].sum()) if not s_comp_df.empty else 0
        seg_metrics.append(
            SegmentMetric(
                customer_segment=str(seg),
                attempts=s_att,
                completed_orders=s_comp,
                conversion_rate=round(s_comp / s_att * 100.0, 2),
                average_order_value=round(s_aov, 2),
                refund_rate=round((s_ref / s_comp * 100.0) if s_comp > 0 else 0.0, 2),
                merchant_contribution=round(float(grp["net_contribution"].sum()), 2),
            )
        )
    seg_metrics.sort(key=lambda x: x.merchant_contribution, reverse=True)

    return DashboardResponse(
        merchant=merchant_profile,
        kpis=kpis,
        payment_method_metrics=pm_metrics,
        daily_trends=daily_trends,
        failure_reasons=failure_reasons,
        segment_metrics=seg_metrics,
        available_segments=available_segments,
        available_payment_methods=available_methods,
        date_bounds=date_bounds,
    )
