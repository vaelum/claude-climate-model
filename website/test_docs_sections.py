'''Tests of docs_sections.py, which builds the website's pages from the documentation. Run after changing it:

    python website/test_docs_sections.py

Most tests write a small repository (documents, pages, a theme of one line) in a
temporary directory, build it with MkDocs, and look at the HTML that comes out.'''
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urldefrag

from mkdocs.commands.build import build
from mkdocs.config import load_config
from mkdocs.exceptions import Abort, PluginError

import docs_sections
from docs_sections import Document, Include, split_page

GITHUB = 'https://github.com/example/project'
CONFIG = f'''
site_name: Test
repo_url: {GITHUB}
docs_dir: pages
site_dir: site
theme:
  name: null
  custom_dir: theme
hooks:
  - {Path(docs_sections.__file__).resolve().as_posix()}
plugins: []
'''
# the smallest valid image: a GIF of one pixel
IMAGE = bytes.fromhex('47494638396101000100800000000000ffffff2c00000000010001000002024401003b')
# elements that have no closing tag
VOID = ('img', 'br', 'hr', 'meta', 'link', 'input')

RADIATION = '''# How it works

The start.

## Radiation

About radiation.

### Clouds

Clouds reflect sunlight.

#### Thin clouds

Thin clouds let it through.

### Gases

Gases absorb heat.

## Convection

About convection.

### Clouds

Clouds rise.
'''


class Element:
    '''an element of an HTML page'''

    def __init__(self, tag, attributes, parent):
        self.tag, self.attributes, self.parent = tag, dict(attributes), parent
        self.content = []           # its text and Elements, in order

    @property
    def text(self):
        return ''.join(part if isinstance(part, str) else part.text for part in self.content)

    def all(self, tag=None):
        '''every element inside this one, or every one with that tag'''
        found = []
        for part in self.content:
            if isinstance(part, Element):
                if tag in (None, part.tag):
                    found.append(part)
                found += part.all(tag)
        return found


class PageReader(HTMLParser):
    '''reads HTML into a tree of Elements; an error if the elements are not closed in order'''

    def __init__(self, html):
        super().__init__()
        self.root = self.current = Element('root', {}, None)
        self.feed(html)
        self.close()
        if self.current is not self.root:
            raise AssertionError(f'<{self.current.tag}> is not closed')

    def handle_starttag(self, tag, attributes):
        element = Element(tag, attributes, self.current)
        self.current.content.append(element)
        if tag not in VOID:
            self.current = element

    def handle_startendtag(self, tag, attributes):
        self.current.content.append(Element(tag, attributes, self.current))

    def handle_endtag(self, tag):
        if tag != self.current.tag:
            raise AssertionError(f'</{tag}> closes <{self.current.tag}>')
        self.current = self.current.parent

    def handle_data(self, text):
        self.current.content.append(text)


class DocumentTest(unittest.TestCase):
    '''finding sections in a document, without building a site'''

    def section_titles(self, text, name):
        document = Document('docs/TEST.md', text)
        return [heading.title for heading in document.inside(document.find(name))]

    def test_section_ends_at_the_same_level(self):
        self.assertEqual(self.section_titles(RADIATION, 'Radiation'),
                         ['Radiation', 'Clouds', 'Thin clouds', 'Gases'])

    def test_section_ends_at_a_higher_level(self):
        self.assertEqual(self.section_titles(RADIATION, 'Gases'), ['Gases'])

    def test_last_section_runs_to_the_end(self):
        self.assertEqual(self.section_titles(RADIATION, 'Convection'), ['Convection', 'Clouds'])

    def test_top_heading_holds_the_whole_document(self):
        self.assertEqual(len(self.section_titles(RADIATION, 'How it works')), 7)

    def test_repeated_title_names_the_choices(self):
        with self.assertRaises(PluginError) as caught:
            Document('docs/TEST.md', RADIATION).find('Clouds')
        for expected in ('docs/TEST.md', '"Radiation > Clouds"', '"Convection > Clouds"'):
            self.assertIn(expected, str(caught.exception))

    def test_parent_picks_the_section(self):
        document = Document('docs/TEST.md', RADIATION)
        self.assertEqual(document.find('Radiation > Clouds').slug, 'clouds')
        self.assertEqual(document.find('Convection > Clouds').slug, 'clouds-1')

    def test_wrong_parent_is_an_error(self):
        with self.assertRaises(PluginError):
            Document('docs/TEST.md', RADIATION).find('Convection > Gases')

    def test_every_choice_offered_can_be_used(self):
        '''one Clouds is directly under the title, the other a level deeper'''
        document = Document('docs/TEST.md', '# Guide\n\n## Clouds\n\nFirst.\n\n## Radiation\n\n### Clouds\n\nSecond.\n')
        self.assertEqual(document.find('Radiation > Clouds').slug, 'clouds-1')
        self.assertEqual(document.find('Guide > Clouds').slug, 'clouds')

    def test_missing_title_suggests_a_close_one(self):
        with self.assertRaises(PluginError) as caught:
            Document('docs/TEST.md', RADIATION).find('Convecton')
        self.assertIn('"Convecton"', str(caught.exception))
        self.assertIn('Did you mean: Convection', str(caught.exception))

    def test_formatted_title_is_found_by_its_text(self):
        document = Document('docs/TEST.md', '# The `grid.py` file, *briefly*\n')
        self.assertEqual(document.find('The grid.py file, briefly').slug, 'the-gridpy-file-briefly')

    def test_comments_in_code_are_not_headings(self):
        text = '# Title\n\n```\n# fenced\n```\n\n~~~python\n## tildes\n~~~\n\n    # indented\n\n## Real\n'
        document = Document('docs/TEST.md', text)
        self.assertEqual([heading.title for heading in document.headings], ['Title', 'Real'])


