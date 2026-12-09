# Worker Platform S21 — Ads future timestamp guard

## Entrega

- Leituras `observed_at` futuras agora falham com `observed_at_future` em vez de serem tratadas como gasto atual.
- A proteção evita que uma leitura com relógio inválido mas aparentemente fresca libere aumento de exposição.
- O comportamento existente para gasto ausente, política alterada e leitura antiga permanece inalterado.

## Arquivos

- `src/team_amazon/ads_monitoring.py`
- `tests/test_ads_monitoring.py`

## Verificação

- `python -m pytest -q tests/test_ads_monitoring.py` — executado com sucesso.
- `python -m compileall -q src/team_amazon tests` — OK.
- `git diff --check` — OK.

## Pendências

- A origem de relógio externo e sincronização de campanhas continua fora do escopo; a API permanece somente de leitura/encaminhamento.
