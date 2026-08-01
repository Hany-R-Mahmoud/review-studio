import { KeyRound, Save, ShieldCheck, Trash2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { ProviderConfig, Settings } from '../types';

const DEFAULTS: Record<ProviderConfig['kind'], string> = {
  openai: 'https://api.openai.com/v1',
  anthropic: 'https://api.anthropic.com/v1',
  openai_compatible: 'http://127.0.0.1:11434/v1',
};

export function SettingsView() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [kind, setKind] = useState<ProviderConfig['kind']>('openai');
  const [endpoint, setEndpoint] = useState(DEFAULTS.openai);
  const [model, setModel] = useState('gpt-5-mini');
  const [apiKey, setApiKey] = useState('');
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [revokingId, setRevokingId] = useState<string | null>(null);

  const load = () => api.fetchSettings().then(setSettings).catch((error: unknown) => {
    setMessage(error instanceof Error ? error.message : 'Settings could not be loaded.');
  });

  useEffect(() => { void load(); }, []);

  const providerId = kind.replace('_', '-');
  const saveAndTest = async () => {
    setBusy(true); setMessage('Checking provider with a minimal real request…');
    try {
      await api.saveProvider(providerId, { kind, endpoint, model, apiKey: apiKey || undefined, isDefault: true });
      const validated = await api.validateProvider(providerId);
      setApiKey(''); setMessage(validated.statusMessage ?? validated.status); await load();
    } catch (error: unknown) {
      setMessage(error instanceof Error ? error.message : 'Provider validation failed.');
    } finally { setBusy(false); }
  };

  const remove = async (id: string, kind: string) => {
    if (!window.confirm(`Revoke the ${kind} API key from this machine?`)) return;
    setRevokingId(id);
    try {
      await api.deleteProviderCredential(id);
      setMessage('API key revoked and removed from this machine’s Keychain.');
      await load();
    } catch (error: unknown) {
      setMessage(error instanceof Error ? error.message : 'API key could not be revoked.');
    } finally {
      setRevokingId(null);
    }
  };

  return (
    <div className="overview-stack settings-view">
      <header className="pack-header">
        <span className="eyebrow">Private local configuration</span>
        <h1>Settings</h1>
        <p>Keys are write-only and stored in macOS Keychain. They never return to this browser.</p>
      </header>

      <section className="evidence-panel">
        <div className="panel-heading"><h2>Local runtime</h2></div>
        <dl className="job-facts">
          <div><dt>Artifact storage</dt><dd className="mono">{settings?.storagePath ?? 'Loading…'}</dd></div>
          <div><dt>Concurrency</dt><dd>{settings?.concurrencyLimit ?? '—'} jobs</dd></div>
        </dl>
      </section>

      <section className="evidence-panel provider-form">
        <div className="panel-heading"><div><span className="eyebrow">Optional enhancement</span><h2>AI provider</h2></div><KeyRound aria-hidden="true" /></div>
        <p>Deterministic review remains available without AI. Remote analysis receives only bounded, secret-redacted diff context.</p>
        <label className="action-input"><span>Provider</span><select value={kind} onChange={(event) => { const next = event.target.value as ProviderConfig['kind']; setKind(next); setEndpoint(DEFAULTS[next]); }}><option value="openai">OpenAI</option><option value="anthropic">Anthropic</option><option value="openai_compatible">OpenAI-compatible</option></select></label>
        <label className="action-input"><span>Endpoint</span><input value={endpoint} onChange={(event) => setEndpoint(event.target.value)} /></label>
        <label className="action-input"><span>Model ID</span><input value={model} onChange={(event) => setModel(event.target.value)} /></label>
        <label className="action-input"><span>API key</span><input type="password" autoComplete="new-password" value={apiKey} onChange={(event) => setApiKey(event.target.value)} placeholder="Enter to save or replace" /></label>
        <button className="button button--primary" disabled={busy || !model.trim()} onClick={() => void saveAndTest()}><Save aria-hidden="true" />{busy ? 'Checking…' : 'Save & test'}</button>
        {message && <p className="availability-note" role="status">{message}</p>}
      </section>

      <section className="recent-panel">
        <div className="panel-heading"><h2><ShieldCheck aria-hidden="true" /> Capability diagnostics</h2><span>{settings?.providers.length ?? 0}</span></div>
        {!settings?.providers.length ? <p className="empty-state">No provider configured. Local deterministic review is ready.</p> : settings.providers.map((provider) => (
          <div className="job-row provider-row" key={provider.id}>
            <span><strong>{provider.kind}</strong><small className="mono">{provider.model} · {provider.endpoint}</small></span>
            <span className="mono">{provider.status.replaceAll('_', ' ')}</span>
            <span>{provider.validatedAt ? new Date(provider.validatedAt).toLocaleString() : 'Never tested'}</span>
            <button className="button button--quiet provider-revoke" disabled={revokingId === provider.id || !provider.hasCredential} onClick={() => void remove(provider.id, provider.kind)}><Trash2 aria-hidden="true" />{revokingId === provider.id ? 'Revoking…' : 'Revoke key'}</button>
          </div>
        ))}
      </section>
    </div>
  );
}