class SplitPageTest(unittest.TestCase):
    '''finding the include lines of a page'''

    def includes(self, text):
        return [piece for piece in split_page(text) if isinstance(piece, Include)]

    def test_text_around_includes_is_kept_in_order(self):
        pieces = split_page('Before.\n\n{{ section "docs/A.md" "One" }}\n\nBetween.\n\n'
                            '{{ section "docs/B.md" "Two > Three" }}\n\nAfter.\n')
        found = [(piece.path, piece.title) if isinstance(piece, Include) else piece.strip() for piece in pieces]
        self.assertEqual(found, ['Before.', ('docs/A.md', 'One'), 'Between.', ('docs/B.md', 'Two > Three'), 'After.'])

    def test_defaults(self):
        include, = self.includes('{{ section "docs/A.md" "One" }}')
        self.assertEqual((include.level, include.show_heading, include.phrase, include.element), (2, True, None, None))

    def test_options(self):
        include, = self.includes('{{ section "docs/A.md" "One" level=3 heading=no wrap="20 layers" in="my-element" }}')
        self.assertEqual((include.level, include.show_heading, include.phrase, include.element),
                         (3, False, '20 layers', 'my-element'))

    def test_includes_in_code_are_text(self):
        line = '{{ section "docs/A.md" "One" }}'
        text = f'```\n{line}\n```\n\n~~~\n{line}\n~~~\n\nText.\n\n    {line}\n'
        self.assertEqual(split_page(text), [text])

    def test_unreadable_lines_are_errors(self):
        for line in ('{{ section "docs/A.md" }}', '{{ sectoin "docs/A.md" "One" }}', '{{ section "docs/A.md" "One"',
                     '{{ section "docs/A.md" "One" colour=red }}', '{{ section "docs/A.md" "One" nonsense }}',
                     '{{ section "docs/A.md" "One" wrap="phrase" }}', '{{ section "docs/A.md" "One" in="my-element" }}',
                     '{{ section "docs/A.md" "One" level=two }}'):
            with self.subTest(line=line), self.assertRaises(PluginError):
                split_page(line)


