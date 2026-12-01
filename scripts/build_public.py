"""Build the standalone public map from explicitly selected geometry and terrain."""
import argparse
import base64
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'work' / 'public-site'
DEM = 'assets/embedded/052b7f50221711fda6115640098be65eed77d7f1fc96d999be821316de14d029.bin'
EXTERIOR = 'models/kahlua/kahlua.glb'


def read_data(name):
    return json.loads((ROOT / 'src' / 'data' / name).read_text(encoding='utf-8'))


def engineering_data(name):
    path = ROOT / 'scripts' / 'data' / (name + '-network.json')
    return json.loads(path.read_text(encoding='utf-8'))


def public_exterior():
    """Ship the exterior mesh and materials without authoring metadata or other resources."""
    raw = (ROOT / EXTERIOR).read_bytes()
    magic, version, total, length, kind = struct.unpack_from('<4sIII4s', raw)
    if (magic, version, total, kind) != (b'glTF', 2, len(raw), b'JSON'):
        raise ValueError('Expected one GLB 2.0 exterior')
    source = json.loads(raw[20:20 + length])
    data = raw[20 + length:]
    binary_length, binary_kind = struct.unpack_from('<I4s', data)
    if binary_kind != b'BIN\0' or binary_length != len(data) - 8:
        raise ValueError('Expected one embedded GLB buffer')
    if set(source) != {'asset', 'scene', 'scenes', 'nodes', 'materials', 'meshes',
                       'accessors', 'bufferViews', 'buffers'} or len(source['buffers']) != 1:
        raise ValueError('Review unexpected Kahlua exterior content before exporting')
    if len(source['nodes']) != 7 or any(set(node) - {'mesh', 'name', 'extras'} for node in source['nodes']):
        raise ValueError('Expected seven untransformed exterior groups')
    if set(source['buffers'][0]) != {'byteLength'}:
        raise ValueError('Expected a local binary buffer')

    def fields(rows, *allowed):
        return [{key: row[key] for key in allowed if key in row} for row in rows]

    model = {
        'asset': {'version': '2.0'},
        'scene': source['scene'],
        'scenes': fields(source['scenes'], 'nodes'),
        'nodes': fields(source['nodes'], 'mesh'),
        'buffers': source['buffers'],
        'bufferViews': fields(source['bufferViews'], 'buffer', 'byteOffset', 'byteLength', 'byteStride', 'target'),
        'accessors': fields(source['accessors'], 'bufferView', 'componentType', 'count', 'type', 'min', 'max', 'byteOffset'),
        'meshes': [{'primitives': [
            {'attributes': {'POSITION': p['attributes']['POSITION'], 'NORMAL': p['attributes']['NORMAL']},
             'indices': p['indices'], 'material': p['material']}
            for p in mesh['primitives']]} for mesh in source['meshes']],
        'materials': [
            {'doubleSided': m['doubleSided'], 'pbrMetallicRoughness': {
                key: m['pbrMetallicRoughness'][key] for key in ('baseColorFactor', 'metallicFactor', 'roughnessFactor')
            }} for m in source['materials']],
    }
    chunk = json.dumps(model, separators=(',', ':'), allow_nan=False).encode()
    chunk += b' ' * (-len(chunk) % 4)
    return struct.pack('<4sIII4s', b'glTF', 2, 20 + len(chunk) + len(data), len(chunk), b'JSON') + chunk + data


def public_network(source, point_key, xz):
    nodes = []
    for p in source[point_key]:
        point = {'id': int(p['id']), 'at': xz(p['lat'], p['lon']),
                 'top': p.get('top'), 'invert': p.get('invert')}
        if point_key == 'structures':
            point['kind'] = {'inlet': 0, 'junction box': 1, 'headwall': 2}[p['kind']]
            point['outfall'] = int(p['outfall'])
        nodes.append(point)
    runs = []
    for r in source['runs']:
        run = {'start': int(r['from']), 'end': int(r['to']), 'drawn': float(r['measured_m']),
               'printed': r.get('length')}
        if point_key == 'structures':
            run['diameter'] = r.get('diameter_in')
        else:
            run['slope'] = r.get('slope')
        runs.append(run)
    network = {'nodes': nodes, 'runs': runs}
    if point_key == 'structures':
        network['basinOutfall'] = next(int(p['id']) for p in source[point_key] if p.get('receives') == 'retention basin')
    return network


