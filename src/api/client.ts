import {
  Workspace,
  ActionDefinition,
  Job,
  JobEvent,
  Finding,
  VisualizationData,
  Artifact,
  ReviewSession,
  CommentDraft,
  ReviewSubmissionPreview,
  Settings,
} from '../types';

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let errData;
    try {
      errData = await res.json();
    } catch {
      errData = { error: { message: `HTTP Error ${res.status}` } };
    }
    throw new Error(errData.error?.message || `Request failed with status ${res.status}`);
  }
  return res.json();
}

export const api = {
  async fetchWorkspace(): Promise<Workspace> {
    const res = await fetch('/api/workspaces/current');
    return handleResponse<Workspace>(res);
  },

  async refreshWorkspace(): Promise<{ message: string; jobId: string; workspace: Workspace }> {
    const res = await fetch('/api/workspaces/refresh', { method: 'POST' });
    return handleResponse(res);
  },

  async fetchActions(): Promise<ActionDefinition[]> {
    const res = await fetch('/api/actions');
    return handleResponse<ActionDefinition[]>(res);
  },

  async fetchAction(id: string): Promise<ActionDefinition> {
    const res = await fetch(`/api/actions/${id}`);
    return handleResponse<ActionDefinition>(res);
  },

  async validateAction(id: string, options: Record<string, unknown>): Promise<{ valid: boolean; validatedInput: Record<string, unknown> }> {
    const res = await fetch(`/api/actions/${id}/validate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(options),
    });
    return handleResponse(res);
  },

  async createJob(actionId: string, input: Record<string, unknown> = {}, demo: boolean = true): Promise<Job> {
    const res = await fetch('/api/jobs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ actionId, input, demo }),
    });
    return handleResponse<Job>(res);
  },

  async fetchJobs(filters?: { status?: string; actionId?: string }): Promise<Job[]> {
    const params = new URLSearchParams();
    if (filters?.status) params.append('status', filters.status);
    if (filters?.actionId) params.append('actionId', filters.actionId);
    const res = await fetch(`/api/jobs?${params.toString()}`);
    return handleResponse<Job[]>(res);
  },

  async fetchJob(id: string): Promise<Job> {
    const res = await fetch(`/api/jobs/${id}`);
    return handleResponse<Job>(res);
  },

  async cancelJob(id: string): Promise<{ message: string; jobId: string }> {
    const res = await fetch(`/api/jobs/${id}/cancel`, { method: 'POST' });
    return handleResponse(res);
  },

  async retryJob(id: string): Promise<Job> {
    const res = await fetch(`/api/jobs/${id}/retry`, { method: 'POST' });
    return handleResponse<Job>(res);
  },

  async fetchFindings(jobId: string): Promise<Finding[]> {
    const res = await fetch(`/api/jobs/${jobId}/findings`);
    return handleResponse<Finding[]>(res);
  },

  async fetchVisualizations(jobId: string): Promise<VisualizationData[]> {
    const res = await fetch(`/api/jobs/${jobId}/visualizations`);
    return handleResponse<VisualizationData[]>(res);
  },

  async fetchArtifacts(jobId: string): Promise<Artifact[]> {
    const res = await fetch(`/api/jobs/${jobId}/artifacts`);
    return handleResponse<Artifact[]>(res);
  },

  async fetchReviewSession(sessionId: string): Promise<{ session: ReviewSession; diffFiles: Array<{ path: string; status: string; additions: number; deletions: number; hunks: Array<{ oldStart: number; oldLines: number; newStart: number; newLines: number; header: string; lines: string[] }> }> }> {
    const res = await fetch(`/api/review-sessions/${sessionId}`);
    return handleResponse(res);
  },

  async updateReviewSession(sessionId: string, changes: { summaryDraft?: string; checklist?: Array<{ id: string; label: string; completed: boolean; required: boolean }> }): Promise<ReviewSession> {
    const res = await fetch(`/api/review-sessions/${sessionId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(changes),
    });
    return handleResponse<ReviewSession>(res);
  },

  async addCommentDraft(sessionId: string, comment: { targetPath: string; line: number; side?: 'LEFT' | 'RIGHT'; body: string; sourceFindingId?: string }): Promise<CommentDraft> {
    const res = await fetch(`/api/review-sessions/${sessionId}/comments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(comment),
    });
    return handleResponse<CommentDraft>(res);
  },

  async updateCommentDraft(draftId: string, changes: { body?: string; selected?: boolean }): Promise<CommentDraft> {
    const res = await fetch(`/api/comment-drafts/${draftId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(changes),
    });
    return handleResponse<CommentDraft>(res);
  },

  async deleteCommentDraft(draftId: string): Promise<{ message: string; id: string }> {
    const res = await fetch(`/api/comment-drafts/${draftId}`, { method: 'DELETE' });
    return handleResponse(res);
  },

  async getSubmissionPreview(sessionId: string, event: 'COMMENT' | 'REQUEST_CHANGES' | 'APPROVE'): Promise<ReviewSubmissionPreview> {
    const res = await fetch(`/api/review-sessions/${sessionId}/submission-preview`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ event }),
    });
    return handleResponse<ReviewSubmissionPreview>(res);
  },

  async submitReview(sessionId: string, event: 'COMMENT' | 'REQUEST_CHANGES' | 'APPROVE'): Promise<{ status: string; message: string }> {
    const res = await fetch(`/api/review-sessions/${sessionId}/submit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ event }),
    });
    return handleResponse(res);
  },

  async fetchSettings(): Promise<Settings> {
    const res = await fetch('/api/settings');
    return handleResponse<Settings>(res);
  },

  async updateSettings(settings: Partial<Settings>): Promise<Settings> {
    const res = await fetch('/api/settings', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settings),
    });
    return handleResponse<Settings>(res);
  },

  async resetData(): Promise<{ message: string }> {
    const res = await fetch('/api/data', { method: 'DELETE' });
    return handleResponse(res);
  },

  subscribeJobEvents(jobId: string, onEvent: (evt: JobEvent) => void): () => void {
    const es = new EventSource(`/api/jobs/${jobId}/events`);
    es.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        if (data.type !== 'heartbeat') {
          onEvent(data);
        }
      } catch (err) {
        console.error('Failed parsing SSE data', err);
      }
    };
    return () => es.close();
  },
};
