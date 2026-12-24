'''Builds the website's pages from sections of the documentation.

A page in pages/ is a Markdown file that names sections instead of copying them:

    {{ section "docs/HOW_IT_WORKS.md" "Vertical layers" }}

is replaced by everything under that heading, up to the next heading of the
same or a higher level. MkDocs loads this file as a hook (see mkdocs.yml) and
does the rest: the menu, the search and the live preview.

Where a title occurs twice in a file, name its parent too: "Radiation > Clouds".
A heading that is missing or ambiguous stops the build, so renaming a heading
can't silently empty a page. Options, after the title:

    level=3              the level of the section's first headings on the page (2 unless given)
    heading=no           leave the heading out, and show only what is under it
    subsections=no       only the text before the section's first subheading
    wrap="20 layers" in="my-element"
                         put the HTML element <my-element> around that phrase

Every document also gets a page of its own (documents/...), so each link in the
text leads somewhere. Links go to the page that shows the section, if there is
one, and otherwise to the document's own page; links to code go to GitHub.

Formulas are written in LaTeX, as GitHub shows them: $...$ in a line of text, or a
code block marked math. They become MathML, which browsers draw by themselves.
'''
import copy
import difflib
import posixpath
import re
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from urllib.parse import unquote

from latex2mathml.converter import convert
from markdown_it import MarkdownIt
from markdown_it.token import Token
from mkdocs.exceptions import PluginError
from mkdocs.structure.files import File
from mkdocs.structure.toc import get_toc
from mkdocs.utils import get_relative_url

GLOSSARY = 'docs/GLOSSARY.md'
# the documents that get a page of their own
DOCUMENTS = ('README.md', 'model/README.md', 'docs/**/*.md')

DIRECTIVE = re.compile(r'^\{\{\s*section\s+"([^"]+)"\s+"([^"]+)"(.*?)\}\}\s*$')
# (no space inside the $s, and no letter or digit after them, so that prices stay text)
INLINE_FORMULA = re.compile(r'\$(?!\s)([^$`]+)(?<!\s)\$(?!\w)')
OPTION = re.compile(r'\s*(\w+)=(?:"([^"]*)"|(\S+))')

markdown = MarkdownIt('commonmark', {'html': True}).enable(['table', 'strikethrough'])


def formula(latex, block):
    '''a formula in LaTeX as MathML. (latex2mathml passes on what it doesn't know, so its result is checked)'''
    latex = latex.strip()
    try:
        result = convert(latex, display='block' if block else 'inline')
        ElementTree.fromstring(result)
        understood = '\\' not in result and latex.count('{') == latex.count('}')
    except Exception:       # (it has many kinds of error, and no common one)
        understood = False
    if not understood:
        raise PluginError(f"can't read the formula: {latex}")
    return f'<div class="formula" tabindex="0">{result}</div>\n' if block else result


def render_fence(renderer, tokens, index, options, env):
    '''a code block, which is a formula if it is marked math'''
    if tokens[index].info.strip() == 'math':
        return formula(tokens[index].content, block=True)
    return type(renderer).fence(renderer, tokens, index, options, env)


def find_formula(state, silent):
    '''a formula in a line of text: $...$'''
    match = INLINE_FORMULA.match(state.src, state.pos)
    if not match:
        return False
    if not silent:
        state.push('formula', '', 0).content = match[1]
    state.pos = match.end()
    return True


markdown.inline.ruler.after('escape', 'formula', find_formula)
markdown.add_render_rule('formula', lambda renderer, tokens, index, *_: formula(tokens[index].content, block=False))
markdown.add_render_rule('fence', render_fence)


def plain_text(inline):
    '''the text of a heading, without its formatting'''
    return ''.join(child.content for child in inline.children if child.type in ('text', 'code_inline'))


def slugify(title):
    '''the anchor GitHub gives a heading'''
    return re.sub(r'[^\w\- ]', '', title.strip().lower()).replace(' ', '-')


