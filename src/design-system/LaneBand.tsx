import React from 'react';

interface LaneBandProps {
  laneNumber: number;
  laneName: string;
  laneKey: 'change_intelligence' | 'quality_evidence' | 'maintainability' | 'protection_ops' | 'readiness';
  question: string;
  badge?: React.ReactNode;
  children?: React.ReactNode;
}

export const LaneBand: React.FC<LaneBandProps> = ({
  laneNumber,
  laneName,
  laneKey,
  question,
  badge,
  children,
}) => {
  const getBorderColor = () => {
    switch (laneKey) {
      case 'change_intelligence':
        return 'border-l-4 border-l-purple-500 bg-neutral-100 dark:bg-[#0D1117]';
      case 'quality_evidence':
        return 'border-l-4 border-l-blue-500 bg-neutral-100 dark:bg-[#0D1117]';
      case 'maintainability':
        return 'border-l-4 border-l-pink-500 bg-neutral-100 dark:bg-[#0D1117]';
      case 'protection_ops':
        return 'border-l-4 border-l-orange-500 bg-neutral-100 dark:bg-[#0D1117]';
      case 'readiness':
        return 'border-l-4 border-l-emerald-500 bg-neutral-100 dark:bg-[#0D1117]';
    }
  };

  const getPillColor = () => {
    switch (laneKey) {
      case 'change_intelligence':
        return 'bg-purple-600 text-white';
      case 'quality_evidence':
        return 'bg-blue-600 text-white';
      case 'maintainability':
        return 'bg-pink-600 text-white';
      case 'protection_ops':
        return 'bg-orange-600 text-white';
      case 'readiness':
        return 'bg-emerald-600 text-white';
    }
  };

  return (
    <div className={`p-4 rounded-r-lg border-y border-r border-neutral-300 dark:border-[#30363D] ${getBorderColor()} mb-5 transition-all`}>
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase ${getPillColor()}`}>
              LANE {laneNumber}
            </span>
            <span className="font-mono font-bold text-[11px] tracking-wider uppercase text-neutral-600 dark:text-gray-400">
              {laneName}
            </span>
            {badge}
          </div>
          <h2 className="text-base font-bold text-neutral-900 dark:text-gray-200 font-sans">
            {question}
          </h2>
        </div>
      </div>
      {children && <div className="mt-3">{children}</div>}
    </div>
  );
};
