"""Transparent AI Scenario Simulator (Module C).

Distinguishes observed historical metrics from user-adjusted simulation assumptions,
shows step-by-step calculations, and never equates GMV with merchant net contribution.
"""

from __future__ import annotations

from typing import Dict, List
import pandas as pd

from backend.data.database import DatabaseManager
from backend.data.generator import compute_transaction_contribution
from backend.models.schemas import (
    ScenarioCalculationTrace,
    ScenarioConfig,
    ScenarioOutcome,
    SimulationRequest,
    SimulationResponse,
)


def simulate_scenarios(db: DatabaseManager, req: SimulationRequest) -> SimulationResponse:
    merchant = db.fetch_merchant(req.merchant_id)
    if not merchant:
        raise ValueError(f"Merchant '{req.merchant_id}' not found")

    rows = db.fetch_transactions(
        merchant_id=req.merchant_id,
        customer_segment=req.customer_segment,
        min_amount=req.min_amount,
        max_amount=req.max_amount,
    )
    if not rows:
        raise ValueError("No matching synthetic transactions found for the selected simulation filters.")

    df = pd.DataFrame(rows)
    margin = float(merchant["gross_margin_rate"])
    refund_fee = float(merchant["refund_processing_fee"])
    df["is_refunded"] = df["refund_status"].isin(["refunded", "partial_refund"]).astype(int)
    df["net_contribution"] = [
        compute_transaction_contribution(
            float(amt), int(comp), str(ref), float(disc), float(cost), margin, refund_fee
        )
        for amt, comp, ref, disc, cost in zip(
            df["transaction_amount"],
            df["order_completed"],
            df["refund_status"],
            df["discount_amount"],
            df["applicable_payment_cost"],
        )
    ]

    obs_attempts = int(len(df))
    obs_completed = int(df["order_completed"].sum())
    obs_conv_pct = (obs_completed / obs_attempts * 100.0) if obs_attempts > 0 else 0.0
    comp_df = df[df["order_completed"] == 1]
    obs_aov = float(comp_df["transaction_amount"].mean()) if not comp_df.empty else float(df["transaction_amount"].mean())
    obs_ttv = float(comp_df["transaction_amount"].sum()) if not comp_df.empty else 0.0
    obs_pay_cost = float(df["applicable_payment_cost"].sum())
    obs_disc_cost = float(df["discount_amount"].sum())
    obs_refund_rate_pct = (
        float(comp_df["is_refunded"].sum()) / obs_completed * 100.0 if obs_completed > 0 else 0.0
    )
    obs_net_contrib = float(df["net_contribution"].sum())

    # Baseline summary anchored strictly on observed dataset
    baseline_summary = {
        "observed_attempts": float(obs_attempts),
        "observed_completed_orders": float(obs_completed),
        "observed_conversion_pct": round(obs_conv_pct, 2),
        "observed_aov": round(obs_aov, 2),
        "observed_transaction_value": round(obs_ttv, 2),
        "observed_payment_cost": round(obs_pay_cost, 2),
        "observed_discount_cost": round(obs_disc_cost, 2),
        "observed_refund_rate_pct": round(obs_refund_rate_pct, 2),
        "observed_net_contribution": round(obs_net_contrib, 2),
    }

    outcomes: List[ScenarioOutcome] = []
    baseline_contrib_ref: float | None = None
    baseline_completed_ref: int | None = None

    for idx, sc in enumerate(req.scenarios):
        is_baseline = idx == 0
        if is_baseline and abs(sc.expected_conversion_uplift_pp) < 1e-6 and sc.offer_value_inr == 0:
            # Anchor Scenario A on observed metrics unless user explicitly overrode Scenario A sliders
            pass

        eligible_attempts = int(round(obs_attempts * (sc.eligible_customer_pct / 100.0)))
        non_eligible_attempts = obs_attempts - eligible_attempts

        # Only eligible attempts experience the simulated uplift & offer; non-eligible stay at observed baseline
        treated_conv_pct = max(1.0, min(98.0, obs_conv_pct + sc.expected_conversion_uplift_pp))
        eligible_completed = eligible_attempts * (treated_conv_pct / 100.0)
        non_eligible_completed = non_eligible_attempts * (obs_conv_pct / 100.0)

        expected_completed = int(round(eligible_completed + non_eligible_completed))
        effective_conv_pct = (expected_completed / obs_attempts * 100.0) if obs_attempts > 0 else 0.0

        # Blended transaction value across eligible & baseline orders
        eligible_ttv = eligible_completed * sc.average_order_value
        non_eligible_ttv = non_eligible_completed * obs_aov
        expected_ttv = round(eligible_ttv + non_eligible_ttv, 2)

        # Refund adjustment: refunded orders lose gross margin + refund_processing_fee
        refund_frac = sc.refund_rate_pct / 100.0
        obs_refund_frac = obs_refund_rate_pct / 100.0

        retained_gross_margin = (
            eligible_ttv * (1.0 - refund_frac) * margin
            + non_eligible_ttv * (1.0 - obs_refund_frac) * margin
        )
        refund_leakage = (
            eligible_completed * refund_frac * refund_fee
            + non_eligible_completed * obs_refund_frac * refund_fee
        )

        offer_expenditure = round(eligible_completed * sc.offer_value_inr, 2)

        obs_pay_rate = (obs_pay_cost / obs_ttv) if obs_ttv > 0 else 0.012
        eligible_pay_cost = eligible_ttv * (sc.payment_cost_rate_pct / 100.0)
        non_eligible_pay_cost = non_eligible_ttv * obs_pay_rate
        applicable_payment_costs = round(eligible_pay_cost + non_eligible_pay_cost, 2)

        estimated_net_contrib = round(
            retained_gross_margin - offer_expenditure - applicable_payment_costs - refund_leakage,
            2,
        )

        if idx == 0:
            baseline_contrib_ref = estimated_net_contrib
            baseline_completed_ref = expected_completed

        ref_contrib = baseline_contrib_ref if baseline_contrib_ref is not None else obs_net_contrib
        ref_completed = baseline_completed_ref if baseline_completed_ref is not None else obs_completed

        add_txns = expected_completed - ref_completed
        contrib_delta = round(estimated_net_contrib - ref_contrib, 2)
        roi_pct = (
            round((contrib_delta / offer_expenditure) * 100.0, 2)
            if offer_expenditure > 0
            else None
        )

        warnings: List[str] = []
        if merchant["category"] == "grocery" and "emi" in sc.name.lower():
            warnings.append("Compliance warning: EMI is generally ineligible for low-ticket grocery orders (< ₹3,000).")
        if contrib_delta < 0 and add_txns > 0:
            warnings.append(
                f"Margin dilution alert: GMV/orders increased (+{add_txns} orders) but net contribution fell by ₹{abs(contrib_delta):,.0f}."
            )
        if sc.expected_conversion_uplift_pp > 10.0:
            warnings.append("Aggressive uplift assumption (> +10 pp); validate with a controlled experiment before rollout.")

        trace = ScenarioCalculationTrace(
            observed_attempts=obs_attempts,
            observed_baseline_conversion_pct=round(obs_conv_pct, 2),
            observed_baseline_aov=round(obs_aov, 2),
            eligible_attempts=eligible_attempts,
            simulated_conversion_pct=round(effective_conv_pct, 2),
            expected_completed_transactions=expected_completed,
            additional_completed_transactions=add_txns,
            expected_transaction_value=expected_ttv,
            gross_margin_before_costs=round(retained_gross_margin, 2),
            offer_expenditure=offer_expenditure,
            applicable_payment_costs=applicable_payment_costs,
            refund_leakage_cost=round(refund_leakage, 2),
            estimated_net_contribution=estimated_net_contrib,
            contribution_delta_vs_baseline=contrib_delta,
            roi_on_offer_pct=roi_pct,
            formulas={
                "expected_completed_transactions": (
                    f"({eligible_attempts} × {treated_conv_pct:.2f}%) + ({non_eligible_attempts} × {obs_conv_pct:.2f}%) = {expected_completed}"
                ),
                "retained_gross_margin": (
                    f"Retained TTV × {margin*100:.1f}% merchant gross margin = ₹{retained_gross_margin:,.2f}"
                ),
                "offer_expenditure": (
                    f"{round(eligible_completed)} eligible orders × ₹{sc.offer_value_inr:,.2f} = ₹{offer_expenditure:,.2f}"
                ),
                "applicable_payment_costs": (
                    f"(₹{eligible_ttv:,.0f} × {sc.payment_cost_rate_pct:.2f}%) + baseline non-eligible costs = ₹{applicable_payment_costs:,.2f}"
                ),
                "estimated_net_contribution": (
                    f"₹{retained_gross_margin:,.0f} (Margin) - ₹{offer_expenditure:,.0f} (Offers) - ₹{applicable_payment_costs:,.0f} (Payment Cost) - ₹{refund_leakage:,.0f} (Refund Handling) = ₹{estimated_net_contrib:,.2f}"
                ),
            },
        )

        outcomes.append(
            ScenarioOutcome(
                scenario_name=sc.name,
                description=sc.description,
                is_baseline=is_baseline,
                observed_metrics={
                    "observed_attempts": float(obs_attempts),
                    "observed_conversion_pct": round(obs_conv_pct, 2),
                    "observed_aov": round(obs_aov, 2),
                    "observed_net_contribution": round(obs_net_contrib, 2),
                },
                simulated_assumptions={
                    "eligible_customer_pct": sc.eligible_customer_pct,
                    "offer_value_inr": sc.offer_value_inr,
                    "expected_conversion_uplift_pp": sc.expected_conversion_uplift_pp,
                    "average_order_value": sc.average_order_value,
                    "payment_cost_rate_pct": sc.payment_cost_rate_pct,
                    "refund_rate_pct": sc.refund_rate_pct,
                },
                calculations=trace,
                warnings=warnings,
            )
        )

    return SimulationResponse(
        merchant_id=req.merchant_id,
        merchant_name=merchant["name"],
        gross_margin_rate=margin,
        baseline_summary=baseline_summary,
        outcomes=outcomes,
    )
