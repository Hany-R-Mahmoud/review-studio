import React from 'react';
import { Workspace, Job } from '../types';
import { GitBranch, RefreshCw, Terminal, Sparkles, Moon, Sun, Languages } from 'lucide-react';

interface WorkspaceBarProps {
  workspace: Workspace | null;
  onRefresh: () => void;
  activeJobs: Job[];
  onOpenJobDock: () => void;
  theme: 'light' | 'dark';
  onToggleTheme: () => void;
  rtlMode: boolean;
  onToggleRtl: () => void;
  onSearchClick: () => void;
}

export const WorkspaceBar: React.FC<WorkspaceBarProps> = ({
  workspace,
  onRefresh,
  activeJobs,
  onOpenJobDock,
  theme,
  onToggleTheme,
  rtlMode,
  onToggleRtl,
  onSearchClick,
}) => {
  return (
    <header className="h-12 border-b border-neutral-300 dark:border-[#30363D] bg-white dark:bg-[#161B22] px-4 flex items-center justify-between sticky top-0 z-30 font-sans">
      <div className="flex items-center gap-3">
        {/* Red status dot / Brand */}
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-red-500 animate-pulse" title="System Engine Active" />
          <h1 className="font-mono text-xs font-bold text-neutral-900 dark:text-neutral-100 truncate max-w-[200px]">
            {workspace?.repositoryName || 'RepoDeck Workspace'}
          </h1>
          <span className="font-mono text-[10px] text-neutral-500 dark:text-gray-400 border-l border-neutral-300 dark:border-[#30363D] pl-2">
            v1.0-stable
          </span>
        </div>

        {/* Node Active Status Badge */}
        <div className="hidden sm:flex items-center gap-1.5 px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 text-[10px] font-mono border border-emerald-500/30 font-semibold">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
          ACTIVE NODE
        </div>

        {workspace && (
          <div className="hidden lg:flex items-center gap-2.5 text-xs border-l border-neutral-300 dark:border-[#30363D] pl-3 text-neutral-600 dark:text-neutral-400 font-mono text-[11px]">
            <div className="flex items-center gap-1">
              <GitBranch className="w-3.5 h-3.5 text-purple-600 dark:text-purple-400" />
              <span>{workspace.branch}</span>
            </div>
            <span className="text-neutral-400 dark:text-neutral-600">•</span>
            <span className="font-semibold text-neutral-800 dark:text-neutral-200">{workspace.shortRevision}</span>
            {workspace.dirty && (
              <span className="px-1.5 py-0.2 rounded text-[9px] bg-amber-500/20 text-amber-700 dark:text-amber-300 font-bold border border-amber-500/30">
                DIRTY
              </span>
            )}
          </div>
        )}
      </div>

      <div className="flex items-center gap-2">
        {/* Global Search trigger */}
        <button
          onClick={onSearchClick}
          className="hidden md:flex items-center gap-2 px-2.5 py-1 rounded bg-neutral-200 dark:bg-[#0D1117] text-neutral-600 dark:text-neutral-400 text-xs hover:text-neutral-900 dark:hover:text-neutral-100 transition-colors border border-neutral-300 dark:border-[#30363D] font-mono text-[11px]"
        >
          <kbd className="text-[10px] bg-white dark:bg-[#21262D] px-1 rounded border border-neutral-300 dark:border-[#30363D]">⌘K</kbd>
          <span>Search actions...</span>
        </button>

        {/* Refresh workspace status */}
        <button
          onClick={onRefresh}
          title="Refresh Git status and workspace inspection"
          className="p-1.5 rounded hover:bg-neutral-200 dark:hover:bg-[#21262D] text-neutral-600 dark:text-neutral-400 transition-colors border border-transparent hover:border-neutral-300 dark:hover:border-[#30363D]"
        >
          <RefreshCw className="w-3.5 h-3.5" />
        </button>

        {/* RTL Arabic Preview Toggle */}
        <button
          onClick={onToggleRtl}
          title={rtlMode ? 'Switch to LTR' : 'Switch to RTL Arabic Summary Mode'}
          className={`px-2 py-1 rounded text-[11px] font-mono font-medium transition-colors flex items-center gap-1 border ${
            rtlMode
              ? 'bg-purple-900/30 text-purple-300 border-purple-700'
              : 'hover:bg-neutral-200 dark:hover:bg-[#21262D] text-neutral-600 dark:text-neutral-400 border-neutral-300 dark:border-[#30363D]'
          }`}
        >
          <Languages className="w-3.5 h-3.5" />
          <span className="hidden xl:inline">{rtlMode ? 'RTL' : 'RTL'}</span>
        </button>

        {/* Theme toggle */}
        <button
          onClick={onToggleTheme}
          title="Toggle Light/Dark Theme"
          className="p-1.5 rounded hover:bg-neutral-200 dark:hover:bg-[#21262D] text-neutral-600 dark:text-neutral-400 transition-colors border border-neutral-300 dark:border-[#30363D]"
        >
          {theme === 'light' ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
        </button>

        {/* Job Dock Trigger */}
        <button
          onClick={onOpenJobDock}
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded font-mono font-semibold text-xs transition-all border ${
            activeJobs.length > 0
              ? 'bg-blue-600 text-white border-blue-500 shadow-xs animate-pulse'
              : 'bg-neutral-900 text-white dark:bg-[#21262D] dark:text-neutral-100 dark:border-[#30363D] hover:bg-neutral-800 dark:hover:bg-[#30363D]'
          }`}
        >
          <Terminal className="w-3.5 h-3.5" />
          <span>Jobs</span>
          {activeJobs.length > 0 && (
            <span className="bg-white text-blue-600 font-bold rounded-full w-4 h-4 flex items-center justify-center text-[10px]">
              {activeJobs.length}
            </span>
          )}
        </button>

        {/* Demo Mode indicator */}
        <div className="hidden sm:flex items-center gap-1 px-2 py-1 rounded bg-purple-500/10 text-purple-600 dark:text-purple-300 text-[11px] font-mono border border-purple-500/30 font-medium">
          <Sparkles className="w-3 h-3 text-purple-500" />
          <span>Demo</span>
        </div>
      </div>
    </header>
  );
};
