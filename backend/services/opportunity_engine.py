"""Statistical and ML-driven AI Opportunity Detection Engine (Module B).

All findings are computed dynamically from the merchant's underlying transaction records
and explainable ML outputs. No findings are fabricated or hardcoded.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd
from scipy import stats

from backend.data.database import DatabaseManager
from backend.data.generator import compute_transaction_contribution
from backend.models.schemas import Opportunity, OpportunityListResponse
from backend.services.ml_engine import run_conversion_ml


def _two_prop_z(c1: int, n1: int, c2: int, n2: int) -> Tuple[float, float]:
    """Return (z_stat, p_value) comparing proportion1 vs proportion2."""
    if n1 == 0 or n2 == 0:
        return 0.0, 1.0
    p1 = c1 / n1
    p2 = c2 / n2
    pooled = (c1 + c2) / (n1 + n2)
    se = math.sqrt(max(1e-12, pooled * (1.0 - pooled) * (1.0 / n1 + 1.0 / n2)))
    z = (p1 - p2) / se
    p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(z))))
    return float(z), p_val


def _confidence_from_p_and_n(p_val: float, n: int) -> str:
    if p_val < 0.01 and n >= 300:
        return "High"
    if p_val < 0.05 and n >= 120:
        return "Moderate"
    return "Low"


def detect_opportunities(db: DatabaseManager, merchant_id: str) -> OpportunityListResponse:
    merchant = db.fetch_merchant(merchant_id)
    if not merchant:
        raise ValueError(f"Merchant '{merchant_id}' not found")

    rows = db.fetch_transactions(merchant_id=merchant_id)
    if not rows:
        return OpportunityListResponse(merchant_id=merchant_id, opportunities=[], generated_from_rows=0)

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

    ml_report = run_conversion_ml(db, merchant_id)
    top_driver_str = (
        f"{ml_report.top_conversion_drivers[0].label} ({ml_report.top_conversion_drivers[0].importance:.1f}% importance)"
        if ml_report.top_conversion_drivers
        else "Checkout mix"
    )

    opportunities: List[Opportunity] = []
    overall_conv = float(df["order_completed"].mean()) * 100.0

    # ------------------------------------------------------------------
    # Detector 1: High-Value Eligible EMI Opportunity (only if >= ₹15,000 orders exist)
    # ------------------------------------------------------------------
    hv = df[df["transaction_amount"] >= 15000.0]
    if len(hv) >= 120:
        hv_cards = hv[hv["payment_method"].isin(["Credit Card", "Debit Card"])]
        hv_emi = hv[hv["payment_method"] == "Eligible EMI"]
        if len(hv_cards) >= 80 and len(hv_emi) >= 30:
            c_cards = int(hv_cards["order_completed"].sum())
            n_cards = int(len(hv_cards))
            c_emi = int(hv_emi["order_completed"].sum())
            n_emi = int(len(hv_emi))
            card_conv = c_cards / n_cards * 100.0
            emi_conv = c_emi / n_emi * 100.0
            gap_pp = emi_conv - card_conv
            _, p_val = _two_prop_z(c_emi, n_emi, c_cards, n_cards)

            if gap_pp > 3.0:
                card_fail_reasons = hv_cards[hv_cards["payment_failure_reason"].notna()][
                    "payment_failure_reason"
                ].value_counts()
                limit_or_abandon = int(
                    card_fail_reasons.get("card_limit_exceeded", 0)
                    + card_fail_reasons.get("checkout_abandoned", 0)
                    + card_fail_reasons.get("otp_timeout", 0)
                )
                total_card_fails = max(1, int(card_fail_reasons.sum()))
                friction_share = round(limit_or_abandon / total_card_fails * 100.0, 1)

                hv_aov = float(hv["transaction_amount"].mean())
                est_shift_rate = 0.28  # Conservative assumption of eligible card users opting for EMI
                uplift_min = round(max(1.5, gap_pp * est_shift_rate * 0.65), 1)
                uplift_max = round(max(uplift_min + 1.5, gap_pp * est_shift_rate * 1.15), 1)
                mid_uplift = (uplift_min + uplift_max) / 200.0
                expected_add_orders = n_cards * mid_uplift
                avg_unit_contrib = float(hv_emi["net_contribution"].mean())
                exp_inc_contrib = round(expected_add_orders * max(0.0, avg_unit_contrib), 2)

                opportunities.append(
                    Opportunity(
                        opportunity_id=f"{merchant_id}_opp_hv_emi",
                        merchant_id=merchant_id,
                        title="Eligible EMI Prominence for High-Value Checkout (>= ₹15,000)",
                        category="Payment Eligibility & Affordability",
                        business_problem=(
                            f"High-value checkout attempts (>= ₹15,000) on Credit/Debit Cards convert at "
                            f"{card_conv:.1f}%, trailing Eligible EMI ({emi_conv:.1f}%) by {gap_pp:.1f} pp. "
                            f"{friction_share:.1f}% of failed high-ticket card attempts stem from limit, OTP, or abandonment."
                        ),
                        supporting_data={
                            "high_value_attempts": int(len(hv)),
                            "high_value_card_attempts": n_cards,
                            "high_value_card_conversion_pct": round(card_conv, 2),
                            "high_value_emi_attempts": n_emi,
                            "high_value_emi_conversion_pct": round(emi_conv, 2),
                            "conversion_gap_pp": round(gap_pp, 2),
                            "high_value_aov_inr": round(hv_aov, 2),
                            "observed_p_value": round(p_val, 5),
                            "ml_top_driver": top_driver_str,
                        },
                        affected_segment="High-Value Shoppers & EMI-Eligible Professionals",
                        affected_attempts=n_cards,
                        recommended_intervention=(
                            "Surface pre-checked Eligible EMI monthly installment previews alongside existing Card & UPI options "
                            "(without restricting payment choice) for carts >= ₹15,000."
                        ),
                        expected_impact_range=f"+{uplift_min:.1f} to +{uplift_max:.1f} pp conversion on eligible high-value checkouts",
                        expected_uplift_min_pp=uplift_min,
                        expected_uplift_max_pp=uplift_max,
                        expected_incremental_contribution=exp_inc_contrib,
                        confidence_level=_confidence_from_p_and_n(p_val, n_cards),  # type: ignore[arg-type]
                        uncertainty_note=(
                            f"Observational gap p={p_val:.4f}; selection bias exists because customers choosing EMI "
                            f"differ from card users. Controlled A/B test required to confirm causality."
                        ),
                        potential_risks=[
                            "Zero-cost EMI subvention (~1.75%-3.1%) can compress unit margin if offered indiscriminately.",
                            "Customers who do not qualify for issuer EMI must gracefully retain standard Card/UPI options.",
                        ],
                        recommended_experiment={
                            "name": "Eligible EMI Affordability Banner on >= ₹15,000 Carts",
                            "hypothesis": "Displaying transparent monthly EMI options for eligible high-ticket carts reduces limit/affordability dropoff and increases net contribution.",
                            "intervention_type": "eligible_emi_prominence",
                            "target_segment": "All",
                            "min_amount": 15000.0,
                            "max_amount": 500000.0,
                            "primary_metric": "checkout_conversion_rate",
                            "guardrail_metrics": ["refund_rate", "net_contribution_per_attempt", "payment_failure_rate"],
                            "sample_size": min(1600, max(400, n_cards)),
                            "offer_cost_per_treated_order": 0.0,
                        },
                        priority_score=round(min(98.0, 62.0 + gap_pp * 1.5 + math.log10(max(10, n_cards)) * 5.0), 1),
                        compliance_note=(
                            "Complies with eligibility guardrails: applied only to orders >= ₹15,000; preserves full customer payment choice."
                        ),
                    )
                )

    # ------------------------------------------------------------------
    # Detector 2: Mobile Web Checkout Friction & Recent Trend Drop
    # ------------------------------------------------------------------
    mob_web = df[df["device_type"] == "mobile_web"]
    app_df = df[df["device_type"].isin(["android_app", "ios_app"])]
    if len(mob_web) >= 120 and len(app_df) >= 120:
        c_mob = int(mob_web["order_completed"].sum())
        n_mob = int(len(mob_web))
        c_app = int(app_df["order_completed"].sum())
        n_app = int(len(app_df))
        mob_conv = c_mob / n_mob * 100.0
        app_conv = c_app / n_app * 100.0
        gap_pp = app_conv - mob_conv
        _, p_val = _two_prop_z(c_app, n_app, c_mob, n_mob)

        # Also check recent 14d vs prior 46d on mobile_web
        max_ts = pd.to_datetime(df["timestamp"]).max()
        cutoff = max_ts - pd.Timedelta(days=14)
        mob_ts = pd.to_datetime(mob_web["timestamp"])
        recent_mob = mob_web[mob_ts >= cutoff]
        prior_mob = mob_web[mob_ts < cutoff]
        recent_drop_pp = 0.0
        if len(recent_mob) >= 40 and len(prior_mob) >= 40:
            recent_drop_pp = (
                float(prior_mob["order_completed"].mean()) - float(recent_mob["order_completed"].mean())
            ) * 100.0

        if gap_pp > 4.0:
            upi_mob = mob_web[mob_web["payment_method"] == "UPI"]
            card_mob = mob_web[mob_web["payment_method"].isin(["Credit Card", "Debit Card"])]
            upi_mob_conv = float(upi_mob["order_completed"].mean()) * 100.0 if len(upi_mob) else mob_conv
            card_mob_conv = float(card_mob["order_completed"].mean()) * 100.0 if len(card_mob) else mob_conv

            uplift_min = round(max(1.5, min(4.0, gap_pp * 0.25)), 1)
            uplift_max = round(max(uplift_min + 1.8, min(8.5, gap_pp * 0.50)), 1)
            avg_contrib = float(df[df["order_completed"] == 1]["net_contribution"].mean() or 0.0)
            exp_inc_contrib = round(n_mob * ((uplift_min + uplift_max) / 200.0) * avg_contrib, 2)

            trend_clause = (
                f" Furthermore, Mobile Web conversion dipped by {recent_drop_pp:.1f} pp in the latest 14 days."
                if recent_drop_pp > 2.0
                else ""
            )

            opportunities.append(
                Opportunity(
                    opportunity_id=f"{merchant_id}_opp_mobile_web_upi",
                    merchant_id=merchant_id,
                    title="Streamline Mobile Web Checkout via One-Tap UPI Intent Flow",
                    category="Checkout UX & Payment Success",
                    business_problem=(
                        f"Mobile Web checkouts convert at {mob_conv:.1f}%, trailing native App checkouts ({app_conv:.1f}%) "
                        f"by {gap_pp:.1f} pp.{trend_clause} On Mobile Web, UPI converts at {upi_mob_conv:.1f}% vs {card_mob_conv:.1f}% for Cards."
                    ),
                    supporting_data={
                        "mobile_web_attempts": n_mob,
                        "mobile_web_conversion_pct": round(mob_conv, 2),
                        "app_conversion_pct": round(app_conv, 2),
                        "device_conversion_gap_pp": round(gap_pp, 2),
                        "mobile_web_recent_14d_drop_pp": round(recent_drop_pp, 2),
                        "mobile_web_upi_conversion_pct": round(upi_mob_conv, 2),
                        "mobile_web_card_conversion_pct": round(card_mob_conv, 2),
                        "observed_p_value": round(p_val, 5),
                    },
                    affected_segment="Mobile Web Shoppers (All Segments)",
                    affected_attempts=n_mob,
                    recommended_intervention=(
                        "Prioritize frictionless UPI Intent deep-linking above manual card entry on mobile browsers "
                        "while keeping all eligible payment instruments accessible."
                    ),
                    expected_impact_range=f"+{uplift_min:.1f} to +{uplift_max:.1f} pp conversion on Mobile Web attempts",
                    expected_uplift_min_pp=uplift_min,
                    expected_uplift_max_pp=uplift_max,
                    expected_incremental_contribution=exp_inc_contrib,
                    confidence_level=_confidence_from_p_and_n(p_val, n_mob),  # type: ignore[arg-type]
                    uncertainty_note=(
                        "Mobile Web shoppers often include higher-intent dropoffs and first-time visitors; "
                        "device-level differences are observational until tested via randomized UI treatment."
                    ),
                    potential_risks=[
                        "Over-emphasizing UPI on very high-ticket carts could hurt customers lacking UPI balance or daily limits.",
                        "App deep-link fallback must handle browsers where no UPI app is installed.",
                    ],
                    recommended_experiment={
                        "name": "Mobile Web UPI Intent Fast-Path Experiment",
                        "hypothesis": "Surfacing one-tap UPI Intent option prominently on Mobile Web reduces OTP/manual entry abandonment.",
                        "intervention_type": "upi_intent_fastpath",
                        "target_segment": "All",
                        "min_amount": 0.0,
                        "max_amount": 15000.0 if merchant["category"] == "electronics" else 500000.0,
                        "primary_metric": "checkout_conversion_rate",
                        "guardrail_metrics": ["refund_rate", "net_contribution_per_attempt", "payment_failure_rate"],
                        "sample_size": min(1500, max(500, n_mob)),
                        "offer_cost_per_treated_order": 0.0,
                    },
                    priority_score=round(min(96.0, 58.0 + gap_pp * 1.4 + max(0.0, recent_drop_pp) * 1.5), 1),
                    compliance_note="Presents UPI Intent as an ergonomic option alongside cards/wallets without forcing one method.",
                )
            )

    # ------------------------------------------------------------------
    # Detector 3: Discount Margin Erosion / Impulse Refund Leakage
    # ------------------------------------------------------------------
    with_offer = df[df["offer_applied"] != "none"]
    no_offer = df[df["offer_applied"] == "none"]
    if len(with_offer) >= 120 and len(no_offer) >= 120:
        # Check segment-specific discount inefficiency (e.g. Returning Loyalists or high-refund Price-Sensitive)
        best_seg_finding = None
        for seg, grp in df.groupby("customer_segment"):
            g_off = grp[grp["offer_applied"] != "none"]
            g_no = grp[grp["offer_applied"] == "none"]
            if len(g_off) >= 60 and len(g_no) >= 60:
                conv_off = float(g_off["order_completed"].mean()) * 100.0
                conv_no = float(g_no["order_completed"].mean()) * 100.0
                contrib_off = float(g_off["net_contribution"].mean())
                contrib_no = float(g_no["net_contribution"].mean())
                ref_off = float(g_off[g_off["order_completed"] == 1]["is_refunded"].mean() or 0.0) * 100.0
                ref_no = float(g_no[g_no["order_completed"] == 1]["is_refunded"].mean() or 0.0) * 100.0
                contrib_diff = contrib_off - contrib_no
                if contrib_diff < -30.0:
                    score = abs(contrib_diff) * math.sqrt(len(g_off))
                    if best_seg_finding is None or score > best_seg_finding["score"]:
                        best_seg_finding = {
                            "score": score,
                            "segment": str(seg),
                            "n_off": int(len(g_off)),
                            "n_no": int(len(g_no)),
                            "conv_off": conv_off,
                            "conv_no": conv_no,
                            "contrib_off": contrib_off,
                            "contrib_no": contrib_no,
                            "contrib_diff": contrib_diff,
                            "ref_off": ref_off,
                            "ref_no": ref_no,
                            "avg_disc": float(g_off[g_off["order_completed"] == 1]["discount_amount"].mean() or 0.0),
                        }

        if best_seg_finding:
            f = best_seg_finding
            savings_total = round(abs(f["contrib_diff"]) * f["n_off"] * 0.45, 2)
            opportunities.append(
                Opportunity(
                    opportunity_id=f"{merchant_id}_opp_discount_erosion",
                    merchant_id=merchant_id,
                    title=f"Reduce Unproductive Discount Spend in {f['segment']}",
                    category="Discount & Margin Optimization",
                    business_problem=(
                        f"In {f['segment']}, discounted checkouts convert at {f['conv_off']:.1f}% vs {f['conv_no']:.1f}% without offers, "
                        f"but net contribution per attempt drops from ₹{f['contrib_no']:,.0f} to ₹{f['contrib_off']:,.0f} "
                        f"(refund rate {f['ref_off']:.1f}% vs {f['ref_no']:.1f}%)."
                    ),
                    supporting_data={
                        "segment": f["segment"],
                        "discounted_attempts": f["n_off"],
                        "non_discounted_attempts": f["n_no"],
                        "discounted_conversion_pct": round(f["conv_off"], 2),
                        "baseline_conversion_pct": round(f["conv_no"], 2),
                        "net_contrib_per_attempt_with_offer": round(f["contrib_off"], 2),
                        "net_contrib_per_attempt_no_offer": round(f["contrib_no"], 2),
                        "refund_rate_with_offer_pct": round(f["ref_off"], 2),
                        "refund_rate_no_offer_pct": round(f["ref_no"], 2),
                        "avg_discount_inr": round(f["avg_disc"], 2),
                    },
                    affected_segment=f["segment"],
                    affected_attempts=f["n_off"],
                    recommended_intervention=(
                        f"Replace blanket discounts for {f['segment']} with targeted low-cost UPI/checkout UX nudges "
                        "or threshold-gated offers to preserve contribution margin."
                    ),
                    expected_impact_range=f"₹{savings_total:,.0f} estimated net contribution recovery with minimal conversion risk",
                    expected_uplift_min_pp=-1.0,
                    expected_uplift_max_pp=1.5,
                    expected_incremental_contribution=savings_total,
                    confidence_level="Moderate" if f["n_off"] >= 150 else "Low",
                    uncertainty_note=(
                        "Discount targeting in historical logs is non-random; test offer holdout in a controlled experiment "
                        "to ensure conversion does not drop beyond margin savings."
                    ),
                    potential_risks=[
                        "Removing visible offers abruptly may reduce conversion among genuinely price-elastic shoppers.",
                        "Monitor conversion guardrail closely during holdout testing.",
                    ],
                    recommended_experiment={
                        "name": f"Offer Rationalization Holdout in {f['segment']}",
                        "hypothesis": f"Testing value-preserving checkout messaging instead of blanket discounts in {f['segment']} improves net contribution per attempt.",
                        "intervention_type": "offer_rationalization",
                        "target_segment": f["segment"],
                        "min_amount": 0.0,
                        "max_amount": 500000.0,
                        "primary_metric": "net_contribution_per_attempt",
                        "guardrail_metrics": ["checkout_conversion_rate", "refund_rate"],
                        "sample_size": min(1200, max(350, f["n_off"] + f["n_no"])),
                        "offer_cost_per_treated_order": 0.0,
                    },
                    priority_score=round(min(92.0, 55.0 + abs(f["contrib_diff"]) * 0.06), 1),
                    compliance_note="Transparent pricing and eligibility rules; does not restrict any customer payment option.",
                )
            )

    # ------------------------------------------------------------------
    # Detector 4: High-Failure / High-Cost Payment Method Switch Opportunity (e.g. Debit Card / Other vs UPI)
    # ------------------------------------------------------------------
    upi_df = df[df["payment_method"] == "UPI"]
    debit_or_other = df[df["payment_method"].isin(["Debit Card", "Other"])]
    if len(upi_df) >= 100 and len(debit_or_other) >= 100:
        c_upi = int(upi_df["order_completed"].sum())
        n_upi = int(len(upi_df))
        c_do = int(debit_or_other["order_completed"].sum())
        n_do = int(len(debit_or_other))
        upi_conv = c_upi / n_upi * 100.0
        do_conv = c_do / n_do * 100.0
        gap_pp = upi_conv - do_conv
        _, p_val = _two_prop_z(c_upi, n_upi, c_do, n_do)

        if gap_pp > 5.0:
            upi_cost_rate = float(
                upi_df[upi_df["order_completed"] == 1]["applicable_payment_cost"].sum()
                / max(1.0, upi_df[upi_df["order_completed"] == 1]["transaction_amount"].sum())
                * 100.0
            )
            do_cost_rate = float(
                debit_or_other[debit_or_other["order_completed"] == 1]["applicable_payment_cost"].sum()
                / max(1.0, debit_or_other[debit_or_other["order_completed"] == 1]["transaction_amount"].sum())
                * 100.0
            )
            uplift_min = round(max(1.2, gap_pp * 0.18), 1)
            uplift_max = round(max(uplift_min + 1.5, gap_pp * 0.35), 1)
            avg_contrib = float(upi_df[upi_df["order_completed"] == 1]["net_contribution"].mean() or 0.0)
            exp_inc_contrib = round(n_do * ((uplift_min + uplift_max) / 200.0) * max(0.0, avg_contrib), 2)

            opportunities.append(
                Opportunity(
                    opportunity_id=f"{merchant_id}_opp_upi_vs_legacy",
                    merchant_id=merchant_id,
                    title="Reduce Debit Card & Netbanking Dropoff with Seamless UPI Checkout",
                    category="Payment Cost & Success Rate",
                    business_problem=(
                        f"Debit Card and Other methods convert at {do_conv:.1f}% (blended payment cost {do_cost_rate:.2f}%), "
                        f"whereas UPI converts at {upi_conv:.1f}% with only {upi_cost_rate:.2f}% blended payment cost."
                    ),
                    supporting_data={
                        "upi_attempts": n_upi,
                        "upi_conversion_pct": round(upi_conv, 2),
                        "upi_cost_rate_pct": round(upi_cost_rate, 2),
                        "debit_other_attempts": n_do,
                        "debit_other_conversion_pct": round(do_conv, 2),
                        "debit_other_cost_rate_pct": round(do_cost_rate, 2),
                        "conversion_gap_pp": round(gap_pp, 2),
                        "observed_p_value": round(p_val, 5),
                    },
                    affected_segment="Price-Sensitive & Returning Loyalists",
                    affected_attempts=n_do,
                    recommended_intervention=(
                        "Present one-tap UPI QR / Intent alongside a smart fallback prompt when Debit Card or Netbanking "
                        "experiences gateway latency."
                    ),
                    expected_impact_range=f"+{uplift_min:.1f} to +{uplift_max:.1f} pp conversion & lower payment fee drag",
                    expected_uplift_min_pp=uplift_min,
                    expected_uplift_max_pp=uplift_max,
                    expected_incremental_contribution=exp_inc_contrib,
                    confidence_level=_confidence_from_p_and_n(p_val, n_do),  # type: ignore[arg-type]
                    uncertainty_note=(
                        "Users who prefer cards or netbanking may not always have an active UPI handle on the current device; "
                        "test opt-in nudge without removing card options."
                    ),
                    potential_risks=[
                        "De-prioritizing Debit Cards aggressively could confuse card-first customers.",
                        "UPI collect requests can expire if users switch apps slowly.",
                    ],
                    recommended_experiment={
                        "name": "Smart UPI Fallback & Co-Prominence Experiment",
                        "hypothesis": "Highlighting fast UPI confirmation alongside Debit Card/Netbanking reduces gateway timeouts and lifts net contribution.",
                        "intervention_type": "upi_intent_fastpath",
                        "target_segment": "All",
                        "min_amount": 0.0,
                        "max_amount": 15000.0,
                        "primary_metric": "checkout_conversion_rate",
                        "guardrail_metrics": ["refund_rate", "net_contribution_per_attempt", "payment_failure_rate"],
                        "sample_size": min(1400, max(500, n_do)),
                        "offer_cost_per_treated_order": 0.0,
                    },
                    priority_score=round(min(94.0, 56.0 + gap_pp * 1.2 + (do_cost_rate - upi_cost_rate) * 6.0), 1),
                    compliance_note="Supports customer choice across all eligible rails; never blocks or disables Debit Cards.",
                )
            )

    opportunities.sort(key=lambda o: o.priority_score, reverse=True)
    return OpportunityListResponse(
        merchant_id=merchant_id,
        opportunities=opportunities,
        generated_from_rows=len(df),
    )
