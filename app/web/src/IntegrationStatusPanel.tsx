import { useEffect, useRef, useState } from "react";
import { ApiClient, ApiError } from "../../ui/api";
import type {
  IntegrationCapabilitiesResult,
  IntegrationStatus,
  IntegrationVerificationResult,
  PilotQualificationResult,
} from "../../ui/api";
import { contextKey } from "../../ui/domain";
import type { OperationContext } from "../../ui/domain";
import { StateView } from "../../ui/components";
import { formatDashboardTimestamp } from "../../ui/dashboard";
import {
  integrationConfigLabel,
  integrationSyncClass,
  integrationSyncLabel,
} from "../../ui/integration";

export function IntegrationStatusPanel({
  active,
  api,
  connected,
  initial,
}: {
  active: OperationContext | null;
  api: ApiClient;
  connected: boolean;
  initial: IntegrationStatus | null;
}) {
  const [status, setStatus] = useState<IntegrationStatus | null>(initial);
  const [capabilities, setCapabilities] =
    useState<IntegrationCapabilitiesResult | null>(null);
  const [verifications, setVerifications] =
    useState<IntegrationVerificationResult[]>([]);
  const [pilotResult, setPilotResult] =
    useState<PilotQualificationResult | null>(null);
  const [checks, setChecks] = useState({
    isolationVerified: false,
    accessDenialVerified: false,
    secretRedactionVerified: false,
    auditVerified: false,
    restoreVerified: false,
    externalActionsUnknown: false,
  });
  const [pilotEvidenceRefs, setPilotEvidenceRefs] = useState("");
  const [state, setState] = useState<
    "idle" | "loading" | "saving" | "error" | "stale" | "forbidden"
  >("idle");
  const [message, setMessage] = useState("");
  const resultRef = useRef<HTMLDivElement | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const requestRef = useRef(0);
  const loadedRef = useRef(false);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : "";
  const canApprove = Boolean(
    connected &&
    active &&
    (active.permission === "approve" || active.permission === "admin"),
  );

  async function load() {
    if (!active || !connected) return;
    const requestId = ++requestRef.current;
    setState("loading");
    setMessage("");
    try {
      const [next, caps] = await Promise.all([
        api.integrationStatus(active),
        api.integrationCapabilities(active).catch(() => null),
      ]);
      if (requestId !== requestRef.current) return;
      loadedRef.current = true;
      setStatus(next);
      if (caps) setCapabilities(caps);
      setState("idle");
    } catch (error) {
      if (requestId !== requestRef.current) return;
      const apiError = error instanceof ApiError ? error : null;
      setState(
        apiError?.status === 403 ? "forbidden" : status ? "stale" : "error",
      );
      setMessage(
        apiError?.message ??
          "Não foi possível atualizar o estado das integrações.",
      );
    }
  }
  async function qualifyPilot(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canApprove) return;
    const refs = pilotEvidenceRefs
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
    if (!refs.length) {
      setState("error");
      setMessage(
        "Informe ao menos uma referência de evidência para qualificar o piloto.",
      );
      return;
    }
    setState("saving");
    setMessage("Validando qualificação do piloto…");
    try {
      const result = await api.qualifyPilot(active, {
        ...checks,
        evidenceRefs: refs,
      });
      setPilotResult(result);
      setState("idle");
      setMessage(`Qualificação registrada: ${result.status}.`);
    } catch (error) {
      setState(
        error instanceof ApiError && error.status === 403
          ? "forbidden"
          : "error",
      );
      setMessage(
        error instanceof ApiError
          ? error.message
          : "Não foi possível validar o piloto.",
      );
    }
  }
  async function verifyIntegration(provider: 'amazon_sp_api' | 'amazon_sp_api_catalog' | 'amazon_sp_api_pricing' | 'amazon_sp_api_reports' | 'amazon_ads_api' = 'amazon_sp_api') {
    if (!active || !connected) return;
    setState("saving");
    setMessage(`Verificando ${provider} em modo somente leitura…`);
    try {
      const result = await api.verifyIntegration(active, provider);
      setVerifications((current) => [...current.filter((item) => item.provider !== result.provider), result]);
      setState("idle");
    } catch (error) {
      setState(
        error instanceof ApiError && error.status === 403
          ? "forbidden"
          : "error",
      );
      setMessage(
        error instanceof ApiError
          ? error.message
          : "Não foi possível verificar a conexão Amazon.",
      );
    }
  }
  useEffect(() => {
    requestRef.current += 1;
    loadedRef.current = false;
    setStatus(null);
    setCapabilities(null);
    setVerifications([]);
    setPilotResult(null);
    setState("idle");
    setMessage("");
    if (!connected && wasConnectedRef.current) offlineRef.current?.focus();
    wasConnectedRef.current = connected;
  }, [scopeKey, connected]);
  useEffect(() => {
    if (connected && initial) setStatus(initial);
    if (connected && active) {
      void api
        .integrationCapabilities(active)
        .then(setCapabilities)
        .catch(() => undefined);
    }
  }, [connected, initial, scopeKey]);
  useEffect(() => {
    if (loadedRef.current && state === "idle" && status)
      resultRef.current?.focus();
  }, [state, status]);
  useEffect(() => {
    if (state === "error" || state === "stale" || state === "forbidden")
      messageRef.current?.focus();
  }, [state]);
  const syncStatus = status?.amazon.syncStatus ?? "not_started";
  return (
    <section
      className="panel integration-panel"
      aria-busy={state === "loading" || state === "saving"}
    >
      <div className="panel-heading">
        <div>
          <h2>Estado das integrações</h2>
          <p className="muted">
            Configuração e matriz de capacidades retornadas pelo servidor.
          </p>
        </div>
        <div className="button-row">
          <button
            className="button button-subtle"
            onClick={() => void load()}
            disabled={!connected || state === "loading" || state === "saving"}
          >
            {state === "loading" ? "Atualizando…" : "Atualizar estado"}
          </button>
          <button
            className="button button-subtle"
            onClick={() => void verifyIntegration()}
            disabled={!connected || state === "loading" || state === "saving"}
          >
            Testar Listings (leitura)
          </button>
          {connected && ([['amazon_sp_api_catalog', 'Testar Catalog'], ['amazon_sp_api_pricing', 'Testar Pricing'], ['amazon_sp_api_reports', 'Testar Reports'], ['amazon_ads_api', 'Testar Ads']] as const).map(([provider, label]) => <button key={provider} className="button button-subtle" onClick={() => void verifyIntegration(provider)} disabled={state === "loading" || state === "saving"}>{label}</button>)}
        </div>
      </div>
      {!connected ? (
        <div ref={offlineRef} tabIndex={-1}>
          <StateView state="empty">
            Conecte uma chave de acesso para consultar integrações.
          </StateView>
        </div>
      ) : state === "forbidden" ? (
        <div ref={messageRef} tabIndex={-1}>
          <StateView state="forbidden">
            O servidor não autorizou consultar integrações neste contexto.
          </StateView>
        </div>
      ) : state === "error" ? (
        <div ref={messageRef} tabIndex={-1}>
          <StateView state="error" onRetry={() => void load()}>
            {message}
          </StateView>
        </div>
      ) : (
        <>
          {state === "stale" && (
            <div ref={messageRef} tabIndex={-1}>
              <StateView state="stale">
                <span>
                  {message || "O estado exibido pode estar desatualizado."}
                </span>
                <button
                  className="button button-subtle"
                  onClick={() => void load()}
                >
                  Atualizar estado
                </button>
              </StateView>
            </div>
          )}
          {!status ? (
            <StateView state="empty">
              O estado das integrações ainda não foi retornado.
            </StateView>
          ) : (
            <div
              ref={resultRef}
              tabIndex={-1}
              className="integration-grid"
              aria-live="polite"
              aria-label="Estado das integrações"
            >
              <div>
                <strong>Amazon</strong>
                <span
                  className={`status-chip ${status.amazon.configured ? "status-pending" : "status-empty"}`}
                >
                  {integrationConfigLabel(
                    status.amazon.configured,
                    status.amazon.mode,
                  )}
                </span>
                <span
                  className={`status-chip ${integrationSyncClass(syncStatus)}`}
                >
                  {integrationSyncLabel(syncStatus)}
                </span>
                <small>
                  Listings Write: {status.amazon.writeMode}
                  {status.amazon.writeBlockers.length
                    ? ` · bloqueios: ${status.amazon.writeBlockers.join(", ")}`
                    : ""}
                </small>
                <small>
                  Registros processados: {status.amazon.itemsSeen}
                  {status.amazon.hasMore ? " · há mais registros" : ""}
                </small>
                <small>
                  {status.amazon.lastImportAt
                    ? `Última importação: ${formatDashboardTimestamp(status.amazon.lastImportAt)}`
                    : "Nenhuma importação registrada"}
                </small>
                {status.amazon.lastErrorCode && (
                  <small>Último erro: {status.amazon.lastErrorCode}</small>
                )}
              </div>
              <div>
                <strong>Assistente</strong>
                <span
                  className={`status-chip ${status.openai.configured ? "status-pending" : "status-empty"}`}
                >
                  {status.openai.configured ? "Configurado" : "Não configurado"}
                </span>
                <small>A confirmação ocorre ao usar o assistente</small>
              </div>
              <div>
                <strong>Dados</strong>
                <span
                  className={`status-chip ${status.database.connected ? "status-pending" : "status-error"}`}
                >
                  {status.database.connected
                    ? "Conexão informada"
                    : "Indisponível"}
                </span>
                <small>O estado foi retornado pelo sistema</small>
              </div>
            </div>
          )}
          {verifications.map((verification) => <div key={verification.provider} className={`state ${verification.status === "verified" || verification.status === "waiting_data" ? "state-pending" : "state-error"}`} role="status"><strong>{verification.provider}:</strong> {verification.status}{verification.errorCode ? ` · ${verification.errorCode}` : ""}{verification.httpStatus ? ` · HTTP ${verification.httpStatus}` : ""}{verification.itemsSeen ? ` · ${verification.itemsSeen} itens lidos` : ""}{verification.evidenceId ? ` · evidência ${verification.evidenceId}` : ""}</div>)}
          {capabilities && (
            <div className="stack" style={{ marginTop: 16 }}>
              <h3>Matriz de capacidades</h3>
              <ul className="queue-list">
                {capabilities.items.map((cap) => (
                  <li key={cap.id}>
                    <span>
                      <strong>{cap.id}</strong> ({cap.provider} ·{" "}
                      {cap.objectType})<br />
                      <span className="muted">
                        Leitura: {cap.readMode} · Escrita: {cap.writeMode} ·
                        Verificação: {cap.verificationMode}
                        {cap.alternative
                          ? ` · Alternativa: ${cap.alternative}`
                          : ""}
                      </span>
                      {cap.limitations.length > 0 && (
                        <>
                          <br />
                          <small>
                            Limitações: {cap.limitations.join(", ")}
                          </small>
                        </>
                      )}
                    </span>
                    <span
                      className={`status-chip ${cap.configured ? "status-pending" : "status-empty"}`}
                    >
                      {cap.configured ? "Configurada" : "Indisponível"}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {canApprove && (
            <form
              className="form-grid"
              style={{ marginTop: 16 }}
              onSubmit={(e) => void qualifyPilot(e)}
            >
              <h3>Gate de qualificação do piloto</h3>
              <div className="two-column">
                <label className="inline-check">
                  <input
                    type="checkbox"
                    checked={checks.isolationVerified}
                    onChange={(e) =>
                      setChecks((c) => ({
                        ...c,
                        isolationVerified: e.target.checked,
                      }))
                    }
                  />{" "}
                  Isolamento multi-tenant verificado
                </label>
                <label className="inline-check">
                  <input
                    type="checkbox"
                    checked={checks.accessDenialVerified}
                    onChange={(e) =>
                      setChecks((c) => ({
                        ...c,
                        accessDenialVerified: e.target.checked,
                      }))
                    }
                  />{" "}
                  Negação de acesso verificada
                </label>
                <label className="inline-check">
                  <input
                    type="checkbox"
                    checked={checks.secretRedactionVerified}
                    onChange={(e) =>
                      setChecks((c) => ({
                        ...c,
                        secretRedactionVerified: e.target.checked,
                      }))
                    }
                  />{" "}
                  Redação de segredos verificada
                </label>
                <label className="inline-check">
                  <input
                    type="checkbox"
                    checked={checks.auditVerified}
                    onChange={(e) =>
                      setChecks((c) => ({
                        ...c,
                        auditVerified: e.target.checked,
                      }))
                    }
                  />{" "}
                  Auditoria verificada
                </label>
                <label className="inline-check">
                  <input
                    type="checkbox"
                    checked={checks.restoreVerified}
                    onChange={(e) =>
                      setChecks((c) => ({
                        ...c,
                        restoreVerified: e.target.checked,
                      }))
                    }
                  />{" "}
                  Backup e restore verificados
                </label>
                <label className="inline-check">
                  <input
                    type="checkbox"
                    checked={checks.externalActionsUnknown}
                    onChange={(e) =>
                      setChecks((c) => ({
                        ...c,
                        externalActionsUnknown: e.target.checked,
                      }))
                    }
                  />{" "}
                  Ações externas incertas/pendentes
                </label>
              </div>
              <label>
                Evidências de verificação (IDs separados por vírgula)
                <input
                  value={pilotEvidenceRefs}
                  onChange={(e) => setPilotEvidenceRefs(e.target.value)}
                  placeholder="ex.: ev-audit-1, ev-restore-1"
                  required
                />
              </label>
              <button
                className="button button-primary"
                disabled={state === "saving" || !pilotEvidenceRefs.trim()}
              >
                {state === "saving"
                  ? "Validando…"
                  : "Avaliar qualificação do piloto"}
              </button>
            </form>
          )}
          {pilotResult && (
            <div className="state state-pending" style={{ marginTop: 12 }}>
              <strong>Status do piloto:</strong> {pilotResult.status} ·
              qualificado: {pilotResult.qualified ? "sim" : "não"}
              {pilotResult.blockers.length > 0
                ? ` · bloqueios: ${pilotResult.blockers.join(", ")}`
                : ""}
            </div>
          )}
          {message && state === "idle" && (
            <p className="connection-notice" role="status">
              {message}
            </p>
          )}
        </>
      )}
    </section>
  );
}
