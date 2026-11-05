"""Validate published data, provenance, retained editions and source disagreements."""
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
import json

from report_lib import load_all_reports, load_current_report, month_label_es, month_name_es

ROOT = Path(__file__).resolve().parent.parent
load = lambda name: json.loads((ROOT / 'data' / name).read_text())
report_path, report = load_current_report()
all_reports = load_all_reports()
history, archive = load('history.json'), load('archive.json')
rows = history['months']
notes = history.get('reconciliation', [])
assert report['as_of'] == max(edition['as_of'] for _, edition in all_reports)
assert rows[0]['month'] == '2023-12', 'Historical series must start in December 2023'
assert rows[-1]['month'] == report['as_of'], 'History and featured report must use the same cutoff'
previous = None
for row in rows:
    year, month = map(int, row['month'].split('-'))
    ordinal = year * 12 + month
    assert 1 <= month <= 12
    assert previous is None or ordinal == previous + 1, 'Missing or duplicate month'
    previous = ordinal
    assert all(type(row[key]) is int and row[key] >= 0 for key in ['normas', 'normativas', 'articulos'])
assert date.fromisoformat(history['retrieved_at']) <= date.today()
by_month = {row['month']: row for row in rows}
metric_keys = [('normas', 'normas_desregulacion'), ('normativas', 'normas_modificadas_o_eliminadas'), ('articulos', 'articulos_modificados_o_eliminados')]
reports_by_period = {edition['as_of']: edition for _, edition in all_reports}


def prev_month(month):
    y, m = map(int, month.split('-'))
    return f'{y - (m == 1):04d}-{12 if m == 1 else m - 1:02d}'


def assert_observation(edition, metric, month, value, delta):
    assert month in by_month, 'Report observation missing from history'
    same_source = [n for n in notes if n['metric'] == metric and n.get('report_edition') == edition['as_of'] and n['report_url'] == edition['source']['official_pdf']]
    if by_month[month][metric] != value:
        assert any(n.get('kind') == 'value' and n['month'] == month and n['series_previous'] == by_month[month][metric] and n['report_previous'] == value for n in same_source), 'Undocumented PDF/CSV value discrepancy'
    prev = prev_month(month)
    if prev in by_month:
        series_delta = by_month[month][metric] - by_month[prev][metric]
        if series_delta != delta:
            assert any(n.get('kind') == 'delta' and n['month'] == prev and n.get('observation_month') == month and n['series_delta'] == series_delta and n['report_delta'] == delta for n in same_source), 'Undocumented PDF/CSV delta discrepancy'


for edition_path, edition in all_reports:
    assert edition['as_of'] in by_month
    assert len({s['name'] for s in edition['sectores']}) == len(edition['sectores'])
    assert all(type(s['normas']) is int and s['normas'] >= 0 for s in edition['sectores'])
    assert sum(s['normas'] for s in edition['sectores']) == edition['totals']['normas_desregulacion']['value'], 'Report sector sum mismatch'
    assert edition['source']['official_pdf'].startswith('https://www.argentina.gob.ar/')
    for metric, key in metric_keys:
        total = edition['totals'][key]
        assert_observation(edition, metric, edition['as_of'], total['value'], total['delta_month'])
    inset = edition['articulos_ultimos_3_meses']
    assert len(inset) == 3
    assert inset[-1]['month'] == edition['as_of']
    assert inset[-1]['value'] == edition['totals']['articulos_modificados_o_eliminados']['value']
    assert inset[-1]['delta'] == edition['totals']['articulos_modificados_o_eliminados']['delta_month']
    for i, item in enumerate(inset):
        assert item['label'].casefold() == month_name_es(item['month'])
        assert i == 0 or prev_month(item['month']) == inset[i - 1]['month']
        assert_observation(edition, 'articulos', item['month'], item['value'], item['delta'])
    examples = edition['ejemplos_destacados']
    assert examples and len({e['n'] for e in examples}) == len(examples)
    assert all(e['norma'].strip() and e['titulo'].strip() and e['detalle'].strip() for e in examples)

# Every note must also correspond to a real disagreement; no fabricated reconciliation.
for note in notes:
    edition = reports_by_period[note['report_edition']]
    assert note['report_url'] == edition['source']['official_pdf']
    assert note['status'] == 'unreconciled'
    metric, month = note['metric'], note['month']
    assert note['series_previous'] == by_month[month][metric]
    if note['kind'] == 'value':
        candidates = [item for item in edition['articulos_ultimos_3_meses'] if item['month'] == month] if metric == 'articulos' else []
        values = [item['value'] for item in candidates]
        if month == edition['as_of']:
            values += [edition['totals'][dict(metric_keys)[metric]]['value']]
        assert note['report_previous'] in values and note['report_previous'] != note['series_previous']
        assert note['series_delta'] is None and note['report_delta'] is None
    else:
        assert note['kind'] == 'delta'
        observation = note['observation_month']
        assert prev_month(observation) == month
        assert note['series_delta'] == by_month[observation][metric] - by_month[month][metric]
        deltas = [item['delta'] for item in edition['articulos_ultimos_3_meses'] if metric == 'articulos' and item['month'] == observation]
        if observation == edition['as_of']:
            deltas += [edition['totals'][dict(metric_keys)[metric]]['delta_month']]
        assert note['report_delta'] in deltas and note['report_delta'] != note['series_delta']

