import { describe, expect, it } from 'vitest';
import { acceptContextResponse, canAdvanceWorkflow, comparisonAllowed, decisionCanSubmit, decisionFailureState, idempotencyKey, metricDisplay, nextTableQuery, shouldCreateIntent, uniqueRowIds } from '../../app/ui/domain';
import { contexts } from '../../app/ui/fixtures';

describe('contratos de UI', () => {
  it('não transforma valor ausente em zero', () => {
    expect(metricDisplay({ id: 'visits', label: 'Visitas', value: null, unit: 'visitas', state: 'empty', period: 'demo', updatedAt: null, source: null, definition: 'fixture' })).toBe('Indisponível');
  });

  it('invalida página e seleção quando filtro muda', () => {
    const query = nextTableQuery({ search: '', sortBy: 'name', direction: 'asc', page: 3, pageSize: 10, selectedIds: ['x'], queryVersion: 4 }, { search: 'sku' });
    expect(query.page).toBe(1);
    expect(query.selectedIds).toEqual([]);
    expect(query.queryVersion).toBe(5);
  });

  it('descarta resposta de contexto antiga e identifica IDs duplicados', () => {
    const state = { active: contexts[0], requested: contexts[1], requestId: 2, status: 'pending' as const };
    expect(acceptContextResponse(state, 1, contexts[0])).toEqual(state);
    expect(uniqueRowIds([{ id: 'a' }, { id: 'a' }])).toEqual({ valid: false, duplicateId: 'a' });
  });

  it('bloqueia comparação de métricas incompatíveis', () => {
    expect(comparisonAllowed({ period: 'P1', definition: 'D', source: 'S' }, { period: 'P2', definition: 'D', source: 'S' }).allowed).toBe(false);
  });

  it('não cria duas intenções com a mesma chave', () => {
    const keys = new Set<string>();
    const key = idempotencyKey('acct-demo:br', 'pergunta', 1);
    expect(shouldCreateIntent(keys, key)).toBe(true);
    expect(shouldCreateIntent(keys, key)).toBe(false);
  });

  it('exige evidência para concluir workflow', () => {
    expect(canAdvanceWorkflow('verifying', 'completed', false).allowed).toBe(false);
    expect(canAdvanceWorkflow('verifying', 'completed', true).allowed).toBe(true);
  });

  it('mantém decisão desconhecida após falha repetível e bloqueia duplicata', () => {
    expect(decisionFailureState(true)).toBe('unknown');
    expect(decisionFailureState(false)).toBe('error');
    expect(decisionCanSubmit(true, 'draft', 'idle')).toBe(true);
    expect(decisionCanSubmit(true, 'draft', 'loading')).toBe(false);
    expect(decisionCanSubmit(true, 'draft', 'unknown')).toBe(false);
  });
});
