"""Guard the data boundary of the anonymous, single-file site."""
import base64
import hashlib
import json
import re
import sys
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_public


class PublicDocument(HTMLParser):
    def __init__(self):
        super().__init__()
        self.resources = []
        self.ids = set()
        self.cameras = []
        self.in_model = False
        self.model = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if 'data-v' in attrs:
            self.cameras.append(attrs['data-v'])
        self.resources.extend(attrs[key] for key in ('src', 'href', 'action') if key in attrs)
        self.in_model = tag == 'script' and attrs.get('id') == 'geometry'

    def handle_data(self, data):
        if self.in_model:
            self.model = json.loads(data)

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_model = False


class PublicViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = build_public.build().decode('utf-8')
        cls.doc = PublicDocument()
        cls.doc.feed(cls.html)

    def test_public_page_has_no_private_resources_or_financial_payloads(self):
        self.assertEqual(len(self.doc.resources), 1)
        image = self.doc.resources[0]
        self.assertTrue(image.startswith('data:image/jpeg;base64,'))
        digest = hashlib.sha256(base64.b64decode(image.split(',', 1)[1], validate=True)).hexdigest()
        self.assertEqual(digest, '51d4f65cfb96d8ae58a942ac03d3a3b217535965e1130b200e292fe2892ceb5f')
        for text in ('source-docs', 'data:application/pdf', 'home-economics.json', 'permit-register',
                     'Cash_Flow_Projection', 'loanPanelHtml', 'siteEstimateMoneyHtml', 'tips_build_estimate',
                     'workbook_site_budget', 'profit_shown', 'loan_peak', 'anita6483@', 'mortgage', 'loan workbook', 'per-home profit', 'sale_price',
                     'phase_profit', 'source_pdf', 'data:application/', 'jerryfoley@', 'brentfoley@'):
            self.assertNotIn(text.casefold(), self.html.casefold(), text)
        self.assertNotRegex(self.html, r'@@[A-Z_]+@@')

    def test_public_shell_matches_the_main_viewer_and_excludes_private_controls(self):
        main = PublicDocument()
        main.feed((ROOT / 'src/index.html').read_text(encoding='utf-8'))
        self.assertEqual(self.doc.cameras, main.cameras)
        self.assertTrue({'app','tabs','togglePanel','planCamera','panel','layers','toggleLayers',
                         'tabSite','tabData','lotcard','toolsRow','tex','ovl','msr','sum','shot',
                         'ex','readout','planKey'} <= main.ids & self.doc.ids)
        self.assertFalse({'tabMoney','money','loanPanel','bottombar','permitDrawer'} & self.doc.ids)
        shared = (ROOT / 'src/styles.css').read_text(encoding='utf-8')
        self.assertIn(shared, self.html)
        self.assertNotRegex(shared, r'(?i)@import|url\s*\(|(?:^|[;{])\s*content\s*:')

    def test_only_public_geometry_fields_are_serialized(self):
        model = self.doc.model
        self.assertEqual(set(model), {'boundary','terrain','lots','streets','streetNames','areas','sewer','storm','water','controls'})
        self.assertEqual(set(model['terrain']), {'width', 'depth', 'cols', 'rows', 'heightDm', 'base'})
        for lot in model['lots']:
            self.assertEqual(set(lot), {'id','phase','area','ring','home','reference','label','pad','existing',
                                        'cut','fill','street','frontage','clearance'})
            self.assertGreater(lot['area'], 0)
            self.assertGreaterEqual(len(lot['ring']), 3)
            self.assertGreaterEqual(len(lot['home']), 4)
        self.assertEqual(len(model['controls']), 56)
        self.assertEqual(sum(c['fit'] for c in model['controls']), 7)
        for c in model['controls']:
            self.assertEqual(set(c), {'point','index','fit','residual'})
            self.assertIn(c['index'], range(len(model['boundary'])))
        self.assertCountEqual(model['streetNames'], ['Avenida Valdivieso'] + [f'Calle {n}' for n in range(1,13)])
        self.assertEqual(set(model['areas']), {'park','play','basin'})
        self.assertEqual(set(model['water']), {'main','diameter','hydrants','shared'})
        for name, points, runs in [('storm',25,22),('sewer',48,48)]:
            network = model[name]
            self.assertEqual(set(network), {'nodes','runs'})
            self.assertEqual(len(network['runs']), runs)
            ids = {p['id'] for p in network['nodes']}
            self.assertEqual(len(ids), points)
            for p in network['nodes']:
                keys = {'id','at','top','invert'}
                self.assertEqual(set(p), keys | ({'kind'} if name == 'storm' else set()))
            for r in network['runs']:
                self.assertIn(r['start'], ids)
                self.assertIn(r['end'], ids)
                self.assertEqual(set(r), {'start','end','drawn','printed','diameter' if name == 'storm' else 'slope'})
        # Only reviewed street names may be free text in the public model.
        numeric = {k:v for k,v in model.items() if k != 'streetNames'}
        payload = re.sub(r'"[A-Za-z]+":', '', json.dumps(numeric, separators=(',', ':')))
        self.assertNotIn('"', payload)

    def test_all_registered_lots_and_phases_survive_the_public_build(self):
        lots = self.doc.model['lots']
        self.assertEqual([lot['id'] for lot in lots], list(range(1, 152)) + list(range(181, 208)))
        self.assertEqual(Counter(lot['phase'] for lot in lots), {1: 27, 2: 151})
        t = self.doc.model['terrain']
        self.assertEqual(len(t['heightDm']), t['cols'] * t['rows'])
        self.assertEqual(len(self.doc.model['boundary']), len(build_public.read_data('bnd.json')))
        plan = build_public.read_data('registered_candidates.json')
        self.assertEqual(len(self.doc.model['streets']), sum(f['kind'] == 'street' for f in plan['features']))
