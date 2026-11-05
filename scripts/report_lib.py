"""Shared monthly-report discovery for importer, checks, and portable build."""
from __future__ import annotations

from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
MONTH_NAMES_ES = {
    1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril', 5: 'mayo', 6: 'junio',
    7: 'julio', 8: 'agosto', 9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre',
}
MONTH_NAMES_EN = {
    1: 'january', 2: 'february', 3: 'march', 4: 'april', 5: 'may', 6: 'june',
    7: 'july', 8: 'august', 9: 'september', 10: 'october', 11: 'november', 12: 'december',
}
REPORT_NAME_RE = re.compile(
    r'^(january|february|march|april|may|june|july|august|september|october|november|december)-\d{4}\.json$'
)


def period_parts(as_of: str) -> tuple[int, int]:
    year, month = as_of.split('-')
    return int(year), int(month)


def month_name_es(as_of: str) -> str:
    _, month = period_parts(as_of)
    return MONTH_NAMES_ES[month]


def month_label_es(as_of: str, *, capitalize: bool = False) -> str:
    year, _ = period_parts(as_of)
    name = month_name_es(as_of)
    label = f'{name} de {year}'
    return label[:1].upper() + label[1:] if capitalize else label


def report_stem_for(as_of: str) -> str:
    year, month = period_parts(as_of)
    return f'{MONTH_NAMES_EN[month]}-{year}'


def is_report_payload(data: object) -> bool:
    if not isinstance(data, dict):
        return False
    required = {'as_of', 'totals', 'sectores', 'ejemplos_destacados', 'source', 'articulos_ultimos_3_meses'}
    return required.issubset(data) and isinstance(data.get('as_of'), str) and bool(re.fullmatch(r'\d{4}-\d{2}', data['as_of']))


def iter_report_files() -> list[tuple[Path, dict]]:
    found = []
    for path in sorted(DATA.glob('*.json')):
        if not REPORT_NAME_RE.match(path.name):
            continue
        data = json.loads(path.read_text())
        if not is_report_payload(data):
            continue
        expected = report_stem_for(data['as_of']) + '.json'
        if path.name != expected:
            raise ValueError(f'Report file {path.name} does not match as_of {data["as_of"]} (expected {expected})')
        found.append((path, data))
    if not found:
        raise ValueError('No monthly report JSON files found under data/')
    return found


def load_all_reports() -> list[tuple[Path, dict]]:
    return iter_report_files()


def load_current_report() -> tuple[Path, dict]:
    pointer = DATA / 'current-report.json'
    if pointer.exists():
        meta = json.loads(pointer.read_text())
        name = meta.get('file')
        if not name:
            raise ValueError('current-report.json missing file')
        path = DATA / name
        data = json.loads(path.read_text())
        if not is_report_payload(data):
            raise ValueError(f'{name} is not a monthly report payload')
        if meta.get('as_of') and meta['as_of'] != data['as_of']:
            raise ValueError(f'current-report.json as_of {meta["as_of"]} does not match {data["as_of"]}')
        expected = report_stem_for(data['as_of']) + '.json'
        if path.name != expected:
            raise ValueError(f'Current report file {path.name} does not match as_of {data["as_of"]}')
        return path, data
    reports = iter_report_files()
    path, data = max(reports, key=lambda item: item[1]['as_of'])
    return path, data


def locked_historical_reports() -> list[tuple[Path, dict]]:
    """Editions that must keep published figures even after later months agree with the CSV."""
    return load_all_reports()
