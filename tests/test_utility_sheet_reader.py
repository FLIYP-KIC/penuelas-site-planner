"""Guard the reading code shared by the utility sheets, on small drawn examples."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import utility_sheet_reader as reader


class P:
    def __init__(self, x, y):
        self.x, self.y = x, y


def box(cx, cy, width, height, angle_deg=0.0, seqno=0):
    """A character-sized rectangle outline, turned by angle_deg about the origin, as a glyph piece."""
    angle = math.radians(angle_deg)
    turn = lambda x, y: (x*math.cos(angle)-y*math.sin(angle), x*math.sin(angle)+y*math.cos(angle))
    corners = [turn(cx+dx, cy+dy) for dx, dy in ((-width/2, -height/2), (width/2, -height/2), (width/2, height/2), (-width/2, height/2))]
    segments = list(zip(corners, corners[1:]+corners[:1]))
    points = np.array([p for s in segments for p in s])
    return {'seqno': seqno, 'segments': segments, 'points': points, 'center': points.mean(0), 'size': max(width, height)}


def text_row(y, count, angle_deg=0.0, start=0):
    return [box(4.6*i, y, 3.6, 5.28, angle_deg, start+i) for i in range(count)]


class OutlineTests(unittest.TestCase):
    def test_curves_are_split_into_pieces_that_join(self):
        items = [('c', P(0, 0), P(0, 1), P(1, 2), P(2, 2)), ('l', P(2, 2), P(0, 0))]
        segments = reader.outline_segments(items)
        self.assertEqual(len(segments), reader.CURVE_STEPS+1)
        self.assertEqual(segments[0][0], (0, 0))
        self.assertEqual(segments[reader.CURVE_STEPS-1][1], (2, 2))
        for (_, end), (start, _) in zip(segments, segments[1:]):
            self.assertAlmostEqual(math.dist(end, start), 0)


class BoldLetteringTests(unittest.TestCase):
    def test_profile_direction_settles_a_rough_estimate(self):
        pieces = text_row(0, 8, angle_deg=7)
        direction = reader.profile_direction(pieces, np.array([1.0, 0.0]))
        self.assertAlmostEqual(math.degrees(math.atan2(direction[1], direction[0])), 7, delta=0.3)

    def test_rows_split_where_their_extents_part(self):
        style = reader.TextStyle(filled=True, text_height_pt=5.28, row_gap_pt=0.5)
        # lines 7.4 pt apart leave a 2 pt gap; a full stop on the baseline stays with its line
        first = text_row(0, 6)+[box(4.6*6, 2.3, 0.7, 0.7, seqno=99)]
        rows = reader._split_rows_by_extent(first+text_row(7.4, 6, start=20), np.array([0.0, 1.0]), style)
        self.assertEqual([len(row) for row in rows], [7, 6])

    def test_a_two_character_fragment_cannot_veto_a_join(self):
        style = reader.TextStyle(filled=True, refine_direction=True, text_height_pt=5.28, row_gap_pt=0.5,
                                 group_gap_pt=5.2, steady_chars=3)
        # 'T=' set apart from its number by a wide space, as on sheet 12. The '=' sits low, so two characters
        # alone suggest a line tilted by about 17 degrees.
        found = [box(0, 0, 3.6, 5.28, seqno=0), box(4.6, 1.4, 3.6, 2.5, seqno=1)]
        found += [box(4.6*i+5, 0, 3.6, 5.28, seqno=10+i) for i in range(2, 7)]
        lines = reader.text_lines(found, style)
        self.assertEqual(len(lines), 1)
        self.assertEqual(len(lines[0]['chars']), 7)
        self.assertAlmostEqual(lines[0]['rotation'], 0, delta=1)
        self.assertEqual(len(reader.text_lines(found, reader.TextStyle(**{**style.__dict__, 'steady_chars': 2}))), 2)


class PairingTests(unittest.TestCase):
    def test_alongside_ignores_a_run_the_label_lies_beyond(self):
        structures = [(0, 0), (20, 0), (60, 0)]
        runs = [{'from': 0, 'to': 1}, {'from': 1, 'to': 2}]
        label = {'text': 'x', 'center': np.array([12.0, 4.0]), 'rotation': 0.0}
        read = lambda text: (lambda run: run.update(seen=True))
        self.assertEqual(dict(reader.pair_run_labels([label], structures, runs, read, alongside=True)), {0: {'seen': True}})
        # beside the end of the second run, a label 8 pt beyond the first run's end is ambiguous without alongside
        label = {'text': 'x', 'center': np.array([25.0, 6.0]), 'rotation': 0.0}
        self.assertEqual(dict(reader.pair_run_labels([label], structures, runs, read)), {})
        self.assertEqual(dict(reader.pair_run_labels([label], structures, runs, read, alongside=True)), {1: {'seen': True}})

    def test_label_blocks_gather_the_lines_above_and_below(self):
        line = lambda text, y: {'text': text, 'center': np.array([0.0, y]), 'rotation': 0.0}
        lines = [line('NAME7', -7), line('T=96.90', 0), line('I=95.60', 7), line('I=90.00', 30)]
        parse = lambda text: reader.parse(text, {'name': r'^NAME(\d)$', 'top': r'^T=(\S+)$', 'invert': r'^I=(\S+)$'})
        neighbours = (('name', -10, -4, lambda block, values: block.update(name=values[0])),
                      ('invert', 4, 10, lambda block, values: block.update(invert=float(values[0]))))
        [block] = reader.label_blocks(lines, parse, neighbours)
        self.assertEqual((block['top'], block['name'], block['invert'], len(block['lines'])), (96.9, '7', 95.6, 3))


if __name__ == '__main__':
    unittest.main()
