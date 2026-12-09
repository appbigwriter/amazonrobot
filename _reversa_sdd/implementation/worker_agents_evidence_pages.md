# Worker agents — paginação de contexto de evidências (SPEC-04)

## Objetivo

Expor fatos e citações em páginas determinísticas, mantendo isolamento por
operação, motivos de pendência e ausência de conteúdo bruto.

## Entregas

- `src/team_amazon/evidence.py`: `retrieve_context_page` ordena atributos,
  pagina por cursor/limite, filtra citações dos fatos da página e retorna
  `total_facts`, `next_cursor` e cobertura; escopo inválido continua pendente.
- `tests/test_evidence_contracts.py`: seis cenários de paginação, cursor,
  limite, escopo e citações.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-04-03 Recuperar contexto com citações | reforçado | páginas preservam referências e isolamento de operação. |
| US-04-04 Gerir ciclo de ativos | reforçado | evidência descartada/fora de escopo não vira fato utilizável em página. |

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
6 passed in 0.07s
```

## Limites e autorização

- Nenhum download, Amazon, Supabase, credencial ou armazenamento externo foi
  acessado.
- O store continua in-memory; serviço raiz deve paginar armazenamento real,
  aplicar autorização de download e preservar retenção/escopo transacionais.
