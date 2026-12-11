import {
  createContext,
  useContext,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
} from "react";
import type { ReactNode } from "react";
import {
  actionAvailability,
  comparisonAllowed,
  contextKey,
  decisionCanSubmit,
  decisionFailureState,
  focusLoopIndex,
  metricDisplay,
  nextTableQuery,
  sortRows,
  uniqueRowIds,
  validateTableFilter,
} from "./domain";
import type {
  ContextSwitchState,
  EvidenceRef,
  MetricValue,
  OperationContext,
  ProductRow,
  ProposalRevision,
  TableQuery,
} from "./domain";
import { contexts, evidence, metrics, products, proposal } from "./fixtures";
import { ApiClient, ApiError } from "./api";
import type { EvidenceDownloadResult } from "./api";
import { proposalStatusClass, proposalStatusLabel } from "./proposal";
import { contextNoticeLive, contextNoticeRole } from "./context";
import { formatDashboardTimestamp } from "./dashboard";
import { dashboardMetricIsStale, dashboardMetricState } from "./dashboard";

export function StateView({
  state,
  children,
  onRetry,
  retryLabel,
  focusOnChange = false,
}: {
  state: "loading" | "empty" | "error" | "stale" | "forbidden" | "partial";
  children?: ReactNode;
  onRetry?: () => void;
  retryLabel?: string;
  focusOnChange?: boolean;
}) {
  const stateRef = useRef<HTMLDivElement | null>(null);
  const shouldFocus =
    state === "error" ||
    (focusOnChange && state !== "loading" && state !== "empty");
  useEffect(() => {
    if (shouldFocus) stateRef.current?.focus();
  }, [shouldFocus, state]);
  const messages = {
    loading: "Carregando dados…",
    empty: "Ainda não há dados para este contexto.",
    error: "Não foi possível consultar este bloco.",
    stale: "Dados desatualizados — confirme antes de decidir.",
    forbidden: "Sem permissão para exibir este conteúdo.",
    partial: "Dados parciais — algumas fontes ainda faltam.",
  };
  return (
    <div
      ref={stateRef}
      tabIndex={shouldFocus ? -1 : undefined}
      className={`state state-${state}`}
      role={state === "error" ? "alert" : "status"}
    >
      <span className="state-dot" aria-hidden="true" />{" "}
      <span>{messages[state]}</span>
      {children}
      {onRetry &&
        (state === "error" || state === "stale" || state === "partial") && (
          <button
            className="button button-subtle"
            onClick={onRetry}
            aria-label={
              retryLabel ??
              (state === "error" ? "Tentar novamente" : "Atualizar")
            }
          >
            {retryLabel ??
              (state === "error" ? "Tentar novamente" : "Atualizar")}
          </button>
        )}
    </div>
  );
}

export function ContextSelector({
  active,
  options = contexts,
  onChange,
  dirtyDraft = false,
  onDiscardDraft,
}: {
  active: OperationContext | null;
  options?: OperationContext[];
  onChange: (next: OperationContext) => Promise<void>;
  dirtyDraft?: boolean;
  onDiscardDraft?: (target: OperationContext) => void;
}) {
  const available = options;
  const [state, setState] = useState<ContextSwitchState>({
    active,
    requested: null,
    requestId: 0,
    status: "idle",
  });
  const [notice, setNotice] = useState("");
  const [draftConfirmTarget, setDraftConfirmTarget] =
    useState<OperationContext | null>(null);
  const selectId = useId();
  const requestRef = useRef(0);
  const selectRef = useRef<HTMLSelectElement | null>(null);
  const noticeRef = useRef<HTMLSpanElement | null>(null);
  useEffect(() => {
    requestRef.current += 1;
    setDraftConfirmTarget(null);
    setState((current) => ({
      ...current,
      active,
      requested: null,
      status: "idle",
    }));
  }, [active]);
  useEffect(() => {
    if (state.status === "error") noticeRef.current?.focus();
  }, [state.status, notice]);
  async function commitSwitch(next: OperationContext) {
    const requestId = ++requestRef.current;
    setDraftConfirmTarget(null);
    setState({
      active: state.active,
      requested: next,
      requestId,
      status: "pending",
    });
    setNotice(
      `Solicitando contexto ${next.accountName} · ${next.marketplaceName}.`,
    );
    try {
      await onChange(next);
      if (requestId !== requestRef.current) return;
      setState({ active: next, requested: null, requestId, status: "idle" });
      setNotice("Contexto confirmado; filtros incompatíveis foram removidos.");
    } catch {
      if (requestId !== requestRef.current) return;
      setState({
        active: state.active,
        requested: null,
        requestId,
        status: "error",
      });
      setNotice(
        "Troca recusada pelo servidor; o contexto anterior permanece ativo.",
      );
    }
  }
  async function handleChange(value: string) {
    const next = available.find((item) => contextKey(item) === value);
    if (
      !next ||
      (state.active && contextKey(next) === contextKey(state.active))
    )
      return;
    if (dirtyDraft && state.active) {
      setDraftConfirmTarget(next);
      setNotice(
        `Há rascunho não salvo em ${state.active.accountName}. Confirme ou cancele a troca.`,
      );
      return;
    }
    await commitSwitch(next);
  }
  return (
    <div className="context-control">
      <label htmlFor={selectId}>Contexto ativo</label>
      <select
        ref={selectRef}
        id={selectId}
        value={
          state.requested
            ? contextKey(state.requested)
            : state.active
              ? contextKey(state.active)
              : ""
        }
        onChange={(event) => void handleChange(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Escape" && draftConfirmTarget) {
            event.preventDefault();
            setDraftConfirmTarget(null);
            setNotice("Troca cancelada; rascunho preservado no contexto atual.");
          }
        }}
        disabled={state.status === "pending" || available.length === 0}
        aria-describedby={`${selectId}-status`}
      >
        {available.length === 0 ? (
          <option value="">Nenhum contexto autorizado</option>
        ) : (
          <>
            {!state.active && !state.requested && (
              <option value="">Selecione um contexto</option>
            )}
            {available.map((item) => (
              <option key={contextKey(item)} value={contextKey(item)}>
                {item.accountName} · {item.marketplaceName}
              </option>
            ))}
          </>
        )}
      </select>
      {draftConfirmTarget && (
        <div
          className="state state-stale"
          role="alertdialog"
          aria-label="Confirmar troca com rascunho"
        >
          <span>
            Rascunho não salvo vinculado a {state.active?.accountName}. O vínculo não é movido entre contas.
          </span>
          <div className="button-row">
            <button
              type="button"
              className="button button-subtle"
              onClick={() => {
                setDraftConfirmTarget(null);
                setNotice("Troca cancelada; rascunho preservado no contexto atual.");
                selectRef.current?.focus();
              }}
            >
              Cancelar e manter rascunho
            </button>
            <button
              type="button"
              className="button button-primary"
              onClick={() => {
                onDiscardDraft?.(draftConfirmTarget);
                void commitSwitch(draftConfirmTarget);
              }}
            >
              Confirmar troca
            </button>
          </div>
        </div>
      )}
      <span
        ref={noticeRef}
        id={`${selectId}-status`}
        className="context-status"
        role={contextNoticeRole(state.status)}
        aria-live={contextNoticeLive(state.status)}
        tabIndex={state.status === "error" ? -1 : undefined}
      >
        {state.status === "pending" ? "Validando…" : notice}
      </span>
      <span className="context-meta">
        {state.active
          ? `${state.active.currency} · ${state.active.timezone}`
          : "Sem contexto ativo"}
      </span>
    </div>
  );
}

