"""The viewer only shows earthwork figures that match the current home placements."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from validate_earthwork import HOMES_FILE, validate_earthwork  # noqa: E402

LOTS = [1, 2]
PHASES = {1: 1, 2: 2}
HOMES_SHA = 'a'*64


def ready(**changes):
    return {'status': 'screening_estimate', 'method': 'Median ground under each home.',
            'dem': {'source': 'USGS 3DEP', 'resolution_m': 1.0, 'retrieved': '2026-11-20'},
            'assumptions': ['Pads are flat.'], 'exclusions': ['Streets are excluded.'],
            'source_sha256': {HOMES_FILE: HOMES_SHA},
            'totals_m3': {'phase_1': {'cut': 1.0, 'fill': 2.0}, 'phase_2': {'cut': 3.0, 'fill': 4.0},
                          'site': {'cut': 4.0, 'fill': 6.0}},
            'lots': [{'lot': 1, 'pad_elevation_m': 90.0, 'existing_ground_m': 89.0, 'cut_m3': 1.0, 'fill_m3': 2.0},
                     {'lot': 2, 'pad_elevation_m': 91.0, 'existing_ground_m': 92.0, 'cut_m3': 3.0, 'fill_m3': 4.0}],
            **changes}


def problems(data):
    return validate_earthwork(data, PHASES, HOMES_SHA)


class ContractTests(unittest.TestCase):
    def test_complete_estimate_is_accepted(self):
        self.assertEqual(problems(ready()), [])

    def test_pending_file_is_accepted_without_figures(self):
        self.assertEqual(problems({'status': 'pending', 'lots': [], 'totals_m3': None}), [])

    def test_pending_file_cannot_carry_figures(self):
        self.assertTrue(problems({'status': 'pending', 'lots': ready()['lots'], 'totals_m3': None}))

    def test_unknown_status_is_rejected(self):
        self.assertTrue(problems(ready(status='final')))

    def test_estimate_for_older_home_placements_is_rejected(self):
        found = problems(ready(source_sha256={HOMES_FILE: 'b'*64}))
        self.assertTrue(any('placements' in problem for problem in found), found)

    def test_missing_lot_is_rejected(self):
        found = problems(ready(lots=ready()['lots'][:1]))
        self.assertTrue(any('lot 2' in problem for problem in found), found)

    def test_negative_volume_is_rejected(self):
        lots = [{**ready()['lots'][0], 'cut_m3': -1.0}, ready()['lots'][1]]
        self.assertTrue(problems(ready(lots=lots)))

    def test_existing_ground_is_required_for_each_lot(self):
        lots = [{key: value for key, value in ready()['lots'][0].items() if key != 'existing_ground_m'},
                ready()['lots'][1]]
        self.assertTrue(problems(ready(lots=lots)))

    def test_totals_must_match_the_lots(self):
        totals = {**ready()['totals_m3'], 'site': {'cut': 99.0, 'fill': 6.0}}
        found = problems(ready(totals_m3=totals))
        self.assertTrue(any('site' in problem for problem in found), found)

    def test_terrain_resolution_and_limits_must_be_reported(self):
        self.assertTrue(problems(ready(dem={'source': 'USGS 3DEP'})))
        self.assertTrue(problems(ready(assumptions=[])))
        self.assertTrue(problems(ready(exclusions=[])))

    def test_limits_must_be_lists_of_sentences(self):
        self.assertTrue(problems(ready(assumptions='Pads are flat.')))
        self.assertTrue(problems(ready(exclusions=[''])))
        self.assertTrue(problems(ready(method=['Median ground.'])))
        self.assertTrue(problems(ready(dem={'source': 7, 'resolution_m': 1.0})))

    def test_a_lot_listed_twice_is_rejected(self):
        found = problems(ready(lots=[*ready()['lots'], ready()['lots'][0]]))
        self.assertTrue(any('more than once' in problem for problem in found), found)

    def test_malformed_sections_are_reported_instead_of_crashing(self):
        for changes in ({'source_sha256': None}, {'source_sha256': []}, {'dem': None}, {'dem': []}, {'lots': None},
                        {'lots': ['bad']}, {'lots': [{'lot': [1]}]}, {'totals_m3': []}):
            self.assertTrue(problems(ready(**changes)), changes)

    def test_a_file_that_is_not_an_object_is_rejected(self):
        self.assertTrue(problems([]))


class SavedEarthworkTests(unittest.TestCase):
    def test_saved_file_meets_the_contract(self):
        data = json.loads((ROOT/'src/data/aligned_earthwork.json').read_text())
        lots = json.loads((ROOT/'src/data/registered_candidates.json').read_text())['lots']
        digest = hashlib.sha256((ROOT/HOMES_FILE).read_bytes()).hexdigest()
        self.assertEqual(validate_earthwork(data, {lot['lot']: lot['phase'] for lot in lots}, digest), [])


if __name__ == '__main__':
    unittest.main()
