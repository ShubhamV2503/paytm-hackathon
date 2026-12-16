export type NavTab =
  | 'overview'
  | 'intelligence'
  | 'opportunities'
  | 'simulator'
  | 'experiments'
  | 'impact'
  | 'copilot'
  | 'settings';

export interface MerchantProfile {
  merchant_id: string;
  name: string;
  category: 'electronics' | 'fashion' | 'grocery';
  city: string;
  gross_margin_rate: number;
  refund_processing_fee: number;
  description: string;
  total_attempts: number;
  is_synthetic: boolean;
}

export interface KPIOverview {
  total_payment_attempts: number;
  successful_transactions: number;
  failed_transactions: number;
  completed_orders: number;
  checkout_conversion_rate: number;
  payment_success_rate: number;
  total_transaction_value: number;
  average_order_value: number;
  refund_rate: number;
  refund_count: number;
  total_payment_cost: number;
  total_discount_cost: number;
  merchant_net_contribution: number;
  contribution_margin_pct: number;
  is_synthetic: boolean;
}

export interface PaymentMethodMetric {
  payment_method: string;
  attempts: number;
  attempt_share_pct: number;
  successful_transactions: number;
  completed_orders: number;
  conversion_rate: number;
  total_transaction_value: number;
  average_transaction_value: number;
  applicable_payment_cost: number;
  discount_amount: number;
  refund_rate: number;
  merchant_contribution: number;
}

export interface DailyTrendPoint {
  date: string;
  attempts: number;
  successful_transactions: number;
  failed_transactions: number;
  completed_orders: number;
  conversion_rate: number;
  transaction_value: number;
  merchant_contribution: number;
}

export interface FailureReasonMetric {
  reason: string;
  count: number;
  share_pct: number;
}

export interface SegmentMetric {
  customer_segment: string;
  attempts: number;
  completed_orders: number;
  conversion_rate: number;
  average_order_value: number;
  refund_rate: number;
  merchant_contribution: number;
}

export interface DashboardResponse {
  merchant: MerchantProfile;
  kpis: KPIOverview;
  payment_method_metrics: PaymentMethodMetric[];
  daily_trends: DailyTrendPoint[];
  failure_reasons: FailureReasonMetric[];
  segment_metrics: SegmentMetric[];
  available_segments: string[];
  available_payment_methods: string[];
  date_bounds: { min_date: string; max_date: string };
  data_label: string;
}

export interface FeatureImportanceItem {
  feature: string;
  label: string;
  importance: number;
  direction: 'positive' | 'negative' | 'mixed';
}

export interface SegmentPredictionItem {
  segment: string;
  attempts: number;
  observed_conversion_rate: number;
  predicted_conversion_rate: number;
  avg_order_value: number;
  avg_net_contribution: number;
}

export interface MLInsightsResponse {
  merchant_id: string;
  logistic_auc: number;
  gb_auc: number;
  logistic_accuracy: number;
  gb_accuracy: number;
  sample_size: number;
  top_conversion_drivers: FeatureImportanceItem[];
  segment_predictions: SegmentPredictionItem[];
  model_notes: string[];
  data_label: string;
}

export interface Opportunity {
  opportunity_id: string;
  merchant_id: string;
  title: string;
  category: string;
  business_problem: string;
  supporting_data: Record<string, any>;
  affected_segment: string;
  affected_attempts: number;
  recommended_intervention: string;
  expected_impact_range: string;
  expected_uplift_min_pp: number;
  expected_uplift_max_pp: number;
  expected_incremental_contribution: number;
  confidence_level: 'High' | 'Moderate' | 'Low';
  uncertainty_note: string;
  potential_risks: string[];
  recommended_experiment: Record<string, any>;
  priority_score: number;
  compliance_note: string;
}

export interface OpportunityListResponse {
  merchant_id: string;
  opportunities: Opportunity[];
  generated_from_rows: number;
  data_label: string;
}

