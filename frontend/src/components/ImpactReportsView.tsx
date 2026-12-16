import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { FileBarChart2, Bot, CheckCircle2, AlertTriangle, HelpCircle } from 'lucide-react';
import type { ExperimentRecord } from '../types/api';
import { formatINR, formatNum, formatPct } from '../utils/format';

interface ImpactReportsViewProps {
  experiments: ExperimentRecord[];
  selectedExperimentId: string | null;
  onSelectExperimentId: (id: string) => void;
  onAskCopilot: (expId: string) => void;
}

export const ImpactReportsView: React.FC<ImpactReportsViewProps> = ({
  experiments,
  selectedExperimentId,
  onSelectExperimentId,
  onAskCopilot,
}) => {
  const reported = experiments.filter((e) => e.report !== null);
  const activeExp =
    reported.find((e) => e.experiment_id === selectedExperimentId) || reported[0] || null;

  if (!activeExp || !activeExp.report) {
    return (
      <div className="rounded-xl bg-white border border-slate-200 p-10 text-center space-y-2">
        <FileBarChart2 className="w-8 h-8 text-slate-400 mx-auto" aria-hidden="true" />
        <h2 className="text-base font-semibold text-slate-900">No Experiment Impact Reports Yet</h2>
        <p className="text-xs text-slate-500">
          Start and complete an experiment in the Experiments tab (or run Judge Demo) to view causal
          uplift, confidence intervals, and guardrails.
        </p>
      </div>
    );
  }

  const r = activeExp.report;
  const chartData = [
    {
      metric: 'Conversion Rate (%)',
      Control: r.control.conversion_rate,
      Treatment: r.treatment.conversion_rate,
    },
    {
      metric: 'Payment Success (%)',
      Control: r.control.payment_success_rate,
      Treatment: r.treatment.payment_success_rate,
    },
    {
      metric: 'Refund Rate (%)',
      Control: r.control.refund_rate,
      Treatment: r.treatment.refund_rate,
    },
  ];

  const badgeConfig = {
    significant_positive: {
      bg: 'bg-emerald-50 border-emerald-300 text-emerald-900',
      label: 'Statistically Significant Positive Uplift',
      Icon: CheckCircle2,
    },
    inconclusive: {
      bg: 'bg-amber-50 border-amber-300 text-amber-900',
      label: 'Statistically Inconclusive — Further Testing Recommended',
      Icon: HelpCircle,
    },
    guardrail_alert: {
      bg: 'bg-rose-50 border-rose-300 text-rose-900',
      label: 'Guardrail Alert — Do Not Roll Out',
      Icon: AlertTriangle,
    },
    significant_negative: {
      bg: 'bg-rose-50 border-rose-300 text-rose-900',
      label: 'Significant Negative Impact — Keep Baseline',
      Icon: AlertTriangle,
    },
  }[r.conclusion_status];

  const StatusIcon = badgeConfig.Icon;

  return (
    <div className="space-y-6">
      {/* Header & Experiment Picker */}
      <div className="rounded-xl bg-white border border-slate-200 p-5 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700">
            <FileBarChart2 className="w-4 h-4" aria-hidden="true" />
            <span>Experiment Impact Dashboard (Module E • Simulated Environment)</span>
          </div>
          <h2 className="text-lg font-bold text-slate-900 mt-1">{activeExp.name}</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            ID: <code className="bg-slate-100 px-1 rounded">{r.experiment_id}</code> • Deterministic
            Seed: <code className="bg-slate-100 px-1 rounded">{r.random_seed}</code> • Status:{' '}
            <strong>{r.status.toUpperCase()}</strong>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="impact-exp-select" className="visually-hidden">
            Select experiment report
          </label>
          <select
            id="impact-exp-select"
            value={activeExp.experiment_id}
            onChange={(e) => onSelectExperimentId(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-medium bg-white"
          >
            {reported.map((e) => (
              <option key={e.experiment_id} value={e.experiment_id}>
                {e.name} ({e.status})
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => onAskCopilot(activeExp.experiment_id)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#0f2942] hover:bg-[#173a5e] text-white px-3.5 py-2 text-xs font-semibold cursor-pointer"
          >
            <Bot className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Explain with AI Copilot</span>
          </button>
        </div>
      </div>

      {/* Executive Summary Banner */}
      <div className={`rounded-xl border p-5 space-y-2 ${badgeConfig.bg}`}>
        <div className="flex items-center gap-2 text-sm font-bold">
          <StatusIcon className="w-5 h-5 shrink-0" aria-hidden="true" />
          <span>{badgeConfig.label}</span>
        </div>
        <p className="text-sm leading-relaxed">{r.executive_summary}</p>
        <p className="text-xs font-semibold pt-1">
          Recommended Action: {r.next_recommendation}
        </p>
      </div>

      {/* Key Comparison Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
        <div className="rounded-xl bg-white border border-slate-200 p-3.5">
          <p className="text-[11px] text-slate-500">Baseline Conv.</p>
          <p className="text-xl font-bold text-slate-900 mt-1">{formatPct(r.control.conversion_rate)}</p>
          <p className="text-[11px] text-slate-500">n = {formatNum(r.control.sample_size)}</p>
        </div>
        <div className="rounded-xl bg-white border border-slate-200 p-3.5">
          <p className="text-[11px] text-slate-500">Treatment Conv.</p>
          <p className="text-xl font-bold text-blue-800 mt-1">{formatPct(r.treatment.conversion_rate)}</p>
          <p className="text-[11px] text-slate-500">n = {formatNum(r.treatment.sample_size)}</p>
        </div>
        <div className="rounded-xl bg-white border border-slate-200 p-3.5">
          <p className="text-[11px] text-slate-500">Absolute / Rel Uplift</p>
          <p className="text-xl font-bold text-slate-900 mt-1">
            {r.absolute_uplift_pp >= 0 ? '+' : ''}
            {r.absolute_uplift_pp.toFixed(2)} pp
          </p>
          <p className="text-[11px] text-slate-500">
            {r.relative_uplift_pct >= 0 ? '+' : ''}
            {r.relative_uplift_pct.toFixed(1)}% relative
          </p>
        </div>
        <div className="rounded-xl bg-white border border-slate-200 p-3.5">
          <p className="text-[11px] text-slate-500">Addl. Orders</p>
          <p className="text-xl font-bold text-slate-900 mt-1">
            {r.additional_completed_transactions >= 0 ? '+' : ''}
            {r.additional_completed_transactions.toFixed(1)}
          </p>
          <p className="text-[11px] text-slate-500">
            Inc. TTV {formatINR(r.incremental_transaction_value, true)}
          </p>
        </div>
        <div className="rounded-xl bg-teal-50/70 border border-teal-300 p-3.5">
          <p className="text-[11px] font-medium text-teal-800">Inc. Net Contribution</p>
          <p className="text-xl font-bold text-teal-900 mt-1">
            {r.estimated_incremental_contribution >= 0 ? '+' : ''}
            {formatINR(r.estimated_incremental_contribution)}
          </p>
          <p className="text-[11px] text-teal-800">After fees, offers & refunds</p>
        </div>
        <div className="rounded-xl bg-white border border-slate-200 p-3.5">
          <p className="text-[11px] text-slate-500">Statistical p-value</p>
          <p className="text-xl font-bold text-slate-900 mt-1">{r.p_value.toFixed(4)}</p>
          <p className="text-[11px] text-slate-500">
            {r.is_statistically_significant ? 'Significant (< 0.05)' : 'Inconclusive (>= 0.05)'}
          </p>
        </div>
      </div>

      {/* Chart & Statistical Uncertainty */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <figure className="rounded-xl bg-white border border-slate-200 p-4">
          <figcaption className="text-sm font-semibold text-slate-900 mb-3">
            Control vs Treatment Rates (%)
          </figcaption>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="Control" fill="#64748b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Treatment" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </figure>

        <div className="rounded-xl bg-white border border-slate-200 p-4 space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">
            Statistical Uncertainty & Group Telemetry
          </h3>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
              <p className="text-slate-500">Wald 95% CI (Uplift)</p>
              <p className="font-bold text-slate-900 mt-1">
                [{r.ci_95_lower_pp >= 0 ? '+' : ''}
                {r.ci_95_lower_pp} pp, {r.ci_95_upper_pp >= 0 ? '+' : ''}
                {r.ci_95_upper_pp} pp]
              </p>
            </div>
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
              <p className="text-slate-500">Bootstrap 95% CI (800 resamples)</p>
              <p className="font-bold text-slate-900 mt-1">
                [{r.bootstrap_ci_95_lower_pp >= 0 ? '+' : ''}
                {r.bootstrap_ci_95_lower_pp} pp, {r.bootstrap_ci_95_upper_pp >= 0 ? '+' : ''}
                {r.bootstrap_ci_95_upper_pp} pp]
              </p>
            </div>
          </div>

          <div className="table-wrapper" tabIndex={0} role="region" aria-label="Control vs Treatment summary table">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th scope="col" className="py-2 pr-3 font-semibold">Group</th>
                  <th scope="col" className="py-2 px-2 font-semibold text-right">Attempts</th>
                  <th scope="col" className="py-2 px-2 font-semibold text-right">Orders</th>
                  <th scope="col" className="py-2 px-2 font-semibold text-right">Pay Success</th>
                  <th scope="col" className="py-2 px-2 font-semibold text-right">Refund %</th>
                  <th scope="col" className="py-2 pl-2 font-semibold text-right">Contrib/Attempt</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {[r.control, r.treatment].map((g) => (
                  <tr key={g.group_name}>
                    <th scope="row" className="py-2 pr-3 font-semibold capitalize text-slate-900">
                      {g.group_name}
                    </th>
                    <td className="py-2 px-2 text-right">{formatNum(g.sample_size)}</td>
                    <td className="py-2 px-2 text-right">{formatNum(g.completed_orders)}</td>
                    <td className="py-2 px-2 text-right">{formatPct(g.payment_success_rate, 1)}</td>
                    <td className="py-2 px-2 text-right">{formatPct(g.refund_rate, 1)}</td>
                    <td className="py-2 pl-2 text-right font-semibold text-teal-800">
                      {formatINR(g.net_contribution_per_attempt)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Guardrail Performance */}
      <section className="rounded-xl bg-white border border-slate-200 p-4 space-y-3">
        <h3 className="text-sm font-semibold text-slate-900">Guardrail Performance</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {r.guardrails.map((g) => (
            <div key={g.metric} className="rounded-lg border border-slate-200 p-3 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-900">{g.metric}</span>
                <span
                  className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                    g.status === 'passed'
                      ? 'bg-emerald-50 text-emerald-800'
                      : g.status === 'watch'
                      ? 'bg-amber-50 text-amber-800'
                      : 'bg-rose-50 text-rose-800'
                  }`}
                >
                  {g.status}
                </span>
              </div>
              <p className="text-slate-600">
                Control: <strong>{g.control_value}</strong> → Treatment:{' '}
                <strong>{g.treatment_value}</strong> ({g.delta >= 0 ? '+' : ''}
                {g.delta})
              </p>
              <p className="text-slate-500">{g.note}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
