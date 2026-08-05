import { Search } from 'lucide-react';
import { useState } from 'react';
import { StatusBadge } from '../design-system/StatusBadge';
import type { Job } from '../types';

interface HistoryViewProps {
  jobs: Job[];
  onSelectJob: (id: string) => void;
  hasMore?: boolean;
  onLoadMore?: () => void;
}

export function HistoryView({ jobs, onSelectJob, hasMore = false, onLoadMore }: HistoryViewProps) {
  const [query, setQuery] = useState('');
  const filteredJobs = jobs.filter((job) => {
    const search = query.trim().toLowerCase();
    return !search || job.id.toLowerCase().includes(search) || job.actionId.toLowerCase().includes(search);
  });

  return (
    <section className="history-view" aria-labelledby="history-title">
      <header className="page-heading">
        <span className="eyebrow">Persisted local evidence</span>
        <h1 id="history-title">Job history</h1>
        <p>SQLite-backed snapshots for actions run in this workspace.</p>
      </header>

      <label className="search-field">
        <Search aria-hidden="true" />
        <span className="sr-only">Search job history</span>
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search by action or job ID"
        />
      </label>

      {filteredJobs.length === 0 ? (
        <p className="empty-state empty-state--panel">No matching jobs.</p>
      ) : (
        <div className="history-table" role="table" aria-label="Job history">
          <div className="history-table__head" role="row">
            <span role="columnheader">Action</span>
            <span role="columnheader">Status</span>
            <span role="columnheader">Queued</span>
            <span role="columnheader">Executor</span>
          </div>
          {filteredJobs.map((job) => (
            <button
              className="history-table__row"
              role="row"
              key={job.id}
              onClick={() => onSelectJob(job.id)}
            >
              <span role="cell"><strong className="mono">{job.actionId}</strong><small className="mono">{job.id}</small></span>
              <span role="cell"><StatusBadge status={job.status} size="sm" /></span>
              <span role="cell">{new Date(job.queuedAt).toLocaleString()}</span>
              <span role="cell">Local</span>
            </button>
          ))}
        </div>
      )}
      {hasMore && <button className="button history-load-more" onClick={onLoadMore}>Load more history</button>}
    </section>
  );
}
