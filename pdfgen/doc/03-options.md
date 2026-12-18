# Options

## Input and output

| Option | Effect |
|--------|--------|
| `INPUT…` | Markdown files, or directories of them |
| `-o`, `--output FILE` | the PDF; a `.typ` name writes Typst source only |
| `--keep-typ` | leave the Typst source beside the PDF |
| `--keep-h1` | do not take the first file's lone level-1 heading as the title |
| `--base-url URL` | where links to local files outside the document point |
| `--mermaid auto\|off` | draw Mermaid diagrams, or leave them as code |

## Title page

| Option | Effect |
|--------|--------|
| `--title`, `--subtitle` | override the YAML block |
| `--author NAME` | may be repeated |
| `--date TEXT` | default today; `--date ""` for none |
| `--revision TEXT` | a line on the title page and footers; `git` for `git describe` |
| `--no-title-page` | start with the contents |

## Appearance

| Option | Effect |
|--------|--------|
| `--brand orbcode\|plain` | colours, fonts and logos |
| `--logo IMAGE` | replaces the brand's title-page logo and wordmark |
| `--accent`, `--accent2 #RRGGBB` | main and second colour |
| `--font`, `--heading-font`, `--mono-font` | fonts by family name |
| `--font-path DIR` | extra font directory for Typst; may be repeated |
| `--font-size PT` | body size, default 10 |
| `--paper NAME` | a Typst paper name: `a4`, `us-letter`, `a5`… |
| `--lang CODE` | language for hyphenation, default `en` |
| `--wide-margin` | wide left margin holding alerts and footnotes |
| `--no-number-sections` | do not number headings (by default they are `1.`, `1.1.`, …, except [those starting with a dash](04-markdown-features.md#headings)) |
| `--chapter-breaks`, `--no-chapter-breaks` | page break at each level-1 heading (default: on for more than one file) |
| `--no-toc`, `--toc-depth N` | contents page off, or its depth (default 3) |

## Design

| Option | Effect |
|--------|--------|
| `--dump-template` | print the built-in Typst design and stop |
| `--template FILE` | use an edited design instead |

> [!TIP]
> To see which font names Typst knows, run `typst fonts`. pdfgen picks the first font of
> the brand's list that Typst has.
