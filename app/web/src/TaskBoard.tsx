import { useEffect, useMemo, useRef, useState } from 'react';
import { ApiClient, ApiError } from '../../ui/api';
import type { ApiTask } from '../../ui/api';
import { contextKey } from '../../ui/domain';
import type { EvidenceRef, OperationContext } from '../../ui/domain';
import { StateView } from '../../ui/components';
import { taskStatusClass, taskStatusLabel } from '../../ui/task';

export function TaskBoard({ active, tasks, cases, evidence, initialTaskId, api, connected, onReload }: { active: OperationContext | null; tasks: ApiTask[]; cases: Array<{ id: string; title: string; status: string }>; evidence: EvidenceRef[]; initialTaskId?: string; api: ApiClient; connected: boolean; onReload: () => void }) {
  const [busyTask, setBusyTask] = useState<string | null>(null);
  const [message, setMessage] = useState('');
  const [selectedEvidence, setSelectedEvidence] = useState<Record<string, string[]>>({});
  const [reassignDraft, setReassignDraft] = useState<Record<string, string>>({});
  const [newTaskCaseId, setNewTaskCaseId] = useState(cases[0]?.id ?? '');
  const [newTaskTitle, setNewTaskTitle] = useState('');
  const [newTaskAssignee, setNewTaskAssignee] = useState('');
  const [newTaskCriterion, setNewTaskCriterion] = useState('');
  const [newTaskPriority, setNewTaskPriority] = useState('0');
  const [newTaskDependsOn, setNewTaskDependsOn] = useState('');
  const [uploadCaseId, setUploadCaseId] = useState('');
  const [uploadSourceRef, setUploadSourceRef] = useState('');
  const [uploadBusy, setUploadBusy] = useState(false);
  const [downloadBusyId, setDownloadBusyId] = useState<string | null>(null);
  const [caseId, setCaseId] = useState(cases[0]?.id ?? '');
  const [verificationResult, setVerificationResult] = useState<'passed' | 'failed'>('passed');
  const [note, setNote] = useState('');
  const [verificationRefs, setVerificationRefs] = useState<string[]>([]);
  const [verificationBusy, setVerificationBusy] = useState(false);
  const [boardView, setBoardView] = useState<'grid' | 'kanban'>('grid');
  const [dragTaskId, setDragTaskId] = useState<string | null>(null);
  const messageRef = useRef<HTMLDivElement | null>(null);
  const offlineRef = useRef<HTMLDivElement | null>(null);
  const wasConnectedRef = useRef(connected);
  const requestRef = useRef(0);
  const scopeKey = active ? contextKey(active) : '';
  const canOperate = Boolean(connected && active && (active.permission === 'operate' || active.permission === 'admin'));
  const canVerify = Boolean(connected && active && (active.permission === 'approve' || active.permission === 'admin'));
  const verifiedEvidence = useMemo(() => evidence.filter((item) => item.access === 'available' && item.verificationResult === 'passed'), [evidence]);
  useEffect(() => { if (message) messageRef.current?.focus(); }, [message]);
  useEffect(() => { requestRef.current += 1; setSelectedEvidence({}); setReassignDraft({}); setCaseId(cases[0]?.id ?? ''); setNewTaskCaseId(cases[0]?.id ?? ''); setVerificationResult('passed'); setNote(''); setVerificationRefs([]); setMessage(''); setBusyTask(null); setVerificationBusy(false); if (!connected && wasConnectedRef.current) offlineRef.current?.focus(); wasConnectedRef.current = connected; }, [scopeKey, connected]);
  useEffect(() => { if (!newTaskCaseId && cases[0]?.id) setNewTaskCaseId(cases[0].id); }, [cases, newTaskCaseId]);
  useEffect(() => { if (!initialTaskId) return; const index = tasks.findIndex((task) => task.id === initialTaskId); if (index < 0) return; const timer = window.setTimeout(() => document.querySelectorAll<HTMLElement>('.task-card')[index]?.querySelector<HTMLElement>('button')?.focus(), 0); return () => window.clearTimeout(timer); }, [initialTaskId, tasks]);
  useEffect(() => {
    if (boardView !== 'kanban') return;
    const cards = Array.from(document.querySelectorAll<HTMLElement>('.kanban-grid .task-card'));
    cards.forEach((card) => { card.tabIndex = 0; card.title = canOperate ? 'Use ←/→ para mover a tarefa entre colunas' : 'Tarefa somente leitura'; });
    function moveWithKeyboard(event: KeyboardEvent) {
      if (!canOperate || !['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
      const card = (event.target as HTMLElement | null)?.closest<HTMLElement>('.kanban-grid .task-card');
      if (!card) return;
      const taskTitle = card.getAttribute('aria-label')?.replace(/^Tarefa /, '');
      const task = tasks.find((item) => item.title === taskTitle);
      const column = card.closest<HTMLElement>('.kanban-col');
      const columns = Array.from(document.querySelectorAll<HTMLElement>('.kanban-grid .kanban-col'));
      if (!task || !column) return;
      const currentIndex = columns.indexOf(column);
      const nextIndex = currentIndex + (event.key === 'ArrowRight' ? 1 : -1);
      const nextColumn = columns[nextIndex];
      if (!nextColumn) return;
      const targetStatus = dropStatus(['todo', 'in_progress', 'blocked', 'completed'][nextIndex] ?? 'todo');
      if (targetStatus === task.status) return;
      event.preventDefault();
      void transition(task, targetStatus);
    }
    document.addEventListener('keydown', moveWithKeyboard);
    return () => document.removeEventListener('keydown', moveWithKeyboard);
  }, [boardView, canOperate, tasks]);

  function failureText(failure: unknown, fallback: string) { if (!(failure instanceof ApiError)) return fallback; return failure.status === 409 ? 'A tarefa mudou no servidor. Atualize para carregar a versão mais recente.' : failure.message; }
  function toggle(values: string[], value: string) { return values.includes(value) ? values.filter((item) => item !== value) : [...values, value]; }
  async function transition(task: ApiTask, status: string) { if (!active || !canOperate) return; const evidenceIds = selectedEvidence[task.id] ?? []; if (status === 'completed' && evidenceIds.length === 0) { setMessage('Concluir exige selecionar uma evidência de verificação humana aprovada para o mesmo caso.'); return; } const requestId = ++requestRef.current; setBusyTask(task.id); setMessage(''); try { await api.transitionTask(active, task.id, status, task.version, evidenceIds); if (requestId !== requestRef.current) return; setMessage('Tarefa atualizada; a lista foi recarregada.'); onReload(); } catch (failure) { if (requestId !== requestRef.current) return; setMessage(failureText(failure, 'Não foi possível atualizar a tarefa.')); } finally { if (requestId === requestRef.current) setBusyTask(null); } }
  function dropStatus(column: string) { return column === 'todo' ? 'todo' : column === 'in_progress' ? 'in_progress' : column === 'blocked' ? 'blocked' : 'completed'; }
  function handleDrop(column: string) { const task = tasks.find((item) => item.id === dragTaskId); setDragTaskId(null); if (task && task.status !== dropStatus(column)) void transition(task, dropStatus(column)); }
  async function reassign(task: ApiTask) {
    const targetAssignee = (reassignDraft[task.id] ?? '').trim();
    if (!active || !canOperate || !targetAssignee) return;
    setBusyTask(task.id); setMessage('');
    try {
      await api.reassignTask(active, task.id, targetAssignee, task.version);
      setReassignDraft((current) => ({ ...current, [task.id]: '' }));
      setMessage(`Tarefa ${task.title} reatribuída para ${targetAssignee}.`);
      onReload();
    } catch (failure) {
      setMessage(failureText(failure, 'Não foi possível reatribuir a tarefa.'));
    } finally {
      setBusyTask(null);
    }
  }
  async function createTask(event: React.FormEvent) {
    event.preventDefault();
    if (!active || !canOperate || !newTaskCaseId || !newTaskTitle.trim() || !newTaskAssignee.trim() || !newTaskCriterion.trim()) return;
    setBusyTask('new'); setMessage('Criando tarefa vinculada ao caso…');
    try {
      await api.createTask(active, {
        caseId: newTaskCaseId,
        title: newTaskTitle.trim(),
        assignee: newTaskAssignee.trim(),
        criterion: newTaskCriterion.trim(),
        priority: Math.max(0, Math.min(100, Number(newTaskPriority) || 0)),
        dependsOn: newTaskDependsOn.split(',').map((item) => item.trim()).filter(Boolean),
      });
      setNewTaskTitle(''); setNewTaskAssignee(''); setNewTaskCriterion(''); setNewTaskDependsOn(''); setNewTaskPriority('0');
      setMessage('Tarefa criada no caso selecionado.');
      onReload();
    } catch (failure) {
      setMessage(failureText(failure, 'Não foi possível criar a tarefa.'));
    } finally {
      setBusyTask(null);
    }
  }
  async function handleUpload(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file || !active || !canOperate) return;
    setUploadBusy(true); setMessage('Enviando evidência ao servidor…');
    try {
      const contentBase64 = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
          const dataUrl = String(reader.result ?? '');
          const comma = dataUrl.indexOf(',');
          resolve(comma >= 0 ? dataUrl.slice(comma + 1) : '');
        };
        reader.onerror = () => reject(new Error('Falha ao ler arquivo local.'));
        reader.readAsDataURL(file);
      });
      const uploaded = await api.uploadEvidence(active, {
        filename: file.name,
        contentType: file.type || 'text/plain',
        contentBase64,
        caseId: uploadCaseId || undefined,
        sourceRef: uploadSourceRef.trim() || undefined,
      });
      setUploadSourceRef('');
      setMessage(`Evidência ${uploaded.filename} (${uploaded.id}) armazenada com SHA-256 ${uploaded.checksum.slice(0, 12)}…`);
      onReload();
    } catch (failure) {
      setMessage(failureText(failure, 'Não foi possível enviar a evidência.'));
    } finally {
      setUploadBusy(false);
    }
  }
  async function downloadEvidence(item: EvidenceRef) {
    if (!active || !connected) return;
    setDownloadBusyId(item.id); setMessage('');
    try {
      const file = await api.downloadEvidence(active, item.id);
      if (typeof URL.createObjectURL === 'function') {
        const url = URL.createObjectURL(file.blob);
        const anchor = document.createElement('a');
        anchor.href = url;
        anchor.download = file.filename;
        anchor.click();
        setTimeout(() => URL.revokeObjectURL(url), 0);
      }
      setMessage(`Download autorizado concluído: ${file.filename}.`);
    } catch (failure) {
      setMessage(failureText(failure, 'Não foi possível baixar a evidência.'));
    } finally {
      setDownloadBusyId(null);
    }
  }
  async function verify(event: React.FormEvent) { event.preventDefault(); if (!active || !canVerify || !caseId || note.trim().length < 10 || verificationRefs.length === 0) return; const requestId = ++requestRef.current; setVerificationBusy(true); setMessage('Registrando parecer humano…'); try { await api.verifyCase(active, caseId, verificationResult, note.trim(), verificationRefs); if (requestId !== requestRef.current) return; setMessage('Parecer humano registrado; nenhuma alteração Amazon foi feita.'); setNote(''); setVerificationRefs([]); onReload(); } catch (failure) { if (requestId !== requestRef.current) return; setMessage(failureText(failure, 'Não foi possível registrar o parecer.')); } finally { if (requestId === requestRef.current) setVerificationBusy(false); } }

  return <div className="stack"><section className="panel" aria-busy={busyTask !== null}><div className="panel-heading"><div><h2>Equipe e tarefas</h2><p className="muted">Tarefas persistidas no contexto atual. Cada transição usa a versão retornada pelo servidor.</p></div><div className="button-row"><button type="button" className="button button-subtle" onClick={() => setBoardView((v) => v === 'grid' ? 'kanban' : 'grid')}>{boardView === 'grid' ? 'Visão Kanban' : 'Visão em grade'}</button><button className="button button-subtle" onClick={onReload} disabled={!connected || busyTask !== null}>Atualizar</button></div></div>{!connected ? <div ref={offlineRef} tabIndex={-1}><StateView state="empty">Conecte uma chave de acesso para consultar tarefas.</StateView></div> : <>
    {tasks.length === 0 ? <StateView state="empty">Nenhuma tarefa persistida neste contexto.</StateView> : boardView === 'kanban' ? <div className="kanban-grid">{[
      { key: 'todo', title: 'A fazer', match: ['todo', 'pending'] },
      { key: 'in_progress', title: 'Em andamento', match: ['in_progress', 'waiting_information'] },
      { key: 'blocked', title: 'Bloqueadas', match: ['blocked'] },
      { key: 'completed', title: 'Concluídas', match: ['completed'] },
    ].map((col) => <div className={`kanban-col ${dragTaskId ? 'kanban-drop-target' : ''}`} key={col.key} onDragOver={(event) => { if (canOperate) event.preventDefault(); }} onDrop={() => handleDrop(col.key)}><h3>{col.title} ({tasks.filter((t) => col.match.includes(t.status)).length})</h3>{tasks.filter((t) => col.match.includes(t.status)).map((t) => <article className="task-card" data-task-id={t.id} key={t.id} aria-label={`Tarefa ${t.title}`} draggable={canOperate && t.status !== 'completed'} onDragStart={() => setDragTaskId(t.id)} onDragEnd={() => setDragTaskId(null)}><div className="panel-heading"><div><strong>{t.title}</strong><p className="muted">{t.assignee ?? 'Responsável não informado'} · v{t.version}</p></div><span className={`status-chip ${taskStatusClass(t.status)}`}>{taskStatusLabel(t.status)}</span></div><div className="task-meta"><span>ID: <code>{t.id}</code></span><span>Prioridade: <strong>{t.priority}</strong></span><span>{t.dependsOn.length ? `Dependências: ${t.dependsOn.length}` : 'Sem dependências'}</span></div>{t.dependsOn.length > 0 && <details><summary>Ver dependências</summary><ul>{t.dependsOn.map((dependency) => <li key={dependency}>{dependency}</li>)}</ul></details>}{t.criterion && <p className="muted">Critério: {t.criterion}</p>}{t.caseId && <p className="muted">Caso: {t.caseId}</p>}<div className="button-row">{['todo', 'pending', 'blocked', 'waiting_information'].includes(t.status) && <button className="button button-subtle" disabled={!canOperate || busyTask === t.id} onClick={() => void transition(t, 'in_progress')}>Iniciar</button>}{t.status !== 'blocked' && t.status !== 'completed' && <button className="button button-subtle" disabled={!canOperate || busyTask === t.id} onClick={() => void transition(t, 'blocked')}>Bloquear</button>}{t.status !== 'completed' && <button className="button button-primary" disabled={!canOperate || busyTask === t.id} onClick={() => void transition(t, 'completed')}>Concluir</button>}</div>{canOperate && t.status !== 'completed' && <div className="filter-row" style={{ marginTop: 4 }}><input aria-label={`Novo responsável para ${t.title}`} placeholder="Reatribuir para..." value={reassignDraft[t.id] ?? ''} onChange={(e) => setReassignDraft((c) => ({ ...c, [t.id]: e.target.value }))} disabled={busyTask === t.id} /><button type="button" className="button button-subtle" disabled={busyTask === t.id || !(reassignDraft[t.id] ?? '').trim()} onClick={() => void reassign(t)}>Reatribuir</button></div>}</article>)}</div>)}</div> : <div className="task-board-grid">{tasks.map((task) => { const eligible = verifiedEvidence.filter((item) => !task.caseId || item.caseId === task.caseId); const chosen = selectedEvidence[task.id] ?? []; return <article className="task-card" data-task-id={task.id} key={task.id}><div className="panel-heading"><div><h3>{task.title}</h3><p className="muted">{task.assignee ?? 'Responsável não informado'} · versão {task.version}</p></div><span className={`status-chip ${taskStatusClass(task.status)}`}>{taskStatusLabel(task.status)}</span></div><p className="muted">ID: <code>{task.id}</code></p><div className="task-meta"><span>{task.dependsOn.length ? `Dependências: ${task.dependsOn.length}` : "Sem dependências"}</span></div>{task.dependsOn.length > 0 && <details><summary>Ver dependências</summary><ul>{task.dependsOn.map((dependency) => <li key={dependency}>{dependency}</li>)}</ul></details>}{task.criterion && <p><strong>Critério:</strong> {task.criterion}</p>}{task.caseId && <p className="muted">Caso: {task.caseId}</p>}<div className="button-row">{['todo', 'pending', 'blocked', 'waiting_information'].includes(task.status) && <button className="button button-subtle" disabled={!canOperate || busyTask === task.id} onClick={() => void transition(task, 'in_progress')}>{busyTask === task.id ? 'Atualizando…' : 'Iniciar / retomar'}</button>}{task.status !== 'blocked' && task.status !== 'completed' && <button className="button button-subtle" disabled={!canOperate || busyTask === task.id} onClick={() => void transition(task, 'blocked')}>Bloquear</button>}{task.status !== 'waiting_information' && task.status !== 'completed' && <button className="button button-subtle" disabled={!canOperate || busyTask === task.id} onClick={() => void transition(task, 'waiting_information')}>Aguardar informação</button>}{task.status !== 'completed' && <button className="button button-primary" disabled={!canOperate || busyTask === task.id || eligible.length === 0 || chosen.length === 0} onClick={() => void transition(task, 'completed')}>Concluir</button>}</div>{canOperate && task.status !== 'completed' && <div className="filter-row" style={{ marginTop: 8 }}><input aria-label={`Novo responsável para ${task.title}`} placeholder="Reatribuir para..." value={reassignDraft[task.id] ?? ''} onChange={(e) => setReassignDraft((c) => ({ ...c, [task.id]: e.target.value }))} disabled={busyTask === task.id} /><button type="button" className="button button-subtle" disabled={busyTask === task.id || !(reassignDraft[task.id] ?? '').trim()} onClick={() => void reassign(task)}>Reatribuir</button></div>}{task.status !== 'completed' && task.caseId && <fieldset className="evidence-picker"><legend>Evidência de verificação para concluir</legend>{eligible.length ? eligible.map((item) => <label key={item.id}><input type="checkbox" checked={chosen.includes(item.id)} onChange={() => setSelectedEvidence((current) => ({ ...current, [task.id]: toggle(chosen, item.id) }))} disabled={!canOperate || busyTask === task.id} />{item.title}</label>) : <small>Registre um parecer humano aprovado para este caso antes de concluir.</small>}</fieldset>}</article>; })}</div>}
    {canOperate && cases.length > 0 && <form className="form-grid" style={{ marginTop: 16 }} onSubmit={(event) => void createTask(event)}><h3>Criar nova tarefa</h3><div className="two-column"><label>Caso<select value={newTaskCaseId} onChange={(e) => setNewTaskCaseId(e.target.value)} required disabled={busyTask !== null}>{cases.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}</select></label><label>Título<input value={newTaskTitle} onChange={(e) => setNewTaskTitle(e.target.value)} required disabled={busyTask !== null} /></label><label>Responsável / especialista<input value={newTaskAssignee} onChange={(e) => setNewTaskAssignee(e.target.value)} placeholder="ex.: catalog-specialist" required disabled={busyTask !== null} /></label><label>Critério de pronto<input value={newTaskCriterion} onChange={(e) => setNewTaskCriterion(e.target.value)} required disabled={busyTask !== null} /></label><label>Prioridade<input type="number" min="0" max="100" value={newTaskPriority} onChange={(e) => setNewTaskPriority(e.target.value)} disabled={busyTask !== null} /></label></div><label>Dependências (IDs separados por vírgula, opcional)<input value={newTaskDependsOn} onChange={(e) => setNewTaskDependsOn(e.target.value)} disabled={busyTask !== null} /></label><button className="button button-primary" disabled={busyTask !== null || !newTaskTitle.trim() || !newTaskAssignee.trim() || !newTaskCriterion.trim()}>Criar tarefa</button></form>}
  </>}{message && <div ref={messageRef} tabIndex={-1}><p className="connection-notice" role="status">{message}</p></div>}</section><section className="panel" aria-busy={uploadBusy}><div className="panel-heading"><div><h2>Evidências do contexto</h2><p className="muted">Upload seguro (CSV, TXT, PDF, PNG, JPEG, JSON até 512 KB) e download autorizado; arquivos em quarentena são bloqueados pelo servidor.</p></div></div>{connected && canOperate && <div className="form-grid"><div className="two-column"><label>Vincular a caso (opcional)<select value={uploadCaseId} onChange={(e) => setUploadCaseId(e.target.value)} disabled={uploadBusy}><option value="">Sem caso vinculado</option>{cases.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}</select></label><label>Referência da origem (opcional)<input value={uploadSourceRef} onChange={(e) => setUploadSourceRef(e.target.value)} placeholder="ex.: relatorio-fba" disabled={uploadBusy} /></label></div><label>Enviar arquivo de evidência<input type="file" accept=".csv,.txt,.pdf,.png,.jpg,.jpeg,.json,text/csv,text/plain,application/pdf,image/png,image/jpeg,application/json" onChange={(e) => void handleUpload(e)} disabled={uploadBusy} /></label></div>}{!connected ? <StateView state="empty">Conecte uma chave de acesso para consultar evidências.</StateView> : evidence.length === 0 ? <StateView state="empty">Nenhuma evidência registrada.</StateView> : <ul className="queue-list">{evidence.map((item) => <li key={item.id}><span><strong>{item.title}</strong> ({item.id})<br /><span className="muted">Fonte: {item.source} · revisão {item.revision}{item.caseId ? ` · caso ${item.caseId}` : ''}</span></span><span className="button-row"><span className={`status-chip status-${item.access}`}>{item.access === 'quarantined' ? 'Em quarentena' : item.access === 'available' ? 'Disponível' : item.access}</span><button type="button" className="button button-subtle" disabled={!connected || downloadBusyId === item.id || item.access === 'quarantined'} onClick={() => void downloadEvidence(item)}>{downloadBusyId === item.id ? 'Baixando…' : item.access === 'quarantined' ? 'Bloqueado (quarentena)' : 'Baixar arquivo'}</button></span></li>)}</ul>}</section><section className="panel"><div className="panel-heading"><div><h2>Parecer humano</h2><p className="muted">Reviewer/admin pode registrar a verificação de um caso. O parecer é evidência de revisão e não altera a Amazon.</p></div><span className={`status-chip ${canVerify ? 'status-ready' : 'status-empty'}`}>{canVerify ? 'Disponível' : 'Sem permissão'}</span></div>{!canVerify ? <StateView state="forbidden">Somente reviewer/admin pode registrar verificação.</StateView> : <form className="form-grid" onSubmit={(event) => void verify(event)}><label>Caso<select value={caseId} onChange={(event) => { setCaseId(event.target.value); setVerificationRefs([]); }} required><option value="">Selecione um caso</option>{cases.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label><label>Resultado<select value={verificationResult} onChange={(event) => setVerificationResult(event.target.value as 'passed' | 'failed')}><option value="passed">Aprovado</option><option value="failed">Reprovado</option></select></label><label>Parecer (mínimo 10 caracteres)<textarea value={note} onChange={(event) => setNote(event.target.value)} minLength={10} rows={4} required placeholder="Explique a evidência revisada e a conclusão." /></label><fieldset className="evidence-picker"><legend>Fontes ativas do caso</legend>{evidence.filter((item) => item.access === 'available' && (!item.caseId || item.caseId === caseId)).map((item) => <label key={item.id}><input type="checkbox" checked={verificationRefs.includes(item.id)} onChange={() => setVerificationRefs(toggle(verificationRefs, item.id))} />{item.title}</label>)}</fieldset><button className="button button-primary" disabled={verificationBusy || !caseId || note.trim().length < 10 || verificationRefs.length === 0}>{verificationBusy ? 'Registrando…' : 'Registrar parecer'}</button></form>}</section></div>;
}
