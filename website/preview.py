'''Adds the credit at the bottom of the preview that is published from this fork, and
writes the page to _site/index.html. Run it after "website.py bundle". Leave
this out when the website is published by the original project itself.

This script only uses Python's standard library.
'''
import html
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL = 'https://github.com/Planet-Factory/claude'
FORK = 'https://github.com/vaelum/claude-climate-model'

STYLE = '''footer.credit { font: .9rem/1.5 var(--plain); color: var(--quiet); background: var(--raised); border-top: 1px solid var(--line); padding: 1.6rem clamp(1rem, 4vw, 2.5rem) 2.5rem; }
.credit p { margin: 0 0 .5rem; max-width: 58rem; }
.credit summary { cursor: pointer; color: var(--accent); }
.credit pre { white-space: pre-wrap; font-size: .8rem; }
'''


def text(path):
    return html.escape((ROOT/path).read_text(encoding='utf-8').strip())


def replace_once(page, old, new):
    if page.count(old) != 1:
        raise ValueError(f'expected one {old!r}, found {page.count(old)}')
    return page.replace(old, new)


def main():
    page = (ROOT/'website/CLAuDE_website.html').read_text(encoding='utf-8')
    version = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, check=True,
                             capture_output=True, text=True).stdout.strip()
    footer = f'''<footer class="credit">
<p><strong>Original project:</strong> CLAuDE (CLimate Analysis using Digital Estimations), <a href="{ORIGINAL}">github.com/Planet-Factory/claude</a>. The model, and the documentation this draft is based on, are the work of its contributors. Copyright © 2022 Planet-Factory, <a href="{ORIGINAL}/blob/main/LICENSE">MIT License</a>.</p>
<p><strong>This website</strong> is an unofficial draft that hasn’t been reviewed yet, so expect mistakes. It is built from <a href="{FORK}/tree/website">vaelum’s fork</a> ({version}).</p>
<details><summary>Licence texts</summary>
<h4>CLAuDE</h4><pre>{text('LICENSE')}</pre>
<h4>STIX Two Math, the font of the formulas</h4><pre>{text('website/theme/fonts/OFL.txt')}</pre></details>
</footer>
'''
    index = '<script type="application/json" id="search-index">'
    page = replace_once(page, index, footer + index)
    start = page.index('</style>')
    page = page[:start] + STYLE + page[start:]
    # the contributing guide isn't at this place in the original repository yet
    page = page.replace(f'{ORIGINAL}/blob/main/CONTRIBUTING.md', f'{FORK}/blob/docs-rewrite/CONTRIBUTING.md')
    site = ROOT/'_site'
    site.mkdir(exist_ok=True)
    (site/'index.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    main()
