"""Download the 1 m USGS lidar terrain for the site and store it in the repository.

Run by hand when the terrain source changes. CI uses the stored files and needs no network.
This sends the site's map window to the public USGS elevation service.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import urllib.parse
import urllib.request

import numpy as np
from calculate_earthwork import (
    FROM_GEOGRAPHIC,
    ROOT,
    TERRAIN_IMAGE,
    TERRAIN_RECORD,
    Terrain,
    encode_heights,
)
from PIL import Image

SERVICE = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'
WINDOW = {'west': 168088, 'south': 225567, 'east': 168709, 'north': 226134}  # EPSG:32161, lots plus survey stations
RASTER_IDS = (24354, 67241)  # the two 1 m tiles of the newest lidar project covering the site
NO_DATA = -9999.0
MIN_PLAUSIBLE_M, MAX_PLAUSIBLE_M = 50.0, 200.0
TIMEOUT_S = 180


def export_query() -> dict[str, str]:
    """The USGS request for a 1 m grid aligned to whole survey metres."""
    width, height = WINDOW['east']-WINDOW['west'], WINDOW['north']-WINDOW['south']
    return {'bbox': f"{WINDOW['west']},{WINDOW['south']},{WINDOW['east']},{WINDOW['north']}", 'bboxSR': '32161',
            'imageSR': '32161', 'size': f'{width},{height}', 'format': 'tiff', 'pixelType': 'F32',
            'noData': str(NO_DATA), 'noDataInterpretation': 'esriNoDataMatchAny',
            'interpolation': 'RSP_BilinearInterpolation', 'compression': 'None',
            'mosaicRule': json.dumps({'mosaicMethod': 'esriMosaicLockRaster', 'lockRasterIds': list(RASTER_IDS)}),
            'f': 'image'}


def read_response(payload: bytes) -> np.ndarray:
    """Elevations from the downloaded image, refused if incomplete or implausible."""
    with Image.open(io.BytesIO(payload)) as image:
        heights = np.array(image, dtype=float)
    expected = (WINDOW['north']-WINDOW['south'], WINDOW['east']-WINDOW['west'])
    if heights.shape != expected:
        raise ValueError(f'Expected a {expected} grid, received {heights.shape}.')
    if heights.min() < MIN_PLAUSIBLE_M or heights.max() > MAX_PLAUSIBLE_M:
        raise ValueError('The terrain holds missing or implausible elevations.')
    return heights


def control_checks(terrain: Terrain, stations: list[dict]) -> list[dict]:
    """Survey station elevations against the terrain cell each station falls in."""
    checks = []
    for station in stations:
        east, north = FROM_GEOGRAPHIC.transform(station['lon'], station['lat'])
        row, column = int((terrain.north-north)//terrain.cell_m), int((east-terrain.west)//terrain.cell_m)
        lidar = round(float(terrain.heights[row, column]), 2)
        checks.append({'station': station['sta'], 'survey_m': station['survey_m'], 'lidar_m': lidar,
                       'difference_m': round(lidar-station['survey_m'], 2)})
    return checks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retrieved', default=datetime.date.today().isoformat())
    args = parser.parse_args()
    url = f'{SERVICE}?{urllib.parse.urlencode(export_query())}'
    with urllib.request.urlopen(url, timeout=TIMEOUT_S) as response:
        payload = response.read()
    heights = read_response(payload)
    terrain = Terrain(heights=heights, west=float(WINDOW['west']), north=float(WINDOW['north']), cell_m=1.0)
    stations = json.loads((ROOT/'terrain/terrain-stats.json').read_text())['control_point_validation']
    Image.fromarray(encode_heights(heights)).save(ROOT/TERRAIN_IMAGE, optimize=True)
    record = {'source': 'USGS 3DEP 1 m lidar DEM, project PR_PuertoRicoUSVI_D24', 'service': SERVICE,
              'raster_ids': list(RASTER_IDS),
              'tiles': ['USGS 1 Meter 19 x73y200 PR_PuertoRicoUSVI_D24', 'USGS 1 Meter 19 x74y200 PR_PuertoRicoUSVI_D24'],
              'acquired': '2025-03-20', 'retrieved': args.retrieved, 'crs': 'EPSG:32161', 'west': WINDOW['west'],
              'north': WINDOW['north'], 'cell_m': 1.0, 'columns': heights.shape[1], 'rows': heights.shape[0],
              'resampling': 'Bilinear, by the USGS service, onto a 1 m grid in EPSG:32161.',
              'vertical_datum_reported': 'North American Vertical Datum of 1988 (NAVD 88)',
              'encoding': '16-bit grayscale PNG. Elevation in metres = value / 100.',
              'response_sha256': hashlib.sha256(payload).hexdigest(),
              'control_checks': control_checks(terrain, stations)}
    (ROOT/TERRAIN_RECORD).write_text(json.dumps(record, indent=1, ensure_ascii=False)+'\n')
    print(json.dumps(record['control_checks']))


if __name__ == '__main__':
    main()
