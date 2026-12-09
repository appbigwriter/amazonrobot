# Worker Platform — S21 Ads consolidation hardening

## Escopo

Revisão do contrato local de consolidação de envelopes de exposição ligado a
US-46-01, US-46-02 e US-46-04. O cálculo continua somente leitura e não cria
autorização nem mutação Amazon.

## Implementado

- `consolidate_envelopes` rejeita itens que não sejam mappings.
- Moedas são validadas como códigos alfabéticos de três caracteres e
  normalizadas para maiúsculas antes da comparação.
- Períodos exigem datas ISO válidas e intervalo não invertido antes da
  consolidação; períodos incompatíveis continuam bloqueando a soma.
- Valores `available_exposure` precisam ser finitos e conversíveis para
  `Decimal`, preservando valores negativos de excesso sem truncamento.
- O campo `guaranteed` é validado como booleano para evitar que strings ou
  números sejam tratados como garantia.
- Casos desconhecidos continuam bloqueando o saldo, com
  `reason=exposure_unknown`.

## Arquivos

- `src/team_amazon/exposure.py`
- `tests/test_exposure.py`

## Verificação

- `python -m pytest -q tests/test_exposure.py` — 19 passed.
- `python -m pytest -q tests/test_exposure.py tests/test_exposure_api.py tests/test_ads_readiness.py tests/test_ads_monitoring.py tests/test_ads_exposure_report.py tests/test_ads_exposure_report_api.py tests/test_ads_history_api.py tests/test_ads_unverified_envelope_api.py tests/test_budget_persistence.py` — 68 passed.
- `python -m compileall -q src/team_amazon tests` — passou.
- `git diff --check` — passou.

## Pendências

US-46 continua parcial no ledger: este incremento cobre a validação local do
contrato e seus cenários sintéticos. Vigência de modelo econômico, fonte real
de Ads e teto nativo permanecem dependentes de capacidades/autorização
externas; nenhuma integração ou escrita externa foi executada.
