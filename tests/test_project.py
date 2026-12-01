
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
from audit_geometry import review, polygon, home_footprint, review_homes, review_streets, area_by_phase, HOME_PARTS, TO_METRES
from pyproj import Transformer

TO_DEGREES=Transformer.from_crs('EPSG:32161','EPSG:4326',always_xy=True)
ORIGIN=TO_METRES.transform(-66.7310,18.0670)
def latlon(east,north):
    """A [lat, lon] pair the given metres east and north of a point inside the site."""
    lon,lat=TO_DEGREES.transform(ORIGIN[0]+east,ORIGIN[1]+north);return [lat,lon]
def square_lot(number,east,north,half):
    return {'lot':number,'block':'T','area_table_m2':(2*half)**2,'poly':[latlon(east-half,north-half),latlon(east+half,north-half),latlon(east+half,north+half),latlon(east-half,north+half)]}
def home_at(east,north,angle=0.0):
    lat,lon=latlon(east,north);return {'lat':lat,'lon':lon,'ang':angle}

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
        self.assertEqual(doc.scripts,18)
        self.assertLess(html.index('function ringMiterOffsets'),html.index('const META='),'Helpers must load before the viewer')
        self.assertLess(html.index('function isClickGesture'),html.index('const META='),'Helpers must load before the viewer')
        self.assertLess(html.index('function sewerFeatures'),html.index('const META='),'Helpers must load before the viewer')
        self.assertLess(html.index('function stormFeatures'),html.index('const META='),'Helpers must load before the viewer')
        self.assertLess(html.index('function loanSummary'),html.index('const META='),'Helpers must load before the viewer')
        self.assertLess(html.index('function planScaleBar'),html.index('const META='),'Helpers must load before the viewer')
        for key in ['lotcard','reviewRoads','reviewSewer','reviewStorm','permitDrawer','sheetImage','auditBody','togglePanel','loanOut','planCamera','planKey','siteEstimateOut','scheduleOut']:
            self.assertIn(key,doc.ids)
    def test_tab_panes_can_be_hidden(self):
        html=assemble()
        self.assertIsNone(re.search(r'#toolsRow\{[^}]*display:[^;}]*!important',html),'An !important display rule keeps the tools row visible on every tab')
        self.assertTrue('[hidden]{display:none!important}' in html,'Hidden panes need a rule that outranks component display styles')
    def test_layer_panel_groups_layers_with_their_legends(self):
        html=(ROOT/'src/index.html').read_text(encoding='utf-8')
        panel=html[html.index('<div id="layerControls">'):html.index('<div id="bottombar">')]
        self.assertEqual(re.findall(r'class="layerGroupTitle"[^>]*>([^<]+)<',panel),['Lots','Streets &amp; utilities','Buildings &amp; context'])
        for layer in ('layLots','reviewAudit','reviewRoads','reviewSewer','reviewStorm','reviewAreas'):
            self.assertRegex(panel,rf'id="{layer}"[^\n]*</label>\n<div class="noteText layerLegend"',f'{layer} needs its legend right after its label')
        css=(ROOT/'src/styles.css').read_text(encoding='utf-8')
        self.assertIn('label:has(>input:not(:checked))+.layerLegend',css,'A legend shows only while its layer is on')
        self.assertIn("stormToggle.disabled=!enabled",(ROOT/'src/registered-preview.js').read_text(encoding='utf-8'),
                      'Storm drainage has data only in the survey-aligned view')
    def test_toggle_buttons_expose_pressed_state(self):
        doc=Document();doc.feed(assemble())
        self.assertEqual(doc.pressable,{'tex','ovl','hme','msr','orbit','utilities','planCamera'})
    def test_viewer_guards_clicks_and_renders_at_device_resolution(self):
        viewer=assemble().split('const META=')[1]
        self.assertTrue('isClickGesture(' in viewer,'Map clicks must ignore the end of a drag')
        self.assertTrue('setPixelRatio(' in viewer,'Renderer must not stay at 1x on high-density screens')
    def test_summary_is_always_the_survey_aligned_one(self):
        html=assemble();viewer=html.split('const META=')[1]
        self.assertFalse('inheritedSummary' in html,'Summary/PDF must not fall back to the inherited-trace summary')
        self.assertFalse('const SUMIMG=' in viewer,'The inherited summary image is no longer used')
        self.assertTrue('capturePlanImage(' in html,'The summary image must be the fitted north-up plan')
    def test_step_4_outputs_are_embedded_from_their_records(self):
        viewer=assemble().split('const META=')[1]
        self.assertTrue('const SITE_ESTIMATE={' in viewer,'The site estimate must come from scripts/data/site-estimate.json')
        self.assertTrue('PERMIT_REGISTER={' in viewer,'Permit timing must come from scripts/data/permit-register.json')
        self.assertTrue('const SCHEDULE={' in viewer,'The Money tab schedule must come from scripts/data/monthly-schedule.json')
        self.assertLess(assemble().index('function scheduleHtml'),assemble().index('const META='),'Helpers must load before the viewer')
    def test_plan_view_renders_and_picks_through_the_active_camera(self):
        viewer=assemble().split('const META=')[1]
        self.assertTrue('renderer.render(scene,viewCamera())' in viewer,'The render loop must draw the plan camera in plan view')
        self.assertTrue('ray.setFromCamera(mouse, viewCamera())' in viewer,'Clicks must pick through the camera that drew the frame')
        self.assertFalse("getElementById('planCamera').onclick=()=>{controls.autoRotate=false;camera.position.set(" in viewer,'The old perspective top-down handler would override the plan view')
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

