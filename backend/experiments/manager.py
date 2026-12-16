"""Experiment Manager & Statistical Evaluation Engine (Modules D & E).

Implements deterministic seeded randomization, simulated treatment rollout,
two-proportion z-test, bootstrap confidence intervals, guardrail evaluation,
and strict causal/inconclusive executive summaries.
"""

from __future__ import annotations

import hashlib
import json
import math
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats

from backend.data.database import DatabaseManager
from backend.data.generator import compute_transaction_contribution
from backend.models.schemas import (
    ExperimentCreateRequest,
    ExperimentImpactReport,
    ExperimentRecord,
    GroupStats,
    GuardrailResult,
)


INTERVENTION_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "eligible_emi_prominence": {
        "base_uplift_pp": 7.5,
        "payment_cost_delta_rate": 0.004,
        "refund_delta_pp": -0.6,
        "preferred_method": "Eligible EMI",
    },
    "upi_intent_fastpath": {
        "base_uplift_pp": 5.8,
        "payment_cost_delta_rate": -0.005,
        "refund_delta_pp": -0.2,
        "preferred_method": "UPI",
    },
    "offer_rationalization": {
        "base_uplift_pp": -0.4,
        "payment_cost_delta_rate": -0.002,
        "refund_delta_pp": -1.8,
        "preferred_method": None,
    },
    "targeted_upi_incentive": {
        "base_uplift_pp": 4.2,
        "payment_cost_delta_rate": -0.003,
        "refund_delta_pp": 0.8,
        "preferred_method": "UPI",
    },
    "checkout_copy_clarity": {
        "base_uplift_pp": 2.1,
        "payment_cost_delta_rate": 0.0,
        "refund_delta_pp": 0.0,
        "preferred_method": None,
    },
}


def deterministic_assign_group(
    seed: int, experiment_id: str, entity_key: str, treatment_pct: float
) -> str:
    """Deterministic hash-based assignment to control or treatment."""
    digest = hashlib.sha256(f"{seed}:{experiment_id}:{entity_key}".encode("utf-8")).hexdigest()
    bucket = int(digest[:12], 16) / float(0xFFFFFFFFFFFF) * 100.0
    return "treatment" if bucket < treatment_pct else "control"


def _compute_group_stats(
    group_name: str, rows: List[Dict[str, Any]]
) -> GroupStats:
    n = len(rows)
    if n == 0:
        return GroupStats(
            group_name=group_name,  # type: ignore[arg-type]
            sample_size=0,
            completed_orders=0,
            payment_successes=0,
            conversion_rate=0.0,
            payment_success_rate=0.0,
            refund_rate=0.0,
            average_order_value=0.0,
            total_transaction_value=0.0,
            total_payment_cost=0.0,
            total_offer_cost=0.0,
            net_contribution=0.0,
            net_contribution_per_attempt=0.0,
        )

    completed = sum(int(r["order_completed"]) for r in rows)
    pay_succ = sum(int(r["payment_success"]) for r in rows)
    comp_rows = [r for r in rows if int(r["order_completed"]) == 1]
    refunded = sum(1 for r in comp_rows if r["refund_status"] in ("refunded", "partial_refund"))
    ttv = sum(float(r["baseline_amount"]) for r in comp_rows)
    aov = (ttv / completed) if completed > 0 else 0.0
    pay_cost = sum(float(r["applicable_payment_cost"]) for r in rows)
    offer_cost = sum(float(r["offer_cost"]) for r in rows)
    net_contrib = sum(float(r["net_contribution"]) for r in rows)

    return GroupStats(
        group_name=group_name,  # type: ignore[arg-type]
        sample_size=n,
        completed_orders=completed,
        payment_successes=pay_succ,
        conversion_rate=round(completed / n * 100.0, 2),
        payment_success_rate=round(pay_succ / n * 100.0, 2),
        refund_rate=round((refunded / completed * 100.0) if completed > 0 else 0.0, 2),
        average_order_value=round(aov, 2),
        total_transaction_value=round(ttv, 2),
        total_payment_cost=round(pay_cost, 2),
        total_offer_cost=round(offer_cost, 2),
        net_contribution=round(net_contrib, 2),
        net_contribution_per_attempt=round(net_contrib / n, 2),
    )


