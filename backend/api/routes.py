"""Modular REST API endpoints for Paytm Merchant Mix Experiment Engine."""

from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.config import get_settings
from backend.data.database import DatabaseManager
from backend.data.generator import seed_database
from backend.experiments.manager import (
    complete_experiment,
    create_experiment,
    get_experiment,
    list_experiments,
    seed_initial_experiment,
    start_experiment,
)
from backend.models.schemas import (
    CopilotRequest,
    CopilotResponse,
    DashboardResponse,
    DemoRunResponse,
    ExperimentCreateRequest,
    ExperimentRecord,
    MerchantProfile,
    MLInsightsResponse,
    OpportunityListResponse,
    SimulationRequest,
    SimulationResponse,
)
from backend.services.analytics import build_dashboard
from backend.services.copilot import answer_copilot_question
from backend.services.demo_service import reset_demo_environment, run_end_to_end_demo
from backend.services.ml_engine import run_conversion_ml
from backend.services.opportunity_engine import detect_opportunities
from backend.simulation.simulator import simulate_scenarios


router = APIRouter(prefix="/api", tags=["Paytm Merchant Mix Engine"])


def get_db() -> DatabaseManager:
    db = DatabaseManager()
    if not db.has_data():
        settings = get_settings()
        seed_database(db, seed=settings.default_random_seed)
        seed_initial_experiment(db)
    return db


@router.get("/health")
def health_check(db: DatabaseManager = Depends(get_db)) -> dict:
    merchants = db.fetch_merchants()
    return {
        "status": "ok",
        "service": "Paytm Merchant Mix Experiment Engine",
        "team": "bonz.ai",
        "data_label": "SYNTHETIC",
        "merchants_loaded": len(merchants),
        "total_synthetic_attempts": sum(int(m["total_attempts"]) for m in merchants),
    }


@router.get("/merchants", response_model=List[MerchantProfile])
def get_merchants(db: DatabaseManager = Depends(get_db)) -> List[MerchantProfile]:
    rows = db.fetch_merchants()
    return [
        MerchantProfile(
            merchant_id=r["merchant_id"],
            name=r["name"],
            category=r["category"],
            city=r["city"],
            gross_margin_rate=float(r["gross_margin_rate"]),
            refund_processing_fee=float(r["refund_processing_fee"]),
            description=r["description"],
            total_attempts=int(r["total_attempts"]),
            is_synthetic=bool(r["is_synthetic"]),
        )
        for r in rows
    ]


@router.get("/dashboard/{merchant_id}", response_model=DashboardResponse)
def get_dashboard(
    merchant_id: str,
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    payment_method: Optional[str] = Query(default=None),
    min_amount: Optional[float] = Query(default=None),
    max_amount: Optional[float] = Query(default=None),
    customer_segment: Optional[str] = Query(default=None),
    db: DatabaseManager = Depends(get_db),
) -> DashboardResponse:
    try:
        return build_dashboard(
            db=db,
            merchant_id=merchant_id,
            start_date=start_date,
            end_date=end_date,
            category=category,
            payment_method=payment_method,
            min_amount=min_amount,
            max_amount=max_amount,
            customer_segment=customer_segment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/ml-insights/{merchant_id}", response_model=MLInsightsResponse)
def get_ml_insights(merchant_id: str, db: DatabaseManager = Depends(get_db)) -> MLInsightsResponse:
    try:
        return run_conversion_ml(db, merchant_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/opportunities/{merchant_id}", response_model=OpportunityListResponse)
def get_opportunities(merchant_id: str, db: DatabaseManager = Depends(get_db)) -> OpportunityListResponse:
    try:
        return detect_opportunities(db, merchant_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/simulate", response_model=SimulationResponse)
def run_simulation(req: SimulationRequest, db: DatabaseManager = Depends(get_db)) -> SimulationResponse:
    try:
        return simulate_scenarios(db, req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/experiments", response_model=List[ExperimentRecord])
def api_list_experiments(
    merchant_id: Optional[str] = Query(default=None),
    db: DatabaseManager = Depends(get_db),
) -> List[ExperimentRecord]:
    return list_experiments(db, merchant_id=merchant_id)


@router.post("/experiments", response_model=ExperimentRecord, status_code=201)
def api_create_experiment(
    req: ExperimentCreateRequest,
    db: DatabaseManager = Depends(get_db),
) -> ExperimentRecord:
    try:
        return create_experiment(db, req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/experiments/{experiment_id}", response_model=ExperimentRecord)
def api_get_experiment(experiment_id: str, db: DatabaseManager = Depends(get_db)) -> ExperimentRecord:
    try:
        return get_experiment(db, experiment_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/experiments/{experiment_id}/start", response_model=ExperimentRecord)
def api_start_experiment(experiment_id: str, db: DatabaseManager = Depends(get_db)) -> ExperimentRecord:
    try:
        return start_experiment(db, experiment_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/experiments/{experiment_id}/complete", response_model=ExperimentRecord)
def api_complete_experiment(experiment_id: str, db: DatabaseManager = Depends(get_db)) -> ExperimentRecord:
    try:
        return complete_experiment(db, experiment_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/copilot/ask", response_model=CopilotResponse)
def api_ask_copilot(req: CopilotRequest, db: DatabaseManager = Depends(get_db)) -> CopilotResponse:
    try:
        return answer_copilot_question(db, req)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/demo/reset")
def api_demo_reset(db: DatabaseManager = Depends(get_db)) -> dict:
    count = reset_demo_environment(db)
    return {
        "status": "reset_complete",
        "synthetic_transactions_generated": count,
        "data_label": "SYNTHETIC",
    }


@router.post("/demo/run", response_model=DemoRunResponse)
def api_demo_run(
    merchant_id: str = Query(default="merch_elec_mumbai"),
    db: DatabaseManager = Depends(get_db),
) -> DemoRunResponse:
    try:
        return run_end_to_end_demo(db, merchant_id=merchant_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
