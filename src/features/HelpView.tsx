import { BookOpen, Keyboard, ShieldCheck } from 'lucide-react';
import { CapabilityBadge } from '../design-system/StatusBadge';
import type { ActionDefinition } from '../types';

interface HelpViewProps {
  actions: ActionDefinition[];
}

export function HelpView({ actions }: HelpViewProps) {
  return (
    <section className="help-view" aria-labelledby="help-title">
      <header className="page-heading">
        <span className="eyebrow">Local control-plane reference</span>
        <h1 id="help-title">Help and trust model</h1>
        <p>Operational boundaries, keyboard behavior, and capability truth for every stable action.</p>
      </header>

      <div className="help-grid">
        <section className="help-panel">
          <div className="help-panel__title">
            <ShieldCheck aria-hidden="true" />
            <h2>Trust boundary</h2>
          </div>
          <ul className="help-list">
            <li>The server binds to <code>127.0.0.1</code> only.</li>
            <li>Live workspace handlers inspect repository state without changing source files.</li>
            <li>Git is invoked with bounded argument arrays; arbitrary shell commands are not accepted.</li>
            <li>Unavailable external writes stay disabled until their adapter and confirmation flow exist.</li>
          </ul>
        </section>

        <section className="help-panel">
          <div className="help-panel__title">
            <Keyboard aria-hidden="true" />
            <h2>Keyboard</h2>
          </div>
          <dl className="shortcut-list">
            <div><dt>Action search</dt><dd><kbd>⌘K</kbd> or <kbd>Ctrl K</kbd></dd></div>
            <div><dt>Close overlay</dt><dd><kbd>Esc</kbd></dd></div>
            <div><dt>Navigate</dt><dd><kbd>Tab</kbd> and <kbd>Enter</kbd></dd></div>
          </dl>
        </section>
      </div>

      <section className="help-panel help-panel--glossary" aria-labelledby="glossary-title">
        <div className="help-panel__title">
          <BookOpen aria-hidden="true" />
          <h2 id="glossary-title">Action glossary</h2>
          <span>{actions.length} registered</span>
        </div>
        <div className="glossary-list">
          {actions.map((action) => (
            <article className="glossary-row" key={action.id}>
              <div>
                <code>{action.id}</code>
                <strong>{action.title}</strong>
                <p>{action.purpose}</p>
                {!action.handlerAvailable && <small className="availability-note">{action.availabilityReason ?? 'Unavailable for the selected workspace.'}</small>}
              </div>
              <CapabilityBadge status={action.handlerStatus} />
            </article>
          ))}
        </div>
      </section>

      <section className="help-panel help-panel--glossary" aria-labelledby="state-glossary-title">
        <div className="help-panel__title"><BookOpen aria-hidden="true" /><h2 id="state-glossary-title">State glossary</h2></div>
        <dl className="shortcut-list">
          <div><dt>Ready</dt><dd>The local handler and its declared prerequisites are available.</dd></div>
          <div><dt>Missing prerequisite</dt><dd>The action is registered, but the selected workspace lacks a required repository capability.</dd></div>
          <div><dt>Unconfigured live</dt><dd>A network, provider, or external adapter is intentionally unavailable in this local session.</dd></div>
          <div><dt>Blocked vs failed</dt><dd>Blocked means the action could not safely start; failed means it started and reported an unsuccessful result. Cancelled means the user stopped it.</dd></div>
          <div><dt>Stale evidence</dt><dd>The repository changed after a review snapshot. Re-run the action before relying on its findings.</dd></div>
          <div><dt>AI preview</dt><dd>AI is optional. The preview shows bounded redacted context, destination, model, and digest before any provider request.</dd></div>
        </dl>
      </section>
    </section>
  );
}