def _statistical_evaluation(
    ctrl_outcomes: np.ndarray,
    treat_outcomes: np.ndarray,
    seed: int,
) -> Tuple[float, float, float, float, float]:
    """Compute p-value, Wald 95% CI (pp), and Bootstrap 95% CI (pp)."""
    n_c = len(ctrl_outcomes)
    n_t = len(treat_outcomes)
    if n_c == 0 or n_t == 0:
        return 1.0, 0.0, 0.0, 0.0, 0.0

    p_c = float(np.mean(ctrl_outcomes))
    p_t = float(np.mean(treat_outcomes))
    diff = p_t - p_c

    pooled = (float(np.sum(ctrl_outcomes)) + float(np.sum(treat_outcomes))) / (n_c + n_t)
    se_pooled = math.sqrt(max(1e-12, pooled * (1.0 - pooled) * (1.0 / n_c + 1.0 / n_t)))
    z = diff / se_pooled
    p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(z))))

    se_unpooled = math.sqrt(
        max(1e-12, (p_c * (1.0 - p_c) / n_c) + (p_t * (1.0 - p_t) / n_t))
    )
    ci_low = (diff - 1.96 * se_unpooled) * 100.0
    ci_high = (diff + 1.96 * se_unpooled) * 100.0

    rng = np.random.default_rng(seed)
    n_boot = 800
    c_boot = rng.choice(ctrl_outcomes, size=(n_boot, n_c), replace=True).mean(axis=1)
    t_boot = rng.choice(treat_outcomes, size=(n_boot, n_t), replace=True).mean(axis=1)
    boot_diffs = (t_boot - c_boot) * 100.0
    b_low, b_high = np.percentile(boot_diffs, [2.5, 97.5])

    return round(p_val, 5), round(ci_low, 2), round(ci_high, 2), round(float(b_low), 2), round(float(b_high), 2)


