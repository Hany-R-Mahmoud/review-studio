import React, { useState } from 'react';
import { Job } from '../types';
import { StatusBadge } from '../design-system/StatusBadge';
import { History, Search, Download, Trash2, RotateCcw } from 'lucide-react';

interface HistoryViewProps {
  jobs: Job[];
  onSelectJob: (id: string) => void;
  onRetryJob: (id: string) => void;
  onResetData: () => void;
}

export const HistoryView: React.FC<HistoryViewProps> = ({
  jobs,
  onSelectJob,
  onRetryJob,
  onResetData,
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  const filteredJobs = jobs.filter((j) => {
    if (statusFilter !== 'all' && j.status !== statusFilter) return false;
    if (searchTerm) {
      const q = searchTerm.toLowerCase();
      return j.actionId.toLowerCase().includes(q) || j.id.toLowerCase().includes(q);
    }
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-neutral-200 dark:border-neutral-800 pb-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
            <History className="w-6 h-6 text-purple-600" />
            <span>Job History & Freshness Index</span>
          </h1>
          <p className="text-xs text-neutral-500">
            Durable database history of all job executions, evidence snapshots, and revision freshness tracking.
          </p>
        </div>

        <button
          onClick={onResetData}
          className="px-3 py-2 rounded bg-red-50 text-red-700 dark:bg-red-950 dark:text-red-300 border border-red-200 dark:border-red-800 font-semibold text-xs hover:bg-red-100 transition-colors flex items-center gap-1.5"
        >
          <Trash2 className="w-4 h-4" />
          <span>Reset All Demo Data</span>
        </button>
      </div>

      {/* Filter Bar */}
      <div className="p-4 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2 w-full md:w-auto">
          <Search className="w-4 h-4 text-neutral-400" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search history by Action ID or Job UUID..."
            className="px-3 py-1.5 bg-neutral-100 dark:bg-neutral-800 border border-neutral-200 dark:border-neutral-700 rounded text-xs text-neutral-900 dark:text-neutral-100 placeholder-neutral-400 focus:outline-none w-full md:w-64"
          />
        </div>

        <div className="flex items-center gap-2 w-full md:w-auto">
          <span className="text-xs font-semibold text-neutral-500">Status:</span>
          {(['all', 'succeeded', 'failed', 'running', 'cancelled'] as const).map((st) => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1 rounded text-xs font-medium uppercase font-mono transition-colors ${
                statusFilter === st
                  ? 'bg-neutral-950 text-white dark:bg-white dark:text-neutral-950 font-bold'
                  : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400 hover:text-neutral-900'
              }`}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {/* Jobs Table */}
      <div className="bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl overflow-hidden shadow-xs">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="bg-neutral-50 dark:bg-neutral-950 border-b border-neutral-200 dark:border-neutral-800 text-neutral-500 font-mono">
              <th className="p-3">JOB ID</th>
              <th className="p-3">ACTION ID</th>
              <th className="p-3">STATUS</th>
              <th className="p-3">QUEUED AT</th>
              <th className="p-3">MODE</th>
              <th className="p-3 text-right">ACTIONS</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100 dark:divide-neutral-800">
            {filteredJobs.length === 0 ? (
              <tr>
                <td colSpan={6} className="p-6 text-center text-neutral-400 italic">
                  No matching execution history entries found.
                </td>
              </tr>
            ) : (
              filteredJobs.map((j) => (
                <tr key={j.id} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/40 transition-colors">
                  <td className="p-3 font-mono text-neutral-500">{j.id}</td>
                  <td className="p-3 font-mono font-bold text-neutral-900 dark:text-neutral-100">
                    {j.actionId}
                  </td>
                  <td className="p-3">
                    <StatusBadge status={j.status} size="sm" />
                  </td>
                  <td className="p-3 text-neutral-500 font-mono">
                    {new Date(j.queuedAt).toLocaleString()}
                  </td>
                  <td className="p-3 font-mono">
                    {j.demo ? (
                      <span className="text-purple-600 dark:text-purple-400 font-medium">Demo</span>
                    ) : (
                      <span className="text-emerald-600 dark:text-emerald-400 font-medium">Live</span>
                    )}
                  </td>
                  <td className="p-3 text-right space-x-2">
                    <button
                      onClick={() => onRetryJob(j.id)}
                      className="px-2 py-1 rounded bg-neutral-100 dark:bg-neutral-800 hover:bg-neutral-200 text-xs font-medium"
                      title="Retry Job"
                    >
                      <RotateCcw className="w-3.5 h-3.5 inline mr-1" /> Retry
                    </button>
                    <button
                      onClick={() => onSelectJob(j.id)}
                      className="px-2.5 py-1 rounded bg-neutral-900 text-white dark:bg-white dark:text-neutral-900 font-semibold text-xs"
                    >
                      Detail
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
