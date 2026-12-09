# Worker Plataforma — S07 (componentes 44–48)

## Stories/componentes

- SPEC-44: ordenação estável por fato/evento, filtros e paginação.
- SPEC-45: pausa solicitada/confirmada, idempotência e geração na retomada.
- SPEC-46: envelope com gasto, estimativa, reservas, margem e saldo textual.
- SPEC-47: formulário tipado com campos obrigatórios e erros associados.
- SPEC-48: quadro com cartões, dependências e conclusão condicionada a evidência.

## Arquivos

`src/team_amazon/components.py` e cenários em `tests/test_platform_runtime.py`.

## Verificação

`python -m unittest discover -s tests -p 'test_*.py' -v` → 17/17 aprovados;
`python -m compileall -q src/team_amazon tests` sem erros.

## Limites

São contratos/serviços puros do domínio. Foco, anúncios acessíveis, persistência
do cursor e autorização server-side devem ser conectados pela UI/backend; o
componente não declara sucesso antes da resposta do motor.
