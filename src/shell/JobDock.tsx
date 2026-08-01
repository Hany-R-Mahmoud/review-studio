import { ChevronRight, X } from 'lucide-react';
import { StatusBadge } from '../design-system/StatusBadge';
import type { Job } from '../types';

interface JobDockProps {
  isOpen: boolean;
  jobs: Job[];
  onClose: () => void;
  onSelectJob: (jobId: string) => void;
}

export function JobDock({ isOpen, jobs, onClose, onSelectJob }: JobDockProps) {
  if (!isOpen) return null;
  return (
    <div className="drawer-backdrop" role="presentation" onMouseDown={onClose}>
      <aside
        className="job-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="job-drawer-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <header>
          <div>
            <span className="eyebrow">SQLite evidence</span>
            <h2 id="job-drawer-title">Jobs</h2>
          </div>
          <button className="icon-button" onClick={onClose} aria-label="Close jobs"><X /></button>
        </header>
        {jobs.length === 0 ? (
          <p className="empty-state">No jobs have been run.</p>
        ) : (
          <div className="job-drawer__list">
            {jobs.map((job) => (
              <button
                key={job.id}
                onClick={() => {
                  onSelectJob(job.id);
                  onClose();
                }}
              >
                <span><strong className="mono">{job.actionId}</strong><small>{job.phase} · {job.progress}%</small></span>
                <StatusBadge status={job.status} size="sm" />
                <ChevronRight aria-hidden="true" />
              </button>
            ))}
          </div>
        )}
      </aside>
    </div>
  );
}
