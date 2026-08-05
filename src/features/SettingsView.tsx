import { Gauge, KeyRound, RefreshCw, Save, ShieldCheck, Trash2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { AIUsageRecord, ProviderConfig, Settings } from '../types';

const DEFAULTS: Record<ProviderConfig['kind'], string> = {
  openai: 'https://api.openai.com/v1',
  anthropic: 'https://api.anthropic.com/v1',
  openai_compatible: 'http://127.0.0.1:11434/v1',
};
const DEFAULT_MODELS: Record<ProviderConfig['kind'], string> = {
  openai: 'gpt-5-mini',
  anthropic: 'claude-sonnet-4-20250514',
  openai_compatible: 'llama3.2',
};

export function SettingsView() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [kind, setKind] = useState<ProviderConfig['kind']>('openai');
  const [endpoint, setEndpoint] = useState(DEFAULTS.openai);
  const [model, setModel] = useState('gpt-5-mini');
  const [apiKey, setApiKey] = useState('');
  const [authMode, setAuthMode] = useState<ProviderConfig['authMode']>('api_key');
  const [isDefault, setIsDefault] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [revokingId, setRevokingId] = useState<string | null>(null);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [usage, setUsage] = useState<AIUsageRecord[]>([]);
  const [usageCursor, setUsageCursor] = useState<string | undefined>();
  const [usageLoading, setUsageLoading] = useState(false);
  const [dailyLimit, setDailyLimit] = useState(25);
  const [fallbackEnabled, setFallbackEnabled] = useState(true);

  const load = () => Promise.all([api.fetchSettings(), api.fetchAIUsage()]).then(([next, usagePage]) => {
    setSettings(next);
    setUsage(usagePage.items);
    setUsageCursor(usagePage.nextCursor);
    const defaultProvider = next.providers.find((provider) => provider.isDefault);
    if (defaultProvider) {
      setKind(defaultProvider.kind);
      setEndpoint(defaultProvider.endpoint);
      setModel(defaultProvider.model);
      setAuthMode(defaultProvider.authMode);
      setIsDefault(true);
    }
    setDailyLimit(next.aiDailyCallLimit);
    setFallbackEnabled(next.aiFallbackEnabled);
  }).catch((error: unknown) => {
    setMessage(error instanceof Error ? error.message : 'Settings could not be loaded.');
  });

  useEffect(() => { void load(); }, []);

  const loadMoreUsage = async () => {
    if (!usageCursor) return;
    setUsageLoading(true);
    try {
      const page = await api.fetchAIUsage(usageCursor);
      setUsage((current) => [...current, ...page.items]);
      setUsageCursor(page.nextCursor);
    } catch (error: unknown) {
      setMessage(error instanceof Error ? error.message : 'AI usage could not be loaded.');
    } finally {
      setUsageLoading(false);
    }
  };

  const providerId = kind.replace('_', '-');
  const saveAndTest = async () => {
    setBusy(true); setMessage('Checking provider with a minimal real request…');
    try {
      await api.saveProvider(providerId, { kind, endpoint, model, apiKey: apiKey || undefined, authMode, isDefault });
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

  const retest = async (id: string) => {
    setTestingId(id);
    setMessage('Testing the saved credential, endpoint, and model with a real request…');
    try {
      const validated = await api.validateProvider(id);
      setMessage(validated.statusMessage ?? validated.status);
      await load();
    } catch (error: unknown) {
      setMessage(error instanceof Error ? error.message : 'Provider validation failed.');
    } finally {
      setTestingId(null);
    }
  };

  const savePolicy = async () => {
    setBusy(true);
    try {
      const next = await api.patchSettings({
        aiDailyCallLimit: dailyLimit,
        aiFallbackEnabled: fallbackEnabled,
      });
      setSettings(next);
      setMessage('AI request policy saved locally.');
    } catch (error: unknown) {
      setMessage(error instanceof Error ? error.message : 'AI request policy could not be saved.');
    } finally {
      setBusy(false);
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
        <p>Deterministic review remains available without AI. Remote analysis receives a pack-specific, bounded, secret-redacted context only after its manifest is previewed.</p>
        <label className="action-input"><span>Provider</span><select value={kind} onChange={(event) => { const next = event.target.value as ProviderConfig['kind']; setKind(next); setEndpoint(DEFAULTS[next]); setModel(DEFAULT_MODELS[next]); if (next !== 'openai_compatible') setAuthMode('api_key'); }}><option value="openai">OpenAI</option><option value="anthropic">Anthropic</option><option value="openai_compatible">OpenAI-compatible</option></select></label>
        <label className="action-input"><span>Endpoint</span><input value={endpoint} onChange={(event) => setEndpoint(event.target.value)} /></label>
        <label className="action-input"><span>Model ID</span><input value={model} onChange={(event) => setModel(event.target.value)} /></label>
        <label className="action-input action-input--check"><span>Authentication</span><select value={authMode} onChange={(event) => setAuthMode(event.target.value as ProviderConfig['authMode'])}><option value="api_key">API key in Keychain</option><option value="none" disabled={kind !== 'openai_compatible'}>No key (loopback only)</option></select><small>Keyless mode is accepted only for localhost, 127.0.0.1, or ::1 OpenAI-compatible endpoints.</small></label>
        <label className="action-input action-input--check"><span>Default provider</span><input type="checkbox" checked={isDefault} onChange={(event) => setIsDefault(event.target.checked)} /><small>Use this provider first for optional AI requests. Saving a default clears the previous default.</small></label>
        <label className="action-input"><span>API key</span><input disabled={authMode === 'none'} type="password" autoComplete="new-password" value={apiKey} onChange={(event) => setApiKey(event.target.value)} placeholder={authMode === 'none' ? 'Not used for keyless mode' : 'Enter to save or replace'} /></label>
        <button className="button button--primary" disabled={busy || !model.trim()} onClick={() => void saveAndTest()}><Save aria-hidden="true" />{busy ? 'Checking…' : 'Save & test'}</button>
        {message && <p className="availability-note" role="status">{message}</p>}
      </section>

      <section className="evidence-panel provider-form">
        <div className="panel-heading"><div><span className="eyebrow">Rate and resilience</span><h2>AI request policy</h2></div><Gauge aria-hidden="true" /></div>
        <label className="action-input"><span>Daily provider-attempt limit</span><input min="1" max="1000" type="number" value={dailyLimit} onChange={(event) => setDailyLimit(Number(event.target.value))} /><small>Applies across actions on this machine. Cached validated findings do not consume the limit.</small></label>
        <label className="action-input action-input--check"><span>Connected-provider fallback</span><input type="checkbox" checked={fallbackEnabled} onChange={(event) => setFallbackEnabled(event.target.checked)} /><small>After bounded retries, try another already-connected provider. Every attempt is recorded.</small></label>
        <button className="button" disabled={busy || dailyLimit < 1 || dailyLimit > 1000} onClick={() => void savePolicy()}><Save aria-hidden="true" />Save AI policy</button>
      </section>

      <section className="recent-panel">
        <div className="panel-heading"><h2><ShieldCheck aria-hidden="true" /> Capability diagnostics</h2><span>{settings?.providers.length ?? 0}</span></div>
        <p className="availability-note">Connected records the latest successful real request; every action checks the provider again and records the actual outcome.</p>
        {!settings?.providers.length ? <p className="empty-state">No provider configured. Local deterministic review is ready.</p> : settings.providers.map((provider) => (
          <div className="job-row provider-row" key={provider.id}>
            <span><strong>{provider.kind}</strong><small className="mono">{provider.model} · {provider.endpoint}</small></span>
            <span className="mono">{provider.authMode === 'none' ? 'keyless · ' : ''}{provider.status.replaceAll('_', ' ')}</span>
            <span>{provider.validatedAt ? new Date(provider.validatedAt).toLocaleString() : 'Never tested'}</span>
            <span className="provider-actions"><button className="button button--quiet" disabled={testingId === provider.id || (provider.authMode === 'api_key' && !provider.hasCredential)} onClick={() => void retest(provider.id)}><RefreshCw aria-hidden="true" />{testingId === provider.id ? 'Testing…' : 'Test again'}</button><button className="button button--quiet provider-revoke" disabled={revokingId === provider.id || !provider.hasCredential} onClick={() => void remove(provider.id, provider.kind)}><Trash2 aria-hidden="true" />{revokingId === provider.id ? 'Revoking…' : 'Revoke key'}</button></span>
          </div>
        ))}
      </section>

      <section className="recent-panel">
        <div className="panel-heading"><h2>AI usage ledger</h2><span>{settings?.aiUsageSummary.calls ?? 0} calls</span></div>
        <dl className="job-facts usage-summary">
          <div><dt>Succeeded</dt><dd>{settings?.aiUsageSummary.succeeded ?? 0}</dd></div>
          <div><dt>Failed</dt><dd>{settings?.aiUsageSummary.failed ?? 0}</dd></div>
          <div><dt>Cache hits</dt><dd>{settings?.aiUsageSummary.cacheHits ?? 0}</dd></div>
          <div><dt>Estimated tokens</dt><dd>{((settings?.aiUsageSummary.estimatedInputTokens ?? 0) + (settings?.aiUsageSummary.estimatedOutputTokens ?? 0)).toLocaleString()}</dd></div>
        </dl>
        <p className="availability-note">Token counts are conservative estimates when providers do not expose usage. Monetary cost remains unknown because Review Studio has no trusted model-price source.</p>
        {usage.length === 0 ? <p className="empty-state">No AI action request has been recorded.</p> : <><p className="availability-note">Showing {usage.length} loaded receipts.</p><div className="job-list">{usage.map((record) => (
          <div className="job-row usage-row" key={record.id}>
            <span><strong>{record.actionId}</strong><small className="mono">{record.providerKind} · {record.model}</small></span>
            <span className="mono">{record.status.replaceAll('_', ' ')}</span>
            <span>{record.contextFiles} files · {record.contextBytes.toLocaleString()} B</span>
            <span>{(record.estimatedInputTokens + record.estimatedOutputTokens).toLocaleString()} est. tokens · {record.latencyMs} ms</span>
          </div>
        ))}</div>{usageCursor && <button className="button button--quiet" disabled={usageLoading} onClick={() => void loadMoreUsage()}>{usageLoading ? 'Loading…' : 'Load more receipts'}</button>}</>}
      </section>
    </div>
  );
}
