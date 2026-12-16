import React from 'react';
import {
  LayoutDashboard,
  LineChart,
  Sparkles,
  Sliders,
  FlaskConical,
  FileBarChart2,
  Bot,
  Settings,
  LogOut,
  X,
} from 'lucide-react';
import type { NavTab } from '../types/api';

interface SidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  userEmail: string;
  judgeMode: boolean;
  onLogout: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const NAV_ITEMS: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'intelligence', label: 'Merchant Intelligence', icon: LineChart },
  { id: 'opportunities', label: 'AI Opportunities', icon: Sparkles },
  { id: 'simulator', label: 'Scenario Simulator', icon: Sliders },
  { id: 'experiments', label: 'Experiments', icon: FlaskConical },
  { id: 'impact', label: 'Impact Reports', icon: FileBarChart2 },
  { id: 'copilot', label: 'AI Copilot', icon: Bot },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  userEmail,
  judgeMode,
  onLogout,
  mobileOpen,
  onCloseMobile,
}) => {
  const navContent = (
    <div className="flex flex-col h-full bg-[#0f2942] text-slate-100 w-64">
      <div className="px-5 py-5 border-b border-slate-700/70 flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-block w-2.5 h-2.5 rounded-full bg-teal-400" aria-hidden="true" />
            <span className="text-sm font-bold tracking-wide text-white">PAYTM MIX ENGINE</span>
          </div>
          <p className="text-[11px] text-slate-300 mt-1">by Team bonz.ai • SYNTHETIC</p>
        </div>
        <button
          type="button"
          onClick={onCloseMobile}
          aria-label="Close navigation menu"
          className="lg:hidden p-1.5 rounded-md text-slate-300 hover:text-white hover:bg-slate-800"
        >
          <X className="w-5 h-5" aria-hidden="true" />
        </button>
      </div>

      <nav aria-label="Primary" className="flex-1 px-3 py-4 overflow-y-auto">
        <ul className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => {
                    onSelectTab(item.id);
                    onCloseMobile();
                  }}
                  aria-current={active ? 'page' : undefined}
                  className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors cursor-pointer ${
                    active
                      ? 'bg-teal-600 text-white shadow-xs border-l-4 border-teal-200'
                      : 'text-slate-200 hover:bg-slate-800/80 hover:text-white'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                  <span>{item.label}</span>
                </button>
              </li>
            );
          })}
        </ul>
      </nav>

      <div className="p-4 border-t border-slate-700/70 space-y-3">
        <div className="rounded-lg bg-slate-800/70 px-3 py-2.5 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-white">
              {judgeMode ? 'Judge Demo Mode' : 'Analyst Session'}
            </span>
            <span className="rounded bg-teal-500/20 text-teal-300 px-1.5 py-0.5 text-[10px] font-semibold">
              LOCAL
            </span>
          </div>
          <p className="text-slate-300 truncate mt-1">{userEmail}</p>
        </div>

        <button
          type="button"
          onClick={onLogout}
          className="w-full inline-flex items-center justify-center gap-2 rounded-lg border border-slate-600 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800 cursor-pointer"
        >
          <LogOut className="w-3.5 h-3.5" aria-hidden="true" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block shrink-0">{navContent}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="relative z-10">{navContent}</div>
          <div
            className="flex-1 bg-slate-900/50"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
        </div>
      )}
    </>
  );
};
