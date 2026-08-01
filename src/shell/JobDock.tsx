import React from 'react';
import { Job } from '../types';
import { StatusBadge } from '../design-system/StatusBadge';
import { X, Play, RotateCcw, ChevronRight } from 'lucide-react';

interface JobDockProps {
  isOpen: boolean;
  onClose: () => void;
  jobs: Job[];
  onSelectJob: (jobId: string) => void;
  onCancelJob: (jobId: string) => void;
  onRetryJob: (jobId: string) => void;
}

export const JobDock: React.FC<JobDockProps> = ({
  isOpen,
  onClose,
  jobs,
  onSelectJob,
  onCancelJob,
  onRetryJob,
}) => {
  if (!isOpen) return null;

  const runningJobs = jobs.filter((j) => j.status === 'running' || j.status === 'queued');
  const recentFinished = jobs.filter((j) => j.status !== 'running' && j.status !== 'queued').slice(0, 10);

  return (
    <div className="fixed inset-y-0 right-0 w-full sm:w-[400px] bg-white dark:bg-neutral-900 border-l border-neutral-200 dark:border-neutral-800 shadow-2xl z-50 flex flex-col transition-all">
      <div className="p-4 border-b border-neutral-200 dark:border-neutral-800 flex items-center justify-between bg-neutral-50 dark:bg-neutral-950">
        <div className="flex items-center gap-2">
          <Play className="w-4 h-4 text-purple-600 dark:text-purple-400" />
          <h2 className="font-semibold text-sm text-neutral-900 dark:text-neutral-100">
            Job Execution Control Dock
          </h2>
        </div>
        <button
          onClick={onClose}
          className="p-1 rounded hover:bg-neutral-200 dark:hover:bg-neutral-800 text-neutral-500"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-6">
        {/* Active Running Section */}
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400 mb-3">
            Active Tasks ({runningJobs.length})
          </h3>
          {runningJobs.length === 0 ? (
            <p className="text-xs text-neutral-400 dark:text-neutral-500 italic p-3 bg-neutral-50 dark:bg-neutral-950 rounded border border-neutral-200 dark:border-neutral-800">
              No jobs currently running.
            </p>
          ) : (
            <div className="space-y-3">
              {runningJobs.map((job) => (
                <div
                  key={job.id}
                  className="p-3 rounded-lg border border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-950 space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-bold text-neutral-900 dark:text-neutral-100">
                      {job.actionId}
                    </span>
                    <StatusBadge status={job.status} size="sm" />
                  </div>
                  <div className="text-xs text-neutral-600 dark:text-neutral-400">
                    Phase: <span className="font-medium text-neutral-900 dark:text-neutral-200">{job.phase}</span>
                  </div>
                  {/* Progress bar */}
                  <div className="w-full bg-neutral-200 dark:bg-neutral-800 h-1.5 rounded-full overflow-hidden">
                    <div
                      className="bg-blue-600 h-full transition-all duration-300"
                      style={{ width: `${job.progress}%` }}
                    />
                  </div>
                  <div className="flex items-center justify-between pt-1">
                    <button
                      onClick={() => onSelectJob(job.id)}
                      className="text-xs font-medium text-blue-600 dark:text-blue-400 hover:underline flex items-center"
                    >
                      Inspect Logs <ChevronRight className="w-3 h-3" />
                    </button>
                    <button
                      onClick={() => onCancelJob(job.id)}
                      className="text-xs text-red-600 dark:text-red-400 hover:underline font-medium"
                    >
                      Cancel Job
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* History Section */}
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400 mb-3">
            Recent Executions
          </h3>
          <div className="space-y-2">
            {recentFinished.map((job) => (
              <div
                key={job.id}
                onClick={() => onSelectJob(job.id)}
                className="p-3 rounded-lg border border-neutral-200 dark:border-neutral-800 hover:border-neutral-400 dark:hover:border-neutral-600 cursor-pointer transition-colors bg-white dark:bg-neutral-900 flex items-center justify-between"
              >
                <div>
                  <div className="font-mono text-xs font-semibold text-neutral-900 dark:text-neutral-100">
                    {job.actionId}
                  </div>
                  <div className="text-[11px] text-neutral-500 font-mono">
                    ID: {job.id.substring(0, 14)} • {new Date(job.queuedAt).toLocaleTimeString()}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={job.status} size="sm" />
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onRetryJob(job.id);
                    }}
                    title="Retry Action"
                    className="p-1 hover:bg-neutral-100 dark:hover:bg-neutral-800 rounded text-neutral-500"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