export function MetricCard({
  metric,
  stale = false,
  refreshing = false,
}: {
  metric: MetricValue;
  stale?: boolean;
  refreshing?: boolean;
}) {
  const stateLabel: Record<string, string> = {
    ready: "Disponível",
    stale: "Atrasado",
    empty: "Indisponível",
    error: "Falha ao consultar",
    loading: "Carregando…",
    forbidden: "Sem permissão",
    partial: "Parcial",
  };
  const displayState = refreshing
    ? "loading"
    : dashboardMetricState(metric.state, stale);
  const stateClass =
    displayState === "loading" ? "status-pending" : `status-${displayState}`;
  const snapshotStale = dashboardMetricIsStale(metric.state, stale);
  const qualifierId = useId();
  const detailsRef = useRef<HTMLDetailsElement | null>(null);
  const summaryRef = useRef<HTMLElement | null>(null);
  const comparisonCheck = metric.comparison
    ? comparisonAllowed(
        {
          period: metric.period,
          definition: metric.definition,
          source: metric.source,
        },
        metric.comparison,
      )
    : null;
  const hasQualifiers =
    refreshing ||
    snapshotStale ||
    Boolean(metric.coverage || metric.note || metric.quality === "estimated" || metric.quality === "not_calculable" || (metric.missingInputs && metric.missingInputs.length > 0));
  return (
    <article
      className="metric-card"
      aria-label={metric.label}
      aria-describedby={hasQualifiers ? qualifierId : undefined}
    >
      <div className="metric-heading">
        <span>{metric.label}</span>
        <span className={`status-chip ${stateClass}`}>
          {refreshing
            ? "Atualizando…"
            : snapshotStale
              ? "Última observação"
              : metric.quality === "estimated"
                ? "Estimado"
                : metric.quality === "not_calculable"
                  ? "Não calculável"
                  : (stateLabel[metric.state] ?? "Estado não reconhecido")}
        </span>
      </div>
      <strong className="metric-value">{metricDisplay(metric)}</strong>
      <div className="metric-meta">
        {metric.unit} · {metric.period}
      </div>
      {hasQualifiers && (
        <div id={qualifierId}>
          {refreshing && (
            <p className="metric-note">
              Consulta em andamento; valor anterior mantido.
            </p>
          )}
          {!refreshing && snapshotStale && (
            <p className="metric-note">
              Snapshot antigo; confirme antes de decidir.
            </p>
          )}
          {metric.coverage && (
            <p className="metric-note">Cobertura: {metric.coverage}</p>
          )}
          {metric.note && <p className="metric-note">{metric.note}</p>}
          {metric.missingInputs && metric.missingInputs.length > 0 && (
            <p className="metric-note">
              Entradas ausentes: {metric.missingInputs.join(", ")}
            </p>
          )}
        </div>
      )}
      {metric.comparison && comparisonCheck && (
        comparisonCheck.allowed ? (
          <p className="metric-note">
            Variação comparável: {String(metric.comparison.value)} {metric.comparison.unit ?? metric.unit} ({metric.comparison.period})
          </p>
        ) : (
          <p className="metric-note">
            Comparação omitida: {metric.comparison.reason ?? comparisonCheck.reason}
          </p>
        )
      )}
      <details
        ref={detailsRef}
        onKeyDown={(event) => {
          if (event.key === "Escape" && detailsRef.current?.open) {
            event.preventDefault();
            detailsRef.current.open = false;
            summaryRef.current?.focus();
          }
        }}
      >
        <summary ref={summaryRef}>Definição e origem</summary>
        <p>
          {metric.definition}
          {metric.definitionRevision ? ` (rev ${metric.definitionRevision})` : ""}
        </p>
        <p>
          {metric.source ?? "Origem não disponível."}
          {metric.updatedAt
            ? ` · atualizado em ${formatDashboardTimestamp(metric.updatedAt)}`
            : ""}
        </p>
        {metric.comparison && comparisonCheck?.allowed && (
          <p>
            Comparação: período {metric.comparison.period} · fonte{" "}
            {metric.comparison.source ?? "não informada"}
          </p>
        )}
      </details>
    </article>
  );
}

type ProductPage = {
  items: ProductRow[];
  nextCursor: string | null;
  total: number;
};
type ProductPageLoader = (options: {
  cursor?: string;
  limit: number;
  search: string;
  filterField: "name" | "asin" | "sku" | "state";
  filterOperator: "contains" | "equals" | "gt";
}) => Promise<ProductPage>;
type ProductBulkAction = (
  rows: ProductRow[],
) => Promise<{ status: string; archived: number; conflicts: number }>;

