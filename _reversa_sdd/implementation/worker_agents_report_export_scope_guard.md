# Worker agents — guarda de escopo em exportação (US-21-04)

## Entrega

`src/team_amazon/report_exports.py` agora normaliza e valida o escopo no
pedido e no download. Escopos persistidos ausentes, chaves vazias ou valores
nulos/brancos produzem erro de contrato estável, em vez de falha genérica ou
comparação permissiva. `download_count` também precisa ser inteiro não
negativo; o download não converte silenciosamente strings ou booleanos.

## Stories / critérios

| Story | Status local | Evidência |
|---|---|---|
| US-21-04 Exportar escopo autorizado | reforçado para revisão | revalidação de escopo e contador fail-closed antes de refletir artefato. |
| US-42-03 Integrar acesso e download | reforço de segurança | dados persistidos malformados não atravessam a fronteira de download. |

## Verificação

- `python -m pytest -q tests/test_report_exports.py tests/test_report_export_metadata.py` — **14 passed** (210 warnings FastAPI de dependência).
- `python -m pytest -q tests/test_report_exports.py tests/test_report_export_metadata.py tests/test_report_export_api.py` — **15 passed** (315 warnings FastAPI de dependência).
- Regressões adicionadas para escopo ausente/nulo/branco e contador textual.

## Revisão de segurança e limites

- Autorização: `download_export` continua revalidando `access_allowed` e o contexto antes de retornar `artifact_ref`.
- Evidência: escopo inválido não é tratado como autorização implícita.
- Idempotência: contrato permanece metadata-only; contador é derivado do valor persistido validado.
- Nenhum storage, Supabase, Amazon ou `.env` foi acessado; o root ainda deve aplicar RLS e links protegidos no serviço real.