def _build_report_from_assignments(
    exp_row: Dict[str, Any],
    assignments: List[Dict[str, Any]],
) -> ExperimentImpactReport:
    ctrl_rows = [a for a in assignments if a["assigned_group"] == "control"]
    treat_rows = [a for a in assignments if a["assigned_group"] == "treatment"]

    ctrl_stats = _compute_group_stats("control", ctrl_rows)
    treat_stats = _compute_group_stats("treatment", treat_rows)

    ctrl_arr = np.array([int(r["order_completed"]) for r in ctrl_rows], dtype=float)
    treat_arr = np.array([int(r["order_completed"]) for r in treat_rows], dtype=float)

    p_val, ci_low, ci_high, b_low, b_high = _statistical_evaluation(
        ctrl_arr, treat_arr, int(exp_row["random_seed"])
    )

    abs_uplift = round(treat_stats.conversion_rate - ctrl_stats.conversion_rate, 2)
    rel_uplift = round(
        (abs_uplift / ctrl_stats.conversion_rate * 100.0) if ctrl_stats.conversion_rate > 0 else 0.0,
        2,
    )
    is_sig = p_val < 0.05

    # Scale incremental completed orders & contribution directly on the treatment group vs counterfactual at control rate
    counterfactual_treat_orders = treat_stats.sample_size * (ctrl_stats.conversion_rate / 100.0)
    add_orders = round(treat_stats.completed_orders - counterfactual_treat_orders, 1)
    inc_ttv = round(
        treat_stats.total_transaction_value
        - (counterfactual_treat_orders * ctrl_stats.average_order_value),
        2,
    )
    inc_contrib = round(
        (treat_stats.net_contribution_per_attempt - ctrl_stats.net_contribution_per_attempt)
        * treat_stats.sample_size,
        2,
    )

    # Evaluate Guardrails
    guardrail_list = json.loads(exp_row["guardrail_metrics_json"])
    guardrails: List[GuardrailResult] = []
    any_breach = False

    if "refund_rate" in guardrail_list:
        ref_delta = round(treat_stats.refund_rate - ctrl_stats.refund_rate, 2)
        status = "breached" if ref_delta > 2.5 else ("watch" if ref_delta > 1.0 else "passed")
        if status == "breached":
            any_breach = True
        guardrails.append(
            GuardrailResult(
                metric="Refund Rate (%)",
                control_value=ctrl_stats.refund_rate,
                treatment_value=treat_stats.refund_rate,
                delta=ref_delta,
                status=status,  # type: ignore[arg-type]
                note="Within safe threshold (<= +1.0 pp)." if status == "passed" else "Elevated refund rate under treatment.",
            )
        )

    if "net_contribution_per_attempt" in guardrail_list:
        c_pa = ctrl_stats.net_contribution_per_attempt
        t_pa = treat_stats.net_contribution_per_attempt
        delta_pa = round(t_pa - c_pa, 2)
        breach_threshold = -max(25.0, abs(c_pa) * 0.15)
        status = "breached" if delta_pa < breach_threshold else ("watch" if delta_pa < 0.0 else "passed")
        if status == "breached":
            any_breach = True
        guardrails.append(
            GuardrailResult(
                metric="Net Contribution / Attempt (INR)",
                control_value=c_pa,
                treatment_value=t_pa,
                delta=delta_pa,
                status=status,  # type: ignore[arg-type]
                note="Net unit economics preserved or improved." if status == "passed" else "Contribution per attempt declined.",
            )
        )

    if "payment_failure_rate" in guardrail_list:
        c_fail = round(100.0 - ctrl_stats.payment_success_rate, 2)
        t_fail = round(100.0 - treat_stats.payment_success_rate, 2)
        f_delta = round(t_fail - c_fail, 2)
        status = "breached" if f_delta > 2.0 else ("watch" if f_delta > 0.5 else "passed")
        if status == "breached":
            any_breach = True
        guardrails.append(
            GuardrailResult(
                metric="Payment Failure Rate (%)",
                control_value=c_fail,
                treatment_value=t_fail,
                delta=f_delta,
                status=status,  # type: ignore[arg-type]
                note="Payment authorization health stable." if status == "passed" else "Higher payment failure rate observed.",
            )
        )

    if "checkout_conversion_rate" in guardrail_list:
        status = "breached" if abs_uplift < -2.0 else ("watch" if abs_uplift < 0 else "passed")
        if status == "breached":
            any_breach = True
        guardrails.append(
            GuardrailResult(
                metric="Checkout Conversion Rate (%)",
                control_value=ctrl_stats.conversion_rate,
                treatment_value=treat_stats.conversion_rate,
                delta=abs_uplift,
                status=status,  # type: ignore[arg-type]
                note="Conversion guardrail healthy." if status == "passed" else "Conversion softened under holdout.",
            )
        )

    primary_metric = exp_row["primary_metric"]
    primary_improved = (
        (treat_stats.net_contribution_per_attempt > ctrl_stats.net_contribution_per_attempt)
        if primary_metric == "net_contribution_per_attempt"
        else (abs_uplift > 0)
    )

    if any_breach:
        conclusion_status = "guardrail_alert"
        exec_summary = (
            f"Under this simulated randomized experiment (n={len(assignments):,}, seed={exp_row['random_seed']}), "
            f"the treatment group showed a {abs_uplift:+.2f} pp conversion difference (p={p_val:.4f}), "
            f"but one or more merchant guardrails were breached. Do not ship at 100% until margin/refund impact is resolved."
        )
        next_rec = "Iterate on offer caps or eligibility threshold and re-test in a smaller holdout."
    elif is_sig and primary_improved:
        conclusion_status = "significant_positive"
        exec_summary = (
            f"The treatment group achieved a statistically significant improvement in conversion "
            f"({treat_stats.conversion_rate:.2f}% vs {ctrl_stats.conversion_rate:.2f}% control, "
            f"+{abs_uplift:.2f} pp absolute / +{rel_uplift:.1f}% relative, p={p_val:.4f}, 95% CI [{ci_low:+.2f}, {ci_high:+.2f}] pp). "
            f"Estimated incremental net contribution in the simulated experiment was ₹{inc_contrib:,.0f} across "
            f"{add_orders:+.0f} incremental orders, with all guardrails passing."
        )
        next_rec = "Eligible for staged production rollout (25% → 50% → 100%) with live refund monitoring."
    elif is_sig and not primary_improved:
        conclusion_status = "significant_negative"
        exec_summary = (
            f"The treatment group performed significantly worse than control ({abs_uplift:+.2f} pp, p={p_val:.4f}) "
            f"with an estimated contribution impact of ₹{inc_contrib:,.0f}. Keep the existing baseline checkout experience."
        )
        next_rec = "Retire this variant and test an alternative hypothesis from AI Opportunities."
    else:
        conclusion_status = "inconclusive"
        contrib_word = "increased" if inc_contrib >= 0 else "decreased"
        exec_summary = (
            f"The treatment group achieved a {treat_stats.conversion_rate:.2f}% conversion rate vs "
            f"{ctrl_stats.conversion_rate:.2f}% in control ({abs_uplift:+.2f} pp, 95% CI [{ci_low:+.2f}, {ci_high:+.2f}] pp). "
            f"Estimated merchant contribution {contrib_word} by ₹{abs(inc_contrib):,.0f} under the simulated experiment, "
            f"but the result is statistically inconclusive (p={p_val:.4f} >= 0.05), so further testing with a larger sample is recommended."
        )
        next_rec = "Increase sample size or narrow eligibility criteria before making a rollout decision."

    return ExperimentImpactReport(
        experiment_id=exp_row["experiment_id"],
        merchant_id=exp_row["merchant_id"],
        name=exp_row["name"],
        status=exp_row["status"],
        random_seed=int(exp_row["random_seed"]),
        control=ctrl_stats,
        treatment=treat_stats,
        absolute_uplift_pp=abs_uplift,
        relative_uplift_pct=rel_uplift,
        ci_95_lower_pp=ci_low,
        ci_95_upper_pp=ci_high,
        bootstrap_ci_95_lower_pp=b_low,
        bootstrap_ci_95_upper_pp=b_high,
        p_value=p_val,
        is_statistically_significant=is_sig,
        additional_completed_transactions=add_orders,
        incremental_transaction_value=inc_ttv,
        estimated_incremental_contribution=inc_contrib,
        guardrails=guardrails,
        conclusion_status=conclusion_status,  # type: ignore[arg-type]
        executive_summary=exec_summary,
        next_recommendation=next_rec,
    )


