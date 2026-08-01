import React from 'react';
import { JobStatus, HandlerAvailability } from '../types';
import { CheckCircle2, AlertCircle, Clock, XCircle, ShieldAlert, HelpCircle } from 'lucide-react';

interface StatusBadgeProps {
  status: JobStatus;
  size?: 'sm' | 'md';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = 'md' }) => {
  const sizeClasses = size === 'sm' ? 'px-1.5 py-0.5 text-[11px]' : 'px-2.5 py-1 text-xs';

  switch (status) {
    case 'succeeded':
      return (
        <span className={`inline-flex items-center gap-1 font-mono font-medium rounded bg-emerald-100 text-emerald-800 dark:bg-emerald-950/80 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800 ${sizeClasses}`}>
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
          Succeeded
        </span>
      );
    case 'running':
      return (
        <span className={`inline-flex items-center gap-1 font-mono font-medium rounded bg-blue-100 text-blue-800 dark:bg-blue-950/80 dark:text-blue-300 border border-blue-300 dark:border-blue-800 animate-pulse ${sizeClasses}`}>
          <span className="w-2 h-2 rounded-full bg-blue-600 dark:bg-blue-400 animate-ping" />
          Running
        </span>
      );
    case 'queued':
      return (
        <span className={`inline-flex items-center gap-1 font-mono font-medium rounded bg-amber-100 text-amber-800 dark:bg-amber-950/80 dark:text-amber-300 border border-amber-300 dark:border-amber-800 ${sizeClasses}`}>
          <Clock className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" />
          Queued
        </span>
      );
    case 'failed':
      return (
        <span className={`inline-flex items-center gap-1 font-mono font-medium rounded bg-red-100 text-red-800 dark:bg-red-950/80 dark:text-red-300 border border-red-300 dark:border-red-800 ${sizeClasses}`}>
          <AlertCircle className="w-3.5 h-3.5 text-red-600 dark:text-red-400" />
          Failed
        </span>
      );
    case 'cancelled':
      return (
        <span className={`inline-flex items-center gap-1 font-mono font-medium rounded bg-neutral-200 text-neutral-800 dark:bg-neutral-800 dark:text-neutral-300 border border-neutral-300 dark:border-neutral-700 ${sizeClasses}`}>
          <XCircle className="w-3.5 h-3.5 text-neutral-500" />
          Cancelled
        </span>
      );
    case 'blocked':
      return (
        <span className={`inline-flex items-center gap-1 font-mono font-medium rounded bg-purple-100 text-purple-800 dark:bg-purple-950/80 dark:text-purple-300 border border-purple-300 dark:border-purple-800 ${sizeClasses}`}>
          <ShieldAlert className="w-3.5 h-3.5 text-purple-600 dark:text-purple-400" />
          Blocked
        </span>
      );
    default:
      return (
        <span className={`inline-flex items-center gap-1 font-mono font-medium rounded bg-neutral-100 text-neutral-700 dark:bg-neutral-900 dark:text-neutral-400 border border-neutral-200 dark:border-neutral-800 ${sizeClasses}`}>
          <HelpCircle className="w-3.5 h-3.5 text-neutral-400" />
          {status}
        </span>
      );
  }
};

interface CapabilityBadgeProps {
  status: HandlerAvailability;
}

export const CapabilityBadge: React.FC<CapabilityBadgeProps> = ({ status }) => {
  switch (status) {
    case 'ready':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-800">
          Ready
        </span>
      );
    case 'demo_only':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-purple-50 text-purple-700 dark:bg-purple-950/60 dark:text-purple-400 border border-purple-200 dark:border-purple-800">
          Demo Fixture
        </span>
      );
    case 'unconfigured_live':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-400 border border-amber-200 dark:border-amber-800">
          Unconfigured Live
        </span>
      );
    case 'missing_prereq':
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-neutral-100 text-neutral-600 dark:bg-neutral-800 dark:text-neutral-400 border border-neutral-300 dark:border-neutral-700">
          Missing Prereq
        </span>
      );
  }
};