def public_model(plan, homes, boundary, meta, raw_dem, earth, sewer, storm, water):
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
    grades = {p['lot']: p for p in earth['lots']}
    registered = {p['lot']: p for p in plan['lots']}
    placements = {p['lot']: p for p in homes['homes'] if p['status'] == 'placed'}
    street_names = [p['name'] for p in plan['features'] if p['kind'] == 'street']
    for row in lots:
        lot_id = row['id']
        p, g = registered[lot_id], grades[lot_id]
        row.update(reference=p['reference_area_m2'], label=xz(*p['label']),
                   pad=g['pad_elevation_m'], existing=g['existing_ground_m'],
                   cut=g['cut_m3'], fill=g['fill_m3'])
        h = placements.get(lot_id)
        row['street'] = street_names.index(h['street']) if h and h['street'] in street_names else None
        row['frontage'] = h.get('frontage_m') if h else None
        row['clearance'] = h.get('outline_clearance_m') if h else None
        row['placement'] = [h['x'], h['z'], h['angle']] if h else None
    area_keys = {'Park': 'park', 'Play area': 'play', 'Retention basin': 'basin'}
    areas = {area_keys[f['name']]: [xz(*p) for p in f['coordinates']]
             for f in plan['features'] if f['kind'] == 'area'}
    avenue = next(f['coordinates'] for f in plan['features'] if f['name'] == 'Avenida Valdivieso')
    # The south endpoint of the traced avenue is the approach from PR-132.
    entrance = xz(*min(avenue, key=lambda point: point[0]))
    return {'terrain': {'width': width, 'depth': depth, 'cols': nx, 'rows': nz, 'heightDm': height_dm},
            'areas': areas, 'streetNames': street_names, 'entrance': entrance,
            'sewer': public_network(sewer, 'manholes', xz), 'storm': public_network(storm, 'structures', xz),
            'water': {'main': water['phase2']['main_m'], 'diameter': water['main_diameter_in'],
                      'hydrants': water['phase2']['hydrant_count'], 'shared': water['shared_feed']['main_m']},
            'boundary': [xz(p['lat'], p['lon']) for p in boundary],
            'streets': [[xz(*p) for p in f['coordinates']] for f in plan['features'] if f['kind'] == 'street'],
            'lots': sorted(lots, key=lambda row: row['id'])}


def build():
    view = ROOT / 'src' / 'public'
    model = public_model(read_data('registered_candidates.json'), read_data('kahlua_homes.json'),
                         read_data('bnd.json'), read_data('meta.json'), (ROOT / DEM).read_bytes(),
                         read_data('aligned_earthwork.json'), engineering_data('sewer'),
                         engineering_data('storm'), engineering_data('water'))
    survey = json.loads((ROOT / 'survey-boundary.json').read_text(encoding='utf-8'))
    registration = read_data('registered_candidates.json')['registration']
    # The boundary geometry is rounded for the viewer. Match the original survey by position.
    boundary = read_data('bnd.json')
    index = {(p['lat'], p['lon']): i for i, p in enumerate(boundary)}
    by_number = {p['pt']: index[(p['lat'], p['lon'])] for p in survey}
    model['controls'] = [{'point': c['survey_point'], 'index': by_number[c['survey_point']],
                          'fit': int(c['role'] == 'fit'), 'residual': round(c['residual_m'], 3)}
                         for c in registration['controls']]
    model['terrain']['base'] = read_data('meta.json')['emin']
    parts = {'SHARED_STYLES': (ROOT / 'src/styles.css').read_text(encoding='utf-8'),
             'INTERACTION': (ROOT / 'src/interaction.js').read_text(encoding='utf-8'),
             'SHEETS': (view / 'sheets.js').read_text(encoding='utf-8'),
             'LANGUAGE': (view / 'language.js').read_text(encoding='utf-8'),
             'TOUR': (view / 'tour.js').read_text(encoding='utf-8'),
             'STYLES': (view / 'map.css').read_text(encoding='utf-8'),
             'MODEL': json.dumps(model, allow_nan=False, separators=(',', ':')).replace('<', '\\u003c'),
             'ORTHO': base64.b64encode((ROOT / 'assets/public/penuelas-ortho.jpg').read_bytes()).decode('ascii'),
             'PANELS': (view / 'panels.js').read_text(encoding='utf-8'),
             'THREE': (ROOT / 'vendor/three.min.js').read_text(encoding='utf-8'),
             'GLTF': (ROOT / 'vendor/GLTFLoader.js').read_text(encoding='utf-8'),
             'EXTERIOR': base64.b64encode(public_exterior()).decode('ascii'),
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
