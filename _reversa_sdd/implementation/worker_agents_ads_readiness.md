# Worker agents — readiness e avaliação de Ads

## Stories atendidas

- `assess_readiness` exige gates de catálogo, oferta, elegibilidade,
  capacidade e finanças com status `pass`, evidência, validade e versão de
  origem; gate stale/pending/fail impede prontidão.
- `prepare_campaign_plan` valida objetivo, produtos, targeting, orçamento,
  política, janela, atribuição e stop rules. Teto agregado e reserva
  concorrente são conferidos antes da proposta; nenhuma mutação Ads ocorre.
- `evaluate_delivery` preserva gasto e retorna inconclusivo para atribuição,
  janela ou cliques insuficientes; ACoS e decisão somente aparecem quando há
  dados maduros. Não há alegação causal ou garantia de vendas.

## Arquivos e verificação

- `src/team_amazon/ads_readiness.py`
- `tests/test_ads_readiness.py`: gates atuais/stale/fail, teto agregado,
  contrato de campanha, dados imaturos e avaliação madura.
- `python -m pytest -q tests/test_ads_readiness.py` — **9 passed**.
- Regressão focada dos módulos trabalhados — **144 passed**.

## Limitações

O módulo é puro e não cria campanhas, reserva orçamento externo, consulta
relatórios Ads nem pausa anúncios. Execução, autorização persistente e
reconciliação permanecem na camada de serviço/executor.
