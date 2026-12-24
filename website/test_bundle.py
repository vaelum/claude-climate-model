'''Tests of bundle.py, which joins the website into one file. Run after changing it:

    python website/test_bundle.py

Each test bundles a small website written into a temporary directory.'''
import json
import re
import tempfile
import unittest
from pathlib import Path

from bundle import bundle

PAGE = '''<!doctype html>
<html><head><title>{title}</title><meta name="description" content="A test"></head>
<body><main id="content">{content}</main><script>gone()</script></body></html>'''


class BundleTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.site = Path(folder.name)
        self.write('style.css', '@font-face { src: url(fonts/a.woff2); }')
        self.write('fonts/a.woff2', 'font')
        self.write('images/a.png', 'image')
        self.write('elements/all.js', "import('./drawing.js')")
        self.write('elements/parts.js', 'export const one = 1')
        self.write('elements/drawing.js', "import { one } from './parts.js'")
        self.write('search/search_index.json', json.dumps({'docs': [{'location': 'wind/#jets', 'title': 'Jets', 'text': '</script>'}]}))
        self.page('index.html', 'Home', '<a href="wind/#jets">Jets</a>')
        self.page('wind/index.html', 'Wind', '<h2 id="jets">Jets</h2><a href="..">Home</a> <a href="#jets">Here</a>'
                                             '<a href="https://example.org/">Away</a><img src="../images/a.png">')

    def write(self, path, text):
        file = self.site/path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding='utf-8')

    def page(self, path, title, content):
        self.write(path, PAGE.format(title=title, content=content))

    def bundle(self):
        file = self.site/'bundle.html'
        file.unlink(missing_ok=True)        # (or it would be taken for a page)
        bundle(self.site, file)
        return file.read_text(encoding='utf-8')

    def test_links_lead_inside_the_file(self):
        html = self.bundle()
        links = re.findall(r'href="([^"]*)"', html)
        self.assertEqual(links, ['#wind:jets', '#home', '#wind:jets', 'https://example.org/'])
        ids = re.findall(r' id="([^"]*)"', html)
        self.assertEqual(len(ids), len(set(ids)))
        for link in links[:3]:
            self.assertIn(link[1:], ids)

    def test_nothing_is_loaded_from_other_files(self):
        html = self.bundle()
        self.assertRegex(html, r'<img src="data:image/png;base64,')
        self.assertIn('url(data:font/woff2;base64,', html)
        imports = json.loads(re.search(r'<script type="importmap">(.*?)</script>', html)[1])['imports']
        self.assertEqual(set(imports), {'./drawing.js', 'drawing', './parts.js', 'parts'})
        self.assertNotIn('gone()', html)

    def test_search_index_cannot_end_its_script(self):
        entries = json.loads(re.search(r'id="search-index">(.*?)</script>', self.bundle())[1])
        self.assertEqual(entries, [{'link': '#wind:jets', 'title': 'Jets', 'text': '</script>'}])

    def test_glossary_terms_are_kept_once(self):
        template = '<template id="term-jet"><a href="{}wind/">Wind</a></template>'
        self.page('index.html', 'Home', '<a href="wind/">Wind</a>' + template.format(''))
        self.page('wind/index.html', 'Wind', template.format('../'))
        html = self.bundle()
        self.assertEqual(html.count('<template id="term-jet"'), 1)
        self.assertRegex(html, r'<template id="term-jet"[^>]*><a href="#wind">')

    def test_link_to_a_missing_page_is_an_error(self):
        self.page('index.html', 'Home', '<a href="rain/">Rain</a>')
        with self.assertRaisesRegex(ValueError, 'index.html links to rain/'):
            self.bundle()

    def test_import_the_bundle_cannot_resolve_is_an_error(self):
        self.write('elements/drawing.js', "import './parts.js'")
        with self.assertRaisesRegex(ValueError, 'drawing.js'):
            self.bundle()


if __name__ == '__main__':
    unittest.main()
