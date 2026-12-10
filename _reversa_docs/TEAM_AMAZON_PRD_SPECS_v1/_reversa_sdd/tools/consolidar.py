"""Consolida e verifica documentação planejada; não executa a aplicação nem acessa Amazon."""

import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SDD = ROOT / "sdd"
PLAN = ROOT / "planning"

META = {
    1: ("Identidade e contexto", "R0", []),
    2: ("Modelo de dados", "R0", [1]),
    3: ("Integrações e importação", "R0/R1", [1, 2, 10]),
    4: ("Evidências, arquivos e memória", "R1", [2, 3]),
    5: ("Métricas e qualidade", "R1", [2, 3, 4]),
    6: ("Casos, tarefas e workflow", "R1", [1, 2, 4]),
    7: ("Autorização e orçamentos", "R1", [1, 2, 6]),
    8: ("Execução, reconciliação e pausa", "R1", [3, 6, 7, 10]),
    9: ("Interface, elementos e navegação", "R0/R1", [1]),
    10: ("Segurança, observabilidade e operação", "R0/R1/R4", [1]),
    11: ("Onboarding e entrevista", "R1", [1, 2, 3, 4, 9, 25, 39, 41, 42, 47]),
    12: ("Dashboard e visão geral", "R1", [5, 6, 7, 9, 39, 40, 41, 42, 44, 45]),
    13: ("Diagnósticos e caso", "R1", [4, 6, 9, 41, 42, 44, 48]),
    14: ("Produtos e dossiê", "R1", [2, 3, 4, 9, 39, 41, 42, 44, 47]),
    15: ("Studio de listings", "R2", [7, 8, 14, 28, 29, 30, 42, 43, 44, 47]),
    16: ("Crescimento e campanhas", "R3/R4", [5, 7, 8, 34, 36, 40, 41, 43, 46]),
    17: ("Personalização e programas", "R3", [31, 38, 42, 43, 47]),
    18: ("Oferta, logística e finanças", "R2", [32, 33, 40, 41, 46, 47]),
    19: ("Equipe e tarefas", "R1", [6, 9, 26, 41, 44, 45, 48]),
    20: ("Central de aprovações", "R1", [7, 8, 9, 42, 43, 44, 46]),
    21: ("Relatórios e histórico", "R1/R4", [5, 6, 8, 9, 10, 40, 41, 42, 44]),
    22: ("Configurações e integrações", "R1/R4", [1, 3, 7, 9, 10, 39, 43, 45, 47]),
    23: ("Conversa contextual", "R1", [4, 9, 25, 42, 44, 47, 48]),
    24: ("Notificações", "R1/R4", [6, 7, 8, 10, 41, 44, 47]),
    25: ("Orquestrador", "R1", [5, 6, 26]),
    26: ("Runtime de agentes e ferramentas", "R1", [4, 6, 7, 10, 37]),
    27: ("Saúde da conta e conformidade", "R1", [3, 25, 26, 37]),
    28: ("Catálogo e integridade", "R1", [3, 25, 26, 37]),
    29: ("Mercado e descoberta", "R2", [25, 26, 28, 35]),
    30: ("Conteúdo e conversão", "R2", [25, 26, 28, 29, 37]),
    31: ("Personalização e Custom", "R3", [25, 26, 28, 30, 32, 33, 37]),
    32: ("Oferta, estoque e logística", "R2", [25, 26, 28]),
    33: ("Finanças e precificação", "R2", [5, 25, 26]),
    34: ("Ads e aquisição", "R3", [7, 8, 25, 26, 28, 30, 32, 33, 35]),
    35: ("Agente de inteligência", "R1", [5, 25, 26]),
    36: ("Experimentos e crescimento", "R4", [5, 7, 8, 35]),
    37: ("Regras e conhecimento", "R1", [4, 6]),
    38: ("Programas, serviços e suporte", "R3", [25, 26, 27, 33, 37]),
    39: ("Elemento — seletor de contexto", "R0/R1", [1, 9]),
    40: ("Elemento — indicador de métrica", "R1", [5, 9]),
    41: ("Elemento — tabela, filtros e paginação", "R1", [9]),
    42: ("Elemento — visualizador de evidências", "R1", [4, 9]),
    43: ("Elemento — comparador de versões e decisão", "R1", [7, 9]),
    44: ("Elemento — linha do tempo de auditoria", "R1", [6, 9, 10]),
    45: ("Elemento — controle de pausa e retomada", "R1", [7, 8, 9]),
    46: ("Elemento — medidor de orçamento e exposição", "R1/R2/R3", [7, 9]),
    47: ("Elemento — formulário validado e anexos", "R1/R2", [4, 9]),
    48: ("Elemento — quadro de tarefas e dependências", "R1", [6, 9]),
}