class SiteTest(unittest.TestCase):
    '''whole sites, built by MkDocs'''

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.write('website/mkdocs.yml', CONFIG)
        self.write('website/theme/main.html', '{{ page.content }}')

    def write(self, path, content):
        file = self.root/path
        file.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            file.write_bytes(content)
        else:
            file.write_text(content, encoding='utf-8')

    def build(self, files):
        '''writes the files (path -> content), and builds the site'''
        for path, content in files.items():
            self.write(path, content)
        build(load_config(str(self.root/'website/mkdocs.yml')))

    def build_error(self, files):
        '''the message with which the build stops'''
        with self.assertLogs('mkdocs', 'ERROR') as logged, self.assertRaises(Abort):
            self.build(files)
        return '\n'.join(record.getMessage() for record in logged.records)

    def page(self, address=''):
        '''the built page at an address from the site's root, as an Element'''
        return PageReader((self.root/'website/site'/address/'index.html').read_text(encoding='utf-8')).root

    def include(self, text, options='', title='Section'):
        '''the page that includes one section, whose text is given'''
        self.build({'docs/TEST.md': f'# Test\n\n## {title}\n\n{text}\n\n## Next\n\nNot included.\n',
                    'website/pages/index.md': f'{{{{ section "docs/TEST.md" "{title}" {options} }}}}\n'})
        return self.page()

    def link(self, page, text):
        '''the address of the link with that text'''
        found = [link.attributes['href'] for link in page.all('a') if link.text == text]
        self.assertEqual(len(found), 1, f'links called "{text}"')
        return found[0]

    def follow(self, address, link):
        '''(the file, the anchor) a link on the page at an address leads to. Both must exist'''
        target, anchor = urldefrag(link)
        file = (self.root/'website/site'/address/unquote(target)).resolve()
        if file.is_dir():
            file = file/'index.html'
        self.assertTrue(file.is_file(), f'{link} leads to {file}, which does not exist')
        if anchor:
            ids = [element.attributes.get('id') for element in PageReader(file.read_text(encoding='utf-8')).root.all()]
            self.assertEqual(ids.count(unquote(anchor)), 1, f'elements with the anchor of {link}')
        return file.relative_to(self.root/'website/site').as_posix(), anchor

    def headings(self, page):
        return [(element.tag, element.text) for element in page.all() if element.tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6')]

    # ---- sections ----

    def test_section_with_its_nested_headings(self):
        self.build({'docs/TEST.md': RADIATION,
                    'website/pages/index.md': '# Page\n\n{{ section "docs/TEST.md" "Radiation" }}\n\nThe end.\n'})
        page = self.page()
        self.assertEqual(self.headings(page), [('h1', 'Page'), ('h2', 'Radiation'), ('h3', 'Clouds'),
                                               ('h4', 'Thin clouds'), ('h3', 'Gases')])
        self.assertIn('Gases absorb heat.', page.text)
        self.assertIn('The end.', page.text)
        self.assertNotIn('The start.', page.text)
        self.assertNotIn('About convection.', page.text)

    def test_parent_picks_the_text(self):
        self.build({'docs/TEST.md': RADIATION,
                    'website/pages/index.md': '{{ section "docs/TEST.md" "Convection > Clouds" }}\n'})
        self.assertIn('Clouds rise.', self.page().text)
        self.assertNotIn('Clouds reflect sunlight.', self.page().text)

    def test_repeated_title_stops_the_build(self):
        message = self.build_error({'docs/TEST.md': RADIATION,
                                    'website/pages/index.md': '{{ section "docs/TEST.md" "Clouds" }}\n'})
        for expected in ('website/pages/index.md', '"Radiation > Clouds"', '"Convection > Clouds"'):
            self.assertIn(expected, message)

    def test_missing_title_stops_the_build(self):
        message = self.build_error({'docs/TEST.md': RADIATION, 'website/pages/index.md': '# Fine\n',
                                    'website/pages/broken.md': '{{ section "docs/TEST.md" "Oceans" }}\n'})
        self.assertIn('website/pages/broken.md', message)
        self.assertIn('"Oceans"', message)

    def test_missing_document_stops_the_build(self):
        message = self.build_error({'website/pages/index.md': '{{ section "docs/MISSING.md" "Oceans" }}\n'})
        self.assertIn('website/pages/index.md', message)
        self.assertIn('docs/MISSING.md', message)

    def test_code_is_shown_as_it_is(self):
        line = '{{ section "docs/MISSING.md" "Nothing" }}'
        self.build({'docs/TEST.md': '# Test\n\n## Run\n\n```\n# a comment\n## another\npython main.py\n```\n\nDone.\n',
                    'website/pages/index.md': f'```\n{line}\n```\n\n{{{{ section "docs/TEST.md" "Run" }}}}\n'})
        page = self.page()
        self.assertEqual([code.text for code in page.all('code')],
                         [line + '\n', '# a comment\n## another\npython main.py\n'])
        self.assertEqual(self.headings(page), [('h2', 'Run')])
        self.assertIn('Done.', page.text)

    def test_formulas(self):
        self.build({'docs/TEST.md': '# Test\n\nThe speed $u_\\text{air}$ is here.\n\n```math\n\\frac{a}{b}\n```\n\n'
                                    '| Term |\n|---|\n| $x^2$ |\n',
                    'website/pages/index.md': '{{ section "docs/TEST.md" "Test" }}\n'})
        html = (self.root/'website/site/index.html').read_text(encoding='utf-8')
        self.assertEqual(html.count('<math'), 3)
        self.assertEqual(html.count('display="block"'), 1)
        self.assertIn('<mfrac>', html)
        self.assertNotIn('$', html)

    def test_prices_and_code_are_not_formulas(self):
        self.build({'docs/TEST.md': '# Test\n\nIt costs 5$ or $6, from $7 to $8, or `$x$`.\n\n```\n$ python main.py $x$\n```\n',
                    'website/pages/index.md': '{{ section "docs/TEST.md" "Test" }}\n'})
        html = (self.root/'website/site/index.html').read_text(encoding='utf-8')
        self.assertNotIn('<math', html)
        self.assertIn('5$ or $6', html)

    def test_unreadable_formulas_stop_the_build(self):
        for latex in (r'\unknown x', r'\frac{a', 'a & b', r'\left( a', r'\begin{aligned} a &= b \end{aligned}'):
            with self.subTest(latex=latex):
                error = self.build_error({'docs/TEST.md': f'# Test\n\n```math\n{latex}\n```\n',
                                          'website/pages/index.md': '{{ section "docs/TEST.md" "Test" }}\n'})
                self.assertIn(latex, error)

    def test_every_document_has_a_page(self):
        self.build({'README.md': '# Project\n', 'model/README.md': '# Model\n', 'docs/HOW_IT_WORKS.md': RADIATION,
                    'docs/research/NOTES.md': '# Notes\n', 'website/pages/index.md': '# Page\n'})
        for address, title in (('documents', 'Project'), ('documents/model', 'Model'),
                               ('documents/docs/how-it-works', 'How it works'),
                               ('documents/docs/research/notes', 'Notes')):
            self.assertEqual(self.headings(self.page(address))[0], ('h1', title))

    # ---- links ----

    def test_link_to_another_document(self):
        self.write('docs/research/OTHER_NOTES.md', '# Other\n\n## Detail\n')
        page = self.include('See [all](research/OTHER_NOTES.md) or [part](research/OTHER_NOTES.md#detail).')
        other = 'documents/docs/research/other-notes/index.html'
        self.assertEqual(self.follow('', self.link(page, 'all')), (other, ''))
        self.assertEqual(self.follow('', self.link(page, 'part')), (other, 'detail'))

    def test_link_to_a_heading_shown_on_another_page(self):
        self.build({'docs/A.md': '# A\n\n## Start\n\nSee [gases](B.md#gases) and [the rest](B.md#rest).\n',
                    'docs/B.md': '# B\n\n## Air\n\n### Gases\n\n## Rest\n',
                    'website/pages/index.md': '{{ section "docs/A.md" "Start" }}\n',
                    'website/pages/About_Air.md': '{{ section "docs/B.md" "Air" }}\n'})
        self.assertEqual(self.follow('', self.link(self.page(), 'gases')), ('about-air/index.html', 'gases'))
        self.assertEqual(self.follow('', self.link(self.page(), 'the rest')), ('documents/docs/b/index.html', 'rest'))
        # (the document's own page links there too, from its own folder)
        self.assertEqual(self.follow('documents/docs/a', self.link(self.page('documents/docs/a'), 'gases')),
                         ('about-air/index.html', 'gases'))

    def test_link_to_a_document_a_page_covers(self):
        self.build({'docs/A.md': '# A\n\n## Start\n\nSee [everything](B.md).\n', 'docs/B.md': '# B\n\n## Air\n',
                    'website/pages/index.md': '{{ section "docs/A.md" "Start" }}\n',
                    'website/pages/air.md': '---\ncovers: docs/B.md\n---\n{{ section "docs/B.md" "Air" }}\n'})
        self.assertEqual(self.follow('', self.link(self.page(), 'everything')), ('air/index.html', ''))

    def test_link_to_a_heading_on_the_same_page(self):
        page = self.include('See [below](#more) or [the same](TEST.md#more).\n\n### More\n\nText.')
        self.assertEqual(self.link(page, 'below'), '#more')
        self.assertEqual(self.link(page, 'the same'), '#more')
        self.follow('', '#more')

    def test_link_stays_on_the_page_when_another_shows_the_section_too(self):
        include = '{{ section "docs/TEST.md" "Section" }}\n'
        self.build({'docs/TEST.md': '# Test\n\n## Section\n\nSee [below](#more).\n\n### More\n\nText.\n',
                    'website/pages/first.md': include, 'website/pages/second.md': include,
                    'website/pages/index.md': '# Page\n'})
        self.assertEqual(self.link(self.page('first'), 'below'), '#more')
        self.assertEqual(self.link(self.page('second'), 'below'), '#more')

    def test_link_to_the_heading_that_is_left_out(self):
        page = self.include('See [this](#section).', options='heading=no')
        self.assertEqual(self.follow('', self.link(page, 'this')), ('documents/docs/test/index.html', 'section'))

    def test_link_to_code_goes_to_github(self):
        self.write('model/grid.py', 'pass\n')
        page = self.include('See [a file](../model/grid.py), [a line](../model/grid.py#L1) and [a folder](../model).')
        self.assertEqual(self.link(page, 'a file'), f'{GITHUB}/blob/main/model/grid.py')
        self.assertEqual(self.link(page, 'a line'), f'{GITHUB}/blob/main/model/grid.py#L1')
        self.assertEqual(self.link(page, 'a folder'), f'{GITHUB}/tree/main/model')

    def test_absolute_addresses_are_unchanged(self):
        addresses = ['https://example.org/a/../b.md?page=1#part', 'http://example.org', 'mailto:someone@example.org']
        page = self.include('\n'.join(f'[link{number}]({address})' for number, address in enumerate(addresses)))
        self.assertEqual([self.link(page, f'link{number}') for number in range(3)], addresses)

    def test_broken_links_stop_the_build(self):
        for link in ('MISSING.md', '../model/missing.py', '#missing', 'OTHER.md#missing', '../../outside.md'):
            with self.subTest(link=link):
                message = self.build_error({
                    'docs/OTHER.md': '# Other\n', 'docs/TEST.md': f'# Test\n\n## Section\n\nSee [this]({link}).\n',
                    'website/pages/index.md': '{{ section "docs/TEST.md" "Section" }}\n'})
                self.assertIn('docs/TEST.md', message)
                self.assertIn(link, message)

    def test_broken_link_written_on_a_page_stops_the_build(self):
        for link in ('missing.md', '#missing', 'other.md#missing', '../../docs/TEST.md#missing'):
            with self.subTest(link=link):
                message = self.build_error({
                    'docs/TEST.md': '# Test\n', 'website/pages/other.md': '# Other\n',
                    'website/pages/index.md': f'# Page\n\nSee [this]({link}).\n'})
                self.assertIn('website/pages/index.md', message)
                self.assertIn(link, message)

    def test_every_section_links_to_its_source(self):
        page = self.include('Text.')
        self.assertEqual(self.follow('', self.link(page, 'From docs/TEST.md')),
                         ('documents/docs/test/index.html', 'section'))

    # ---- images ----

    def test_images_are_copied(self):
        self.build({'docs/data/THE_MAP.gif': IMAGE,
                    'docs/TEST.md': '# Test\n\n## Section\n\n![the map](data/THE_MAP.gif)\n',
                    'website/pages/index.md': '{{ section "docs/TEST.md" "Section" }}\n',
                    'website/pages/deeper/Page.md': '{{ section "docs/TEST.md" "Section" }}\n'})
        for address in ('', 'deeper/page', 'documents/docs/test'):
            with self.subTest(address=address):
                image, = self.page(address).all('img')
                self.assertEqual(image.attributes['alt'], 'the map')
                file, _ = self.follow(address, image.attributes['src'])
                self.assertEqual((self.root/'website/site'/file).read_bytes(), IMAGE)

    def test_missing_image_stops_the_build(self):
        message = self.build_error({'docs/TEST.md': '# Test\n\n## Section\n\n![the map](data/missing.gif)\n',
                                    'website/pages/index.md': '{{ section "docs/TEST.md" "Section" }}\n'})
        self.assertIn('data/missing.gif', message)

    # ---- options ----

    def test_level(self):
        page = self.include('Text.\n\n### Inner\n\nText.', options='level=3')
        self.assertEqual(self.headings(page), [('h3', 'Section'), ('h4', 'Inner')])

    def test_level_of_a_deep_section(self):
        '''a section keeps its shape, however deep it is in its document'''
        self.build({'docs/TEST.md': RADIATION,
                    'website/pages/index.md': '{{ section "docs/TEST.md" "Radiation > Clouds" }}\n'})
        self.assertEqual(self.headings(self.page()), [('h2', 'Clouds'), ('h3', 'Thin clouds')])

    def test_heading_left_out(self):
        page = self.include('Text.\n\n### Inner\n\nMore.', options='heading=no')
        self.assertEqual(self.headings(page), [('h2', 'Inner')])      # (it takes the place of the one left out)
        self.assertIn('Text.', page.text)

    def test_opening_text_alone(self):
        page = self.include('Text.\n\n### Inner\n\nMore.', options='subsections=no')
        self.assertEqual(self.headings(page), [('h2', 'Section')])
        self.assertIn('Text.', page.text)
        self.assertNotIn('More.', page.text)

    # ---- the glossary ----

    def test_glossary_term_carries_its_definition(self):
        self.build({'docs/GLOSSARY.md': '# Glossary\n\n### Sigma\n\nThe height.\n\n### Tau\n\nOther.\n',
                    'docs/TEST.md': '# Guide\n\n## Section\n\nWritten as [sigma](GLOSSARY.md#sigma).\n',
                    'website/pages/index.md': '{{ section "docs/TEST.md" "Section" }}\n'})
        html = (self.root/'website/site/index.html').read_text(encoding='utf-8')
        self.assertIn('<glossary-term term="sigma"><a href="documents/docs/glossary/#sigma">sigma</a></glossary-term>', html)
        self.assertIn('<template id="term-sigma"><strong>Sigma</strong>\n<p>The height.</p>', html)
        self.assertNotIn('term-tau', html)

    def test_wrap(self):
        page = self.include('The air has **about** 20 layers & a top.', options='wrap="20 layers" in="my-element"')
        element, = page.all('my-element')
        self.assertEqual(element.text, '20 layers')
        self.assertEqual(element.parent.text, 'The air has about 20 layers & a top.')
        # (only on the page that asks for it)
        self.assertEqual(self.page('documents/docs/test').all('my-element'), [])

    def test_wrap_of_an_absent_or_repeated_phrase_stops_the_build(self):
        for text in ('No such words.', '20 layers, always 20 layers.', '20 layers.\n\nAgain 20 layers.'):
            with self.subTest(text=text):
                message = self.build_error({
                    'docs/TEST.md': f'# Test\n\n## Section\n\n{text}\n',
                    'website/pages/index.md': '{{ section "docs/TEST.md" "Section" wrap="20 layers" in="my-element" }}\n'})
                self.assertIn('website/pages/index.md', message)
                self.assertIn('"20 layers"', message)

    # ---- Markdown as GitHub shows it ----

    def test_list_directly_after_a_paragraph(self):
        page = self.include('The parts:\n- one\n- two')
        items, = page.all('ul')
        self.assertEqual([item.text.strip() for item in items.all('li')], ['one', 'two'])
        self.assertIn('The parts:', [paragraph.text for paragraph in page.all('p')])

    def test_list_nested_by_two_spaces(self):
        page = self.include('- outer\n  - inner\n  - second\n- last')
        outer, inner = page.all('ul')
        self.assertEqual(inner.parent.tag, 'li')
        self.assertIs(inner.parent.parent, outer)
        self.assertEqual([item.text for item in inner.all('li')], ['inner', 'second'])

    # ---- custom elements ----

    def test_element_around_an_include(self):
        self.build({'docs/TEST.md': RADIATION, 'website/pages/index.md':
                    'Before.\n\n<my-element>\n\n{{ section "docs/TEST.md" "Radiation" }}\n\n</my-element>\n\nAfter.\n'})
        page = self.page()
        element, = page.all('my-element')
        self.assertEqual([part.tag for part in element.content if isinstance(part, Element)], ['section'])
        self.assertEqual(self.headings(element)[0], ('h2', 'Radiation'))
        self.assertIn('Gases absorb heat.', element.text)
        for outside in ('Before.', 'After.'):
            self.assertIn(outside, page.text)
            self.assertNotIn(outside, element.text)


if __name__ == '__main__':
    unittest.main()