class Heading:
    def __init__(self, level, title, slug, start):
        self.level, self.title, self.slug, self.start = level, title, slug, start
        self.end = None         # the token after the section's last
        self.parents = []       # the titles of the headings it is under


class Document:
    '''a Markdown file, parsed, with its headings'''

    def __init__(self, path, text):
        self.path = path        # from the repository's root, e.g. docs/GLOSSARY.md
        self.tokens = markdown.parse(text)
        self.headings = []
        used, open_headings = {}, []
        for index, token in enumerate(self.tokens):
            if token.type != 'heading_open' or token.level > 0:     # (level > 0: inside a quote or list)
                continue
            title = plain_text(self.tokens[index + 1])
            slug = slugify(title)
            count = used.get(slug, 0)
            used[slug] = count + 1
            heading = Heading(int(token.tag[1]), title, f'{slug}-{count}' if count else slug, index)
            while open_headings and open_headings[-1].level >= heading.level:
                open_headings.pop().end = index
            heading.parents = [parent.title for parent in open_headings]
            open_headings.append(heading)
            self.headings.append(heading)
        for heading in open_headings:
            heading.end = len(self.tokens)

    @property
    def title(self):
        return self.headings[0].title if self.headings else self.path

    def slugs(self):
        return {heading.slug for heading in self.headings}

    def find(self, name):
        '''the heading called name, or "Parent > name"; an error if there is none, or more than one'''
        *parents, title = [part.strip() for part in name.split(' > ')]
        found = [heading for heading in self.headings if heading.title == title
                 and all(parent in heading.parents for parent in parents)]
        if len(found) > 1 and parents:
            # (the parents named are those directly above it, rather than any it is under)
            nearest = [heading for heading in found if heading.parents[-len(parents):] == parents]
            found = nearest or found
        if len(found) == 1:
            return found[0]
        if found:
            choices = ', '.join(f'"{" > ".join(heading.parents[-1:] + [title])}"' for heading in found)
            raise PluginError(f'{self.path} has {len(found)} headings called "{name}". Name the parent too: {choices}')
        close = difflib.get_close_matches(title, [heading.title for heading in self.headings], n=3)
        hint = f' Did you mean: {", ".join(close)}?' if close else ''
        raise PluginError(f'{self.path} has no heading called "{name}".{hint}')

    def inside(self, heading):
        '''the headings of a section: its own, and those under it'''
        return [other for other in self.headings if heading.start <= other.start < heading.end]

    def shown(self, include):
        '''what an Include shows: its heading, its first and last tokens, and the headings between them'''
        heading = self.find(include.title)
        inside = self.inside(heading)
        start = heading.start if include.show_heading else heading.start + 3     # (a heading is three tokens)
        end = heading.end if include.show_subsections or len(inside) == 1 else inside[1].start
        return heading, start, end, [other for other in inside if start <= other.start < end]


class Include:
    '''a {{ section ... }} line'''

    def __init__(self, path, title, options):
        self.path, self.title = path, title
        given = {name: quoted or bare for name, quoted, bare in OPTION.findall(options)}
        unknown = set(given) - {'level', 'heading', 'subsections', 'wrap', 'in'}
        if unknown or OPTION.sub('', options).strip():
            raise PluginError(f'can\'t read the options "{options.strip()}" of the section "{title}"')
        if ('wrap' in given) != ('in' in given):
            raise PluginError(f'the section "{title}" needs both wrap="..." and in="...", or neither')
        level = given.get('level', '2')
        if level not in list('123456'):
            raise PluginError(f'the section "{title}" has level={level}, which must be a number from 1 to 6')
        self.level = int(level)
        self.show_heading = given.get('heading', 'yes') != 'no'
        self.show_subsections = given.get('subsections', 'yes') != 'no'
        self.phrase, self.element = given.get('wrap'), given.get('in')