export interface ScenarioConfig {
  name: string;
  description: string;
  payment_focus: string;
  eligible_customer_pct: number;
  offer_value_inr: number;
  expected_conversion_uplift_pp: number;
  average_order_value: number;
  payment_cost_rate_pct: number;
  refund_rate_pct: number;
}

export interface ScenarioCalculationTrace {
  observed_attempts: number;
  observed_baseline_conversion_pct: number;
  observed_baseline_aov: number;
  eligible_attempts: number;
  simulated_conversion_pct: number;
  expected_completed_transactions: number;
  additional_completed_transactions: number;
  expected_transaction_value: number;
  gross_margin_before_costs: number;
  offer_expenditure: number;
  applicable_payment_costs: number;
  refund_leakage_cost: number;
  estimated_net_contribution: number;
  contribution_delta_vs_baseline: number;
  roi_on_offer_pct: number | null;
  formulas: Record<string, string>;
}

export interface ScenarioOutcome {
  scenario_name: string;
  description: string;
  is_baseline: boolean;
  observed_metrics: Record<string, number>;
  simulated_assumptions: Record<string, number>;
  calculations: ScenarioCalculationTrace;
  warnings: string[];
}

export interface SimulationResponse {
  merchant_id: string;
  merchant_name: string;
  gross_margin_rate: number;
  baseline_summary: Record<string, number>;
  outcomes: ScenarioOutcome[];
  disclaimer: string;
}

export interface GroupStats {
  group_name: 'control' | 'treatment';
  sample_size: number;
  completed_orders: number;
  payment_successes: number;
  conversion_rate: number;
  payment_success_rate: number;
  refund_rate: number;
  average_order_value: number;
  total_transaction_value: number;
  total_payment_cost: number;
  total_offer_cost: number;
  net_contribution: number;
  net_contribution_per_attempt: number;
}

export interface GuardrailResult {
  metric: string;
  control_value: number;
  treatment_value: number;
  delta: number;
  status: 'passed' | 'watch' | 'breached';
  note: string;
}

export interface ExperimentImpactReport {
  experiment_id: string;
  merchant_id: string;
  name: string;
  status: 'draft' | 'running' | 'completed';
  random_seed: number;
  control: GroupStats;
  treatment: GroupStats;
  absolute_uplift_pp: number;
  relative_uplift_pct: number;
  ci_95_lower_pp: number;
  ci_95_upper_pp: number;
  bootstrap_ci_95_lower_pp: number;
  bootstrap_ci_95_upper_pp: number;
  p_value: number;
  is_statistically_significant: boolean;
  additional_completed_transactions: number;
  incremental_transaction_value: number;
  estimated_incremental_contribution: number;
  guardrails: GuardrailResult[];
  conclusion_status: 'significant_positive' | 'inconclusive' | 'significant_negative' | 'guardrail_alert';
  executive_summary: string;
  next_recommendation: string;
  is_simulated: boolean;
}

export interface ExperimentRecord {
  experiment_id: string;
  merchant_id: string;
  opportunity_id: string | null;
  name: string;
  hypothesis: string;
  intervention_type: string;
  target_segment: string;
  min_amount: number;
  max_amount: number;
  treatment_allocation_pct: number;
  primary_metric: string;
  guardrail_metrics: string[];
  sample_size: number;
  random_seed: number;
  status: 'draft' | 'running' | 'completed';
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  progress_pct: number;
  report: ExperimentImpactReport | null;
}

export interface CopilotResponse {
  merchant_id: string;
  provider_used: string;
  answer: string;
  key_numbers: { label: string; value: string }[];
  suggested_actions: string[];
  suggested_followups: string[];
  data_label: string;
}

export interface DemoRunResponse {
  merchant_id: string;
  opportunity_used: Opportunity;
  simulation: SimulationResponse;
  experiment: ExperimentRecord;
  copilot_explanation: CopilotResponse;
  message: string;
}
