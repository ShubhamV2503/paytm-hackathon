import React from 'react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  BarChart,
  Bar,
  Legend,
} from 'recharts';
import { Filter, RotateCcw } from 'lucide-react';
import type { DashboardResponse, MLInsightsResponse } from '../types/api';
import type { DashboardQueryParams } from '../api/client';
import { formatINR, formatNum, formatPct } from '../utils/format';

interface IntelligenceViewProps {
  dashboard: DashboardResponse;
  mlInsights: MLInsightsResponse | null;
  filters: DashboardQueryParams;
  loading: boolean;
  onChangeFilters: (next: DashboardQueryParams) => void;
  onResetFilters: () => void;
}

const CHART_COLORS = ['#0f2942', '#0070f3', '#0d9488', '#6366f1', '#d97706'];

export const IntelligenceView: React.FC<IntelligenceViewProps> = ({
  dashboard,
  mlInsights,
  filters,
  loading,
  onChangeFilters,
  onResetFilters,
}) => {
  const {
    kpis,
    payment_method_metrics,
    daily_trends,
    failure_reasons,
    segment_metrics,
    available_payment_methods,
    available_segments,
    date_bounds,
    merchant,
  } = dashboard;

  return (
    <div className="space-y-6">
      {/* Filters Bar */}
      <section aria-label="Dashboard Filters" className="rounded-xl bg-white border border-slate-200 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
            <Filter className="w-4 h-4 text-blue-700" aria-hidden="true" />
            <span>Transaction Filters ({merchant.name})</span>
          </div>
          <button
            type="button"
            onClick={onResetFilters}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-slate-900 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Reset Filters</span>
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
          <div>
            <label htmlFor="flt-start" className="block text-xs font-medium text-slate-600 mb-1">
              Start Date
            </label>
            <input
              id="flt-start"
              type="date"
              min={date_bounds.min_date}
              max={date_bounds.max_date}
              value={filters.start_date || date_bounds.min_date || ''}
              onChange={(e) => onChangeFilters({ ...filters, start_date: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 bg-white"
            />
          </div>

          <div>
            <label htmlFor="flt-end" className="block text-xs font-medium text-slate-600 mb-1">
              End Date
            </label>
            <input
              id="flt-end"
              type="date"
              min={date_bounds.min_date}
              max={date_bounds.max_date}
              value={filters.end_date || date_bounds.max_date || ''}
              onChange={(e) => onChangeFilters({ ...filters, end_date: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 bg-white"
            />
          </div>

          <div>
            <label htmlFor="flt-category" className="block text-xs font-medium text-slate-600 mb-1">
              Merchant Category
            </label>
            <select
              id="flt-category"
              value={filters.category || 'All'}
              onChange={(e) => onChangeFilters({ ...filters, category: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 bg-white"
            >
              <option value="All">All ({merchant.category})</option>
              <option value={merchant.category}>{merchant.category}</option>
            </select>
          </div>

          <div>
            <label htmlFor="flt-method" className="block text-xs font-medium text-slate-600 mb-1">
              Payment Method
            </label>
            <select
              id="flt-method"
              value={filters.payment_method || 'All'}
              onChange={(e) => onChangeFilters({ ...filters, payment_method: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 bg-white"
            >
              <option value="All">All Methods</option>
              {available_payment_methods.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="flt-segment" className="block text-xs font-medium text-slate-600 mb-1">
              Customer Segment
            </label>
            <select
              id="flt-segment"
              value={filters.customer_segment || 'All'}
              onChange={(e) => onChangeFilters({ ...filters, customer_segment: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-900 bg-white"
            >
              <option value="All">All Segments</option>
              {available_segments.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label htmlFor="flt-min-amt" className="block text-xs font-medium text-slate-600 mb-1">
                Min ₹
              </label>
              <input
                id="flt-min-amt"
                type="number"
                min={0}
                placeholder="0"
                value={filters.min_amount || ''}
                onChange={(e) => onChangeFilters({ ...filters, min_amount: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs text-slate-900 bg-white"
              />
            </div>
            <div>
              <label htmlFor="flt-max-amt" className="block text-xs font-medium text-slate-600 mb-1">
                Max ₹
              </label>
              <input
                id="flt-max-amt"
                type="number"
                min={0}
                placeholder="Any"
                value={filters.max_amount || ''}
                onChange={(e) => onChangeFilters({ ...filters, max_amount: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs text-slate-900 bg-white"
              />
            </div>
          </div>
        </div>
      </section>

      {/* 10 Core KPIs */}
      <section aria-label="Merchant KPIs" className={loading ? 'opacity-60 transition-opacity' : ''}>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {[
            { label: 'Total Payment Attempts', val: formatNum(kpis.total_payment_attempts), sub: 'Checkout initiated' },
            { label: 'Successful Transactions', val: formatNum(kpis.successful_transactions), sub: `${formatPct(kpis.payment_success_rate)} auth rate` },
            { label: 'Failed Transactions', val: formatNum(kpis.failed_transactions), sub: 'Dropped / declined' },
            { label: 'Checkout Conversion', val: formatPct(kpis.checkout_conversion_rate), sub: `${formatNum(kpis.completed_orders)} orders` },
            { label: 'Total Transaction Value', val: formatINR(kpis.total_transaction_value, true), sub: 'Gross completed GMV' },
            { label: 'Average Order Value', val: formatINR(kpis.average_order_value), sub: 'Per completed order' },
            { label: 'Refund Rate', val: formatPct(kpis.refund_rate), sub: `${formatNum(kpis.refund_count)} refunded orders` },
            { label: 'Applicable Payment Costs', val: formatINR(kpis.total_payment_cost, true), sub: 'MDR / subvention' },
            { label: 'Offer / Discount Spend', val: formatINR(kpis.total_discount_cost, true), sub: 'Merchant-funded' },
            {
              label: 'Net Merchant Contribution',
              val: formatINR(kpis.merchant_net_contribution, true),
              sub: `${formatPct(kpis.contribution_margin_pct)} net margin`,
              highlight: true,
            },
          ].map((item) => (
            <div
              key={item.label}
              className={`rounded-xl border p-3.5 ${
                item.highlight ? 'bg-teal-50/70 border-teal-300' : 'bg-white border-slate-200'
              }`}
            >
              <p className="text-[11px] font-medium text-slate-500">{item.label}</p>
              <p
                className={`text-lg sm:text-xl font-bold mt-1 ${
                  item.highlight ? 'text-teal-900' : 'text-slate-900'
                }`}
              >
                {item.val}
              </p>
              <p className="text-[11px] text-slate-500 mt-0.5">{item.sub}</p>
            </div>
          ))}
        </div>
      </section>

      {kpis.total_payment_attempts === 0 ? (
        <div className="rounded-xl bg-white border border-slate-200 p-10 text-center text-sm text-slate-500">
          No synthetic transactions match the active filter combination. Reset filters to view full history.
        </div>
      ) : (
        <>
          {/* Charts Row 1: Payment Mix, Daily Volume, Success vs Failed */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            {/* 1. Payment Method Mix */}
            <figure className="rounded-xl bg-white border border-slate-200 p-4">
              <figcaption className="text-sm font-semibold text-slate-900 mb-3">
                1. Payment Method Mix (Attempts Share)
              </figcaption>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={payment_method_metrics}
                      dataKey="attempts"
                      nameKey="payment_method"
                      innerRadius={52}
                      outerRadius={82}
                      paddingAngle={2}
                    >
                      {payment_method_metrics.map((entry, idx) => (
                        <Cell key={entry.payment_method} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(val: number) => [`${formatNum(val)} attempts`, 'Volume']} />
                    <Legend wrapperStyle={{ fontSize: '11px' }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </figure>

            {/* 2. Daily Transaction Volume */}
            <figure className="rounded-xl bg-white border border-slate-200 p-4">
              <figcaption className="text-sm font-semibold text-slate-900 mb-3">
                2. Daily Transaction Volume & Conversion %
              </figcaption>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={daily_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={(v) => v.slice(5)} />
                    <YAxis yAxisId="left" tick={{ fontSize: 10 }} />
                    <YAxis yAxisId="right" orientation="right" domain={[0, 100]} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: '11px' }} />
                    <Line
                      yAxisId="left"
                      type="monotone"
                      dataKey="attempts"
                      name="Attempts"
                      stroke="#0f2942"
                      strokeWidth={2}
                      dot={false}
                    />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="conversion_rate"
                      name="Conv %"
                      stroke="#0d9488"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </figure>

            {/* 3. Successful vs Failed Transactions */}
            <figure className="rounded-xl bg-white border border-slate-200 p-4">
              <figcaption className="text-sm font-semibold text-slate-900 mb-3">
                3. Successful vs Failed Transactions (Daily)
              </figcaption>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={daily_trends.slice(-21)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={(v) => v.slice(5)} />
                    <YAxis tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: '11px' }} />
                    <Bar dataKey="successful_transactions" name="Success" stackId="a" fill="#0d9488" />
                    <Bar dataKey="failed_transactions" name="Failed" stackId="a" fill="#e11d48" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </figure>
          </div>

          {/* Charts Row 2: Conversion, AOV, Merchant Contribution by Method */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            {/* 4. Conversion by Payment Method */}
            <figure className="rounded-xl bg-white border border-slate-200 p-4">
              <figcaption className="text-sm font-semibold text-slate-900 mb-3">
                4. Conversion Rate by Payment Method (%)
              </figcaption>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={payment_method_metrics} layout="vertical" margin={{ left: 18 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} />
                    <YAxis type="category" dataKey="payment_method" width={90} tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(val: number) => [`${val.toFixed(1)}%`, 'Conversion']} />
                    <Bar dataKey="conversion_rate" name="Conversion %" fill="#0070f3" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </figure>

            {/* 5. Average Transaction Value by Payment Method */}
            <figure className="rounded-xl bg-white border border-slate-200 p-4">
              <figcaption className="text-sm font-semibold text-slate-900 mb-3">
                5. Average Transaction Value by Method (₹)
              </figcaption>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={payment_method_metrics}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="payment_method" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 10 }} />
                    <Tooltip formatter={(val: number) => [formatINR(val), 'Avg Value']} />
                    <Bar dataKey="average_transaction_value" name="AOV (₹)" fill="#0f2942" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </figure>

            {/* 6. Merchant Contribution by Payment Method */}
            <figure className="rounded-xl bg-white border border-slate-200 p-4">
              <figcaption className="text-sm font-semibold text-slate-900 mb-3">
                6. Net Merchant Contribution by Method (₹)
              </figcaption>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={payment_method_metrics}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="payment_method" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => `₹${Math.round(v / 1000)}k`} />
                    <Tooltip formatter={(val: number) => [formatINR(val), 'Net Contribution']} />
                    <Bar dataKey="merchant_contribution" name="Contribution (₹)" fill="#0d9488" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </figure>
          </div>

          {/* Payment Method Economics Table + Failure Reasons */}
          <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
            <div className="xl:col-span-2 rounded-xl bg-white border border-slate-200 p-4">
              <h3 className="text-sm font-semibold text-slate-900 mb-3">
                Payment Method Unit Economics (SYNTHETIC)
              </h3>
              <div className="table-wrapper" tabIndex={0} role="region" aria-label="Payment method metrics table">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th scope="col" className="py-2 pr-3 font-semibold">Method</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">Attempts</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">Conv %</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">AOV</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">Pay Cost</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">Refund %</th>
                      <th scope="col" className="py-2 pl-2 font-semibold text-right">Net Contrib.</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {payment_method_metrics.map((m) => (
                      <tr key={m.payment_method} className="hover:bg-slate-50">
                        <th scope="row" className="py-2.5 pr-3 font-semibold text-slate-900 whitespace-nowrap">
                          {m.payment_method}
                        </th>
                        <td className="py-2.5 px-2 text-right">{formatNum(m.attempts)}</td>
                        <td className="py-2.5 px-2 text-right font-medium">{formatPct(m.conversion_rate, 1)}</td>
                        <td className="py-2.5 px-2 text-right">{formatINR(m.average_transaction_value)}</td>
                        <td className="py-2.5 px-2 text-right text-slate-600">{formatINR(m.applicable_payment_cost)}</td>
                        <td className="py-2.5 px-2 text-right">{formatPct(m.refund_rate, 1)}</td>
                        <td className="py-2.5 pl-2 text-right font-semibold text-teal-800">
                          {formatINR(m.merchant_contribution)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-xl bg-white border border-slate-200 p-4">
              <h3 className="text-sm font-semibold text-slate-900 mb-3">
                Top Checkout Failure Reasons
              </h3>
              <ul className="space-y-2.5">
                {failure_reasons.slice(0, 6).map((f) => (
                  <li key={f.reason} className="text-xs">
                    <div className="flex justify-between mb-1">
                      <span className="font-medium text-slate-800">{f.reason.replace(/_/g, ' ')}</span>
                      <span className="text-slate-600">
                        {formatNum(f.count)} ({f.share_pct}%)
                      </span>
                    </div>
                    <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden">
                      <div className="h-full bg-rose-500 rounded-full" style={{ width: `${f.share_pct}%` }} />
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Customer Segment Table + ML Diagnostics */}
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
            <div className="rounded-xl bg-white border border-slate-200 p-4">
              <h3 className="text-sm font-semibold text-slate-900 mb-3">
                Customer Segment Performance
              </h3>
              <div className="table-wrapper" tabIndex={0} role="region" aria-label="Customer segment metrics">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th scope="col" className="py-2 pr-3 font-semibold">Segment</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">Attempts</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">Conv %</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">AOV</th>
                      <th scope="col" className="py-2 px-2 font-semibold text-right">Refund %</th>
                      <th scope="col" className="py-2 pl-2 font-semibold text-right">Net Contrib.</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {segment_metrics.map((s) => (
                      <tr key={s.customer_segment} className="hover:bg-slate-50">
                        <th scope="row" className="py-2.5 pr-3 font-semibold text-slate-900">
                          {s.customer_segment}
                        </th>
                        <td className="py-2.5 px-2 text-right">{formatNum(s.attempts)}</td>
                        <td className="py-2.5 px-2 text-right">{formatPct(s.conversion_rate, 1)}</td>
                        <td className="py-2.5 px-2 text-right">{formatINR(s.average_order_value)}</td>
                        <td className="py-2.5 px-2 text-right">{formatPct(s.refund_rate, 1)}</td>
                        <td className="py-2.5 pl-2 text-right font-semibold text-teal-800">
                          {formatINR(s.merchant_contribution)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {mlInsights && (
              <div className="rounded-xl bg-white border border-slate-200 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-900">
                    ML Conversion Model Diagnostics
                  </h3>
                  <span className="text-[11px] font-medium bg-slate-100 text-slate-700 px-2 py-0.5 rounded">
                    LR AUC {mlInsights.logistic_auc} • GBT AUC {mlInsights.gb_auc}
                  </span>
                </div>
                <div className="space-y-2">
                  {mlInsights.top_conversion_drivers.slice(0, 6).map((d) => (
                    <div key={d.feature} className="text-xs">
                      <div className="flex justify-between mb-1">
                        <span className="font-medium text-slate-800">{d.label}</span>
                        <span className="text-slate-600">{d.importance.toFixed(1)}%</span>
                      </div>
                      <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-[#0f2942] rounded-full"
                          style={{ width: `${Math.min(100, d.importance * 2)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};
