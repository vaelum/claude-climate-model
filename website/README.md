# The website

This folder builds a website from the documentation in [`docs/`](../docs). The Markdown files there stay the only source of the text: a page here says which of their sections to show, and adds what only a website can, such as interactive drawings.

## See it on your computer

In the main folder, run:

```
python website/website.py
```

It opens the website in your browser, and updates it when you save a page, a document or a part of the theme. Press Ctrl+C to stop it. (If your computer doesn't know `python`, try `python3`.)

The first time, it makes a virtual environment in `website/venv/` and installs the packages in `requirements.txt` there, which needs an internet connection.

## Build the files for a web server

```
python website/website.py build
```

This writes the finished website to `website/site/`. Copy everything in that folder to any web server; it needs no Python there, and works in a subfolder too. Opening these files directly from the disk doesn't work: browsers then block the search and the interactive parts. For that, make a single file.

## Make a single file

```
python website/website.py bundle
```

This writes the whole website, with its drawings, images and search, into `website/CLAuDE_website.html`. It opens in any recent browser with a double-click, without a web server or the internet, so it is easy to pass on.

## Publish it

On GitHub, the workflow [`website.yml`](../.github/workflows/website.yml) makes this single file on every push to `main` and publishes it on GitHub Pages. If a page can't be built or a test fails, the published website stays as it was. The comment at the top of the workflow says what to set up in another copy of the repository.

## Add a page

1. Write a Markdown file in `pages/`, with a title and a sentence or two of introduction.
2. Name the sections to show, each on its own line:

   ```
   # Rain and clouds

   Why air rises, and what happens to the water in it.

   {{ section "docs/HOW_IT_WORKS.md" "Water" }}
   ```

3. Add the page to the menu, under `nav` in `mkdocs.yml`.

A section is everything under a heading, up to the next heading of the same or a higher level. If a title occurs twice in a file, name its parent too: `"The grid > Pixels"`. If there is no such heading, the build stops and says so. When you rename a heading in `docs/`, build the site to find the pages that show it.

Don't copy text from the documents. If a section doesn't read well on its own, improve it in its document.

Formulas are written in LaTeX, in the documents and on pages alike: `$x^2$` in a line of text, or a code block marked `math`. GitHub shows them as maths too. The website turns them into MathML, which browsers draw by themselves. A formula it can't read stops the build; `split` works for several lines, `aligned` doesn't.

These options can follow the title:

| Option | What it does |
|---|---|
| `level=3` | Sets the level of the section's first headings on the page; 2 unless given |
| `heading=no` | Leaves the heading out, and shows what is under it |
| `subsections=no` | Shows only the text before the first subheading |
| `wrap="20 layers" in="my-element"` | Puts the element `<my-element>` around that phrase, which must occur once |

A page can stand for a whole document. Begin it with these lines, and links to that document lead to the page:

```
---
covers: docs/GLOSSARY.md
---
```

Every document also gets a plain page of its own, so that all links lead somewhere.

## Add an interactive element

An element wraps around a section. Leave blank lines between them:

```
<sigma-layers>

{{ section "docs/HOW_IT_WORKS.md" "Vertical layers" }}

</sigma-layers>
```

1. Choose a name with a hyphen, and write `theme/elements/<name>.js`. `sigma-layers.js` is a good one to start from.
2. Add the name to the list in `theme/elements/all.js`.
3. Put it around a section in a page.

`theme/elements/parts.js` has the shared parts: a slider, a frame for the drawing, and the sentence under it. An element should:

- **leave the text as it is,** so that the page still reads well without JavaScript;
- **use the model's own formulas,** and name the function each one comes from;
- **work with a mouse, the keyboard and touch,** on a screen 320 pixels wide;
- **say in words what the drawing shows,** for people who can't see it or don't know how to read it;
- **use the colours in `theme/style.css`,** which change between light and dark;
- **load nothing from other sites.**

Words that link to the glossary become `<glossary-term>` elements by themselves, and show their meaning when clicked.

## What is where

| | |
|---|---|
| `pages/` | The pages |
| `website.py` | Shows or builds the website, and sets up what that needs |
| `mkdocs.yml` | The menu and settings, for [MkDocs](https://www.mkdocs.org) |
| `bundle.py`, `bundle.js` | Join the website into a single file, and show its pages there |
| `docs_sections.py` | Puts the sections into the pages |
| `test_docs_sections.py` | Its tests: `website/venv/bin/python website/test_docs_sections.py`, after `website.py` has run once |
| `test_bundle.py` | The tests of `bundle.py`: `python website/test_bundle.py` |
| `theme/` | The page template, the style and the elements |
| `theme/fonts/` | STIX Two Math, the font of the formulas, and its licence ([SIL Open Font License](theme/fonts/OFL.txt)) |
