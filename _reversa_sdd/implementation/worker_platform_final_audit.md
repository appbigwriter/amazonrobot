# Auditoria final — Worker Plataforma

**Data:** 8 de dezembro de 2026  
**Escopo:** SPEC-01..10 e componentes SPEC-44..48  
**Regra:** só classificar como implementado o que possui comportamento local e
teste executável; nenhum relatório substitui execução.

## Implementado localmente e testado

| Spec | Stories/invariantes cobertos | Implementação |
|---|---|---|
| SPEC-01 | sessão/contexto, troca com invalidação, papéis, revogação/expiração | `context.py`, `ui_contracts.py` |
| SPEC-02 | produto/catálogo/oferta, SKU por conta/marketplace, propostas/revisões, conflito, arquivamento | `models.py` |
| SPEC-03 | matriz de viabilidade, conexão sem grant, modo assistido, prévia idempotente, rejeições, cursor/parcial | `viability.py`, `integrations.py` |
| SPEC-04 | anexos permitidos/checksum, fatos e contradições, escopo, arquivamento/retenção | `evidence.py` |
| SPEC-05 | dicionário compatível, ausência vs zero, divisão por zero, séries, comparação de moeda, margem estimada | `metrics.py` |
| SPEC-06 | abertura de caso, tarefas responsáveis, grafo acíclico, transições/verificação, prioridade, recorrência | `workflow.py` |
| SPEC-07 | simulação de autonomia, escopo/regra expirada, revogação, reserva e exposição desconhecida | `execution.py`, `components.py` |
| SPEC-08 | pré-condição/revisão, idempotência, reconciliação confirmada/parcial/desconhecida, compensação assistida | `execution.py`, `components.py` |
| SPEC-09 | shell, indicadores/tabelas, diff/revisão, ação desabilitada, recuperação de blocos | `ui_contracts.py` |
| SPEC-10 | auditoria correlacionável, saneamento, loop/custo, isolamento, backup/restore sem reenvio | `security.py` |
| SPEC-44 | ordenação estável, filtro/paginação, cobertura parcial, detalhe autorizado | `components.py` |
| SPEC-45 | pausa solicitada/confirmada idempotente, snapshot obsoleto, retomada com revalidação | `components.py` |
| SPEC-46 | envelope, reservas/estimativa/margem, qualidade e moeda | `components.py`, `execution.py` |
| SPEC-47 | validação, upload rejeitado/confirmado, rascunho otimista, schema não confirmado | `components.py` |
| SPEC-48 | cartões, dependências visíveis, transição com evidência, revisão concorrente, reatribuição | `components.py` |

Testes específicos: `tests/test_platform_runtime.py` — 19 casos.

## Adiado/bloqueado conscientemente

- Persistência transacional, migrações, paginação HTTP e autenticação real.
- Secret manager e política de retenção operacional aprovadas.
- Integração Amazon/Seller Central, leitura real, publicação ou escrita externa.
- UI React completa: foco, anúncios, teclado e recuperação visual ainda exigem
  ligação aos contratos puros.
- Dados econômicos/Ads e reconciliação com fonte externa.
- Supabase: **nenhuma leitura ou escrita feita**. O `.env` atual foi declarado
  de outra aplicação; aguarda schema `custom_amazonrobot` e ambiente confirmado.

Todos os adiamentos mantêm o modo `mock`/`assisted`; não há alegação de acesso
ou resultado Amazon real.

## Verificação final exata

Executado na raiz do repositório:

```text
python -m pytest -q
36 passed in 0.09s

python -m unittest discover -s tests -p 'test_platform_runtime.py' -v
Ran 19 tests in 0.001s — OK

python -m compileall -q src/team_amazon tests
OK (sem saída/erros)
```

## Fronteira de contratos

`src/team_amazon/shared_bridge.py` importa `ContextScope`, `Finding` e demais
contratos de `app/contracts`. O runtime contém entidades de domínio; mensagens
entre runtime/agentes/UI atravessam a ponte serializável, evitando duplicar a
fronteira compartilhada.
