"""Screening pad elevations and cut/fill for the recovered lots.

Each pad sits at the median existing ground under its concept home. Each lot is then graded flat to that
pad. The results are planning estimates from lidar terrain. They are not a grading design.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from data_tolerance import differences
from PIL import Image
from place_aligned_homes import to_ll
from pyproj import Transformer
from shapely.geometry import Polygon
from validate_earthwork import HOMES_FILE, READY

ROOT = Path(__file__).resolve().parents[1]
REBUILD_TOLERANCE = 0.5  # volumes are rounded per lot, so totals can shift slightly
TERRAIN_IMAGE = 'terrain/usgs-3dep-1m-site.png'
TERRAIN_RECORD = 'terrain/usgs-3dep-1m-site.json'
OUTPUT = 'src/data/aligned_earthwork.json'
CENTIMETRES_PER_METRE = 100
MAX_STORED_VALUE = 65535
PAD_CELL_SHARE = 0.5  # a cell counts as under the home when at least this share of it is covered
FROM_GEOGRAPHIC = Transformer.from_crs('EPSG:4326', 'EPSG:32161', always_xy=True)

METHOD = ('Each pad is the median lidar ground elevation under the concept home envelope. '
          'Each lot is then graded flat to its pad, and every 1 m terrain cell counts by the share of it inside the lot.')
ASSUMPTIONS = [
    'Each lot is graded flat and independently of its neighbors.',
    'Pads follow existing ground. They do not follow the design elevations on sheet 4.',
    'Volumes are in-place and take no account of soil swell or compaction.',
    'Home positions are the concept placements, which are not field verified.',
]
EXCLUSIONS = [
    'Streets, sidewalks, the retention pond, parks and other common areas.',
    'Retaining walls, slopes and transitions between lots.',
    'Topsoil stripping, foundations, utility trenches and rock excavation.',
]


@dataclass(frozen=True)
class Terrain:
    """A north-up elevation grid. `west` and `north` locate the outer corner of the first cell."""
    heights: np.ndarray
    west: float
    north: float
    cell_m: float


def encode_heights(heights: np.ndarray) -> np.ndarray:
    """Elevations as whole centimetres for a 16-bit image."""
    values = np.rint(np.asarray(heights, dtype=float)*CENTIMETRES_PER_METRE)
    if not np.isfinite(values).all() or values.min() <= 0 or values.max() > MAX_STORED_VALUE:
        raise ValueError('Terrain holds missing or out-of-range elevations.')
    return values.astype(np.uint16)


def decode_heights(values: np.ndarray) -> np.ndarray:
    return np.asarray(values, dtype=float)/CENTIMETRES_PER_METRE


def load_terrain(root: Path = ROOT) -> Terrain:
    record = json.loads((root/TERRAIN_RECORD).read_text())
    with Image.open(root/TERRAIN_IMAGE) as image:
        heights = decode_heights(np.array(image))
    return Terrain(heights=heights, west=float(record['west']), north=float(record['north']),
                   cell_m=float(record['cell_m']))


def cell_coverage(shape: Polygon, terrain: Terrain) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rows, columns and covered shares of the terrain cells a shape touches."""
    rows, columns = terrain.heights.shape
    west, south, east, north = shape.bounds
    first_column, last_column = int((west-terrain.west)//terrain.cell_m), int((east-terrain.west)//terrain.cell_m)
    first_row, last_row = int((terrain.north-north)//terrain.cell_m), int((terrain.north-south)//terrain.cell_m)
    if first_column < 0 or first_row < 0 or last_column >= columns or last_row >= rows:
        raise ValueError('The shape extends beyond the terrain grid.')
    row, column = np.mgrid[first_row:last_row+1, first_column:last_column+1]
    row, column = row.ravel(), column.ravel()
    cell_west = terrain.west+column*terrain.cell_m
    cell_north = terrain.north-row*terrain.cell_m
    cells = shapely.box(cell_west, cell_north-terrain.cell_m, cell_west+terrain.cell_m, cell_north)
    shares = shapely.area(shapely.intersection(cells, shape))/terrain.cell_m**2
    touched = shares > 0
    return row[touched], column[touched], shares[touched]


def pad_elevation(envelope: Polygon, terrain: Terrain) -> float:
    """The median ground elevation under a home."""
    rows, columns, shares = cell_coverage(envelope, terrain)
    under = shares >= PAD_CELL_SHARE
    return float(np.median(terrain.heights[rows[under], columns[under]]))


def lot_volumes(lot: Polygon, pad: float, terrain: Terrain) -> tuple[float, float]:
    """Cut and fill in cubic metres to grade a whole lot flat to its pad."""
    rows, columns, shares = cell_coverage(lot, terrain)
    change = (terrain.heights[rows, columns]-pad)*shares*terrain.cell_m**2
    return float(change[change > 0].sum()), float(-change[change < 0].sum())


def survey_polygon(points_lat_lon: list[list[float]]) -> Polygon:
    longitudes = [point[1] for point in points_lat_lon]
    latitudes = [point[0] for point in points_lat_lon]
    return Polygon(list(zip(*FROM_GEOGRAPHIC.transform(longitudes, latitudes))))


def phase_totals(records: list[dict]) -> dict[str, float]:
    return {'cut': round(sum(record['cut_m3'] for record in records), 1),
            'fill': round(sum(record['fill_m3'] for record in records), 1)}


def file_hash(root: Path, name: str) -> str:
    return hashlib.sha256((root/name).read_bytes()).hexdigest()


def build(root: Path = ROOT) -> dict:
    """The complete earthwork file for the current lots and home placements."""
    meta = json.loads((root/'src/data/meta.json').read_text())
    lots = json.loads((root/'src/data/registered_candidates.json').read_text())['lots']
    homes = {home['lot']: home for home in json.loads((root/HOMES_FILE).read_text())['homes']}
    record = json.loads((root/TERRAIN_RECORD).read_text())
    terrain = load_terrain(root)
    results, phases = [], {1: [], 2: []}
    for lot in sorted(lots, key=lambda item: item['lot']):
        envelope = survey_polygon([to_ll(x, z, meta) for x, z in homes[lot['lot']]['envelope']])
        pad = round(pad_elevation(envelope, terrain), 2)
        cut, fill = lot_volumes(survey_polygon(lot['poly']), pad, terrain)
        result = {'lot': lot['lot'], 'pad_elevation_m': pad, 'cut_m3': round(cut, 1), 'fill_m3': round(fill, 1)}
        results.append(result)
        phases[lot['phase']].append(result)
    sources = [HOMES_FILE, 'src/data/registered_candidates.json', TERRAIN_IMAGE, 'scripts/calculate_earthwork.py']
    return {'status': READY, 'method': METHOD,
            'dem': {'source': record['source'], 'resolution_m': record['cell_m'], 'retrieved': record['retrieved'],
                    'acquired': record['acquired'], 'vertical_datum_reported': record['vertical_datum_reported'],
                    'control_checks': record['control_checks']},
            'assumptions': ASSUMPTIONS, 'exclusions': EXCLUSIONS,
            'source_sha256': {name: file_hash(root, name) for name in sources},
            'totals_m3': {'phase_1': phase_totals(phases[1]), 'phase_2': phase_totals(phases[2]),
                          'site': phase_totals(results)},
            'lots': results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the saved estimate is out of date.')
    args = parser.parse_args()
    result = build()
    target = ROOT/OUTPUT
    if args.check:
        changed = differences(json.loads(target.read_text()), result, REBUILD_TOLERANCE)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit('Earthwork data changed. Review and regenerate.')
    else:
        target.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':'))+'\n')
    print(json.dumps(result['totals_m3']))


if __name__ == '__main__':
    main()
