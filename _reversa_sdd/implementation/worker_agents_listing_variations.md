# Worker agents — validação de famílias de variações (SPEC-15 / SPEC-28)

## Objetivo

Fechar o contrato local de variações sem agrupar produtos automaticamente,
duplicar catálogo ou inferir regras por marketplace.

## Entrega

`src/team_amazon/listing_variations.py` expõe `validate_variation_family`:

- exige parent, marketplace, tema, filhos e regra contextual;
- aceita somente temas listados na regra;
- rejeita SKU, identificador ou valor de variação duplicado;
- rejeita filho de outro marketplace;
- mantém `pending` para regra/evidência ausente e família de um único filho;
- retorna `proposal=None` e `external_mutation=not_executed`.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-15-02 Preparar ativos e variações | implementado para revisão | família válida, tema permitido, filhos únicos e evidências. |
| US-28-03 Escolher caminho de catálogo/variações | implementado para revisão | conflito/ambiguidade bloqueia sem sugerir agrupamento. |

## Verificação

```text
python -m pytest -q tests/test_listing_variations.py
9 passed in 0.05s

Regressão de agentes/domínios/orquestrador:
269 passed in 0.79s
```

## Limitações

Nenhum catálogo, Amazon, Supabase ou `.env` foi acessado. A integração raiz
deve buscar regra oficial, persistir evidência/escopo e executar eventual
proposta com autorização e reconciliação; este módulo apenas valida dados
fornecidos.
