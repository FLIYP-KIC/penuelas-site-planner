"""Build the standalone public map from explicitly selected geometry and terrain."""
import argparse
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'work' / 'public-site'
DEM = 'assets/embedded/052b7f50221711fda6115640098be65eed77d7f1fc96d999be821316de14d029.bin'


def read_data(name):
    return json.loads((ROOT / 'src' / 'data' / name).read_text(encoding='utf-8'))


def public_model(plan, homes, boundary, meta, raw_dem):
    width, depth = meta['W'], meta['D']

    def xz(lat, lon):
        x = ((lon - meta['minlon']) / (meta['maxlon'] - meta['minlon']) - .5) * width
        z = ((meta['maxlat'] - lat) / (meta['maxlat'] - meta['minlat']) - .5) * depth
        return [round(x, 2), round(z, 2)]

    # Sample an evenly spaced grid, including both ends of the original DEM.
    nx, nz = 101, 117
    cols, rows = meta['cols'], meta['rows']
    heights = struct.unpack(f'<{cols * rows}H', raw_dem)
    height_dm = []
    for j in range(nz):
        row = round(j * (rows - 1) / (nz - 1))
        for i in range(nx):
            col = round(i * (cols - 1) / (nx - 1))
            height_m = heights[row * cols + col] * (meta['emax'] - meta['emin']) / 65535
            height_dm.append(round(height_m * 10))

    footprints = {h['lot']: [[round(x, 2), round(z, 2)] for x, z in h['envelope']]
                  for h in homes['homes'] if h['status'] == 'placed'}
    lots = [{'id': int(lot['lot']), 'phase': int(lot['phase']),
             'area': float(lot['registered_area_m2']), 'ring': [xz(*p) for p in lot['poly']],
             'home': footprints.get(lot['lot'], [])} for lot in plan['lots']]
    return {'terrain': {'width': width, 'depth': depth, 'cols': nx, 'rows': nz, 'heightDm': height_dm},
            'boundary': [xz(p['lat'], p['lon']) for p in boundary],
            'streets': [[xz(*p) for p in f['coordinates']] for f in plan['features'] if f['kind'] == 'street'],
            'lots': sorted(lots, key=lambda row: row['id'])}


def build():
    view = ROOT / 'src' / 'public'
    model = public_model(read_data('registered_candidates.json'), read_data('aligned_homes.json'),
                         read_data('bnd.json'), read_data('meta.json'), (ROOT / DEM).read_bytes())
    parts = {'STYLES': (view / 'map.css').read_text(encoding='utf-8'),
             'MODEL': json.dumps(model, allow_nan=False, separators=(',', ':')),
             'THREE': (ROOT / 'vendor/three.min.js').read_text(encoding='utf-8'),
             'ORBIT': (ROOT / 'vendor/orbit-controls.js').read_text(encoding='utf-8'),
             'PLAN': (ROOT / 'src/plan-view.js').read_text(encoding='utf-8'),
             'VIEW': (view / 'map.js').read_text(encoding='utf-8')}
    html = (view / 'index.html').read_text(encoding='utf-8')
    for key, value in parts.items():
        token = '@@' + key + '@@'
        if html.count(token) != 1:
            raise ValueError(f'Expected exactly one {token} in the public page')
        html = html.replace(token, value)
    return html.encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify the existing public output')
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    index = OUTPUT / 'index.html'
    if any(p != index for p in OUTPUT.iterdir()) or index.is_symlink():
        parser.error('Public output must contain only index.html')
    data = build()
    if args.check:
        if not index.is_file() or index.read_bytes() != data:
            parser.exit(1, 'Rebuild the public map with scripts/build_public.py\n')
    else:
        index.write_bytes(data)
    print(f'Public map: {index} ({len(data):,} bytes)')


if __name__ == '__main__':
    main()
