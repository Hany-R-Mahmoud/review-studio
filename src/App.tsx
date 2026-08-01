import React, { useState, useEffect } from 'react';
import { Workspace, ActionDefinition, Job, Finding, ReviewSession } from './types';
import { api } from './api/client';
import { AppShell } from './shell/AppShell';
import { Overview } from './features/Overview';
import { PackView } from './features/PackView';
import { PRWorkspace } from './features/PRWorkspace';
import { JobDetail } from './features/JobDetail';
import { HistoryView } from './features/HistoryView';
import { ReportsView } from './features/ReportsView';
import { SettingsView } from './features/SettingsView';
import { HelpView } from './features/HelpView';
import { DEMO_FINDINGS, DEMO_DIFF_FILES } from './fixtures/demoData';

export default function App() {
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [actions, setActions] = useState<ActionDefinition[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [activeRoute, setActiveRoute] = useState<string>('/overview');
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [reviewSession, setReviewSession] = useState<ReviewSession | null>(null);
  const [theme, setTheme] = useState<'light' | 'dark'>('dark');
  const [rtlMode, setRtlMode] = useState<boolean>(false);
  const [settings, setSettings] = useState<any>({
    storagePath: '/Users/developer/.repodeck/storage',
    retentionDays: 30,
    maxJobsToKeep: 500,
    concurrencyLimit: 2,
    theme: 'dark',
    githubAdapterConfigured: false,
    aiProvider: 'none',
    telemetryEnabled: false,
  });

  const loadAllData = async () => {
    try {
      const [wsData, actionsData, jobsData, sessionRes, settingsData] = await Promise.all([
        api.fetchWorkspace(),
        api.fetchActions(),
        api.fetchJobs(),
        api.fetchReviewSession('session-pr184'),
        api.fetchSettings(),
      ]);

      setWorkspace(wsData);
      setActions(actionsData);
      setJobs(jobsData);
      setReviewSession(sessionRes.session);
      setSettings(settingsData);
    } catch (err) {
      console.error('Failed loading initial data:', err);
    }
  };

  useEffect(() => {
    document.documentElement.classList.add('dark');
    loadAllData();
  }, []);

  const handleToggleTheme = () => {
    const nextTheme = theme === 'light' ? 'dark' : 'light';
    setTheme(nextTheme);
    if (nextTheme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  };

  const handleRunAction = async (actionId: string, options: Record<string, unknown> = {}) => {
    try {
      const newJob = await api.createJob(actionId, options, true);
      setJobs((prev) => [newJob, ...prev]);
      setSelectedJobId(newJob.id);
      setActiveRoute(`/jobs/${newJob.id}`);
    } catch (err) {
      console.error('Failed creating job:', err);
    }
  };

  const handleCancelJob = async (id: string) => {
    try {
      await api.cancelJob(id);
      setJobs((prev) => prev.map((j) => (j.id === id ? { ...j, status: 'cancelled' } : j)));
    } catch (err) {
      console.error('Failed cancelling job:', err);
    }
  };

  const handleRetryJob = async (id: string) => {
    try {
      const newJob = await api.retryJob(id);
      setJobs((prev) => [newJob, ...prev]);
      setSelectedJobId(newJob.id);
      setActiveRoute(`/jobs/${newJob.id}`);
    } catch (err) {
      console.error('Failed retrying job:', err);
    }
  };

  const handleRefreshWorkspace = async () => {
    try {
      const res = await api.refreshWorkspace();
      setWorkspace(res.workspace);
      const jobsList = await api.fetchJobs();
      setJobs(jobsList);
    } catch (err) {
      console.error('Failed refreshing workspace:', err);
    }
  };

  const handleResetData = async () => {
    try {
      await api.resetData();
      await loadAllData();
      setActiveRoute('/overview');
    } catch (err) {
      console.error('Failed resetting data:', err);
    }
  };

  const renderCurrentRoute = () => {
    if (activeRoute.startsWith('/jobs/')) {
      const targetId = selectedJobId || activeRoute.replace('/jobs/', '');
      const currentJob = jobs.find((j) => j.id === targetId) || jobs[0] || null;
      return (
        <JobDetail
          job={currentJob}
          onRetryJob={handleRetryJob}
          onCancelJob={handleCancelJob}
        />
      );
    }

    switch (activeRoute) {
      case '/overview':
        return (
          <Overview
            workspace={workspace}
            actions={actions}
            jobs={jobs}
            onNavigate={(r) => setActiveRoute(r)}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/packs/pr':
        return (
          <PRWorkspace
            session={reviewSession}
            findings={DEMO_FINDINGS}
            visualizations={[]}
            diffFiles={DEMO_DIFF_FILES}
            onRunAction={handleRunAction}
            onUpdateSession={async (changes) => {
              if (!reviewSession) return;
              const updated = await api.updateReviewSession(reviewSession.id, changes);
              setReviewSession(updated);
            }}
            onAddComment={async (comment) => {
              if (!reviewSession) return;
              const draft = await api.addCommentDraft(reviewSession.id, comment);
              setReviewSession({
                ...reviewSession,
                comments: [...reviewSession.comments, draft],
              });
            }}
            onUpdateComment={async (id, changes) => {
              const updated = await api.updateCommentDraft(id, changes);
              if (reviewSession) {
                setReviewSession({
                  ...reviewSession,
                  comments: reviewSession.comments.map((c) => (c.id === id ? updated : c)),
                });
              }
            }}
            onDeleteComment={async (id) => {
              await api.deleteCommentDraft(id);
              if (reviewSession) {
                setReviewSession({
                  ...reviewSession,
                  comments: reviewSession.comments.filter((c) => c.id !== id),
                });
              }
            }}
          />
        );

      case '/packs/complexity':
        return (
          <PackView
            packName="Complexity & Refactoring"
            laneNumber={1}
            laneName="Change Intelligence"
            laneKey="change_intelligence"
            question="Which functions exhibit high cognitive complexity and require safe refactoring?"
            actions={actions.filter((a) => a.moduleId === 'complexity')}
            jobs={jobs}
            findings={DEMO_FINDINGS.filter((f) => f.category === 'Complexity')}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/packs/tests':
        return (
          <PackView
            packName="Test Impact & Repair"
            laneNumber={2}
            laneName="Quality Evidence"
            laneKey="quality_evidence"
            question="Which tests are affected by current changes and where are coverage gaps?"
            actions={actions.filter((a) => a.moduleId === 'test')}
            jobs={jobs}
            findings={DEMO_FINDINGS.filter((f) => f.category === 'Test Impact')}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/packs/lint':
        return (
          <PackView
            packName="Lint Quality & Gate"
            laneNumber={2}
            laneName="Quality Evidence"
            laneKey="quality_evidence"
            question="Does the current diff satisfy configured lint thresholds and quality gates?"
            actions={actions.filter((a) => a.moduleId === 'lint')}
            jobs={jobs}
            findings={DEMO_FINDINGS.filter((f) => f.category === 'Lint & Types')}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/packs/dependencies':
        return (
          <PackView
            packName="Dead Code & Dependencies"
            laneNumber={3}
            laneName="Maintainability"
            laneKey="maintainability"
            question="Are there unused exports, unreferenced functions, or vulnerable packages?"
            actions={actions.filter((a) => a.moduleId === 'deadcode' || a.moduleId === 'dependency')}
            jobs={jobs}
            findings={DEMO_FINDINGS.filter((f) => f.category === 'Dependencies')}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/packs/types-docs':
        return (
          <PackView
            packName="Types & Documentation"
            laneNumber={3}
            laneName="Maintainability"
            laneKey="maintainability"
            question="Where is type strictness escaping or JSDoc documentation missing?"
            actions={actions.filter((a) => a.moduleId === 'type' || a.moduleId === 'docs')}
            jobs={jobs}
            findings={DEMO_FINDINGS.filter((f) => f.category === 'Lint & Types')}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/packs/security':
        return (
          <PackView
            packName="Security & Secret Review"
            laneNumber={4}
            laneName="Protection & Operations"
            laneKey="protection_ops"
            question="Are there hardcoded API keys, secrets, or OWASP injection risks?"
            actions={actions.filter((a) => a.moduleId === 'security')}
            jobs={jobs}
            findings={DEMO_FINDINGS.filter((f) => f.category === 'Security')}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/packs/runtime':
        return (
          <PackView
            packName="Runtime Failure Intelligence"
            laneNumber={4}
            laneName="Protection & Operations"
            laneKey="protection_ops"
            question="Can we cluster container stack traces and link error spikes to recent commits?"
            actions={actions.filter((a) => a.moduleId === 'runtime')}
            jobs={jobs}
            findings={DEMO_FINDINGS}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/packs/verification':
        return (
          <PackView
            packName="Verification & Release Readiness"
            laneNumber={5}
            laneName="Readiness"
            laneKey="readiness"
            question="Is the repository verifiably ready for production release deployment?"
            actions={actions.filter((a) => a.moduleId === 'verification' || a.moduleId === 'release' || a.moduleId === 'workspace')}
            jobs={jobs}
            findings={DEMO_FINDINGS}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );

      case '/history':
        return (
          <HistoryView
            jobs={jobs}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
            onRetryJob={handleRetryJob}
            onResetData={handleResetData}
          />
        );

      case '/reports':
        return <ReportsView />;

      case '/settings':
        return (
          <SettingsView
            settings={settings}
            onUpdateSettings={async (changes) => {
              const updated = await api.updateSettings(changes);
              setSettings(updated);
            }}
            onResetData={handleResetData}
          />
        );

      case '/help':
        return <HelpView actions={actions} />;

      default:
        return (
          <Overview
            workspace={workspace}
            actions={actions}
            jobs={jobs}
            onNavigate={(r) => setActiveRoute(r)}
            onRunAction={handleRunAction}
            onSelectJob={(id) => {
              setSelectedJobId(id);
              setActiveRoute(`/jobs/${id}`);
            }}
          />
        );
    }
  };

  return (
    <AppShell
      workspace={workspace}
      activeRoute={activeRoute}
      onNavigate={(route) => setActiveRoute(route)}
      actions={actions}
      jobs={jobs}
      onRefreshWorkspace={handleRefreshWorkspace}
      onRunAction={handleRunAction}
      onSelectJob={(id) => {
        setSelectedJobId(id);
        setActiveRoute(`/jobs/${id}`);
      }}
      onCancelJob={handleCancelJob}
      onRetryJob={handleRetryJob}
      theme={theme}
      onToggleTheme={handleToggleTheme}
      rtlMode={rtlMode}
      onToggleRtl={() => setRtlMode(!rtlMode)}
    >
      {renderCurrentRoute()}
    </AppShell>
  );
}
