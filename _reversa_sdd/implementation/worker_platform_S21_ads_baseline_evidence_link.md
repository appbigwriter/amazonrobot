# Worker Platform S21 — Ads evaluation baseline evidence

## Entrega

- A avaliação de teste limitado aceita `baseline_evidence_ref` explícito e opcional.
- A referência de linha de base é validada no contexto autorizado e aparece no resultado como `baseline_linked`.
- Referências de custo e linha de base permanecem separadas, sem expor payload financeiro bruto ou inferir valores.
- Chamadas legadas sem a nova referência continuam válidas e deixam o vínculo explicitamente falso.

## Arquivos

- `src/team_amazon/api.py`
- `src/team_amazon/api_service.py`
- `tests/test_ads_audit_api.py`
- `tests/test_ads_monitoring_api.py`

## Verificação

- `python -m pytest -q tests/test_ads_audit_api.py tests/test_ads_monitoring_api.py` — executado com sucesso, incluindo roundtrip PostgreSQL.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- A qualidade causal da linha de base continua dependente da evidência fornecida; nenhuma conclusão externa é fabricada.
