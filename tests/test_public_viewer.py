"""Guard the data boundary of the anonymous, single-file site."""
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
        self.in_model = False
        self.model = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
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
        self.assertEqual(self.doc.resources, [])
        for text in ('source-docs', 'data:application/pdf', 'home-economics.json', 'permit-register',
                     'Cash_Flow_Projection', 'loanPanelHtml', 'siteEstimateMoneyHtml', 'tips_build_estimate',
                     'workbook_site_budget', 'profit_shown', 'loan_peak', 'anita6483@', 'data:image/'):
            self.assertNotIn(text.casefold(), self.html.casefold(), text)
        self.assertNotRegex(self.html, r'@@[A-Z_]+@@')

    def test_only_public_geometry_fields_are_serialized(self):
        model = self.doc.model
        self.assertEqual(set(model), {'boundary', 'terrain', 'lots', 'streets'})
        self.assertEqual(set(model['terrain']), {'width', 'depth', 'cols', 'rows', 'heightDm'})
        for lot in model['lots']:
            self.assertEqual(set(lot), {'id', 'phase', 'area', 'ring', 'home'})
            self.assertGreater(lot['area'], 0)
            self.assertGreaterEqual(len(lot['ring']), 3)
            self.assertGreaterEqual(len(lot['home']), 4)
        # The entire payload is geometry and counts, with no arbitrary string values.
        payload = re.sub(r'"[A-Za-z]+":', '', json.dumps(model, separators=(',', ':')))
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
