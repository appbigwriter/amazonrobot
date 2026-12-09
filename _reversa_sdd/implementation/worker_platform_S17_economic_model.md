# Worker Platform — S17 / US-18-02 (modelo de custos)

## Resultado

O modelo econômico agora preserva a diferença entre custo zero declarado e custo ausente. `EconomicInputs.missing_costs` identifica explicitamente componentes não observados (por exemplo, frete), e o cálculo retorna `status=estimated`, `missing_costs` e aviso de lacuna sem inferir margem completa. As estimativas persistidas em evidência contextual recebem `economic_version`, moeda, data de observação, componentes e memória de cálculo.

## Arquivos

- `src/team_amazon/economics.py`: campo estrito `missing_costs` e resultado estimado fail-closed.
- `src/team_amazon/api_service.py`: versionamento sequencial por produto na evidência contextual e retorno dos componentes.
- `tests/test_economics.py`: custo logístico ausente explicitamente identificado.
- `tests/test_economics_api.py`: contrato HTTP de persistência/versionamento, leitura e isolamento contextual.

## Verificação

- `python -m compileall -q src/team_amazon tests/test_economics.py tests/test_economics_api.py` — passou.
- `python -m pytest -q tests/test_economics.py tests/test_economics_api.py` — **17 passed**.

## Estado da story

`US-18-02` permanece `pending_review`: a composição declarada e as lacunas são verificáveis e não há conversão FX ou ação externa, mas custos reais de fontes autorizadas e validação financeira humana continuam fora deste slice.

## Limites

Nenhum valor ausente é transformado em zero implicitamente. O resultado é uma estimativa por item, não lucro líquido, margem confirmada ou autorização para Ads/publicação.
