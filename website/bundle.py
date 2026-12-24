'''Joins the finished website into one HTML file that opens from the disk, in any
browser, without a web server. Used by website.py ("bundle").

Browsers don't let a file on the disk load other files as a website does, so all of
it goes inside: the style, the font, the images, the elements and the search index.
Each page becomes an <article>, and bundle.js shows one of them at a time. The address
of a page is #wind, and of a heading on it #wind:what-pushes-the-air. Without
JavaScript, all pages are shown one after the other, and the links still work.

This script only uses Python's standard library.
'''
import base64
import json
import mimetypes
import re
from html import escape, unescape
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

HERE = Path(__file__).resolve().parent
SCRIPT = HERE/'bundle.js'
HOME = 'home'
BASE = 'http://bundle/'         # stands for the website's address while its links are worked out

TEMPLATE = re.compile(r'<template id="(term-[^"]+)">.*?</template>\n?', re.S)
ATTRIBUTE = re.compile(r'(?<=\s)(id|href|src|action)="([^"]*)"')


def data_url(path):
    '''a file's contents, written as an address'''
    kind = {'.js': 'text/javascript', '.woff2': 'font/woff2'}.get(path.suffix) or mimetypes.guess_type(path.name)[0]
    return f'data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}'


def page_name(path):
    '''a page's name in the bundle, from its path in the website: wind/index.html -> wind'''
    return re.sub(r'(/?index)?\.html$', '', path) or HOME


class Bundle:
    def __init__(self, site):
        self.site = Path(site)
        self.pages = {page_name(path): path for path in
                      sorted(file.relative_to(self.site).as_posix() for file in self.site.rglob('*.html'))
                      if path != '404.html'}
        self.templates = {}     # the glossary's terms, which many pages carry: each is needed once
        self.linked = [HOME]    # the pages in the order in which they are first linked to

    def target(self, link, path):
        '''a link on the page at path, as it is written in the bundle'''
        address = urljoin(BASE + path, unescape(link))
        if not address.startswith(BASE):
            return link
        parts = urlsplit(address)
        file = unquote(parts.path).lstrip('/')
        name = page_name(file + 'index.html' if file.endswith('/') or not file else file)
        if name not in self.pages:
            raise ValueError(f'{path} links to {link}, which is not a page of the website')
        if name not in self.linked:
            self.linked.append(name)
        return escape(f'#{name}' + (f':{unquote(parts.fragment)}' if parts.fragment else ''))

    def article(self, name):
        path = self.pages[name]
        html = (self.site/path).read_text(encoding='utf-8')
        title = re.search(r'<title>(.*?)</title>', html, re.S)[1]
        body = re.search(r'<body>(.*)</body>', html, re.S)[1]
        body = re.sub(r'<script\b.*?</script>', '', body, flags=re.S).replace(' autofocus', '')

        def rewrite(match):
            attribute, value = match.groups()
            if attribute == 'id':
                # (the style and the script know the search page's parts by their ids)
                value = value if value.startswith('mkdocs-') else f'{name}:{value}'
            elif attribute == 'src':
                value = data_url(self.site/unquote(urlsplit(urljoin(BASE + path, unescape(value))).path).lstrip('/'))
            else:
                value = self.target(value, path)
            return f'{attribute}="{value}"'

        for template in TEMPLATE.finditer(body):
            if template[1] not in self.templates:
                inside = template[0].replace(f'id="{template[1]}"', '', 1)
                self.templates[template[1]] = ATTRIBUTE.sub(rewrite, inside).replace(
                    '<template', f'<template id="{template[1]}"', 1)
        body = ATTRIBUTE.sub(rewrite, TEMPLATE.sub('', body))
        return f'<article class="bundled" id="{name}" data-title="{title}">{body}</article>\n'

    def articles(self):
        '''all pages, each after the page that first links to it'''
        done = {}
        for name in self.linked:            # (the list grows while the pages are read)
            done[name] = self.article(name)
        for name in self.pages:
            if name not in done:
                done[name] = self.article(name)
        return ''.join(done.values())

    def style(self):
        css = (self.site/'style.css').read_text(encoding='utf-8')
        css = re.sub(r'url\(([^)]+)\)', lambda match: f'url({data_url(self.site/match[1])})', css)
        return css + '\n.scripted .bundled:not(.shown) { display: none; }\n'

    def modules(self):
        '''(the elements' import map, the script that loads them). Each module's contents stand
        in for its address. A module written that way can't import ./parts.js, only a name'''
        addresses = {}
        for file in sorted((self.site/'elements').glob('*.js')):
            code = file.read_text(encoding='utf-8')
            if file.name == 'all.js':
                start = code
                continue
            code = re.sub(r"(from\s+)'\./([\w-]+)\.js'", r"\1'\2'", code)
            if re.search(r"""(from|import)\s*\(?\s*['"`]\.""", code):
                raise ValueError(f"{file.name}: import other elements' files like this: import {{ make }} from './parts.js'")
            address = f'data:text/javascript;base64,{base64.b64encode(code.encode()).decode()}'
            addresses[f'./{file.name}'] = addresses[file.stem] = address
        return json.dumps({'imports': addresses}), start

    def search_index(self):
        entries = json.loads((self.site/'search/search_index.json').read_text(encoding='utf-8'))['docs']
        entries = [{'link': unescape(self.target(entry['location'], '')), 'title': entry['title'], 'text': entry['text']}
                   for entry in entries]
        return json.dumps(entries, ensure_ascii=False).replace('<', '\\u003c')

    def html(self):
        home = (self.site/'index.html').read_text(encoding='utf-8')
        description = re.search(r'<meta name="description"[^>]*>', home)[0]
        title = re.search(r'<title>(.*?)</title>', home, re.S)[1]
        articles = self.articles()
        imports, start = self.modules()
        return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
{description}
<meta name="color-scheme" content="light dark">
<style>
{self.style()}</style>
<script>document.documentElement.classList.add('scripted')</script>
<script type="importmap">{imports}</script>
</head>
<body>
{articles}{''.join(self.templates.values())}
<script type="application/json" id="search-index">{self.search_index()}</script>
<script>
{SCRIPT.read_text(encoding='utf-8')}</script>
<script type="module">
{start}</script>
</body>
</html>
'''


def bundle(site, file):
    '''writes the website in the folder site into one HTML file'''
    Path(file).write_text(Bundle(site).html(), encoding='utf-8')
