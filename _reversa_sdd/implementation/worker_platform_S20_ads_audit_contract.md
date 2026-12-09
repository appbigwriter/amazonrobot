# Worker Platform — S20 Ads audit contract

## Entrega

Adicionei contrato TestClient para as três fases do teste limitado Ads: prepare, monitor e evaluate. O teste prova que cada rota executa sua auditoria contextual e que o metadata auditável não inclui budget ou métricas brutas; os resultados continuam assistidos e sem mutação externa.

## Arquivos

- `tests/test_ads_audit_api.py`

## Verificação

```text
python -m pytest -q tests/test_ads_audit_api.py tests/test_exposure_api.py tests/test_ads_monitoring.py tests/test_limited_test.py
19 passed, 291 warnings in 1.26s
python -m compileall -q src/team_amazon tests
git diff --check
```

Nenhuma campanha Amazon foi acessada ou alterada.
