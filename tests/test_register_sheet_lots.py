"""Guard document registration, geometry recovery and the checked-in preview data."""
import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import register_sheet_lots as register
from shapely.geometry import Polygon
from audit_geometry import review_streets


def assert_reproduces(test, saved, rebuilt, path='preview'):
    """Keep structure/identity exact; allow only cross-platform floating-point roundoff.

    1e-10 degrees is about 0.011 mm, far below the source drawing precision.
    Hashes, candidate IDs, integer counts and string flags remain exact.
    """
    test.assertIs(type(saved),type(rebuilt),path)
    if isinstance(saved,dict):
        test.assertEqual(saved.keys(),rebuilt.keys(),path)
        for key in saved:assert_reproduces(test,saved[key],rebuilt[key],f'{path}.{key}')
    elif isinstance(saved,list):
        test.assertEqual(len(saved),len(rebuilt),path)
        for i,(a,b) in enumerate(zip(saved,rebuilt)):assert_reproduces(test,a,b,f'{path}[{i}]')
    elif isinstance(saved,float):
        test.assertTrue(math.isfinite(saved) and math.isfinite(rebuilt),path)
        test.assertAlmostEqual(saved,rebuilt,delta=1e-10,msg=path)
    else:test.assertEqual(saved,rebuilt,path)


class ReproductionToleranceTests(unittest.TestCase):
    def test_platform_roundoff_is_allowed(self):
        assert_reproduces(self,{'poly':[[18.06541839799445,-66.7]]},{'poly':[[18.065418397994453,-66.7]]})

    def test_coordinate_movement_or_identity_change_is_rejected(self):
        for a,b in [([18.0],[18.00000001]),({'candidate_id':'a'},{'candidate_id':'b'}),({'lot':1},{'lot':2})]:
            with self.assertRaises(AssertionError):assert_reproduces(self,a,b)


class SimilarityTests(unittest.TestCase):
    def test_recovers_rotation_scale_translation_and_y_reflection(self):
        expected=[168000,226000,.35,.01]
        controls=[]
        for x,y in [(0,0),(200,0),(200,300),(0,300),(90,150)]:
            e,n=register.project_point([x,y],expected)
            controls.append(dict(x=x,y=y,E=e,N=n))
        actual=register.fit_similarity(controls)
        for a,b in zip(actual,expected):self.assertAlmostEqual(a,b,places=9)
        self.assertEqual(register.project_point([0,1],[0,0,1,0]),(0,-1))

    def test_rejects_collinear_or_insufficient_controls(self):
        controls=[dict(x=i*200,y=0,E=i*70,N=0) for i in range(5)]
        for sample in (controls,controls[:3]):
            with self.assertRaises(ValueError):register.fit_similarity(sample)

    def test_rejects_revised_source_documents(self):
        with patch.object(register.hashlib,'sha256') as digest:
            digest.return_value.hexdigest.return_value='changed'
            with self.assertRaisesRegex(ValueError,'Source revision changed'):register.registration()


class RegisteredPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result,cls.sheet=register.build_candidates()
        cls.reg,cls.config,cls.drawings,cls.boundary=register.registration()

    def test_controls_have_held_out_checks_and_explicit_unlocated_points(self):
        self.assertEqual(self.reg['metrics']['fit']['count'],7)
        self.assertEqual(self.reg['metrics']['check']['count'],49)
        self.assertLess(self.reg['metrics']['check']['rms_m'],.05)
        self.assertLess(self.reg['metrics']['check']['max_m'],.08)
        self.assertEqual(self.reg['unlocated_survey_points'],[42,43,45,46,47,48,49])
        self.assertAlmostEqual(self.reg['metres_per_point'],.3529873557,places=8)

    def test_fit_does_not_use_check_coordinates(self):
        controls=[c for c in self.reg['controls'] if c['role']=='fit']
        self.assertEqual(register.fit_similarity(controls),self.reg['coefficients'])

    def test_curved_frontages_follow_banks_instead_of_shortcut_chord(self):
        paths={p['seqno']:p for p in self.drawings}
        for number in self.config['recovery']['curved_strip_path_seqnos']:
            line=register.capped_strip_centerline(paths[number])
            self.assertTrue(line.is_simple)
            self.assertGreater(line.length,120)
            self.assertGreater(line.length,2*register.math.dist(line.coords[0],line.coords[-1]))
        with self.assertRaises(ValueError):register.capped_strip_centerline({'items':[('l',(0,0),(50,0))]})

    def test_all_project_lots_have_one_valid_containing_candidate(self):
        lots=self.result['lots']
        self.assertEqual({c['lot'] for c in lots},set(range(1,152))|set(range(181,208)))
        self.assertEqual(len({c['candidate_id'] for c in lots}),178)
        polygons=[]
        for c in lots:
            p=Polygon([register.FROM_GEOGRAPHIC.transform(lon,lat) for lat,lon in c['poly']])
            self.assertTrue(p.is_valid)
            self.assertTrue(p.covers(register.Point(register.FROM_GEOGRAPHIC.transform(c['label'][1],c['label'][0]))))
            self.assertAlmostEqual(p.area,c['registered_area_m2'],delta=.01)
            polygons.append(p)
        self.assertFalse(any(a.intersection(b).area>1 for i,a in enumerate(polygons) for b in polygons[i+1:]))

    def test_lots_agree_with_their_reference_areas_without_rescaling_or_clipping(self):
        s=self.result['summary']
        self.assertEqual(s['area_agrees_within_one_percent'],178)
        self.assertEqual(s['area_review_lots'],[])
        self.assertEqual(s['parcel_edge_review_lots'],[])
        self.assertEqual(s['lots_with_review_flags'],0)
        self.assertEqual(s['known_parcel_edges_recovered'],55)
        self.assertEqual(s['parcel_slivers_within_document_tolerance'],[187,188,193])
        by_id={c['lot']:c for c in self.result['lots']}
        for lot in (187,188,193):
            self.assertGreater(by_id[lot]['outside_parcel_m2'],1)
            self.assertLess(by_id[lot]['max_vertex_outside_m'],self.reg['metrics']['check']['max_m'])

    def test_lot_197_follows_its_printed_dimensions_and_keeps_the_table_value_on_record(self):
        lot=next(c for c in self.result['lots'] if c['lot']==197)
        self.assertEqual(self.result['summary']['printed_area_lots'],[197])
        self.assertEqual((lot['area_basis'],lot['reference_area_m2'],lot['plan_area_m2']),('printed_dimensions',361.87,351.87))
        self.assertLess(abs(lot['area_difference_pct']),1)

    def test_phase_totals_match_the_plan_table(self):
        lots=self.result['lots']
        self.assertAlmostEqual(sum(c['registered_area_m2'] for c in lots if c['lot']>=181),11337.10,delta=10)
        self.assertAlmostEqual(sum(c['registered_area_m2'] for c in lots if c['lot']<181),56095.36,delta=10)

    def test_recovered_lots_do_not_overlap(self):
        shapes=[Polygon([register.FROM_GEOGRAPHIC.transform(lon,lat) for lat,lon in c['poly']]) for c in self.result['lots']]
        self.assertLess(max(a.intersection(b).area for i,a in enumerate(shapes) for b in shapes[i+1:] if a.distance(b)<1),.05)

    def test_printed_dimensions_agree_with_the_straight_lot_edges(self):
        review=self.result['dimension_review']
        straight=review['by_edge_type']['corner']
        self.assertEqual(review['labels_read'],640)
        self.assertGreaterEqual(straight['agrees']/(straight['agrees']+straight['differs']+straight['label_elsewhere']),.97)

    def test_every_remaining_dimension_difference_has_been_reviewed(self):
        notes=json.loads((ROOT/'scripts/data/sheet3-lot-review.json').read_text())['dimension_notes']
        reviewed=Counter({(note['lot'],note['printed_m']):note['edges'] for note in notes})
        self.assertEqual(Counter((row['lot'],row['printed_m']) for row in self.result['dimension_review']['differences']),reviewed)
        for note in notes:
            self.assertIn(note['status'],{'measurement','printed_in_pieces','confirm'})
            self.assertTrue(note['note'])

    def test_streets_keep_clear_of_the_lots_and_follow_the_drawn_centerlines(self):
        lots=register.unary_union([Polygon([register.FROM_GEOGRAPHIC.transform(lon,lat) for lat,lon in c['poly']]) for c in self.result['lots']])
        for feature in self.result['features']:
            if feature['kind']!='street':continue
            line=register.LineString([register.FROM_GEOGRAPHIC.transform(lon,lat) for lat,lon in feature['coordinates']])
            self.assertGreaterEqual(line.distance(lots),register.STREET_END_CLEARANCE_M,feature['name'])
        checks=self.result['streets_review']['centerline_check']
        self.assertEqual({name for name,check in checks.items() if check['dashes_checked']<7},{'Calle 4','Calle 6','Calle 9','Calle 12'})
        for name,check in checks.items():
            if name!='Calle 4':self.assertLess(check['median_offset_m'],.1,name)

    def test_calle_1_bends_smoothly_through_the_calle_2_station(self):
        streets={f['name']:f for f in self.result['features'] if f['kind']=='street'}
        points=[register.FROM_GEOGRAPHIC.transform(lon,lat) for lat,lon in streets['Calle 1']['coordinates']]
        station=register.Point(register.FROM_GEOGRAPHIC.transform(*streets['Calle 2']['coordinates'][-1][::-1]))
        self.assertLess(register.LineString(points).distance(station),.001)
        near=[i for i,p in enumerate(points) if station.distance(register.Point(p))<30]
        for i in near[1:-1]:
            a,b,c=points[i-1],points[i],points[i+1]
            turn=math.degrees(math.atan2((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]),(b[0]-a[0])*(c[0]-b[0])+(b[1]-a[1])*(c[1]-b[1])))
            self.assertLess(abs(turn),20)

    def test_area_change_from_cleaning_is_recorded_and_small(self):
        for lot in self.result['lots']:
            self.assertLess(abs(lot['outline_area_change_m2']),8,lot['lot'])

    def test_viewer_data_matches_reproducible_candidate_build(self):
        assert_reproduces(self,json.loads((ROOT/'src/data/registered_candidates.json').read_text()),self.result)

    def test_infrastructure_retains_source_identity_and_uncertainty(self):
        original=json.loads((ROOT/'infrastructure-review.json').read_text())['features']
        self.assertEqual(len(original),len(self.result['features']))
        for old,new in zip(original,self.result['features']):
            if old['kind'] == 'street':
                self.assertEqual((old['name'], old['kind'], old['source_page']), (new['name'], new['kind'], new['source_page']))
                continue
            self.assertEqual({k:v for k,v in old.items() if k!='coordinates'},{k:v for k,v in new.items() if k!='coordinates'})
            self.assertEqual(len(old['coordinates']),len(new['coordinates']))
    def test_calle_2_reproduces_the_stations_and_clears_the_lots(self):
        result = review_streets(self.result['lots'], self.result['features'])
        summary = self.result['streets_review']
        self.assertEqual(result['summary'], summary['summary'])
        self.assertEqual(result['summary']['inside_lots_m'], 0)
        self.assertEqual(result['lots'], [])
        route = summary['calle_2']
        self.assertEqual(route['former_crossed_lots'], [16, 17, 18, 19, 20, 21])
        self.assertAlmostEqual(route['former_centerline_inside_lots_m'], 79.8, delta=.2)
        self.assertAlmostEqual(route['length_m'], route['printed_length_m'], delta=.05)
        self.assertAlmostEqual(route['gap_to_calle_1_trace_m'], 0, delta=.01)
        calle1=next(f for f in self.result['features'] if f['name']=='Calle 1')
        self.assertLess(calle1['source_reference']['junction_source_residual_m'], .10)

    def test_review_findings_cover_exactly_the_flagged_lots(self):
        review = json.loads((ROOT / 'scripts/data/sheet3-lot-review.json').read_text())
        self.assertEqual(review['source_page'], 3)
        flagged = {str(lot['lot']) for lot in self.result['lots'] if lot['flags']}
        self.assertEqual(set(review['lots']), flagged)
        source_paths = {drawing['seqno'] for drawing in self.drawings}
        self.assertEqual(set(review['resolved']), {'182', '183', '187', '188', '193', '197'})
        for note in review['resolved'].values():
            self.assertTrue(note['finding'] and note['outcome'])
            self.assertLessEqual(set(note['source_paths']), source_paths)


if __name__=='__main__':unittest.main()
