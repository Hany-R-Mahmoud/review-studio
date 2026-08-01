import { GitBranch, Menu, RefreshCw, Search, TerminalSquare } from 'lucide-react';
import { useState } from 'react';
import type { Job, Workspace } from '../types';

interface WorkspaceBarProps {
  workspace: Workspace | null;
  activeJobs: Job[];
  onOpenNavigation: () => void;
  onOpenJobDock: () => void;
  onRefresh: () => Promise<void>;
  onSearch: () => void;
}

export function WorkspaceBar({
  workspace,
  activeJobs,
  onOpenNavigation,
  onOpenJobDock,
  onRefresh,
  onSearch,
}: WorkspaceBarProps) {
  const [refreshing, setRefreshing] = useState(false);
  const refresh = async () => {
    setRefreshing(true);
    try {
      await onRefresh();
    } finally {
      setRefreshing(false);
    }
  };

  return (
    <header className="workspace-bar">
      <div className="workspace-bar__identity">
        <button className="icon-button mobile-only" onClick={onOpenNavigation} aria-label="Open navigation">
          <Menu aria-hidden="true" />
        </button>
        <div>
          <strong>{workspace?.repositoryName ?? 'Loading workspace'}</strong>
          {workspace && (
            <span>
              <GitBranch aria-hidden="true" /> {workspace.branch}
              <span className="mono">{workspace.shortRevision}</span>
              {workspace.dirty && <em>Modified</em>}
            </span>
          )}
        </div>
      </div>
      <div className="workspace-bar__actions">
        <button className="button button--quiet search-trigger" onClick={onSearch}>
          <Search aria-hidden="true" /> Search actions <kbd>⌘K</kbd>
        </button>
        <button className="icon-button" onClick={() => void refresh()} disabled={refreshing} aria-label="Refresh workspace">
          <RefreshCw aria-hidden="true" className={refreshing ? 'spin' : undefined} />
        </button>
        <button
          className="button button--primary"
          onClick={onOpenJobDock}
          aria-label="Open jobs"
        >
          <TerminalSquare aria-hidden="true" /> <span>Jobs</span>
          {activeJobs.length > 0 && <span className="job-count">{activeJobs.length}</span>}
        </button>
      </div>
    </header>
  );
}
