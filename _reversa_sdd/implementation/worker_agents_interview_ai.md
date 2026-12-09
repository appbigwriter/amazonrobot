# Worker agents — interview AI advice

## Stories atendidas

- `advise_operation` encapsula uma entrevista operacional somente de diagnóstico
  no Responses API, com saída JSON Schema estrita.
- O payload de fatos aceita apenas chaves autorizadas (`FACT_KEYS`); chaves
  desconhecidas não entram no request. Referências de evidência retornadas pelo
  modelo também são filtradas para referências fornecidas.
- As instruções distinguem fatos, hipóteses e lacunas, orientam perguntas em
  português e permitem avaliar Custom/Ads somente com evidência recebida. O
  modelo não recebe autorização para alterar escopo, orçamento, listing ou
  executar ferramentas, e não pode prometer vendas.
- Proteções de transporte: `store=false`, `max_output_tokens=1400`, limite de
  entrada de 32.000 bytes UTF-8, nenhum acesso a `.env` dentro da função e
  erros de conexão/status/JSON expostos somente como códigos estáveis.

## Arquivos e evidências

- `src/team_amazon/interview_ai.py`: contrato, whitelist, validação e cliente
  HTTP Responses API.
- `tests/test_interview_ai.py`: mock do provedor cobrindo schema estrito,
  `store=false`, limite de tokens, remoção de fatos sensíveis, filtro de
  evidência, configuração/status inválidos e payload não-objeto.
- Verificação focada: `python -m pytest -q tests/test_interview_ai.py
  tests/test_marketplace.py tests/test_recommendations.py` — **15 passed**.
- Regressão de agentes/orquestrador: `python -m pytest -q tests/agents
  tests/test_orchestrator.py` — **18 passed**.
- API existente (fora deste escopo): `python -m pytest -q tests/test_api.py` —
  **5 passed**; `compileall` do módulo e testes também concluídos.

## Limitações e revisão

- A função não persiste conversa, não implementa cache por `command_id` e não
  altera rotas; o root deve integrá-la ao serviço persistente.
- A chave `api_key` é usada somente no header de backend; não é lida de env,
  refletida na saída ou incluída no input do modelo.
- O cliente envia fatos autorizados fornecidos pelo chamador; autorização de
  contexto, identidade e escopo continuam sendo responsabilidade do serviço.
- Nenhuma chamada real, mutação Amazon, Ads, Custom, matrícula ou publicação é
  feita pelos testes.