PHASES = [
    ("Viabilidade", "Validar acessos, alternativas e escopo; não pressupor cobertura externa.", "G0 parcial: matriz de capacidades e decisão dos próximos spikes."),
    ("Fundamentos", "Construir identidade, dados, shell e base operacional.", "G0/G1 parcial: ADRs e isolamento demonstrados."),
    ("Dados e entrada", "Entregar importação, evidências, onboarding e conexões básicas.", "G1 parcial: origem e contexto preservados."),
    ("Medição e workflow", "Entregar métricas, casos, tarefas e regras contextualizadas.", "G1: dados rastreáveis e fluxo consistente."),
    ("Controle e runtime", "Implementar autorização, limites, runtime e despacho controlado.", "Controle negativo demonstrado antes de escrita externa."),
    ("Orquestração e diagnóstico", "Integrar Orquestrador e especialistas iniciais, entrevista e reconciliação.", "Primeiro diagnóstico com fatos, hipóteses e lacunas."),
    ("Central de comando", "Entregar páginas de operação, aprovações e controle da equipe.", "Demonstração integrada com permissão e contexto."),
    ("Aceite do MVP", "Fechar caso completo, relatórios básicos e notificações internas.", "G2: correção ponta a ponta e baseline de isolamento, auditoria e restauração antes de dados reais."),
    ("Preparação comercial", "Entregar Mercado, Logística, Finanças e visão operacional/econômica.", "Custos, capacidade e posicionamento validados."),
    ("Conteúdo e preparação", "Entregar agente de Conteúdo e studio inicial de listing.", "Ficha, lacunas e proposta revisável sem fatos inventados."),
    ("Publicação e listing", "Concluir studio, validação e publicação/reconciliação de conteúdo.", "G3: listing fiel e estado verificado."),
    ("Personalização e programas", "Entregar Custom, avaliações de programas e suporte autorizado.", "Elegibilidade e fluxo local demonstrados no escopo."),
    ("Aquisição controlada", "Entregar Ads e campanhas dentro de limites econômicos.", "G4: teste autorizado, entrega e contenção verificáveis."),
    ("Experimentação", "Entregar desenho, acompanhamento e decisão de experimentos.", "Resultado positivo, negativo ou inconclusivo rastreável."),
    ("Aprendizado e comunicação", "Ampliar relatórios e notificações sem ruído ou vazamento.", "Decisão e resultado acessíveis ao gestor."),
    ("Expansão de contexto", "Qualificar configuração de mais contas e acesso isolado.", "Nenhuma mistura de dados, moedas ou permissões."),
    ("Qualificação operacional", "Conferir segurança, custos, observabilidade e recuperação.", "Testes negativos e falhas de plataforma exercitados."),
    ("Piloto e liberação", "Demonstrar restauração, continuidade e critérios do piloto.", "G5: decisão humana de liberação com evidências."),
]

CONCEPT = {
    1: [1, 10], 2: [11, 13, 25], 3: [12, 35], 4: [7, 8, 26, 37],
    5: [2, 6], 6: [1, 7, 22], 7: list(range(25, 36)), 8: [6, 25, 26],
    9: [6, 25, 36], 10: [5, 13, 25, 35], 11: [11, 23, 25],
    12: [6, 8, 25], 13: [14, 15, 28, 29, 30], 14: [17, 31, 34, 38],
    15: [4, 14, 37], 16: [9, 12, 23], 17: list(range(11, 25)),
    18: [5, 12], 19: [6, 13], 20: [2, 14], 21: [16, 36],
    22: [8, 19, 26], 23: [7, 20], 24: [1, 7, 8, 22],
    25: [23, 25], 26: [10, 21, 24], 27: [5, 33, 35, 36],
    28: [2, 4, 6], 29: [3, 6, 8, 10, 26], 30: [3, 22],
    31: [6, 8, 10], 32: [1, 4, 10, 26], 33: [7, 10, 26],
    34: [11, 13, 15, 17, 20, 23, 34], 35: [3, 10, 25],
    36: list(range(1, 49)), 37: [3, 7, 8, 10, 37], 38: [7, 26, 38],
    39: [3, 11, 22], 40: list(range(1, 49)), 41: list(range(1, 49)), 42: [3, 37],
}