# Body 7.70 x 10.52 m plus carport slab 5.91 x 6.50 m, less the 0.20 m strip where the viewer's two boxes overlap.
FOOTPRINT_M2=7.70*10.52+5.91*6.50-5.91*0.20

class HomeAndStreetTests(unittest.TestCase):
    def test_footprint_area_is_body_plus_carport(self):
        self.assertAlmostEqual(home_footprint(18.067,-66.731,0.0).area,FOOTPRINT_M2,places=1)
    def test_footprint_matches_the_boxes_the_viewer_draws(self):
        viewer=(ROOT/'src/viewer.js').read_text()
        boxes={(float(w),float(d),float(z)) for w,d,z in re.findall(r'g\.add\(box\(([\d.]+),[\d.]+,([\d.]+),mat(?:Body|Slab),0,[\d.]+,(-?[\d.]+)\)\)',viewer)}
        self.assertEqual(boxes,{(w,d,z) for _,w,d,z in HOME_PARTS})
    def test_unrotated_home_is_long_north_to_south(self):
        west,south,east,north=home_footprint(18.067,-66.731,0.0).bounds
        self.assertAlmostEqual(east-west,7.70,places=1);self.assertAlmostEqual(north-south,16.82,places=1)
    def test_quarter_turn_lays_the_home_east_to_west(self):
        west,south,east,north=home_footprint(18.067,-66.731,1.5707963).bounds
        self.assertAlmostEqual(east-west,16.82,places=1);self.assertAlmostEqual(north-south,7.70,places=1)
    def test_home_inside_its_lot_is_not_flagged(self):
        result=review_homes([square_lot(1,0,0,30)],{'1':home_at(0,0)})
        self.assertEqual(result['homes'][0]['outside_lot_m2'],0.0);self.assertEqual(result['summary']['homes_outside_lot'],0)
    def test_home_placed_off_its_lot_is_flagged_with_the_area_outside(self):
        result=review_homes([square_lot(1,0,0,30)],{'1':home_at(100,0)})
        self.assertAlmostEqual(result['homes'][0]['outside_lot_m2'],FOOTPRINT_M2,places=1)
        self.assertEqual(result['homes'][0]['outside_lot_pct'],100.0);self.assertEqual(result['summary']['homes_outside_lot'],1)
    def test_two_homes_on_the_same_spot_are_reported_as_overlapping(self):
        result=review_homes([square_lot(1,0,0,30),square_lot(2,0,0,30)],{'1':home_at(0,0),'2':home_at(2,0)})
        self.assertEqual([p['lots'] for p in result['overlap_pairs']],[[1,2]]);self.assertEqual(result['summary']['home_overlap_pairs'],1)
    def test_lot_without_a_home_is_listed_not_ignored(self):
        result=review_homes([square_lot(1,0,0,30),square_lot(2,100,0,30)],{'1':home_at(0,0)})
        self.assertEqual(result['summary']['lots_without_home'],[2])
    def test_street_through_a_lot_reports_the_length_inside(self):
        street={'kind':'street','name':'Test','coordinates':[latlon(-50,0),latlon(50,0)]}
        result=review_streets([square_lot(1,0,0,10)],[street])
        self.assertAlmostEqual(result['summary']['street_length_m'],100,delta=0.2)
        self.assertAlmostEqual(result['lots'][0]['street_inside_m'],20,delta=0.2);self.assertEqual(result['summary']['lots_crossed'],1)
    def test_street_beside_a_lot_is_not_reported(self):
        street={'kind':'street','name':'Test','coordinates':[latlon(-50,40),latlon(50,40)]}
        result=review_streets([square_lot(1,0,0,10)],[street])
        self.assertEqual(result['lots'],[]);self.assertEqual(result['summary']['inside_lots_m'],0.0)
    def test_sewer_and_park_features_are_not_counted_as_streets(self):
        sewer={'kind':'sewer','name':'Test','coordinates':[latlon(-50,0),latlon(50,0)]}
        self.assertEqual(review_streets([square_lot(1,0,0,10)],[sewer])['summary']['street_length_m'],0.0)
    def test_known_home_street_and_area_baseline(self):
        lots=json.loads((ROOT/'lots-181-207.json').read_text())+json.loads((ROOT/'lots-1-151.json').read_text())
        homes=review_homes(lots,json.loads((ROOT/'src/data/homes.json').read_text()))
        streets=review_streets(lots,json.loads((ROOT/'infrastructure-review.json').read_text())['features'])
        self.assertEqual(homes['summary'],{'homes':178,'homes_outside_lot':24,'home_overlap_pairs':2,'lots_without_home':[]})
        self.assertEqual(streets['summary'],{'street_length_m':2696.1,'inside_lots_m':785.5,'inside_lots_pct':29.1,'lots_crossed':53})
        areas=area_by_phase(lots)
        self.assertEqual((areas['phase1']['difference_pct'],areas['phase2']['difference_pct']),(-21.1,-6.9))
        self.assertEqual((areas['phase1']['plan_m2'],areas['phase2']['plan_m2']),(11337.1,56095.36))
    def test_drawn_area_is_compared_with_plan_area_per_phase(self):
        lots=[square_lot(1,0,0,10),square_lot(181,100,0,10)];lots[1]['area_table_m2']=800
        result=area_by_phase(lots)
        self.assertAlmostEqual(result['phase2']['drawn_m2'],400,delta=0.5);self.assertEqual(result['phase1']['plan_m2'],800)
        self.assertAlmostEqual(result['phase1']['difference_pct'],-50.0,delta=0.2)

if __name__=='__main__':unittest.main()
