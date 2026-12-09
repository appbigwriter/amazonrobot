# Worker Platform — S20 Ads exposure preview audit

## Entrega

`POST /api/ads/exposure/preview` agora registra `ads:exposure-preview` depois de validar contexto e calcular o snapshot. A auditoria contém somente revisão da política, estado de freshness e bloqueio de aumento; valores de limite/gasto, reservas e estimativas não são copiados. O endpoint continua estritamente read-only, com `external_mutation=false`.

## Arquivos

- `src/team_amazon/api.py`
- `tests/test_exposure_api.py`

## Verificação

```text
python -m pytest -q tests/test_exposure_api.py tests/test_exposure.py tests/test_ads_exposure_report.py
19 passed, 194 warnings in 0.93s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma campanha, orçamento ou integração Amazon foi alterada.
