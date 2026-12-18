# Markdown features

The input is GitHub-flavoured Markdown. This chapter shows each kind of content as it
comes out.

## Headings

Headings are numbered `1.`, `1.1.`, `1.1.1.` in the text and the contents. A heading whose text
starts with a dash is not numbered, and nor are the headings under it; the dash is not
shown:

```markdown
# -Introduction        → Introduction (no number)
## -Scope              → Scope (no number)
# Installation         → 1. Installation
## Requirements        → 1.1. Requirements
```

Links may use the heading's name with or without the dash: `#introduction` and
`#-introduction` both work. Markdown that numbers its own headings should be built with
`--no-number-sections`.

## Text

Paragraphs are justified. *Emphasis*, **strong**, ~~struck~~ and `inline code` work as on
GitHub, as do [external links](https://typst.app) and autolinks like <https://pandoc.org>.
A footnote goes at the foot of the page,[^foot] or into the margin with `--wide-margin`.

[^foot]: Like this one. Footnotes are written `[^name]` in the text and defined anywhere.

## Lists

1. Numbered lists take the accent colour.
2. They nest:
   - with bullets in the second colour,
   - and dashes below that.
3. Task lists are allowed:
   - [x] done
   - [ ] not yet

## Alerts

> [!NOTE]
> Useful information.

> [!TIP]
> Advice that helps.

> [!IMPORTANT]
> Something the reader must know.

> [!WARNING]
> Something that needs attention now.

> [!CAUTION]
> A risk of harm or loss.

An ordinary block quote is set in italics with a bar:

> Markdown is intended to be as easy-to-read and easy-to-write as is feasible.

## Code

```python
def greet(name: str) -> str:
    return f"Hello, {name}"
```

Code blocks are tinted and may reach into the wide margin when a line is long.

## Tables

Tables get a coloured heading row and alternating tints. When a table is too wide, pdfgen
picks column widths that make it as short as possible and lets long names in `code` break
after punctuation.

| Signal | Pin | Direction | Description |
|--------|-----|-----------|-------------|
| `SWDIO` | 2 | in/out | Serial Wire Debug data, shared with `TMS` on JTAG targets |
| `SWCLK` | 4 | out | Serial Wire Debug clock |
| `SWO` | 6 | in | Single Wire Output trace from the ITM |
| `nRESET` | 10 | out | Target reset, active low |

## Diagrams

A fenced block marked `mermaid` is drawn as a vector diagram, if Mermaid and a browser are
available, and cached in `~/.cache/pdfgen/mermaid`. One too wide for the page gets a page of
its own, turned on its side.

```mermaid
flowchart LR
    md[Markdown files] --> pandoc
    pandoc --> tree[Document tree]
    tree --> pdfgen[pdfgen rewrites links, alerts, images, diagrams]
    pdfgen --> typ[Typst source]
    typ --> typst
    typst --> pdf[PDF]
```

## Images

A local image on its own line is scaled to fit the page; its title becomes a caption:

```markdown
![Board layout](images/board.png "The board, top side")
```

Images that are not local files, or that do not exist, are left out with a warning.
