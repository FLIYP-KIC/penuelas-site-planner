"""Profiles preserve the saved approach and do not invent elevations across evidence gaps."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from calculate_earthwork import Terrain, survey_polygon
from design_grades import fit_surface, labels_around, lot_level_labels
from lot_profiles import terrain_at
from place_aligned_homes import FRONT, front_direction


class TerrainSamplingTests(unittest.TestCase):
    def test_bilinear_cell_centre_convention(self):
        grid=Terrain(np.array([[10.,12.],[14.,16.]]),west=0,north=2,cell_m=1)
        self.assertEqual(terrain_at(grid,.5,1.5),10.)
        self.assertEqual(terrain_at(grid,1,1),13.)
        self.assertEqual(terrain_at(grid,.75,1.25),11.5)

    def test_no_extrapolation_or_missing_data_substitution(self):
        grid=Terrain(np.ones((2,2)),west=0,north=2,cell_m=1)
        for east,north in [(0,1),(1,0),(5,5)]:
            with self.assertRaises(ValueError):terrain_at(grid,east,north)
        grid.heights[0,0]=0
        with self.assertRaises(ValueError):terrain_at(grid,1,1)


class PilotRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((ROOT/'src/data/lot_profiles.json').read_text())

    def test_current_sources_and_only_reviewed_lots(self):
        self.assertEqual([p['lot'] for p in self.data['lots']],[53,54])
        for name,digest in self.data['source_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertEqual(self.data['crs'],'EPSG:32161')
        self.assertIn('needs confirmation',self.data['drawing']['assumptions'][-1])

    def test_section_starts_at_saved_carport_front_and_crosses_own_boundary(self):
        homes={h['lot']:h for h in json.loads((ROOT/'src/data/aligned_homes.json').read_text())['homes']}
        lots={p['lot']:p for p in json.loads((ROOT/'src/data/registered_candidates.json').read_text())['lots']}
        for profile in self.data['lots']:
            home=homes[profile['lot']];dx,dz=front_direction(home['angle'])
            self.assertAlmostEqual(profile['path_local'][0][0],home['x']+dx*FRONT,places=9)
            self.assertAlmostEqual(profile['path_local'][0][1],home['z']+dz*FRONT,places=9)
            lot=survey_polygon(lots[profile['lot']]['poly'])
            self.assertLess(lot.boundary.distance(Point(profile['path_survey'][1])),1e-6)
            self.assertFalse(lot.covers(Point(profile['path_survey'][2])))
            self.assertAlmostEqual(LineString(profile['path_survey']).length,profile['length_m'],places=4)
            self.assertAlmostEqual(profile['boundary_distance_m'],home['access']['on_lot_m'],delta=.01)

    def test_sampling_stops_design_at_boundary_and_keeps_ground_to_street(self):
        lots={p['lot']:p for p in json.loads((ROOT/'src/data/registered_candidates.json').read_text())['lots']}
        labels=json.loads((ROOT/'scripts/data/sheet4-grades.json').read_text())['labels']
        for p in self.data['lots']:
            samples=p['samples'];self.assertEqual(samples[0]['distance_m'],0)
            self.assertEqual(samples[-1]['distance_m'],p['length_m'])
            self.assertTrue(any(s['distance_m']==p['boundary_distance_m'] for s in samples))
            surface=fit_surface(lot_level_labels(labels_around(survey_polygon(lots[p['lot']]['poly']),labels)))
            line=LineString(p['path_survey'])
            for i,s in enumerate(samples):
                self.assertTrue(np.isfinite(s['ground_m']))
                if i:self.assertGreater(s['distance_m'],samples[i-1]['distance_m']);self.assertLessEqual(s['distance_m']-samples[i-1]['distance_m'],.5001)
                if s['distance_m']>p['boundary_distance_m']:
                    self.assertIsNone(s['design_lot_m'])
                else:
                    pt=line.interpolate(s['distance_m'])
                    self.assertAlmostEqual(s['design_lot_m'],float(surface.height_at(np.array([pt.x]),np.array([pt.y]))[0]),delta=.001)

    def test_whole_lot_earthwork_matches_and_missing_curb_blocks_slope(self):
        lots={p['lot']:p for p in json.loads((ROOT/'src/data/aligned_earthwork.json').read_text())['lots']}
        for p in self.data['lots']:
            self.assertEqual(p['earthwork'],lots[p['lot']])
            self.assertIsNone(p['street_match']['curb_elevation_m'])
            self.assertIsNone(p['street_match']['driveway_slope_pct'])
            self.assertEqual(p['street_match']['nearest_station_m'],0)
            self.assertGreater(p['street_match']['offset_to_axis_m'],4)
            self.assertIn('datum',p['street_match']['question'])

    def test_street_profile_transcription(self):
        self.assertEqual([(p['station_m'],p['design_axis_m']) for p in self.data['street_controls']],[(0,101.39),(9,101.18),(38.13,100.53)])
