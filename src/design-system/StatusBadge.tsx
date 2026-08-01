import {
  AlertCircle,
  CheckCircle2,
  Clock,
  HelpCircle,
  ShieldAlert,
  XCircle,
  type LucideIcon,
} from 'lucide-react';
import type { HandlerAvailability, JobStatus } from '../types';

interface StatusBadgeProps {
  status: JobStatus;
  size?: 'sm' | 'md';
}

const JOB_STATUS: Record<JobStatus, { label: string; icon: LucideIcon; tone: string }> = {
  succeeded: { label: 'Succeeded', icon: CheckCircle2, tone: 'success' },
  running: { label: 'Running', icon: Clock, tone: 'info' },
  queued: { label: 'Queued', icon: Clock, tone: 'warning' },
  failed: { label: 'Failed', icon: AlertCircle, tone: 'danger' },
  cancelled: { label: 'Cancelled', icon: XCircle, tone: 'neutral' },
  blocked: { label: 'Blocked', icon: ShieldAlert, tone: 'warning' },
  unknown: { label: 'Unknown', icon: HelpCircle, tone: 'neutral' },
  stale: { label: 'Stale', icon: HelpCircle, tone: 'neutral' },
};

export function StatusBadge({ status, size = 'md' }: StatusBadgeProps) {
  const definition = JOB_STATUS[status];
  const Icon = definition.icon;
  return (
    <span className={`status-badge status-badge--${definition.tone}`} data-size={size}>
      <Icon aria-hidden="true" />
      {definition.label}
    </span>
  );
}

interface CapabilityBadgeProps {
  status: HandlerAvailability;
}

const CAPABILITY_STATUS: Record<HandlerAvailability, { label: string; tone: string }> = {
  ready: { label: 'Ready', tone: 'success' },
  unconfigured_live: { label: 'Unconfigured', tone: 'warning' },
  missing_prereq: { label: 'Missing prerequisite', tone: 'neutral' },
};

export function CapabilityBadge({ status }: CapabilityBadgeProps) {
  const definition = CAPABILITY_STATUS[status];
  return (
    <span className={`capability-badge capability-badge--${definition.tone}`}>
      {definition.label}
    </span>
  );
}
