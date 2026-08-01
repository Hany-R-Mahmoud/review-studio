import React, { useState } from 'react';
import { Workspace, Job, ActionDefinition } from '../types';
import { WorkspaceBar } from './WorkspaceBar';
import { JobDock } from './JobDock';
import {
  Layers,
  GitPullRequest,
  TestTube,
  ShieldCheck,
  FileCode,
  Activity,
  History,
  FileSpreadsheet,
  Settings as SettingsIcon,
  HelpCircle,
  Search,
  Sparkles,
} from 'lucide-react';

interface AppShellProps {
  workspace: Workspace | null;
  activeRoute: string;
  onNavigate: (route: string) => void;
  actions: ActionDefinition[];
  jobs: Job[];
  onRefreshWorkspace: () => void;
  onRunAction: (actionId: string, options?: Record<string, unknown>) => void;
  onSelectJob: (jobId: string) => void;
  onCancelJob: (jobId: string) => void;
  onRetryJob: (jobId: string) => void;
  theme: 'light' | 'dark';
  onToggleTheme: () => void;
  rtlMode: boolean;
  onToggleRtl: () => void;
  children: React.ReactNode;
}

export const AppShell: React.FC<AppShellProps> = ({
  workspace,
  activeRoute,
  onNavigate,
  actions,
  jobs,
  onRefreshWorkspace,
  onRunAction,
  onSelectJob,
  onCancelJob,
  onRetryJob,
  theme,
  onToggleTheme,
  rtlMode,
  onToggleRtl,
  children,
}) => {
  const [isJobDockOpen, setIsJobDockOpen] = useState(false);
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const activeJobs = jobs.filter((j) => j.status === 'running' || j.status === 'queued');

  const filteredActions = searchQuery.trim()
    ? actions.filter(
        (a) =>
          a.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
          a.id.toLowerCase().includes(searchQuery.toLowerCase()) ||
          a.purpose.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : actions.slice(0, 6);

  const navItems = [
    { route: '/overview', label: 'Overview Runway', icon: Layers },
    { header: 'CHANGE INTELLIGENCE', color: 'text-purple-600 dark:text-purple-400' },
    { route: '/packs/pr', label: '1. PR Review & Visuals', icon: GitPullRequest },
    { route: '/packs/complexity', label: '4. Complexity & Refactoring', icon: FileCode },
    { header: 'QUALITY EVIDENCE', color: 'text-blue-600 dark:text-blue-400' },
    { route: '/packs/tests', label: '2. Test Impact & Repair', icon: TestTube },
    { route: '/packs/lint', label: '3. Lint Quality & Gate', icon: ShieldCheck },
    { header: 'MAINTAINABILITY', color: 'text-pink-600 dark:text-pink-400' },
    { route: '/packs/dependencies', label: '5. Dead Code & Deps', icon: Layers },
    { route: '/packs/types-docs', label: '7. Types & Documentation', icon: FileCode },
    { header: 'PROTECTION & OPS', color: 'text-orange-600 dark:text-orange-400' },
    { route: '/packs/security', label: '6. Security & Secret Review', icon: ShieldCheck },
    { route: '/packs/runtime', label: '8. Runtime Intelligence', icon: Activity },
    { header: 'READINESS', color: 'text-emerald-600 dark:text-emerald-400' },
    { route: '/packs/verification', label: '9. Verification & Release', icon: ShieldCheck },
    { header: 'SYSTEM' },
    { route: '/history', label: 'History & Freshness', icon: History },
    { route: '/reports', label: 'Report Artifacts', icon: FileSpreadsheet },
    { route: '/settings', label: 'Settings & Diagnostics', icon: SettingsIcon },
    { route: '/help', label: 'Help & Glossary', icon: HelpCircle },
  ];

  return (
    <div className={`min-h-screen bg-neutral-100 dark:bg-[#0A0C10] text-neutral-900 dark:text-gray-300 flex flex-col ${rtlMode ? 'dir-rtl' : ''}`} dir={rtlMode ? 'rtl' : 'ltr'}>
      <div className="flex-1 flex overflow-hidden">
        {/* Left Navigation Rail */}
        <aside className="w-64 border-r border-neutral-300 dark:border-[#30363D] bg-white dark:bg-[#0D1117] flex flex-col shrink-0 hidden md:flex">
          {/* Brand & Terminal Header */}
          <div className="h-12 px-4 border-b border-neutral-300 dark:border-[#30363D] bg-neutral-100 dark:bg-[#161B22] flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-5 h-5 rounded bg-neutral-900 dark:bg-[#21262D] text-white dark:text-blue-400 font-mono font-bold text-[10px] flex items-center justify-center border border-neutral-700 dark:border-[#30363D]">
                RD
              </div>
              <span className="font-mono font-bold text-sm tracking-tight text-neutral-900 dark:text-white">
                RepoDeck
              </span>
            </div>
            <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-neutral-200 dark:bg-[#21262D] font-bold text-neutral-700 dark:text-gray-300 border border-neutral-300 dark:border-[#30363D]">
              v1.0
            </span>
          </div>

          {/* Navigation list */}
          <nav className="flex-1 overflow-y-auto p-2.5 space-y-1 font-mono">
            {navItems.map((item, index) => {
              if (item.header) {
                return (
                  <div
                    key={index}
                    className={`pt-3 pb-1 px-2 text-[10px] font-bold uppercase tracking-widest ${item.color || 'text-neutral-500 dark:text-gray-500'}`}
                  >
                    {item.header}
                  </div>
                );
              }

              const Icon = item.icon!;
              const isActive = activeRoute === item.route;

              return (
                <button
                  key={item.route}
                  onClick={() => onNavigate(item.route!)}
                  className={`w-full flex items-center gap-2.5 px-2.5 py-1.5 rounded text-xs transition-colors ${
                    isActive
                      ? 'bg-neutral-900 text-white dark:bg-[#21262D] dark:text-white font-bold border-l-2 border-blue-500 shadow-xs'
                      : 'text-neutral-700 dark:text-gray-300 hover:bg-neutral-100 dark:hover:bg-[#161B22]'
                  }`}
                >
                  <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-blue-400' : 'text-neutral-500 dark:text-gray-400'}`} />
                  <span className="truncate">{item.label}</span>
                </button>
              );
            })}
          </nav>

          {/* System status / CPU / Memory Offset sidebar footer */}
          <div className="p-3 border-t border-neutral-300 dark:border-[#30363D] text-[10px] font-mono text-neutral-600 dark:text-gray-400 space-y-2 bg-neutral-50 dark:bg-[#0D1117]">
            <div className="flex items-center justify-between font-bold text-neutral-800 dark:text-gray-300">
              <span>SYSTEM NODE</span>
              <span className="text-emerald-600 dark:text-emerald-400">ACTIVE</span>
            </div>
            <div className="space-y-1">
              <div className="flex justify-between text-[9px]">
                <span>CPU USAGE</span>
                <span>14.2%</span>
              </div>
              <div className="w-full bg-neutral-200 dark:bg-gray-800 h-1 rounded-full overflow-hidden">
                <div className="bg-blue-600 dark:bg-blue-500 h-full w-[14%]" />
              </div>
            </div>
            <div className="space-y-1">
              <div className="flex justify-between text-[9px]">
                <span>MEMORY OFFSET</span>
                <span>0x4F2</span>
              </div>
              <div className="w-full bg-neutral-200 dark:bg-gray-800 h-1 rounded-full overflow-hidden">
                <div className="bg-purple-600 dark:bg-purple-500 h-full w-[38%]" />
              </div>
            </div>
          </div>
        </aside>

        {/* Main Content Area */}
        <div className="flex-1 flex flex-col min-w-0 bg-neutral-50 dark:bg-[#0A0C10]">
          <WorkspaceBar
            workspace={workspace}
            onRefresh={onRefreshWorkspace}
            activeJobs={activeJobs}
            onOpenJobDock={() => setIsJobDockOpen(true)}
            theme={theme}
            onToggleTheme={onToggleTheme}
            rtlMode={rtlMode}
            onToggleRtl={onToggleRtl}
            onSearchClick={() => setIsSearchOpen(true)}
          />

          <main className="flex-1 overflow-y-auto p-3 sm:p-5 lg:p-6 max-w-[1700px] w-full mx-auto">
            {children}
          </main>
        </div>
      </div>

      {/* High Density Terminal Bottom Footer */}
      <footer className="h-6 bg-neutral-200 dark:bg-[#0D1117] border-t border-neutral-300 dark:border-[#30363D] flex items-center justify-between px-3 font-mono text-[9px] tracking-wider text-neutral-600 dark:text-gray-400 shrink-0 select-none">
        <div className="flex items-center gap-3">
          <span className="text-emerald-600 dark:text-emerald-400 font-bold">● LOCAL-DEV</span>
          <span className="hidden sm:inline">SESSION: RD-7112</span>
          <span className="hidden md:inline text-neutral-400 dark:text-gray-600">|</span>
          <span className="hidden md:inline">NODE_ENV: DEVELOPMENT</span>
        </div>
        <div className="flex items-center gap-3">
          <span className="hidden sm:inline text-purple-600 dark:text-purple-400">SSH DISPATCH ACTIVE</span>
          <span>UTF-8</span>
          <span>LN 452, COL 12</span>
        </div>
      </footer>

      {/* Job Dock Drawer */}
      <JobDock
        isOpen={isJobDockOpen}
        onClose={() => setIsJobDockOpen(false)}
        jobs={jobs}
        onSelectJob={(id) => {
          setIsJobDockOpen(false);
          onSelectJob(id);
        }}
        onCancelJob={onCancelJob}
        onRetryJob={onRetryJob}
      />

      {/* Quick Action Search Dialog */}
      {isSearchOpen && (
        <div className="fixed inset-0 bg-neutral-950/50 backdrop-blur-xs z-50 flex items-start justify-center pt-20 p-4">
          <div className="bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 w-full max-w-lg rounded-xl shadow-2xl overflow-hidden">
            <div className="p-3 border-b border-neutral-200 dark:border-neutral-800 flex items-center gap-2">
              <Search className="w-4 h-4 text-neutral-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search review actions by title, ID, or purpose..."
                className="w-full bg-transparent text-sm text-neutral-900 dark:text-neutral-100 placeholder-neutral-400 focus:outline-none"
                autoFocus
              />
              <button
                onClick={() => setIsSearchOpen(false)}
                className="text-xs font-mono bg-neutral-100 dark:bg-neutral-800 px-2 py-1 rounded text-neutral-500"
              >
                ESC
              </button>
            </div>

            <div className="max-h-80 overflow-y-auto p-2 divide-y divide-neutral-100 dark:divide-neutral-800">
              {filteredActions.map((action) => (
                <div
                  key={action.id}
                  onClick={() => {
                    setIsSearchOpen(false);
                    onRunAction(action.id);
                  }}
                  className="p-3 hover:bg-neutral-50 dark:hover:bg-neutral-800/60 rounded-lg cursor-pointer transition-colors flex items-center justify-between"
                >
                  <div>
                    <div className="font-semibold text-xs text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
                      <span>{action.title}</span>
                      <span className="font-mono text-[10px] text-purple-600 dark:text-purple-400">
                        {action.id}
                      </span>
                    </div>
                    <div className="text-[11px] text-neutral-500 line-clamp-1">{action.purpose}</div>
                  </div>
                  <button className="px-2.5 py-1 text-xs font-medium bg-neutral-900 text-white dark:bg-white dark:text-neutral-900 rounded">
                    Run
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
