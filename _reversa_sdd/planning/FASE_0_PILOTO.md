# Team Amazon — Fase 0: Configuração do Piloto e Corte de Escopo

**Data:** 9 de dezembro de 2026  
**Referência conceitual:** [TEAM_AMAZON_PROJETO_CONCEITUAL.md](../../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md) (Seções 30, 35 e 39)  
**Revisão de integração:** [INTEGRATION_REVIEW.md](../implementation/INTEGRATION_REVIEW.md)

## 1. Contexto concreto do piloto (Fase 0)

| Parâmetro | Configuração adotada para o piloto | Origem / Observação |
|---|---|---|
| Operação (`operation_id`) | `c0fea406-ad60-490b-b0ac-9a48cc022097` | Variável `CONTROL_TOWER_PROJECT_ID` no ambiente local |
| Conta (`account_id`) | `A2AKJFWEON4V42` | Variável `AMAZON_SP_API_SELLER_ID` |
| Marketplace (`marketplace_id`) | `ATVPDKIKX0DER` (US / `sellingpartnerapi-na.amazon.com`, `us-east-1`) | Variáveis `AMAZON_MARKETPLACE_ID`, `AMAZON_SP_API_ENDPOINT`, `AMAZON_SP_API_REGION` |
| Schema de persistência | `custom_amazonrobot` (PostgreSQL com RLS contextual) | `CONTROL_TOWER_SCHEMA_NAME` e `src/team_amazon/migrations/` |
| Papéis humanos configurados | `viewer`, `operator`, `reviewer`, `publisher`, `admin` | Tokens opacos `AUTHORITY_*_TOKEN` validados somente no servidor |
| Retrato inicial observado | 15 listings importados (`15 DISCOVERABLE`, `14 BUYABLE`, 1 `WARNING 18448`) | Registrado em `INTEGRATION_REVIEW.md` |

## 2. Matriz de capacidades reais (Seção 30.2 / 30.3)

| Capacidade | Modo operacional | Escopo autorizado | Limite / Alternativa |
|---|---|---|---|
| Leitura de listings Amazon (`amazon:listings-read`) | `read_only` | Consulta paginada por conta/marketplace | Não fornece sessões, impressões, conversão nem prova de causa comercial |
| Relatórios de negócio (tráfego/pedidos) | `import` | Upload CSV com prévia, checksum e cobertura | Ausência de linhas/colunas permanece `partial`/`empty`, nunca `0` |
| Diagnóstico e entrevista inicial | `connected` (local) / `assisted` | Orquestrador + Conta + Catálogo + Inteligência | Dados ausentes viram `waiting_data` |
| Aprovações e governança de decisão | `connected` (PostgreSQL) | Revisão por versão e hash; revogação auditada | Exige papel `reviewer` ou `admin` |
| Execução e publicação de alterações | `assisted` | Preparação, envio assistido e reconciliação manual | Nenhuma escrita automática na Amazon (`write_mode: not_supported`) |
| Amazon Ads, Custom, Suporte externo, Canais externos | `unavailable` (planejado / freeze) | Somente contratos locais/read-only | Congelado para Fases 2–4 |

## 3. Estado das decisões pendentes da Seção 39 / AB-01..AB-20

- **Parametrizadas para o piloto técnico:** conta/marketplace piloto (`AB-01`), papéis e tokens por competência (`AB-03`, `AB-09`), stack/schema `custom_amazonrobot` (`AB-12`), modo assistido sem escrita externa (`AB-19`).
- **Ainda dependentes de definição do gestor antes de ampliar escopo:** seleção final dos SKUs prioritários para correção piloto (`AB-02`), custos/tributos/margem validados pelo financeiro (`AB-08`), budget de Ads/IA (`AB-10`, `AB-11`), política formal de retenção e descarte (`AB-14`) e ensaio operacional de restauração (`AB-20`).

## 4. Corte explícito de execução: Onda Ativa vs Onda Congelada (Seção 35)

Seguindo a diretriz da Seção 35.6 (*"Avançar por resultado e prontidão dos dados. Não ampliar autonomia apenas porque uma fase terminou no calendário."*):

### Onda Ativa — Fase 0 + Fase 1 MVP (S00–S15 nucleares)
Foco exclusivo de integração ponta a ponta (PostgreSQL → FastAPI → React → Browser E2E) e aceite:
1. Fundamentos, identidade/papéis, isolamento contextual e pausa/auditoria (`SPEC-01..06`, `SPEC-09..10`).
2. Entrevista adaptativa e onboarding persistido (`SPEC-11` / `US-11-01..04`).
3. Visão geral, Diagnóstico, Dossiê completo de produto (`US-14-04`), Equipe/Tarefas e Parecer humano (`SPEC-12..14`, `SPEC-19`, `SPEC-23`).
4. Central de aprovações, execução assistida e verificação pós-execução (`SPEC-07..08`, `SPEC-20`, `SPEC-15-01/02/04` em modo assistido, `SPEC-21-01/02`).
5. Acessibilidade e validação real em navegador (`SPEC-39..45`, `SPEC-47..48`).

### Onda Congelada para Aceite Posterior — Fases 2–4 (`S16`–`S22` avançadas)
Código e testes unitários existentes são preservados, mas **congelados para aceite posterior** até o fechamento com dados reais da Fase 1:
- **Fase 2 (Preparação comercial e fábrica completa):** `US-18-01..04`, `US-15-03` (submissão externa), `SPEC-29`, `SPEC-30`, `SPEC-32`, `SPEC-33`.
- **Fase 3 (Personalização e aquisição):** `US-17-01..04`, `US-16-01..04`, `US-46-03/04`, `SPEC-31`, `SPEC-34`.
- **Fase 4 (Experimentos, notificações externas e expansão multi-contexto):** `SPEC-36`, `US-24-03/04`, `US-22-04`, `US-10-03/04`.
