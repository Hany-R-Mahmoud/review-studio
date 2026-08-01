import React, { useState, useEffect } from 'react';
import { Job, JobEvent, Finding, VisualizationData, Artifact } from '../types';
import { StatusBadge } from '../design-system/StatusBadge';
import { api } from '../api/client';
import {
  Terminal,
  RotateCcw,
  XCircle,
  Download,
  Copy,
  Search,
  Check,
  FileText,
  ShieldCheck,
} from 'lucide-react';

interface JobDetailProps {
  job: Job | null;
  onRetryJob: (id: string) => void;
  onCancelJob: (id: string) => void;
}

export const JobDetail: React.FC<JobDetailProps> = ({ job, onRetryJob, onCancelJob }) => {
  const [events, setEvents] = useState<JobEvent[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [visualizations, setVisualizations] = useState<VisualizationData[]>([]);
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [activeTab, setActiveTab] = useState<'all' | 'stdout' | 'stderr' | 'warnings'>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [isCopied, setIsCopied] = useState(false);

  useEffect(() => {
    if (!job) return;

    // Fetch findings, visuals, artifacts
    api.fetchFindings(job.id).then(setFindings).catch(console.error);
    api.fetchVisualizations(job.id).then(setVisualizations).catch(console.error);
    api.fetchArtifacts(job.id).then(setArtifacts).catch(console.error);

    // Subscribe to live SSE events
    const unsubscribe = api.subscribeJobEvents(job.id, (evt) => {
      setEvents((prev) => [...prev, evt]);
    });

    return () => unsubscribe();
  }, [job?.id]);

  if (!job) {
    return <div className="p-8 text-center text-neutral-400">Job not found.</div>;
  }

  const filteredEvents = events.filter((e) => {
    if (activeTab === 'stdout') return e.type === 'stdout';
    if (activeTab === 'stderr') return e.type === 'stderr' || e.level === 'error';
    if (activeTab === 'warnings') return e.type === 'warning' || e.level === 'warning';
    return true;
  }).filter((e) => !searchTerm || e.message.toLowerCase().includes(searchTerm.toLowerCase()));

  const handleCopyConsole = () => {
    const text = filteredEvents.map((e) => `[${e.timestamp}] [${e.type.toUpperCase()}] ${e.message}`).join('\n');
    navigator.clipboard.writeText(text);
    setIsCopied(true);
    setTimeout(() => setIsCopied(false), 2000);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl p-6 space-y-4 shadow-xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="font-mono text-xs font-bold text-purple-600 dark:text-purple-400">
                {job.actionId}
              </span>
              <span className="font-mono text-xs text-neutral-400">ID: {job.id}</span>
              <StatusBadge status={job.status} />
            </div>
            <h1 className="text-xl font-bold text-neutral-900 dark:text-neutral-100">
              Job Execution Detail & Live Stream
            </h1>
          </div>

          <div className="flex items-center gap-2">
            {job.status === 'running' || job.status === 'queued' ? (
              <button
                onClick={() => onCancelJob(job.id)}
                className="px-4 py-2 rounded bg-red-600 text-white font-semibold text-xs hover:bg-red-700 flex items-center gap-1.5"
              >
                <XCircle className="w-4 h-4" />
                <span>Cancel Job</span>
              </button>
            ) : (
              <button
                onClick={() => onRetryJob(job.id)}
                className="px-4 py-2 rounded bg-neutral-950 text-white dark:bg-white dark:text-neutral-950 font-bold text-xs hover:bg-neutral-800 flex items-center gap-1.5"
              >
                <RotateCcw className="w-4 h-4" />
                <span>Retry Job</span>
              </button>
            )}
          </div>
        </div>

        {/* Technical Metadata */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 p-3 bg-neutral-50 dark:bg-neutral-950 rounded font-mono text-xs">
          <div>Phase: <span className="font-bold text-neutral-900 dark:text-neutral-100">{job.phase}</span></div>
          <div>Progress: <span className="font-bold">{job.progress}%</span></div>
          <div>Handler Version: <span className="font-bold">{job.handlerVersion}</span></div>
          <div>Mode: <span className="font-bold text-purple-600">{job.demo ? 'Demo Fixture' : 'Live Slice'}</span></div>
        </div>
      </div>

      {/* Structured Findings if any */}
      {findings.length > 0 && (
        <div className="bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl p-6 space-y-3">
          <h3 className="font-bold text-sm">Discovered Findings ({findings.length})</h3>
          <div className="space-y-2">
            {findings.map((f) => (
              <div key={f.id} className="p-3 bg-neutral-50 dark:bg-neutral-950 rounded border border-neutral-200 dark:border-neutral-800 text-xs flex items-center justify-between">
                <div>
                  <span className="font-bold text-neutral-900 dark:text-neutral-100">{f.title}</span>
                  <p className="text-neutral-500 text-[11px]">{f.explanation}</p>
                </div>
                <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-bold">
                  {f.severity.toUpperCase()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Execution Transcript Console */}
      <div className="bg-neutral-950 text-neutral-200 border border-neutral-800 rounded-xl overflow-hidden flex flex-col min-h-[420px]">
        {/* Console Toolbar */}
        <div className="p-3 bg-neutral-900 border-b border-neutral-800 flex flex-wrap items-center justify-between gap-3 text-xs font-mono">
          <div className="flex items-center gap-2">
            <Terminal className="w-4 h-4 text-emerald-400" />
            <span className="font-bold text-white">Execution Transcript</span>
            <span className="text-neutral-400">({events.length} events)</span>
          </div>

          <div className="flex items-center gap-2">
            {(['all', 'stdout', 'stderr', 'warnings'] as const).map((t) => (
              <button
                key={t}
                onClick={() => setActiveTab(t)}
                className={`px-2.5 py-1 rounded text-[11px] uppercase font-bold transition-colors ${
                  activeTab === t ? 'bg-emerald-500 text-neutral-950' : 'bg-neutral-800 text-neutral-400 hover:text-white'
                }`}
              >
                {t}
              </button>
            ))}

            <div className="flex items-center bg-neutral-800 px-2 py-1 rounded">
              <Search className="w-3.5 h-3.5 text-neutral-400 mr-1" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Filter logs..."
                className="bg-transparent text-xs text-white placeholder-neutral-500 focus:outline-none w-28"
              />
            </div>

            <button
              onClick={handleCopyConsole}
              className="p-1.5 rounded bg-neutral-800 hover:bg-neutral-700 text-neutral-300 transition-colors flex items-center gap-1"
              title="Copy Console Output"
            >
              {isCopied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>

        {/* Console Output Window */}
        <div className="flex-1 p-4 font-mono text-xs overflow-y-auto space-y-1.5 leading-relaxed">
          {filteredEvents.length === 0 ? (
            <div className="text-neutral-600 italic">No log stream output available for active filter.</div>
          ) : (
            filteredEvents.map((e, idx) => (
              <div key={idx} className="flex items-start gap-3 hover:bg-neutral-900/60 p-0.5 rounded">
                <span className="text-neutral-500 text-[10px] shrink-0 pt-0.5">
                  [{new Date(e.timestamp).toLocaleTimeString()}]
                </span>
                <span
                  className={`px-1.5 py-0.2 text-[10px] rounded uppercase font-bold shrink-0 ${
                    e.type === 'stderr' || e.level === 'error'
                      ? 'bg-red-950 text-red-400 border border-red-800'
                      : e.type === 'warning' || e.level === 'warning'
                      ? 'bg-amber-950 text-amber-400 border border-amber-800'
                      : 'bg-neutral-800 text-neutral-400'
                  }`}
                >
                  {e.type}
                </span>
                <span
                  className={
                    e.type === 'stderr' || e.level === 'error'
                      ? 'text-red-300'
                      : e.type === 'warning'
                      ? 'text-amber-300'
                      : 'text-neutral-200'
                  }
                >
                  {e.message}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
