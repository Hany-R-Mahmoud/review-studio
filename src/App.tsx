import { useEffect, useState } from 'react';
import { PACKS, actionsForPack } from './app/packCatalog';
import { jobParentRoute } from './app/jobNavigation';
import { normalizeRoute, routeMetadata } from './app/routeMetadata';
import { useDashboardData } from './app/useDashboardData';
import { HelpView } from './features/HelpView';
import { HistoryView } from './features/HistoryView';
import { JobDetail } from './features/JobDetail';
import { Overview } from './features/Overview';
import { PackView } from './features/PackView';
import { PRReviewWorkspace } from './features/PRReviewWorkspace';
import { SettingsView } from './features/SettingsView';
import { AppShell } from './shell/AppShell';

function currentRoute(): string {
  return normalizeRoute(window.location.pathname);
}

function currentActionId(): string | null {
  return new URLSearchParams(window.location.search).get('action');
}

export default function App() {
  const [activeRoute, setActiveRoute] = useState(currentRoute);
  const [jobOriginRoute, setJobOriginRoute] = useState('/overview');
  const { workspace, actions, jobs, loading, error, refreshWorkspace, runAction, cancelJob, retryJob, hasMoreJobs, loadMoreJobs } =
    useDashboardData();

  useEffect(() => {
    const updateRoute = () => setActiveRoute(currentRoute());
    window.addEventListener('popstate', updateRoute);
    return () => window.removeEventListener('popstate', updateRoute);
  }, []);

  useEffect(() => {
    const metadata = routeMetadata(activeRoute);
    document.title = `${metadata.title} — Review Studio`;
    document.querySelector<HTMLMetaElement>('meta[name="description"]')?.setAttribute(
      'content',
      metadata.description,
    );
  }, [activeRoute]);

  const navigate = (route: string) => {
    window.history.pushState({}, '', route);
    setActiveRoute(normalizeRoute(new URL(route, window.location.origin).pathname));
  };

  const navigateToAction = (actionId: string) => {
    const action = actions.find((candidate) => candidate.id === actionId);
    const pack = action ? PACKS.find((candidate) => candidate.modules.includes(action.moduleId)) : undefined;
    if (pack) navigate(`${pack.route}?action=${encodeURIComponent(actionId)}`);
  };

  const runAndOpen = (actionId: string, input: Record<string, unknown> = {}) => {
    void runAction(actionId, input).then((job) => {
      if (job) {
        setJobOriginRoute(jobParentRoute(activeRoute));
        navigate(`/jobs/${job.id}`);
      }
    });
  };

  const selectJob = (jobId: string) => {
    setJobOriginRoute(jobParentRoute(activeRoute));
    navigate(`/jobs/${jobId}`);
  };

  const renderRoute = () => {
    if (loading && !workspace) {
      return <div className="loading-state" role="status">Loading local workspace…</div>;
    }

    if (activeRoute.startsWith('/jobs/')) {
      const jobId = activeRoute.slice('/jobs/'.length);
      return (
        <JobDetail
          job={jobs.find((job) => job.id === jobId) ?? null}
          backLabel={routeMetadata(jobOriginRoute).title}
          onBack={() => navigate(jobOriginRoute)}
          onCancel={() => void cancelJob(jobId)}
          onRetry={() => void retryJob(jobId).then((next) => next && navigate(`/jobs/${next.id}`))}
        />
      );
    }

    const pack = PACKS.find((candidate) => candidate.route === activeRoute);
    if (pack) {
      if (pack.route === '/packs/pr') {
        return (
          <PRReviewWorkspace
            workspace={workspace}
            actions={actionsForPack(actions, pack)}
            initialActionId={currentActionId()}
            jobs={jobs}
            onRunAction={runAndOpen}
            onSelectJob={selectJob}
          />
        );
      }
      return (
        <PackView
          packName={pack.name}
          laneNumber={pack.laneNumber}
          laneName={pack.laneName}
          question={pack.question}
          actions={actionsForPack(actions, pack)}
          initialActionId={currentActionId()}
          defaultBaseBranch={workspace?.defaultBaseBranch}
          jobs={jobs}
          onRunAction={runAndOpen}
          onSelectJob={selectJob}
        />
      );
    }

    if (activeRoute === '/history') {
      return <HistoryView jobs={jobs} onSelectJob={selectJob} hasMore={hasMoreJobs} onLoadMore={() => void loadMoreJobs()} />;
    }

    if (activeRoute === '/help') {
      return <HelpView actions={actions} />;
    }

    if (activeRoute === '/settings') return <SettingsView />;

    if (activeRoute === '/overview') {
      return (
        <Overview
          workspace={workspace}
          actions={actions}
          jobs={jobs}
          onNavigate={navigate}
          onRunAction={runAndOpen}
          onSelectJob={selectJob}
        />
      );
    }

    return (
      <section className="empty-state empty-state--panel">
        <h1>Page not found</h1>
        <p>The requested dashboard route does not exist.</p>
        <button className="button button--primary" onClick={() => navigate('/overview')}>
          Back to overview
        </button>
      </section>
    );
  };

  return (
    <AppShell
      workspace={workspace}
      activeRoute={activeRoute}
      actions={actions}
      jobs={jobs}
      error={error}
      onNavigate={navigate}
      onRefreshWorkspace={refreshWorkspace}
      onNavigateToAction={navigateToAction}
      onSelectJob={selectJob}
    >
      {renderRoute()}
    </AppShell>
  );
}
