# Worker agents — readiness de Custom/personalização

## Stories atendidas

- `assess_custom` separa necessidade, disponibilidade regional, adequação do
  produto e elegibilidade da conta; documentação/regra sem confirmação local
  fica `pending`, enquanto região indisponível, conta inelegível ou produto
  inadequado fica `not_recommended`.
- `build_custom_model` exige entradas rotuladas, restrições, fabricabilidade,
  custo adicional e prazo; opções incompletas não ficam ativáveis.
- `validate_custom_selection` rejeita campos obrigatórios ausentes, valores
  fora da lista, texto acima do limite e opções não fabricáveis.
- `verify_custom_flow` compara captura do comprador com especificação de
  produção e reprova perda de campo; não coleta dados pessoais adicionais,
  adere a programa ou executa implantação.

## Arquivos e verificação

- `src/team_amazon/custom_readiness.py`
- `tests/test_custom_readiness.py`: elegibilidade regional, modelo incompleto,
  restrições, seleção e transmissão comprador→produção.
- `python -m pytest -q tests/test_custom_readiness.py` — **8 passed**.
- Regressão focada dos módulos trabalhados — **152 passed**.

## Limitações

O módulo não confirma disponibilidade real do Amazon Custom, não adere a
programas, não envia pedido comercial e não substitui validação de logística,
finanças ou produção.
