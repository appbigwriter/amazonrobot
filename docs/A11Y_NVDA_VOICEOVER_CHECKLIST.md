# Checklist Manual de Acessibilidade com Leitor de Tela (`GAP-13` / `US-39-04`, `US-40-04`, `US-44-04`)

As verificações automatizadas no Chrome headless CDP (`tests/test_browser_e2e.py`) garantem foco em modais, trap de teclado, regiões `aria-live`, rótulos associados e ausência de controles sem nome acessível.  
Este roteiro documenta a **validação assistiva humana obrigatória** com leitor de tela real antes da liberação ampla.

## Ambientes-alvo
- **Windows:** NVDA (versão atual) + Microsoft Edge ou Google Chrome.
- **macOS:** VoiceOver + Safari ou Google Chrome.

## Roteiro de Conferência por Fluxo
1. **Landmark & Contexto (`US-39-04`):**
   - Pressionar `Tab` até `<select>` de **Contexto ativo**.
   - Confirmar leitura do rótulo completo (`Conta · Marketplace`), unidade monetária e anúncio em `aria-live` após confirmação do servidor (sem confirmação otimista em caso de erro `403`).
2. **Visão Geral & Métricas (`US-40-04`):**
   - Navegar pelos cartões (`MetricCard`), confirmar anúncio do título, valor (ou `Indisponível`), unidade, período e resumo expandível `<details>Definição e origem</details>`.
3. **Modal de Comparação & Aprovação (`US-43-04`):**
   - Abrir comparação em `/aprovacoes` → botão **Comparar**.
   - Confirmar anúncio de `role="dialog"` (`Comparar versão proposta`), retenção do foco dentro do diálogo via `Tab`/`Shift+Tab`, anúncio da mensagem de erro caso motivo tenha menos de 10 caracteres, e retorno do foco ao botão de origem ao pressionar `Escape`.
4. **Tabela, Tarefas e Evidências (`US-41-04`, `US-42-04`, `US-48-04`):**
   - Operar ordenação e seleção da tabela de produtos apenas com teclado (`Enter`/`Espaço`).
   - Em `/equipe`, validar transição de tarefa, feedback em `role="status"`, upload e bloqueio acessível de evidência `Em quarentena`.
5. **Auditoria, Pausa & Notificações (`US-44-04`, `US-45-04`):**
   - Em `/configuracoes`, validar leitura da timeline de auditoria, barreira de pausa e foco em `role="alert"` quando houver conflito `409`.
   - Em `/notificacoes`, confirmar leitura do agrupamento, histórico de entrega e anúncio `assertive` em falhas.

| Verificador | Sistema / Leitor | Data | Resultado | Observações |
|---|---|---|---|---|
| *(pendente)* | NVDA / VoiceOver | — | Pendente | Execução humana requerida para aceite final |
