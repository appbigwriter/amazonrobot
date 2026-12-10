"""Distribui o backlog documental por capacidade hipotética, preservando dependências."""

import json
import re
from collections import defaultdict
from pathlib import Path

from consolidar import META

ROOT = Path(__file__).resolve().parents[1]
CAPACITY = 40  # cenário de referência, não velocidade medida ou compromisso


def main():
    rows = json.loads((ROOT / "planning/backlog.json").read_text(encoding="utf-8"))["stories"]
    if any("**Etapa:**" in p.read_text(encoding="utf-8") for p in (ROOT / "sdd").glob("[0-9][0-9]-*.md")):
        raise SystemExit("Refinamento já aplicado; altere o planejamento explicitamente antes de repetir.")
    lookup = {r["id"]: r for r in rows}
    by_spec = defaultdict(list)
    for row in rows:
        row["phase"] = int(row["sprint"][1:])
        by_spec[row["spec"]].append(row)
    edges = {}
    for row in rows:
        deps = set(row["dependencies"])
        # Para um incremento, consumir o prefixo do provedor previsto até sua etapa.
        # Capacidades futuras opcionais não bloqueiam uma página básica.
        for provider in META[row["spec"]][2]:
            deps.update(p["id"] for p in by_spec[provider] if p["phase"] <= row["phase"])
        edges[row["id"]] = deps
    ordered, done = [], set()
    while len(done) < len(rows):
        ready = [r for r in rows if r["id"] not in done and edges[r["id"]] <= done]
        if not ready:
            raise SystemExit("Ciclo no planejamento por capacidades")
        row = min(ready, key=lambda r: (r["phase"], r["id"]))
        ordered.append(row)
        done.add(row["id"])
    sprint, load = 1, 0
    for position, row in enumerate(ordered):
        if row["phase"] == 0:
            row["sprint"] = "S00"
        else:
            if load + row["points"] > CAPACITY:
                sprint += 1
                load = 0
            row["sprint"] = f"S{sprint:02d}"
            load += row["points"]
        row["order"] = position + 1
        row["capability_dependencies"] = sorted(edges[row["id"]] - set(row["dependencies"]))
    schedule = {"status": "planned", "capacity_assumption": CAPACITY, "measured_velocity": False,
                "sprint_count": sprint + 1, "stories": ordered}
    (ROOT / "planning/schedule.json").write_text(json.dumps(schedule, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for path in sorted((ROOT / "sdd").glob("[0-9][0-9]-*.md")):
        num = int(path.name[:2])
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"\bS(\d{2})\b", r"F\1", text)
        text = re.sub(r"(?i)sprints? (F\d{2})", r"etapa \1", text)
        text = re.sub(r"(?m)^\*\*Sprint:\*\*.*$", "**Sprint:** PENDENTE", text)
        pattern = r"(?ms)(^### (US-\d{2}-\d{2})[^\n]*\n)(.*?)(?=^### US-|\Z)"
        def update(match):
            row = lookup[match.group(2)]
            body = re.sub(r"(?m)^\*\*Sprint:\*\*.*$", f"**Sprint:** {row['sprint']}\n**Etapa:** F{row['phase']:02d}", match.group(3), count=1)
            return match.group(1) + body
        text = re.sub(pattern, update, text)
        actual = ", ".join(sorted({r["sprint"] for r in by_spec[num]}))
        text = re.sub(r"(?m)^\*\*Sprints:\*\*.*$", f"**Sprints:** {actual}. Capacidade de referência de 40 pontos, sujeita a calibração.", text)
        first_break = text.find("\n\n", text.find("\n") + 1)
        note = "\n\n**Planejamento:** referências `F00–F17` indicam etapas funcionais; a linha **Sprint** de cada story indica a iteração rebalanceada. Sequência de referência com até 40 pontos por sprint, sem velocidade medida nem datas assumidas."
        text = text[:first_break] + note + text[first_break:]
        path.write_text(text, encoding="utf-8")
    # Referências funcionais nestes documentos passam a usar etapas F, sem confundir
    # o plano anterior de incrementos com o calendário de sprints rebalanceado.
    for relative in ["prd.md", "planning/DECISOES_E_PREMISSAS.md", "planning/VALIDACAO.md"]:
        path = ROOT / relative
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"\bS(\d{2})\b", r"F\1", text)
        text = re.sub(r"(?i)sprints? (F\d{2})", r"etapa \1", text)
        path.write_text(text, encoding="utf-8")
    print(json.dumps({"stories": len(rows), "sprints": sprint + 1, "capacity_assumption": CAPACITY,
                      "max_sprint_points": max(sum(r["points"] for r in rows if r["sprint"] == s)
                                               for s in {r["sprint"] for r in rows})}, ensure_ascii=False))


if __name__ == "__main__":
    main()
