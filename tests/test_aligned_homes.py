"""Check that the conceptual home overlay agrees with its visible lot geometry."""
import hashlib
import json
import math
import sys
import unittest
from pathlib import Path
from shapely.geometry import LineString, Polygon, box
from shapely.affinity import rotate, translate

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from place_aligned_homes import (FRONT, FRONT_ALLOWANCE, MIN_SIDE_CLEARANCE_M, ORIENTATION_REVIEW_DEG, REAR,
                                 TARGET_SIDE_CLEARANCE_M, WIDTH, choose_frontage, fit_home, follow_row,
                                 front_direction, lots_under_side_clearance, street_frontages, to_xy)


# Viewer frame: x points east and z points south, so a street at larger z lies south of a lot.
SOUTH, EAST, NORTH = (0, 1), (1, 0), (0, -1)


def lot_box(west, north, width=13, depth=24):
    return box(west, north, west+width, north+depth)


def street(name, *points):
    return name, LineString(points)


class AlignedHomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((ROOT/'src/data/aligned_homes.json').read_text())
        cls.lots={l['lot']:l for l in json.loads((ROOT/'src/data/registered_candidates.json').read_text())['lots']}
        cls.meta=json.loads((ROOT/'src/data/meta.json').read_text())

    def test_sources_and_complete_lot_inventory(self):
        self.assertEqual({h['lot'] for h in self.data['homes']},set(self.lots))
        self.assertEqual(len(self.data['homes']),178)
        for name,digest in self.data['source_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest)

    def test_displayed_roof_carport_and_front_allowance_fit(self):
        envelopes=[]
        for home in self.data['homes']:
            self.assertEqual(home['status'],'placed')
            lot=Polygon([to_xy(*p,self.meta) for p in self.lots[home['lot']]['poly']])
            envelope=translate(rotate(box(-WIDTH/2,-FRONT,WIDTH/2,REAR),-math.degrees(home['angle']),origin=(0,0)),home['x'],home['z'])
            self.assertLess(envelope.difference(lot).area,1e-7,home['lot'])
            saved=Polygon(home['envelope'])
            self.assertLess(saved.symmetric_difference(envelope).area,1e-7)
            allowance=translate(rotate(box(-WIDTH/2,-FRONT-home['front_allowance_m'],WIDTH/2,REAR),-math.degrees(home['angle']),origin=(0,0)),home['x'],home['z'])
            self.assertLess(allowance.difference(lot).area,1e-7,home['lot'])
            envelopes.append(envelope)
        self.assertFalse(any(a.intersection(b).area>.01 for i,a in enumerate(envelopes) for b in envelopes[i+1:]))

    def test_review_flags_are_retained_and_rotated_frontages_are_reported(self):
        for home in self.data['homes']:
            self.assertEqual(home['geometry_review'],self.lots[home['lot']]['flags'])
        flagged=[h['lot'] for h in self.data['homes'] if h['frontage_review']]
        self.assertEqual(flagged,self.data['summary']['orientation_review'])
        for home in self.data['homes']:
            self.assertEqual(home['frontage_review'],abs(home['orientation_offset_deg'])>ORIENTATION_REVIEW_DEG)

    def test_no_home_front_points_into_a_neighbouring_lot(self):
        polygons={n:Polygon([to_xy(*p,self.meta) for p in l['poly']]) for n,l in self.lots.items()}
        wrong=[]
        for home in self.data['homes']:
            fx,fz=front_direction(home['angle'])
            start=(home['x']+fx*FRONT,home['z']+fz*FRONT)
            sight=LineString([start,(start[0]+fx*FRONT_ALLOWANCE*2,start[1]+fz*FRONT_ALLOWANCE*2)])
            if any(sight.intersects(shape) for n,shape in polygons.items() if n!=home['lot']):
                wrong.append(home['lot'])
        self.assertEqual(wrong,[])

    def test_only_the_wedge_lot_needs_an_orientation_review(self):
        self.assertEqual(self.data['summary']['orientation_review'],[53])

    def test_every_home_records_a_street_frontage(self):
        for home in self.data['homes']:
            self.assertGreaterEqual(home['frontage_m'],4,home['lot'])
            self.assertTrue(home['street'],home['lot'])

    def test_every_home_keeps_a_metre_from_its_side_lot_lines(self):
        tight=[h['lot'] for h in self.data['homes'] if h['side_clearance_m']<MIN_SIDE_CLEARANCE_M]
        self.assertEqual(tight,self.data['summary']['side_clearance_under_1m'])
        self.assertEqual(tight,[])

    def test_an_unplaced_home_is_not_counted_as_a_tight_home(self):
        self.assertEqual(lots_under_side_clearance([{'lot':1,'status':'unplaced'},{'lot':2,'status':'placed','side_clearance_m':.5}]),[2])

    def test_lots_that_could_stay_square_to_their_frontage_do(self):
        square={h['lot']:h['orientation_offset_deg'] for h in self.data['homes'] if h['lot'] in (181,183)}
        self.assertEqual(square,{181:0,183:0})


class FrontageTests(unittest.TestCase):
    def test_edge_facing_a_street_is_the_frontage(self):
        runs=street_frontages(lot_box(0,0),[street('Calle',(-50,30),(50,30))],[])
        self.assertEqual(len(runs),1)
        self.assertAlmostEqual(runs[0]['normal'][0],SOUTH[0],places=6)
        self.assertAlmostEqual(runs[0]['normal'][1],SOUTH[1],places=6)
        self.assertAlmostEqual(runs[0]['length_m'],13,delta=2)
        self.assertEqual(runs[0]['street'],'Calle')

    def test_frontage_stays_whole_when_another_trace_ends_close_beside_it(self):
        roads=[street('Stem',(-50,33),(50,33)),street('Hook',(30,24.5),(15,24.5))]
        runs=street_frontages(lot_box(0,0),roads,[])
        self.assertEqual(len(runs),1)
        self.assertAlmostEqual(runs[0]['length_m'],13,delta=2)

    def test_rear_edge_behind_a_neighbouring_lot_is_not_frontage(self):
        behind=lot_box(0,-24)
        runs=street_frontages(lot_box(0,0),[street('Far',(-50,-30),(50,-30))],[behind])
        self.assertEqual(runs,[])

    def test_street_too_far_from_the_lot_gives_no_frontage(self):
        self.assertEqual(street_frontages(lot_box(0,0),[street('Far',(-50,80),(50,80))],[]),[])

    def test_side_edge_along_a_row_is_not_frontage(self):
        neighbour=lot_box(13,0)
        runs=street_frontages(lot_box(0,0),[street('Calle',(-50,30),(50,30))],[neighbour])
        self.assertEqual([tuple(round(v) for v in run['normal']) for run in runs],[SOUTH])

    def test_corner_lot_fronts_its_short_side_like_the_rest_of_its_row(self):
        corner=lot_box(0,0,width=16)
        roads=[street('Row street',(-50,30),(50,30)),street('Side street',(22,-50),(22,50))]
        chosen=choose_frontage(corner,street_frontages(corner,roads,[]))
        self.assertEqual(chosen['street'],'Row street')

    def test_corner_lot_follows_the_direction_its_row_faces(self):
        east={'normal':EAST,'length_m':24,'street':'Side street'}
        south={'normal':SOUTH,'length_m':18,'street':'Row street'}
        self.assertEqual(follow_row([east,south],[SOUTH,NORTH])[0],south)

    def test_longest_frontage_wins_when_two_match_the_row(self):
        arc={'normal':SOUTH,'length_m':5,'street':'Row street'}
        straight={'normal':SOUTH,'length_m':23,'street':'Row street'}
        self.assertEqual(follow_row([arc,straight],[SOUTH])[0],straight)

    def test_order_is_kept_when_no_neighbour_gives_a_direction(self):
        east={'normal':EAST,'length_m':24,'street':'Side street'}
        south={'normal':SOUTH,'length_m':18,'street':'Row street'}
        self.assertEqual(follow_row([east,south],[])[0],east)

    def test_no_frontage_means_no_choice(self):
        self.assertIsNone(choose_frontage(lot_box(0,0),[]))


class FitTests(unittest.TestCase):
    def fitted(self,lot=None,normal=SOUTH,**options):
        return fit_home(lot or lot_box(0,0),{'normal':normal,'length_m':13,'street':'Calle'},**options)

    def test_front_of_the_home_faces_the_street(self):
        fx,fz=front_direction(self.fitted()['angle'])
        self.assertAlmostEqual(fx,SOUTH[0],places=6)
        self.assertAlmostEqual(fz,SOUTH[1],places=6)

    def test_home_sits_at_the_front_allowance_behind_the_frontage(self):
        home=self.fitted()
        self.assertAlmostEqual(24-(home['z']+FRONT),FRONT_ALLOWANCE,delta=.3)

    def test_home_is_centred_between_the_side_lot_lines(self):
        self.assertAlmostEqual(self.fitted()['x'],6.5,delta=.15)

    def test_home_moves_back_from_a_narrow_front_to_keep_off_the_side_lines(self):
        # A lot that is only just wide enough at its front and opens out behind.
        wedge=Polygon([(0,0),(16,0),(16,14),(12.5,24),(3.5,24),(0,14)])
        home=self.fitted(wedge)
        self.assertGreaterEqual(home['side_clearance_m'],TARGET_SIDE_CLEARANCE_M)

    def test_home_on_a_wedge_lot_lines_up_with_its_frontage(self):
        # Wide lot whose short street frontage sits at the east end of its south edge.
        wedge=box(0,0,60,30)
        home=fit_home(wedge,{'normal':SOUTH,'length_m':14,'street':'Calle','ends':((46,30),(60,30))})
        self.assertGreaterEqual(home['x'],46)
        self.assertLessEqual(home['x'],60)

    def test_home_turns_on_a_wedge_lot_so_its_front_still_meets_a_skewed_frontage(self):
        # The street edge is cut across the narrow tip of the lot, so no square-on home can reach it.
        tip=Polygon([(0,-14),(0,14),(40,4),(46,-4)])
        ends=((40,4),(46,-4))
        home=fit_home(tip,{'normal':(.8,.6),'length_m':8,'street':'Calle','ends':ends})
        fx,fz=front_direction(home['angle'])
        start=(home['x'],home['z'])
        sight=LineString([start,(start[0]+fx*60,start[1]+fz*60)])
        self.assertTrue(sight.intersects(LineString(ends)))
        self.assertNotEqual(home['orientation_offset_deg'],0)

    def test_side_clearance_is_reported(self):
        self.assertAlmostEqual(self.fitted()['side_clearance_m'],(13-WIDTH)/2,delta=.15)

    def test_lot_too_shallow_for_the_allowance_is_placed_without_it_and_reported(self):
        shallow=lot_box(0,0,depth=FRONT+REAR+1)
        home=self.fitted(shallow)
        self.assertEqual(home['status'],'placed')
        self.assertEqual(home['front_allowance_m'],0)

    def test_lot_too_small_for_the_home_is_left_unplaced(self):
        self.assertEqual(self.fitted(lot_box(0,0,width=6,depth=10))['status'],'unplaced')

    def test_square_on_fit_is_preferred_over_a_rotated_one(self):
        self.assertEqual(self.fitted()['orientation_offset_deg'],0)

    def test_home_turns_a_little_when_square_on_leaves_under_a_metre_to_the_side_lines(self):
        # The side lines lean 4 degrees, so a home set parallel to them has more room.
        lean=30*math.tan(math.radians(4))
        leaning=Polygon([(lean,0),(lean+10.5,0),(10.5,30),(0,30)])
        home=fit_home(leaning,{'normal':SOUTH,'length_m':10.5,'street':'Calle','ends':((0,30),(10.5,30))})
        self.assertTrue(0<abs(home['orientation_offset_deg'])<=5,home['orientation_offset_deg'])
        self.assertGreaterEqual(home['side_clearance_m'],MIN_SIDE_CLEARANCE_M)

    def test_home_stays_square_when_turning_cannot_clear_a_metre(self):
        narrow=lot_box(0,0,width=9.5,depth=30)
        home=fit_home(narrow,{'normal':SOUTH,'length_m':9.5,'street':'Calle','ends':((0,30),(9.5,30))})
        self.assertEqual(home['orientation_offset_deg'],0)
        self.assertLess(home['side_clearance_m'],MIN_SIDE_CLEARANCE_M)
