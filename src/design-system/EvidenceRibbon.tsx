import React from 'react';
import { FileCode, Eye, AlertTriangle, ShieldCheck, FileCheck } from 'lucide-react';

export interface EvidenceRibbonStep {
  label: string;
  detail: string;
  type: 'source' | 'observation' | 'finding' | 'verification' | 'decision';
}

interface EvidenceRibbonProps {
  steps: EvidenceRibbonStep[];
  activeStepIndex?: number;
  onStepClick?: (index: number) => void;
  direction?: 'horizontal' | 'vertical';
}

export const EvidenceRibbon: React.FC<EvidenceRibbonProps> = ({
  steps,
  activeStepIndex = 0,
  onStepClick,
  direction = 'horizontal',
}) => {
  const getIcon = (type: EvidenceRibbonStep['type']) => {
    switch (type) {
      case 'source':
        return <FileCode className="w-4 h-4 text-purple-600 dark:text-purple-400" />;
      case 'observation':
        return <Eye className="w-4 h-4 text-blue-600 dark:text-blue-400" />;
      case 'finding':
        return <AlertTriangle className="w-4 h-4 text-orange-600 dark:text-orange-400" />;
      case 'verification':
        return <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />;
      case 'decision':
        return <FileCheck className="w-4 h-4 text-pink-600 dark:text-pink-400" />;
    }
  };

  if (direction === 'vertical') {
    return (
      <div className="flex flex-col space-y-3 py-2">
        {steps.map((step, idx) => {
          const isActive = idx === activeStepIndex;
          return (
            <div
              key={idx}
              onClick={() => onStepClick && onStepClick(idx)}
              className={`flex items-start gap-3 p-3 rounded-md border text-sm transition-all cursor-pointer ${
                isActive
                  ? 'bg-neutral-900 text-white dark:bg-neutral-100 dark:text-neutral-900 border-neutral-900 dark:border-neutral-100 shadow-sm'
                  : 'bg-white dark:bg-neutral-900 text-neutral-800 dark:text-neutral-200 border-neutral-200 dark:border-neutral-800 hover:border-neutral-400'
              }`}
            >
              <div className="mt-0.5">{getIcon(step.type)}</div>
              <div>
                <div className="font-medium text-xs uppercase tracking-wider opacity-70 mb-0.5">
                  Step {idx + 1}: {step.label}
                </div>
                <div className="font-semibold text-sm">{step.detail}</div>
              </div>
            </div>
          );
        })}
      </div>
    );
  }

  return (
    <div className="w-full overflow-x-auto py-2">
      <div className="flex items-center min-w-max space-x-2">
        {steps.map((step, idx) => {
          const isActive = idx === activeStepIndex;
          return (
            <React.Fragment key={idx}>
              <button
                type="button"
                onClick={() => onStepClick && onStepClick(idx)}
                className={`flex items-center gap-2 px-3 py-2 rounded border text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-neutral-950 text-white dark:bg-white dark:text-neutral-950 border-neutral-950 dark:border-white shadow-sm ring-2 ring-neutral-400/30'
                    : 'bg-neutral-50 dark:bg-neutral-900 text-neutral-700 dark:text-neutral-300 border-neutral-200 dark:border-neutral-800 hover:border-neutral-400'
                }`}
              >
                {getIcon(step.type)}
                <div className="text-left">
                  <span className="opacity-60 font-mono uppercase text-[10px] block leading-tight">
                    {step.label}
                  </span>
                  <span className="font-semibold text-xs leading-tight truncate max-w-[140px] block">
                    {step.detail}
                  </span>
                </div>
              </button>
              {idx < steps.length - 1 && (
                <div className="text-neutral-300 dark:text-neutral-700 text-sm px-1">→</div>
              )}
            </React.Fragment>
          );
        })}
      </div>
    </div>
  );
};
