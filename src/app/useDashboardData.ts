import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../api/client';
import type { ActionDefinition, Job, Workspace } from '../types';
import { upsertJob } from './jobState';

interface DashboardData {
  workspace: Workspace | null;
  actions: ActionDefinition[];
  jobs: Job[];
  loading: boolean;
  error: string | null;
  refreshWorkspace: () => Promise<void>;
  runAction: (actionId: string, input?: Record<string, unknown>) => Promise<Job | null>;
  cancelJob: (jobId: string) => Promise<void>;
  retryJob: (jobId: string) => Promise<Job | null>;
  hasMoreJobs: boolean;
  loadMoreJobs: () => Promise<void>;
}

function messageFrom(error: unknown): string {
  return error instanceof Error ? error.message : 'Review Studio could not complete the request.';
}

export function useDashboardData(): DashboardData {
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [actions, setActions] = useState<ActionDefinition[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [nextJobsCursor, setNextJobsCursor] = useState<string | undefined>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const subscriptions = useRef(new Map<string, () => void>());

  const trackJob = useCallback((job: Job) => {
    setJobs((current) => upsertJob(current, job));
    subscriptions.current.get(job.id)?.();

    const unsubscribe = api.subscribeJobEvents(job.id, (event) => {
      if (event.progress === 100) {
        void api
          .fetchJob(job.id)
          .then((terminalJob) => setJobs((current) => upsertJob(current, terminalJob)))
          .catch((caught: unknown) => setError(messageFrom(caught)))
          .finally(() => {
            subscriptions.current.get(job.id)?.();
            subscriptions.current.delete(job.id);
          });
      }
    });
    subscriptions.current.set(job.id, unsubscribe);
  }, []);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [nextWorkspace, nextActions, nextJobs] = await Promise.all([
        api.fetchWorkspace(),
        api.fetchActions(),
        api.fetchJobs(),
      ]);
      setWorkspace(nextWorkspace);
      setActions(nextActions);
        setJobs(nextJobs.items);
        setNextJobsCursor(nextJobs.nextCursor);
    } catch (caught: unknown) {
      setError(messageFrom(caught));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
    const activeSubscriptions = subscriptions.current;
    return () => {
      for (const unsubscribe of activeSubscriptions.values()) unsubscribe();
      activeSubscriptions.clear();
    };
  }, [load]);

  const refreshWorkspace = useCallback(async () => {
    setError(null);
    try {
      const result = await api.refreshWorkspace();
      setWorkspace(result.workspace);
      trackJob(await api.fetchJob(result.jobId));
    } catch (caught: unknown) {
      setError(messageFrom(caught));
    }
  }, [trackJob]);

  const loadMoreJobs = useCallback(async () => {
    if (!nextJobsCursor) return;
    try {
      const page = await api.fetchJobs(undefined, nextJobsCursor);
      setJobs((current) => [...current, ...page.items.filter((job) => !current.some((item) => item.id === job.id))]);
      setNextJobsCursor(page.nextCursor);
    } catch (caught: unknown) {
      setError(messageFrom(caught));
    }
  }, [nextJobsCursor]);

  const runAction = useCallback(
    async (actionId: string, input: Record<string, unknown> = {}) => {
      const action = actions.find((candidate) => candidate.id === actionId);
      if (!action?.handlerAvailable) {
        setError(`${action?.title ?? actionId} is not available in this build.`);
        return null;
      }
      setError(null);
      try {
        const job = await api.createJob(actionId, input);
        trackJob(job);
        return job;
      } catch (caught: unknown) {
        setError(messageFrom(caught));
        return null;
      }
    },
    [actions, trackJob],
  );

  const cancelJob = useCallback(async (jobId: string) => {
    try {
      const cancelled = await api.cancelJob(jobId);
      setJobs((current) => upsertJob(current, cancelled));
    }
    catch (caught: unknown) { setError(messageFrom(caught)); }
  }, []);

  const retryJob = useCallback(async (jobId: string) => {
    try { const job = await api.retryJob(jobId); trackJob(job); return job; }
    catch (caught: unknown) { setError(messageFrom(caught)); return null; }
  }, [trackJob]);

  return {
    workspace,
    actions,
    jobs,
    loading,
    error,
    refreshWorkspace,
    runAction,
    cancelJob,
    retryJob,
    hasMoreJobs: Boolean(nextJobsCursor),
    loadMoreJobs,
  };
}
