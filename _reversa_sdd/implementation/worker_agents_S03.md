# Worker agents — S03

Revisão de contratos: agentes não concluem quando identidade, evidência ou dados necessários estão ausentes. `CatalogAgent` agora retorna `waiting_data` sem `product_id`; regressão em `tests/agents/test_specialists.py`. Referências de evidência continuam explícitas e nenhuma resposta indisponível vira fato. `python -m pytest -q`: 23 testes aprovados.

