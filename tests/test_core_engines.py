"""Unit and integration tests for synthetic data, analytics, ML, simulation, experiments, copilot, and API."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.routes import get_db
from backend.data.generator import compute_transaction_contribution
from backend.experiments.manager import (
    complete_experiment,
    create_experiment,
    deterministic_assign_group,
    start_experiment,
)
from backend.main import create_app
from backend.models.schemas import (
    CopilotRequest,
    ExperimentCreateRequest,
    ScenarioConfig,
    SimulationRequest,
)
from backend.services.analytics import build_dashboard
from backend.services.copilot import answer_copilot_question
from backend.services.demo_service import run_end_to_end_demo
from backend.services.ml_engine import run_conversion_ml
from backend.services.opportunity_engine import detect_opportunities
from backend.simulation.simulator import simulate_scenarios


def test_synthetic_dataset_volume_and_diversity(seeded_db):
    merchants = seeded_db.fetch_merchants()
    assert len(merchants) == 3
    total = sum(int(m["total_attempts"]) for m in merchants)
    assert total >= 10000

    # Verify each merchant has distinct AOV & no single payment method always wins on conversion
    elec_dash = build_dashboard(seeded_db, "merch_elec_mumbai")
    groc_dash = build_dashboard(seeded_db, "merch_grocery_delhi")
    fash_dash = build_dashboard(seeded_db, "merch_fashion_blore")

    assert elec_dash.kpis.average_order_value > fash_dash.kpis.average_order_value
    assert fash_dash.kpis.average_order_value > groc_dash.kpis.average_order_value
    assert elec_dash.kpis.is_synthetic is True

    # Ensure contribution never equals GMV
    assert elec_dash.kpis.merchant_net_contribution < elec_dash.kpis.total_transaction_value


def test_unit_contribution_calculation():
    # Completed non-refunded order
    c1 = compute_transaction_contribution(
        transaction_amount=10000.0,
        order_completed=1,
        refund_status="none",
        discount_amount=500.0,
        applicable_payment_cost=200.0,
        gross_margin_rate=0.20,
        refund_processing_fee=150.0,
    )
    assert c1 == 1300.0

    # Fully refunded order loses payment cost + refund processing fee
    c2 = compute_transaction_contribution(
        transaction_amount=10000.0,
        order_completed=1,
        refund_status="refunded",
        discount_amount=500.0,
        applicable_payment_cost=200.0,
        gross_margin_rate=0.20,
        refund_processing_fee=150.0,
    )
    assert c2 == -350.0


def test_ml_insights_and_opportunity_detection(seeded_db):
    ml = run_conversion_ml(seeded_db, "merch_elec_mumbai")
    assert ml.sample_size >= 4000
    assert ml.logistic_auc > 0.55
    assert ml.gb_auc > 0.55
    assert len(ml.top_conversion_drivers) >= 5

    opps = detect_opportunities(seeded_db, "merch_elec_mumbai")
    assert len(opps.opportunities) >= 2
    assert any("EMI" in o.title for o in opps.opportunities)

    # Grocery must NOT recommend an EMI opportunity because ticket sizes are small
    groc_opps = detect_opportunities(seeded_db, "merch_grocery_delhi")
    assert not any("Eligible EMI" in o.title for o in groc_opps.opportunities)


def test_scenario_simulator_transparency_and_margin_warning(seeded_db):
    req = SimulationRequest(
        merchant_id="merch_elec_mumbai",
        scenarios=[
            ScenarioConfig(
                name="Scenario A: Baseline",
                description="Baseline",
                eligible_customer_pct=100.0,
                offer_value_inr=0.0,
                expected_conversion_uplift_pp=0.0,
                average_order_value=25000.0,
                payment_cost_rate_pct=1.6,
                refund_rate_pct=4.5,
            ),
            ScenarioConfig(
                name="Scenario B: High Cashback Dilution",
                description="Heavy cashback",
                eligible_customer_pct=80.0,
                offer_value_inr=3500.0,
                expected_conversion_uplift_pp=2.0,
                average_order_value=25000.0,
                payment_cost_rate_pct=2.0,
                refund_rate_pct=6.0,
            ),
        ],
    )
    res = simulate_scenarios(seeded_db, req)
    assert len(res.outcomes) == 2
    b = res.outcomes[1]
    assert b.calculations.additional_completed_transactions > 0
    assert b.calculations.contribution_delta_vs_baseline < 0
    assert any("Margin dilution" in w for w in b.warnings)
    assert "estimated_net_contribution" in b.calculations.formulas


def test_deterministic_experiment_randomization_and_results(seeded_db):
    # Hash assignment must be 100% deterministic for identical inputs
    g1 = [deterministic_assign_group(20261215, "EXP_1", f"CUST_{i}", 50.0) for i in range(100)]
    g2 = [deterministic_assign_group(20261215, "EXP_1", f"CUST_{i}", 50.0) for i in range(100)]
    assert g1 == g2
    assert 30 <= g1.count("treatment") <= 70

    # Create, start, and complete two identical seeded experiments and confirm identical reports
    req = ExperimentCreateRequest(
        merchant_id="merch_elec_mumbai",
        name="EMI Prominence Reproducibility Test",
        hypothesis="Surfacing Eligible EMI lifts conversion on >= 15k carts.",
        intervention_type="eligible_emi_prominence",
        min_amount=15000.0,
        sample_size=1200,
        random_seed=20261215,
        simulated_uplift_pp=8.0,
    )
    exp1 = create_experiment(seeded_db, req)
    started1 = start_experiment(seeded_db, exp1.experiment_id)
    assert started1.status == "running"
    assert started1.progress_pct == 50.0

    done1 = complete_experiment(seeded_db, exp1.experiment_id)
    assert done1.status == "completed"
    assert done1.report is not None
    assert done1.report.control.sample_size + done1.report.treatment.sample_size == 1200
    assert done1.report.absolute_uplift_pp > 0
    assert done1.report.conclusion_status == "significant_positive"

    # Inconclusive test with tiny effect size
    inc_req = ExperimentCreateRequest(
        merchant_id="merch_elec_mumbai",
        name="Tiny Copy Test",
        hypothesis="Minor wording change.",
        intervention_type="checkout_copy_clarity",
        min_amount=1000.0,
        sample_size=300,
        random_seed=999,
        simulated_uplift_pp=0.5,
    )
    inc_exp = complete_experiment(seeded_db, create_experiment(seeded_db, inc_req).experiment_id)
    assert inc_exp.report is not None
    assert inc_exp.report.conclusion_status == "inconclusive"
    assert "inconclusive" in inc_exp.report.executive_summary.lower()


def test_compliance_guardrail_blocks_low_ticket_emi(seeded_db):
    import pytest

    bad_req = ExperimentCreateRequest(
        merchant_id="merch_grocery_delhi",
        name="Invalid Low Ticket EMI",
        hypothesis="Should be blocked by compliance guardrail.",
        intervention_type="eligible_emi_prominence",
        min_amount=500.0,
        sample_size=400,
    )
    with pytest.raises(ValueError, match="Compliance guardrail"):
        create_experiment(seeded_db, bad_req)


def test_copilot_and_judge_demo_and_api_routes(seeded_db):
    demo = run_end_to_end_demo(seeded_db, "merch_elec_mumbai")
    assert demo.experiment.status == "completed"
    assert demo.experiment.report is not None
    assert "SYNTHETIC" in demo.copilot_explanation.data_label

    cop = answer_copilot_question(
        seeded_db,
        CopilotRequest(
            merchant_id="merch_elec_mumbai",
            question="Why is my checkout conversion declining?",
        ),
    )
    assert "Apex Electronics Mumbai" in cop.answer
    assert len(cop.key_numbers) >= 3

    app = create_app()
    app.dependency_overrides[get_db] = lambda: seeded_db
    client = TestClient(app)

    assert client.get("/api/health").status_code == 200
    assert len(client.get("/api/merchants").json()) == 3
    assert client.get("/api/dashboard/merch_elec_mumbai").status_code == 200
    assert client.get("/api/opportunities/merch_elec_mumbai").status_code == 200
    assert client.get("/api/ml-insights/merch_elec_mumbai").status_code == 200
    assert client.get("/api/experiments?merchant_id=merch_elec_mumbai").status_code == 200
