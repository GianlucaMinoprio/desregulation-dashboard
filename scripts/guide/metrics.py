"""Keep dated guide figures on the same release as the dashboard."""
from pathlib import Path
import json


def sync(root: Path, report: dict, check: bool):
    rows = json.loads((root / 'data/history.json').read_text())['months']
    months = [row for row in rows if row['month'] <= report['as_of']]
    if not months or months[-1]['month'] != report['as_of']:
        raise ValueError('Missing history for the featured month')
    values = dict(months=months, sectors=report['sectores'], pdf=report['source']['official_pdf'])
    text = 'const guideReport = ' + json.dumps(values, ensure_ascii=False, indent=2) + ';\n'
    path = root / 'guide-report.js'
    if check:
        if not path.is_file() or path.read_text() != text:
            raise SystemExit('Run python3 scripts/build_single.py to sync guide-report.js')
    else:
        path.write_text(text)
