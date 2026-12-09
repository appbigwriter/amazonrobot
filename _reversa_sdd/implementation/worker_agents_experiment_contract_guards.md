# Worker agents — guards do contrato de experimentos (SPEC-36)

## Entrega

`draft_experiment` agora normaliza design, população e referências, deduplica
sets/listas de forma determinística e rejeita refs não textuais. Planos não
ficam `ready` por objetos truthy usados como proposal/policy; erros retornam
códigos estáveis e nenhuma intervenção é executada.

## Verificação

- `python -m pytest -q tests/test_experiments.py`
- Resultado: testes focados verdes.

## Limitações

O módulo continua local/review-only: não inicia experimento, não escreve
Amazon/Ads e não valida políticas externas ou suficiência estatística.

`evaluate_experiment` também normaliza `observed_effect` e rejeita tipos não
textuais antes de classificar resultado.

`monitor_guardrails` normaliza `now` para UTC e rejeita tipos não datetime,
evitando comparações de timestamps com fusos incompatíveis.

`authorize_start` normaliza IDs/version da proposta antes do binding; aprovação
e igualdade de versão continuam obrigatórias.

Bindings ausentes não podem coincidir por `None`: proposal ref e versão
textuais não vazios são pré-requisitos de qualquer autorização.

`evaluate_experiment` exige identidade, versão e design válidos antes de
classificar resultado, impedindo avaliação favorável de mapas incompletos.
Design textual é normalizado antes de decidir causalidade observacional.
Avaliações preservam evidências do desenho e do resultado, deduplicadas em
ordem determinística.

Drafts usam cópia profunda de `guardrails` e `decision_rules`, evitando que a
mutação do payload original altere um plano já preparado.

Avaliações também isolam profundamente `decision_rules` no snapshot do
resultado.

`monitor_guardrails` marca timestamps futuros como `protection_data_future` e
pausa, evitando tratar relógio inconsistente como proteção fresca.
