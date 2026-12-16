import React, { useState } from 'react';
import { Bot, Send, Sparkles } from 'lucide-react';
import type { CopilotResponse } from '../types/api';
import { api } from '../api/client';

interface CopilotViewProps {
  merchantId: string;
  merchantName: string;
  selectedExperimentId: string | null;
}

interface ChatTurn {
  role: 'user' | 'assistant';
  content: string;
  meta?: CopilotResponse;
}

const PRESET_QUESTIONS = [
  'Why is my checkout conversion declining?',
  'Which payment method has the highest success rate?',
  'What is my most promising experiment?',
  'Did my previous experiment improve merchant contribution?',
  'Which customer segment should I investigate?',
  'Explain my experiment results in simple language.',
];

export const CopilotView: React.FC<CopilotViewProps> = ({
  merchantId,
  merchantName,
  selectedExperimentId,
}) => {
  const [question, setQuestion] = useState('');
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const submitQuestion = async (qText: string) => {
    const trimmed = qText.trim();
    if (!trimmed || loading) return;
    setError('');
    setQuestion('');
    const nextTurns: ChatTurn[] = [...turns, { role: 'user', content: trimmed }];
    setTurns(nextTurns);
    setLoading(true);
    try {
      const res = await api.askCopilot({
        merchant_id: merchantId,
        question: trimmed,
        experiment_id: selectedExperimentId,
        history: nextTurns.map((t) => ({ role: t.role, content: t.content })),
      });
      setTurns((prev) => [...prev, { role: 'assistant', content: res.answer, meta: res }]);
    } catch (err: any) {
      setError(err.message || 'Failed to reach AI Copilot');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    submitQuestion(question);
  };

  return (
    <div className="space-y-5 max-w-4xl">
      <div className="rounded-xl bg-white border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-700">
            <Bot className="w-4 h-4" aria-hidden="true" />
            <span>AI Business Copilot (Module F)</span>
          </div>
          <h2 className="text-lg font-bold text-slate-900 mt-1">
            Ask Questions About {merchantName}
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Grounded in live SQLite analytics, ML drivers, opportunities, and experiment statistics.
            Works locally without paid API keys.
          </p>
        </div>
        <span className="rounded-full bg-teal-50 text-teal-800 border border-teal-200 px-3 py-1 text-xs font-semibold shrink-0">
          Deterministic Economics
        </span>
      </div>

      {/* Preset Questions */}
      <div className="rounded-xl bg-white border border-slate-200 p-4 space-y-2.5">
        <p className="text-xs font-semibold text-slate-600 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-blue-700" aria-hidden="true" />
          <span>Suggested Questions</span>
        </p>
        <div className="flex flex-wrap gap-2">
          {PRESET_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => submitQuestion(q)}
              disabled={loading}
              className="rounded-full border border-slate-300 bg-slate-50 hover:bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-800 transition-colors cursor-pointer"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Conversation History */}
      <div
        className="rounded-xl bg-white border border-slate-200 p-4 min-h-[280px] max-h-[480px] overflow-y-auto space-y-4"
        aria-live="polite"
      >
        {turns.length === 0 ? (
          <div className="text-center py-12 text-sm text-slate-500">
            Select a suggested question above or ask anything about conversion trends, payment mix,
            segment economics, or experiment impact.
          </div>
        ) : (
          turns.map((turn, idx) => (
            <div
              key={idx}
              className={`flex ${turn.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[85%] rounded-xl px-4 py-3 text-sm space-y-3 ${
                  turn.role === 'user'
                    ? 'bg-[#0f2942] text-white'
                    : 'bg-slate-50 border border-slate-200 text-slate-900'
                }`}
              >
                <div className="whitespace-pre-wrap leading-relaxed">{turn.content}</div>
                {turn.meta && (
                  <div className="pt-2 border-t border-slate-200 space-y-2">
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                      {turn.meta.key_numbers.map((k) => (
                        <div key={k.label} className="rounded bg-white border border-slate-200 p-2 text-xs">
                          <p className="text-[10px] text-slate-500">{k.label}</p>
                          <p className="font-bold text-slate-900">{k.value}</p>
                        </div>
                      ))}
                    </div>
                    <p className="text-[10px] text-slate-500">
                      Engine: <code>{turn.meta.provider_used}</code> • Data:{' '}
                      <code>{turn.meta.data_label}</code>
                    </p>
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        {loading && (
          <div className="text-xs text-slate-500 italic">Analyzing merchant metrics...</div>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-lg bg-rose-50 border border-rose-200 p-3 text-xs text-rose-800">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex gap-2">
        <label htmlFor="copilot-input" className="visually-hidden">
          Ask AI Business Copilot
        </label>
        <input
          id="copilot-input"
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask why conversion dropped, which segment to investigate, or to explain your experiment..."
          className="flex-1 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-900"
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-[#0f2942] hover:bg-[#173a5e] disabled:opacity-50 text-white px-4 py-2.5 text-sm font-semibold cursor-pointer"
        >
          <Send className="w-4 h-4" aria-hidden="true" />
          <span>Ask</span>
        </button>
      </form>
    </div>
  );
};