def split_page(text):
    '''a page's Markdown as a list of pieces: text, and Includes. Lines inside code blocks are left alone'''
    code = set()
    for token in markdown.parse(text):
        if token.type in ('fence', 'code_block'):
            code.update(range(*token.map))
    pieces, lines = [], []
    for number, line in enumerate(text.split('\n')):
        match = DIRECTIVE.match(line) if number not in code else None
        if match:
            pieces += ['\n'.join(lines), Include(*match.groups())]
            lines = []
        elif number not in code and line.lstrip().startswith('{{'):
            raise PluginError(f'can\'t read this line: {line.strip()}')
        else:
            lines.append(line)
    return pieces + ['\n'.join(lines)]


def wrap_phrase(tokens, phrase, element):
    '''puts <element> around a phrase, which must occur exactly once in the text'''
    places = [(token, index) for token in tokens if token.type == 'inline'
              for index, child in enumerate(token.children) if child.type == 'text' and phrase in child.content]
    if len(places) != 1 or places[0][0].children[places[0][1]].content.count(phrase) != 1:
        raise PluginError(f'the phrase "{phrase}" must occur exactly once in the section, inside one piece of plain text')
    token, index = places[0]
    before, after = token.children[index].content.split(phrase)

    def piece(kind, content):
        new = Token(kind, '', 0)
        new.content = content
        return new
    token.children[index:index + 1] = [piece('text', before), piece('html_inline', f'<{element}>'), piece('text', phrase),
                                       piece('html_inline', f'</{element}>'), piece('text', after)]


class Site:
    '''which page shows which section, and how each link is written'''

    def __init__(self, root, repo_url):
        self.root, self.repo_url = Path(root), repo_url.rstrip('/')
        self.documents = {}         # path -> Document
        self.pages = {}             # a page's path from the repository's root -> its MkDocs File
        self.own_pages = {}         # a document's path -> the File of its own page
        self.covers = {}            # a document's path -> the page that stands for it as a whole
        self.shown = {}             # (document's path, anchor) -> the pages that show that section
        self.images = {}            # an image's path -> its File
        self.anchors = {}           # a page's path -> the anchors on it, its own and its sections'

    def document(self, path):
        if path not in self.documents:
            file = self.root/path
            if not file.is_file():
                raise PluginError(f'there is no file {path}')
            text = file.read_text(encoding='utf-8')
            if path in self.pages:
                text = split_front_matter(text)[1]
            self.documents[path] = Document(path, text)
        return self.documents[path]

    def locate(self, path, anchor, page):
        '''the File that shows a document, or one of its sections: the page the link is on, if it does'''
        if path in self.pages:
            return self.pages[path]
        cover = self.covers.get(path)
        if not anchor:
            return cover or self.own_pages.get(path)
        showing = self.shown.get((path, anchor), [])
        if page in showing:
            return page
        if cover in showing:
            return cover
        return showing[0] if showing else self.own_pages.get(path)

    def image(self, source, link, page):
        '''the address of an image shown in the document or page at path source'''
        address = self.resolve(source, link, page)[0]
        if address.startswith(self.repo_url):
            raise PluginError(f'{source} shows {link}, but images must be in docs/')
        return address

    def resolve(self, source, link, page):
        '''a link in the document or page at path source, as it is written on the page (a File).
        Also gives the glossary's term, if that is what it links to'''
        if re.match(r'[a-z][a-z0-9+.-]*:', link, re.I) or link.startswith('//'):
            return link, None
        target, _, anchor = unquote(link).partition('#')
        if target.startswith('/'):
            path = posixpath.normpath(target.lstrip('/'))
        else:
            path = posixpath.normpath(posixpath.join(posixpath.dirname(source), target)) if target else source
        if path.startswith('..') or not (self.root/path).exists():
            raise PluginError(f'{source} links to {link}, which does not exist')
        if path in self.images:
            return get_relative_url(self.images[path].url, page.url), None
        if path.endswith('.md'):
            if anchor and anchor not in (self.anchors.get(path) or self.document(path).slugs()):
                raise PluginError(f'{source} links to {link}, but {path} has no such heading')
            if not target and self.own_pages.get(path) is page:
                return f'#{anchor}', None
            file = self.locate(path, anchor, page)
            if file is not None:
                url = get_relative_url(file.url, page.url) if file is not page else ''
                term = anchor if path == GLOSSARY and anchor and file is not page else None
                return (url + (f'#{anchor}' if anchor else '')) or './', term
        kind = 'tree' if (self.root/path).is_dir() else 'blob'
        return f'{self.repo_url}/{kind}/main/{path}' + (f'#{anchor}' if anchor else ''), None


