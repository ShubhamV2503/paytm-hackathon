import React, { useState } from 'react';
import { ShieldCheck, PlayCircle, ArrowRight, Lock, Mail } from 'lucide-react';

interface LoginScreenProps {
  onEnterApp: (mode: 'judge_demo' | 'standard', userEmail: string) => void;
}

export const LoginScreen: React.FC<LoginScreenProps> = ({ onEnterApp }) => {
  const [email, setEmail] = useState('analyst@bonz-demo.local');
  const [password, setPassword] = useState('PaytmMix@2026');
  const [error, setError] = useState('');
  const [touched, setTouched] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (!email.includes('@') || password.length < 6) {
      setError('Enter a valid demo email and password (at least 6 characters).');
      return;
    }
    setError('');
    onEnterApp('standard', email);
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-between px-4 py-8">
      <div className="max-w-5xl w-full mx-auto my-auto grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-7 space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800">
            <ShieldCheck className="w-4 h-4" aria-hidden="true" />
            <span>SYNTHETIC HACKATHON PROTOTYPE • TEAM BONZ.AI</span>
          </div>

          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900">
            Paytm Merchant Mix Experiment Engine
          </h1>
          <p className="text-base text-slate-600 leading-relaxed max-w-2xl">
            An AI-powered merchant payment intelligence and controlled experimentation platform
            designed to move beyond descriptive analytics:
          </p>

          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-slate-800">
            {['IDENTIFY', 'SIMULATE', 'EXPERIMENT', 'MEASURE', 'LEARN'].map((step, i) => (
              <React.Fragment key={step}>
                <span className="rounded-md bg-white border border-slate-200 px-3 py-1.5 shadow-2xs">
                  {step}
                </span>
                {i < 4 && <span className="text-slate-400" aria-hidden="true">→</span>}
              </React.Fragment>
            ))}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
            <div className="rounded-lg bg-white border border-slate-200 p-4">
              <p className="text-xs font-medium text-slate-500">Synthetic Dataset</p>
              <p className="text-lg font-bold text-slate-900 mt-1">12,900 Attempts</p>
              <p className="text-xs text-slate-500 mt-0.5">3 realistic merchant verticals</p>
            </div>
            <div className="rounded-lg bg-white border border-slate-200 p-4">
              <p className="text-xs font-medium text-slate-500">Unit Economics</p>
              <p className="text-lg font-bold text-slate-900 mt-1">Net Contribution</p>
              <p className="text-xs text-slate-500 mt-0.5">GMV ≠ merchant profit</p>
            </div>
            <div className="rounded-lg bg-white border border-slate-200 p-4">
              <p className="text-xs font-medium text-slate-500">Causal Rigor</p>
              <p className="text-lg font-bold text-slate-900 mt-1">Seeded A/B Engine</p>
              <p className="text-xs text-slate-500 mt-0.5">Z-test, Bootstrap CI & guardrails</p>
            </div>
          </div>

          <p className="text-xs text-slate-500 border-l-2 border-slate-300 pl-3">
            <strong>Compliance & Guardrail Notice:</strong> No real Paytm accounts, live payment rails,
            or customer PII are connected. All telemetry is deterministically generated and labeled{' '}
            <code className="bg-slate-200 px-1 rounded">SYNTHETIC</code>.
          </p>
        </div>

        <div className="lg:col-span-5">
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 sm:p-8 space-y-6">
            <div>
              <h2 className="text-xl font-semibold text-slate-900">Sign in to Workspace</h2>
              <p className="text-sm text-slate-500 mt-1">
                Use the pre-filled demo credentials or launch Judge Demo Mode directly.
              </p>
            </div>

            <button
              type="button"
              onClick={() => onEnterApp('judge_demo', 'judge@paytm-hackathon.demo')}
              className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-[#0f2942] hover:bg-[#173a5e] text-white font-semibold px-4 py-3 text-sm transition-colors cursor-pointer"
            >
              <PlayCircle className="w-5 h-5 text-teal-300" aria-hidden="true" />
              <span>Enter Judge Demo Mode (No Config Required)</span>
            </button>

            <div className="relative flex items-center">
              <div className="grow border-t border-slate-200" />
              <span className="mx-3 text-xs uppercase tracking-wider text-slate-400">
                or sign in as merchant analyst
              </span>
              <div className="grow border-t border-slate-200" />
            </div>

            <form onSubmit={handleSubmit} className="space-y-4" noValidate>
              <div>
                <label htmlFor="login-email" className="block text-sm font-medium text-slate-700 mb-1">
                  Demo Analyst Email <span aria-hidden="true" className="text-rose-600">*</span>
                </label>
                <div className="relative">
                  <Mail
                    className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
                    aria-hidden="true"
                  />
                  <input
                    id="login-email"
                    name="email"
                    type="email"
                    autoComplete="username"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    aria-invalid={touched && !email.includes('@')}
                    className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2.5 text-sm text-slate-900 focus:border-blue-600"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="login-password" className="block text-sm font-medium text-slate-700 mb-1">
                  Demo Passcode <span aria-hidden="true" className="text-rose-600">*</span>
                </label>
                <div className="relative">
                  <Lock
                    className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
                    aria-hidden="true"
                  />
                  <input
                    id="login-password"
                    name="password"
                    type="password"
                    autoComplete="current-password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    aria-invalid={touched && password.length < 6}
                    className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2.5 text-sm text-slate-900 focus:border-blue-600"
                  />
                </div>
              </div>

              {error && (
                <p role="alert" className="text-xs font-medium text-rose-700 bg-rose-50 border border-rose-200 rounded-md px-3 py-2">
                  {error}
                </p>
              )}

              <button
                type="submit"
                className="w-full inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-900 font-semibold px-4 py-2.5 text-sm transition-colors cursor-pointer"
              >
                <span>Sign In to Dashboard</span>
                <ArrowRight className="w-4 h-4" aria-hidden="true" />
              </button>
            </form>

            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs text-slate-600">
              <p className="font-semibold text-slate-800">Team bonz.ai</p>
              <p className="mt-0.5">Shubham Vishwakarma • Jeet Nakrani • Vembu Konar</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
