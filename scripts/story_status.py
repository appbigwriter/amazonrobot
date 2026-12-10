"""Build an honest acceptance ledger from the planned stories and review decisions."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANNING = ROOT / '_reversa_sdd' / 'planning'
IMPLEMENTATION = ROOT / '_reversa_sdd' / 'implementation'

def main():
    backlog = json.loads((PLANNING / 'backlog.json').read_text(encoding='utf-8'))
    decisions_path = IMPLEMENTATION / 'acceptance_decisions.json'
    decisions = json.loads(decisions_path.read_text(encoding='utf-8')) if decisions_path.exists() else {}
    reviews = {}
    for review_path in IMPLEMENTATION.glob('worker_story_audit_*.json'):
        review = json.loads(review_path.read_text(encoding='utf-8'))
        items = review.get('stories', [])
        if isinstance(items, dict):
            items = [{**group, 'id': story_id} for group in items.values() for story_id in group.get('stories', [])]
        for item in items:
            status = item.get('status', 'pending_review')
            if status in ('pending', 'planned', 'not_started'):
                status = 'pending_review'
            # Local scaffolds and assisted implementations are partial until full acceptance.
            if status not in ('accepted', 'pending_review'):
                status = 'partial'
            reviews[item['id']] = {'status': status,
                'evidence': item.get('evidence_paths', item.get('evidence', [])),
                'remaining': item.get('remaining', item.get('deferred', []))}
    rows = []
    for story in backlog['stories']:
        decision = decisions.get(story['id'], reviews.get(story['id'], {}))
        rows.append({**story, 'acceptance_status': decision.get('status', 'pending_review'),
                     'evidence': decision.get('evidence', []), 'remaining': decision.get('remaining', 'Verificar todos os critérios de aceite da spec.')})
    counts = {status: sum(r['acceptance_status'] == status for r in rows) for status in sorted({r['acceptance_status'] for r in rows})}
    (IMPLEMENTATION / 'story_status.json').write_text(json.dumps({'counts': counts, 'stories': rows}, ensure_ascii=False, indent=2), encoding='utf-8')
    def markdown_cell(value, fallback='—'):
        """Render evidence/remaining values compactly and safely in a table cell."""
        if value is None or value == '' or value == []:
            return fallback
        if isinstance(value, list):
            value = ' · '.join(str(item) for item in value if item)
        return str(value).replace('|', '\\|').replace('\r', ' ').replace('\n', ' ')

    lines = ['# Aceite das stories', '',
             'Status de execução do agente não equivale ao aceite da story. Testes locais não comprovam integração externa.',
             'A coluna **O que falta** é a pendência registrada na auditoria para cada story não aceita; ela é a referência operacional para o próximo ciclo.', '',
             f'Total: {len(rows)} stories. Contagem: {counts}', '',
             '| Sprint | Story | Título | Aceite | O que falta |', '|---|---|---|---|---|']
    for row in sorted(rows, key=lambda r: (r['sprint'], r['order'])):
        remaining = markdown_cell(row.get('remaining'), 'Sem pendência registrada; revisar critérios de aceite.')
        if row['acceptance_status'] == 'accepted':
            remaining = '—'
        lines.append(f"| {row['sprint']} | {row['id']} | {markdown_cell(row['title'])} | {row['acceptance_status']} | {remaining} |")
    (IMPLEMENTATION / 'STORY_STATUS.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps(counts))

if __name__ == '__main__':
    main()