class PageBuilder:
    '''turns one page's pieces into HTML'''

    def __init__(self, site, file):
        self.site, self.file = site, file
        self.headings = []          # (level, title, id), for the page's table of contents
        self.terms = {}             # the glossary's terms the page links to
        self.collect_terms = True

    def render(self, tokens, document, first=0, shift=0):
        '''the HTML of some of a document's tokens, from number first on, with their headings shift levels lower'''
        tokens = copy.deepcopy(tokens)
        starts = {heading.start: heading for heading in document.headings}
        for index, token in enumerate(tokens):
            if token.type == 'heading_open' and first + index in starts:
                heading = starts[first + index]
                level = min(6, max(1, heading.level + shift))
                token.tag = tokens[index + 2].tag = f'h{level}'
                token.attrSet('id', heading.slug)
                if any(slug == heading.slug for _, _, slug in self.headings):
                    raise PluginError(f'two headings on the page have the anchor #{heading.slug}')
                self.headings.append((level, heading.title, heading.slug))
            elif token.type == 'inline':
                self.write_links(token, document.path)
        return markdown.renderer.render(tokens, markdown.options, {})

    def write_links(self, inline, source):
        children, closing = [], []
        for child in inline.children:
            if child.type == 'link_open':
                url, term = self.site.resolve(source, child.attrGet('href'), self.file)
                child.attrSet('href', url)
                term = term if self.collect_terms else None
                closing.append(term)
                if term:
                    self.terms[term] = None
                    children.append(self.html(f'<glossary-term term="{term}">'))
                children.append(child)
                continue
            if child.type == 'image':
                child.attrSet('src', self.site.image(source, child.attrGet('src'), self.file))
            children.append(child)
            if child.type == 'link_close' and closing.pop():
                children.append(self.html('</glossary-term>'))
        inline.children = children

    @staticmethod
    def html(content):
        token = Token('html_inline', '', 0)
        token.content = content
        return token

    def section(self, include):
        document = self.site.document(include.path)
        heading, start, end, _ = document.shown(include)
        tokens = document.tokens[start:end]
        if include.phrase:
            tokens = copy.deepcopy(tokens)
            wrap_phrase(tokens, include.phrase, include.element)
        body = self.render(tokens, document, start, include.level - heading.level - (not include.show_heading))
        own_page = self.site.own_pages.get(include.path)
        source = ''
        if own_page is not None:
            url = get_relative_url(own_page.url, self.file.url)
            source = f'<p class="source"><a href="{url}#{heading.slug}">From {include.path}</a></p>\n'
        return f'<section class="from-docs">\n{body}{source}</section>\n'

    def definitions(self):
        '''the glossary's text for each term the page links to, for <glossary-term> to show'''
        if not self.terms:
            return ''
        document = self.site.document(GLOSSARY)
        self.collect_terms = False
        out = []
        for term in self.terms:
            heading = next(heading for heading in document.headings if heading.slug == term)
            tokens = copy.deepcopy(document.tokens[heading.start + 3:heading.end])
            for token in tokens:
                if token.type == 'inline':
                    self.write_links(token, document.path)
            body = markdown.renderer.render(tokens, markdown.options, {})
            out.append(f'<template id="term-{term}"><strong>{heading.title}</strong>\n{body}</template>\n')
        return ''.join(out)


