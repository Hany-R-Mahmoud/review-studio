import React from 'react';
import { Settings } from '../types';
import { Settings as SettingsIcon, Save, Trash2, ShieldAlert, Cpu, HardDrive } from 'lucide-react';

interface SettingsViewProps {
  settings: Settings;
  onUpdateSettings: (changes: Partial<Settings>) => void;
  onResetData: () => void;
}

export const SettingsView: React.FC<SettingsViewProps> = ({
  settings,
  onUpdateSettings,
  onResetData,
}) => {
  return (
    <div className="space-y-6 max-w-4xl">
      <div className="border-b border-neutral-200 dark:border-neutral-800 pb-4">
        <h1 className="text-2xl font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
          <SettingsIcon className="w-6 h-6 text-purple-600" />
          <span>Settings & Adapter Capability Diagnostics</span>
        </h1>
        <p className="text-xs text-neutral-500">
          Configure local persistence, job retention policies, external adapter credentials, and privacy settings.
        </p>
      </div>

      <div className="space-y-6">
        {/* Storage & Retention Card */}
        <div className="p-6 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl space-y-4 shadow-xs">
          <h3 className="font-bold text-sm text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
            <HardDrive className="w-4 h-4 text-purple-600" />
            <span>Local Storage & Retention Policy</span>
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="font-semibold text-neutral-500 block mb-1">Application Storage Directory</label>
              <input
                type="text"
                value={settings.storagePath}
                readOnly
                className="w-full p-2 bg-neutral-100 dark:bg-neutral-800 border border-neutral-200 dark:border-neutral-700 rounded font-mono text-neutral-700 dark:text-neutral-300"
              />
            </div>

            <div>
              <label className="font-semibold text-neutral-500 block mb-1">Retention Period (Days)</label>
              <input
                type="number"
                value={settings.retentionDays}
                onChange={(e) => onUpdateSettings({ retentionDays: parseInt(e.target.value, 10) || 30 })}
                className="w-full p-2 bg-neutral-50 dark:bg-neutral-950 border border-neutral-200 dark:border-neutral-700 rounded text-neutral-900 dark:text-neutral-100"
              />
            </div>

            <div>
              <label className="font-semibold text-neutral-500 block mb-1">Max Jobs Retention Limit</label>
              <input
                type="number"
                value={settings.maxJobsToKeep}
                onChange={(e) => onUpdateSettings({ maxJobsToKeep: parseInt(e.target.value, 10) || 500 })}
                className="w-full p-2 bg-neutral-50 dark:bg-neutral-950 border border-neutral-200 dark:border-neutral-700 rounded text-neutral-900 dark:text-neutral-100"
              />
            </div>

            <div>
              <label className="font-semibold text-neutral-500 block mb-1">Job Execution Concurrency Limit</label>
              <input
                type="number"
                value={settings.concurrencyLimit}
                onChange={(e) => onUpdateSettings({ concurrencyLimit: parseInt(e.target.value, 10) || 2 })}
                className="w-full p-2 bg-neutral-50 dark:bg-neutral-950 border border-neutral-200 dark:border-neutral-700 rounded text-neutral-900 dark:text-neutral-100"
              />
            </div>
          </div>
        </div>

        {/* Adapter Diagnostics Card */}
        <div className="p-6 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl space-y-4 shadow-xs">
          <h3 className="font-bold text-sm text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-purple-600" />
            <span>External Adapter Diagnostics & Credentials</span>
          </h3>

          <div className="space-y-3 text-xs">
            <div className="p-3 bg-neutral-50 dark:bg-neutral-950 rounded border border-neutral-200 dark:border-neutral-800 flex items-center justify-between">
              <div>
                <span className="font-bold text-neutral-900 dark:text-neutral-100 block">GitHub Writer Adapter</span>
                <span className="text-neutral-500 text-[11px]">
                  Requires gh CLI authentication or GITHUB_TOKEN environment variable.
                </span>
              </div>
              <button
                onClick={() => onUpdateSettings({ githubAdapterConfigured: !settings.githubAdapterConfigured })}
                className={`px-3 py-1.5 rounded text-xs font-bold transition-colors ${
                  settings.githubAdapterConfigured
                    ? 'bg-emerald-600 text-white'
                    : 'bg-neutral-200 dark:bg-neutral-800 text-neutral-700 dark:text-neutral-300'
                }`}
              >
                {settings.githubAdapterConfigured ? 'Configured (Live Enabled)' : 'Unconfigured (Blocked)'}
              </button>
            </div>

            <div className="p-3 bg-neutral-50 dark:bg-neutral-950 rounded border border-neutral-200 dark:border-neutral-800 flex items-center justify-between">
              <div>
                <span className="font-bold text-neutral-900 dark:text-neutral-100 block">AI Integration Provider</span>
                <span className="text-neutral-500 text-[11px]">
                  Optional LLM summary generation. Privacy default: Local non-AI fallback.
                </span>
              </div>
              <span className="font-mono text-xs px-2 py-1 bg-neutral-200 dark:bg-neutral-800 rounded font-bold">
                {settings.aiProvider.toUpperCase()}
              </span>
            </div>
          </div>
        </div>

        {/* Danger Zone */}
        <div className="p-6 bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800 rounded-xl space-y-3">
          <h3 className="font-bold text-sm text-red-900 dark:text-red-300 flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-red-600" />
            <span>Danger Zone</span>
          </h3>
          <p className="text-xs text-red-700 dark:text-red-400">
            Resetting database deletes all execution history, findings, and comment drafts from SQLite database. Repository source files are never mutated.
          </p>
          <button
            onClick={onResetData}
            className="px-4 py-2 rounded bg-red-600 text-white font-bold text-xs hover:bg-red-700 shadow-xs flex items-center gap-1.5"
          >
            <Trash2 className="w-4 h-4" />
            <span>Reset Local Database to Demo State</span>
          </button>
        </div>
      </div>
    </div>
  );
};
