import type { z } from 'zod';
import type {
  ActionDefinition,
  ActionPreview,
  Job,
  JobPage,
  JobEvent,
  PersistedFinding,
  PersistedReview,
  ReviewDraft,
  ReviewComparison,
  ReviewExportVariant,
  ProviderConfig,
  AIContextPreview,
  AIUsagePage,
  AIUsageRecord,
  Settings,
  Workspace,
} from '../types';
import {
  actionSchema,
  actionPreviewSchema,
  aiContextPreviewSchema,
  aiUsagePageSchema,
  artifactSchema,
  errorSchema,
  jobEventSchema,
  jobSchema,
  jobPageSchema,
  refreshSchema,
  providerSchema,
  reviewFindingSchema,
  reviewDraftSchema,
  reviewComparisonSchema,
  reviewSessionSchema,
  settingsSchema,
  workspaceSchema,
} from './schemas';

type RefreshResult = z.infer<typeof refreshSchema>;

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return undefined;
  }
}

async function parseResponse<T>(response: Response, schema: z.ZodType<T>): Promise<T> {
  const payload = await readJson(response);
  if (!response.ok) {
    const parsedError = errorSchema.safeParse(payload);
    const message = parsedError.success
      ? parsedError.data.error?.message ?? parsedError.data.detail
      : undefined;
    throw new Error(message ?? `Request failed with status ${response.status}`);
  }

  const parsed = schema.safeParse(payload);
  if (!parsed.success) {
    throw new Error(`Review Studio returned an invalid response for ${response.url}`);
  }
  return parsed.data;
}

