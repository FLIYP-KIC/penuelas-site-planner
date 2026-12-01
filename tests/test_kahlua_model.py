"""The authored GLB must agree with the drawing record and every placed review."""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import unittest
from shapely.geometry import Polygon

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from check_kahlua_placements import build, transformed
from data_tolerance import differences
from place_aligned_homes import to_xy


def glb():
    raw=(ROOT/'models/kahlua/kahlua.glb').read_bytes()
    magic,version,size=struct.unpack_from('<III',raw)
    if (magic,version,size)!=(0x46546c67,2,len(raw)):raise ValueError('Invalid GLB header')
    count,kind=struct.unpack_from('<II',raw,12)
    if kind!=0x4e4f534a:raise ValueError('Missing JSON chunk')
    return raw,json.loads(raw[20:20+count]),raw[28+count:]


def positions(doc,blob,mesh):
    for primitive in mesh['primitives']:
        a=doc['accessors'][primitive['attributes']['POSITION']];view=doc['bufferViews'][a['bufferView']]
        assert a['componentType']==5126 and a['type']=='VEC3'
        offset=view.get('byteOffset',0)+a.get('byteOffset',0)
        for i in range(a['count']):yield struct.unpack_from('<fff',blob,offset+i*view.get('byteStride',12))


class KahluaModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=json.loads((ROOT/'models/kahlua/model.json').read_text())
        cls.homes=json.loads((ROOT/'src/data/kahlua_homes.json').read_text())
        cls.raw,cls.glb,cls.blob=glb()

    def test_self_contained_lightweight_static_asset(self):
        self.assertLess(len(self.raw),200_000)
        self.assertEqual(len(self.glb['meshes']),7)
        self.assertFalse(self.glb.get('extensionsRequired'))
        self.assertFalse(self.glb.get('animations'))
        self.assertTrue(all('uri' not in b for b in self.glb['buffers']))
        self.assertFalse(self.glb.get('images'))
        self.assertTrue(all(not any(k in n for k in ('rotation','scale','translation','matrix')) for n in self.glb['nodes']))

    def test_exported_bounds_are_full_size_metres_with_entrance_projection(self):
        pts=[p for m in self.glb['meshes'] for p in positions(self.glb,self.blob,m)]
        spans=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
        self.assertAlmostEqual(spans[0],10.3124,places=4)
        self.assertAlmostEqual(spans[2],16.6116,places=4)
        self.assertAlmostEqual(min(p[2] for p in pts),-8.51,places=4)
        self.assertAlmostEqual(max(p[1] for p in pts),3.2258,places=4)

    def test_known_dimension_endpoints_are_actual_exported_floor_vertices(self):
        node=next(n for n in self.glb['nodes'] if n['name']=='Kahlua_Concrete')
        pts=list(positions(self.glb,self.blob,self.glb['meshes'][node['mesh']]))
        found=[]
        for label in ['a','b']:
            target=self.model['check_dimension'][label]
            nearest=min(pts,key=lambda p:math.dist(p,target));found.append(nearest)
            self.assertLess(math.dist(nearest,target),1e-5)
        self.assertAlmostEqual(math.dist(*found),25.25*.3048,places=5)

    def test_front_elevation_handedness_and_carport_datum(self):
        x,y,z=self.model['carport_front_local_m']
        self.assertAlmostEqual(x,-2.2733,places=5) # right side when looking along +Z from the front
        self.assertAlmostEqual(y,-.1524)
        self.assertEqual(z,-8.51)

    def test_exported_roof_has_the_ten_a102_low_points_and_three_inch_ridge(self):
        node = next(n for n in self.glb['nodes'] if n['name'] == 'Kahlua_Roof')
        points = list(positions(self.glb, self.blob, self.glb['meshes'][node['mesh']]))
        def assert_roof_vertex(x_ft, depth_ft, height_m):
            expected = ((14 + 5/12 - x_ft) * .3048, height_m, (54.5 - depth_ft) * .3048 - 8.51)
            self.assertLess(min(math.dist(p, expected) for p in points), .0001, expected)
        for edge, depths in [(5/12, [1.5,16.5,32.5,43.627,49.92]),
                             (24+10/12, [1.5,16.5,29]), (30+10/12, [35.5,53])]:
            for depth in depths:
                assert_roof_vertex(edge, depth, 2.5654)
        for depth in [9,24.5,38.06]:
            assert_roof_vertex(12+10/12, depth, 2.5654 + .0762)

    def test_all_positions_and_yaws_are_preserved_including_lot_53(self):
        baseline={h['lot']:h for h in json.loads((ROOT/'src/data/aligned_homes.json').read_text())['homes']}
        self.assertEqual(len(self.homes['homes']),178)
        for h in self.homes['homes']:
            for key in ['x','z','angle','orientation_offset_deg']:
                self.assertEqual(h[key],baseline[h['lot']][key],(h['lot'],key))
        self.assertEqual(abs(baseline[53]['orientation_offset_deg']),30)

    def test_actual_outlines_fit_with_no_pairs_overlapping(self):
        plan=json.loads((ROOT/'src/data/registered_candidates.json').read_text());meta=json.loads((ROOT/'src/data/meta.json').read_text())
        lots={l['lot']:Polygon([to_xy(*p,meta) for p in l['poly']]) for l in plan['lots']}
        shapes=[]
        for h in self.homes['homes']:
            shape=Polygon(h['envelope']);self.assertTrue(shape.is_valid)
            self.assertLess(shape.difference(lots[h['lot']]).area,1e-7,h['lot']);shapes.append(shape)
        self.assertFalse(any(a.intersection(b).area>.01 for i,a in enumerate(shapes) for b in shapes[i+1:]))

    def test_recomputed_approaches_start_at_drawn_carport(self):
        x,_,z=self.model['carport_front_local_m']
        profiles={p['lot']:p for p in json.loads((ROOT/'src/data/lot_profiles.json').read_text())['lots']}
        for h in self.homes['homes']:
            self.assertLess(math.dist(h['carport_front'],transformed((x,z),h)),1e-9, h['lot'])
            self.assertEqual(profiles[h['lot']]['path_local'][0],h['carport_front'])
        self.assertEqual(self.homes['summary']['access']['review'],[34,53,54])
        self.assertEqual(self.homes['summary']['front_allowance_review'],[9,52,181,183,192])

    def test_area_categories_are_separate_and_do_not_claim_approval_equivalence(self):
        a=self.homes['areas_m2']
        self.assertAlmostEqual(a['approval_gross'],135.82424448)
        self.assertAlmostEqual(a['enclosed_outer_wall_estimate']+a['covered_carport_estimate']+a['covered_entry_estimate'],a['roof_projection_excluding_blade'],places=3)
        self.assertGreater(a['roof_projection_excluding_blade']-a['approval_gross'],1)

    def test_sources_and_rebuilt_screening_are_current(self):
        for name,digest in self.homes['source_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertEqual(differences(self.homes,build(),1e-8),[])

    def test_archived_six_page_drawings_have_identical_rendered_content(self):
        import pymupdf
        a=pymupdf.open(ROOT/'inputs/Plano_-_Casa_Modelo_Kahlua.pdf')
        b=pymupdf.open(ROOT/'source-docs/originals/Penuelas_plans/PLANO - 2023.02.08 MODELO KAHLUA ACTUALIZADO.pdf')
        self.assertEqual(len(a),6);self.assertEqual(len(b),6)
        for x,y in zip(a,b):
            self.assertEqual(x.get_text(),y.get_text())
            self.assertEqual(x.get_pixmap().samples,y.get_pixmap().samples)
