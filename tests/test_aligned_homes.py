"""Check that the conceptual home overlay agrees with its visible lot geometry."""
import hashlib
import json
import math
import sys
import unittest
from pathlib import Path
from shapely.geometry import Polygon, box
from shapely.affinity import rotate, translate

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from place_aligned_homes import to_xy, FRONT, REAR, WIDTH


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
        flagged=[h['lot'] for h in self.data['homes'] if abs(h['orientation_offset_deg'])>25]
        self.assertTrue(flagged)
        self.assertEqual(flagged,self.data['summary']['orientation_review'])
