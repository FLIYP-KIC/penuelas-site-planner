"""Run inside Blender with models/kahlua/kahlua.blend loaded."""
import math
from pathlib import Path

import bpy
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
print('Verified two Blender scenes, shared geometry, five door leaves, two bathrooms and A101/A102 dimensions.',
      Path(bpy.data.filepath).name)
