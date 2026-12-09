# Worker agents — dossiê de produto contextual (SPEC-14 / US-14-04)

## Objetivo

Fechar o contrato local para consultar o percurso produto → ofertas → plano,
casos/histórico e módulos de capacidade. A projeção exige o contexto completo
(operação, conta e marketplace), preserva vínculos fora do contexto como
pendência e nunca transforma um módulo não habilitado em métrica zero.

## Entregas

- `src/team_amazon/product_dossier.py`
  - `build_product_dossier`: agrega identificadores/ofertas, plano,
    histórico, módulos e `missing_data` sem consultar fontes externas;
  - `append_history`: adiciona evento com versão otimista, recusando escrita
    obsoleta ou evento duplicado;
  - estados explícitos `available`, `waiting_data`, `disabled` e
    `unavailable`; Ads sem integração fica com `metrics=None` e explicação.
- `tests/test_product_dossier.py`: seis cenários de percurso completo,
  ausência de dados, oferta fora do contexto, acesso negado, conflito de
  versão/duplicação e validação de entradas.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-14-04 Conectar plano, histórico e módulos | implementado para revisão | projeção contextual exibe responsável/próxima ação, histórico versionado e estado de cada módulo; Ads desabilitado não fornece métricas. |
| RF-14-01/RF-14-02 Identidade e estado conhecido | implementado para revisão | ASIN/SKU/oferta são preservados por conta/marketplace; incompatibilidade vira `context_mismatch` e pendência, sem rebind silencioso. |

## Verificação

```text
python -m pytest -q tests/test_product_dossier.py
6 passed in 0.12s
```

## Revisão de autorização, evidência e idempotência

- O módulo é somente projeção local: nenhuma API Amazon, Supabase, Ads ou
  credencial foi acessada; `external_mutation` permanece `not_executed`.
- Contexto incompatível e `access_allowed=False` falham fechado; o dossiê não
  expõe conteúdo de outra conta.
- Plano, histórico, ofertas e módulos ausentes carregam `missing_data`; ausência
  não é convertida em saúde, zero ou sucesso.
- `append_history` exige `expected_version` e rejeita eventos repetidos. A
  persistência/API raiz deve manter a transação, paginação, autorização de
  servidor e ligação real a casos/evidências.

## Limitações e integração pendente

Este é um contrato puro e não substitui o repositório de produtos/casos nem a
rota HTTP. Não valida documentos de atributos, não consulta status externo e
não inventa métricas de módulos futuros. A integração raiz deve mapear os
campos para armazenamento autorizado e reutilizar a versão otimista ao salvar.
