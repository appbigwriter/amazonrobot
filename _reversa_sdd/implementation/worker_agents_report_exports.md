# Worker agents — exportação autorizada de relatórios (SPEC-21 US-21-04)

## Objetivo

Criar contrato local de export job com escopo, expiração e revalidação de
acesso, sem gerar arquivo ou expor referência a conta não autorizada.

## Entrega

`src/team_amazon/report_exports.py` expõe:

- `request_export`: cria metadados `requested`, escopo e TTL limitado;
- `complete_export`: marca `ready` somente antes do vencimento, mantendo
  artifact separado;
- `download_export`: reaplica contexto/autorização, nega revogado/estrangeiro,
  expira conteúdo fora do TTL e informa `secrets_included=False`.

## Story coberta

| Story | Status local | Evidência |
|---|---|---|
| US-21-04 Exportar escopo autorizado | implementado para revisão | estado, expiração, acesso negado e ausência de segredo cobertos em 8 testes. |

## Verificação

```text
python -m pytest -q tests/test_report_exports.py
8 passed in 0.06s

Regressão de agentes/domínios/orquestrador:
328 passed in 1.07s
```

## Limitações

Nenhum arquivo, storage, Supabase ou serviço externo foi acessado. O root deve
ligar o artifact a storage protegido, aplicar RLS/escopo no servidor, registrar
download/auditoria e revogar links reais.
