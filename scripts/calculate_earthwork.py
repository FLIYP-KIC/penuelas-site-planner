"""Earthwork needed to bring the recovered lots from existing ground to the engineer's grades.

Existing ground comes from 1 m lidar. The finished surface of each lot comes from the elevations printed
on grading sheet 4. The results are planning estimates and have not been reviewed by the engineer.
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
from design_grades import (
    GRADES_FILE,
    DesignSurface,
    fit_surface,
    labels_around,
    lot_level_labels,
    surrounds_point,
)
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

METHOD = ("Each lot's finished surface is a plane through the elevations sheet 4 prints for that lot. "
          'Cut and fill are the differences between that surface and the lidar ground, measured across the whole lot '
          'on a 1 m grid. The pad elevation is the finished surface at the center of the concept home.')
ASSUMPTIONS = [
    'Where sheet 4 stacks two elevations at a front corner, the higher one is the lot grade and the lower one is the street edge.',
    'Between printed elevations the finished lot surface is a plane, held within the range printed for that lot.',
    'Sheet 4 and the lidar are assumed to share one vertical datum.',
    'Volumes are in-place and take no account of soil swell or compaction.',
]
EXCLUSIONS = [
    'Streets, sidewalks, the retention pond, parks and other common areas.',
    'Retaining walls and the slopes between lots.',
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


def median_ground(envelope: Polygon, terrain: Terrain) -> float:
    """The median existing ground elevation under a home."""
    rows, columns, shares = cell_coverage(envelope, terrain)
    under = shares >= PAD_CELL_SHARE
    return float(np.median(terrain.heights[rows[under], columns[under]]))


def lot_volumes(lot: Polygon, surface: DesignSurface, terrain: Terrain) -> tuple[float, float]:
    """Cut and fill in cubic metres to bring a whole lot to its finished surface."""
    rows, columns, shares = cell_coverage(lot, terrain)
    east = terrain.west+(columns+0.5)*terrain.cell_m
    north = terrain.north-(rows+0.5)*terrain.cell_m
    change = (terrain.heights[rows, columns]-surface.height_at(east, north))*shares*terrain.cell_m**2
    return float(change[change > 0].sum()), float(abs(change[change < 0].sum()))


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
    labels = json.loads((root/GRADES_FILE).read_text())['labels']
    results, phases = [], {1: [], 2: []}
    for lot in sorted(lots, key=lambda item: item['lot']):
        shape = survey_polygon(lot['poly'])
        envelope = survey_polygon([to_ll(x, z, meta) for x, z in homes[lot['lot']]['envelope']])
        home = envelope.centroid
        printed = lot_level_labels(labels_around(shape, labels))
        surface = fit_surface(printed)
        pad = float(surface.height_at(np.array([home.x]), np.array([home.y]))[0])
        cut, fill = lot_volumes(shape, surface, terrain)
        result = {'lot': lot['lot'], 'pad_elevation_m': round(pad, 2),
                  'existing_ground_m': round(median_ground(envelope, terrain), 2),
                  'cut_m3': round(cut, 1), 'fill_m3': round(fill, 1), 'label_count': len(printed),
                  'surrounds_home': surrounds_point(printed, home)}
        results.append(result)
        phases[lot['phase']].append(result)
    sources = [HOMES_FILE, 'src/data/registered_candidates.json', TERRAIN_IMAGE, GRADES_FILE,
               'scripts/design_grades.py', 'scripts/calculate_earthwork.py']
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
