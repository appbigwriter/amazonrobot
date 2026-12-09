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
    lines = ['# Aceite das stories', '', 'Status de execução do agente não equivale ao aceite da story. Testes locais não comprovam integração externa.', '',
             f'Total: {len(rows)} stories. Contagem: {counts}', '', '| Sprint | Story | Título | Aceite |', '|---|---|---|---|']
    for row in sorted(rows, key=lambda r: (r['sprint'], r['order'])):
        lines.append(f"| {row['sprint']} | {row['id']} | {row['title']} | {row['acceptance_status']} |")
    (IMPLEMENTATION / 'STORY_STATUS.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps(counts))

if __name__ == '__main__':
    main()
