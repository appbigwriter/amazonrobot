import { useEffect, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';

export function AccountHealthPanel({ active, api, connected }: { active: OperationContext | null; api: ApiClient; connected: boolean }) {
  const [accessGranted, setAccessGranted] = useState(false);
  const [healthResult, setHealthResult] = useState<Record<string, unknown> | null>(null);
  const [program, setProgram] = useState('brand_registry');
  const [need, setNeed] = useState('Proteção editorial de catálogo');
  const [availability, setAvailability] = useState<'available' | 'unavailable' | 'unknown'>('unknown');
  const [eligibility, setEligibility] = useState<'confirmed' | 'pending' | 'not_eligible' | 'unknown'>('unknown');
  const [supportBody, setSupportBody] = useState('');
  const [programResult, setProgramResult] = useState<Record<string, unknown> | null>(null);
  const [status, setStatus] = useState<'idle' | 'saving' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));
  const scopeKey = active ? contextKey(active) : '';

  useEffect(() => {
    setHealthResult(null);
    setProgramResult(null);
    setMessage('');
    setStatus('idle');
  }, [scopeKey, connected]);

  async function runHealth(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canOperate) return;
    setStatus('saving');
    try {
      const res = await api.assessAccountHealth(active, { observedAt: new Date().toISOString(), access: accessGranted, notices: [] });
      setHealthResult(res);
      setStatus('idle');
      setMessage(`Saúde da conta avaliada: ${String(res.status ?? 'recorded')} (sem envio externo).`);
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao avaliar saúde da conta.');
    }
  }

  async function runProgram(e: React.FormEvent) {
    e.preventDefault();
    if (!active || !canOperate) return;
    setStatus('saving');
    try {
      const res = await api.assessProgramAndSupport(active, {
        assessmentId: `prog-${Date.now()}`,
        program,
        need,
        availability,
        eligibility,
        evidenceRefs: ['ev-program-check'],
        supportRecipient: supportBody.trim() ? 'seller-central-support' : null,
        supportChannel: supportBody.trim() ? 'manual_dossier' : null,
        supportBody: supportBody.trim() || null,
      });
      setProgramResult(res);
      setStatus('idle');
      setMessage('Avaliação de programa/dossiê de suporte registrada; nenhum chamado externo foi disparado.');
    } catch (error) {
      setStatus('error');
      setMessage(error instanceof ApiError ? error.message : 'Falha ao avaliar programa ou suporte.');
    }
  }

  return (
    <section className="panel" aria-busy={status === 'saving'}>
      <div className="panel-heading">
        <div>
          <h2>Saúde da conta, programas e dossiê de suporte</h2>
          <p className="muted">Avaliação somente leitura/revisão (SPEC-27 e SPEC-38). Ausência de avisos nunca afirma conta saudável e nenhum chamado externo é enviado automaticamente.</p>
        </div>
        <span className="status-chip status-empty">Canal externo bloqueado</span>
      </div>
      {!connected ? <StateView state="empty">Conecte uma chave de acesso para avaliar saúde da conta e programas.</StateView> : (
        <div className="stack">
          <form className="panel form-grid" onSubmit={(e) => void runHealth(e)}>
            <h3>Inventário de Saúde da Conta (SPEC-27)</h3>
            <label className="inline-check">
              <input type="checkbox" checked={accessGranted} onChange={(e) => setAccessGranted(e.target.checked)} />
              Acesso verificado aos avisos/violações da conta
            </label>
            <button className="button button-primary" disabled={!canOperate || status === 'saving'}>Avaliar saúde da conta</button>
            {healthResult && <pre className="dossier-json">{JSON.stringify(healthResult, null, 2)}</pre>}
          </form>

          <form className="panel form-grid" onSubmit={(e) => void runProgram(e)}>
            <h3>Elegibilidade de Programa &amp; Rascunho de Suporte (SPEC-38)</h3>
            <div className="two-column">
              <label>Programa<input value={program} onChange={(e) => setProgram(e.target.value)} required /></label>
              <label>Necessidade<input value={need} onChange={(e) => setNeed(e.target.value)} required /></label>
              <label>Disponibilidade regional<select value={availability} onChange={(e) => setAvailability(e.target.value as typeof availability)}><option value="unknown">Desconhecida</option><option value="available">Disponível</option><option value="unavailable">Indisponível</option></select></label>
              <label>Elegibilidade<select value={eligibility} onChange={(e) => setEligibility(e.target.value as typeof eligibility)}><option value="unknown">Desconhecida</option><option value="confirmed">Confirmada</option><option value="pending">Pendente</option><option value="not_eligible">Não elegível</option></select></label>
            </div>
            <label>Rascunho de dossiê para suporte Seller Central (opcional, não envia)<textarea rows={2} value={supportBody} onChange={(e) => setSupportBody(e.target.value)} /></label>
            <button className="button button-subtle" disabled={!canOperate || status === 'saving'}>Avaliar programa / preparar dossiê</button>
            {programResult && <pre className="dossier-json">{JSON.stringify(programResult, null, 2)}</pre>}
          </form>
          {message && <p className={`connection-notice ${status === 'error' ? 'error-text' : ''}`} role={status === 'error' ? 'alert' : 'status'}>{message}</p>}
        </div>
      )}
    </section>
  );
}
