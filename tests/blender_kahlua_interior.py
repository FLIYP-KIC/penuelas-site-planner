"""Run inside Blender with models/kahlua/kahlua.blend loaded."""
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

FOOT = .3048
full = bpy.data.scenes['01 Kahlua | complete house']
cutaway = bpy.data.scenes['02 Kahlua | roof-off interior']


def bounds(name):
    obj = full.objects[name]
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return [(min(p[i] for p in points), max(p[i] for p in points)) for i in range(3)]


def size(name, axis):
    low, high = bounds(name)[axis]
    return high - low


def check(name, actual, feet):
    assert math.isclose(actual, feet * FOOT, abs_tol=1e-5), (name, actual, feet * FOOT)


assert cutaway.camera and full.camera and cutaway.camera != full.camera
assert 'Roof | A102' in full.collection.children and 'Roof | A102' not in cutaway.collection.children
assert 'Interior | overhead cabinets' in full.collection.children
assert 'Interior | overhead cabinets' not in cutaway.collection.children
assert full.objects['Island | 5 ft 6 in worktop'] == cutaway.objects['Island | 5 ft 6 in worktop']
assert len([obj for obj in full.objects if obj.get('schedule', '').startswith('A101 door 3')]) == 5
assert len([obj for obj in full.objects if obj.name.endswith('shower pan')]) == 2
assert len([obj for obj in full.objects if obj.name.endswith('WC bowl')]) == 2

check('Kitchen island width', size('Island | 5 ft 6 in worktop', 0), 3)
check('Kitchen island length', size('Island | 5 ft 6 in worktop', 1), 5.5)
check('Worktop height', bounds('Island | 5 ft 6 in worktop')[2][1], 3)
check('Aisle from counter edge to island edge',
      bounds('Sink counter | rim')[0][0] - bounds('Island | 5 ft 6 in worktop')[0][1], 3.5)
for name in ['Hall bath', 'Primary bath']:
    check(name+' clear width', size(name+' | floor', 0), 8+4/12)
    check(name+' clear depth', size(name+' | floor', 1), 5)
    check(name+' shower width', size(name+' | shower pan', 0), 2.5)
check('Hinged leaf width', size('Rear west bedroom | door 3', 1), 3)
check('Hinged leaf height', size('Rear west bedroom | door 3', 2), 7+11/12)
assert all(not i.filepath or i.packed_file for i in bpy.data.images if i.source == 'FILE')
roof = full.objects['Roof field | A102 ridge, crickets and ten low points']
assert roof.name not in cutaway.objects
bm = bmesh.new()
bm.from_mesh(roof.data)
assert all(e.is_manifold for e in bm.edges), 'Roof must be one closed slab'
assert bm.calc_volume() > 0
bm.free()
def group_vertices(name):
    index = roof.vertex_groups[name].index
    return [v.co for v in roof.data.vertices if any(g.group == index for g in v.groups)]
low = group_vertices('A102 | ten 0.00 in points')
ridge = group_vertices('A102 | +3 in ridge')
assert len(low) == 10 and len(ridge) >= 3
for v in low:
    for top in ridge:
        check('Roof ridge above each recorded low point', top.z - v.z, 3/12)
roof.data.calc_loop_triangles()
projected_area = sum(t.area * t.normal.z for t in roof.data.loop_triangles if t.normal.z > 0)
assert math.isclose(projected_area, 137.09, abs_tol=.001), projected_area
print('Verified both Blender scenes, five doors, two bathrooms, roof topology, ridge and ten A102 low points.',
      Path(bpy.data.filepath).name)