export function DataTable({
  rows,
  onSelect,
  loadPage,
  onBulkArchive,
  contextId,
}: {
  rows: ProductRow[];
  onSelect?: (row: ProductRow) => void;
  loadPage?: ProductPageLoader;
  onBulkArchive?: ProductBulkAction;
  contextId?: string;
}) {
  const [query, setQuery] = useState<TableQuery>({
    search: "",
    sortBy: "name",
    direction: "asc",
    page: 1,
    pageSize: 10,
    selectedIds: [],
    queryVersion: 0,
  });
  const [filterField, setFilterField] = useState<"name" | "asin" | "sku" | "state">("name");
  const [filterOperator, setFilterOperator] = useState<"contains" | "equals" | "gt">("contains");
  const [filterError, setFilterError] = useState("");
  const [serverRows, setServerRows] = useState<ProductRow[]>(rows);
  const [serverTotal, setServerTotal] = useState(0);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [cursorByPage, setCursorByPage] = useState<
    Record<number, string | undefined>
  >({ 1: undefined });
  const [serverState, setServerState] = useState<"idle" | "loading" | "error">(
    "idle",
  );
  const [bulkState, setBulkState] = useState<"idle" | "saving" | "error">(
    "idle",
  );
  const [bulkMessage, setBulkMessage] = useState("");
  const [bulkConfirm, setBulkConfirm] = useState(false);
  const pageRequestRef = useRef(0);
  const serverMode = Boolean(loadPage);
  useEffect(() => {
    pageRequestRef.current += 1;
    setFilterError("");
    setBulkConfirm(false);
    setBulkMessage("");
    setCursorByPage({ 1: undefined });
    setQuery((current) => nextTableQuery(current, { selectedIds: [], page: 1 }));
  }, [contextId]);
  useEffect(() => {
    if (!serverMode) setServerRows(rows);
  }, [rows, serverMode]);
  useEffect(() => {
    if (!loadPage || filterError) return;
    let current = true;
    const requestId = ++pageRequestRef.current;
    setServerState("loading");
    void loadPage({
      cursor: cursorByPage[query.page],
      limit: query.pageSize,
      search: query.search,
      filterField,
      filterOperator,
    })
      .then((page) => {
        if (!current || requestId !== pageRequestRef.current) return;
        setServerRows(page.items);
        setServerTotal(page.total);
        setNextCursor(page.nextCursor);
        setServerState("idle");
        if (page.nextCursor)
          setCursorByPage((value) =>
            value[query.page + 1]
              ? value
              : { ...value, [query.page + 1]: page.nextCursor ?? undefined },
          );
      })
      .catch(() => {
        if (current && requestId === pageRequestRef.current) setServerState("error");
      });
    return () => {
      current = false;
    };
  }, [
    loadPage,
    filterError,
    query.page,
    query.pageSize,
    query.search,
    filterField,
    filterOperator,
    cursorByPage[query.page],
  ]);
  const sourceRows = serverMode ? serverRows : rows;
  const idCheck = useMemo(() => uniqueRowIds(sourceRows), [sourceRows]);
  const filtered = useMemo(() => {
    if (filterError) return sourceRows;
    const needle = query.search.trim().toLowerCase();
    const searched = !needle
      ? sourceRows
      : sourceRows.filter((row) => {
          const fieldVal = String(row[filterField] ?? "").toLowerCase();
          if (filterOperator === "equals") return fieldVal === needle;
          return fieldVal.includes(needle);
        });
    return sortRows(
      searched as unknown as Record<string, unknown>[],
      query.sortBy,
      query.direction,
    ) as unknown as ProductRow[];
  }, [sourceRows, query.search, query.sortBy, query.direction, filterField, filterOperator, filterError]);
  const pages = serverMode
    ? Math.max(1, Math.ceil(serverTotal / query.pageSize))
    : Math.max(1, Math.ceil(filtered.length / query.pageSize));
  const visible = serverMode
    ? filtered
    : filtered.slice(
        (query.page - 1) * query.pageSize,
        query.page * query.pageSize,
      );
  const allVisibleSelected =
    idCheck.valid &&
    visible.length > 0 &&
    visible.every((row) => query.selectedIds.includes(row.id));
  function toggleAll() {
    if (!idCheck.valid) return;
    const selectedIds = allVisibleSelected
      ? query.selectedIds.filter((id) => !visible.some((row) => row.id === id))
      : [...new Set([...query.selectedIds, ...visible.map((row) => row.id)])];
    setBulkConfirm(false);
    setQuery(nextTableQuery(query, { selectedIds }));
  }
  function toggle(id: string) {
    if (!idCheck.valid) return;
    const selectedIds = query.selectedIds.includes(id)
      ? query.selectedIds.filter((item) => item !== id)
      : [...query.selectedIds, id];
    setBulkConfirm(false);
    setQuery(nextTableQuery(query, { selectedIds }));
  }
  function sortBy(sortBy: string) {
    setQuery(
      nextTableQuery(query, {
        sortBy,
        direction:
          query.sortBy === sortBy && query.direction === "asc" ? "desc" : "asc",
      }),
    );
  }
  function applyFilterChange(nextSearch: string, nextField = filterField, nextOp = filterOperator) {
    const check = validateTableFilter(nextField, nextOp, nextSearch);
    if (!check.valid) {
      setFilterError(check.message);
      setQuery((current) => ({ ...current, search: nextSearch }));
      return;
    }
    setFilterError("");
    setCursorByPage({ 1: undefined });
    setNextCursor(null);
    setQuery(nextTableQuery(query, { search: nextSearch }));
  }
  async function archiveSelected() {
    if (!onBulkArchive || bulkState === "saving") return;
    const selected = sourceRows.filter((row) =>
      query.selectedIds.includes(row.id),
    );
    if (!selected.length) return;
    if (!bulkConfirm) {
      setBulkConfirm(true);
      setBulkMessage(
        `Confirme o arquivamento de ${selected.length} produto(s).`,
      );
      return;
    }
    setBulkState("saving");
    setBulkMessage("Arquivando produtos selecionados…");
    try {
      const result = await onBulkArchive(selected);
      setQuery(nextTableQuery(query, { selectedIds: [] }));
      setBulkConfirm(false);
      setBulkState("idle");
      setBulkMessage(
        `${result.archived} produto(s) arquivado(s)${result.conflicts ? `; ${result.conflicts} conflito(s) exigem revisão.` : "."}`,
      );
    } catch {
      setBulkState("error");
      setBulkMessage("Não foi possível concluir o arquivamento em lote.");
    }
  }
  return (
    <section
      className="table-shell"
      aria-label="Produtos"
      aria-busy={serverState === "loading"}
    >
      <div className="table-toolbar">
        <label htmlFor="table-filter-field">Campo</label>
        <select
          id="table-filter-field"
          value={filterField}
          onChange={(e) => {
            const nextField = e.target.value as typeof filterField;
            setFilterField(nextField);
            applyFilterChange(query.search, nextField, filterOperator);
          }}
        >
          <option value="name">Produto</option>
          <option value="asin">ASIN</option>
          <option value="sku">SKU</option>
          <option value="state">Situação</option>
        </select>
        <label htmlFor="table-filter-operator">Operador</label>
        <select
          id="table-filter-operator"
          value={filterOperator}
          onChange={(e) => {
            const nextOp = e.target.value as typeof filterOperator;
            setFilterOperator(nextOp);
            applyFilterChange(query.search, filterField, nextOp);
          }}
        >
          <option value="contains">Contém</option>
          <option value="equals">Igual a</option>
          <option value="gt">Maior que</option>
        </select>
        <label htmlFor="table-search">Pesquisar produtos</label>
        <input
          id="table-search"
          value={query.search}
          aria-invalid={Boolean(filterError)}
          aria-describedby={filterError ? "table-filter-error" : undefined}
          onChange={(event) => {
            setBulkConfirm(false);
            applyFilterChange(event.target.value);
          }}
          placeholder="Nome, ASIN ou SKU"
        />
        <span className="selection-count" aria-live="polite">
          {query.selectedIds.length} selecionado(s) nesta consulta
        </span>
        {filterError && (
          <span id="table-filter-error" className="error-text" role="alert">
            {filterError}
          </span>
        )}
        {onBulkArchive && (
          <>
            <button
              className="button button-subtle"
              onClick={() => void archiveSelected()}
              disabled={!query.selectedIds.length || bulkState === "saving"}
            >
              {bulkState === "saving"
                ? "Arquivando…"
                : bulkConfirm
                  ? "Confirmar arquivamento"
                  : "Arquivar selecionados"}
            </button>
            {bulkConfirm && (
              <button
                className="button button-subtle"
                onClick={() => {
                  setBulkConfirm(false);
                  setBulkMessage("");
                }}
              >
                Cancelar
              </button>
            )}
          </>
        )}
        {bulkMessage && (
          <span
            className={bulkState === "error" ? "error-text" : "muted"}
            role={bulkState === "error" ? "alert" : "status"}
          >
            {bulkMessage}
          </span>
        )}
        {serverState === "loading" && (
          <span className="muted" role="status">
            Atualizando página…
          </span>
        )}
        {serverState === "error" && (
          <span className="error-text" role="alert">
            Não foi possível carregar esta página.
          </span>
        )}
      </div>
      {!idCheck.valid && (
        <StateView state="error">
          Erro de contrato: identificador duplicado ({idCheck.duplicateId}). Seleção desabilitada até correção.
        </StateView>
      )}
      <div className="table-scroll">
        <table>
          <caption className="sr-only">Produtos no contexto autorizado</caption>
          <thead>
            <tr>
              <th>
                <input
                  type="checkbox"
                  aria-label="Selecionar página"
                  checked={allVisibleSelected}
                  disabled={!idCheck.valid}
                  onChange={toggleAll}
                />
              </th>
              <th
                aria-sort={
                  query.sortBy === "name"
                    ? query.direction === "asc"
                      ? "ascending"
                      : "descending"
                    : "none"
                }
              >
                <button className="sort-button" onClick={() => sortBy("name")}>
                  Produto{" "}
                  {query.sortBy === "name"
                    ? query.direction === "asc"
                      ? "↑"
                      : "↓"
                    : ""}
                </button>
              </th>
              <th>ASIN</th>
              <th>SKU / oferta</th>
              <th>Situação</th>
              <th>Última observação</th>
            </tr>
          </thead>
          <tbody>
            {visible.length === 0 ? (
              <tr>
                <td colSpan={6}>
                  <StateView state="empty" />
                </td>
              </tr>
            ) : (
              visible.map((row, rowIndex) => (
                <tr
                  key={`${row.id}-${rowIndex}`}
                  tabIndex={0}
                  onDoubleClick={() => onSelect?.(row)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      onSelect?.(row);
                    }
                  }}
                >
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Selecionar ${row.name}`}
                      checked={query.selectedIds.includes(row.id)}
                      disabled={!idCheck.valid}
                      onChange={() => toggle(row.id)}
                    />
                  </td>
                  <td>
                    <button
                      className="link-button"
                      onClick={() => onSelect?.(row)}
                    >
                      {row.name}
                    </button>
                  </td>
                  <td>{row.asin}</td>
                  <td>{row.sku}</td>
                  <td>
                    <span className={`status-chip status-${row.state}`}>
                      {row.state === "unknown"
                        ? "Desconhecida"
                        : row.state === "observed"
                          ? "Observada"
                          : "Proposta"}
                    </span>
                  </td>
                  <td>{row.lastObserved ?? "Indisponível"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
      <div className="table-footer">
        <span>
          Página {query.page} de {pages} · total observado:{" "}
          {serverMode ? serverTotal : filtered.length}
        </span>
        <div>
          <button
            className="button button-subtle"
            disabled={query.page <= 1 || serverState === "loading"}
            onClick={() =>
              setQuery(nextTableQuery(query, { page: query.page - 1 }))
            }
          >
            Anterior
          </button>
          <button
            className="button button-subtle"
            disabled={
              serverMode
                ? !nextCursor || serverState === "loading"
                : query.page >= pages
            }
            onClick={() =>
              setQuery(nextTableQuery(query, { page: query.page + 1 }))
            }
          >
            Próxima
          </button>
        </div>
      </div>
    </section>
  );
}

const evidenceDownloadContext = createContext<
  ((evidenceId: string) => Promise<EvidenceDownloadResult>) | null
>(null);
const contextRefreshContext = createContext<(() => void) | null>(null);

function renderEvidenceExcerpt(text: string, highlight?: string): ReactNode {
  if (!highlight?.trim()) return text;
  const normalized = highlight.trim();
  const escaped = normalized.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const parts = text.split(new RegExp(`(${escaped})`, "ig"));
  return parts.map((part, index) => part.toLocaleLowerCase() === normalized.toLocaleLowerCase()
    ? <mark key={`${part}-${index}`} className="evidence-highlight">{part}</mark>
    : <span key={`${part}-${index}`}>{part}</span>);
}

export function EvidenceDownloadProvider({
  api,
  active,
  enabled,
  refresh,
  children,
}: {
  api: ApiClient;
  active: OperationContext | null;
  enabled: boolean;
  refresh?: () => void;
  children: ReactNode;
}) {
  const download =
    enabled && active
      ? (evidenceId: string) => api.downloadEvidence(active, evidenceId)
      : null;
  return (
    <contextRefreshContext.Provider value={refresh ?? null}>
      <evidenceDownloadContext.Provider value={download}>
        {children}
      </evidenceDownloadContext.Provider>
    </contextRefreshContext.Provider>
  );
}

export function EvidenceViewer({
  item,
  onDownload,
}: {
  item: EvidenceRef;
  onDownload?: () => Promise<EvidenceDownloadResult>;
}) {
  const [notice, setNotice] = useState("");
  const [preview, setPreview] = useState<{
    url: string;
    contentType: string;
    filename: string;
    text?: string;
  } | null>(null);
  const [previewStatus, setPreviewStatus] = useState<
    "idle" | "loading" | "error"
  >("idle");
  const previewOriginRef = useRef<HTMLButtonElement | null>(null);
  const previewContainerRef = useRef<HTMLDivElement | null>(null);
  const contextualDownload = useContext(evidenceDownloadContext);
  const download =
    onDownload ??
    (contextualDownload ? () => contextualDownload(item.id) : undefined);
  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview.url);
    },
    [preview],
  );
  const accessLabel = {
    available: "Disponível",
    forbidden: "Sem permissão",
    unavailable: "Origem indisponível",
    quarantined: "Em quarentena",
  }[item.access];
  async function openPreview(trigger?: HTMLButtonElement | null) {
    if (!download || item.access !== "available") return;
    if (trigger) previewOriginRef.current = trigger;
    setPreviewStatus("loading");
    setNotice("");
    try {
      const file = await download();
      const contentType = file.contentType || file.blob.type;
      const textual = contentType.startsWith("text/") ||
        contentType === "application/json" ||
        contentType === "application/csv" ||
        contentType === "text/csv" ||
        /\.(csv|json|txt|log)$/i.test(file.filename);
      const text = textual ? (await file.blob.text()).slice(0, 100_000) : undefined;
      setPreview((current) => {
        if (current) URL.revokeObjectURL(current.url);
        return {
          url: URL.createObjectURL(file.blob),
          contentType,
          filename: file.filename,
          text,
        };
      });
      setPreviewStatus("idle");
      setTimeout(() => previewContainerRef.current?.focus(), 0);
    } catch (error) {
      setPreviewStatus("error");
      const status = error instanceof ApiError ? error.status : 0;
      setNotice(
        status === 403
          ? "Acesso revogado ou não autorizado pelo servidor; arquivo não exposto."
          : "Não foi possível carregar a pré-visualização autorizada.",
      );
    }
  }
  async function downloadFile() {
    if (!download || item.access !== "available") return;
    setPreviewStatus("loading");
    setNotice("");
    try {
      const file = await download();
      if (typeof URL.createObjectURL === "function") {
        const url = URL.createObjectURL(file.blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = file.filename;
        anchor.click();
        setTimeout(() => URL.revokeObjectURL(url), 0);
      }
      setPreviewStatus("idle");
      setNotice(`Download autorizado concluído: ${file.filename}.`);
    } catch (error) {
      setPreviewStatus("error");
      const status = error instanceof ApiError ? error.status : 0;
      setNotice(
        status === 403
          ? "Acesso revogado ou não autorizado pelo servidor; download negado."
          : "Não foi possível baixar a evidência autorizada.",
      );
    }
  }
  function closePreview() {
    setPreview((current) => {
      if (current) URL.revokeObjectURL(current.url);
      return null;
    });
    previewOriginRef.current?.focus();
  }
  const canEmbed = Boolean(
    preview &&
    (preview.contentType.startsWith("image/") ||
      preview.contentType === "application/pdf" ||
      preview.contentType.startsWith("text/") ||
      preview.contentType.startsWith("video/") ||
      preview.contentType.startsWith("audio/")),
  );
  return (
    <article className="evidence-card">
      <div className="evidence-heading">
        <span className="eyebrow">ID {item.id} · revisão {item.revision}</span>
        <span className={`status-chip status-${item.access}`}>
          {accessLabel}
        </span>
      </div>
      <h3>{item.title}</h3>
      <p className="muted">
        Fonte: {item.source} · observado: {item.observedAt ?? "não disponível"}
      </p>
      {item.locator && (item.locator.label || item.locator.section || item.locator.anchor || item.locator.page || item.locator.line || item.locator.offset !== undefined) && (
        <p className="evidence-locator" aria-label="Localizador da evidência">
          Localizador: {item.locator.label ?? [item.locator.section && `seção ${item.locator.section}`, item.locator.page && `página ${item.locator.page}`, item.locator.line && `linha ${item.locator.line}`, item.locator.offset !== undefined && `offset ${item.locator.offset}`, item.locator.anchor && `âncora ${item.locator.anchor}`].filter(Boolean).join(" · ")}
        </p>
      )}
      {item.access === "available" && item.excerpt ? (
        <p tabIndex={0}>{renderEvidenceExcerpt(item.excerpt, item.excerptHighlight)}</p>
      ) : (
        <StateView
          state={
            item.access === "forbidden"
              ? "forbidden"
              : item.access === "quarantined"
                ? "error"
                : "empty"
          }
        >
          {item.access === "quarantined"
            ? "Conteúdo bloqueado por quarentena de segurança."
            : item.access === "unavailable" && item.observedAt
              ? `Última observação: ${item.observedAt}.`
              : undefined}
        </StateView>
      )}
      {item.access === "available" && (
        <>
          <div className="button-row">
            {download && (
              <>
                <button
                  className="button button-subtle"
                  onClick={(e) => void openPreview(e.currentTarget)}
                  disabled={previewStatus === "loading"}
                >
                  {previewStatus === "loading"
                    ? "Carregando…"
                    : "Pré-visualizar autorizado"}
                </button>
                <button
                  className="button button-subtle"
                  onClick={() => void downloadFile()}
                  disabled={previewStatus === "loading"}
                >
                  Baixar arquivo autorizado
                </button>
              </>
            )}
            <button
              className="button button-subtle"
              onClick={() =>
                setNotice(
                  "Solicitação registrada; o servidor deve revalidar autorização antes do download.",
                )
              }
            >
              Abrir revisão autorizada
            </button>
          </div>
          {preview && (
            <div
              ref={previewContainerRef}
              tabIndex={-1}
              className="evidence-preview"
              aria-label={`Pré-visualização de ${preview.filename}`}
              onKeyDown={(event) => {
                if (event.key === "Escape") {
                  event.preventDefault();
                  closePreview();
                }
              }}
            >
              <div className="button-row">
                <strong>Prévia: {preview.filename}</strong>
                <button
                  type="button"
                  className="button button-subtle"
                  onClick={closePreview}
                >
                  Fechar prévia
                </button>
              </div>
              {preview.text !== undefined ? (
                <pre className="dossier-json evidence-text-preview" tabIndex={0} aria-label={`Conteúdo textual de ${preview.filename}`}>{preview.text}{preview.text.length >= 100_000 ? "\n… conteúdo truncado para pré-visualização segura …" : ""}</pre>
              ) : canEmbed && preview.contentType.startsWith("image/") ? (
                <img src={preview.url} alt={`Pré-visualização de ${preview.filename}`} />
              ) : canEmbed && preview.contentType.startsWith("video/") ? (
                <video controls preload="metadata" src={preview.url} aria-label={`Pré-visualização de ${preview.filename}`} />
              ) : canEmbed && preview.contentType.startsWith("audio/") ? (
                <audio controls preload="metadata" src={preview.url} aria-label={`Pré-visualização de ${preview.filename}`} />
              ) : canEmbed ? (
                <iframe title={`Pré-visualização de ${preview.filename}`} src={preview.url} />
              ) : (
                <p className="muted">
                  Formato binário não incorporável; use o download autorizado
                  para abrir o arquivo.
                </p>
              )}
            </div>
          )}
          {notice && (
            <p
              className="muted"
              role={previewStatus === "error" ? "alert" : "status"}
            >
              {notice}
            </p>
          )}
        </>
      )}
      {item.action}
    </article>
  );
}

function displayComparisonValue(value: unknown): string {
  if (typeof value === "string") return value;
  try {
    return JSON.stringify(value, null, 2) ?? String(value);
  } catch {
    return String(value);
  }
}

export function VersionComparator({
  revision: inputRevision,
  onClose,
  canApprove = false,
  onApprove,
  onReject,
  onRequestChanges,
  evidenceCatalog = [],
  canAttachEvidence = false,
  onLoadEvidence,
  onAttachEvidence,
}: {
  revision: ProposalRevision;
  onClose?: () => void;
  canApprove?: boolean;
  onApprove?: (revision: ProposalRevision) => Promise<void>;
  onReject?: (
    revision: ProposalRevision,
    reason: string,
    idempotencyKey: string,
  ) => Promise<void>;
  onRequestChanges?: (
    revision: ProposalRevision,
    reason: string,
    idempotencyKey: string,
  ) => Promise<void>;
  evidenceCatalog?: EvidenceRef[];
  canAttachEvidence?: boolean;
  onLoadEvidence?: (revision: ProposalRevision) => Promise<EvidenceRef[]>;
  onAttachEvidence?: (
    revision: ProposalRevision,
    evidenceIds: string[],
  ) => Promise<void>;
}) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const originRef = useRef<HTMLElement | null>(null);
  const [approvalState, setApprovalState] = useState<
    | "idle"
    | "loading"
    | "approved"
    | "rejected"
    | "changes_requested"
    | "error"
    | "unknown"
  >("idle");
  const [approvalMessage, setApprovalMessage] = useState("");
  const [decisionReason, setDecisionReason] = useState("");
  const [decisionAction, setDecisionAction] = useState<
    "approved" | "rejected" | "changes_requested" | null
  >(null);
  const decisionKeyRef = useRef<{ key: string; id: string } | null>(null);
  const decisionRequestRef = useRef(0);
  const evidenceRequestRef = useRef(0);
  const [attachedEvidence, setAttachedEvidence] = useState<EvidenceRef[]>(
    inputRevision.evidence,
  );
  const [evidenceStatus, setEvidenceStatus] = useState<
    "idle" | "loading" | "saving" | "error"
  >("idle");
  const [evidenceMessage, setEvidenceMessage] = useState("");
  const [selectedEvidenceIds, setSelectedEvidenceIds] = useState<string[]>([]);
  const refreshContext = useContext(contextRefreshContext);
  const approvalMessageRef = useRef<HTMLParagraphElement | null>(null);
  const evidenceMessageRef = useRef<HTMLParagraphElement | null>(null);
  const attachableEvidence = evidenceCatalog.filter(
    (item) =>
      item.access === "available" &&
      !attachedEvidence.some((attached) => attached.id === item.id),
  );
  async function attachEvidence() {
    if (
      !canAttachEvidence ||
      !onAttachEvidence ||
      selectedEvidenceIds.length === 0 ||
      evidenceStatus === "saving"
    )
      return;
    const requestId = ++evidenceRequestRef.current;
    setEvidenceStatus("saving");
    setEvidenceMessage("Anexando evidências autorizadas…");
    try {
      await onAttachEvidence(inputRevision, selectedEvidenceIds);
      const refreshed = onLoadEvidence
        ? await onLoadEvidence(inputRevision)
        : [
            ...attachedEvidence,
            ...evidenceCatalog.filter((item) =>
              selectedEvidenceIds.includes(item.id),
            ),
          ];
      if (requestId !== evidenceRequestRef.current) return;
      setAttachedEvidence(refreshed);
      setSelectedEvidenceIds([]);
      setEvidenceStatus("idle");
      setEvidenceMessage(
        "Evidências anexadas à revisão; o servidor confirmou o vínculo.",
      );
    } catch (error) {
      if (requestId !== evidenceRequestRef.current) return;
      setEvidenceStatus("error");
      setEvidenceMessage(
        error instanceof ApiError
          ? error.message
          : "Não foi possível anexar as evidências.",
      );
    }
  }
  const attachmentControl =
    canAttachEvidence && onAttachEvidence
      ? {
          id: `attachment-control-${inputRevision.proposalId}-${inputRevision.revision}`,
          title: "Vincular evidências existentes",
          revision: String(inputRevision.revision),
          source: "Fontes persistidas no contexto",
          access: "unavailable" as const,
          observedAt: null,
          action: (
            <div className="evidence-attach">
              <p className="muted">
                Não há upload nesta etapa. Selecione somente fontes disponíveis
                já persistidas.
              </p>
              {attachableEvidence.length ? (
                <fieldset className="evidence-picker">
                  <legend>Fontes disponíveis</legend>
                  {attachableEvidence.map((item) => (
                    <label key={item.id}>
                      <input
                        type="checkbox"
                        checked={selectedEvidenceIds.includes(item.id)}
                        onChange={() =>
                          setSelectedEvidenceIds((current) =>
                            current.includes(item.id)
                              ? current.filter((id) => id !== item.id)
                              : [...current, item.id],
                          )
                        }
                        disabled={evidenceStatus === "saving"}
                      />
                      {item.title} · {item.source}
                    </label>
                  ))}
                </fieldset>
              ) : (
                <p className="muted">
                  Nenhuma evidência disponível para anexar.
                </p>
              )}
              <button
                className="button button-subtle"
                onClick={() => void attachEvidence()}
                disabled={
                  evidenceStatus === "saving" ||
                  selectedEvidenceIds.length === 0
                }
              >
                {evidenceStatus === "saving"
                  ? "Anexando…"
                  : "Anexar selecionadas"}
              </button>
              {evidenceMessage && (
                <p
                  ref={evidenceMessageRef}
                  tabIndex={-1}
                  className={`connection-notice ${evidenceStatus === "error" ? "error-text" : ""}`}
                  role={evidenceStatus === "error" ? "alert" : "status"}
                >
                  {evidenceMessage}
                </p>
              )}
            </div>
          ),
        }
      : null;
  const revision = {
    ...inputRevision,
    evidence: attachmentControl
      ? [...attachedEvidence, attachmentControl]
      : attachedEvidence,
  };
  useEffect(() => {
    originRef.current =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    dialogRef.current?.focus();
    return () => {
      originRef.current?.focus();
    };
  }, []);
  useEffect(() => {
    function trap(event: KeyboardEvent) {
      if (event.key !== "Tab" || !dialogRef.current) return;
      const focusable = Array.from(
        dialogRef.current.querySelectorAll<HTMLElement>(
          'button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );
      if (!focusable.length) return;
      const current = focusable.indexOf(document.activeElement as HTMLElement);
      if (current < 0) {
        event.preventDefault();
        focusable[0].focus();
        return;
      }
      if (
        (event.shiftKey && current === 0) ||
        (!event.shiftKey && current === focusable.length - 1)
      ) {
        event.preventDefault();
        focusable[
          focusLoopIndex(focusable.length, current, !event.shiftKey)
        ].focus();
      }
    }
    document.addEventListener("keydown", trap);
    return () => document.removeEventListener("keydown", trap);
  }, []);
  useEffect(() => {
    const requestId = ++evidenceRequestRef.current;
    decisionRequestRef.current += 1;
    let cancelled = false;
    setAttachedEvidence(inputRevision.evidence);
    setSelectedEvidenceIds([]);
    setEvidenceMessage("");
    if (!onLoadEvidence)
      return () => {
        cancelled = true;
      };
    setEvidenceStatus("loading");
    void onLoadEvidence(inputRevision)
      .then((value) => {
        if (!cancelled && requestId === evidenceRequestRef.current) {
          setAttachedEvidence(value.length ? value : inputRevision.evidence);
          setEvidenceStatus("idle");
        }
      })
      .catch((error) => {
        if (!cancelled && requestId === evidenceRequestRef.current) {
          setEvidenceStatus("error");
          setEvidenceMessage(
            error instanceof ApiError
              ? error.message
              : "Não foi possível consultar os anexos da revisão.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [inputRevision.proposalId, inputRevision.revision]);
  useEffect(() => {
    if (approvalMessage) approvalMessageRef.current?.focus();
  }, [approvalMessage]);
  useEffect(() => {
    if (evidenceMessage) evidenceMessageRef.current?.focus();
  }, [evidenceMessage]);
  useEffect(() => {
    if (refreshContext) refreshContext();
  }, [inputRevision.proposalId, inputRevision.revision]);
  const domainPermitted = Boolean(canApprove && revision.canDecide);
  const blockedByCostPolicy = Boolean(
    revision.costStatus === "unknown" ||
    revision.after?.cost_status === "unknown" ||
    revision.policyBlockedReason,
  );
  async function decide(action: "approved" | "rejected" | "changes_requested") {
    if (
      !domainPermitted ||
      approvalState === "loading" ||
      revision.status !== "draft"
    )
      return;
    if (action === "approved" && blockedByCostPolicy) {
      setApprovalState("error");
      setApprovalMessage(
        revision.policyBlockedReason ??
          "Aprovação bloqueada por custo desconhecido ou regra de política.",
      );
      return;
    }
    const reason = decisionReason.trim();
    if (action !== "approved" && reason.length < 10) {
      setApprovalState("error");
      setApprovalMessage(
        "Informe um motivo com pelo menos 10 caracteres para rejeitar ou solicitar ajustes.",
      );
      return;
    }
    if (action === "approved" && !onApprove) return;
    if (action === "rejected" && !onReject) return;
    if (action === "changes_requested" && !onRequestChanges) return;
    const requestId = ++decisionRequestRef.current;
    const key = `${revision.proposalId}\0${revision.revision}\0${action}\0${reason}`;
    if (!decisionKeyRef.current || decisionKeyRef.current.key !== key)
      decisionKeyRef.current = { key, id: crypto.randomUUID() };
    setDecisionAction(action);
    setApprovalState("loading");
    setApprovalMessage("Validando competência e registrando decisão…");
    try {
      if (action === "approved") await onApprove!(revision);
      else if (action === "rejected")
        await onReject!(revision, reason, decisionKeyRef.current.id);
      else await onRequestChanges!(revision, reason, decisionKeyRef.current.id);
      if (requestId !== decisionRequestRef.current) return;
      setApprovalState(action);
      setApprovalMessage(
        action === "approved"
          ? "Decisão aprovada e registrada. Nenhuma publicação externa foi feita."
          : action === "rejected"
            ? "Rejeição registrada. Nenhuma publicação externa foi feita."
            : "Solicitação de ajustes registrada. Nenhuma publicação externa foi feita.",
      );
      decisionKeyRef.current = null;
    } catch (error) {
      if (requestId !== decisionRequestRef.current) return;
      const retryable = error instanceof ApiError && error.retryable;
      setApprovalState(decisionFailureState(retryable));
      setApprovalMessage(
        retryable
          ? "Não foi possível confirmar o resultado. A decisão permanece desconhecida; recarregue o estado antes de tentar novamente."
          : error instanceof Error
            ? error.message
            : "Não foi possível registrar a decisão.",
      );
    }
  }
  const canSubmit = !blockedByCostPolicy && decisionCanSubmit(
    domainPermitted,
    revision.status,
    approvalState === "changes_requested"
      ? "approved"
      : approvalState === "rejected"
        ? "approved"
        : approvalState,
  );
  const canDecisionAction =
    domainPermitted &&
    revision.status === "draft" &&
    approvalState !== "loading" &&
    approvalState !== "unknown" &&
    approvalState !== "approved" &&
    approvalState !== "rejected" &&
    approvalState !== "changes_requested";
  const allDiffKeys = Array.from(
    new Set([...Object.keys(revision.before), ...Object.keys(revision.after)]),
  );
  const changedCount = allDiffKeys.filter(
    (k) =>
      displayComparisonValue(revision.before[k]) !==
      displayComparisonValue(revision.after[k]),
  ).length;
  return (
    <div
      className="dialog-backdrop"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose?.();
      }}
    >
      <div
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="compare-title"
        tabIndex={-1}
        ref={dialogRef}
        onKeyDown={(event) => {
          if (event.key === "Escape") onClose?.();
        }}
      >
        <div className="dialog-heading">
          <div>
            <span className="eyebrow">
              {revision.proposalId} · revisão {revision.revision}
              {revision.baseVersion ? ` · base ${revision.baseVersion}` : ""}
            </span>
            <h2 id="compare-title">Comparar versão proposta</h2>
            <p className="muted">
              {changedCount} campo(s) alterado(s) entre Antes e Depois.
            </p>
          </div>
          <button
            className="icon-button"
            aria-label="Fechar comparação"
            onClick={onClose}
          >
            ×
          </button>
        </div>
        {blockedByCostPolicy && (
          <StateView state="error">
            {revision.policyBlockedReason ??
              "Custo desconhecido relevante: aprovação bloqueada segundo política até validação econômica."}
          </StateView>
        )}
        {revision.status !== "draft" && (
          <StateView state="stale">
            Esta revisão está em estado "{proposalStatusLabel(revision.status)}
            "; verifique se existe revisão mais recente antes de decidir ou
            executar.
          </StateView>
        )}
        <div className="compare-grid">
          <section>
            <h3>Antes</h3>
            {allDiffKeys.map((key) => (
              <p key={key}>
                <strong>{key}</strong>
                <br />
                <span className="comparison-value">
                  {key in revision.before
                    ? displayComparisonValue(revision.before[key])
                    : "— (não definido)"}
                </span>
              </p>
            ))}
          </section>
          <section>
            <h3>Depois</h3>
            {allDiffKeys.map((key) => {
              const changed =
                displayComparisonValue(revision.before[key]) !==
                displayComparisonValue(revision.after[key]);
              return (
                <p key={key}>
                  <strong>{key}</strong>
                  {changed && (
                    <span className="diff-badge">
                      {key in revision.before ? "alterado" : "novo"}
                    </span>
                  )}
                  <br />
                  <mark className="comparison-value">
                    {key in revision.after
                      ? displayComparisonValue(revision.after[key])
                      : "— (removido)"}
                  </mark>
                </p>
              );
            })}
          </section>
        </div>
        <section className="comparison-evidence">
          <div className="panel-heading">
            <h3>Base factual da revisão</h3>
            <span className="status-chip status-empty">
              {revision.evidence.length} referência(s)
            </span>
          </div>
          {revision.evidence.length ? (
            <div className="evidence-list">
              {revision.evidence.map((item) => (
                <EvidenceViewer item={item} key={item.id} />
              ))}
            </div>
          ) : (
            <StateView state="empty">
              Nenhuma evidência foi vinculada a esta revisão.
            </StateView>
          )}
          <p className="muted">
            A decisão continua sujeita à autorização e revalidação no servidor;
            evidência indisponível não é tratada como confirmada.
          </p>
        </section>
        <div className="decision-reason">
          <label htmlFor="proposal-decision-reason">
            Motivo para rejeição ou ajustes{" "}
            <span className="muted">(mínimo 10 caracteres)</span>
          </label>
          <textarea
            id="proposal-decision-reason"
            value={decisionReason}
            onChange={(event) => setDecisionReason(event.target.value)}
            minLength={10}
            rows={3}
            disabled={!canDecisionAction}
            placeholder="Descreva o que deve ser corrigido ou por que a revisão não pode seguir."
          />
        </div>
        <div className="dialog-foot">
          <span
            className={`status-chip ${proposalStatusClass(revision.status)}`}
          >
            {proposalStatusLabel(revision.status)}
          </span>
          <span className="muted">Identificador {revision.payloadHash}</span>
          <div className="button-row">
            <button
              className="button button-subtle"
              disabled={!canSubmit}
              onClick={() => void decide("approved")}
              title={
                !domainPermitted
                  ? "Somente revisores e administradores autorizados podem decidir."
                  : blockedByCostPolicy
                    ? revision.policyBlockedReason ?? "Aprovação bloqueada por custo desconhecido ou política."
                    : revision.status !== "draft"
                      ? "Somente rascunhos podem ser decididos."
                      : undefined
              }
            >
              {approvalState === "loading" && decisionAction === "approved"
                ? "Registrando…"
                : approvalState === "approved"
                  ? "Aprovado"
                  : "Aprovar"}
            </button>
            <button
              className="button button-subtle"
              disabled={!canDecisionAction || decisionReason.trim().length < 10}
              onClick={() => void decide("rejected")}
            >
              {approvalState === "loading" && decisionAction === "rejected"
                ? "Registrando…"
                : "Rejeitar"}
            </button>
            <button
              className="button button-primary"
              disabled={!canDecisionAction || decisionReason.trim().length < 10}
              onClick={() => void decide("changes_requested")}
            >
              {approvalState === "loading" &&
              decisionAction === "changes_requested"
                ? "Registrando…"
                : "Solicitar ajustes"}
            </button>
          </div>
        </div>
        {approvalMessage && (
          <p
            ref={approvalMessageRef}
            tabIndex={-1}
            className={`connection-notice ${approvalState === "error" || approvalState === "unknown" ? "error-text" : ""}`}
            role={
              approvalState === "error" || approvalState === "unknown"
                ? "alert"
                : "status"
            }
          >
            {approvalMessage}
          </p>
        )}
      </div>
    </div>
  );
}

export function DemoDataBanner({
  enabled,
  connected,
}: {
  enabled: boolean;
  connected: boolean;
}) {
  return (
    <div className="demo-banner" role="note">
      <span aria-hidden="true">ⓘ</span>
      <span>
        {enabled ? (
          <>
            <strong>Demonstração local ativada.</strong> Nenhuma conta Amazon
            está conectada; os valores e referências são exemplos identificados
            e não autorizam alterações externas.
          </>
        ) : connected ? (
          <>
            <strong>Dados conectados.</strong> A origem, contexto e atualização
            são retornados pela sessão autorizada.
          </>
        ) : (
          <>
            <strong>Modo offline.</strong> A demonstração está desligada;
            conecte uma sessão autorizada para consultar dados persistidos.
          </>
        )}
      </span>
    </div>
  );
}

export function useDemoData() {
  return { contexts, metrics, products, evidence, proposal };
}

export function PermissionAction({
  context,
  required,
  children,
}: {
  context: OperationContext;
  required: OperationContext["permission"];
  children: ReactNode;
}) {
  const availability = actionAvailability(context, required);
  return (
    <button
      className="button button-primary"
      disabled={!availability.allowed}
      title={availability.reason}
    >
      {children}
    </button>
  );
}
