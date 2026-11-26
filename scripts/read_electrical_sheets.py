"""Read electrical distribution from ES101/ES102 of the supplied design PDF.

Coordinates follow each sheet's own similarity fit to sheet 3, then its survey
registration. Drawing indices below are zero-based PyMuPDF get_drawings() indices.
They are reviewed against the legend on ES103 and bound to the source PDF hash.
"""
import argparse
import json
import math

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring
from shapely.strtree import STRtree

from utility_sheet_reader import (ROOT, CANDIDATES, geographic, load_drawings,
                                 outline_segments, save_or_check, sheet_to_ground, source_fields)

RECORD = 'scripts/data/electrical-network.json'
PDF_SHA256 = 'fff4a9927e030425abb3e33b4fd3d97b63897de4a96f07fa4b3c7833b3dcb67c'
# ES101 overhead strokes between the labelled project poles. A stroke can pass
# an intermediate pole. Existing roadside facilities and the 38 kV corridor are excluded.
PRIMARY = {
    2032:'P17–P18', 2033:'P18–P19', 2034:'P19–P20', 2035:'P20–P22 via P21',
    2036:'P22–P23', 2037:'P23–P24', 2152:'P33–P32', 2153:'P32–P31',
    2207:'P36–P35', 2288:'P35–P33 via P34', 2333:'P30–P29', 2346:'P31–P29',
    2372:'P29–P37', 2379:'P28–P29', 2413:'P26–P25', 2414:'P26–P28',
    2415:'P38–P26', 2445:'P42–P41', 2446:'P41–P38', 2476:'P43–P42',
    2482:'P38–P39', 2559:'P26–P27', 2562:'P25–P22', 3261:'P3–P4',
    3262:'P4–P5', 3263:'P17–P5', 3389:'P5–P6', 3399:'P6–P7',
    3424:'P7–P8', 3464:'P8–P9', 3486:'P9–P10', 3540:'P10–P11',
    3553:'P11–P12', 3591:'P12–P13', 3618:'P13–P14', 3624:'P16–P14',
    3741:'P15–P14', 3975:'P40–P39',
}
# Visually checked consecutive plain dashes on ES102. Each dash stays a separate
# stroke. A gap between stretches is not evidence of a continuous feeder.
FEEDER_STRETCHES = (
    (2729,2741),(2747,2753),(2755,2763),(2774,2779),(2781,2788),
    (2790,2795),(2812,2818),(2843,2849),(2852,2857),(2871,2875),
    (2878,2887),(2902,2915),(2934,2936),(2945,2949),(2981,2983),
    (3014,3024),(3030,3038),(3040,3046),(3049,3053),(3056,3059),
    (3064,3070),(5868,5870),(6169,6180),(6761,6767),(7108,7118),
    (7386,7388),(7500,7508),(7511,7514),(7515,7517),(7520,7522),
    (7523,7530),(7533,7538),(7632,7634),(7645,7661),(7662,7669),
    (7671,7681),(7682,7686),(7689,7694),(9739,9749),
)


def pen(path, width):
    return path['type'] == 's' and abs(path['width'] - width) < .005


def path_parts(path):
    """Keep pen lifts, and sample curves with the shared utility-sheet reader."""
    parts = []
    for start, end in outline_segments(path['items']):
        if not parts or math.dist(parts[-1][-1], start) > .001:
            parts.append([start])
        parts[-1].append(end)
    return parts


def locate(parts, ground):
    return [[list(geographic(*ground(p))) for p in part] for part in parts]


def service_arrow(paths, index):
    """ES102 arrowhead, its four outline strokes, then its .72 pt service shaft."""
    arrow = paths[index]
    if arrow['type'] != 'f' or len(arrow['items']) != 12 or index + 5 >= len(paths):
        return None
    if not all(item[0] == 'l' for item in arrow['items']):
        return None
    if not all(pen(p,.24) and len(p['items']) == 3 for p in paths[index+1:index+5]):
        return None
    shaft = paths[index+5]
    if not pen(shaft,.72) or [i[0] for i in shaft['items']] != ['l']:
        return None
    tip, heel = shaft['items'][0][1:3]
    box = arrow['rect'] + (-.5,-.5,.5,.5)
    if box.contains(heel):
        tip, heel = heel, tip
    if box.contains(tip) and not box.contains(heel) and 13 < tip.distance_to(heel) < 80:
        return tuple(tip), tuple(heel)
    return None


def secondary_geometry(paths):
    edges, markers = {}, {}
    for i, p in enumerate(paths):
        if not pen(p,.72):
            continue
        kind = ''.join(s[0] for s in p['items'])
        rect = p['rect']
        if kind in ('l', 'c', 'cc') and max(rect.width, rect.height) > 1.4:
            parts = path_parts(p)
            if len(parts) == 1:
                edges[i] = parts[0]
        elif kind == 'cccc' and all(8.1 < n < 8.7 for n in (rect.width,rect.height)):
            markers[i] = LineString(path_parts(p)[0])
        elif kind in ('qu','re','llll','lll') and all(7 < n < 13 for n in (rect.width,rect.height)):
            parts = path_parts(p)
            if len(parts) == 1 and (p['closePath'] or math.dist(parts[0][0],parts[0][-1]) < .5):
                polygon = Polygon(parts[0])
                if 64 < polygon.area < 87:
                    markers[i] = polygon.exterior
    return edges, markers


