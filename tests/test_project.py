
import copy
import json
import re
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build import assemble
from audit_geometry import review, polygon

class Document(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.scripts=0;self.pressable=set()
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:self.ids.append(attrs['id'])
        if 'aria-pressed' in attrs:self.pressable.add(attrs.get('id') or attrs.get('data-v'))
        if tag=='script':self.scripts+=1

class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lots=json.loads((ROOT/'lots-181-207.json').read_text())+json.loads((ROOT/'lots-1-151.json').read_text())
        cls.boundary=json.loads((ROOT/'survey-boundary.json').read_text())
    def test_build_integrity(self):
        html=assemble();self.assertNotIn('@@FILE:',html);self.assertNotIn('@@BASE64:',html)
        doc=Document();doc.feed(html)
        self.assertEqual(len(doc.ids),len(set(doc.ids)),'Duplicate DOM IDs')
        self.assertEqual(doc.scripts,6)
        self.assertLess(html.index('function ringMiterOffsets'),html.index('const META='),'Helpers must load before the viewer')
        self.assertLess(html.index('function isClickGesture'),html.index('const META='),'Helpers must load before the viewer')
        for key in ['lotcard','reviewRoads','reviewSewer','permitDrawer','sheetImage','auditBody','togglePanel']:
            self.assertIn(key,doc.ids)
    def test_tab_panes_can_be_hidden(self):
        html=assemble()
        self.assertIsNone(re.search(r'#toolsRow\{[^}]*display:[^;}]*!important',html),'An !important display rule keeps the tools row visible on every tab')
        self.assertTrue('[hidden]{display:none!important}' in html,'Hidden panes need a rule that outranks component display styles')
    def test_toggle_buttons_expose_pressed_state(self):
        doc=Document();doc.feed(assemble())
        self.assertEqual(doc.pressable,{'tex','ovl','hme','msr','orbit','utilities'})
    def test_viewer_guards_clicks_and_renders_at_device_resolution(self):
        viewer=assemble().split('const META=')[1]
        self.assertTrue('isClickGesture(' in viewer,'Map clicks must ignore the end of a drag')
        self.assertTrue('setPixelRatio(' in viewer,'Renderer must not stay at 1x on high-density screens')
    def test_missing_build_token_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'src').mkdir();(p/'src/index.html').write_text('@@FILE:missing@@')
            (p/'src/build-manifest.json').write_text('{"fragments":{},"binary":{}}')
            with self.assertRaisesRegex(ValueError,'Unknown build token'):assemble(p)
    def test_known_geometry_baseline(self):
        result=review(self.lots,self.boundary)
        self.assertEqual(result['summary'],{'lots':178,'phase1':27,'phase2':151,'invalid_polygons':0,'area_flags':28,'outside_parcel_flags':1,'overlap_pairs':21,'lots_needing_review':43})
    def test_threshold_uses_unrounded_area(self):
        lots=copy.deepcopy(self.lots)
        lots[0]['area_table_m2']=polygon(lots[0]['poly']).area/1.2004
        row=next(r for r in review(lots,self.boundary)['lots'] if r['lot']==181)
        self.assertEqual(row['difference_pct'],20.0)
        self.assertIn('area_difference_over_20_percent',row['review_reasons'])
    def test_duplicate_id_rejected(self):
        bad=copy.deepcopy(self.lots);bad[1]['lot']=bad[0]['lot']
        with self.assertRaises(ValueError):review(bad,self.boundary)
    def test_new_overlap_is_reported(self):
        bad=copy.deepcopy(self.lots);bad[1]['poly']=copy.deepcopy(bad[0]['poly'])
        result=review(bad,self.boundary)
        pair=next(p for p in result['overlap_pairs'] if p['lots']==[181,182])
        self.assertGreater(pair['overlap_m2'],300)
    def test_invalid_polygon_is_reported_without_auto_repair(self):
        bad=copy.deepcopy(self.lots);bad[0]['poly']=[[18.067,-66.73],[18.068,-66.729],[18.067,-66.729],[18.068,-66.73]]
        result=review(bad,self.boundary)
        row=next(r for r in result['lots'] if r['lot']==181)
        self.assertFalse(row['valid']);self.assertIn('invalid_polygon',row['review_reasons'])
        self.assertIsNone(row['outside_parcel_m2'])
    def test_outside_parcel_is_reported(self):
        bad=copy.deepcopy(self.lots);bad[0]['poly']=[[lat+.02,lon] for lat,lon in bad[0]['poly']]
        row=next(r for r in review(bad,self.boundary)['lots'] if r['lot']==181)
        self.assertGreater(row['outside_parcel_m2'],300);self.assertIn('outside_parcel',row['review_reasons'])

if __name__=='__main__':unittest.main()
