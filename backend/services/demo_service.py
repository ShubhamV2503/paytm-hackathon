"""Judge Demo orchestrator and demo reset service."""

from __future__ import annotations

from backend.config import get_settings
from backend.data.database import DatabaseManager
from backend.data.generator import seed_database
from backend.experiments.manager import (
    complete_experiment,
    create_experiment,
    seed_initial_experiment,
)
from backend.models.schemas import (
    CopilotRequest,
    DemoRunResponse,
    ExperimentCreateRequest,
    ScenarioConfig,
    SimulationRequest,
)
from backend.services.copilot import answer_copilot_question
from backend.services.opportunity_engine import detect_opportunities
from backend.simulation.simulator import simulate_scenarios


def reset_demo_environment(db: DatabaseManager) -> int:
    """Reset synthetic database to deterministic initial hackathon state."""
    settings = get_settings()
    inserted = seed_database(db, seed=settings.default_random_seed, force=True)
    seed_initial_experiment(db)
    return inserted


def run_end_to_end_demo(
    db: DatabaseManager, merchant_id: str = "merch_elec_mumbai"
) -> DemoRunResponse:
    """One-click repeatable IDENTIFY -> SIMULATE -> EXPERIMENT -> MEASURE -> LEARN demo."""
    opps = detect_opportunities(db, merchant_id)
    if not opps.opportunities:
        raise ValueError(f"No opportunities found for merchant '{merchant_id}'")

    # Prefer the high-value Eligible EMI opportunity on electronics, else top priority
    opp = next(
        (o for o in opps.opportunities if "emi" in o.opportunity_id),
        opps.opportunities[0],
    )

    # Simulate Baseline vs Eligible EMI vs Blanket Discount
    sim_req = SimulationRequest(
        merchant_id=merchant_id,
        min_amount=float(opp.recommended_experiment.get("min_amount", 15000.0)),
        scenarios=[
            ScenarioConfig(
                name="Scenario A: Existing Payment Mix",
                description="Observed historical checkout experience without intervention.",
                payment_focus="All Methods",
                eligible_customer_pct=100.0,
                offer_value_inr=0.0,
                expected_conversion_uplift_pp=0.0,
                average_order_value=float(opp.supporting_data.get("high_value_aov_inr", 32000.0)),
                payment_cost_rate_pct=1.65,
                refund_rate_pct=4.5,
            ),
            ScenarioConfig(
                name="Scenario B: Eligible EMI Prominence",
                description="Surface pre-calculated Eligible EMI alongside Cards/UPI for >= ₹15,000 orders.",
                payment_focus="Eligible EMI",
                eligible_customer_pct=65.0,
                offer_value_inr=0.0,
                expected_conversion_uplift_pp=6.5,
                average_order_value=float(opp.supporting_data.get("high_value_aov_inr", 32000.0)),
                payment_cost_rate_pct=1.75,
                refund_rate_pct=3.9,
            ),
            ScenarioConfig(
                name="Scenario C: Blanket ₹1,200 Cashback Offer",
                description="Flat ₹1,200 instant discount across eligible carts (margin stress test).",
                payment_focus="Credit Card + UPI",
                eligible_customer_pct=65.0,
                offer_value_inr=1200.0,
                expected_conversion_uplift_pp=7.2,
                average_order_value=float(opp.supporting_data.get("high_value_aov_inr", 32000.0)),
                payment_cost_rate_pct=1.95,
                refund_rate_pct=6.2,
            ),
        ],
    )
    simulation = simulate_scenarios(db, sim_req)

    rec = opp.recommended_experiment
    exp_req = ExperimentCreateRequest(
        merchant_id=merchant_id,
        opportunity_id=opp.opportunity_id,
        name=f"[Judge Demo] {rec['name']}",
        hypothesis=rec["hypothesis"],
        intervention_type=rec["intervention_type"],
        target_segment=rec.get("target_segment", "All"),
        min_amount=float(rec.get("min_amount", 15000.0)),
        max_amount=float(rec.get("max_amount", 500000.0)),
        treatment_allocation_pct=50.0,
        primary_metric=rec.get("primary_metric", "checkout_conversion_rate"),
        guardrail_metrics=rec.get(
            "guardrail_metrics",
            ["refund_rate", "net_contribution_per_attempt", "payment_failure_rate"],
        ),
        sample_size=int(rec.get("sample_size", 1400)),
        random_seed=20261215,
        simulated_uplift_pp=7.5,
        offer_cost_per_treated_order=0.0,
    )
    created = create_experiment(db, exp_req)
    completed = complete_experiment(db, created.experiment_id)

    copilot_resp = answer_copilot_question(
        db,
        CopilotRequest(
            merchant_id=merchant_id,
            question="Explain my experiment results in simple language.",
            experiment_id=completed.experiment_id,
        ),
    )

    return DemoRunResponse(
        merchant_id=merchant_id,
        opportunity_used=opp,
        simulation=simulation,
        experiment=completed,
        copilot_explanation=copilot_resp,
        message=(
            f"Judge Demo completed end-to-end (Identify → Simulate → Experiment → Measure → Learn) "
            f"for {merchant_id} with deterministic seed 20261215."
        ),
    )