def create_experiment(db: DatabaseManager, req: ExperimentCreateRequest) -> ExperimentRecord:
    merchant = db.fetch_merchant(req.merchant_id)
    if not merchant:
        raise ValueError(f"Merchant '{req.merchant_id}' not found")

    # Compliance guardrail: never permit EMI eligibility tests on carts < ₹3,000
    if req.intervention_type == "eligible_emi_prominence" and req.min_amount < 3000.0:
        raise ValueError(
            "Compliance guardrail: Eligible EMI experiments require min_amount >= ₹3,000 to avoid recommending unsuitable credit."
        )

    exp_id = f"EXP_{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now(timezone.utc).isoformat()
    row = {
        "experiment_id": exp_id,
        "merchant_id": req.merchant_id,
        "opportunity_id": req.opportunity_id,
        "name": req.name,
        "hypothesis": req.hypothesis,
        "intervention_type": req.intervention_type,
        "target_segment": req.target_segment,
        "min_amount": float(req.min_amount),
        "max_amount": float(req.max_amount),
        "treatment_allocation_pct": float(req.treatment_allocation_pct),
        "primary_metric": req.primary_metric,
        "guardrail_metrics_json": json.dumps(req.guardrail_metrics),
        "sample_size": int(req.sample_size),
        "random_seed": int(req.random_seed),
        "simulated_uplift_pp": req.simulated_uplift_pp,
        "offer_cost_per_treated_order": float(req.offer_cost_per_treated_order),
        "status": "draft",
        "created_at": now,
        "started_at": None,
        "completed_at": None,
        "progress_pct": 0.0,
        "report_json": None,
    }
    db.save_experiment(row)
    saved = db.fetch_experiment(exp_id)
    assert saved is not None
    return ExperimentRecord(**saved)