entries = archive['entries']
assert len({e['id'] for e in entries}) == len(entries), 'Duplicate archive IDs'
counts = Counter(e['kind'] for e in entries)
assert counts['comunicado'] == archive['news_count']
assert counts['informe'] == archive['report_count']
assert archive['coverage'] == 'partial', 'Document index must not be presented as complete normative inventory'
assert date.fromisoformat(archive['retrieved_at']) <= date.today()
news_urls = []
for entry in entries:
    assert entry['kind'] in {'norma', 'medida', 'informe', 'comunicado'}
    assert entry['title'].strip() and entry['source'].strip()
    parsed = urlparse(entry['url'])
    assert parsed.scheme == 'https' and parsed.hostname == 'www.argentina.gob.ar'
    published = date.fromisoformat(entry['date'] + ('-01' if entry['date_precision'] == 'month' else ''))
    assert date(2023, 12, 1) <= published <= date.fromisoformat(archive['retrieved_at'])
    if entry['kind'] == 'comunicado':
        news_urls.append(entry['url'])
    if 'local_example' in entry:
        edition = reports_by_period[entry['date']]
        original = next(e for e in edition['ejemplos_destacados'] if e['n'] == entry['local_example'])
        assert entry['norma'] == original['norma'] and entry['title'] == original['titulo']
        assert entry['description'] == original['detalle']
        assert entry['url'] == edition['source']['official_pdf'] + '#page=3'
assert len(set(news_urls)) == len(news_urls), 'Duplicate indexed publications'

citizen, upcoming = load('citizen.json'), load('upcoming.json')
changes = citizen['entries']
assert len({e['id'] for e in changes}) == len(changes), 'Duplicate explanation IDs'
years = {int(e['date'][:4]) for e in changes}
assert years == set(range(2023, max(years) + 1)), 'Explorer must cover every year since 2023'
assert citizen['coverage'] == 'selection'
archive_by_id = {e['id']: e for e in entries}
for entry in changes:
    assert all(entry.get(key, '').strip() for key in ['id', 'titulo', 'resumen', 'beneficio', 'antes', 'ahora', 'personas', 'norma', 'source_url'])
    assert set(entry['intereses']) <= {'cotidiana', 'producir', 'transporte', 'invertir'} and entry['intereses']
    assert urlparse(entry['source_url']).hostname == 'www.argentina.gob.ar'
    published = date.fromisoformat(entry['date'] + ('-01' if entry['date_precision'] == 'month' else ''))
    reviewed = date.fromisoformat(entry.get('reviewed_at', citizen['reviewed_at']))
    assert date(2023, 12, 10) <= published <= reviewed <= date.today()
    if 'archive_id' in entry:
        original = archive_by_id[entry['archive_id']]
        assert entry['source_url'] == original['url'] and entry['date'] == original['date'], 'Explanation provenance differs from archive'
# Preserve every historical editorial copy. New report summaries do not mandate new cards.
for _, edition in all_reports:
    editorial = edition.get('lectura_ciudadana')
    if editorial is None:
        continue
    assert set(editorial['ejemplos']) == {str(e['n']) for e in edition['ejemplos_destacados']}
    for monthly in edition['ejemplos_destacados']:
        archive_id = f'medida-{edition["as_of"]}-{monthly["n"]}'
        change = next(e for e in changes if e.get('archive_id') == archive_id)
        assert change['norma'] == monthly['norma']
        for field, value in editorial['ejemplos'][str(monthly['n'])].items():
            assert change[field] == value, f'Historical editorial copy drift: {archive_id}.{field}'
assert any('producir' in e['intereses'] and e['date'][:4] != report['as_of'][:4] for e in changes)
assert len({e['id'] for e in upcoming['entries']}) == len(upcoming['entries'])
for proposal in upcoming['entries']:
    assert proposal['status_kind'] in {'legislativo', 'consulta'}
    if 'deadline' in proposal:
        deadline = date.fromisoformat(proposal['deadline'])
        if proposal['status'] == 'Consulta abierta':
            assert deadline >= date.fromisoformat(upcoming['reviewed_at']), 'Open consultation already expired when reviewed'
    if 'latest_update' in proposal:
        update = proposal['latest_update']
        assert date.fromisoformat(update['date']) <= date.fromisoformat(upcoming['reviewed_at'])
        assert update['text'].strip()
        assert urlparse(update['source_url']).hostname == 'www.argentina.gob.ar'
    assert all(proposal.get(key, '').strip() for key in ['title', 'status', 'reference', 'description', 'next_step', 'support'])
    for key in ['source_url', 'action_url'] + (['deadline_source_url'] if 'deadline_source_url' in proposal else []):
        parsed = urlparse(proposal[key])
        assert parsed.scheme == 'https' and parsed.hostname in {'www.argentina.gob.ar', 'www.senado.gob.ar', 'www.hcdn.gob.ar'}
assert date.fromisoformat(upcoming['reviewed_at']) <= date.today()
print(f'PASS: {report_path.name}; {len(rows)} consecutive months; {len(notes)} edition-keyed source differences; {len(all_reports)} retained editions.')
print(f'PASS: {len(entries)} publications; {len(changes)} sourced explanations; historical editorial copies preserved; {len(upcoming["entries"])} initiatives.')
