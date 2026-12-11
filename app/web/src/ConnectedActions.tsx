import { useCallback, useEffect, useRef, useState } from "react";
import { ApiClient, ApiError } from "../../ui/api";
import type {
  ApiTask,
  ConversationResult,
  DiagnosticResult,
  OperationalData,
  ProductDossier,
} from "../../ui/api";
import type { OperationContext, ProductRow } from "../../ui/domain";
import {
  ContextSelector,
  DataTable,
  EvidenceViewer,
  StateView,
} from "../../ui/components";
import { contextKey } from "../../ui/domain";
import { contextNoticeLive, contextNoticeRole } from "../../ui/context";

type ProductDraft = { name: string; asin: string; sku: string };
const emptyProductDraft: ProductDraft = { name: "", asin: "", sku: "" };

export function ProductManagerConnected({
  active,
  products,
  evidence,
  state,
  connected,
  api,
  onSelect,
  onReload,
  selected,
  onClose,
  onDraftDirtyChange,
  discardDraftSignal,
}: {
  active: OperationContext | null;
  products: ProductRow[];
  evidence: OperationalData["evidence"];
  state: string;
  connected: boolean;
  api: ApiClient;
  onSelect: (row: ProductRow) => void;
  onReload: () => void;
  selected: ProductRow | null;
  onClose: () => void;
  onDraftDirtyChange?: (scopeKey: string, dirty: boolean) => void;
  discardDraftSignal?: { scopeKey: string; seq: number };
}) {
  const scopeKey = active ? contextKey(active) : "";
  const [draftsByScope, setDraftsByScope] = useState<Record<string, ProductDraft>>({});
  const [savingByScope, setSavingByScope] = useState<Record<string, boolean>>({});
  const [messageByScope, setMessageByScope] = useState<Record<string, { text: string; kind: "status" | "error" }>>({});
  const requestRefsByScope = useRef<Record<string, { key: string; id: string } | null>>({});
  const scopeRef = useRef(0);
  const activeScopeRef = useRef(scopeKey);
  activeScopeRef.current = scopeKey;
  const currentDraft = scopeKey ? (draftsByScope[scopeKey] ?? emptyProductDraft) : emptyProductDraft;
  const { name, asin, sku } = currentDraft;
  const saving = Boolean(scopeKey && savingByScope[scopeKey]);
  const currentMessage = scopeKey ? messageByScope[scopeKey] : undefined;
  const message = currentMessage?.text ?? "";
  const messageKind = currentMessage?.kind ?? "status";
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const messageRef = useRef<HTMLParagraphElement | null>(null);
  const wasConnectedRef = useRef(connected);
  useEffect(() => {
    scopeRef.current += 1;
    if (!connected && wasConnectedRef.current) offlineRef.current?.focus();
    wasConnectedRef.current = connected;
  }, [scopeKey, connected]);
  useEffect(() => {
    if (!discardDraftSignal?.seq || !discardDraftSignal.scopeKey) return;
    const discardedScope = discardDraftSignal.scopeKey;
    requestRefsByScope.current[discardedScope] = null;
    setDraftsByScope((curr) => {
      if (!(discardedScope in curr)) return curr;
      const next = { ...curr };
      delete next[discardedScope];
      return next;
    });
    setMessageByScope((curr) => {
      if (!(discardedScope in curr)) return curr;
      const next = { ...curr };
      delete next[discardedScope];
      return next;
    });
    onDraftDirtyChange?.(discardedScope, false);
  }, [discardDraftSignal?.seq, discardDraftSignal?.scopeKey, onDraftDirtyChange]);
  useEffect(() => () => {
    if (activeScopeRef.current) onDraftDirtyChange?.(activeScopeRef.current, false);
  }, [onDraftDirtyChange]);
  useEffect(() => {
    if (messageKind === "error" && message) messageRef.current?.focus();
  }, [messageKind, message]);
  const updateDraft = useCallback(
    (patch: Partial<ProductDraft>) => {
      if (!scopeKey) return;
      let nextDirty = false;
      setDraftsByScope((curr) => {
        const nextDraft = { ...(curr[scopeKey] ?? emptyProductDraft), ...patch };
        nextDirty = Boolean(
          nextDraft.name.trim() || nextDraft.asin.trim() || nextDraft.sku.trim(),
        );
        return { ...curr, [scopeKey]: nextDraft };
      });
      onDraftDirtyChange?.(scopeKey, nextDirty);
    },
    [scopeKey, onDraftDirtyChange],
  );
  const loadProductPage = useCallback(
    (options: {
      cursor?: string;
      limit: number;
      search: string;
      filterField?: "name" | "asin" | "sku" | "state";
      filterOperator?: "contains" | "equals" | "gt";
    }) => {
      if (!active || !connected)
        return Promise.resolve({
          items: products,
          nextCursor: null,
          total: products.length,
        });
      return api.productsPage(active, options);
    },
    [active, api, connected, products],
  );
  const archiveSelected = useCallback(async (selectedRows: ProductRow[]) => {
    if (!active || !connected) throw new Error("context_not_connected");
    const originScopeId = scopeRef.current;
    const result = await api.archiveProducts(active, selectedRows);
    if (originScopeId === scopeRef.current) onReload();
    return result;
  }, [active, api, connected, onReload]);
  async function create(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !connected || !name.trim()) return;
    const originContext = active;
    const originScope = contextKey(originContext);
    const originScopeId = scopeRef.current;
    const payloadName = name.trim();
    const payloadAsin = asin.trim() || undefined;
    const payloadSku = sku.trim() || undefined;
    const key = `${originScope}\0${payloadName}\0${payloadAsin ?? ""}\0${payloadSku ?? ""}`;
    if (
      !requestRefsByScope.current[originScope] ||
      requestRefsByScope.current[originScope]?.key !== key
    ) {
      requestRefsByScope.current[originScope] = {
        key,
        id: crypto.randomUUID(),
      };
    }
    const idempotencyKey = requestRefsByScope.current[originScope]!.id;
    setSavingByScope((curr) => ({ ...curr, [originScope]: true }));
    setMessageByScope((curr) => ({
      ...curr,
      [originScope]: { text: "Salvando produto…", kind: "status" },
    }));
    try {
      await api.createProduct(originContext, {
        name: payloadName,
        asin: payloadAsin,
        sku: payloadSku,
        idempotencyKey,
      });
      requestRefsByScope.current[originScope] = null;
      setDraftsByScope((curr) => {
        if (!(originScope in curr)) return curr;
        const next = { ...curr };
        delete next[originScope];
        return next;
      });
      onDraftDirtyChange?.(originScope, false);
      setMessageByScope((curr) => ({
        ...curr,
        [originScope]: { text: "Produto salvo com sucesso.", kind: "status" },
      }));
      if (
        originScope === activeScopeRef.current &&
        originScopeId === scopeRef.current
      ) {
        onReload();
      }
    } catch (error) {
      const errorText =
        error instanceof ApiError
          ? error.message
          : "Não foi possível cadastrar produto.";
      setMessageByScope((curr) => ({
        ...curr,
        [originScope]: { text: errorText, kind: "error" },
      }));
    } finally {
      setSavingByScope((curr) => ({ ...curr, [originScope]: false }));
    }
  }
  return (
    <div className="stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Produtos no contexto</h2>
            <p className="muted">
              Lista e cadastro respeitam o contexto selecionado.
            </p>
          </div>
        </div>
        {!connected ? (
          <div ref={offlineRef} tabIndex={-1}>
            <StateView state="empty">
              Conecte uma chave de acesso para listar produtos persistidos.
            </StateView>
          </div>
        ) : state === "loading" ? (
          <StateView state="loading" />
        ) : products.length ? (
          <DataTable
            key={active ? contextKey(active) : "none"}
            contextId={active ? contextKey(active) : undefined}
            rows={products}
            onSelect={onSelect}
            loadPage={loadProductPage}
            onBulkArchive={archiveSelected}
          />
        ) : (
          <StateView
            state={state === "error" ? "error" : "empty"}
            onRetry={onReload}
          >
            Nenhum produto disponível.
          </StateView>
        )}
      </section>
      <section className="panel">
        <h2>Cadastrar produto</h2>
        <p className="muted">
          O sistema salva o produto somente após validar seu acesso. Uma nova
          tentativa usa a mesma chave idempotente enquanto os campos não
          mudarem.
        </p>
        <form className="form-grid" onSubmit={(event) => void create(event)}>
          <label>
            Nome
            <input
              value={name}
              onChange={(event) => updateDraft({ name: event.target.value })}
              required
              disabled={!connected || saving}
            />
          </label>
          <label>
            ASIN
            <input
              value={asin}
              onChange={(event) => updateDraft({ asin: event.target.value })}
              disabled={!connected || saving}
            />
          </label>
          <label>
            SKU
            <input
              value={sku}
              onChange={(event) => updateDraft({ sku: event.target.value })}
              disabled={!connected || saving}
            />
          </label>
          <button
            className="button button-primary"
            disabled={!connected || !name.trim() || saving}
          >
            {saving ? "Salvando…" : "Salvar produto"}
          </button>
        </form>
        {message && (
          <p
            ref={messageRef}
            className="connection-notice"
            tabIndex={messageKind === "error" ? -1 : undefined}
            role={contextNoticeRole(messageKind)}
            aria-live={contextNoticeLive(messageKind)}
          >
            {message}
          </p>
        )}
      </section>
      {connected && selected && (
        <section className="panel">
          <div className="panel-heading">
            <h2>{selected.name}</h2>
            <button className="button button-subtle" onClick={onClose}>
              Fechar
            </button>
          </div>
          <p>
            ASIN <strong>{selected.asin}</strong> · SKU{" "}
            <strong>{selected.sku}</strong> · estado{" "}
            <strong>{selected.state}</strong>
          </p>
          <div className="evidence-list">
            {evidence.map((item) => (
              <EvidenceViewer item={item} key={item.id} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

export function DiagnosticPanelConnected({
  active,
  products,
  api,
  connected,
  demoEnabled,
  onReload,
}: {
  active: OperationContext | null;
  products: ProductRow[];
  api: ApiClient;
  connected: boolean;
  demoEnabled: boolean;
  onReload?: () => void;
}) {
  const [productId, setProductId] = useState("");
  const [objective, setObjective] = useState("Investigar baixa visibilidade");
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  const [result, setResult] = useState<DiagnosticResult | null>(null);
  const requestRef = useRef<{ key: string; id: string } | null>(null);
  const scopeRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  useEffect(() => {
    scopeRef.current += 1;
    requestRef.current = null;
    setResult(null);
    setStatus("idle");
    if (!connected && wasConnectedRef.current) offlineRef.current?.focus();
    wasConnectedRef.current = connected;
  }, [active ? contextKey(active) : "", connected]);
  async function run(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !connected || !productId) return;
    const scopeId = scopeRef.current;
    const key = `${contextKey(active)}\0${productId}\0${objective.trim()}`;
    if (!requestRef.current || requestRef.current.key !== key)
      requestRef.current = { key, id: crypto.randomUUID() };
    setStatus("loading");
    setResult(null);
    try {
      const next = await api.diagnose(
        active,
        { productId, objective },
        requestRef.current.id,
      );
      if (scopeId !== scopeRef.current) return;
      setResult(next);
      requestRef.current = null;
      setStatus("idle");
      onReload?.();
    } catch (error) {
      if (scopeId !== scopeRef.current) return;
      setStatus("error");
      setResult({
        status: "error",
        facts: [],
        hypotheses: [],
        missingData: [],
        proposals: [],
        tasks: [],
        evidenceIds: [],
        message:
          error instanceof ApiError
            ? error.message
            : "Não foi possível iniciar o diagnóstico.",
      });
    }
  }
  const resultClass =
    result?.status === "waiting_data"
      ? "status-stale"
      : result?.status === "error"
        ? "status-error"
        : "status-pending";
  const resultLabel =
    result?.status === "waiting_data"
      ? "Aguardando dados"
      : result?.status === "error"
        ? "Erro"
        : (result?.status ?? "");
  return (
    <div className="stack">
      <section className="panel">
        <h2>Iniciar diagnóstico</h2>
        <p className="muted">
          A análise usa uma chave estável durante novas tentativas; nenhuma
          alteração externa será feita.
        </p>
        {!connected && (
          <div ref={offlineRef} tabIndex={-1}>
            <StateView state="empty">
              {demoEnabled
                ? "A demonstração não executa análises reais. Conecte uma chave de acesso."
                : "Sem conexão; o diagnóstico não foi enviado."}
            </StateView>
          </div>
        )}
        <form className="form-grid" onSubmit={(event) => void run(event)}>
          <label>
            Produto
            <select
              value={productId}
              onChange={(event) => setProductId(event.target.value)}
              disabled={!connected || status === "loading"}
              required
            >
              <option value="">Selecione um produto</option>
              {products.map((product) => (
                <option key={product.id} value={product.id}>
                  {product.name} · {product.sku}
                </option>
              ))}
            </select>
          </label>
          <label>
            Objetivo
            <textarea
              value={objective}
              onChange={(event) => setObjective(event.target.value)}
              rows={3}
              disabled={!connected || status === "loading"}
            />
          </label>
          <button
            className="button button-primary"
            disabled={!connected || !productId || status === "loading"}
          >
            {status === "loading"
              ? "Analisando…"
              : status === "error"
                ? "Tentar novamente"
                : "Iniciar análise"}
          </button>
        </form>
      </section>
      {result && (
        <section className="panel">
          <div className="panel-heading">
            <h2>Resultado</h2>
            <span className={`status-chip ${resultClass}`}>{resultLabel}</span>
          </div>
          {result.message && (
            <p role={status === "error" ? "alert" : "status"}>
              {result.message}
            </p>
          )}
          {result.caseId && (
            <p>
              Identificador do caso persistido: <strong>{result.caseId}</strong>
            </p>
          )}
          {result.evidenceIds.length > 0 && (
            <p className="muted">
              Evidências persistidas: {result.evidenceIds.join(" · ")}
            </p>
          )}
          <h3>Fatos</h3>
          {result.facts.length ? (
            <ul>
              {result.facts.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          ) : (
            <StateView state="empty">
              Nenhum fato confirmado retornado.
            </StateView>
          )}
          <h3>Hipóteses</h3>
          {result.hypotheses.length ? (
            <ul>
              {result.hypotheses.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          ) : (
            <StateView state="empty">Nenhuma hipótese retornada.</StateView>
          )}
          <h3>Pendências</h3>
          {result.missingData.length ? (
            <ul>
              {result.missingData.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          ) : (
            <p className="muted">Nenhuma pendência declarada.</p>
          )}
          {result.tasks.length > 0 && (
            <>
              <h3>Tarefas</h3>
              <ul>
                {result.tasks.map((item: ApiTask) => (
                  <li key={item.id}>
                    {item.title} · {item.status}
                  </li>
                ))}
              </ul>
            </>
          )}
          {result.proposals.length > 0 && (
            <>
              <h3>Propostas</h3>
              <ul>
                {result.proposals.map((item) => (
                  <li key={item.proposalId}>
                    {item.proposalId} · revisão {item.revision} · {item.status}
                  </li>
                ))}
              </ul>
            </>
          )}
        </section>
      )}
    </div>
  );
}

export function ConversationConnected({
  active,
  api,
  connected,
  demoEnabled,
  onNavigate,
}: {
  active: OperationContext | null;
  api: ApiClient;
  connected: boolean;
  demoEnabled: boolean;
  onNavigate: (path: string) => void;
}) {
  const [text, setText] = useState("");
  const [result, setResult] = useState<ConversationResult | null>(null);
  const [sending, setSending] = useState(false);
  const requestRef = useRef<{ key: string; id: string } | null>(null);
  const scopeRef = useRef(0);
  const resultRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    scopeRef.current += 1;
    requestRef.current = null;
    setResult(null);
    setText("");
    setSending(false);
  }, [active ? contextKey(active) : "", connected]);
  useEffect(() => {
    if (result?.status === "error") resultRef.current?.focus();
  }, [result]);
  async function send(event: React.FormEvent) {
    event.preventDefault();
    const value = text.trim();
    if (!value || !active) return;
    const scopeId = scopeRef.current;
    if (!connected) {
      setResult({
        status: "not_sent",
        message: demoEnabled
          ? "Demonstração ativa: pergunta não enviada."
          : "Sem conexão: pergunta não enviada.",
      });
      return;
    }
    const key = `${contextKey(active)}\0${value}`;
    if (!requestRef.current || requestRef.current.key !== key)
      requestRef.current = { key, id: crypto.randomUUID() };
    setSending(true);
    try {
      const next = await api.conversation(active, value, requestRef.current.id);
      if (scopeId !== scopeRef.current) return;
      setResult(next);
      requestRef.current = null;
      setText("");
    } catch (error) {
      if (scopeId !== scopeRef.current) return;
      setResult({
        status: "error",
        message:
          error instanceof ApiError
            ? error.message
            : "Não foi possível enviar a pergunta.",
      });
    } finally {
      if (scopeId === scopeRef.current) setSending(false);
    }
  }
  return (
    <div className="two-column">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Conversa contextual</h2>
            <p className="muted">
              {active
                ? `${active.accountName} · ${active.marketplaceName}`
                : "Sem contexto ativo"}
            </p>
          </div>
          <span
            className={`status-chip status-${connected ? "ready" : "empty"}`}
          >
            {connected ? "Conectado" : "Não enviado"}
          </span>
        </div>
        {result && (
          <div
            ref={resultRef}
            className={`state ${result.status === "error" ? "state-error" : "state-pending"}`}
            tabIndex={result.status === "error" ? -1 : undefined}
            role={contextNoticeRole(result.status)}
            aria-live={contextNoticeLive(result.status)}
          >
            <strong>{result.status}:</strong>&nbsp;{result.message}
          </div>
        )}
        <form onSubmit={(event) => void send(event)} style={{ marginTop: 18 }}>
          <label htmlFor="question">Pergunte sobre o contexto</label>
          <textarea
            id="question"
            value={text}
            onChange={(event) => setText(event.target.value)}
            rows={4}
            style={{
              width: "100%",
              margin: "8px 0 10px",
              border: "1px solid #b7c8d8",
              borderRadius: 8,
              padding: 10,
            }}
            placeholder="Ex.: quais fontes estão pendentes?"
          />
          <button
            className="button button-primary"
            disabled={!active || sending}
          >
            {sending ? "Enviando…" : "Enviar pergunta"}
          </button>
        </form>
      </section>
      <section className="panel">
        <h2>Próximos passos</h2>
        <p className="muted">
          {result?.references?.length
            ? "Resposta trouxe referências autorizadas."
            : "Sem resposta até uma fonte retornar conteúdo."}
        </p>
        <button
          className="button button-subtle"
          onClick={() => onNavigate("/configuracoes")}
        >
          Ver fontes e permissões
        </button>
      </section>
    </div>
  );
}

export function ProductDossierConnected({
  active,
  selected,
  api,
  connected,
  onNavigate,
}: {
  active: OperationContext | null;
  selected: ProductRow | null;
  api: ApiClient;
  connected: boolean;
  onNavigate?: (path: string) => void;
}) {
  const [dossier, setDossier] = useState<ProductDossier | null>(null);
  const [versions, setVersions] = useState<Array<Record<string, unknown>>>([]);
  const [assets, setAssets] = useState<Array<Record<string, unknown>>>([]);
  const [inspectionMessage, setInspectionMessage] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  const [message, setMessage] = useState("");
  const requestRef = useRef(0);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const scopeKey = active ? contextKey(active) : "";
  useEffect(() => {
    const requestId = ++requestRef.current;
    let cancelled = false;
    setDossier(null);
    setVersions([]);
    setAssets([]);
    setInspectionMessage("");
    setMessage("");
    setStatus("idle");
    if (!active || !selected || !connected)
      return () => {
        cancelled = true;
      };
    setStatus("loading");
    void api
      .productDossier(active, selected.id)
      .catch((err) =>
        err instanceof ApiError && err.status === 404
          ? api.productDetail(active, selected.id)
          : Promise.reject(err),
      )
      .then((value) => {
        if (!cancelled && requestId === requestRef.current) {
          setDossier(value);
          setStatus("idle");
          void api
            .listingVersions(active, { productId: selected.id })
            .then((v) => {
              if (!cancelled) setVersions(v);
            })
            .catch(() => undefined);
          void api
            .productAssets(active, selected.id)
            .then((a) => {
              if (!cancelled) setAssets(a);
            })
            .catch(() => undefined);
        }
      })
      .catch((error) => {
        if (!cancelled && requestId === requestRef.current) {
          setStatus("error");
          setMessage(
            error instanceof ApiError
              ? error.message
              : "Não foi possível consultar o dossiê do produto.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [scopeKey, connected, selected?.id, api]);
  useEffect(() => {
    if (!connected && wasConnectedRef.current) offlineRef.current?.focus();
    wasConnectedRef.current = connected;
  }, [connected]);
  async function runCatalogInspect() {
    if (!active || !selected || !connected) return;
    setInspectionMessage("Executando inspeção de catálogo/listing…");
    try {
      const res = await api.inspectProductCatalog(active, selected.id);
      setInspectionMessage(
        `Inspeção registrada (evidência ${String(res.evidence_id ?? "—")}).`,
      );
    } catch (error) {
      setInspectionMessage(
        error instanceof ApiError
          ? error.message
          : "Falha ao inspecionar produto.",
      );
    }
  }
  async function runCatalogPricingSync() {
    if (!active || !selected || !connected || !dossier?.product.asin) return;
    setInspectionMessage("Consultando Catalog/Pricing na Amazon…");
    try {
      const res = await api.syncCatalogPricing(active, dossier.product.asin);
      setInspectionMessage(
        `Snapshot Catalog/Pricing registrado (${String(res.snapshot_id ?? "sem snapshot")}).`,
      );
    } catch (error) {
      setInspectionMessage(
        error instanceof ApiError
          ? error.message
          : "Falha ao consultar Catalog/Pricing.",
      );
    }
  }
  async function retryDossier() {
    if (!active || !selected || !connected) return;
    const requestId = ++requestRef.current;
    setStatus("loading");
    setMessage("");
    try {
      const value = await api
        .productDossier(active, selected.id)
        .catch((err) =>
          err instanceof ApiError && err.status === 404
            ? api.productDetail(active, selected.id)
            : Promise.reject(err),
        );
      if (requestId !== requestRef.current) return;
      setDossier(value);
      setStatus("idle");
    } catch (error) {
      if (requestId !== requestRef.current) return;
      setStatus("error");
      setMessage(
        error instanceof ApiError
          ? error.message
          : "Não foi possível consultar o dossiê do produto.",
      );
    }
  }
  if (!selected) return null;
  return (
    <section className="panel" aria-busy={status === "loading"}>
      <div className="panel-heading">
        <div>
          <h2>Dossiê persistido</h2>
          <p className="muted">
            Detalhes retornados pelo contexto autorizado para {selected.name}.
          </p>
        </div>
        {connected && dossier && (
          <span className="status-chip status-ready">
            Versão {dossier.version}
          </span>
        )}
      </div>
      {connected && status === "loading" && (
        <StateView state="loading">Consultando o dossiê atual…</StateView>
      )}
      {connected && status === "error" && (
        <StateView state="error" onRetry={() => void retryDossier()}>
          {message}
        </StateView>
      )}
      {!connected && (
        <div ref={offlineRef} tabIndex={-1}>
          <StateView state="empty">
            Conecte uma chave de acesso para consultar o dossiê persistido.
          </StateView>
        </div>
      )}
      {connected && dossier && (
        <div className="stack">
          <div className="dossier-grid">
            <div>
              <strong>Identificadores</strong>
              <p>
                ASIN: {dossier.product.asin} · SKU: {dossier.product.sku}
              </p>
              <p>
                Situação: {dossier.product.state} · marketplace:{" "}
                {dossier.product.marketplaceId}
              </p>
            </div>
            <div>
              <strong>Observação</strong>
              <pre className="dossier-json">
                {Object.keys(dossier.observed).length
                  ? JSON.stringify(dossier.observed, null, 2)
                  : "Nenhuma observação retornada."}
              </pre>
            </div>
            <div>
              <strong>Atributos</strong>
              <pre className="dossier-json">
                {Object.keys(dossier.attributes).length
                  ? JSON.stringify(dossier.attributes, null, 2)
                  : "Nenhum atributo retornado."}
              </pre>
            </div>
            <div>
              <strong>Rastreabilidade</strong>
              <p>
                Versão {dossier.version} · atualizado em{" "}
                {dossier.updatedAt ?? "não informado"} · moeda{" "}
                {dossier.currency ?? "não informada"}
              </p>
            </div>
          </div>
          {dossier.plan && (
            <div>
              <strong>Plano de ação</strong>
              <p>
                {dossier.plan.state === "available"
                  ? `${dossier.plan.nextAction ?? "Sem próxima ação"} · responsável: ${dossier.plan.owner ?? "—"} · status: ${dossier.plan.status ?? "—"}`
                  : "Nenhum plano ativo vinculado a este produto."}
              </p>
            </div>
          )}
          {dossier.cases && dossier.cases.length > 0 && (
            <div>
              <strong>Casos vinculados ({dossier.cases.length})</strong>
              <ul>
                {dossier.cases.map((c) => (
                  <li key={c.caseId}>
                    {c.caseId} · {c.status ?? "—"} · {c.nextAction ?? "—"}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {dossier.modules && (
            <div>
              <strong>Módulos do dossiê</strong>
              <ul>
                {Object.entries(dossier.modules).map(([key, mod]) => (
                  <li key={key}>
                    <strong>{key}:</strong> {mod.state}
                    {mod.explanation ? ` (${mod.explanation})` : ""}
                  </li>
                ))}
              </ul>
              <div className="button-row" style={{ marginTop: 8 }}>
                <button
                  type="button"
                  className="button button-primary"
                  onClick={() => void runCatalogInspect()}
                >
                  Inspecionar qualidade &amp; variações
                </button>
                {dossier.product.asin && (
                  <button
                    type="button"
                    className="button button-subtle"
                    onClick={() => void runCatalogPricingSync()}
                  >
                    Sincronizar Catalog/Pricing
                  </button>
                )}
                {onNavigate && (
                  <>
                    <button
                      type="button"
                      className="button button-subtle"
                      onClick={() => onNavigate("/listings")}
                    >
                      Abrir Listings
                    </button>
                    <button
                      type="button"
                      className="button button-subtle"
                      onClick={() => onNavigate("/diagnosticos")}
                    >
                      Abrir Diagnósticos
                    </button>
                    <button
                      type="button"
                      className="button button-subtle"
                      onClick={() => onNavigate("/oferta")}
                    >
                      Abrir Oferta
                    </button>
                    <button
                      type="button"
                      className="button button-subtle"
                      onClick={() => onNavigate("/crescimento")}
                    >
                      Abrir Crescimento
                    </button>
                    <button
                      type="button"
                      className="button button-subtle"
                      onClick={() => onNavigate("/personalizacao")}
                    >
                      Abrir Personalização
                    </button>
                  </>
                )}
              </div>
              {inspectionMessage && (
                <p className="connection-notice" role="status">
                  {inspectionMessage}
                </p>
              )}
            </div>
          )}
          {(versions.length > 0 || assets.length > 0) && (
            <div className="two-column">
              <div>
                <strong>Versões de listing ({versions.length})</strong>
                <ul>
                  {versions.slice(0, 5).map((v) => (
                    <li key={String(v.id)}>
                      {String(v.stage)} · rev {String(v.revision)} ·{" "}
                      {String(v.created_by)}
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <strong>Ativos visuais / A+ ({assets.length})</strong>
                <ul>
                  {assets.slice(0, 5).map((a) => (
                    <li key={String(a.id)}>
                      {String(a.asset_type)} ({String(a.stage)}) ·{" "}
                      {String(a.url_or_ref)}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}
          {dossier.historyEvents && dossier.historyEvents.length > 0 && (
            <div>
              <strong>
                Histórico recente ({dossier.historyEvents.length})
              </strong>
              <ul>
                {dossier.historyEvents.slice(-5).map((ev) => (
                  <li key={ev.eventId}>
                    {ev.kind} · {ev.status ?? "—"} · {ev.occurredAt ?? "—"}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
