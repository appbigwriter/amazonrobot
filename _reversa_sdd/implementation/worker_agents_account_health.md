# Worker agents — saúde da conta e conformidade

## Stories atendidas

- `assess_account_health` inventaria avisos com origem, data, escopo,
  severidade, evidências, regras e documentos; acesso ausente retorna
  cobertura `unavailable` e saúde `unknown`, nunca selo saudável.
- Regras com aplicabilidade desconhecida ou de outro marketplace e documentos
  faltantes permanecem pendências; não são convertidas em obrigações
  confirmadas nem reconstruídas.
- Rascunhos de suporte carregam `send_status=not_sent` e exigem autorização;
  nenhuma mensagem externa é enviada.
- `verify_resolution` diferencia estado posterior confirmado de simples
  submissão/processing e mantém a ocorrência em verificação até evidência.

## Arquivos e verificação

- `src/team_amazon/account_health.py`
- `tests/test_account_health.py`: aviso observado, ausência de acesso,
  regra regional/documento faltante, resolução posterior e shapes inválidos.
- `python -m pytest -q tests/test_account_health.py` — **8 passed**.
- Regressão focada dos módulos trabalhados — **135 passed**.

## Limitações

O módulo usa fatos fornecidos/fixtures, não acessa Seller Central, não garante
aprovação e não envia suporte. Persistência, identidade e autorização de
consulta continuam responsabilidade da camada de serviço.