for section in [16, 17, 18, 20, 22, 23, 24, 25, 26]:
    CONCEPT[section] = sorted(set(CONCEPT[section] + list(range(39, 49))))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


def field(block, name):
    match = re.search(r"\*\*" + re.escape(name) + r":\*\*\s*([^\n]+)", block)
    return match.group(1).strip() if match else ""


def main():
    schedule_path = PLAN / "schedule.json"
    schedule = json.loads(schedule_path.read_text(encoding="utf-8")) if schedule_path.exists() else None
    scheduled = {s["id"]: s for s in schedule["stories"]} if schedule else {}
    SPRINTS = PHASES
    if schedule:
        phase_last = {n: max(s["sprint"] for s in scheduled.values() if s["phase"] == n) for n in range(len(PHASES))}
        SPRINTS = []
        for n in range(schedule["sprint_count"]):
            sprint_id = f"S{n:02d}"
            phases = sorted({s["phase"] for s in scheduled.values() if s["sprint"] == sprint_id})
            title = " / ".join(PHASES[p][0] for p in phases)
            objective = " ".join(PHASES[p][1] for p in phases)
            gates = [PHASES[p][2] for p in phases if phase_last[p] == sprint_id]
            SPRINTS.append((title, objective, " ".join(gates) or "Incremento parcial; aceitar stories sem antecipar o gate da etapa."))
    specs, stories, errors = {}, [], []
    for path in sorted(SDD.glob("[0-9][0-9]-*.md")):
        num = int(path.name[:2])
        if num in specs:
            errors.append(f"Spec duplicada: {num}")
        text = path.read_text(encoding="utf-8")
        matches = list(re.finditer(r"(?m)^### (US-(\d{2})-(\d{2}))\s*[—–-]\s*(.+)$", text))
        specs[num] = {"path": path, "text": text, "stories": []}
        if len(matches) != 4:
            errors.append(f"SPEC-{num:02d}: {len(matches)} stories, esperado 4")
        for i, match in enumerate(matches):
            block = text[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(text)]
            sid = match.group(1)
            sprint = re.search(r"S\d{2}", field(block, "Sprint"))
            points = re.search(r"\d+", field(block, "Pontos"))
            priority = re.search(r"P[012]", field(block, "Prioridade"))
            deps = re.findall(r"US-\d{2}-\d{2}", field(block, "Dependências"))
            if not (sprint and points and priority and field(block, "Dependências")):
                errors.append(f"Metadados incompletos: {sid}")
                continue
            scenario_count = len(re.findall(r"(?i)\bDad[oa]s?\b", block))
            if scenario_count < 2 or not re.search(r"(?i)\bquando\b", block) or not re.search(r"(?i)\bentão\b", block):
                errors.append(f"Cenários insuficientes: {sid}")
            if not re.search(r"(?i)tarefas", block) or not re.search(r"(?i)evidência", block):
                errors.append(f"Tarefas/evidência ausentes: {sid}")
            row = {"id": sid, "spec": num, "title": match.group(4), "sprint": sprint.group(),
                   "points": int(points.group()), "priority": priority.group(), "dependencies": deps,
                   "file": path.name}
            if schedule:
                baseline = scheduled[sid]
                row.update({"phase": baseline["phase"], "order": baseline["order"],
                            "capability_dependencies": baseline["capability_dependencies"]})
                if row["sprint"] != baseline["sprint"]:
                    errors.append(f"Sprint diverge do cenário de capacidade: {sid}")
                if field(block, "Etapa") != f"F{baseline['phase']:02d}":
                    errors.append(f"Etapa diverge do cenário: {sid}")
            stories.append(row)
            specs[num]["stories"].append(row)
    if set(specs) != set(META):
        errors.append(f"Inventário incorreto: faltam {sorted(set(META)-set(specs))}; extras {sorted(set(specs)-set(META))}")
    ids = {s["id"]: s for s in stories}
    if len(ids) != len(stories):
        errors.append("IDs de story repetidos")
    for story in stories:
        if not 0 <= int(story["sprint"][1:]) < len(SPRINTS):
            errors.append(f"Sprint inválida: {story['id']}")
        if story["points"] not in [1, 2, 3, 5, 8]:
            errors.append(f"Pontos fora de escala: {story['id']}")
        for dep in story["dependencies"]:
            if dep not in ids:
                errors.append(f"Dependência ausente: {story['id']} -> {dep}")
            elif ids[dep]["sprint"] > story["sprint"]:
                errors.append(f"Dependência futura: {story['id']} -> {dep}")
        for dep in story.get("capability_dependencies", []):
            if dep not in ids or ids[dep]["sprint"] > story["sprint"] or ids[dep].get("order", 0) >= story.get("order", 0):
                errors.append(f"Dependência de capacidade inválida: {story['id']} -> {dep}")
    if schedule:
        for sprint_id in {s["sprint"] for s in stories}:
            load = sum(s["points"] for s in stories if s["sprint"] == sprint_id)
            if load > schedule["capacity_assumption"]:
                errors.append(f"Capacidade do cenário excedida: {sprint_id} = {load}")
    visited, active = set(), set()
    def visit(key, graph):
        if key in active:
            errors.append(f"Ciclo: {key}")
            return
        if key in visited:
            return
        active.add(key)
        for dep in graph.get(key, []):
            visit(dep, graph)
        active.remove(key)
        visited.add(key)
    graph = {n: META[n][2] for n in META}
    for key in graph:
        visit(key, graph)
    visited.clear()
    graph = {s["id"]: s["dependencies"] for s in stories}
    for key in graph:
        visit(key, graph)
    for num, spec in specs.items():
        if f"RF-{num:02d}-" not in spec["text"] or f"E-{num:02d}-" not in spec["text"]:
            errors.append(f"RF/elemento ausente: SPEC-{num:02d}")
    if errors:
        print(json.dumps({"status": "errors", "errors": errors}, ensure_ascii=False, indent=2))
        raise SystemExit(1)

    def link(num, prefix=""):
        return f"[SPEC-{num:02d}]({prefix}{specs[num]['path'].name})"

    index = ["# Team Amazon — Índice de specs", "", f"**Status:** PLANEJADO. {len(specs)} specs e {len(stories)} stories; estimativas preliminares.", "",
             "Fonte: [PRD](../prd.md). Cada arquivo é a fonte das suas quatro stories e de seus elementos `E-NN-xx`.", "",
             "Dependências são de capacidade: uma spec pode entregar fundação antes de sua última story. O spike S00 é documental e não depende de componentes implementados. Páginas consomem capacidades à medida que são entregues.", "",
             "| Spec | Domínio/componente/página | Release | Sprints | Stories | Pontos | Dependências de capacidade |", "|---|---|---|---|---|---|---|"]
    for n, (title, release, deps) in META.items():
        ss = specs[n]["stories"]
        index.append(f"| {link(n)} | {title} | {release} | {', '.join(sorted({s['sprint'] for s in ss}))} | 4 | {sum(s['points'] for s in ss)} | {', '.join(link(d) for d in deps) or 'Nenhuma'} |")
    index += ["", "## Convenções", "", "- `SPEC-NN`: documento; `RF-NN-xx`: requisito; `E-NN-xx`: elemento relevante; `US-NN-xx`: story.",
              "- Elementos específicos vivem na spec dona; convenções compartilhadas na SPEC-09 e componentes reutilizáveis relevantes em SPEC-39 a SPEC-48.",
              "- Stories possuem prioridade, pontos, sprint, dependências, cenários, tarefas e evidência de entrega.",
              "- Aprovação de documento não implementa funcionalidades nem autoriza ações na Amazon.",
              "- Cada requisito `PRD-RF-NN` tem a spec de mesmo número como dona."]
    write(SDD / "README.md", "\n".join(index))

    backlog = ["# Team Amazon — Backlog consolidado", "", "**Status:** PLANEJADO. Gerado das specs; aceite e tarefas permanecem no documento de origem.", "",
               "Pontos são estimativas relativas. Dependências listadas na tabela são entre stories; as capacidades entre specs estão no índice e no plano de sprints.", "",
               "| Ordem | Story | Entrega | Spec | Etapa | Sprint | Prioridade | Pontos | Dependências explícitas |", "|---|---|---|---|---|---|---|---|---|"]
    for s in sorted(stories, key=lambda x: (x["sprint"], x.get("order", 0), x["id"])):
        backlog.append(f"| {s.get('order', '')} | {s['id']} | {s['title']} | {link(s['spec'], '../sdd/')} | F{s.get('phase', int(s['sprint'][1:])):02d} | {s['sprint']} | {s['priority']} | {s['points']} | {', '.join(s['dependencies']) or 'Nenhuma interna'} |")
    backlog += ["", f"**Total:** {len(stories)} stories, {sum(s['points'] for s in stories)} pontos preliminares.", "",
                "Nenhuma story está marcada como concluída. Reestimar e dividir itens antes de assumir compromisso de capacidade."]
    write(PLAN / "BACKLOG.md", "\n".join(backlog))
    write(PLAN / "backlog.json", json.dumps({"status": "planned", "stories": stories}, ensure_ascii=False, indent=2))

    roadmap = ["# Team Amazon — Plano de sprints", "", "**Status:** PLANEJADO — sequência proposta, sem datas de início ou compromisso de prazo.", "",
               "## 1. Premissas de planejamento", "",
               f"O plano rebalanceado contém {len(SPRINTS)} sprints S00–S{len(SPRINTS)-1:02d}. S00 é descoberta dedicada. As demais usam **capacidade hipotética máxima de 40 pontos por sprint**, sem velocidade medida nem compromisso de prazo. Cadência sugerida de duas semanas depende da equipe; não converter a sequência em prazo contratual.", "",
               "F00–F17 identificam 18 etapas funcionais, preservadas nas narrativas das specs. Cada etapa pode atravessar mais de uma sprint; uma sprint pode terminar uma etapa e iniciar outra após suas dependências. A linha Sprint de cada story é a alocação vigente; a linha Etapa identifica seu objetivo funcional.", "",
               "A distribuição respeita dependências explícitas e os incrementos de capacidade previstos até a etapa consumidora. A ordem no backlog e no schedule.json é topológica. Dentro da mesma sprint, executar provedor antes de consumidor; não presumir paralelismo quando houver dependência.", "",
               "## 2. Visão geral", "", "| Sprint | Objetivo | Stories | Pontos preliminares | Gate/saída |", "|---|---|---|---|---|"]
    for i, (title, objective, gate) in enumerate(SPRINTS):
        ss = [s for s in stories if s["sprint"] == f"S{i:02d}"]
        roadmap.append(f"| S{i:02d} — {title} | {objective} | {len(ss)} | {sum(s['points'] for s in ss)} | {gate} |")
    roadmap += ["", "## 3. Etapas funcionais e contratos de capacidade", "", "| Etapa | Tema | Sprints que a contêm |", "|---|---|---|"]
    for phase, (title, _, _) in enumerate(PHASES):
        actual_sprints = sorted({s["sprint"] for s in stories if s.get("phase", int(s["sprint"][1:])) == phase})
        roadmap.append(f"| F{phase:02d} | {title} | {', '.join(actual_sprints)} |")
    roadmap += ["",
                "- F00: matriz de acesso. F01: identidade, modelo, base operacional/shell; arquitetura suficiente antes da implementação dependente.",
                "- F02: conectores/importação → evidência → onboarding/configuração. F03: evidência → workflow/métricas/regras.",
                "- F04: workflow → autorização → runtime/dispatcher de teste. F05 termina reconciliação/pausa; só então pode habilitar escrita real autorizada.",
                "- F05: runtime → Orquestrador básico → Conta/Catálogo/Inteligência → entrevista/conversa. Fixtures de especialistas futuros são explicitadas.",
                "- F06–F07: domínio → componentes → páginas → integração. O MVP só fecha com verificação e controle de autorização.",
                "- F08: Mercado/Logística/Finanças. F09: Conteúdo e studio. F10: publicação e verificação.",
                "- F11: Custom e programas → página; sem dependência circular entre os dois. F12: prontidão/economia/controle → Ads → campanhas. F13 acrescenta experimentos.",
                "- SPEC-39 a SPEC-48: componentes independentes. Indicador em F02 usa fixtures até a medição F03; medidor F04 não presume Finanças F08/Ads F12.",
                "- Antes de G2/final de F07: isolamento, segredos, auditoria desde F01, backup/restauração básica e barreira de despacho demonstrados. F16/F17 ampliam a qualificação.",
                "- F14–F17: relatórios/comunicação, contexto, qualificação e expansão; não substituem testes dos releases anteriores.", "",
                "## 4. Plano detalhado por sprint"]
    for i, (title, objective, gate) in enumerate(SPRINTS):
        ss = sorted([s for s in stories if s["sprint"] == f"S{i:02d}"], key=lambda s: (s.get("order", 0), s["id"]))
        roadmap += ["", f"### S{i:02d} — {title}", "", f"**Objetivo:** {objective}", "",
                    "**Entrada:** stories Ready, capacidades predecessoras disponíveis, decisões bloqueadoras resolvidas e escopo de dados/autorização definido.", "",
                    "| Story | Entrega | Pontos | Fonte |", "|---|---|---|---|"]
        for s in ss:
            roadmap.append(f"| {s['id']} | {s['title']} | {s['points']} | {link(s['spec'], '../sdd/')} |")
        roadmap += ["", f"**Carga:** {len(ss)} stories / {sum(s['points'] for s in ss)} pontos preliminares. Replanejar conforme capacidade; não omitir controle ou verificação para caber.", "",
                    f"**Saída e demonstração:** {gate} Registrar cenários positivos e negativos das stories listadas; pendências reabrem o gate afetado."]
    roadmap += ["", "## 5. Gestão de capacidade e mudanças", "",
                "Na primeira reunião de planejamento, validar ou substituir a hipótese de 40 pontos pela capacidade da equipe. A distribuição atual não excede essa hipótese, mas isso não comprova que a equipe a executará. Mover uma story exige mover consumidores dependentes quando necessário. Preservar IDs e atualizar specs, backlog e schedule.json. Não converter pontos em horas nem a quantidade de sprints em prazo comercial antes desse refinamento.", "",
                "Itens distantes exigem novo refinamento. Mudanças em integração, budget, prioridade de Custom ou quantidade de contas devem ser registradas no log de decisões.", "",
                "## 6. Definições de Ready/Done", "", "Aplicam-se as definições do PRD e de cada spec. O aceite de software exige evidência de implementação; este plano é exclusivamente documental."]
    write(PLAN / "SPRINTS.md", "\n".join(roadmap))

    source = (ROOT.parent / "_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md").read_text(encoding="utf-8")
    headings = {int(n): title for n, title in re.findall(r"(?m)^## (\d+)\. (.+)$", source)}
    trace = ["# Team Amazon — Matriz de rastreabilidade", "", "**Status:** PLANEJADO. Cobertura conceitual e documental, sem alegação de implementação.", "",
             "## 1. Projeto conceitual → specs", "", "| Seção do conceito | Implementação documental prevista |", "|---|---|"]
    for n in range(1, 43):
        refs = ", ".join(link(d, "../sdd/") for d in CONCEPT[n])
        trace.append(f"| {n}. {headings[n]} | {refs} |")
    trace += ["", "## 2. PRD → spec → stories", "", "| Requisito | Spec dona | Stories | Sprints |", "|---|---|---|---|"]
    for n in META:
        ss = specs[n]["stories"]
        trace.append(f"| PRD-RF-{n:02d} | {link(n, '../sdd/')} | {', '.join(s['id'] for s in ss)} | {', '.join(sorted({s['sprint'] for s in ss}))} |")
    trace += ["", "## 3. Elementos", "", "Cada spec possui IDs `E-NN-xx` para páginas, painéis ou componentes relevantes. A SPEC-09 define convenções; SPEC-39 a SPEC-48 detalham componentes reutilizáveis em arquivos próprios. Regras e critérios são vinculados às stories da spec dona; não duplicar uma mesma story em várias specs. O inventário separado contém as rotas e elementos.", "",
              "## 4. Qualidade transversal", "", "PRD-NF-01 a PRD-NF-12 são transversais. Donos primários: SPEC-01 (isolamento), SPEC-07/08 (controle), SPEC-09 (acessibilidade), SPEC-10 (segurança/operação), SPEC-05 (qualidade de dados), SPEC-26 (runtime/custos). O plano de validação contém os cenários ponta a ponta e os gates."]
    write(PLAN / "RASTREABILIDADE.md", "\n".join(trace))

    elements = ["# Team Amazon — Inventário de páginas e elementos", "", "**Status:** PLANEJADO. Elementos possuem spec dona; componentes reutilizáveis críticos têm SPEC-39 a SPEC-48 independentes.", "", "## 1. Páginas e rotas propostas", "", "| Spec | Página | Rotas |", "|---|---|---|"]
    for n in range(11, 25):
        route = field(specs[n]["text"], "Rota proposta")
        elements.append(f"| {link(n, '../sdd/')} | {META[n][0]} | {route} |")
    elements += ["", "## 2. Componentes reutilizáveis com documento próprio", "", "| Spec | Elemento | Sprints |", "|---|---|---|"]
    for n in range(39, 49):
        ss = specs[n]["stories"]
        elements.append(f"| {link(n, '../sdd/')} | {META[n][0]} | {', '.join(sorted({s['sprint'] for s in ss}))} |")
    elements += ["", "## 3. Todos os elementos identificados", "", "| ID | Descrição e regra na spec | Spec dona |", "|---|---|---|"]
    element_ids = set()
    for n, spec in specs.items():
        for line in spec["text"].splitlines():
            match = re.search(r"\b(E-\d{2}-\d{2})\b", line)
            if not match or not line.startswith("|") or match.group() in element_ids:
                continue
            element_ids.add(match.group())
            description = " — ".join(part.strip() for part in line.strip("|").split("|") if part.strip())
            elements.append(f"| {match.group()} | {description} | {link(n, '../sdd/')} |")
    elements += ["", f"**Total:** {len(element_ids)} elementos identificados. Elementos internos do motor e agentes são componentes funcionais, não necessariamente controles visuais.", "", "As quatro stories da spec dona cobrem o elemento e sua integração. Em elementos reutilizáveis, o aceite é do contrato, estados e interação; a spec da página continua responsável pela jornada de negócio. Essa separação evita duplicar implementação ou inflar pontos do mesmo trabalho."]
    write(PLAN / "ELEMENTOS_E_PAGINAS.md", "\n".join(elements))

    readme = ["# Team Amazon — PRD, specs e planejamento", "", "**Versão:** 1.0 · **Data:** 8 de dezembro de 2026 · **Status:** PLANEJADO", "",
              f"Pacote derivado do [Projeto Conceitual](../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md). Contém {len(specs)} specs independentes, {len(stories)} stories e {len(SPRINTS)} sprints de referência S00–S{len(SPRINTS)-1:02d}, distribuídas em 18 etapas funcionais F00–F17. Nenhuma funcionalidade foi implementada nesta entrega.", "",
              "## Comece por aqui", "", "1. [PRD detalhado](prd.md): objetivos, escopo, requisitos, releases e aceite.",
              "2. [Índice de specs](sdd/README.md): componentes, páginas, elementos e agentes.",
              "3. [Plano de sprints](planning/SPRINTS.md): sequência, carga e gates.",
              "4. [Backlog de stories](planning/BACKLOG.md): todas as stories e sua origem.",
              "5. [Rastreabilidade](planning/RASTREABILIDADE.md): cobertura do conceito e do PRD.",
              "6. [Decisões e premissas](planning/DECISOES_E_PREMISSAS.md): questões a resolver antes das capacidades dependentes.",
              "7. [Validação e aceite](planning/VALIDACAO.md): cenários transversais.",
              "8. [Revisão documental](planning/REVISAO_DOCUMENTAL.md): conferências deste pacote.", "",
              "9. [Inventário de páginas e elementos](planning/ELEMENTOS_E_PAGINAS.md): rotas, componentes reutilizáveis e elementos internos.", "",
              "## Material de contexto", "", "- [Brief](newproject-brief.md)", "- [Síntese de ideação](ideation.md)", "- [Personas funcionais](personas.md)", "",
              "## Como usar", "", "Escolher o release, resolver decisões bloqueadoras, refinar stories conforme a capacidade e iniciar desenvolvimento somente com critérios de Ready. Consultar a spec dona para cenários, campos, contratos e evidências exigidas.", "",
              "As sprints usam capacidade hipotética de até 40 pontos, com estimativas relativas e sem datas. Isso não é velocidade medida nem compromisso de entrega. Contratos externos permanecem sujeitos a validação. Funcionalidades assistidas devem ser identificadas como tais.", "",
              "## Estrutura", "", "- `prd.md`: requisitos de produto.", "- `sdd/`: specs independentes e índice.", "- `planning/`: sprints, backlog, decisões, rastreabilidade e validação.", "- `planning/backlog.json`: mesmas stories em formato estruturado.", "- `tools/consolidar.py`: utilitário documental para regenerar índices e verificar referências; não é código da aplicação."]
    write(ROOT / "README.md", "\n".join(readme))

    # Verificações documentais posteriores à geração.
    checked_links = 0
    for path in ROOT.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        if text.count("```") % 2:
            errors.append(f"Cerca não balanceada: {path.name}")
        if "\ufffd" in text:
            errors.append(f"Caractere de substituição: {path.name}")
        for raw in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            target = raw.strip("<>").split("#")[0]
            if not target or re.match(r"[a-z]+://", target):
                continue
            checked_links += 1
            if not (path.parent / unquote(target)).resolve().exists():
                # O próprio relatório será criado abaixo.
                if not target.endswith("REVISAO_DOCUMENTAL.md"):
                    errors.append(f"Link ausente: {path.name} -> {target}")
    report = ["# Team Amazon — Revisão documental", "", "**Data:** 8 de dezembro de 2026.", "",
              f"**Resultado da verificação estrutural:** {'APROVADO' if not errors else 'PENDENTE'}. Esta conclusão se limita às verificações abaixo.", "",
              f"- {len(specs)} specs encontradas, numeradas de 01 a {max(META)}.", f"- {len(stories)} stories únicas, quatro por spec.",
              "- Sprint, prioridade, pontos e dependências presentes em todas as stories.",
              "- Pelo menos dois cenários Dado/Quando/Então e indicação de tarefas/evidência por story.",
              "- Dependências explícitas e de capacidade referenciam IDs existentes e respeitam ordem e sprint consumidora.",
              "- Grafo de capacidades e dependências internas sem ciclo detectado.",
              "- Requisitos RF e elementos E presentes em cada spec.",
              f"- 42 seções conceituais e {len(META)} requisitos do PRD mapeados na matriz.",
              "- Carga das sprints dentro da hipótese de até 40 pontos; precedências de capacidade conferidas no cenário rebalanceado.",
              f"- {checked_links} links locais conferidos, além de UTF-8 legível e cercas de código balanceadas.", "",
              f"**Carga total preliminar:** {sum(s['points'] for s in stories)} pontos. Não representa prazo ou capacidade aprovada.", "",
              "## Limites", "", "Não foram executados testes de aplicação, integração Amazon, carga, segurança operacional ou avaliação comercial. Não existe implementação neste pacote. A verificação de cenários é textual; aceite de comportamento depende dos testes descritos nas specs.", "",
              "A revisão de dependências verifica IDs e ordem das stories explícitas. Dependências de capacidades incrementais exigem o refinamento descrito em SPRINTS.md; não se presume que todas as capacidades de uma spec estejam completas na sua primeira sprint.", "",
              "## Revisão de coerência e correções", "",
              "A revisão cruzada identificou e corrigiu: integração de aprovação na conversa movida para a etapa F07; evidência de onboarding condicionada ao modo validado; entrega externa de notificação com autorização e estado desconhecido; baseline de auditoria e recuperação anterior ao piloto; despacho com barreira de pausa; orçamento de campanhas contínuas e atraso de gasto; gates completos de Ads; distinção entre disponibilidade/adequação/elegibilidade de Custom; fixtures de agentes futuros identificadas; dependência do workflow na reavaliação de regras. Elementos compartilhados críticos receberam specs independentes e sua fundação não duplica a implementação detalhada.", "",
              f"O planejamento foi rebalanceado em {len(SPRINTS)} sprints de referência, com hipótese de até 40 pontos por sprint. As 18 etapas F00–F17 permanecem como objetivos funcionais. Dependências de capacidade foram convertidas em precedências de incrementos para conferir a distribuição. A capacidade é uma premissa, não velocidade medida nem prazo aprovado.", "",
              "## Pendências", ""]
    report += [f"- {error}" for error in errors] if errors else ["Nenhuma inconsistência estrutural detectada nesta execução. Decisões de negócio e técnicas abertas permanecem no registro de premissas."]
    write(PLAN / "REVISAO_DOCUMENTAL.md", "\n".join(report))
    print(json.dumps({"specs": len(specs), "stories": len(stories), "points": sum(s["points"] for s in stories),
                      "local_links_checked": checked_links, "errors": errors}, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
