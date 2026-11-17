"""Guard against confident-looking but wrong lot identities and unsafe face assignments."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

from shapely.affinity import translate
from shapely.geometry import MultiLineString, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import identify_sheet_lots as identify
import extract_sheet_lots as sheet


def label(lot, x, y, seqno=1):
    return {'lot': lot, 'center_pt': [x, y], 'circle_seqno': seqno, 'bounds_pt': [x-8, y-8, x+8, y+8], 'digits': []}


def rectangle(x=0, width_m=13, depth_m=24):
    width, depth = width_m / sheet.METRES_PER_POINT, depth_m / sheet.METRES_PER_POINT
    return Polygon([(x, 0), (x+width, 0), (x+width, depth), (x, depth)])


class GlyphTests(unittest.TestCase):
    def test_normalizing_keeps_shape_independent_of_translation_and_uniform_scale(self):
        first = {'items': [('l', (0, 0), (1, 4)), ('l', (1, 4), (2, 0))]}
        second = {'items': [('l', (20, 30), (23, 42)), ('l', (23, 42), (26, 30))]}
        self.assertLess(identify.glyph_outline(first).hausdorff_distance(identify.glyph_outline(second)), 1e-9)

    def test_a_tie_between_templates_is_rejected(self):
        shape = MultiLineString([[(0, 0), (0, 1)]])
        result = identify.classify_glyph(shape, {'1': shape, '7': shape})
        self.assertFalse(result['accepted'])
        self.assertIsNone(result['digit'])

    def test_a_distant_glyph_is_not_forced_to_the_nearest_digit(self):
        shape = MultiLineString([[(0, 0), (0, 1)]])
        result = identify.classify_glyph(translate(shape, 10), {'1': shape, '7': translate(shape, 1)})
        self.assertFalse(result['accepted'])
        self.assertIsNone(result['digit'])


class AssociationTests(unittest.TestCase):
    def test_uses_the_containing_label_instead_of_the_best_area_match_elsewhere(self):
        small, large = rectangle(), rectangle(x=100, width_m=20)
        rows, _ = identify.associate_labels([small, large], [label(1, 120, 20)], {1: 312})
        self.assertEqual(rows[0]['candidate_id'], identify.candidate_id(large))
        self.assertEqual(rows[0]['status'], 'area_review')

    def test_does_not_assign_a_nearby_face_when_the_label_is_outside(self):
        rows, _ = identify.associate_labels([rectangle()], [label(1, -1, 20)], {1: 312})
        self.assertEqual(rows[0]['status'], 'no_closed_shape')
        self.assertIsNone(rows[0]['candidate_id'])

    def test_two_labels_in_one_face_are_both_rejected(self):
        rows, faces = identify.associate_labels([rectangle()], [label(1, 10, 20), label(2, 20, 20, 2)], {1: 312, 2: 312})
        self.assertTrue(all(r['status'] == 'multiple_labels_in_shape' for r in rows))
        self.assertTrue(all(r['candidate_id'] is None for r in rows))
        self.assertEqual(faces[0]['label_lots'], [1, 2])

    def test_an_unreadable_neighbor_blocks_a_one_to_one_assignment(self):
        rows, _ = identify.associate_labels([rectangle()], [label(1, 10, 20), label(None, 20, 20, 2)], {1: 312})
        self.assertEqual([r['status'] for r in rows], ['multiple_labels_in_shape', 'unreadable_label'])

    def test_a_label_on_a_shared_edge_is_ambiguous(self):
        one = rectangle()
        two = translate(one, one.bounds[2])
        rows, _ = identify.associate_labels([one, two], [label(1, one.bounds[2], 20)], {1: 312})
        self.assertEqual(rows[0]['status'], 'ambiguous_shape')

    def test_duplicate_numbers_are_not_attached_to_two_lots(self):
        rows, _ = identify.associate_labels([rectangle(), rectangle(x=100)], [label(1, 10, 20), label(1, 110, 20, 2)], {1: 312})
        self.assertTrue(all(r['status'] == 'duplicate_label' for r in rows))

    def test_an_out_of_deal_lot_is_not_counted_as_a_project_lot(self):
        rows, _ = identify.associate_labels([rectangle()], [label(160, 10, 20)], {1: 312})
        self.assertEqual(rows[0]['status'], 'outside_deal')
        self.assertFalse(rows[0]['deal_lot'])
        self.assertIsNone(rows[0]['area_difference_pct'])

    def test_unlabelled_faces_remain_visible_in_the_report(self):
        _, faces = identify.associate_labels([rectangle()], [], {1: 312})
        self.assertEqual(faces[0]['label_lots'], [])

    def test_candidate_signature_ignores_roundoff_but_detects_geometry_changes(self):
        one = Polygon([(10,10),(30,10),(30,40),(10,40)])
        before = one.wkb
        self.assertEqual(identify.candidate_id(one),identify.candidate_id(translate(one,1e-12,1e-12)))
        self.assertNotEqual(identify.candidate_id(one),identify.candidate_id(translate(one,1e-4,0)))
        self.assertEqual(one.wkb,before,'Hash rounding must not change the original polygon')

    def test_candidate_ids_survive_reversed_polygon_direction(self):
        one = rectangle()
        self.assertEqual(identify.candidate_id(one), identify.candidate_id(Polygon(list(one.exterior.coords)[::-1])))

    def test_area_threshold_uses_unrounded_measurements(self):
        rows, _ = identify.associate_labels([rectangle()], [label(1, 10, 20)], {1: 312 / 1.01004})
        self.assertEqual(rows[0]['area_difference_pct'], 1.0)
        self.assertEqual(rows[0]['status'], 'area_review')

    def test_generated_svg_says_sheet_coordinates_and_escapes_image_reference(self):
        rows, faces = identify.associate_labels([rectangle()], [label(1, 10, 20)], {1: 312})
        result = {'source': {'page_bounds_pt': [0, 0, 2592, 1728]}, 'labels': rows, 'candidate_shapes': faces}
        svg = identify.review_svg(result, 'source".png')
        self.assertIn('local sheet coordinates', svg)
        self.assertIn('source&quot;.png', svg)
        self.assertIn('Not ground-registered', svg)


@unittest.skipUnless(importlib.util.find_spec('pymupdf'), 'PyMuPDF needed for source validation')
class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = identify.identify(ROOT)

    def test_all_215_printed_lot_numbers_are_read_once(self):
        self.assertEqual([r['lot'] for r in self.result['labels']], list(range(1, 216)))
        self.assertTrue(all(d['accepted'] for r in self.result['labels'] for d in r['digits']))

    def test_known_identified_candidate_baseline(self):
        summary = self.result['summary']
        self.assertEqual(summary['candidate_shapes'], 188)
        self.assertEqual(summary['deal_lots_with_one_candidate'], 139)
        self.assertEqual(summary['deal_lots_area_agrees'], 136)
        self.assertEqual(summary['deal_lots_area_review'], 3)
        self.assertEqual(summary['deal_lots_without_candidate'], 39)
        self.assertEqual(summary['unlabelled_shapes'], 14)
        self.assertEqual(summary['multiple_label_shapes'], 2)
        review = [r['lot'] for r in self.result['labels'] if r['status'] == 'area_review']
        self.assertEqual(review, [182, 183, 197])

    def test_conflicting_and_unclosed_faces_are_not_promoted(self):
        by_lot = {r['lot']: r for r in self.result['labels']}
        for lot in (156, 157, 166, 167):
            self.assertEqual(by_lot[lot]['status'], 'multiple_labels_in_shape')
            self.assertIsNone(by_lot[lot]['candidate_id'])
        for lot in (33, 47, 187, 200):
            self.assertEqual(by_lot[lot]['status'], 'no_closed_shape')

    def test_sample_digit_coordinates_match_visually_checked_labels(self):
        by_lot = {r['lot']: r for r in self.result['labels']}
        # Independent visual samples: lots 5 and 9 are reversed in PDF path order; 215 is at the southeast corner.
        self.assertEqual(by_lot[5]['circle_seqno'], 2874)
        self.assertEqual(by_lot[9]['circle_seqno'], 2866)
        self.assertEqual(by_lot[215]['circle_seqno'], 3437)
        self.assertAlmostEqual(by_lot[215]['center_pt'][0], 1540.8, places=2)

    def test_changed_pdf_requires_new_template_review(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / identify.TEMPLATES_FILE).parent.mkdir(parents=True)
            (root / identify.TEMPLATES_FILE).write_bytes((ROOT / identify.TEMPLATES_FILE).read_bytes())
            (root / sheet.PLAN_PDF).parent.mkdir(parents=True)
            (root / sheet.PLAN_PDF).write_bytes(b'a different drawing revision')
            with self.assertRaisesRegex(ValueError, 'Source PDF differs'):
                identify.identify(root)


if __name__ == '__main__':
    unittest.main()
