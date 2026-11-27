"""A102 roof in drawing feet. Spot elevations are inches above the low-point datum."""
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


WEST = 5 / 12
RIDGE = 12 + 10 / 12
EAST = 24 + 10 / 12
CARPORT = 30 + 10 / 12
LOW_POINTS = (
    (WEST, 1.5), (WEST, 16.5), (WEST, 32.5), (WEST, 43.627), (WEST, 49.92),
    (EAST, 1.5), (EAST, 16.5), (EAST, 29), (CARPORT, 35.5), (CARPORT, 53),
)


def build(collection, material, local, outline, soffit, datum, foot):
    # At the three +3" leaders the ridge is continuous on A102. The small
    # crickets have drawn crease lines but no printed intermediate heights.
    heights = {}
    edges = []

    def point(x, d, inches):
        key = (x, d)
        if key in heights and abs(heights[key] - inches) > 1e-7:
            raise ValueError(f'Conflicting A102 roof elevation at {key}')
        heights[key] = inches
        return key

    def line(*points):
        edges.extend(zip(points, points[1:]))

    for x, d in outline:
        point(x, d, 0)
    for x, d in LOW_POINTS:
        point(x, d, 0)
    ridge = [point(RIDGE, d, 3) for d in (.5, 9, 16.5, 24.5, 29, 31.5, 35.5,
                                           38.06, 44.253, 45.5, 46, 50.5, 54)]
    line(*ridge)

    # March down each parapet. A cricket diverts flow from its centre toward
    # the tagged zero at either end. Its tip lies on the main pitched plane.
    def cricket(edge, start, middle, end):
        tip_x = edge + (3 if edge == WEST else -3)
        rise = 3 * abs(tip_x - edge) / abs(RIDGE - edge)
        tip = point(tip_x, middle, rise)
        line(point(edge, start, 0), tip, point(edge, end, 0))
        line(tip, point(edge, middle, rise))

    for section in [(WEST, 1.5, 9, 16.5), (WEST, 16.5, 24.5, 32.5),
                    (WEST, 32.5, 38.06, 43.627), (EAST, 1.5, 9, 16.5),
                    (EAST, 16.5, 22.753, 29), (CARPORT, 35.5, 44.253, 53)]:
        cricket(*section)

    # Truncated diagonals land on the rear edge, shoulder, entrance blade or
    # front edge. X/D are vector endpoints on A102 rounded to 0.001 drawing ft.
    def partial(edge, low_d, end_d, tip_x):
        rise = 3 * abs(tip_x - edge) / abs(RIDGE - edge)
        tip = point(tip_x, end_d, rise)
        line(point(edge, low_d, 0), tip, point(edge, end_d, rise))

    partial(WEST, 1.5, .5, WEST + .4)
    partial(EAST, 1.5, .5, EAST - .4)
    partial(WEST, 43.627, 45.5, 1.233)
    partial(WEST, 49.92, 46, 2.527)
    partial(CARPORT, 35.5, 31.5, 29.467)
    partial(CARPORT, 53, 54, 30.493)

    # Constrain the change in width at the carport and the interior parapet.
    shoulder = point(EAST, 31.5, 3 * (CARPORT - EAST) / (CARPORT - RIDGE))
    line(point(RIDGE, 31.5, 3), shoulder, (29.467, 31.5))
    point(WEST, 50.5, 0)
    boundary = [(WEST, .5), (EAST, .5), shoulder, (CARPORT, 31.5),
                (CARPORT, 54), (RIDGE, 54), (RIDGE, 50.5), (WEST, 50.5)]
    for a, b in zip(boundary, boundary[1:] + boundary[:1]):
        # Include collinear intermediate stations so all low-point vertices
        # and cricket crests are shared by the adjoining facets.
        axis = 0 if a[1] == b[1] else 1
        lo, hi = sorted((a[axis], b[axis]))
        pts = sorted((p for p in heights if p[1-axis] == a[1-axis] and lo <= p[axis] <= hi),
                     key=lambda p: p[axis])
        line(*pts)

    xy = list(heights)
    idx = {p: i for i, p in enumerate(xy)}
    constraints = list({tuple(sorted((idx[a], idx[b]))) for a, b in edges})
    vertices, _, faces, origins, _, parents = delaunay_2d_cdt(
        [Vector(p) for p in xy], sorted(constraints), [[idx[p] for p in outline]], 0, 1e-5)
    # The crease network has no interior crossings. Fail on an unmapped vertex
    # rather than silently assigning a guessed elevation.
    if any(len(ids) != 1 for ids in origins):
        raise ValueError('Unexpected intersection or duplicate in A102 roof trace')
    keys = [xy[ids[0]] for ids in origins]
    by_key = {p: i for i, p in enumerate(keys)}
    top = [local(x, d, datum + heights[x, d] * foot / 12) for x, d in keys]
    mesh_verts = top + [local(x, d, soffit) for x, d in keys]
    count = len(vertices)
    top_faces = [tuple(face) for face, parent in zip(faces, parents) if 0 in parent]
    mesh_faces = top_faces + [tuple(i + count for i in reversed(face)) for face in top_faces]
    for a, b in zip(outline, outline[1:] + outline[:1]):
        i, j = by_key[a], by_key[b]
        mesh_faces.append((i, j, j + count, i + count))

    name = 'Roof field | A102 ridge, crickets and ten low points'
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(mesh_verts, [], mesh_faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    mesh.materials.append(material)
    for label, points in [('A102 | ten 0.00 in points', LOW_POINTS), ('A102 | +3 in ridge', ridge)]:
        obj.vertex_groups.new(name=label).add([by_key[p] for p in points], 1, 'REPLACE')
    obj['source'] = 'A102 roof plan. Ridge +3 in, ten edge spots 0.00 in. Cricket heights interpolated.'
    return obj
