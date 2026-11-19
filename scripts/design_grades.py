"""The finished surface of a lot, taken from the elevations printed on grading sheet 4."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from shapely.geometry import MultiPoint, Point, Polygon

GRADES_FILE = 'scripts/data/sheet4-grades.json'
LABEL_REACH_M = 1.0  # stacked labels straddle a rear line, so the far one belongs to the next lot
STACK_REACH_M = 4.2  # two labels this close describe one lot corner


@dataclass(frozen=True)
class DesignSurface:
    """A plane through a lot's printed elevations, held within the range the sheet prints for that lot."""
    center_east: float
    center_north: float
    slope_east: float
    slope_north: float
    height: float
    low: float
    high: float

    def height_at(self, east: np.ndarray, north: np.ndarray) -> np.ndarray:
        plane = self.height+self.slope_east*(east-self.center_east)+self.slope_north*(north-self.center_north)
        return np.clip(plane, self.low, self.high)


def label_point(label: dict) -> Point:
    return Point(label['easting'], label['northing'])


def labels_around(lot: Polygon, labels: list[dict]) -> list[dict]:
    """The printed elevations on or just beside a lot."""
    return [label for label in labels if lot.distance(label_point(label)) <= LABEL_REACH_M]


def lot_level_labels(labels: list[dict]) -> list[dict]:
    """Drop the street-edge value where a front corner prints a stacked pair.

    In every pair inside a lot on sheet 4, the value farther from the street is 0.40 to 0.50 m higher.
    The higher value is the lot grade and the lower value is the street edge.
    """
    return [label for label in labels
            if not any(other['value'] > label['value']
                       and label_point(other).distance(label_point(label)) <= STACK_REACH_M for other in labels)]


def fit_surface(labels: list[dict]) -> DesignSurface:
    """The best-fit plane through the labels. Fewer than three labels leave the unknown slope level."""
    if not labels:
        raise ValueError('A design surface needs at least one printed elevation.')
    east = np.array([label['easting'] for label in labels], dtype=float)
    north = np.array([label['northing'] for label in labels], dtype=float)
    values = np.array([label['value'] for label in labels], dtype=float)
    center_east, center_north = float(east.mean()), float(north.mean())
    terms = np.column_stack([east-center_east, north-center_north, np.ones(len(labels))])
    slope_east, slope_north, height = np.linalg.lstsq(terms, values, rcond=None)[0]
    return DesignSurface(center_east, center_north, float(slope_east), float(slope_north), float(height),
                         float(values.min()), float(values.max()))


def surrounds_point(labels: list[dict], point: Point) -> bool:
    """Whether the printed elevations lie on all sides of a point."""
    return bool(MultiPoint([(label['easting'], label['northing']) for label in labels]).convex_hull.contains(point))
