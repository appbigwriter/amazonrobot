import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ConversationResult } from '../../ui/api';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function OrchestratorDrawer({
  open,
  onClose,
  active,
  api,
  connected,
  demoEnabled,
}: {
  open: boolean;
  onClose: () => void;
  active: OperationContext | null;
  api: ApiClient;
  connected: boolean;
  demoEnabled: boolean;
}) {
  const [text, setText] = useState('');
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState<ConversationResult | null>(null);
  const [sessions, setSessions] = useState<Array<Record<string, unknown>>>([]);

  useEffect(() => {
    if (!open || !active || !connected) return;
    void api
      .orchestratorSessions(active)
      .then((items) => setSessions(items))
      .catch(() => undefined);
  }, [open, active, connected, api]);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        onClose();
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  async function send(event: React.FormEvent) {
    event.preventDefault();
    const message = text.trim();
    if (!message || !active) return;
    if (!connected) {
      setResult({ status: 'not_sent', message: demoEnabled ? 'Modo demonstração ativo: pergunta não enviada.' : 'Sem conexão.' });
      return;
    }
    setSending(true);
    try {
      const next = await api.conversation(active, message, crypto.randomUUID());
      setResult(next);
      setText('');
      const updated = await api.orchestratorSessions(active).catch(() => []);
      if (updated.length) setSessions(updated);
    } catch (error) {
      setResult({ status: 'error', message: error instanceof ApiError ? error.message : 'Falha ao consultar Orquestrador.' });
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="drawer-backdrop" role="presentation" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <aside className="orchestrator-drawer" role="dialog" aria-modal="true" aria-label="Assistente Orquestrador">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">SPEC-23 · Orquestrador Persistente</span>
            <h2>Orquestrador contextual</h2>
          </div>
          <button type="button" className="icon-button" aria-label="Fechar painel do Orquestrador" onClick={onClose}>
            ×
          </button>
        </div>
        <p className="muted">
          {active ? `${active.accountName} · ${active.marketplaceName}` : 'Selecione um contexto ativo'}
        </p>
        <form className="form-grid" onSubmit={(e) => void send(e)}>
          <label htmlFor="drawer-orchestrator-input">Pergunta ou ordem contextual</label>
          <textarea
            id="drawer-orchestrator-input"
            rows={3}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Ex.: avaliar queda de margem e ads no catálogo"
            disabled={!active || sending}
          />
          <button className="button button-primary" disabled={!active || sending || !text.trim()}>
            {sending ? 'Planejando…' : 'Enviar ao Orquestrador'}
          </button>
        </form>
        {result && (
          <div className={`state ${result.status === 'error' ? 'state-error' : 'state-pending'}`} role="status">
            <strong>{result.status}:</strong> {result.message}
            {result.caseId ? ` (Caso ${result.caseId})` : ''}
            {result.agentJobs?.length ? (
              <div className="muted" style={{ marginTop: 8 }}>
                {result.agentJobs.length} tarefa(s) despachada(s) para a fila persistente: {result.agentJobs.map((job) => `${job.specialty} (${job.status})`).join(', ')}.
              </div>
            ) : null}
          </div>
        )}
        <div>
          <h3>Sessões e planos persistidos ({sessions.length})</h3>
          {!connected ? (
            <StateView state="empty">Conecte uma chave para ver sessões salvas no PostgreSQL.</StateView>
          ) : sessions.length === 0 ? (
            <p className="muted">Nenhuma sessão persistida neste contexto ainda.</p>
          ) : (
            <ul className="queue-list">
              {sessions.slice(0, 6).map((s) => (
                <li key={String(s.id)}>
                  <span>
                    <strong>{String(s.objective)}</strong>
                    <br />
                    <span className="muted">intent {String(s.intent)} · status {String(s.status)}</span>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </aside>
    </div>
  );
}
