"""Check `src/data/aligned_earthwork.json` against the contract the viewer relies on.

See docs/earthwork-review.md. Figures must belong to the current home placements.
"""
from __future__ import annotations

import math
from collections import Counter

HOMES_FILE = 'src/data/aligned_homes.json'
PENDING = 'pending'
READY = 'screening_estimate'
TOTAL_TOLERANCE_M3 = 0.5  # room for rounding each lot's volume


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def is_volume(value: object) -> bool:
    return is_number(value) and value >= 0


def is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def section(data: dict, name: str) -> dict:
    """A named object in the file, or an empty one when it is missing or malformed."""
    value = data.get(name)
    return value if isinstance(value, dict) else {}


def lot_records(data: dict) -> list[dict]:
    """The usable lot records. Anything else is reported by `record_problems`."""
    records = data.get('lots')
    if not isinstance(records, list):
        return []
    return [record for record in records if isinstance(record, dict) and isinstance(record.get('lot'), int)]


def record_problems(data: dict) -> list[str]:
    records = data.get('lots')
    if not isinstance(records, list):
        return ['lots must be a list']
    found = []
    if len(lot_records(data)) != len(records):
        found.append('every lot record needs a whole-number lot')
    counts = Counter(record['lot'] for record in lot_records(data))
    found.extend(f'lot {lot} is listed more than once' for lot, count in sorted(counts.items()) if count > 1)
    return found


def lot_problems(data: dict, phases: dict[int, int]) -> list[str]:
    records = {record['lot']: record for record in lot_records(data)}
    found = [f'lot {lot} has no earthwork record' for lot in sorted(set(phases)-set(records))]
    found.extend(f'lot {lot} is not a project lot' for lot in sorted(set(records)-set(phases)))
    for lot, record in records.items():
        if not is_number(record.get('pad_elevation_m')):
            found.append(f'lot {lot} needs a pad elevation')
        if not is_number(record.get('existing_ground_m')):
            found.append(f'lot {lot} needs an existing ground elevation')
        if not is_volume(record.get('cut_m3')) or not is_volume(record.get('fill_m3')):
            found.append(f'lot {lot} needs cut and fill volumes of zero or more')
    return found


def total_problems(data: dict, phases: dict[int, int]) -> list[str]:
    totals = data.get('totals_m3')
    if not isinstance(totals, dict):
        return ['totals_m3 is required']
    records = [record for record in lot_records(data) if record['lot'] in phases
               and is_volume(record.get('cut_m3')) and is_volume(record.get('fill_m3'))]
    groups = {'phase_1': [record for record in records if phases[record['lot']] == 1],
              'phase_2': [record for record in records if phases[record['lot']] == 2], 'site': records}
    found = []
    for name, group in groups.items():
        saved = totals.get(name)
        if not isinstance(saved, dict):
            found.append(f'totals_m3.{name} is required')
            continue
        for kind in ('cut', 'fill'):
            expected = sum(record[f'{kind}_m3'] for record in group)
            if not is_volume(saved.get(kind)) or abs(saved[kind]-expected) > TOTAL_TOLERANCE_M3:
                found.append(f'totals_m3.{name}.{kind} does not match its lots')
    return found


def report_problems(data: dict) -> list[str]:
    """The method, terrain source and limits the viewer prints beside the figures."""
    found = []
    dem = section(data, 'dem')
    if not is_text(dem.get('source')) or not is_volume(dem.get('resolution_m')) or not dem['resolution_m']:
        found.append('dem needs a source and resolution_m')
    if not is_text(data.get('method')):
        found.append('method must be reported')
    for field in ('assumptions', 'exclusions'):
        items = data.get(field)
        if not isinstance(items, list) or not items or not all(is_text(item) for item in items):
            found.append(f'{field} must be a list of sentences')
    return found


def validate_earthwork(data: dict, phases: dict[int, int], homes_sha256: str) -> list[str]:
    """Every way this file breaks the contract. An empty list means the viewer can show it."""
    if not isinstance(data, dict):
        return ['the earthwork file must be an object']
    status = data.get('status')
    if status == PENDING:
        return [] if not data.get('lots') and not data.get('totals_m3') else ['a pending file cannot carry figures']
    if status != READY:
        return [f'unknown status: {status!r}']
    found = []
    if section(data, 'source_sha256').get(HOMES_FILE) != homes_sha256:
        found.append('figures were calculated for different home placements')
    return found+report_problems(data)+record_problems(data)+lot_problems(data, phases)+total_problems(data, phases)
