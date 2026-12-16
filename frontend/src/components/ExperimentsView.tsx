import React, { useEffect, useState } from 'react';
import { FlaskConical, Play, CheckCircle2, FileBarChart2, Plus } from 'lucide-react';
import type { ExperimentRecord, Opportunity } from '../types/api';
import { api } from '../api/client';
import { formatNum } from '../utils/format';

interface ExperimentsViewProps {
  merchantId: string;
  merchantName: string;
  opportunities: Opportunity[];
  experiments: ExperimentRecord[];
  seedOpportunity: Opportunity | null;
  availableSegments: string[];
  onExperimentsChanged: () => Promise<void>;
  onViewReport: (expId: string) => void;
}

export const ExperimentsView: React.FC<ExperimentsViewProps> = ({
  merchantId,
  merchantName,
  opportunities,
  experiments,
  seedOpportunity,
  availableSegments,
  onExperimentsChanged,
  onViewReport,
}) => {
  const [selectedOppId, setSelectedOppId] = useState<string>(seedOpportunity?.opportunity_id || '');
  const [name, setName] = useState('');
  const [hypothesis, setHypothesis] = useState('');
  const [interventionType, setInterventionType] = useState('eligible_emi_prominence');
  const [targetSegment, setTargetSegment] = useState('All');
  const [minAmount, setMinAmount] = useState(15000);
  const [maxAmount, setMaxAmount] = useState(500000);
  const [treatmentPct, setTreatmentPct] = useState(50);
  const [primaryMetric, setPrimaryMetric] = useState('checkout_conversion_rate');
  const [sampleSize, setSampleSize] = useState(1400);
  const [randomSeed, setRandomSeed] = useState(20261215);
  const [guardrails, setGuardrails] = useState<string[]>([
    'refund_rate',
    'net_contribution_per_attempt',
    'payment_failure_rate',
  ]);
  const [submitting, setSubmitting] = useState(false);
  const [busyExpId, setBusyExpId] = useState<string | null>(null);
  const [error, setError] = useState('');

  const applyOpportunity = (opp: Opportunity | undefined) => {
    if (!opp) return;
    const rec = opp.recommended_experiment || {};
    setSelectedOppId(opp.opportunity_id);
    setName(String(rec.name || opp.title));
    setHypothesis(String(rec.hypothesis || opp.business_problem));
    setInterventionType(String(rec.intervention_type || 'upi_intent_fastpath'));
    setTargetSegment(String(rec.target_segment || 'All'));
    setMinAmount(Number(rec.min_amount ?? 0));
    setMaxAmount(Number(rec.max_amount ?? 500000));
    setPrimaryMetric(String(rec.primary_metric || 'checkout_conversion_rate'));
    setSampleSize(Number(rec.sample_size || 1200));
    if (Array.isArray(rec.guardrail_metrics)) {
      setGuardrails(rec.guardrail_metrics);
    }
  };

  useEffect(() => {
    if (seedOpportunity) {
      applyOpportunity(seedOpportunity);
    } else if (opportunities[0] && !name) {
      applyOpportunity(opportunities[0]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [merchantId, seedOpportunity?.opportunity_id]);

  const toggleGuardrail = (metric: string) => {
    setGuardrails((prev) =>
      prev.includes(metric) ? prev.filter((m) => m !== metric) : [...prev, metric]
    );
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await api.createExperiment({
        merchant_id: merchantId,
        opportunity_id: selectedOppId || null,
        name,
        hypothesis,
        intervention_type: interventionType,
        target_segment: targetSegment,
        min_amount: minAmount,
        max_amount: maxAmount,
        treatment_allocation_pct: treatmentPct,
        primary_metric: primaryMetric,
        guardrail_metrics: guardrails.length ? guardrails : ['refund_rate'],
        sample_size: sampleSize,
        random_seed: randomSeed,
      });
      await onExperimentsChanged();
    } catch (err: any) {
      setError(err.message || 'Failed to create experiment');
    } finally {
      setSubmitting(false);
    }
  };

  const handleStart = async (expId: string) => {
    setBusyExpId(expId);
    setError('');
    try {
      await api.startExperiment(expId);
      await onExperimentsChanged();
    } catch (err: any) {
      setError(err.message || 'Failed to start experiment');
    } finally {
      setBusyExpId(null);
    }
  };

  const handleComplete = async (expId: string) => {
    setBusyExpId(expId);
    setError('');
    try {
      await api.completeExperiment(expId);
      await onExperimentsChanged();
    } catch (err: any) {
      setError(err.message || 'Failed to complete experiment');
    } finally {
      setBusyExpId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-xl bg-white border border-slate-200 p-5">
        <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700">
          <FlaskConical className="w-4 h-4" aria-hidden="true" />
          <span>Controlled Experiment Manager (Module D)</span>
        </div>
        <h2 className="text-lg font-bold text-slate-900 mt-1">
          Design, Randomize & Monitor Experiments — {merchantName}
        </h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Simulated randomized assignment uses deterministic SHA-256 hashing with configurable seed
          so control and treatment comparisons are 100% reproducible.
        </p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Create Experiment Form */}
        <form
          onSubmit={handleCreate}
          className="xl:col-span-5 rounded-xl bg-white border border-slate-200 p-5 space-y-4"
        >
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <Plus className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>Configure New Experiment</span>
            </h3>
            <span className="text-[11px] text-slate-500">Seeded Simulation</span>
          </div>

          <div>
            <label htmlFor="exp-opp" className="block text-xs font-medium text-slate-700 mb-1">
              1. Link AI Opportunity (Optional)
            </label>
            <select
              id="exp-opp"
              value={selectedOppId}
              onChange={(e) => {
                const opp = opportunities.find((o) => o.opportunity_id === e.target.value);
                setSelectedOppId(e.target.value);
                if (opp) applyOpportunity(opp);
              }}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 bg-white"
            >
              <option value="">Custom Experiment</option>
              {opportunities.map((o) => (
                <option key={o.opportunity_id} value={o.opportunity_id}>
                  {o.title}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="exp-name" className="block text-xs font-medium text-slate-700 mb-1">
              2. Experiment Name
            </label>
            <input
              id="exp-name"
              type="text"
              required
              minLength={3}
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900"
            />
          </div>

          <div>
            <label htmlFor="exp-hyp" className="block text-xs font-medium text-slate-700 mb-1">
              Hypothesis
            </label>
            <textarea
              id="exp-hyp"
              rows={2}
              required
              minLength={5}
              value={hypothesis}
              onChange={(e) => setHypothesis(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="exp-int" className="block text-xs font-medium text-slate-700 mb-1">
                Intervention Type
              </label>
              <select
                id="exp-int"
                value={interventionType}
                onChange={(e) => setInterventionType(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white"
              >
                <option value="eligible_emi_prominence">Eligible EMI Prominence</option>
                <option value="upi_intent_fastpath">UPI Intent Fast-Path</option>
                <option value="offer_rationalization">Offer Rationalization Holdout</option>
                <option value="targeted_upi_incentive">Targeted UPI Incentive</option>
                <option value="checkout_copy_clarity">Checkout Copy Clarity</option>
              </select>
            </div>

            <div>
              <label htmlFor="exp-seg" className="block text-xs font-medium text-slate-700 mb-1">
                3. Eligible Segment
              </label>
              <select
                id="exp-seg"
                value={targetSegment}
                onChange={(e) => setTargetSegment(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white"
              >
                <option value="All">All Segments</option>
                {availableSegments.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="exp-min" className="block text-xs font-medium text-slate-700 mb-1">
                Min Cart Value (₹)
              </label>
              <input
                id="exp-min"
                type="number"
                min={0}
                value={minAmount}
                onChange={(e) => setMinAmount(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
              />
            </div>

            <div>
              <label htmlFor="exp-max" className="block text-xs font-medium text-slate-700 mb-1">
                Max Cart Value (₹)
              </label>
              <input
                id="exp-max"
                type="number"
                min={100}
                value={maxAmount}
                onChange={(e) => setMaxAmount(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
              />
            </div>

            <div>
              <label htmlFor="exp-alloc" className="block text-xs font-medium text-slate-700 mb-1">
                4. Treatment Split (%)
              </label>
              <input
                id="exp-alloc"
                type="number"
                min={10}
                max={90}
                value={treatmentPct}
                onChange={(e) => setTreatmentPct(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
              />
            </div>

            <div>
              <label htmlFor="exp-primary" className="block text-xs font-medium text-slate-700 mb-1">
                5. Primary Metric
              </label>
              <select
                id="exp-primary"
                value={primaryMetric}
                onChange={(e) => setPrimaryMetric(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white"
              >
                <option value="checkout_conversion_rate">Checkout Conversion Rate</option>
                <option value="net_contribution_per_attempt">Net Contribution / Attempt</option>
              </select>
            </div>

            <div>
              <label htmlFor="exp-sample" className="block text-xs font-medium text-slate-700 mb-1">
                Target Sample Size
              </label>
              <input
                id="exp-sample"
                type="number"
                min={100}
                max={10000}
                step={100}
                value={sampleSize}
                onChange={(e) => setSampleSize(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
              />
            </div>

            <div>
              <label htmlFor="exp-seed" className="block text-xs font-medium text-slate-700 mb-1">
                Random Seed
              </label>
              <input
                id="exp-seed"
                type="number"
                min={1}
                value={randomSeed}
                onChange={(e) => setRandomSeed(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs font-mono"
              />
            </div>
          </div>

          <fieldset className="border border-slate-200 rounded-lg p-3">
            <legend className="text-xs font-semibold text-slate-700 px-1">
              6. Guardrail Metrics
            </legend>
            <div className="flex flex-wrap gap-3 text-xs mt-1">
              {[
                { id: 'refund_rate', label: 'Refund Rate' },
                { id: 'net_contribution_per_attempt', label: 'Net Contribution / Attempt' },
                { id: 'payment_failure_rate', label: 'Payment Failure Rate' },
                { id: 'checkout_conversion_rate', label: 'Conversion Floor' },
              ].map((g) => (
                <label key={g.id} className="inline-flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={guardrails.includes(g.id)}
                    onChange={() => toggleGuardrail(g.id)}
                    className="accent-teal-700"
                  />
                  <span>{g.label}</span>
                </label>
              ))}
            </div>
          </fieldset>

          {error && (
            <div role="alert" className="rounded-lg bg-rose-50 border border-rose-200 p-2.5 text-xs text-rose-800">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-[#0f2942] hover:bg-[#173a5e] text-white font-semibold py-2.5 text-xs cursor-pointer disabled:opacity-60"
          >
            {submitting ? 'Creating Experiment...' : 'Create Controlled Experiment (Draft)'}
          </button>
        </form>

        {/* Experiments Pipeline & Monitoring */}
        <div className="xl:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">
              Experiment Pipeline ({experiments.length})
            </h3>
            <span className="text-xs text-slate-500">Control vs Treatment Split</span>
          </div>

          {experiments.length === 0 ? (
            <div className="rounded-xl bg-white border border-slate-200 p-8 text-center text-sm text-slate-500">
              No experiments created for this merchant yet. Create one using the form on the left.
            </div>
          ) : (
            <div className="space-y-3">
              {experiments.map((exp) => (
                <div
                  key={exp.experiment_id}
                  className="rounded-xl bg-white border border-slate-200 p-4 space-y-3"
                >
                  <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold border ${
                            exp.status === 'completed'
                              ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                              : exp.status === 'running'
                              ? 'bg-blue-50 text-blue-800 border-blue-200'
                              : 'bg-slate-100 text-slate-700 border-slate-200'
                          }`}
                        >
                          {exp.status.toUpperCase()}
                        </span>
                        <span className="text-[11px] font-mono text-slate-500">
                          {exp.experiment_id} • seed={exp.random_seed}
                        </span>
                      </div>
                      <h4 className="text-sm font-bold text-slate-900 mt-1">{exp.name}</h4>
                      <p className="text-xs text-slate-600 mt-0.5">{exp.hypothesis}</p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      {exp.status === 'draft' && (
                        <button
                          type="button"
                          disabled={busyExpId === exp.experiment_id}
                          onClick={() => handleStart(exp.experiment_id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-blue-700 hover:bg-blue-800 text-white px-3 py-1.5 text-xs font-semibold cursor-pointer"
                        >
                          <Play className="w-3.5 h-3.5" aria-hidden="true" />
                          <span>Start Experiment</span>
                        </button>
                      )}
                      {exp.status !== 'completed' && (
                        <button
                          type="button"
                          disabled={busyExpId === exp.experiment_id}
                          onClick={() => handleComplete(exp.experiment_id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-teal-700 hover:bg-teal-800 text-white px-3 py-1.5 text-xs font-semibold cursor-pointer"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" aria-hidden="true" />
                          <span>Complete & Measure</span>
                        </button>
                      )}
                      {exp.report && (
                        <button
                          type="button"
                          onClick={() => onViewReport(exp.experiment_id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 px-3 py-1.5 text-xs font-semibold cursor-pointer"
                        >
                          <FileBarChart2 className="w-3.5 h-3.5" aria-hidden="true" />
                          <span>View Report</span>
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Metadata & Progress */}
                  <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-600">
                    <span>
                      Audience: <strong>{exp.target_segment}</strong> (₹{formatNum(exp.min_amount)}–₹
                      {formatNum(exp.max_amount)})
                    </span>
                    <span>
                      Split: <strong>{100 - exp.treatment_allocation_pct}%</strong> Control /{' '}
                      <strong>{exp.treatment_allocation_pct}%</strong> Treatment
                    </span>
                    <span>
                      Sample: <strong>{formatNum(exp.sample_size)}</strong>
                    </span>
                  </div>

                  <div className="space-y-1">
                    <div className="flex justify-between text-[11px] text-slate-500">
                      <span>Simulated Rollout Progress</span>
                      <span>{exp.progress_pct}%</span>
                    </div>
                    <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full ${
                          exp.status === 'completed' ? 'bg-teal-600' : 'bg-blue-600'
                        }`}
                        style={{ width: `${exp.progress_pct}%` }}
                      />
                    </div>
                  </div>

                  {exp.report && (
                    <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="font-semibold text-slate-800">
                          {exp.status === 'running' ? 'Interim Monitor:' : 'Final Result:'}
                        </span>{' '}
                        Control {exp.report.control.conversion_rate}% vs Treatment{' '}
                        {exp.report.treatment.conversion_rate}% ({exp.report.absolute_uplift_pp >= 0 ? '+' : ''}
                        {exp.report.absolute_uplift_pp} pp, p={exp.report.p_value.toFixed(4)})
                      </div>
                      <span className="font-semibold text-teal-800">
                        {exp.report.conclusion_status.replace('_', ' ').toUpperCase()}
                      </span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
