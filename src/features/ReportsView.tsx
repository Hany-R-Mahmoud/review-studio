import React from 'react';
import { Artifact } from '../types';
import { DEMO_ARTIFACTS } from '../fixtures/demoData';
import { FileSpreadsheet, Download, FileText, Code2, ShieldCheck } from 'lucide-react';

export const ReportsView: React.FC = () => {
  const artifacts: Artifact[] = DEMO_ARTIFACTS;

  return (
    <div className="space-y-6">
      <div className="border-b border-neutral-200 dark:border-neutral-800 pb-4">
        <h1 className="text-2xl font-bold text-neutral-900 dark:text-neutral-100 flex items-center gap-2">
          <FileSpreadsheet className="w-6 h-6 text-purple-600" />
          <span>Report Artifacts & Export Ledger</span>
        </h1>
        <p className="text-xs text-neutral-500">
          Self-contained standalone reports generated in JSON, Markdown, and HTML with SHA-256 provenance checksums.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {artifacts.map((art) => (
          <div
            key={art.id}
            className="p-5 rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-neutral-900 space-y-4 shadow-xs hover:border-purple-400 transition-all flex flex-col justify-between"
          >
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300 uppercase">
                  {art.format} REPORT
                </span>
                <span className="font-mono text-xs text-neutral-400">
                  {(art.sizeBytes / 1024).toFixed(1)} KB
                </span>
              </div>

              <h3 className="font-bold text-sm text-neutral-900 dark:text-neutral-100 truncate">
                {art.name}
              </h3>
              <p className="text-xs text-neutral-500 leading-relaxed">
                {art.provenance}
              </p>
            </div>

            <div className="space-y-3 pt-3 border-t border-neutral-100 dark:border-neutral-800">
              <div className="font-mono text-[10px] text-neutral-400 truncate">
                SHA-256: {art.sha256}
              </div>

              <a
                href={`/api/artifacts/${art.id}/download`}
                download={art.name}
                className="w-full py-2 rounded bg-neutral-950 text-white dark:bg-white dark:text-neutral-950 font-bold text-xs hover:bg-neutral-800 transition-colors flex items-center justify-center gap-2 shadow-xs"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Download Report</span>
              </a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
