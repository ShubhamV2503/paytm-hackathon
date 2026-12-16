"""Pydantic v2 request and response models for the Paytm Merchant Mix Experiment Engine."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class MerchantProfile(BaseModel):
    merchant_id: str
    name: str
    category: Literal["electronics", "fashion", "grocery"]
    city: str
    gross_margin_rate: float
    refund_processing_fee: float
    description: str
    total_attempts: int = 0
    is_synthetic: bool = True


class DashboardFilters(BaseModel):
    merchant_id: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    category: Optional[str] = None
    payment_method: Optional[str] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    customer_segment: Optional[str] = None


class KPIOverview(BaseModel):
    total_payment_attempts: int
    successful_transactions: int
    failed_transactions: int
    completed_orders: int
    checkout_conversion_rate: float
    payment_success_rate: float
    total_transaction_value: float
    average_order_value: float
    refund_rate: float
    refund_count: int
    total_payment_cost: float
    total_discount_cost: float
    merchant_net_contribution: float
    contribution_margin_pct: float
    is_synthetic: bool = True


class PaymentMethodMetric(BaseModel):
    payment_method: str
    attempts: int
    attempt_share_pct: float
    successful_transactions: int
    completed_orders: int
    conversion_rate: float
    total_transaction_value: float
    average_transaction_value: float
    applicable_payment_cost: float
    discount_amount: float
    refund_rate: float
    merchant_contribution: float


class DailyTrendPoint(BaseModel):
    date: str
    attempts: int
    successful_transactions: int
    failed_transactions: int
    completed_orders: int
    conversion_rate: float
    transaction_value: float
    merchant_contribution: float


class FailureReasonMetric(BaseModel):
    reason: str
    count: int
    share_pct: float


class SegmentMetric(BaseModel):
    customer_segment: str
    attempts: int
    completed_orders: int
    conversion_rate: float
    average_order_value: float
    refund_rate: float
    merchant_contribution: float


class DashboardResponse(BaseModel):
    merchant: MerchantProfile
    kpis: KPIOverview
    payment_method_metrics: List[PaymentMethodMetric]
    daily_trends: List[DailyTrendPoint]
    failure_reasons: List[FailureReasonMetric]
    segment_metrics: List[SegmentMetric]
    available_segments: List[str]
    available_payment_methods: List[str]
    date_bounds: Dict[str, str]
    data_label: str = "SYNTHETIC"


class FeatureImportanceItem(BaseModel):
    feature: str
    label: str
    importance: float
    direction: Literal["positive", "negative", "mixed"]


class SegmentPredictionItem(BaseModel):
    segment: str
    attempts: int
    observed_conversion_rate: float
    predicted_conversion_rate: float
    avg_order_value: float
    avg_net_contribution: float


class MLInsightsResponse(BaseModel):
    merchant_id: str
    logistic_auc: float
    gb_auc: float
    logistic_accuracy: float
    gb_accuracy: float
    sample_size: int
    top_conversion_drivers: List[FeatureImportanceItem]
    segment_predictions: List[SegmentPredictionItem]
    model_notes: List[str]
    data_label: str = "SYNTHETIC"


class Opportunity(BaseModel):
    opportunity_id: str
    merchant_id: str
    title: str
    category: str
    business_problem: str
    supporting_data: Dict[str, Any]
    affected_segment: str
    affected_attempts: int
    recommended_intervention: str
    expected_impact_range: str
    expected_uplift_min_pp: float
    expected_uplift_max_pp: float
    expected_incremental_contribution: float
    confidence_level: Literal["High", "Moderate", "Low"]
    uncertainty_note: str
    potential_risks: List[str]
    recommended_experiment: Dict[str, Any]
    priority_score: float
    compliance_note: str


class OpportunityListResponse(BaseModel):
    merchant_id: str
    opportunities: List[Opportunity]
    generated_from_rows: int
    data_label: str = "SYNTHETIC"


class ScenarioConfig(BaseModel):
    name: str
    description: str
    payment_focus: str = "All Methods"
    eligible_customer_pct: float = Field(ge=0.0, le=100.0)
    offer_value_inr: float = Field(ge=0.0, le=20000.0)
    expected_conversion_uplift_pp: float = Field(ge=-25.0, le=35.0)
    average_order_value: float = Field(gt=0.0, le=500000.0)
    payment_cost_rate_pct: float = Field(ge=0.0, le=10.0)
    refund_rate_pct: float = Field(ge=0.0, le=50.0)


class SimulationRequest(BaseModel):
    merchant_id: str
    customer_segment: Optional[str] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    scenarios: List[ScenarioConfig] = Field(min_length=2, max_length=3)


class ScenarioCalculationTrace(BaseModel):
    observed_attempts: int
    observed_baseline_conversion_pct: float
    observed_baseline_aov: float
    eligible_attempts: int
    simulated_conversion_pct: float
    expected_completed_transactions: int
    additional_completed_transactions: int
    expected_transaction_value: float
    gross_margin_before_costs: float
    offer_expenditure: float
    applicable_payment_costs: float
    refund_leakage_cost: float
    estimated_net_contribution: float
    contribution_delta_vs_baseline: float
    roi_on_offer_pct: Optional[float] = None
    formulas: Dict[str, str]


class ScenarioOutcome(BaseModel):
    scenario_name: str
    description: str
    is_baseline: bool
    observed_metrics: Dict[str, float]
    simulated_assumptions: Dict[str, float]
    calculations: ScenarioCalculationTrace
    warnings: List[str]


class SimulationResponse(BaseModel):
    merchant_id: str
    merchant_name: str
    gross_margin_rate: float
    baseline_summary: Dict[str, float]
    outcomes: List[ScenarioOutcome]
    disclaimer: str = (
        "Observed metrics reflect SYNTHETIC historical transactions; Scenario B and C "
        "projections depend on user-configured assumptions and are not causal proof."
    )


class ExperimentCreateRequest(BaseModel):
    merchant_id: str
    opportunity_id: Optional[str] = None
    name: str = Field(min_length=3, max_length=140)
    hypothesis: str = Field(min_length=5, max_length=500)
    intervention_type: str = Field(
        default="eligible_emi_prominence",
        description="e.g. eligible_emi_prominence, upi_intent_fastpath, targeted_upi_incentive, checkout_copy_clarity",
    )
    target_segment: str = "All"
    min_amount: float = 0.0
    max_amount: float = 500000.0
    treatment_allocation_pct: float = Field(default=50.0, ge=10.0, le=90.0)
    primary_metric: str = "checkout_conversion_rate"
    guardrail_metrics: List[str] = Field(
        default_factory=lambda: ["refund_rate", "net_contribution_per_attempt", "payment_failure_rate"]
    )
    sample_size: int = Field(default=1200, ge=100, le=10000)
    random_seed: int = Field(default=20261215, ge=1, le=2147483647)
    simulated_uplift_pp: Optional[float] = Field(default=None, ge=-15.0, le=25.0)
    offer_cost_per_treated_order: float = Field(default=0.0, ge=0.0, le=5000.0)


class GroupStats(BaseModel):
    group_name: Literal["control", "treatment"]
    sample_size: int
    completed_orders: int
    payment_successes: int
    conversion_rate: float
    payment_success_rate: float
    refund_rate: float
    average_order_value: float
    total_transaction_value: float
    total_payment_cost: float
    total_offer_cost: float
    net_contribution: float
    net_contribution_per_attempt: float


class GuardrailResult(BaseModel):
    metric: str
    control_value: float
    treatment_value: float
    delta: float
    status: Literal["passed", "watch", "breached"]
    note: str


class ExperimentImpactReport(BaseModel):
    experiment_id: str
    merchant_id: str
    name: str
    status: Literal["draft", "running", "completed"]
    random_seed: int
    control: GroupStats
    treatment: GroupStats
    absolute_uplift_pp: float
    relative_uplift_pct: float
    ci_95_lower_pp: float
    ci_95_upper_pp: float
    bootstrap_ci_95_lower_pp: float
    bootstrap_ci_95_upper_pp: float
    p_value: float
    is_statistically_significant: bool
    additional_completed_transactions: float
    incremental_transaction_value: float
    estimated_incremental_contribution: float
    guardrails: List[GuardrailResult]
    conclusion_status: Literal["significant_positive", "inconclusive", "significant_negative", "guardrail_alert"]
    executive_summary: str
    next_recommendation: str
    is_simulated: bool = True


class ExperimentRecord(BaseModel):
    experiment_id: str
    merchant_id: str
    opportunity_id: Optional[str] = None
    name: str
    hypothesis: str
    intervention_type: str
    target_segment: str
    min_amount: float
    max_amount: float
    treatment_allocation_pct: float
    primary_metric: str
    guardrail_metrics: List[str]
    sample_size: int
    random_seed: int
    status: Literal["draft", "running", "completed"]
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    progress_pct: float = 0.0
    report: Optional[ExperimentImpactReport] = None


class CopilotMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class CopilotRequest(BaseModel):
    merchant_id: str
    question: str = Field(min_length=2, max_length=1000)
    experiment_id: Optional[str] = None
    history: List[CopilotMessage] = Field(default_factory=list)


class CopilotResponse(BaseModel):
    merchant_id: str
    provider_used: str
    answer: str
    key_numbers: List[Dict[str, str]]
    suggested_actions: List[str]
    suggested_followups: List[str]
    data_label: str = "SYNTHETIC"


class DemoRunResponse(BaseModel):
    merchant_id: str
    opportunity_used: Opportunity
    simulation: SimulationResponse
    experiment: ExperimentRecord
    copilot_explanation: CopilotResponse
    message: str
