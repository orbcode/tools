# Use cases

## A single note or report

```sh
pdfgen report.md --author "A. N. Other" --revision "Draft 2"
```

If `report.md` opens with `# Quarterly report` and has no other level-1 heading, that
heading becomes the title and every `##` becomes a chapter-level heading. To keep the
heading in the text instead, add `--keep-h1` and give the title with `--title`.

## A manual from a directory of chapters

```sh
pdfgen docs/design -o design-manual.pdf
```

Every `*.md` in the directory is a chapter, in name order, with `README.md` or `index.md`
first. Name the rest `01-…`, `02-…` to fix the order. Each level-1 heading starts a new
page. Links between the files, such as [this one back to the options](03-options.md#appearance),
become links inside the PDF.

## Named files in a chosen order

```sh
pdfgen intro.md install.md faq.md --title "Product guide"
```

Only the first file's YAML block is read; the command line overrides it.

## Stamping the version from git

```sh
pdfgen docs -o manual.pdf --revision git
```

`--revision git` runs `git describe --always --dirty --tags` in the first file's directory
and puts the answer on the title page and in every footer, so a printed copy says exactly
which source it came from.

## A design review with margin notes

```sh
pdfgen proposal.md --wide-margin
```

The page gets a wide left margin. Alerts sit in it beside the text that follows them, and
footnotes become numbered side notes beside the line that cites them. This suits documents
that people annotate or read closely.

> [!WARNING]
> Nothing moves one margin note out of the way of another. Two long notes close together
> can overlap: move one, or shorten it.

## Documentation that links back to a repository

```sh
cd repo
pdfgen docs -o docs.pdf --base-url https://github.com/example/repo/blob/main
```

A link to a local file that is not part of the PDF, such as `../src/main.c`, normally loses
its link and keeps its text. With `--base-url` it points to that file under the URL, which
stands for the current directory.

## Unbranded or house-styled output

```sh
pdfgen notes.md --brand plain                              # blue and orange, no logos
pdfgen notes.md --brand plain --accent "#2d5016" --accent2 "#c9a227"
pdfgen notes.md --logo client-logo.png                     # another logo on the title page
```

## Short handouts

```sh
pdfgen handout.md --no-title-page --no-toc --paper us-letter
```

## Changing the page design itself

```sh
pdfgen --dump-template > mydesign.typ
# edit mydesign.typ
pdfgen notes.md --template mydesign.typ
```

The template defines `conf`, which wraps the document, and the helpers the generated text
calls: `callout`, `margin-callout`, `sidenote`, `diagram` and `wide-diagram`. Keep their
names and parameters.
