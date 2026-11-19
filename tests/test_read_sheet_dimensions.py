"""Printed dimensions are read from sheet 3 and compared with the recovered lot edges."""
import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import extract_sheet_lots as sheet
import read_sheet_dimensions as dimensions

METRES = 1.0
LOT = box(0, 0, 13, 24)


def label(value, x, y, along=(1, 0)):
    return {'value': value, 'center_pt': [x, y], 'baseline': list(along)}


def rounded_lot(radius=3.5, steps=12):
    cx, cy = 13-radius, 24-radius
    arc = [(cx+radius*math.cos(math.pi/2*i/steps), cy+radius*math.sin(math.pi/2*i/steps)) for i in range(steps+1)]
    return Polygon([(0, 0), (13, 0), *arc, (0, 24)])


class SegmentTests(unittest.TestCase):
    def test_plain_lot_has_four_straight_edges_between_corners(self):
        segments = dimensions.boundary_segments(LOT, METRES)
        self.assertEqual(Counter(s['kind'] for s in segments), {'corner': 4})
        self.assertEqual(sorted(round(s['length_m']) for s in segments), [13, 13, 24, 24])

    def test_corner_arc_is_measured_along_the_curve(self):
        segments = dimensions.boundary_segments(rounded_lot(), METRES)
        curves = [s for s in segments if s['kind'] == 'curve']
        self.assertEqual(len(curves), 1)
        self.assertAlmostEqual(curves[0]['length_m'], 5.5, delta=.6)

    def test_edges_running_into_an_arc_are_marked_as_tangent(self):
        kinds = Counter(s['kind'] for s in dimensions.boundary_segments(rounded_lot(), METRES))
        self.assertEqual(kinds['tangent'], 2)
        self.assertEqual(kinds['corner'], 2)


class ComparisonTests(unittest.TestCase):
    def review(self, labels, lots=None):
        return dimensions.compare_lots(lots or {1: LOT}, labels, METRES)

    def statuses(self, result):
        return Counter(row['status'] for row in result['edges'])

    def test_matching_printed_length_agrees(self):
        self.assertEqual(self.statuses(self.review([label(13.0, 6.5, 3)]))['agrees'], 1)

    def test_small_drawing_difference_is_within_tolerance(self):
        self.assertEqual(self.statuses(self.review([label(13.1, 6.5, 3)]))['agrees'], 1)

    def test_real_difference_is_reported_with_its_size(self):
        result = self.review([label(14.0, 6.5, 3)])
        row = next(r for r in result['edges'] if r['status'] == 'differs')
        self.assertEqual(row['printed_m'], 14.0)
        self.assertAlmostEqual(row['difference_m'], -1.0, places=6)

    def test_edge_without_a_label_is_not_called_a_difference(self):
        self.assertEqual(self.statuses(self.review([]))['no_label'], 4)

    def test_label_across_the_edge_direction_is_ignored(self):
        self.assertEqual(self.statuses(self.review([label(13.0, 6.5, 3, (0, 1))]))['agrees'], 0)

    def test_edge_printed_in_two_pieces_agrees_with_their_sum(self):
        result = self.review([label(8.0, 3, 3), label(5.0, 10, 3)])
        self.assertEqual(self.statuses(result)['agrees'], 1)

    def test_label_that_belongs_to_a_neighbouring_edge_is_not_a_difference(self):
        short = box(0, 0, 13, 24)
        neighbour = box(0, -24, 20, 0)
        result = self.review([label(20.0, 10, 0.5)], {1: short, 2: neighbour})
        self.assertEqual(self.statuses(result)['differs'], 0)
        self.assertGreaterEqual(self.statuses(result)['label_elsewhere'], 1)

    def test_edges_beside_a_neighbours_label_are_listed_for_review(self):
        result = self.review([label(20.0, 10, 0.5)], {1: box(0, 0, 13, 24), 2: box(0, -24, 20, 0)})
        listed = dimensions.summarize(result)['beside_a_neighbours_label']
        self.assertEqual([(row['lot'], row['printed_m']) for row in listed], [(1, 20.0)])

    def test_curve_is_compared_with_the_arc_length_printed_beside_it(self):
        result = self.review([label(5.5, 10.5, 21)], {1: rounded_lot()})
        curve = next(r for r in result['edges'] if r['kind'] == 'curve')
        self.assertEqual(curve['status'], 'agrees')


class SheetLabelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pymupdf
        with pymupdf.open(ROOT / sheet.PLAN_PDF) as document:
            page = document[sheet.LOTIFICATION_PAGE-1]
            page.remove_rotation()
            cls.drawings = page.get_drawings()
        cls.labels = dimensions.read_dimension_labels(cls.drawings)

    def test_templates_are_tied_to_this_drawing(self):
        config = json.loads((ROOT / dimensions.TEMPLATES_FILE).read_text())
        self.assertEqual(config['source_pdf'], sheet.PLAN_PDF)
        self.assertEqual({entry['digit'] for entry in config['templates']}, set('0123456789'))

    def test_the_plans_common_dimensions_are_read(self):
        counts = Counter(label['value'] for label in self.labels)
        self.assertEqual(counts[13.0], 214)
        self.assertEqual(counts[24.0], 114)
        self.assertEqual(counts[9.5], 26)
        self.assertEqual(counts[20.5], 22)

    def test_every_label_was_read_with_confidence(self):
        self.assertEqual(len(self.labels), 640)
        self.assertTrue(all(label['confidence'] >= dimensions.MIN_CONFIDENCE for label in self.labels))

    def test_specific_printed_values_are_found_where_the_drawing_shows_them(self):
        values = {label['value'] for label in self.labels}
        self.assertLessEqual({15.56, 22.64, 17.04, 21.1, 24.08, 26.34, 28.25}, values)


if __name__ == '__main__':
    unittest.main()
