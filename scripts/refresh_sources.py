"""Snapshot public ministry metadata and the exact monthly series behind its charts.

Requires beautifulsoup4 and curl. Fetches public sources only; never submits forms.
The document index is not represented as the ministry's itemized normative ledger.

Selects the newest retained monthly report JSON under data/ as the featured edition.
Preserves older report files and merges archive records by stable id so upstream
pagination drops do not erase local history. Historical CSV/PDF discrepancies stay
keyed to the report edition that published them.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlencode, urlparse, parse_qs
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from report_lib import (  # noqa: E402
    load_all_reports,
    load_current_report,
    month_label_es,
    month_name_es,
)

BASE = 'https://www.argentina.gob.ar'
MINISTRY = BASE + '/desregulacion'
NEWS = MINISTRY + '/noticias'
REPORTS = MINISTRY + '/desregulacion-en-numeros'
CUTOFF = '2023-12-10'
CACHE = Path(tempfile.gettempdir()) / 'desregulacion-public-sources'
CACHE.mkdir(exist_ok=True)
MONTHS = {name: i + 1 for i, name in enumerate(['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'])}
METRIC_KEYS = [
    ('normas', 'normas_desregulacion'),
    ('normativas', 'normas_modificadas_o_eliminadas'),
    ('articulos', 'articulos_modificados_o_eliminados'),
]


def fetch(url):
    # Cached per day so repeated runs do not refetch the full public archive.
    key = hashlib.sha256((date.today().isoformat() + url).encode()).hexdigest()
    target = CACHE / key
    if not target.exists():
        result = subprocess.run(
            ['curl', '-L', '--fail', '--silent', '--show-error', '--retry', '2', '--max-time', '40', '-A', 'Mozilla/5.0', url],
            capture_output=True,
            check=True,
        )
        target.write_bytes(result.stdout)
    return target.read_text(encoding='utf-8-sig')


def clean(text):
    return ' '.join(text.split())


def parse_news(url):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(fetch(url), 'html.parser')
    records = []
    for card in soup.select('a.panel'):
        heading, timestamp = card.find('h3'), card.find('time')
        if not heading or not timestamp:
            continue
        published = timestamp.get('datetime', '')[:10]
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', published):
            raise ValueError(f'Unrecognized publication date on {url}')
        if published < CUTOFF:
            continue
        link = urljoin(BASE, card['href'])
        description = card.select_one('.text-muted')
        records.append({
            'id': 'comunicado-' + hashlib.sha256(link.encode()).hexdigest()[:12],
            'kind': 'comunicado',
            'date': published,
            'date_precision': 'day',
            'title': clean(heading.get_text(' ')),
            'description': clean(description.get_text(' ')) if description else '',
            'url': link,
            'source': 'Ministerio de Desregulación y Transformación del Estado',
            'index_url': url,
        })
    if not records:
        raise ValueError(f'No publication records found at {url}; inspect before updating')
    return records


def previous_month(month: str) -> str:
    year, mon = map(int, month.split('-'))
    mon -= 1
    if mon == 0:
        year -= 1
        mon = 12
    return f'{year:04d}-{mon:02d}'


def build_reconciliation(history_rows, reports):
    """Compare each PDF observation with the same CSV month, without mixing delta windows."""
    by_month = {row['month']: row for row in history_rows}
    notes = {}
    for edition in sorted(reports, key=lambda item: item['as_of']):
        inset = {item['month']: item for item in edition['articulos_ultimos_3_meses']}
        observations = [(metric, edition['as_of'], edition['totals'][key]['value'],
                         edition['totals'][key]['delta_month']) for metric, key in METRIC_KEYS]
        observations.extend(('articulos', item['month'], item['value'], item['delta'])
                            for item in edition['articulos_ultimos_3_meses'])
        for metric, month, value, delta in observations:
            if month not in by_month:
                continue
            common = {
                'metric': metric, 'report_edition': edition['as_of'],
                'report_label': f"informe de {month_label_es(edition['as_of'])}",
                'report_url': edition['source']['official_pdf'], 'status': 'unreconciled',
            }
            if by_month[month][metric] != value:
                notes[(edition['as_of'], metric, month, 'value')] = {
                    **common, 'kind': 'value', 'month': month,
                    'series_previous': by_month[month][metric], 'report_previous': value,
                    'series_delta': None, 'report_delta': None,
                }
            prev = previous_month(month)
            if prev not in by_month:
                continue
            series_delta = by_month[month][metric] - by_month[prev][metric]
            if series_delta != delta:
                notes[(edition['as_of'], metric, month, 'delta')] = {
                    **common, 'kind': 'delta', 'month': prev, 'observation_month': month,
                    'series_previous': by_month[prev][metric],
                    'series_delta': series_delta, 'report_delta': delta,
                    'report_previous': inset.get(prev, {}).get('value') if metric == 'articulos' else None,
                }
    return list(notes.values())


def merge_archive_entries(existing_entries, fresh_entries):
    """Stable-id merge: keep local records dropped by upstream pagination, prefer fresh on conflict."""
    merged = {}
    for entry in existing_entries:
        merged[entry['id']] = entry
    for entry in fresh_entries:
        merged[entry['id']] = entry
    return sorted(merged.values(), key=lambda e: (e['date'], e['id']), reverse=True)


def main():
    from bs4 import BeautifulSoup
    report_path, snapshot = load_current_report()
    reports = [data for _, data in load_all_reports()]
    expected = snapshot['totals']

    page = fetch(MINISTRY)
    sheet_ids = re.findall(r'"idSpread"\s*:\s*"([^"]+)"', page)
    if not sheet_ids:
        raise ValueError('Public chart spreadsheet reference not found')
    sheet_id = sheet_ids[0]
    sheet_base = f'https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?'
    source_sheets = {'normas': 'Normas', 'normativas': 'Normativas', 'articulos': 'Artículos'}
    series = {}
    for metric, name in source_sheets.items():
        url = sheet_base + urlencode({'tqx': 'out:csv', 'sheet': name})
        rows = list(csv.reader(io.StringIO(fetch(url))))
        values = {}
        for row in rows[1:]:
            if len(row) < 2 or not row[0]:
                continue
            if not re.fullmatch(r'\d{4}-\d{2}', row[0]):
                raise ValueError(f'Unexpected month in {name}: {row}')
            values[row[0]] = int(row[1].replace('.', '').replace(',', ''))
        series[metric] = {'url': url, 'values': values}
    months = sorted(series['normas']['values'])
    if any(sorted(s['values']) != months for s in series.values()):
        raise ValueError('Monthly series do not cover the same dates')
    history = [{'month': month, **{key: series[key]['values'][month] for key in series}} for month in months]

    if months[-1] != snapshot['as_of']:
        raise ValueError(
            f'A new spreadsheet month {months[-1]} is available; add/update the featured report '
            f'(currently {snapshot["as_of"]} in {report_path.name}) before refreshing the historical cutoff'
        )

    # Never silently accept revisions of retained report headline months.
    for edition in reports:
        if edition['as_of'] not in {row['month'] for row in history}:
            continue
        row = next(r for r in history if r['month'] == edition['as_of'])
        for metric, key in METRIC_KEYS:
            if row[metric] != edition['totals'][key]['value']:
                raise ValueError(
                    f'Source revision detected for {edition["as_of"]} {metric}: '
                    f'series {row[metric]} vs report {edition["totals"][key]["value"]}; review before publishing'
                )

    reconciliation = build_reconciliation(history, reports)
    history_data = {
        'retrieved_at': date.today().isoformat(),
        'coverage_start': CUTOFF,
        'source_url': MINISTRY,
        'spreadsheet_url': f'https://docs.google.com/spreadsheets/d/{sheet_id}/edit',
        'source_sheets': {key: value['url'] for key, value in series.items()},
        'description': 'Serie acumulada publicada en los gráficos del Ministerio. Los valores se conservan tal como los publica la fuente y pueden incorporar revisiones metodológicas.',
        'months': history,
        'reconciliation': reconciliation,
    }

    first = BeautifulSoup(fetch(NEWS), 'html.parser')
    page_numbers = [int(parse_qs(urlparse(a['href']).query).get('page', ['0'])[0]) for a in first.select('.pagination a[href]')]
    last = max(page_numbers, default=0)
    if last > 100:
        raise ValueError('Unexpected pagination size; inspect source')
    urls = [NEWS] + [f'{NEWS}?page={page}' for page in range(1, last + 1)]
    records = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for index, items in enumerate(pool.map(parse_news, urls)):
            records.extend(items)
            print(f'Indexed page {index + 1}/{len(urls)}: {len(items)} publications', flush=True)
    by_url = {record['url']: record for record in records}
    if len(by_url) != len(records):
        raise ValueError('Duplicate publication across pages; pagination may have changed during fetch')
    records = list(by_url.values())

    soup = BeautifulSoup(fetch(REPORTS), 'html.parser')
    report_count = 0
    for link in soup.select('a[href]'):
        href = urljoin(BASE, link['href'])
        title = clean(link.get_text(' '))
        if not href.lower().endswith('.pdf') or 'Informe' not in title:
            continue
        year = re.search(r'20\d{2}', title)
        names = [name for name in MONTHS if name in title.lower()]
        if not year or not names:
            raise ValueError(f'Cannot date report: {title}')
        # Prefer the most specific month token; combined dic/enero titles keep enero via year match.
        month = 'enero' if 'enero' in names else names[0]
        period = f'{year[0]}-{MONTHS[month]:02d}'
        records.append({
            'id': 'informe-' + period,
            'kind': 'informe',
            'date': period,
            'date_precision': 'month',
            'title': re.sub(r'\s*\(pdf,.*', '', title, flags=re.I),
            'description': 'Informe mensual de la Unidad de Evaluación de Impacto. El período identifica la edición, no su fecha de publicación.',
            'url': href,
            'source': 'Unidad de Evaluación de Impacto',
            'index_url': REPORTS,
        })
        report_count += 1
    if report_count == 0:
        raise ValueError('No monthly reports found')

    records.extend(json.loads((ROOT / 'data/archive-foundations.json').read_text()))
    # Index destacados from every retained local report edition.
    for edition in reports:
        label = month_label_es(edition['as_of'])
        for entry in edition['ejemplos_destacados']:
            records.append({
                'id': f'medida-{edition["as_of"]}-{entry["n"]}',
                'kind': 'medida',
                'date': edition['as_of'],
                'date_precision': 'month',
                'title': entry['titulo'],
                'description': entry['detalle'],
                'norma': entry['norma'],
                'url': edition['source']['official_pdf'] + '#page=3',
                'source': f'Destacados del informe de {label}',
                'local_example': entry['n'],
            })

    existing_archive = []
    archive_path = ROOT / 'data/archive.json'
    if archive_path.exists():
        existing_archive = json.loads(archive_path.read_text()).get('entries', [])

    merged_entries = merge_archive_entries(existing_archive, records)
    news_count = sum(1 for e in merged_entries if e['kind'] == 'comunicado')
    merged_report_count = sum(1 for e in merged_entries if e['kind'] == 'informe')
    normas_total = snapshot['totals']['normas_desregulacion']['value']
    archive_data = {
        'retrieved_at': date.today().isoformat(),
        'coverage_start': CUTOFF,
        'coverage': 'partial',
        'coverage_note': (
            f'Este archivo reúne publicaciones desde diciembre de 2023. Un documento puede incluir varias medidas '
            f'y una medida puede aparecer en más de una publicación. El inventario individual de las {normas_total} '
            f'normas está en construcción.'
        ),
        'sources': [NEWS, REPORTS],
        'news_pages_indexed': len(urls),
        'news_count': news_count,
        'report_count': merged_report_count,
        'entries': merged_entries,
    }

    # Write only after every required source was read and validated.
    for filename, data in [('history.json', history_data), ('archive.json', archive_data)]:
        (ROOT / 'data' / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print(
        f'Saved {len(history)} months and {len(merged_entries)} archive records '
        f'({news_count} news, {merged_report_count} reports). Featured report: {report_path.name}.'
    )


if __name__ == '__main__':
    main()
