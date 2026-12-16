import React, { useCallback, useEffect, useState } from 'react';
import { Menu, Building2, AlertCircle, Play, ShieldAlert } from 'lucide-react';
import type {
  DashboardResponse,
  DemoRunResponse,
  ExperimentRecord,
  MerchantProfile,
  MLInsightsResponse,
  NavTab,
  Opportunity,
  OpportunityListResponse,
} from './types/api';
import { api, type DashboardQueryParams } from './api/client';
import { LoginScreen } from './components/LoginScreen';
import { Sidebar } from './components/Sidebar';
import { OverviewView } from './components/OverviewView';
import { IntelligenceView } from './components/IntelligenceView';
import { OpportunitiesView } from './components/OpportunitiesView';
import { SimulatorView } from './components/SimulatorView';
import { ExperimentsView } from './components/ExperimentsView';
import { ImpactReportsView } from './components/ImpactReportsView';
import { CopilotView } from './components/CopilotView';
import { SettingsView } from './components/SettingsView';

export function App() {
  const [authenticated, setAuthenticated] = useState(false);
  const [judgeMode, setJudgeMode] = useState(false);
  const [userEmail, setUserEmail] = useState('');
  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [merchants, setMerchants] = useState<MerchantProfile[]>([]);
  const [selectedMerchantId, setSelectedMerchantId] = useState<string>('merch_elec_mumbai');
  const [filters, setFilters] = useState<DashboardQueryParams>({});

  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [mlInsights, setMlInsights] = useState<MLInsightsResponse | null>(null);
  const [oppResp, setOppResp] = useState<OpportunityListResponse | null>(null);
  const [experiments, setExperiments] = useState<ExperimentRecord[]>([]);

  const [seedOpportunity, setSeedOpportunity] = useState<Opportunity | null>(null);
  const [selectedExpId, setSelectedExpId] = useState<string | null>(null);
  const [demoResult, setDemoResult] = useState<DemoRunResponse | null>(null);

  const [loading, setLoading] = useState(false);
  const [demoRunning, setDemoRunning] = useState(false);
  const [error, setError] = useState('');

  const loadMerchantBundle = useCallback(
    async (merchantId: string, activeFilters: DashboardQueryParams) => {
      setLoading(true);
      setError('');
      try {
        const [dash, ml, opps, exps] = await Promise.all([
          api.getDashboard(merchantId, activeFilters),
          api.getMLInsights(merchantId),
          api.getOpportunities(merchantId),
          api.listExperiments(merchantId),
        ]);
        setDashboard(dash);
        setMlInsights(ml);
        setOppResp(opps);
        setExperiments(exps);
        if (exps.length > 0 && !exps.some((e) => e.experiment_id === selectedExpId)) {
          const completed = exps.find((e) => e.report !== null);
          setSelectedExpId(completed ? completed.experiment_id : exps[0].experiment_id);
        }
      } catch (err: any) {
        setError(err.message || 'Unable to load merchant intelligence from backend API.');
      } finally {
        setLoading(false);
      }
    },
    [selectedExpId]
  );

  const refreshExperiments = useCallback(async () => {
    const exps = await api.listExperiments(selectedMerchantId);
    setExperiments(exps);
    const completed = exps.find((e) => e.report !== null);
    if (completed) {
      setSelectedExpId(completed.experiment_id);
    }
  }, [selectedMerchantId]);

  useEffect(() => {
    if (!authenticated) return;
    api
      .getMerchants()
      .then((list) => {
        setMerchants(list);
        if (list.length > 0 && !list.some((m) => m.merchant_id === selectedMerchantId)) {
          setSelectedMerchantId(list[0].merchant_id);
        }
      })
      .catch((err) => setError(err.message || 'Failed to load merchants'));
  }, [authenticated, selectedMerchantId]);

  useEffect(() => {
    if (!authenticated || !selectedMerchantId) return;
    loadMerchantBundle(selectedMerchantId, filters);
  }, [authenticated, selectedMerchantId, filters, loadMerchantBundle]);

  const handleEnterApp = (mode: 'judge_demo' | 'standard', email: string) => {
    setJudgeMode(mode === 'judge_demo');
    setUserEmail(email);
    setAuthenticated(true);
    setActiveTab('overview');
  };

  const handleMerchantChange = (nextId: string) => {
    setSelectedMerchantId(nextId);
    setFilters({});
    setSeedOpportunity(null);
    setDemoResult(null);
  };

  const handleRunDemo = async () => {
    setDemoRunning(true);
    setError('');
    try {
      const res = await api.runDemo(selectedMerchantId);
      setDemoResult(res);
      setSeedOpportunity(res.opportunity_used);
      setSelectedExpId(res.experiment.experiment_id);
      await refreshExperiments();
    } catch (err: any) {
      setError(err.message || 'Demo run failed');
    } finally {
      setDemoRunning(false);
    }
  };

  const handleResetDemo = async () => {
    setDemoRunning(true);
    setError('');
    try {
      await api.resetDemo();
      setDemoResult(null);
      setSeedOpportunity(null);
      setFilters({});
      const list = await api.getMerchants();
      setMerchants(list);
      await loadMerchantBundle(selectedMerchantId, {});
    } catch (err: any) {
      setError(err.message || 'Failed to reset demo data');
    } finally {
      setDemoRunning(false);
    }
  };

  if (!authenticated) {
    return <LoginScreen onEnterApp={handleEnterApp} />;
  }

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      <a href="#main-content" className="visually-hidden bg-white px-3 py-2 text-xs font-semibold">
        Skip to main content
      </a>

      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        userEmail={userEmail}
        judgeMode={judgeMode}
        onLogout={() => setAuthenticated(false)}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Application Header */}
        <header className="sticky top-0 z-30 bg-white border-b border-slate-200 px-4 sm:px-6 py-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(true)}
                aria-label="Open navigation menu"
                className="lg:hidden p-2 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100"
              >
                <Menu className="w-5 h-5" aria-hidden="true" />
              </button>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-base sm:text-lg font-bold text-slate-900 capitalize">
                    {activeTab === 'impact'
                      ? 'Experiment Impact Reports'
                      : activeTab === 'copilot'
                      ? 'AI Business Copilot'
                      : activeTab}
                  </h1>
                  <span className="rounded bg-amber-50 border border-amber-200 text-amber-800 px-2 py-0.5 text-[10px] font-bold tracking-wide">
                    SYNTHETIC DATA
                  </span>
                </div>
                <p className="text-[11px] text-slate-500 hidden sm:block">
                  Payments: Win Acceptance and Engagement • Team bonz.ai
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <div className="flex items-center gap-2 bg-slate-50 border border-slate-300 rounded-lg px-2.5 py-1.5">
                <Building2 className="w-4 h-4 text-[#0f2942]" aria-hidden="true" />
                <label htmlFor="merchant-selector" className="visually-hidden">
                  Select Merchant Profile
                </label>
                <select
                  id="merchant-selector"
                  value={selectedMerchantId}
                  onChange={(e) => handleMerchantChange(e.target.value)}
                  className="bg-transparent text-xs font-semibold text-slate-900 focus:outline-none cursor-pointer"
                >
                  {merchants.map((m) => (
                    <option key={m.merchant_id} value={m.merchant_id}>
                      {m.name} ({m.category})
                    </option>
                  ))}
                </select>
              </div>

              <button
                type="button"
                onClick={handleRunDemo}
                disabled={demoRunning}
                className="hidden sm:inline-flex items-center gap-1.5 rounded-lg bg-teal-700 hover:bg-teal-800 disabled:opacity-60 text-white px-3 py-1.5 text-xs font-semibold cursor-pointer"
              >
                <Play className="w-3.5 h-3.5" aria-hidden="true" />
                <span>{demoRunning ? 'Running...' : 'Run Demo Experiment'}</span>
              </button>
            </div>
          </div>
        </header>

        <main id="main-content" tabIndex={-1} className="flex-1 p-4 sm:p-6 max-w-[1440px] w-full mx-auto">
          {error && (
            <div
              role="alert"
              className="mb-4 rounded-xl bg-rose-50 border border-rose-200 p-4 flex items-center justify-between gap-3 text-sm text-rose-900"
            >
              <div className="flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{error}</span>
              </div>
              <button
                type="button"
                onClick={() => loadMerchantBundle(selectedMerchantId, filters)}
                className="rounded-md bg-rose-700 text-white px-3 py-1 text-xs font-semibold cursor-pointer"
              >
                Retry
              </button>
            </div>
          )}

          {!dashboard && loading ? (
            <div className="rounded-xl bg-white border border-slate-200 p-12 text-center text-sm text-slate-500">
              Loading merchant payment intelligence...
            </div>
          ) : !dashboard ? (
            <div className="rounded-xl bg-white border border-slate-200 p-10 text-center space-y-2">
              <ShieldAlert className="w-8 h-8 text-amber-600 mx-auto" aria-hidden="true" />
              <p className="text-sm font-semibold text-slate-800">Backend API Unavailable</p>
              <p className="text-xs text-slate-500">
                Ensure the FastAPI server is running on port 8000 and retry.
              </p>
            </div>
          ) : (
            <>
              {activeTab === 'overview' && (
                <OverviewView
                  dashboard={dashboard}
                  opportunities={oppResp?.opportunities || []}
                  mlInsights={mlInsights}
                  experiments={experiments}
                  demoResult={demoResult}
                  demoRunning={demoRunning}
                  onRunDemo={handleRunDemo}
                  onResetDemo={handleResetDemo}
                  onNavigate={setActiveTab}
                  onSimulateOpportunity={(opp) => {
                    setSeedOpportunity(opp);
                    setActiveTab('simulator');
                  }}
                  onSelectExperimentReport={(id) => {
                    setSelectedExpId(id);
                    setActiveTab('impact');
                  }}
                />
              )}

              {activeTab === 'intelligence' && (
                <IntelligenceView
                  dashboard={dashboard}
                  mlInsights={mlInsights}
                  filters={filters}
                  loading={loading}
                  onChangeFilters={setFilters}
                  onResetFilters={() => setFilters({})}
                />
              )}

              {activeTab === 'opportunities' && (
                <OpportunitiesView
                  merchantName={dashboard.merchant.name}
                  opportunities={oppResp?.opportunities || []}
                  generatedFromRows={oppResp?.generated_from_rows || 0}
                  onLaunchSimulator={(opp) => {
                    setSeedOpportunity(opp);
                    setActiveTab('simulator');
                  }}
                  onCreateExperiment={(opp) => {
                    setSeedOpportunity(opp);
                    setActiveTab('experiments');
                  }}
                />
              )}

              {activeTab === 'simulator' && (
                <SimulatorView
                  dashboard={dashboard}
                  seedOpportunity={seedOpportunity}
                  onCreateExperimentFromSim={(opp) => {
                    setSeedOpportunity(opp);
                    setActiveTab('experiments');
                  }}
                />
              )}

              {activeTab === 'experiments' && (
                <ExperimentsView
                  merchantId={selectedMerchantId}
                  merchantName={dashboard.merchant.name}
                  opportunities={oppResp?.opportunities || []}
                  experiments={experiments}
                  seedOpportunity={seedOpportunity}
                  availableSegments={dashboard.available_segments}
                  onExperimentsChanged={refreshExperiments}
                  onViewReport={(id) => {
                    setSelectedExpId(id);
                    setActiveTab('impact');
                  }}
                />
              )}

              {activeTab === 'impact' && (
                <ImpactReportsView
                  experiments={experiments}
                  selectedExperimentId={selectedExpId}
                  onSelectExperimentId={setSelectedExpId}
                  onAskCopilot={(id) => {
                    setSelectedExpId(id);
                    setActiveTab('copilot');
                  }}
                />
              )}

              {activeTab === 'copilot' && (
                <CopilotView
                  merchantId={selectedMerchantId}
                  merchantName={dashboard.merchant.name}
                  selectedExperimentId={selectedExpId}
                />
              )}

              {activeTab === 'settings' && (
                <SettingsView
                  merchants={merchants}
                  onResetDemo={handleResetDemo}
                  demoRunning={demoRunning}
                />
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