def split_front_matter(text):
    '''(the settings at the top of a page, the rest)'''
    match = re.match(r'---\n(.*?)\n---\n', text, re.S)
    return (match[1], text[match.end():]) if match else ('', text)


# ---- the MkDocs events ----

site = None
built = {}      # a page's src_uri -> its (html, headings)


def on_files(files, config):
    '''gives every document a page, and works out which page shows which section'''
    global site
    pages_folder = Path(config.docs_dir).resolve()
    root = Path(config.config_file_path).resolve().parent.parent
    site = Site(root, config.repo_url)
    built.clear()
    # (addresses are lower case, whatever the files are called)
    for file in files.documentation_pages():
        file.dest_uri = file.dest_uri.lower().replace('_', '-')
        site.pages[(pages_folder/file.src_uri).relative_to(root).as_posix()] = file
    for pattern in DOCUMENTS:
        for path in sorted(root.glob(pattern)):
            name = path.relative_to(root).as_posix()
            file = File.generated(config, f'documents/{name}', abs_src_path=str(path))
            if name.endswith('README.md'):
                folder = posixpath.dirname(name)
                file.dest_uri = posixpath.join('documents', folder, 'index.html').lower()
            else:
                file.dest_uri = file.dest_uri.lower().replace('_', '-')
            files.append(file)
            site.own_pages[name] = file
    for path in sorted(root.glob('docs/**/*')):
        if path.suffix.lower() in ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp'):
            name = path.relative_to(root).as_posix()
            file = File.generated(config, f'images/{name}', abs_src_path=str(path))
            files.append(file)
            site.images[name] = file
    for path, file in site.pages.items():
        front, text = split_front_matter((root/path).read_text(encoding='utf-8'))
        for name in re.findall(r'(?m)^covers:\s*(\S+)', front):
            site.document(name)
            site.covers[name] = file
        with_page(path, lambda: note_sections(path, text, file))
    return files


def note_sections(path, text, file):
    anchors = site.anchors[path] = set()
    for piece in split_page(text):
        if not isinstance(piece, Include):
            anchors |= Document(path, piece).slugs()
        else:
            document = site.document(piece.path)
            for heading in document.shown(piece)[3]:
                site.shown.setdefault((piece.path, heading.slug), []).append(file)
                anchors.add(heading.slug)


def with_page(path, build):
    '''runs build(), and names the page in any error'''
    try:
        return build()
    except PluginError as error:
        raise PluginError(f'{path}: {error}') from None


def on_page_markdown(text, page, config, files):
    name = next((name for name, file in site.own_pages.items() if file is page.file), None)
    path = name or next(path for path, file in site.pages.items() if file is page.file)

    def build():
        builder = PageBuilder(site, page.file)
        parts = []
        if name:
            document = site.document(name)
            parts.append(builder.render(document.tokens, document))
        else:
            for piece in split_page(text):
                if isinstance(piece, Include):
                    parts.append(builder.section(piece))
                else:
                    document = Document(path, piece)
                    parts.append(builder.render(document.tokens, document))
        return ''.join(parts) + builder.definitions(), builder.headings
    built[page.file.src_uri] = with_page(path, build)
    page.meta.setdefault('document', name)
    headings = built[page.file.src_uri][1]
    # (MkDocs takes the page's title from this; the page itself is ready)
    return f'# {headings[0][1]}' if headings else ''


def on_page_content(html, page, config, files):
    html, headings = built[page.file.src_uri]
    page.toc = get_toc(nest(headings))
    return html


def nest(headings):
    '''the headings as the tree MkDocs' table of contents and search want'''
    tree, stack = [], []
    for level, title, slug in headings:
        entry = {'level': level, 'id': slug, 'name': title, 'children': []}
        while stack and stack[-1]['level'] >= level:
            stack.pop()
        (stack[-1]['children'] if stack else tree).append(entry)
        stack.append(entry)
    return tree
