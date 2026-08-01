import { Search, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { CapabilityBadge } from '../design-system/StatusBadge';
import type { ActionDefinition } from '../types';

interface QuickActionDialogProps {
  actions: ActionDefinition[];
  open: boolean;
  onClose: () => void;
  onRun: (actionId: string) => void;
}

export function QuickActionDialog({ actions, open, onClose, onRun }: QuickActionDialogProps) {
  const [query, setQuery] = useState('');
  useEffect(() => {
    if (!open) setQuery('');
  }, [open]);

  if (!open) return null;
  const search = query.trim().toLowerCase();
  const filtered = actions.filter((action) =>
    !search || [action.id, action.title, action.purpose].some((value) => value.toLowerCase().includes(search)),
  );

  return (
    <div className="dialog-backdrop" role="presentation" onMouseDown={onClose}>
      <section
        className="quick-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="quick-dialog-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <header>
          <div>
            <span className="eyebrow">Stable action registry</span>
            <h2 id="quick-dialog-title">Find an action</h2>
          </div>
          <button className="icon-button" onClick={onClose} aria-label="Close action search"><X /></button>
        </header>
        <label className="search-field">
          <Search aria-hidden="true" />
          <span className="sr-only">Search actions</span>
          <input autoFocus value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search title or action ID" />
        </label>
        <div className="quick-dialog__results">
          {filtered.map((action) => (
            <button
              key={action.id}
              disabled={!action.handlerAvailable}
              onClick={() => {
                onRun(action.id);
                onClose();
              }}
            >
              <span><strong>{action.title}</strong><small className="mono">{action.id}</small></span>
              <CapabilityBadge status={action.handlerStatus} />
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
