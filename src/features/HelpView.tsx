import React from 'react';
import { ActionDefinition } from '../types';
import { HelpCircle, BookOpen, Key, ShieldCheck, Terminal, Keyboard } from 'lucide-react';

interface HelpViewProps {
  actions: ActionDefinition[];
}

export const HelpView: React.FC<HelpViewProps> = ({ actions }) => {
  return (
    <div className="space-y-6 max-w-4xl">
      <div className="border-b border-neutral-200 dark:border-neutral-800 pb-4">
        <h1 className="text-2xl font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
          <HelpCircle className="w-6 h-6 text-purple-600" />
          <span>Documentation, Trust Model & Action Glossary</span>
        </h1>
        <p className="text-xs text-neutral-500">
          Complete operational reference for RepoDeck local control plane, security boundaries, keyboard shortcuts, and registered review actions.
        </p>
      </div>

      <div className="space-y-6">
        {/* Principles & Trust Model */}
        <div className="p-6 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl space-y-3 shadow-xs">
          <h3 className="font-bold text-sm text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-600" />
            <span>Product Principles & Trust Guarantees</span>
          </h3>

          <ul className="list-disc list-inside text-xs text-neutral-700 dark:text-neutral-300 space-y-1.5 leading-relaxed">
            <li><strong className="text-neutral-900 dark:text-white">Local-First & Read-Only Default:</strong> RepoDeck binds only to loopback 127.0.0.1 and never mutates repository source files.</li>
            <li><strong className="text-neutral-900 dark:text-white">Allowlisted Handler Execution:</strong> Actions accept only predefined schemas and stable action IDs. Arbitrary command execution is strictly forbidden.</li>
            <li><strong className="text-neutral-900 dark:text-white">Explicit External-Write Preview:</strong> External submissions to GitHub require user preview, credential validation, and explicit confirmation.</li>
            <li><strong className="text-neutral-900 dark:text-white">Deterministic Demo Fixtures:</strong> Unconfigured live actions run labeled demo fixtures and never present synthetic output as real repository analysis.</li>
          </ul>
        </div>

        {/* Keyboard Shortcuts */}
        <div className="p-6 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl space-y-3 shadow-xs">
          <h3 className="font-bold text-sm text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
            <Keyboard className="w-4 h-4 text-purple-600" />
            <span>Keyboard Shortcuts</span>
          </h3>

          <div className="grid grid-cols-2 gap-3 text-xs font-mono">
            <div className="flex items-center justify-between p-2 bg-neutral-50 dark:bg-neutral-950 rounded border border-neutral-200 dark:border-neutral-800">
              <span>Quick Action Search</span>
              <kbd className="bg-neutral-200 dark:bg-neutral-800 px-1.5 py-0.5 rounded text-[10px]">⌘K / Ctrl+K</kbd>
            </div>
            <div className="flex items-center justify-between p-2 bg-neutral-50 dark:bg-neutral-950 rounded border border-neutral-200 dark:border-neutral-800">
              <span>Toggle Job Dock</span>
              <kbd className="bg-neutral-200 dark:bg-neutral-800 px-1.5 py-0.5 rounded text-[10px]">⌘J / Ctrl+J</kbd>
            </div>
          </div>
        </div>

        {/* Action Glossary */}
        <div className="p-6 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-800 rounded-xl space-y-4 shadow-xs">
          <h3 className="font-bold text-sm text-neutral-900 dark:text-neutral-100 flex items-center justify-between">
            <span>Action Glossary ({actions.length} Registered Actions)</span>
          </h3>

          <div className="space-y-3 max-h-96 overflow-y-auto">
            {actions.map((act) => (
              <div key={act.id} className="p-3 bg-neutral-50 dark:bg-neutral-950 rounded border border-neutral-200 dark:border-neutral-800 text-xs space-y-1">
                <div className="flex items-center justify-between font-mono">
                  <span className="font-bold text-purple-600 dark:text-purple-400">{act.id}</span>
                  <span className="text-[10px] text-neutral-500 uppercase">{act.readWriteClass}</span>
                </div>
                <div className="font-semibold text-neutral-900 dark:text-neutral-100">{act.title}</div>
                <div className="text-neutral-500 text-[11px]">{act.purpose}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
