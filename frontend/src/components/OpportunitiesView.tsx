import React from 'react';
import { Sparkles, Sliders, FlaskConical, AlertTriangle, ShieldCheck } from 'lucide-react';
import type { Opportunity } from '../types/api';
import { formatINR, formatNum } from '../utils/format';

interface OpportunitiesViewProps {
  merchantName: string;
  opportunities: Opportunity[];
  generatedFromRows: number;
  onLaunchSimulator: (opp: Opportunity) => void;
  onCreateExperiment: (opp: Opportunity) => void;
}

export const OpportunitiesView: React.FC<OpportunitiesViewProps> = ({
  merchantName,
  opportunities,
  generatedFromRows,
  onLaunchSimulator,
  onCreateExperiment,
}) => {
  return (
    <div className="space-y-6">
      <div className="rounded-xl bg-white border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700">
            <Sparkles className="w-4 h-4" aria-hidden="true" />
            <span>AI Opportunity Detection Engine (Module B)</span>
          </div>
          <h2 className="text-lg font-bold text-slate-900 mt-1">
            Statistically Grounded Opportunities for {merchantName}
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Computed dynamically across {formatNum(generatedFromRows)} SYNTHETIC checkout attempts using
            two-proportion hypothesis tests and scikit-learn permutation importance.
          </p>
        </div>
        <span className="rounded-full bg-slate-100 text-slate-800 px-3 py-1 text-xs font-semibold shrink-0">
          {opportunities.length} Opportunities Detected
        </span>
      </div>

      {opportunities.length === 0 ? (
        <div className="rounded-xl bg-white border border-slate-200 p-8 text-center text-sm text-slate-500">
          No statistically meaningful conversion or margin gaps detected for this merchant.
        </div>
      ) : (
        <div className="space-y-5">
          {opportunities.map((opp) => (
            <article
              key={opp.opportunity_id}
              className="rounded-xl bg-white border border-slate-200 p-5 sm:p-6 space-y-4 shadow-2xs"
            >
              <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-md bg-blue-50 text-blue-800 border border-blue-200 px-2 py-0.5 text-[11px] font-semibold">
                      {opp.category}
                    </span>
                    <span
                      className={`rounded-md px-2 py-0.5 text-[11px] font-semibold border ${
                        opp.confidence_level === 'High'
                          ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                          : opp.confidence_level === 'Moderate'
                          ? 'bg-amber-50 text-amber-800 border-amber-200'
                          : 'bg-slate-100 text-slate-700 border-slate-200'
                      }`}
                    >
                      {opp.confidence_level} Confidence
                    </span>
                    <span className="text-[11px] font-medium text-slate-500">
                      Priority Score: {opp.priority_score}/100
                    </span>
                  </div>
                  <h3 className="text-lg font-bold text-slate-900">{opp.title}</h3>
                </div>

                <div className="flex flex-wrap gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => onLaunchSimulator(opp)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 px-3.5 py-2 text-xs font-semibold cursor-pointer"
                  >
                    <Sliders className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Launch in Simulator</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => onCreateExperiment(opp)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-[#0f2942] hover:bg-[#173a5e] text-white px-3.5 py-2 text-xs font-semibold cursor-pointer"
                  >
                    <FlaskConical className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Create Experiment</span>
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                <div className="lg:col-span-2 space-y-3">
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Business Problem Detected
                    </h4>
                    <p className="text-sm text-slate-800 mt-1">{opp.business_problem}</p>
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Recommended Intervention
                    </h4>
                    <p className="text-sm text-slate-800 mt-1">{opp.recommended_intervention}</p>
                  </div>
                </div>

                <div className="rounded-lg bg-slate-50 border border-slate-200 p-3.5 space-y-2 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-500">Affected Segment</span>
                    <span className="font-semibold text-slate-900 text-right">{opp.affected_segment}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Affected Attempts</span>
                    <span className="font-semibold text-slate-900">{formatNum(opp.affected_attempts)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Expected Impact</span>
                    <span className="font-semibold text-teal-800 text-right">{opp.expected_impact_range}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500">Est. Contribution</span>
                    <span className="font-bold text-teal-800">
                      {formatINR(opp.expected_incremental_contribution)}
                    </span>
                  </div>
                </div>
              </div>

              {/* Supporting Data Pills */}
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                  Supporting Statistical Evidence
                </h4>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                  {Object.entries(opp.supporting_data).map(([k, v]) => (
                    <div key={k} className="rounded-md bg-slate-50 border border-slate-200 px-3 py-2 text-xs">
                      <p className="text-[11px] text-slate-500 truncate">{k.replace(/_/g, ' ')}</p>
                      <p className="font-semibold text-slate-900 mt-0.5 truncate">{String(v)}</p>
                    </div>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-1 border-t border-slate-100 text-xs">
                <div className="space-y-1">
                  <p className="font-semibold text-slate-700 flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5 text-amber-600" aria-hidden="true" />
                    <span>Confidence, Uncertainty & Potential Risks</span>
                  </p>
                  <p className="text-slate-600">{opp.uncertainty_note}</p>
                  <ul className="list-disc pl-4 text-slate-600 space-y-0.5">
                    {opp.potential_risks.map((r) => (
                      <li key={r}>{r}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-lg bg-teal-50/70 border border-teal-200 p-3 space-y-1.5">
                  <p className="font-semibold text-teal-900 flex items-center gap-1.5">
                    <ShieldCheck className="w-4 h-4 text-teal-700" aria-hidden="true" />
                    <span>Recommended Experiment & Guardrail</span>
                  </p>
                  <p className="text-teal-900 font-medium">{opp.recommended_experiment.name}</p>
                  <p className="text-teal-800">{opp.compliance_note}</p>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
