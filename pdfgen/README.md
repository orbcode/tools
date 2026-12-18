# pdfgen

`pdfgen.py` turns Markdown into a typeset PDF, with a title page, a table of contents,
running headers and footers, alerts, footnotes and Mermaid diagrams. It uses `pandoc` to
read the Markdown and `typst` to set the pages.

## Usage

```sh
./pdfgen.py notes.md                     # writes notes.pdf
./pdfgen.py docs/ -o manual.pdf          # each *.md in docs/ becomes a chapter
./pdfgen.py --help                       # all options
```

## Manual

The manual is in [`doc/`](doc/00-using-pdfgen.md). It is written in Markdown and is also a worked
example of `pdfgen`; the built copy is `doc/manual.pdf`. To rebuild it:

```sh
./pdfgen.py doc -o doc/manual.pdf
```
