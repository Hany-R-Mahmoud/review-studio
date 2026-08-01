import type { Job } from '../types';

export function upsertJob(jobs: Job[], incoming: Job): Job[] {
  const existingIndex = jobs.findIndex((job) => job.id === incoming.id);
  if (existingIndex === -1) {
    return [incoming, ...jobs];
  }

  return jobs.map((job, index) => (index === existingIndex ? incoming : job));
}