export const api = {
  async fetchWorkspace(): Promise<Workspace> {
    return parseResponse(await fetch('/api/workspaces/current'), workspaceSchema);
  },

  async refreshWorkspace(): Promise<RefreshResult> {
    return parseResponse(
      await fetch('/api/workspaces/refresh', { method: 'POST' }),
      refreshSchema,
    );
  },

  async fetchActions(): Promise<ActionDefinition[]> {
    return parseResponse(await fetch('/api/actions'), actionSchema.array());
  },

  async previewAction(actionId: string, input: Record<string, unknown> = {}): Promise<ActionPreview> {
    return parseResponse(await fetch(`/api/actions/${encodeURIComponent(actionId)}/preview`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ actionId, input }),
    }), actionPreviewSchema);
  },

  async createJob(
    actionId: string,
    input: Record<string, unknown> = {},
  ): Promise<Job> {
    const response = await fetch('/api/jobs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ actionId, input }),
    });
    return parseResponse(response, jobSchema);
  },

  async fetchJobs(query?: string, cursor?: string): Promise<JobPage> {
    const params = new URLSearchParams();
    if (query?.trim()) params.set('query', query.trim());
    if (cursor) params.set('cursor', cursor);
    return parseResponse(await fetch(`/api/jobs${params.size ? `?${params}` : ''}`), jobPageSchema);
  },

  async fetchJob(id: string): Promise<Job> {
    return parseResponse(await fetch(`/api/jobs/${encodeURIComponent(id)}`), jobSchema);
  },

  async cancelJob(id: string): Promise<Job> {
    return parseResponse(await fetch(`/api/jobs/${encodeURIComponent(id)}/cancel`, { method: 'POST' }), jobSchema);
  },

  async retryJob(id: string): Promise<Job> {
    return parseResponse(await fetch(`/api/jobs/${encodeURIComponent(id)}/retry`, { method: 'POST' }), jobSchema);
  },

  async fetchSettings(): Promise<Settings> {
    return parseResponse(await fetch('/api/settings'), settingsSchema);
  },

  async patchSettings(input: Partial<Pick<Settings, 'concurrencyLimit' | 'defaultProviderId' | 'aiDailyCallLimit' | 'aiFallbackEnabled'>>): Promise<Settings> {
    return parseResponse(await fetch('/api/settings', {
      method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(input),
    }), settingsSchema);
  },

  async saveProvider(id: string, input: { kind: ProviderConfig['kind']; endpoint: string; model: string; apiKey?: string; authMode: ProviderConfig['authMode']; isDefault: boolean }): Promise<ProviderConfig> {
    return parseResponse(await fetch(`/api/providers/${encodeURIComponent(id)}`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(input),
    }), providerSchema);
  },

  async validateProvider(id: string): Promise<ProviderConfig> {
    return parseResponse(await fetch(`/api/providers/${encodeURIComponent(id)}/validate`, { method: 'POST' }), providerSchema);
  },

  async deleteProviderCredential(id: string): Promise<void> {
    const response = await fetch(`/api/providers/${encodeURIComponent(id)}/credential`, { method: 'DELETE' });
    if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
  },

  async previewAIContext(actionId: string, input: Record<string, unknown> = {}): Promise<AIContextPreview> {
    return parseResponse(await fetch('/api/ai/context-preview', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ actionId, input }),
    }), aiContextPreviewSchema);
  },

  async fetchAIUsage(cursor?: string, limit = 20): Promise<AIUsagePage> {
    const params = new URLSearchParams({ limit: String(limit) });
    if (cursor) params.set('cursor', cursor);
    return parseResponse(await fetch(`/api/ai/usage?${params}`), aiUsagePageSchema);
  },

  async fetchReview(id: string): Promise<PersistedReview> {
    return parseResponse(await fetch(`/api/reviews/${encodeURIComponent(id)}`), reviewSessionSchema);
  },

  async fetchLatestReview(actionId = 'pr.analyze_local'): Promise<PersistedReview> {
    return parseResponse(
      await fetch(`/api/reviews/latest?action_id=${encodeURIComponent(actionId)}`),
      reviewSessionSchema,
    );
  },

  async fetchReviews(actionId?: string): Promise<PersistedReview[]> {
    const query = actionId ? `?action_id=${encodeURIComponent(actionId)}` : '';
    return parseResponse(await fetch(`/api/reviews${query}`), reviewSessionSchema.array());
  },

  async saveReviewDraft(
    reviewId: string,
    draft: Omit<ReviewDraft, 'reviewId' | 'version' | 'updatedAt'> & { version: number },
  ): Promise<ReviewDraft> {
    return parseResponse(await fetch(`/api/reviews/${encodeURIComponent(reviewId)}/draft`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(draft),
    }), reviewDraftSchema);
  },

  async fetchReviewComparison(reviewId: string): Promise<ReviewComparison> {
    return parseResponse(
      await fetch(`/api/reviews/${encodeURIComponent(reviewId)}/compare`),
      reviewComparisonSchema,
    );
  },

  async updateFinding(reviewId: string, findingId: string, status: PersistedFinding['status'], reason?: string): Promise<PersistedFinding> {
    return parseResponse(await fetch(`/api/reviews/${encodeURIComponent(reviewId)}/findings/${encodeURIComponent(findingId)}`, {
      method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status, reason }),
    }), reviewFindingSchema);
  },

  async createReviewFile(reviewId: string, saveToWorkspace: boolean, variant: ReviewExportVariant = 'human') {
    return parseResponse(await fetch(`/api/reviews/${encodeURIComponent(reviewId)}/review-file`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ saveToWorkspace, variant }),
    }), artifactSchema);
  },

  async fetchArtifactText(artifactId: string): Promise<string> {
    const response = await fetch(`/api/artifacts/${encodeURIComponent(artifactId)}/download`);
    if (!response.ok) throw new Error(`Artifact download failed (${response.status}).`);
    return response.text();
  },

  subscribeJobEvents(jobId: string, onEvent: (event: JobEvent) => void): () => void {
    const source = new EventSource(`/api/jobs/${encodeURIComponent(jobId)}/events`);
    source.onmessage = (message) => {
      let decoded: unknown;
      try {
        decoded = JSON.parse(message.data);
      } catch {
        source.close();
        return;
      }
      const parsed = jobEventSchema.safeParse(decoded);
      if (!parsed.success) {
        source.close();
        return;
      }
      onEvent(parsed.data);
      if (parsed.data.progress === 100) {
        source.close();
      }
    };
    return () => source.close();
  },
};
