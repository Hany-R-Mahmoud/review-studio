import { AlertCircle } from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import type { ActionDefinition, Job, Workspace } from '../types';
import { JobDock } from './JobDock';
import { NavigationRail } from './NavigationRail';
import { QuickActionDialog } from './QuickActionDialog';
import { WorkspaceBar, type Theme } from './WorkspaceBar';

const THEME_STORAGE_KEY = 'review-studio.theme';

function initialTheme(): Theme {
  try {
    return window.localStorage.getItem(THEME_STORAGE_KEY) === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

interface AppShellProps {
  workspace: Workspace | null;
  activeRoute: string;
  actions: ActionDefinition[];
  jobs: Job[];
  error: string | null;
  onNavigate: (route: string) => void;
  onRefreshWorkspace: () => Promise<void>;
  onNavigateToAction: (actionId: string) => void;
  onSelectJob: (jobId: string) => void;
  children: ReactNode;
}

export function AppShell({
  workspace,
  activeRoute,
  actions,
  jobs,
  error,
  onNavigate,
  onRefreshWorkspace,
  onNavigateToAction,
  onSelectJob,
  children,
}: AppShellProps) {
  const [jobsOpen, setJobsOpen] = useState(false);
  const [navigationOpen, setNavigationOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [theme, setTheme] = useState<Theme>(initialTheme);
  const activeJobs = jobs.filter((job) => job.status === 'running' || job.status === 'queued');

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // A blocked storage context should not prevent theme switching for this session.
    }
  }, [theme]);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setSearchOpen(true);
      }
      if (event.key === 'Escape') {
        setSearchOpen(false);
        setNavigationOpen(false);
        setJobsOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to content</a>
      {navigationOpen && <button className="mobile-nav-backdrop" aria-label="Close navigation" onClick={() => setNavigationOpen(false)} />}
      <NavigationRail
        activeRoute={activeRoute}
        mobileOpen={navigationOpen}
        onNavigate={onNavigate}
        onClose={() => setNavigationOpen(false)}
      />
      <div className="app-shell__workarea">
        <WorkspaceBar
          workspace={workspace}
          activeJobs={activeJobs}
          onOpenNavigation={() => setNavigationOpen(true)}
          onOpenJobDock={() => setJobsOpen(true)}
          onRefresh={onRefreshWorkspace}
          onSearch={() => setSearchOpen(true)}
          theme={theme}
          onToggleTheme={() => setTheme((current) => current === 'dark' ? 'light' : 'dark')}
        />
        <main id="main-content" tabIndex={-1}>
          {error && (
            <div className="error-banner" role="alert">
              <AlertCircle aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}
          {children}
        </main>
      </div>
      <JobDock isOpen={jobsOpen} jobs={jobs} onClose={() => setJobsOpen(false)} onSelectJob={onSelectJob} />
      <QuickActionDialog actions={actions} open={searchOpen} onClose={() => setSearchOpen(false)} onNavigateToAction={onNavigateToAction} />
    </div>
  );
}