def _generate_simulated_assignments(
    db: DatabaseManager, exp_row: Dict[str, Any], fraction: float = 1.0
) -> List[Dict[str, Any]]:
    merchant = db.fetch_merchant(exp_row["merchant_id"])
    assert merchant is not None
    margin = float(merchant["gross_margin_rate"])
    refund_fee = float(merchant["refund_processing_fee"])

    eligible_txns = db.fetch_transactions(
        merchant_id=exp_row["merchant_id"],
        customer_segment=None if exp_row["target_segment"] == "All" else exp_row["target_segment"],
        min_amount=float(exp_row["min_amount"]),
        max_amount=float(exp_row["max_amount"]),
    )
    if len(eligible_txns) < 40:
        # Fallback to full merchant pool if tight filter has too few rows, preserving determinism
        eligible_txns = db.fetch_transactions(merchant_id=exp_row["merchant_id"])

    seed = int(exp_row["random_seed"])
    rng = np.random.default_rng(seed)

    # Deterministic sort & sample without replacement (or with replacement if sample_size > pool)
    eligible_txns = sorted(eligible_txns, key=lambda x: x["transaction_id"])
    target_n = max(40, int(round(int(exp_row["sample_size"]) * fraction)))
    replace = target_n > len(eligible_txns)
    chosen_indices = rng.choice(len(eligible_txns), size=target_n, replace=replace)

    preset = INTERVENTION_DEFAULTS.get(
        exp_row["intervention_type"],
        {"base_uplift_pp": 3.5, "payment_cost_delta_rate": 0.0, "refund_delta_pp": 0.0, "preferred_method": None},
    )
    uplift_pp = (
        float(exp_row["simulated_uplift_pp"])
        if exp_row.get("simulated_uplift_pp") is not None
        else float(preset["base_uplift_pp"])
    )
    offer_cost_per_order = float(exp_row.get("offer_cost_per_treated_order") or 0.0)
    treat_pct = float(exp_row["treatment_allocation_pct"])
    exp_id = exp_row["experiment_id"]

    assignments: List[Dict[str, Any]] = []
    for pos, idx in enumerate(chosen_indices):
        tx = eligible_txns[int(idx)]
        entity_key = f"{tx['customer_id']}:{tx['transaction_id']}:{pos}"
        group = deterministic_assign_group(seed, exp_id, entity_key, treat_pct)

        amount = float(tx["transaction_amount"])
        method = str(tx["payment_method"])
        pay_succ = int(tx["payment_success"])
        completed = int(tx["order_completed"])
        refund_status = str(tx["refund_status"])
        pay_cost = float(tx["applicable_payment_cost"])
        discount = float(tx["discount_amount"])
        offer_cost = 0.0

        if group == "treatment":
            # Simulated causal intervention applied only to treatment group
            if uplift_pp > 0 and completed == 0:
                if rng.random() < (uplift_pp / 100.0) / max(0.15, 1.0 - 0.65):
                    pay_succ = 1
                    completed = 1
                    if preset["preferred_method"] and rng.random() < 0.6:
                        method = str(preset["preferred_method"])
                    pay_cost = round(amount * max(0.003, (pay_cost / max(1.0, amount)) + float(preset["payment_cost_delta_rate"])), 2)
                    if exp_row["intervention_type"] == "eligible_emi_prominence":
                        pay_cost = round(amount * 0.0175, 2)
                    elif exp_row["intervention_type"] == "upi_intent_fastpath":
                        pay_cost = round(min(28.0, max(1.5, amount * 0.0032)), 2)
            elif uplift_pp < 0 and completed == 1:
                if rng.random() < abs(uplift_pp) / 100.0:
                    completed = 0
                    pay_succ = 0
                    pay_cost = 0.0

            if exp_row["intervention_type"] == "offer_rationalization":
                # Treatment removes blanket discount
                discount = 0.0
                offer_cost = 0.0
            elif completed == 1:
                offer_cost = offer_cost_per_order

            # Adjust refund probability under treatment
            ref_delta = float(preset["refund_delta_pp"]) / 100.0
            if completed == 1:
                if ref_delta < 0 and refund_status != "none" and rng.random() < abs(ref_delta) * 4.0:
                    refund_status = "none"
                elif ref_delta > 0 and refund_status == "none" and rng.random() < ref_delta:
                    refund_status = "refunded"
            else:
                refund_status = "none"

        net_contrib = compute_transaction_contribution(
            transaction_amount=amount,
            order_completed=completed,
            refund_status=refund_status,
            discount_amount=discount + offer_cost,
            applicable_payment_cost=pay_cost,
            gross_margin_rate=margin,
            refund_processing_fee=refund_fee,
        )

        assignments.append(
            {
                "experiment_id": exp_id,
                "transaction_id": tx["transaction_id"],
                "customer_id": tx["customer_id"],
                "assigned_group": group,
                "baseline_amount": amount,
                "payment_method": method,
                "payment_success": pay_succ,
                "order_completed": completed,
                "refund_status": refund_status,
                "applicable_payment_cost": pay_cost,
                "offer_cost": offer_cost,
                "net_contribution": net_contrib,
            }
        )

    return assignments


