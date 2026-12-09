# Worker Platform — S21 — requisitos obrigatórios do schema Amazon

## Escopo

Validar a lista `required` do documento Product Type Definition antes de
expor campos ao formulário contextual.

## Implementado

- rejeita `required` que não seja lista;
- rejeita nomes não string, vazios ou maiores que 200 caracteres;
- rejeita nomes duplicados para evitar pendências ambíguas;
- mantém o documento como inválido, sem materializar requisitos parciais;
- adiciona cobertura mockada para quatro formatos inválidos.

## Arquivos

- `src/team_amazon/amazon_schema.py`
- `tests/test_amazon_schema.py`

## Verificação

- `python -m pytest tests/test_amazon_schema.py -q` — 18 passed.
- `python -m compileall -q src/team_amazon tests/test_amazon_schema.py` — OK.
- `git diff --check` — OK.

## Pendências

- Validação contra documento Product Type Definition real permanece dependente
  de acesso autorizado; este slice usa somente MockTransport.
