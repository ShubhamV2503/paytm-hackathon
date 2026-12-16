import type {
  CopilotResponse,
  DashboardResponse,
  DemoRunResponse,
  ExperimentRecord,
  MerchantProfile,
  MLInsightsResponse,
  OpportunityListResponse,
  ScenarioConfig,
  SimulationResponse,
} from '../types/api';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export interface DashboardQueryParams {
  start_date?: string;
  end_date?: string;
  category?: string;
  payment_method?: string;
  min_amount?: string;
  max_amount?: string;
  customer_segment?: string;
}

export const api = {
  getHealth: () => request<{ status: string; total_synthetic_attempts: number }>('/health'),
  getMerchants: () => request<MerchantProfile[]>('/merchants'),
  getDashboard: (merchantId: string, filters?: DashboardQueryParams) => {
    const qs = new URLSearchParams();
    if (filters) {
      Object.entries(filters).forEach(([k, v]) => {
        if (v !== undefined && v !== null && v !== '' && v !== 'All') {
          qs.set(k, String(v));
        }
      });
    }
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<DashboardResponse>(`/dashboard/${merchantId}${suffix}`);
  },
  getMLInsights: (merchantId: string) =>
    request<MLInsightsResponse>(`/ml-insights/${merchantId}`),
  getOpportunities: (merchantId: string) =>
    request<OpportunityListResponse>(`/opportunities/${merchantId}`),
  runSimulation: (payload: {
    merchant_id: string;
    customer_segment?: string;
    min_amount?: number;
    max_amount?: number;
    scenarios: ScenarioConfig[];
  }) =>
    request<SimulationResponse>('/simulate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listExperiments: (merchantId?: string) =>
    request<ExperimentRecord[]>(
      merchantId ? `/experiments?merchant_id=${encodeURIComponent(merchantId)}` : '/experiments'
    ),
  createExperiment: (payload: Record<string, unknown>) =>
    request<ExperimentRecord>('/experiments', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  startExperiment: (experimentId: string) =>
    request<ExperimentRecord>(`/experiments/${experimentId}/start`, { method: 'POST' }),
  completeExperiment: (experimentId: string) =>
    request<ExperimentRecord>(`/experiments/${experimentId}/complete`, { method: 'POST' }),
  askCopilot: (payload: {
    merchant_id: string;
    question: string;
    experiment_id?: string | null;
    history?: { role: 'user' | 'assistant'; content: string }[];
  }) =>
    request<CopilotResponse>('/copilot/ask', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  runDemo: (merchantId: string) =>
    request<DemoRunResponse>(`/demo/run?merchant_id=${encodeURIComponent(merchantId)}`, {
      method: 'POST',
    }),
  resetDemo: () =>
    request<{ status: string; synthetic_transactions_generated: number }>('/demo/reset', {
      method: 'POST',
    }),
};