class ServiceTracer:
    """Follow solid ink from an arrow toward the edge of an ES103 pedestal symbol."""
    def __init__(self, paths):
        self.edges, markers = secondary_geometry(paths)
        self.edge_ids = list(self.edges)
        self.lines = STRtree([LineString(points) for points in self.edges.values()])
        self.marker_ids = list(markers)
        self.markers = STRtree(list(markers.values()))
        self.ends = [(idx, end) for idx in self.edges for end in (0,-1)]
        self.endpoints = STRtree([Point(self.edges[idx][end]) for idx,end in self.ends])

    def pedestal(self, xy):
        hits = self.markers.query(Point(xy), predicate='dwithin', distance=.55)
        return self.marker_ids[hits[0]] if len(hits) == 1 else None

    def frontage(self, seen, xy, previous):
        # At a tee the drawn frontage may cross the elbow without a PDF vertex.
        # Accept only its forward tangent terminating at a printed pedestal.
        matches = []
        for j in self.lines.query(Point(xy), predicate='dwithin', distance=.5):
            idx = self.edge_ids[j]
            if idx in seen:
                continue
            line = self.lines.geometries[j]
            position = line.project(Point(xy))
            if min(position, line.length - position) < .5:
                continue
            for finish in (0, line.length):
                tail = list(substring(line, position, finish).coords)
                if self.pedestal(tail[-1]) is None:
                    continue
                # Test the local direction and retain every bend of the drawn frontage.
                a, b = tail[:2]
                dot = sum((xy[k] - previous[k]) * (b[k] - a[k]) for k in (0, 1))
                if dot > .85 * math.dist(previous, xy) * math.dist(a, b):
                    matches.append((idx, tail))
        return matches[0] if len(matches) == 1 else None

    def trace(self, arrow, tip, heel):
        used = [arrow+5]
        coords = [tip,heel]
        # Retain the shaft and its printed elbow if the rest cannot be resolved.
        certain = (list(used),list(coords))
        while len(used) < 18:
            xy = coords[-1]
            marker = self.pedestal(xy)
            if marker is not None:
                return used, coords, marker
            nearby = [self.ends[j] for j in self.endpoints.query(Point(xy), predicate='dwithin', distance=.49)]
            nearby = [(idx,end) for idx,end in nearby if idx not in used]
            if len(nearby) == 1:
                idx, end = nearby[0]
                points = self.edges[idx] if end == 0 else self.edges[idx][::-1]
                used.append(idx)
                coords.extend(points if points[0] != xy else points[1:])
                if len(used) == 2 and len(points) > 2:
                    certain = (list(used),list(coords))
            elif not nearby:
                link = self.frontage(used,xy,coords[-2])
                if link is None:
                    break
                idx, tail = link
                used.append(idx)
                coords.extend(tail if tail[0] != xy else tail[1:])
            else:
                break
        return certain[0], certain[1], None


def build(root=ROOT):
    source = source_fields(root)
    if source['source_sha256'] != PDF_SHA256:
        raise ValueError('Recheck the ES101 and ES102 path selections against the revised PDF.')
    drawings = load_drawings(root,[26,27])
    ground26,_ = sheet_to_ground(root,26)
    ground27,_ = sheet_to_ground(root,27)
    primary = []
    for idx, poles in PRIMARY.items():
        path = drawings[26][idx]
        assert pen(path,.96) and all(p[0]=='l' for p in path['items']), (26,idx)
        parts = path_parts(path)
        length = sum(math.dist(ground26(a),ground26(b)) for part in parts for a,b in zip(part,part[1:]))
        primary.append({'poles':poles,'path':idx,'parts':locate(parts,ground26),'drawn_m':round(length,2)})
    secondary = drawings[27]
    tracer = ServiceTracer(secondary)
    lots = json.loads((root/CANDIDATES).read_text(encoding='utf-8'))['lots']
    polygons = STRtree([Polygon(l['poly']) for l in lots])
    services = []
    for index in range(len(secondary)):
        points = service_arrow(secondary,index)
        if points is None:
            continue
        tip,heel = points
        inside = polygons.query(Point(geographic(*ground27(tip))),predicate='within')
        if len(inside) != 1:
            continue
        lot = lots[inside[0]]
        used,coords,marker = tracer.trace(index,tip,heel)
        services.append({'lot':lot['lot'],'phase':lot['phase'],'arrow_path':index,
                         'paths':used,'pedestal_path':marker,'coordinates':locate([coords],ground27)[0]})
    services.sort(key=lambda row:row['lot'])
    if [s['lot'] for s in services] != sorted(l['lot'] for l in lots):
        raise ValueError('Expected exactly one unambiguous arrow inside each registered project lot.')
    feeders = []
    for first,last in FEEDER_STRETCHES:
        parts = []
        for idx in range(first,last+1):
            path = secondary[idx]
            assert pen(path,.72) and [p[0] for p in path['items']] == ['l'], (27,idx)
            dash = path_parts(path)[0]
            assert 4.55 < math.dist(*dash) < 5.35, (27,idx)
            parts.append(dash)
        feeders.append({'paths':[first,last],'parts':locate(parts,ground27)})
    return {**source, 'crs':'EPSG:32161 via sheet 3; map coordinates are [latitude, longitude] in WGS84',
            'status':'Proposed design, not field verified', 'date':'September 2013', 'legend_page':28,
            'primary':primary, 'services':services, 'feeders':feeders,
            'summary':{'primary_traces':len(primary),'primary_drawn_m':round(sum(p['drawn_m'] for p in primary),1),
                       'project_services':len(services),'traced_to_pedestal':sum(s['pedestal_path'] is not None for s in services),
                       'feeder_stretches':len(feeders)}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    save_or_check(build(),ROOT,RECORD,.000001,parser.parse_args().check)