def start_experiment(db: DatabaseManager, experiment_id: str) -> ExperimentRecord:
    exp = _get_raw_experiment_row(db, experiment_id)
    if exp["status"] == "completed":
        return ExperimentRecord(**db.fetch_experiment(experiment_id))  # type: ignore[arg-type]

    now = datetime.now(timezone.utc).isoformat()
    exp["status"] = "running"
    exp["started_at"] = exp["started_at"] or now
    exp["progress_pct"] = 50.0

    # Generate interim 50% sample so monitoring shows live interim telemetry
    assignments = _generate_simulated_assignments(db, exp, fraction=0.5)
    db.replace_experiment_assignments(experiment_id, assignments)
    report = _build_report_from_assignments(exp, assignments)
    exp["report_json"] = report.model_dump_json()
    db.save_experiment(exp)
    return ExperimentRecord(**db.fetch_experiment(experiment_id))  # type: ignore[arg-type]


def complete_experiment(db: DatabaseManager, experiment_id: str) -> ExperimentRecord:
    exp = _get_raw_experiment_row(db, experiment_id)
    now = datetime.now(timezone.utc).isoformat()
    exp["status"] = "completed"
    exp["started_at"] = exp["started_at"] or now
    exp["completed_at"] = now
    exp["progress_pct"] = 100.0

    assignments = _generate_simulated_assignments(db, exp, fraction=1.0)
    db.replace_experiment_assignments(experiment_id, assignments)
    report = _build_report_from_assignments(exp, assignments)
    exp["report_json"] = report.model_dump_json()
    db.save_experiment(exp)
    return ExperimentRecord(**db.fetch_experiment(experiment_id))  # type: ignore[arg-type]


def _get_raw_experiment_row(db: DatabaseManager, experiment_id: str) -> Dict[str, Any]:
    with db.connection() as conn:
        row = conn.execute(
            "SELECT * FROM experiments WHERE experiment_id = ?",
            (experiment_id,),
        ).fetchone()
        if not row:
            raise ValueError(f"Experiment '{experiment_id}' not found")
        return dict(row)


def list_experiments(db: DatabaseManager, merchant_id: Optional[str] = None) -> List[ExperimentRecord]:
    return [ExperimentRecord(**r) for r in db.fetch_experiments(merchant_id=merchant_id)]


def get_experiment(db: DatabaseManager, experiment_id: str) -> ExperimentRecord:
    row = db.fetch_experiment(experiment_id)
    if not row:
        raise ValueError(f"Experiment '{experiment_id}' not found")
    return ExperimentRecord(**row)


def seed_initial_experiment(db: DatabaseManager) -> None:
    """Seed one historical completed baseline experiment on Electronics so Impact Reports & Copilot have immediate history."""
    existing = db.fetch_experiments(merchant_id="merch_elec_mumbai")
    if existing:
        return
    req = ExperimentCreateRequest(
        merchant_id="merch_elec_mumbai",
        opportunity_id="merch_elec_mumbai_opp_mobile_web_upi",
        name="Checkout Payment Order Clarity Test (Historical)",
        hypothesis="Reordering checkout copy without changing payment options yields minor lift — testing whether sample is sufficient.",
        intervention_type="checkout_copy_clarity",
        target_segment="All",
        min_amount=1000.0,
        max_amount=500000.0,
        treatment_allocation_pct=50.0,
        primary_metric="checkout_conversion_rate",
        guardrail_metrics=["refund_rate", "net_contribution_per_attempt", "payment_failure_rate"],
        sample_size=600,
        random_seed=20261201,
        simulated_uplift_pp=1.2,
        offer_cost_per_treated_order=0.0,
    )
    created = create_experiment(db, req)
    complete_experiment(db, created.experiment_id)
