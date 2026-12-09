# Worker agents — guarda de evidência na exposição Ads (US-46-04)

## Entrega

`build_ads_exposure_report` agora exige `source_ref` não vazio por campanha
para declarar cobertura completa. Ausência ou branco deixa a campanha em
`missing_source_campaigns`, muda o relatório para `partial` e mantém
`observed_exposure=None`; o gasto não é convertido em exposição confiável sem
origem rastreável. Referências válidas são normalizadas com `strip()`.

## Stories / critérios

| Story | Status local | Evidência |
|---|---|---|
| US-46-04 Acompanhar exposição contínua Ads | reforçado para revisão | relatório não retorna `ready`/`complete` sem fonte por campanha. |
| US-16-03 Acompanhar gasto e ajustes | reforço de qualidade | campanhas unknown/stale e sem evidência preservam cobertura parcial. |

## Verificação

- `python -m pytest -q tests/test_ads_exposure_report.py tests/test_ads_exposure_report_api.py` — **16 passed** (525 warnings FastAPI de dependência).
- `python -m pytest -q tests/test_ads_exposure_report.py tests/test_ads_exposure_report_api.py tests/test_exposure.py tests/test_exposure_api.py` — **39 passed** (735 warnings FastAPI de dependência).
- Regressão adicionada para `source_ref` em branco.

## Revisão de segurança e limites

- Autorização: relatório permanece observacional; não pausa, aumenta ou altera campanha.
- Evidência: cada campanha precisa de `source_ref` para cobertura `complete`; ausência fica explícita.
- Idempotência: função pura e determinística; não grava dados nem chama Amazon/Supabase.
- Persistência, ingestão real e políticas de retenção permanecem responsabilidade do root.
