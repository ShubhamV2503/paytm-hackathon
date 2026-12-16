import React, { useEffect, useState } from 'react';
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
import { Sliders, AlertTriangle, Info, FlaskConical } from 'lucide-react';
import type { DashboardResponse, Opportunity, ScenarioConfig, SimulationResponse } from '../types/api';
import { api } from '../api/client';
import { formatINR, formatNum } from '../utils/format';

interface SimulatorViewProps {
  dashboard: DashboardResponse;
  seedOpportunity: Opportunity | null;
  onCreateExperimentFromSim: (opp: Opportunity | null) => void;
}

export const SimulatorView: React.FC<SimulatorViewProps> = ({
  dashboard,
  seedOpportunity,
  onCreateExperimentFromSim,
}) => {
  const baseAov = Math.round(dashboard.kpis.average_order_value || 15000);
  const basePayRate =
    dashboard.kpis.total_transaction_value > 0
      ? Number(
          ((dashboard.kpis.total_payment_cost / dashboard.kpis.total_transaction_value) * 100).toFixed(2)
        )
      : 1.5;
  const baseRefund = Number(dashboard.kpis.refund_rate.toFixed(1));

  const buildDefaultScenarios = (): ScenarioConfig[] => [
    {
      name: 'Scenario A: Existing Payment Experience',
      description: 'Observed historical checkout baseline without changes.',
      payment_focus: 'All Methods',
      eligible_customer_pct: 100,
      offer_value_inr: 0,
      expected_conversion_uplift_pp: 0,
      average_order_value: baseAov,
      payment_cost_rate_pct: basePayRate,
      refund_rate_pct: baseRefund,
    },
    {
      name: 'Scenario B: Alternative Eligible Payment UX',
      description: seedOpportunity
        ? seedOpportunity.recommended_intervention.slice(0, 90)
        : 'Surface Eligible EMI / Fast UPI Intent cleanly without discounts.',
      payment_focus: dashboard.merchant.category === 'electronics' ? 'Eligible EMI' : 'UPI Intent',
      eligible_customer_pct: 60,
      offer_value_inr: 0,
      expected_conversion_uplift_pp: seedOpportunity
        ? Number(((seedOpportunity.expected_uplift_min_pp + seedOpportunity.expected_uplift_max_pp) / 2).toFixed(1))
        : 5.5,
      average_order_value: baseAov,
      payment_cost_rate_pct: dashboard.merchant.category === 'electronics' ? 1.75 : 0.45,
      refund_rate_pct: Math.max(0.5, Number((baseRefund - 0.5).toFixed(1))),
    },
    {
      name: 'Scenario C: Promotional Offer / Cashback',
      description: 'Flat discount offer alongside payment prominence (stress-tests margin).',
      payment_focus: 'Credit Card + UPI',
      eligible_customer_pct: 60,
      offer_value_inr: dashboard.merchant.category === 'electronics' ? 1200 : 120,
      expected_conversion_uplift_pp: 6.5,
      average_order_value: baseAov,
      payment_cost_rate_pct: Number((basePayRate + 0.3).toFixed(2)),
      refund_rate_pct: Number((baseRefund + 1.5).toFixed(1)),
    },
  ];

  const [scenarios, setScenarios] = useState<ScenarioConfig[]>(buildDefaultScenarios);
  const [result, setResult] = useState<SimulationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const defaults = buildDefaultScenarios();
    setScenarios(defaults);
    runSim(defaults);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dashboard.merchant.merchant_id, seedOpportunity?.opportunity_id]);

  const runSim = async (cfg: ScenarioConfig[]) => {
    setLoading(true);
    setError('');
    try {
      const res = await api.runSimulation({
        merchant_id: dashboard.merchant.merchant_id,
        scenarios: cfg,
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Simulation failed');
    } finally {
      setLoading(false);
    }
  };

  const updateScenario = (idx: number, field: keyof ScenarioConfig, value: string | number) => {
    setScenarios((prev) =>
      prev.map((s, i) => (i === idx ? { ...s, [field]: value } : s))
    );
  };

  const chartData =
    result?.outcomes.map((o) => ({
      name: o.scenario_name.split(':')[0],
      'Expected TTV (₹k)': Math.round(o.calculations.expected_transaction_value / 1000),
      'Net Contribution (₹k)': Math.round(o.calculations.estimated_net_contribution / 1000),
      'Offer + Payment Cost (₹k)': Math.round(
        (o.calculations.offer_expenditure + o.calculations.applicable_payment_costs) / 1000
      ),
    })) || [];

  return (
    <div className="space-y-6">
      <div className="rounded-xl bg-white border border-slate-200 p-5 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700">
            <Sliders className="w-4 h-4" aria-hidden="true" />
            <span>AI What-If Scenario Simulator (Module C)</span>
          </div>
          <h2 className="text-lg font-bold text-slate-900 mt-1">
            Compare Payment Mix & Offer Economics — {dashboard.merchant.name}
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Merchant gross margin rate: <strong>{(dashboard.merchant.gross_margin_rate * 100).toFixed(1)}%</strong> •
            GMV is never equated with merchant net contribution.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => runSim(scenarios)}
            disabled={loading}
            className="rounded-lg bg-[#0f2942] hover:bg-[#173a5e] text-white px-4 py-2 text-xs font-semibold cursor-pointer disabled:opacity-60"
          >
            {loading ? 'Calculating...' : 'Recalculate Scenarios'}
          </button>
          <button
            type="button"
            onClick={() => onCreateExperimentFromSim(seedOpportunity)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-teal-600 text-teal-800 bg-teal-50 hover:bg-teal-100 px-3.5 py-2 text-xs font-semibold cursor-pointer"
          >
            <FlaskConical className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Validate in Experiment</span>
          </button>
        </div>
      </div>

      {/* Scenario Inputs Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {scenarios.map((sc, idx) => (
          <div
            key={idx}
            className={`rounded-xl border p-4 space-y-3 ${
              idx === 0 ? 'bg-slate-50 border-slate-200' : 'bg-white border-slate-200'
            }`}
          >
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                {idx === 0 ? 'Observed Baseline' : `Simulated Variant ${idx === 1 ? 'B' : 'C'}`}
              </span>
              <h3 className="text-sm font-bold text-slate-900 mt-0.5">{sc.name}</h3>
              <p className="text-xs text-slate-500 mt-0.5">{sc.description}</p>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label htmlFor={`sc-${idx}-elig`} className="block font-medium text-slate-700 mb-1">
                  Eligible Audience (%)
                </label>
                <input
                  id={`sc-${idx}-elig`}
                  type="number"
                  min={0}
                  max={100}
                  step={5}
                  disabled={idx === 0}
                  value={sc.eligible_customer_pct}
                  onChange={(e) => updateScenario(idx, 'eligible_customer_pct', Number(e.target.value))}
                  className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 bg-white disabled:bg-slate-100"
                />
              </div>

              <div>
                <label htmlFor={`sc-${idx}-uplift`} className="block font-medium text-slate-700 mb-1">
                  Conv. Uplift (pp)
                </label>
                <input
                  id={`sc-${idx}-uplift`}
                  type="number"
                  min={-20}
                  max={30}
                  step={0.5}
                  disabled={idx === 0}
                  value={sc.expected_conversion_uplift_pp}
                  onChange={(e) =>
                    updateScenario(idx, 'expected_conversion_uplift_pp', Number(e.target.value))
                  }
                  className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 bg-white disabled:bg-slate-100"
                />
              </div>

              <div>
                <label htmlFor={`sc-${idx}-offer`} className="block font-medium text-slate-700 mb-1">
                  Offer Value (₹/order)
                </label>
                <input
                  id={`sc-${idx}-offer`}
                  type="number"
                  min={0}
                  max={15000}
                  step={50}
                  disabled={idx === 0}
                  value={sc.offer_value_inr}
                  onChange={(e) => updateScenario(idx, 'offer_value_inr', Number(e.target.value))}
                  className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 bg-white disabled:bg-slate-100"
                />
              </div>

              <div>
                <label htmlFor={`sc-${idx}-aov`} className="block font-medium text-slate-700 mb-1">
                  AOV Assumption (₹)
                </label>
                <input
                  id={`sc-${idx}-aov`}
                  type="number"
                  min={100}
                  max={300000}
                  step={250}
                  value={sc.average_order_value}
                  onChange={(e) => updateScenario(idx, 'average_order_value', Number(e.target.value))}
                  className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 bg-white"
                />
              </div>

              <div>
                <label htmlFor={`sc-${idx}-paycost`} className="block font-medium text-slate-700 mb-1">
                  Payment Cost (%)
                </label>
                <input
                  id={`sc-${idx}-paycost`}
                  type="number"
                  min={0}
                  max={10}
                  step={0.1}
                  value={sc.payment_cost_rate_pct}
                  onChange={(e) => updateScenario(idx, 'payment_cost_rate_pct', Number(e.target.value))}
                  className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 bg-white"
                />
              </div>

              <div>
                <label htmlFor={`sc-${idx}-refund`} className="block font-medium text-slate-700 mb-1">
                  Refund Rate (%)
                </label>
                <input
                  id={`sc-${idx}-refund`}
                  type="number"
                  min={0}
                  max={40}
                  step={0.2}
                  value={sc.refund_rate_pct}
                  onChange={(e) => updateScenario(idx, 'refund_rate_pct', Number(e.target.value))}
                  className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 bg-white"
                />
              </div>
            </div>
          </div>
        ))}
      </div>

      {error && (
        <div role="alert" className="rounded-lg bg-rose-50 border border-rose-200 p-3 text-xs text-rose-800">
          {error}
        </div>
      )}

      {result && (
        <>
          {/* Comparison Chart & Side-by-Side Table */}
          <div className="grid grid-cols-1 xl:grid-cols-5 gap-5">
            <figure className="xl:col-span-2 rounded-xl bg-white border border-slate-200 p-4">
              <figcaption className="text-sm font-semibold text-slate-900 mb-3">
                Simulated GMV vs Net Contribution (₹ Thousands)
              </figcaption>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: '11px' }} />
                    <Bar dataKey="Expected TTV (₹k)" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Net Contribution (₹k)" fill="#0d9488" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Offer + Payment Cost (₹k)" fill="#e11d48" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </figure>

            <div className="xl:col-span-3 rounded-xl bg-white border border-slate-200 p-4 space-y-4">
              <h3 className="text-sm font-semibold text-slate-900">
                Transparent Unit Economics Comparison
              </h3>
              <div className="table-wrapper" tabIndex={0} role="region" aria-label="Scenario comparison table">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th scope="col" className="py-2 pr-3 font-semibold">Metric</th>
                      {result.outcomes.map((o) => (
                        <th key={o.scenario_name} scope="col" className="py-2 px-2 font-semibold text-right">
                          {o.scenario_name.split(':')[0]}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    <tr>
                      <th scope="row" className="py-2 pr-3 font-medium text-slate-700">Data Source</th>
                      {result.outcomes.map((o) => (
                        <td key={o.scenario_name} className="py-2 px-2 text-right">
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                              o.is_baseline
                                ? 'bg-slate-100 text-slate-700'
                                : 'bg-blue-50 text-blue-700'
                            }`}
                          >
                            {o.is_baseline ? 'OBSERVED' : 'SIMULATED'}
                          </span>
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <th scope="row" className="py-2 pr-3 font-medium text-slate-700">Completed Orders</th>
                      {result.outcomes.map((o) => (
                        <td key={o.scenario_name} className="py-2 px-2 text-right font-semibold">
                          {formatNum(o.calculations.expected_completed_transactions)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <th scope="row" className="py-2 pr-3 font-medium text-slate-700">Additional Orders</th>
                      {result.outcomes.map((o) => (
                        <td key={o.scenario_name} className="py-2 px-2 text-right">
                          {o.calculations.additional_completed_transactions >= 0 ? '+' : ''}
                          {formatNum(o.calculations.additional_completed_transactions)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <th scope="row" className="py-2 pr-3 font-medium text-slate-700">Expected TTV (GMV)</th>
                      {result.outcomes.map((o) => (
                        <td key={o.scenario_name} className="py-2 px-2 text-right">
                          {formatINR(o.calculations.expected_transaction_value)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <th scope="row" className="py-2 pr-3 font-medium text-slate-700">Offer Expenditure</th>
                      {result.outcomes.map((o) => (
                        <td key={o.scenario_name} className="py-2 px-2 text-right text-rose-700">
                          {formatINR(o.calculations.offer_expenditure)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <th scope="row" className="py-2 pr-3 font-medium text-slate-700">Payment Costs</th>
                      {result.outcomes.map((o) => (
                        <td key={o.scenario_name} className="py-2 px-2 text-right text-slate-700">
                          {formatINR(o.calculations.applicable_payment_costs)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <th scope="row" className="py-2 pr-3 font-medium text-slate-700">Refund Handling Leakage</th>
                      {result.outcomes.map((o) => (
                        <td key={o.scenario_name} className="py-2 px-2 text-right text-slate-700">
                          {formatINR(o.calculations.refund_leakage_cost)}
                        </td>
                      ))}
                    </tr>
                    <tr className="bg-teal-50/50">
                      <th scope="row" className="py-2.5 pr-3 font-bold text-teal-950">Est. Net Contribution</th>
                      {result.outcomes.map((o) => (
                        <td key={o.scenario_name} className="py-2.5 px-2 text-right font-bold text-teal-900">
                          {formatINR(o.calculations.estimated_net_contribution)}
                        </td>
                      ))}
                    </tr>
                    <tr>
                      <th scope="row" className="py-2 pr-3 font-semibold text-slate-800">Delta vs Baseline</th>
                      {result.outcomes.map((o) => (
                        <td
                          key={o.scenario_name}
                          className={`py-2 px-2 text-right font-bold ${
                            o.calculations.contribution_delta_vs_baseline > 0
                              ? 'text-emerald-700'
                              : o.calculations.contribution_delta_vs_baseline < 0
                              ? 'text-rose-700'
                              : 'text-slate-500'
                          }`}
                        >
                          {o.calculations.contribution_delta_vs_baseline >= 0 ? '+' : ''}
                          {formatINR(o.calculations.contribution_delta_vs_baseline)}
                        </td>
                      ))}
                    </tr>
                  </tbody>
                </table>
              </div>

              <p className="text-[11px] text-slate-500 flex items-start gap-1.5">
                <Info className="w-3.5 h-3.5 shrink-0 mt-0.5 text-blue-600" aria-hidden="true" />
                <span>{result.disclaimer}</span>
              </p>
            </div>
          </div>

          {/* Formula Audit Trail & Warnings */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {result.outcomes.map((o) => (
              <div key={o.scenario_name} className="rounded-xl bg-white border border-slate-200 p-4 space-y-2 text-xs">
                <h4 className="font-bold text-slate-900">{o.scenario_name} — Formula Trace</h4>
                {o.warnings.map((w) => (
                  <div
                    key={w}
                    className="rounded-md bg-amber-50 border border-amber-200 p-2 text-amber-900 flex items-start gap-1.5"
                  >
                    <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" aria-hidden="true" />
                    <span>{w}</span>
                  </div>
                ))}
                <dl className="space-y-1.5 text-slate-600">
                  {Object.entries(o.calculations.formulas).map(([k, formula]) => (
                    <div key={k} className="border-t border-slate-100 pt-1.5">
                      <dt className="font-semibold text-slate-800">{k.replace(/_/g, ' ')}</dt>
                      <dd className="font-mono text-[11px] text-slate-600 break-words">{formula}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};
