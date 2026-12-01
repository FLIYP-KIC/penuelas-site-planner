"""Draw marked orthographic front and plan projections from the exported GLB.

Standard-library only. This reference is schematic, not a construction drawing.
"""
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'models/kahlua'


def build():
    raw = (MODEL / 'kahlua.glb').read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20 + size])
    blob = raw[28 + size:]

    def values(index):
        item = doc['accessors'][index]
        view = doc['bufferViews'][item['bufferView']]
        count = {'SCALAR': 1, 'VEC3': 3}[item['type']]
        code = {5123: 'H', 5125: 'I', 5126: 'f'}[item['componentType']]
        fmt = '<' + code * count
        start = view.get('byteOffset', 0) + item.get('byteOffset', 0)
        step = view.get('byteStride', struct.calcsize(fmt))
        return [struct.unpack_from(fmt, blob, start + i * step) for i in range(item['count'])]

    triangles = []
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            points = values(primitive['attributes']['POSITION'])
            indices = [v[0] for v in values(primitive['indices'])]
            color = doc['materials'][primitive['material']]['pbrMetallicRoughness']['baseColorFactor']
            color = '#' + ''.join(f'{round(c ** (1 / 2.2) * 255):02x}' for c in color[:3])
            for i in range(0, len(indices), 3):
                triangles.append(([points[j] for j in indices[i:i + 3]], color))

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="850" viewBox="0 0 1200 850">',
             '<title>Kahlua marked front and plan, metres before lot rotation</title>',
             '<rect width="1200" height="850" fill="#f8faf8"/>',
             '<style>text{font-family:Arial,sans-serif;fill:#183c35;font-size:16px}.small{font-size:13px}.heading{font-size:23px;font-weight:bold}.mark{stroke:#087f8c;stroke-width:1.5;fill:none}.datum{stroke:#ae365f;stroke-width:1.5;stroke-dasharray:5 4;fill:none}</style>',
             '<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0,0L6,3L0,6" fill="#087f8c"/></marker></defs>']

    def text(x, y, label, cls='', anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{label}</text>')

    def path(d, cls='mark', arrow=False):
        parts.append(f'<path d="{d}" class="{cls}"' + (' marker-end="url(#arrow)"' if arrow else '') + '/>')

    def project(point, plan):
        x, y, z = point
        return (910 - 30 * x, 418 - 30 * z) if plan else (325 - 49 * x, 380 - 49 * y)

    def draw(plan):
        axis = 1 if plan else 2
        ordered = sorted(triangles, key=lambda item: sum(p[axis] for p in item[0]), reverse=not plan)
        for points, color in ordered:
            p = [project(v, plan) for v in points]
            twice_area = (p[1][0]-p[0][0])*(p[2][1]-p[0][1])-(p[2][0]-p[0][0])*(p[1][1]-p[0][1])
            if abs(twice_area) < .01:
                continue
            xy = ' '.join(f'{x:.2f},{y:.2f}' for x, y in p)
            parts.append(f'<polygon points="{xy}" fill="{color}"/>')

    text(40, 45, 'Kahlua · model alignment reference', 'heading')
    text(40, 73, 'A101 / A102 · visible June 2022 revisions · one unit = one metre · no saved lot turn baked into GLB')
    text(40, 124, 'Front · looking toward local +Z', 'heading')
    text(715, 124, 'Plan · rear at top', 'heading')
    draw(False)
    draw(True)

    # Front: origin is projected through the house; it is not the front face.
    path('M65,380H586', 'datum')
    path('M325,366V394M311,380H339', 'datum')
    text(65, 419, 'Enclosed finished floor: Y = 0 m')
    text(65, 443, 'Origin (0, 0, 0), projected from inside the house', 'small')
    text(405, 354, 'CARPORT', 'small')
    path('M452,458L452,388')
    text(350, 481, 'Carport floor: Y = −0.1524 m', 'small')
    text(65, 529, 'Entrance wing extends to floor level.', 'small')
    text(65, 551, 'Door headroom remains open below the upper band.', 'small')
    text(65, 594, 'Check before construction', 'heading')
    for i, label in enumerate([
            'Floor step is an elevation interpretation; confirm it.',
            'A101 wing and A102 upper band differ by 0.3048 m.',
            'Colours, glazing and finishes are schematic.',
            'This model datum is separate from the engineering pad.']):
        text(65, 625 + 23*i, label, 'small')

    # Plan axes and dimensional reference use actual GLB positions.
    ox, oy = project((0, 0, 0), True)
    path(f'M{ox-8},{oy}H{ox+8}M{ox},{oy-8}V{oy+8}', 'datum')
    text(ox-10, oy-17, 'Origin', 'small', 'end')
    path(f'M{ox},{oy}h-65', arrow=True)
    text(ox-75, oy+5, '+X', 'small', 'end')
    path(f'M{ox},{oy}v-75', arrow=True)
    text(ox+10, oy-64, '+Z · rear', 'small')
    text(715, 750, '+Y is up (out of this plan)', 'small')
    a = project((4.3942, 0, 8.1016), True)[0]
    b = project((-3.302, 0, 8.1016), True)[0]
    path(f'M{a},166V180M{a},170H{b}M{b},166V180')
    text((a+b)/2, 162, '25 ft 3 in = 7.6962 m', 'small', 'middle')
    cx, cy = project((-2.2733, -.1524, -8.51), True)
    path(f'M{cx},{cy-25}V{cy+37}', arrow=True)
    text(cx, cy+60, 'Carport faces −Z', '', 'middle')
    text(715, 772, 'Roof: 9.5504 × 16.6116 m', 'small')
    text(715, 795, 'Including entry wing: 10.3124 × 16.6116 m', 'small')
    text(40, 814, 'Projected from kahlua.glb · SHA-256 ' + hashlib.sha256(raw).hexdigest()[:20], 'small')
    parts.append('</svg>')
    (MODEL / 'alignment-reference.svg').write_text('\n'.join(parts) + '\n')


if __name__ == '__main__':
    build()
