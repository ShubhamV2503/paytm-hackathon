import React from 'react';
import {
  Play,
  RotateCcw,
  Sparkles,
  FlaskConical,
  Sliders,
  Bot,
  ArrowRight,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';
import type {
  DashboardResponse,
  DemoRunResponse,
  ExperimentRecord,
  MLInsightsResponse,
  NavTab,
  Opportunity,
} from '../types/api';
import { formatINR, formatNum, formatPct } from '../utils/format';

interface OverviewViewProps {
  dashboard: DashboardResponse;
  opportunities: Opportunity[];
  mlInsights: MLInsightsResponse | null;
  experiments: ExperimentRecord[];
  demoResult: DemoRunResponse | null;
  demoRunning: boolean;
  onRunDemo: () => void;
  onResetDemo: () => void;
  onNavigate: (tab: NavTab) => void;
  onSimulateOpportunity: (opp: Opportunity) => void;
  onSelectExperimentReport: (expId: string) => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({
  dashboard,
  opportunities,
  mlInsights,
  experiments,
  demoResult,
  demoRunning,
  onRunDemo,
  onResetDemo,
  onNavigate,
  onSimulateOpportunity,
  onSelectExperimentReport,
}) => {
  const { merchant, kpis } = dashboard;
  const topOpp = opportunities[0];
  const latestCompleted = experiments.find((e) => e.status === 'completed' && e.report);

  return (
    <div className="space-y-6">
      {/* Judge Demo Control Strip */}
      <section className="rounded-xl bg-[#0f2942] text-white p-5 sm:p-6 shadow-sm">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 text-xs font-semibold text-teal-300 uppercase tracking-wider">
              <span>Judge Demo Flow • End-to-End Closed Loop</span>
            </div>
            <h2 className="text-xl font-bold">
              IDENTIFY → SIMULATE → EXPERIMENT → MEASURE → LEARN
            </h2>
            <p className="text-sm text-slate-300 max-w-2xl">
              Execute a deterministic end-to-end experiment on <strong>{merchant.name}</strong>{' '}
              (seed <code className="bg-slate-800 px-1.5 py-0.5 rounded text-teal-200">20261215</code>)
              or explore each module independently.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={onRunDemo}
              disabled={demoRunning}
              className="inline-flex items-center gap-2 rounded-lg bg-teal-500 hover:bg-teal-400 disabled:opacity-60 text-slate-950 font-semibold px-4 py-2.5 text-sm transition-colors cursor-pointer"
            >
              <Play className="w-4 h-4" aria-hidden="true" />
              <span>{demoRunning ? 'Running Demo Loop...' : 'Run Demo Experiment'}</span>
            </button>
            <button
              type="button"
              onClick={onResetDemo}
              disabled={demoRunning}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-500 hover:bg-slate-800 text-white font-medium px-3.5 py-2.5 text-sm transition-colors cursor-pointer"
            >
              <RotateCcw className="w-4 h-4" aria-hidden="true" />
              <span>Reset Demo Data</span>
            </button>
          </div>
        </div>

        {demoResult && (
          <div className="mt-4 rounded-lg bg-slate-800/80 border border-teal-500/40 p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div className="flex items-start gap-2.5 text-sm">
              <CheckCircle2 className="w-5 h-5 text-teal-400 shrink-0 mt-0.5" aria-hidden="true" />
              <div>
                <p className="font-semibold text-white">{demoResult.message}</p>
                <p className="text-slate-300 text-xs mt-0.5">
                  Experiment <strong>{demoResult.experiment.name}</strong>:{' '}
                  {demoResult.experiment.report?.absolute_uplift_pp.toFixed(2)} pp uplift (p=
                  {demoResult.experiment.report?.p_value.toFixed(4)}), Net Contribution{' '}
                  {formatINR(demoResult.experiment.report?.estimated_incremental_contribution || 0)}.
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={() => onSelectExperimentReport(demoResult.experiment.experiment_id)}
                className="rounded-md bg-white text-slate-900 px-3 py-1.5 text-xs font-semibold hover:bg-slate-100 cursor-pointer"
              >
                View Impact Report
              </button>
              <button
                type="button"
                onClick={() => onNavigate('copilot')}
                className="rounded-md border border-teal-400 text-teal-200 px-3 py-1.5 text-xs font-semibold hover:bg-slate-700 cursor-pointer"
              >
                Ask AI Copilot
              </button>
            </div>
          </div>
        )}
      </section>

      {/* Merchant Snapshot KPIs */}
      <section aria-label="Merchant Snapshot">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-base font-semibold text-slate-900">
            {merchant.name} — Payment Health Snapshot
          </h2>
          <button
            type="button"
            onClick={() => onNavigate('intelligence')}
            className="text-xs font-semibold text-blue-700 hover:text-blue-800 inline-flex items-center gap-1 cursor-pointer"
          >
            <span>Open Full Intelligence Dashboard</span>
            <ArrowRight className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          <div className="rounded-xl bg-white border border-slate-200 p-4">
            <p className="text-xs font-medium text-slate-500">Checkout Attempts (SYNTHETIC)</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">
              {formatNum(kpis.total_payment_attempts)}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              {formatNum(kpis.completed_orders)} completed • {formatNum(kpis.failed_transactions)} failed
            </p>
          </div>

          <div className="rounded-xl bg-white border border-slate-200 p-4">
            <p className="text-xs font-medium text-slate-500">Checkout Conversion Rate</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">
              {formatPct(kpis.checkout_conversion_rate)}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              AOV {formatINR(kpis.average_order_value)} • Refund {formatPct(kpis.refund_rate)}
            </p>
          </div>

          <div className="rounded-xl bg-white border border-slate-200 p-4">
            <p className="text-xs font-medium text-slate-500">Total Transaction Value (GMV)</p>
            <p className="text-2xl font-bold text-slate-900 mt-1">
              {formatINR(kpis.total_transaction_value, true)}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Payment cost {formatINR(kpis.total_payment_cost, true)} • Offers {formatINR(kpis.total_discount_cost, true)}
            </p>
          </div>

          <div className="rounded-xl bg-white border border-teal-200 p-4">
            <p className="text-xs font-semibold text-teal-700">Net Merchant Contribution</p>
            <p className="text-2xl font-bold text-teal-800 mt-1">
              {formatINR(kpis.merchant_net_contribution, true)}
            </p>
            <p className="text-xs text-slate-600 mt-1">
              {formatPct(kpis.contribution_margin_pct)} of TTV after fees & refunds
            </p>
          </div>
        </div>
      </section>

      {/* Actionable Workflow Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Opportunity */}
        <div className="rounded-xl bg-white border border-slate-200 p-5 flex flex-col justify-between space-y-4">
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700">
                <Sparkles className="w-4 h-4" aria-hidden="true" />
                <span>1. Top Detected Opportunity</span>
              </span>
              {topOpp && (
                <span className="rounded-full bg-blue-50 text-blue-800 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold">
                  {topOpp.confidence_level} Confidence
                </span>
              )}
            </div>
            {topOpp ? (
              <>
                <h3 className="text-base font-bold text-slate-900">{topOpp.title}</h3>
                <p className="text-sm text-slate-600">{topOpp.business_problem}</p>
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs text-slate-700">
                  <strong>Expected Impact:</strong> {topOpp.expected_impact_range} (est.{' '}
                  {formatINR(topOpp.expected_incremental_contribution)} contribution)
                </div>
              </>
            ) : (
              <p className="text-sm text-slate-500">No opportunities detected for this merchant.</p>
            )}
          </div>
          {topOpp && (
            <div className="flex flex-wrap gap-2 pt-2">
              <button
                type="button"
                onClick={() => onSimulateOpportunity(topOpp)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#0f2942] hover:bg-[#173a5e] text-white px-3.5 py-2 text-xs font-semibold cursor-pointer"
              >
                <Sliders className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Simulate Scenarios</span>
              </button>
              <button
                type="button"
                onClick={() => onNavigate('opportunities')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 px-3.5 py-2 text-xs font-semibold cursor-pointer"
              >
                <span>All {opportunities.length} Opportunities</span>
              </button>
            </div>
          )}
        </div>

        {/* Latest Experiment */}
        <div className="rounded-xl bg-white border border-slate-200 p-5 flex flex-col justify-between space-y-4">
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700">
                <FlaskConical className="w-4 h-4" aria-hidden="true" />
                <span>2. Latest Experiment Outcome</span>
              </span>
              {latestCompleted?.report && (
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-semibold border ${
                    latestCompleted.report.conclusion_status === 'significant_positive'
                      ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                      : 'bg-amber-50 text-amber-800 border-amber-200'
                  }`}
                >
                  {latestCompleted.report.conclusion_status.replace('_', ' ').toUpperCase()}
                </span>
              )}
            </div>
            {latestCompleted?.report ? (
              <>
                <h3 className="text-base font-bold text-slate-900">{latestCompleted.name}</h3>
                <p className="text-sm text-slate-600">{latestCompleted.report.executive_summary}</p>
              </>
            ) : (
              <div className="flex items-center gap-2 text-sm text-slate-500 py-4">
                <AlertCircle className="w-4 h-4" aria-hidden="true" />
                <span>No completed experiment yet. Click Run Demo Experiment above.</span>
              </div>
            )}
          </div>
          <div className="flex flex-wrap gap-2 pt-2">
            {latestCompleted && (
              <button
                type="button"
                onClick={() => onSelectExperimentReport(latestCompleted.experiment_id)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 hover:bg-teal-800 text-white px-3.5 py-2 text-xs font-semibold cursor-pointer"
              >
                <span>Inspect Impact Report</span>
              </button>
            )}
            <button
              type="button"
              onClick={() => onNavigate('experiments')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 px-3.5 py-2 text-xs font-semibold cursor-pointer"
            >
              <span>Manage Experiments</span>
            </button>
            <button
              type="button"
              onClick={() => onNavigate('copilot')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 px-3.5 py-2 text-xs font-semibold cursor-pointer"
            >
              <Bot className="w-3.5 h-3.5" aria-hidden="true" />
              <span>AI Copilot</span>
            </button>
          </div>
        </div>
      </div>

      {/* Explainable ML Snapshot */}
      {mlInsights && (
        <section className="rounded-xl bg-white border border-slate-200 p-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-4">
            <div>
              <h3 className="text-base font-semibold text-slate-900">
                Explainable ML Conversion Drivers
              </h3>
              <p className="text-xs text-slate-500">
                Logistic Regression AUC: <strong>{mlInsights.logistic_auc}</strong> • Gradient
                Boosted Trees AUC: <strong>{mlInsights.gb_auc}</strong> (n=
                {formatNum(mlInsights.sample_size)})
              </p>
            </div>
            <span className="text-[11px] font-medium text-slate-500">
              Observational associations only — verified via experiments
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            {mlInsights.top_conversion_drivers.slice(0, 4).map((d) => (
              <div key={d.feature} className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                <p className="text-xs font-medium text-slate-600">{d.label}</p>
                <p className="text-lg font-bold text-slate-900 mt-1">{d.importance.toFixed(1)}%</p>
                <div className="w-full h-1.5 bg-slate-200 rounded-full mt-2 overflow-hidden">
                  <div
                    className="h-full bg-blue-600 rounded-full"
                    style={{ width: `${Math.min(100, d.importance * 2)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
};
