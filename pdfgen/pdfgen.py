#!/usr/bin/env python3
"""Turns Markdown into a typeset PDF with Typst: a title page, a table of contents, running
headers and footers, and the Markdown's own structure for the rest.

    pdfgen notes.md                        # notes.pdf beside it
    pdfgen docs/design -o manual.pdf       # a directory: its *.md as chapters
    pdfgen a.md b.md --title "Both" --author "A. N. Other" --revision git
    pdfgen notes.md -o notes.typ           # the Typst source only

Needs `pandoc` (it reads the Markdown) and `typst` (it sets the pages) on the PATH. Mermaid
diagrams are drawn with the `mermaid` command (the npm package's, from version 13) if it is
on the PATH, or through `npx` if that is, and need Chromium or Chrome as well; without those
they stay as code.

What it does with the input:

- GitHub-flavoured Markdown, with a YAML block at the top of the first file if there is one
  (`title`, `subtitle`, `author`, `date`, `revision`). The command line overrides the block.
- If the first file opens with its only level-1 heading, that heading is the document's
  title and the file's other headings move up a level. `--keep-h1` turns this off.
- A directory gives its `*.md` in name order, `README.md` or `index.md` first.
- Links between the files given become links inside the PDF. Links to other local files
  have nowhere to go: their text is kept and the link dropped, or with `--base-url` they
  point under that URL.
- Level-1 headings start a page when there is more than one file (`--chapter-breaks`,
  `--no-chapter-breaks`).
- GitHub's alerts (`> [!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, `[!CAUTION]`) are
  coloured boxes in the text, and footnotes (`[^1]`) go to the foot of the page.
- Headings are numbered 1., 1.1., 1.1.1., except one whose text starts with a dash:
  `# -Introduction` is set as "Introduction", without a number, and so are the headings
  under it. `--no-number-sections` numbers none.
- `--wide-margin` gives the page a wide left margin and puts both of those in it: an alert
  beside the text that follows it, a footnote as a numbered note beside the line that cites
  it. Nothing moves a note out of the way of another, so two close together and long can
  overlap.

The page design is the Typst in TEMPLATE below. `--dump-template` writes it out, and
`--template FILE` uses an edited copy in its place.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

INPUT_FORMAT = "gfm+yaml_metadata_block+alerts"
ALERTS = ("note", "tip", "important", "warning", "caution")
FIRST_NAMES = ("readme.md", "index.md")

# A brand is the colours, fonts and pictures of the design. Fonts are in order of preference:
# the first that Typst can find is used, and the last of each is one that Typst carries.
# Pictures are files in ASSETS: `logo` heads the title page, with the `wordmark` (text) under
# it, and `mark` goes in the running header.
ASSETS = os.path.join(os.path.dirname(os.path.realpath(__file__)), "doc", "images")
BRANDS = {
    # Orbcode: black and the roundel's yellow, and the sans of the wordmark.
    "orbcode": {
        "accent": "#000000",
        "accent2": "#fee400",
        "text": ("Liberation Sans", "Arimo", "Arial", "Helvetica", "Libertinus Serif"),
        "mono": ("DejaVu Sans Mono",),
        "logo": "roundel-colour.png",
        "wordmark": "OrbCode",
        "mark": "roundel-transparent.png",
    },
    "plain": {
        "accent": "#14507a",
        "accent2": "#e8833a",
        "text": ("Inter", "Source Sans 3", "IBM Plex Sans", "Lato", "Fira Sans", "Open Sans",
                 "Noto Sans", "Libertinus Serif"),
        "mono": ("JetBrains Mono", "Fira Code", "Source Code Pro", "IBM Plex Mono",
                 "Noto Sans Mono", "DejaVu Sans Mono"),
    },
}

# Bump when the way diagrams are drawn changes, so that cached ones are redrawn.
MERMAID_CACHE_VERSION = "2"

TEMPLATE = r"""
// The page design of pdfgen. `conf` wraps the document; the others are called from the
// text that pandoc writes.

#let horizontalrule = line(length: 100%, stroke: 0.5pt + luma(170))

// The document's two colours, for the functions outside `conf`, which sets them.
// `extra` is how far left of the text something wide may start.
#let theme = state("pdfgen-theme", (accent: rgb("#14507a"), second: rgb("#e8833a"), extra: 0mm))

// An image no larger than its natural size (times `scale`) and no larger than the space.
// One too wide for the text's column takes what it needs of the margin's, if `grow`.
#let diagram(path, scale: 1, grow: true) = context {
  let extra = if grow { theme.get().extra } else { 0mm }
  layout(space => {
    let natural = measure(image(path))
    let w = natural.width * scale
    let h = natural.height * scale
    let more = calc.max(0pt, calc.min(w - space.width, extra))
    let fit = calc.min(1, (space.width + more) / w, space.height / h)
    pad(left: -more, align(center, image(path, width: w * fit)))
  })
}

// A diagram too wide for an upright page, on a page of its own turned on its side.
#let wide-diagram(path, scale: 1) = page(
  flipped: true,
  margin: 14mm,
  header: none,
  footer: none,
  align(center + horizon, diagram(path, scale: scale, grow: false)),
)

// The wide margin, on the left. Notes sit in a column `margin-width` wide that starts
// `margin-edge` from the edge of the paper and ends `margin-gap` short of the text.
#let margin-edge = 14mm
#let margin-width = 46mm
#let margin-gap = 7mm
#let margin-all = margin-edge + margin-width + margin-gap

#let margin-text(body) = block(width: margin-width, {
  set align(left)
  set text(size: 0.8em)
  set par(justify: false, leading: 0.5em, spacing: 0.7em)
  body
})

// A note in the margin beside what follows it, for use between paragraphs.
#let margin-block(body) = place(left, dx: -(margin-gap + margin-width), margin-text(body))

// A note in the margin beside the line it is called from, for use inside a paragraph.
#let margin-inline(body) = box(width: 0pt, context {
  let x = here().position().x
  place(left + top, dx: margin-edge - x, dy: -0.7em, margin-text(body))
})

// A numbered note in the margin, in place of a footnote.
#let sidenote-number = counter("sidenote")
#let sidenote(body) = {
  sidenote-number.step()
  context {
    let n = text(fill: theme.get().accent, weight: "bold", super(sidenote-number.display()))
    n
    margin-inline(block(
      width: 100%,
      stroke: (top: 1.5pt + theme.get().second),
      inset: (top: 4pt),
      [#n #body],
    ))
  }
}

#let callout-kinds = (
  note: ("Note", rgb("#1f6feb")),
  tip: ("Tip", rgb("#1a7f37")),
  important: ("Important", rgb("#8250df")),
  warning: ("Warning", rgb("#b06a00")),
  caution: ("Caution", rgb("#cf222e")),
)

// A callout in the text, for pages without the wide margin.
#let callout(kind: "note", body) = {
  let (name, colour) = callout-kinds.at(kind, default: callout-kinds.note)
  block(
    width: 100%,
    fill: colour.lighten(90%),
    stroke: (left: 3pt + colour),
    inset: (left: 10pt, right: 8pt, top: 8pt, bottom: 8pt),
    {
      block(below: 0.6em, text(weight: "bold", fill: colour, tracking: 0.06em, upper(name)))
      body
    },
  )
}

// A callout in the margin.
#let margin-callout(kind: "note", body) = margin-block(callout(kind: kind, body))

#let conf(
  title: "",
  subtitle: none,
  authors: (),
  date: none,
  revision: none,
  logo: none,
  wordmark: none,
  mark: none,
  paper: "a4",
  lang: "en",
  font: "Libertinus Serif",
  sans: "Libertinus Serif",
  mono: "DejaVu Sans Mono",
  size: 10pt,
  accent: rgb("#14507a"),
  second: rgb("#e8833a"),
  title-page: true,
  toc: true,
  toc-depth: 3,
  section-numbering: none,
  chapter-breaks: true,
  wide-margin: true,
  body,
) = {
  set document(title: title, author: authors)
  set page(paper: paper, margin: if wide-margin {
    (left: margin-all, right: 20mm, top: 28mm, bottom: 26mm)
  } else {
    (x: 25mm, top: 28mm, bottom: 26mm)
  })
  set text(font: font, size: size, lang: lang, fill: luma(30))
  // Between paragraphs, half a line more than between lines: a line is about 1.4em from
  // one baseline to the next.
  set par(justify: true, leading: 0.7em, spacing: 1.4em)

  let ink = accent.darken(30%)
  let tint = accent.lighten(92%)
  let quiet = luma(95)
  // Black or white, whichever shows on the colour.
  let on(colour) = if luma(colour).components().at(0) > 55% { black } else { white }
  // What may use the margin's column as well as the text's starts this far to the left.
  let extra = if wide-margin { margin-gap + margin-width } else { 0mm }
  let set-theme = theme.update((accent: accent, second: second, extra: extra))
  let outdent(body) = pad(left: -extra, body)
  // The same, but only by as much as the thing is too wide for the text's column.
  let widen(inset: 0pt, it, wrap) = if wide-margin {
    layout(space => {
      let over = measure(it).width + inset - space.width
      pad(left: -calc.max(0pt, calc.min(over, extra)), wrap)
    })
  } else {
    wrap
  }

  // Headings. A level-1 heading starts at the margin's edge under a bar.
  set heading(numbering: section-numbering)
  show heading: set text(font: sans, fill: accent, weight: "bold")
  show heading: set block(above: 1.7em, below: 0.85em)
  show heading.where(level: 1): set text(size: size * 2.3, weight: "black")
  show heading.where(level: 2): set text(size: size * 1.45)
  show heading.where(level: 3): set text(size: size * 1.15, fill: ink)
  show heading.where(level: 1): it => {
    if chapter-breaks and it.outlined { pagebreak(weak: true) }
    block(above: 2.6em, below: 1.5em, sticky: true, outdent({
      // The heading in a block of its own, where its space above does not count.
      block(below: 4mm, rect(width: 18mm, height: 3.5pt, fill: second))
      block(above: 4mm, it)
    }))
  }

  // Code.
  show raw: set text(font: mono)
  show raw.where(block: false): set text(fill: ink, size: 1.1em)
  show raw.where(block: true): set text(size: size * 0.8)
  show raw.where(block: true): set par(justify: false)
  show raw.where(block: true): it => widen(inset: 20pt, it, block(
    width: 100%,
    fill: tint,
    stroke: (left: 2.5pt + second),
    inset: (left: 10pt, right: 8pt, top: 8pt, bottom: 8pt),
    it,
  ))

  // Tables: a heading row in the accent, alternate rows tinted, and leave to break.
  set table(
    inset: (x: 7pt, y: 5.5pt),
    stroke: none,
    fill: (x, y) => if y == 0 { second } else if calc.even(y) { tint },
  )
  set table.hline(stroke: 0pt)
  show table: set text(font: sans)
  show table: set par(justify: false)
  // Long names in a cell may break after their punctuation, not run out of the table.
  show table: it => {
    show raw.where(block: false): name => {
      show regex("::|[_./,=]"): mark => mark + sym.zws
      name
    }
    it
  }
  show table.cell.where(y: 0): it => {
    set text(fill: on(second), weight: "bold")
    show raw: set text(fill: on(second))
    it
  }
  // Column widths. A table whose cells fit on a line each keeps Typst's widths. One that
  // has to wrap gets widths that make it as short as it can be: each column starts at
  // its longest word, and the width left over goes
  // a step at a time to whichever column then takes most off the table's height.
  // The rule also sets the size of a table's text.
  // What a cell is made of, in order, with `none` wherever a line may break.
  let between(parts) = parts.map(p => (p, none)).flatten().slice(0, -1)
  let pieces(it) = {
    if type(it) == str { between(it.split(regex("\s+"))).filter(w => w != "") }
    else if it == none { () }
    else if it.func() == raw {
      let parts = it.text.matches(regex("[^_./,=:\s]*(::|[_./,=])*")).map(m => m.text).filter(w => w != "")
      if parts.len() == 0 { () } else { between(parts.map(w => raw(w))) }
    }
    else if it.has("text") { pieces(it.text) }
    else if it.has("children") { it.children.map(pieces).flatten() }
    else if it.has("body") {
      let inner = pieces(it.body)
      if it.func() == strong { inner.map(p => if p == none { none } else { strong(p) }) } else { inner }
    }
    else if it.has("child") { pieces(it.child) }
    else if it.func() in (linebreak, parbreak) or repr(it.func()) == "space" { (none,) }
    else { (it,) }
  }
  // The widths of its words: the pieces between one break and the next, set together.
  let words(it) = pieces(it).split(none).filter(w => w.len() > 0).map(w => measure(w.join()).width.pt())
  show table: it => {
    let n = it.columns.len()
    // A table that has its widths already, which is also what this rule makes.
    if it.columns.any(c => c != auto) { return it }
    set text(size: size * 0.88)
    if n < 2 { return it }
    // The rows, as the contents of their cells.
    let rows = ()
    let plain = true
    for (head, children) in it.children.filter(c => c.func() == table.header).map(c => (true, c.children)) + ((false, it.children),) {
      let cells = children.filter(c => c.func() not in (table.header, table.footer, table.hline, table.vline))
      if cells.any(c => c.func() == table.cell and (c.at("colspan", default: 1) != 1 or c.at("rowspan", default: 1) != 1)) or calc.rem(cells.len(), n) != 0 { plain = false }
      let bodies = cells.map(c => if c.func() == table.cell { c.body } else { c }).map(c => if head { strong(c) } else { c })
      rows += bodies.chunks(n)
    }
    if not plain or rows.len() == 0 { return it }
    set par(justify: false)
    layout(space => {
      let gap = 14pt  // a cell's inset, left and right
      let room = space.width - n * gap
      if space.width.pt().is-infinite() or room <= 0pt { return it }
      let natural = rows.map(r => r.map(c => measure(c).width.pt()))
      let widest = range(n).map(j => calc.max(..natural.map(r => r.at(j))))
      let room = room.pt()
      if widest.sum() <= room { return it }
      let w = range(n).map(j => calc.min(widest.at(j), calc.max(1.0,
        ..rows.map(r => calc.max(0.0, ..words(r.at(j)))))))
      // Where the longest words leave little or no room, the table's text is made
      // smaller, though not below about three quarters.
      let scale = calc.max(0.78, calc.min(1.0, 0.85 * room / w.sum()))
      natural = natural.map(r => r.map(x => x * scale))
      widest = widest.map(x => x * scale)
      w = w.map(x => x * scale)
      if w.sum() > room { w = w.map(x => x * room / w.sum()) }
      // How many lines each row takes with these widths, and a little for every line that
      // a cell wraps to, so that a short cell beside a long one is not wrapped for nothing.
      let height(w) = natural.map(r => {
        let lines = range(n).map(j => calc.max(1.0, r.at(j) / w.at(j)))
        calc.max(..lines) + 0.5 * (lines.sum() - n)
      }).sum()
      let step = (room - w.sum()) / 120
      for _ in range(120) {
        let now = height(w)
        let best = none
        let gain = 0.0
        for j in range(n) {
          if w.at(j) >= widest.at(j) { continue }
          let trial = w
          trial.at(j) += step
          let g = now - height(trial)
          if g > gain { gain = g; best = j }
        }
        if best == none { break }
        w.at(best) += step
      }
      // What is left goes to the columns that still wrap, by how much they lack.
      let lack = range(n).map(j => calc.max(0.0, widest.at(j) - w.at(j)))
      let left = room - w.sum()
      if left > 0 and lack.sum() > 0 {
        let share = calc.min(1.0, left / lack.sum())
        w = range(n).map(j => w.at(j) + lack.at(j) * share)
      }
      let fields = it.fields()
      let children = fields.remove("children")
      fields.columns = w.map(x => x * 1pt + gap)
      set text(size: size * 0.88 * scale)
      table(..fields, ..children)
    })
  }
  show figure.where(kind: table): set block(breakable: true)
  show figure.where(kind: table): set figure.caption(position: top)
  show figure.where(kind: table): it => widen(it, it)

  set list(indent: 0.4em, marker: (text(fill: second, sym.bullet), text(fill: second, sym.dash.en)))
  set enum(indent: 0.4em, numbering: (..n) => text(fill: accent, weight: "bold", numbering("1.", ..n)))
  show quote.where(block: true): it => block(
    width: 100%,
    stroke: (left: 3pt + second),
    inset: (left: 1em, y: 0.5em),
    text(fill: quiet, style: "italic", it.body),
  )

  // The title page, all of it against the right margin: the logo at the top with the
  // wordmark under it, then the title and the lines at the foot.
  if title-page {
    page(fill: accent, margin: (x: 26mm, top: 24mm, bottom: 24mm), header: none, footer: none, numbering: none, {
      set-theme
      set par(justify: false, leading: 0.5em)
      set text(font: sans, fill: on(accent), hyphenate: false, overhang: false)
      set align(right)
      if logo != none {
        box(width: 62mm, align(center, {
          image(logo, width: 100%)
          if wordmark != none { block(above: 5mm, text(size: 30pt, weight: "black", fill: second, wordmark)) }
        }))
      }
      v(1fr)
      rect(width: 24mm, height: 5pt, fill: second)
      v(7mm)
      block(text(size: 38pt, weight: "black", title))
      if subtitle != none {
        block(above: 7mm, text(size: 17pt, fill: second, subtitle))
      }
      v(2fr)
      set text(size: 11pt)
      if authors.len() > 0 {
        block(below: 0.9em, text(weight: "bold", authors.join(", ")))
      }
      for line in (revision, date) {
        if line != none { block(below: 0.7em, text(fill: on(accent).transparentize(30%), line)) }
      }
    })
  }

  // Headers and footers run across the margin's column and the text.
  let footer(format) = context {
    set text(font: sans, size: 8pt, fill: quiet)
    outdent({
      line(length: 100%, stroke: 0.5pt + second)
      v(-0.45em)
      grid(
        columns: (1fr, auto),
        align: horizon,
        (revision, date).filter(it => it != none).join([ #sym.dot.c ]),
        text(fill: accent, weight: "bold", counter(page).display(format)),
      )
    })
  }

  // The running header: the title and the chapter. A page that a chapter starts on, when
  // chapters start pages, has none.
  let header = context {
    let chapters = heading.where(level: 1, outlined: true)
    let page-number = here().page()
    let opening = chapter-breaks and query(chapters).any(it => it.location().page() == page-number)
    if not opening {
      let before = query(chapters.before(here()))
      set text(font: sans, size: 8pt, fill: quiet)
      outdent({
        grid(
          columns: (auto, 1fr, auto),
          column-gutter: (0.6em, 2em),
          align: horizon,
          if mark != none { image(mark, height: 4.2mm) },
          text(fill: accent, weight: "bold", title),
          if before.len() > 0 { before.last().body },
        )
        v(-0.45em)
        line(length: 100%, stroke: 1pt + second)
      })
    }
  }

  // The contents, on pages numbered in roman.
  if toc {
    set page(numbering: "i", footer: footer("i"))
    counter(page).update(1)
    show outline.entry.where(level: 1): it => {
      v(1.1em, weak: true)
      set text(font: sans, weight: "bold", fill: accent)
      it
    }
    outline(depth: toc-depth, indent: auto)
  }

  set page(numbering: "1", header: header, footer: footer("1"))
  counter(page).update(1)
  set-theme
  // Links: the accent colour, on a faint dotted line.
  show link: it => underline(stroke: (paint: luma(170), thickness: 0.6pt, dash: "dotted"), offset: 2.5pt, evade: false, text(fill: accent, it))
  body
}
"""


def warn(text):
    print(f"pdfgen: {text}", file=sys.stderr)


def die(text):
    sys.exit(f"pdfgen: {text}")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def typst_str(s):
    """A Typst string literal."""
    out = ['"']
    for ch in s:
        if ch in '"\\':
            out.append("\\" + ch)
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 0x20:
            out.append(f"\\u{{{ord(ch):x}}}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


# ---------------------------------------------------------------------------------------
# Pandoc's document tree, as its JSON gives it.


def stringify(node):
    """The plain text of inlines or of a metadata value."""
    if isinstance(node, list):
        return "".join(stringify(n) for n in node)
    if not isinstance(node, dict):
        return ""
    t, c = node.get("t"), node.get("c")
    if t == "Str":
        return c
    if t in ("Space", "SoftBreak", "LineBreak"):
        return " "
    if t in ("Code", "Math", "RawInline"):
        return c[1]
    if t == "MetaString":
        return c
    if t == "MetaBool":
        return "true" if c else "false"
    return stringify(c) if c is not None else ""


def walk(node, fn):
    """Calls fn on every element under node, deepest first. fn returns None to keep the
    element, an element to replace it, or a list to put in its place."""
    if isinstance(node, list):
        out = []
        for child in node:
            new = walk(child, fn)
            if isinstance(child, dict) and "t" in child and isinstance(new, list):
                out.extend(new)
            else:
                out.append(new)
        return out
    if isinstance(node, dict):
        if "t" in node:
            if "c" in node:
                node = {"t": node["t"], "c": walk(node["c"], fn)}
            new = fn(node)
            return node if new is None else new
        return {k: walk(v, fn) for k, v in node.items()}
    return node


def raw_block(text):
    return {"t": "RawBlock", "c": ["typst", text]}


def read_markdown(path):
    r = run(["pandoc", "-f", INPUT_FORMAT, "-t", "json", path])
    if r.returncode:
        die(f"pandoc could not read {path}:\n{r.stderr}")
    return json.loads(r.stdout)


class Source:
    """One Markdown file: its tree, and the names its headings can be linked by."""

    def __init__(self, path, prefix):
        self.path = os.path.realpath(path)
        self.shown = path
        self.dir = os.path.dirname(self.path)
        self.prefix = prefix
        doc = read_markdown(path)
        self.api = doc["pandoc-api-version"]
        self.meta = doc["meta"]
        self.blocks = doc["blocks"]
        self.ids = {}  # the heading's name in the file -> its label in the document
        self.aliases = {}  # a heading's name with its dash -> its name without
        self.mark_unnumbered()

    def mark_unnumbered(self):
        """A heading whose text starts with a dash, `# -Introduction`, loses the dash and
        is not numbered, and nor are the headings under it. Its name loses the dash too;
        links may use either."""
        under = None  # the level of the unnumbered heading this part of the file is under
        for b in self.blocks:
            if b["t"] != "Header":
                continue
            level, attr, inlines = b["c"]
            if under is not None and level <= under:
                under = None
            dashed = bool(inlines) and inlines[0]["t"] == "Str" and inlines[0]["c"].startswith("-")
            if not dashed:
                if under is not None and "unnumbered" not in attr[1]:
                    attr[1].append("unnumbered")
                continue
            under = level
            rest = inlines[0]["c"][1:]
            if rest:
                inlines[0] = {"t": "Str", "c": rest}
            else:
                del inlines[0]
            while inlines and inlines[0]["t"] in ("Space", "SoftBreak"):
                del inlines[0]
            if "unnumbered" not in attr[1]:
                attr[1].append("unnumbered")
            if attr[0].startswith("-"):
                bare = attr[0].lstrip("-")
                if bare:
                    self.aliases[attr[0]] = bare
                    attr[0] = bare

    def take_title(self):
        """If the file opens with its only level-1 heading, removes it, moves the other
        headings up a level and returns its text."""
        tops = [b for b in self.blocks if b["t"] == "Header" and b["c"][0] == 1]
        if len(tops) != 1 or self.blocks[0] is not tops[0]:
            return None
        title = stringify(tops[0]["c"][2])
        self.blocks = self.blocks[1:]
        for b in self.blocks:
            if b["t"] == "Header":
                b["c"][0] = max(1, b["c"][0] - 1)
        return title

    def label_headings(self):
        """Gives each heading a label that no other file's can have."""
        self.first = None
        for b in self.blocks:
            if b["t"] != "Header":
                continue
            attr = b["c"][1]
            if attr[0]:
                self.ids[attr[0]] = attr[0] = f"{self.prefix}:{attr[0]}"
                self.first = self.first or attr[0]
        for dashed, bare in self.aliases.items():
            if bare in self.ids:
                self.ids.setdefault(dashed, self.ids[bare])


def prefixes(paths):
    """A label prefix for each file, from its name."""
    seen, out = set(), []
    for p in paths:
        stem = os.path.splitext(os.path.basename(p))[0].lower()
        base = re.sub(r"[^a-z0-9]+", "-", stem).strip("-") or "doc"
        name, n = base, 1
        while name in seen:
            n += 1
            name = f"{base}-{n}"
        seen.add(name)
        out.append(name)
    return out


# ---------------------------------------------------------------------------------------
# Mermaid.


class Mermaid:
    """Draws diagrams with the `mermaid` package's own command, which writes SVG without a
    browser. That SVG is styled with CSS variables, which Typst's SVG reader does not
    follow, so a headless browser then prints it to a PDF for Typst to place."""

    SCALE = 0.8          # of the drawing's own size: its 14 px text comes out near 8.5 pt
    TOO_WIDE = 760       # points: wider than this, at SCALE, and it gets a page on its side
    BROWSERS = ("chromium", "chromium-browser", "google-chrome", "chrome")

    def __init__(self, mode, vector):
        self.cmd = self.browser = None
        self.off = mode == "off"
        if self.off:
            return
        if shutil.which("mermaid"):
            self.cmd = ["mermaid"]
        elif shutil.which("npx"):
            self.cmd = ["npx", "-y", "mermaid"]
        self.browser = next((b for b in map(shutil.which, self.BROWSERS) if b), None)
        why = None
        if not vector:
            why = "Typst before 0.14 cannot place them"
        elif not self.cmd:
            why = "there is no mermaid or npx on the PATH"
        elif not self.browser:
            why = "there is no Chromium or Chrome on the PATH"
        self.why = why
        cache = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
        self.cache = os.path.join(cache, "pdfgen", "mermaid")

    def render(self, source, where):
        """(path, width, height) of the drawn diagram, in points at SCALE, or None if it
        could not be drawn."""
        if self.off:
            return None
        if self.why:
            if self.why is not True:
                warn(f"Mermaid diagrams are left as code: {self.why}")
                self.why = True
            return None
        os.makedirs(self.cache, exist_ok=True)
        key = hashlib.sha256(f"{MERMAID_CACHE_VERSION}\0{source}".encode()).hexdigest()[:24]
        for name in os.listdir(self.cache):
            m = re.fullmatch(key + r"-([\d.]+)x([\d.]+)\.pdf", name)
            if m:
                return os.path.join(self.cache, name), float(m[1]), float(m[2])

        def failed(what):
            warn(f"{where}: a Mermaid diagram is left as code: {what}")
            return None

        try:
            r = run(self.cmd + ["render", "-", "--format", "svg"], input=source, timeout=300)
        except subprocess.TimeoutExpired:
            return failed("mermaid timed out")
        if r.returncode:
            lines = [line for line in r.stderr.strip().splitlines() if line.strip()]
            return failed(re.sub(r"^-: ", "", lines[0]) if lines else "mermaid failed")
        svg = r.stdout
        box = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', svg)
        if not box:
            return failed("its SVG has no size")
        w, h = float(box[1]), float(box[2])
        # The SVG is as wide as its container; give it its own size, on a page of that size.
        svg = re.sub(r'(<svg\b[^>]*?)\swidth="[^"]*"', r"\1", svg, count=1)
        svg = svg.replace("<svg ", f'<svg width="{w}" height="{h}" ', 1)
        html = os.path.join(self.cache, f"{key}.html")
        with open(html, "w") as f:
            f.write('<!doctype html><meta charset="utf-8"><style>'
                    f"@page{{size:{w}px {h}px;margin:0}}html,body{{margin:0;padding:0}}"
                    f"svg{{display:block}}</style>{svg}")
        tmp = os.path.join(self.cache, f"{key}.tmp.pdf")
        try:
            r = run([self.browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                     f"--print-to-pdf={tmp}", "file://" + urllib.parse.quote(html)], timeout=120)
        except subprocess.TimeoutExpired:
            return failed("the browser timed out")
        finally:
            if os.path.exists(html):
                os.remove(html)
        if not os.path.exists(tmp):
            lines = r.stderr.strip().splitlines()
            return failed(lines[-1] if lines else "the browser wrote nothing")
        # CSS pixels are 3/4 of a point.
        pw, ph = round(w * 0.75 * self.SCALE, 1), round(h * 0.75 * self.SCALE, 1)
        out = os.path.join(self.cache, f"{key}-{pw}x{ph}.pdf")
        os.replace(tmp, out)
        return out, pw, ph

    def call(self, source, where):
        """The Typst that places the diagram, or None."""
        drawn = self.render(source, where)
        if not drawn:
            return None
        path, width, _ = drawn
        name = "wide-diagram" if width > self.TOO_WIDE else "diagram"
        return f"#{name}({typst_str(path)}, scale: {self.SCALE})"


# ---------------------------------------------------------------------------------------
# The changes to the tree.


def is_local(url):
    return not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", url) and not url.startswith("//")


def transform(src, by_path, mermaid, base_url, wide):
    """Rewrites one file's tree for its place in the document."""

    def link(el):
        attr, content, (url, title) = el["c"]
        if not is_local(url):
            return None
        path, _, anchor = url.partition("#")
        anchor = urllib.parse.unquote(anchor)
        if path:
            target = os.path.realpath(os.path.join(src.dir, urllib.parse.unquote(path)))
            dest = by_path.get(target)
            if dest is None:
                if base_url:
                    rel = os.path.relpath(target, base_url[1]).replace(os.sep, "/")
                    if not rel.startswith("../"):
                        full = base_url[0].rstrip("/") + "/" + urllib.parse.quote(rel)
                        el["c"][2] = [full + ("#" + anchor if anchor else ""), title]
                        return None
                return content
        else:
            dest = src
        label = dest.ids.get(anchor) if anchor else dest.first
        if label is None and anchor:
            # GitHub's anchors are lower case; a hand-written one may not be.
            label = dest.ids.get(anchor.lower())
        if label is None:
            if anchor:
                warn(f"{src.shown}: no heading '{anchor}' in {dest.shown} for the link to '{url}'")
            label = dest.first
        if label is None:
            return content
        el["c"][2] = ["#" + label, title]
        return None

    def image_path(url):
        if not is_local(url):
            warn(f"{src.shown}: the image {url} is not a local file and is left out")
            return None
        path = os.path.realpath(os.path.join(src.dir, urllib.parse.unquote(url)))
        if not os.path.exists(path):
            warn(f"{src.shown}: the image {url} does not exist and is left out")
            return None
        return path

    def fn(el):
        t = el["t"]
        if t == "Link":
            return link(el)
        if t == "Para" and len(el["c"]) == 1 and el["c"][0]["t"] == "Image":
            # A picture on its own: sized to the page, with its title as a caption.
            _, alt, (url, title) = el["c"][0]["c"]
            path = image_path(url)
            if path is None:
                return {"t": "Para", "c": alt} if alt else []
            call = f"diagram({typst_str(path)})"
            if title:
                return raw_block(f"#figure({call}, caption: {typst_str(title)})")
            return raw_block("#" + call)
        if t == "Image":
            path = image_path(el["c"][2][0])
            if path is None:
                return el["c"][1]
            el["c"][2][0] = path
            return None
        if t == "CodeBlock" and "mermaid" in el["c"][0][1]:
            call = mermaid.call(el["c"][1], src.shown)
            return raw_block(call) if call else None
        if t == "Div":
            kinds = [k for k in el["c"][0][1] if k in ALERTS]
            if kinds:
                body = [b for b in el["c"][1]
                        if not (b["t"] == "Div" and "title" in b["c"][0][1])]
                name = "margin-callout" if wide else "callout"
                return [raw_block(f'#{name}(kind: "{kinds[0]}")['), *body, raw_block("]")]
        if t == "Table":
            # Left where the Markdown does not say (pandoc would centre), and Typst's
            # column widths, not ones worked out from the lengths of the dashes.
            for spec in el["c"][2]:
                if spec[0]["t"] == "AlignDefault":
                    spec[0] = {"t": "AlignLeft"}
                spec[1] = {"t": "ColWidthDefault"}
        return None

    src.blocks = walk(src.blocks, fn)


# ---------------------------------------------------------------------------------------


def expand_inputs(inputs):
    paths = []
    for item in inputs:
        if os.path.isdir(item):
            names = sorted(n for n in os.listdir(item) if n.lower().endswith(".md"))
            names.sort(key=lambda n: n.lower() not in FIRST_NAMES)
            if not names:
                die(f"no .md files in {item}")
            paths += [os.path.join(item, n) for n in names]
        elif os.path.isfile(item):
            paths.append(item)
        else:
            die(f"no such file or directory: {item}")
    return paths


def git_revision(directory):
    r = run(["git", "-C", directory, "describe", "--always", "--dirty", "--tags"])
    if r.returncode:
        die(f"--revision git: {r.stderr.strip()}")
    return r.stdout.strip()


def typst_version():
    exe = shutil.which("typst")
    if not exe:
        return None
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", run([exe, "--version"]).stdout)
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def pick_font(prefer, font_paths):
    """The first of the fonts that Typst has."""
    if not shutil.which("typst"):
        return prefer[-1]
    cmd = ["typst", "fonts"]
    for p in font_paths:
        cmd += ["--font-path", p]
    have = {line.strip().lower() for line in run(cmd).stdout.splitlines()}
    return next((f for f in prefer if f.lower() in have), prefer[-1])


def meta_text(meta, key):
    return stringify(meta[key]).strip() if key in meta else None


def meta_list(meta, key):
    if key not in meta:
        return []
    v = meta[key]
    items = v["c"] if v["t"] == "MetaList" else [v]
    return [s for s in (stringify(i).strip() for i in items) if s]


def main():
    ap = argparse.ArgumentParser(
        description="Markdown to a typeset PDF, through pandoc and Typst.",
        epilog="See the top of this file for what is done with the input.")
    ap.add_argument("inputs", nargs="*", metavar="INPUT", help="Markdown files, or directories of them")
    ap.add_argument("-o", "--output", help="the PDF, or with a .typ name the Typst source "
                    "(default: the first input's name with .pdf)")
    ap.add_argument("--title")
    ap.add_argument("--subtitle")
    ap.add_argument("--author", action="append", help="may be given more than once")
    ap.add_argument("--date", help="default: today; an empty string for none")
    ap.add_argument("--revision", help="a line for the title page and the footers; 'git' for `git describe`")
    ap.add_argument("--brand", choices=sorted(BRANDS), default="orbcode",
                    help="the colours, fonts and logos (default: orbcode)")
    ap.add_argument("--logo", help="an image for the head of the title page, in place of the brand's")
    ap.add_argument("--paper", default="a4", help="a Typst paper name (default: a4)")
    ap.add_argument("--lang", default="en", help="language, for hyphenation (default: en)")
    ap.add_argument("--font", help="the text's font (default: the brand's)")
    ap.add_argument("--heading-font", help="the font of headings, tables and page furniture (default: the text's)")
    ap.add_argument("--mono-font", help="the code's font (default: the brand's)")
    ap.add_argument("--font-size", type=float, default=10, metavar="PT", help="default: 10")
    ap.add_argument("--accent", metavar="#RRGGBB",
                    help="the main colour: the title page, headings (default: the brand's)")
    ap.add_argument("--accent2", metavar="#RRGGBB",
                    help="the second colour: bars, table headings, bullets (default: the brand's)")
    ap.add_argument("--toc-depth", type=int, default=3, help="heading levels in the contents (default: 3)")
    ap.add_argument("--no-toc", action="store_true")
    ap.add_argument("--no-title-page", action="store_true")
    ap.add_argument("--wide-margin", action="store_true",
                    help="a wide left margin, with callouts and footnotes in it")
    ap.add_argument("--number-sections", action=argparse.BooleanOptionalAction, default=True,
                    help="number the headings, except those whose text starts with a dash, "
                    "`# -Introduction` (default: on)")
    ap.add_argument("--chapter-breaks", action=argparse.BooleanOptionalAction, default=None,
                    help="start a page at each level-1 heading (default: when there is more than one file)")
    ap.add_argument("--keep-h1", action="store_true", help="do not take the first file's heading as the title")
    ap.add_argument("--base-url", help="where links to local files outside the document point: "
                    "this URL stands for the current directory")
    ap.add_argument("--mermaid", choices=("auto", "off"), default="auto")
    ap.add_argument("--template", help="a Typst file to use in place of the built-in design")
    ap.add_argument("--dump-template", action="store_true", help="print the built-in design and stop")
    ap.add_argument("--keep-typ", action="store_true", help="leave the Typst source beside the PDF")
    ap.add_argument("--font-path", action="append", default=[], help="a directory of fonts for Typst")
    args = ap.parse_args()

    if args.dump_template:
        sys.stdout.write(TEMPLATE.lstrip("\n"))
        return
    if not args.inputs:
        ap.error("no input")
    brand = BRANDS[args.brand]
    args.accent = args.accent or brand["accent"]
    args.accent2 = args.accent2 or brand["accent2"]
    for colour in (args.accent, args.accent2):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
            ap.error("a colour is #RRGGBB")
    if not shutil.which("pandoc"):
        die("pandoc is not on the PATH")

    paths = expand_inputs(args.inputs)
    output = args.output or os.path.splitext(
        paths[0] if os.path.isfile(args.inputs[0]) else args.inputs[0].rstrip("/"))[0] + ".pdf"
    typ_only = output.lower().endswith(".typ")

    version = typst_version()
    if version is None and not typ_only:
        die("typst is not on the PATH (https://github.com/typst/typst/releases, or "
            "`cargo install typst-cli`). With -o NAME.typ the Typst source is written without it.")

    sources = [Source(p, prefix) for p, prefix in zip(paths, prefixes(paths))]
    meta = sources[0].meta

    heading_title = None if args.keep_h1 else sources[0].take_title()
    title = args.title or meta_text(meta, "title") or heading_title
    if not title:
        title = os.path.splitext(os.path.basename(paths[0]))[0]
        warn(f"no title given or found: using '{title}'")

    for s in sources:
        s.label_headings()
    by_path = {s.path: s for s in sources}
    mermaid = Mermaid(args.mermaid, vector=version is None or version >= (0, 14, 0))
    base_url = (args.base_url, os.getcwd()) if args.base_url else None
    for s in sources:
        transform(s, by_path, mermaid, base_url, args.wide_margin)

    date = args.date if args.date is not None else meta_text(meta, "date")
    if date is None:
        today = datetime.date.today()
        date = f"{today.day} {today:%B %Y}"
    revision = args.revision or meta_text(meta, "revision")
    if revision == "git":
        revision = git_revision(sources[0].dir)
    chapter_breaks = args.chapter_breaks if args.chapter_breaks is not None else len(sources) > 1

    def optional(s):
        return typst_str(s) if s else "none"

    def asset(kind):
        path = os.path.join(ASSETS, brand.get(kind) or "-")
        return typst_str(path) if os.path.isfile(path) else "none"

    def absolute(p):
        if not os.path.isfile(p):
            die(f"no such file: {p}")
        return os.path.realpath(p)

    settings = {
        "title": typst_str(title),
        "subtitle": optional(args.subtitle or meta_text(meta, "subtitle")),
        "authors": "(" + "".join(typst_str(a) + ", " for a in (args.author or meta_list(meta, "author"))) + ")",
        "date": optional(date),
        "revision": optional(revision),
        "logo": typst_str(absolute(args.logo)) if args.logo else asset("logo"),
        "wordmark": "none" if args.logo else optional(brand.get("wordmark")),
        "mark": asset("mark"),
        "paper": typst_str(args.paper),
        "lang": typst_str(args.lang),
        "size": f"{args.font_size}pt",
        "accent": f"rgb({typst_str(args.accent)})",
        "second": f"rgb({typst_str(args.accent2)})",
        "title-page": "false" if args.no_title_page else "true",
        "toc": "false" if args.no_toc else "true",
        "toc-depth": str(args.toc_depth),
        "section-numbering": '"1.1."' if args.number_sections else "none",
        "chapter-breaks": "true" if chapter_breaks else "false",
        "wide-margin": "true" if args.wide_margin else "false",
    }
    font = args.font or pick_font(brand["text"], args.font_path)
    settings["font"] = typst_str(font)
    settings["sans"] = typst_str(args.heading_font or font)
    settings["mono"] = typst_str(args.mono_font or pick_font(brand["mono"], args.font_path))

    doc = {"pandoc-api-version": sources[0].api, "meta": {},
           "blocks": [b for s in sources for b in s.blocks]}
    r = run(["pandoc", "-f", "json", "-t", "typst", "--wrap=preserve"], input=json.dumps(doc))
    if r.returncode:
        die(f"pandoc could not write the Typst:\n{r.stderr}")
    # Pandoc centres every table, which shows on one narrower than the column. Its cells
    # have their own alignment.
    body = r.stdout

    if args.template:
        # Paths in the source are from the root, which is given to Typst as /.
        design = f"#import {typst_str(absolute(args.template))}: *\n"
    else:
        design = TEMPLATE.lstrip("\n")
    call = "#show: conf.with(\n" + "".join(f"  {k}: {v},\n" for k, v in settings.items()) + ")\n"
    if args.wide_margin:
        # Pandoc writes notes as #footnote[...]: they go in the margin instead.
        call = "#let footnote = sidenote\n" + call
    text = f"{design}\n{call}\n{body}"

    if typ_only:
        with open(output, "w") as f:
            f.write(text)
        print(f"{output} (compile with: typst compile --root / {output})")
        return

    with tempfile.TemporaryDirectory(prefix="pdfgen-") as tmp:
        typ = os.path.splitext(output)[0] + ".typ" if args.keep_typ else os.path.join(tmp, "document.typ")
        with open(typ, "w") as f:
            f.write(text)
        cmd = ["typst", "compile", "--root", "/"]
        for p in args.font_path:
            cmd += ["--font-path", p]
        r = run(cmd + [typ, output])
        if r.stderr.strip():
            sys.stderr.write(r.stderr)
        if r.returncode:
            if not args.keep_typ:
                kept = os.path.splitext(output)[0] + ".typ"
                shutil.copy(typ, kept)
                warn(f"the Typst source is left in {kept}")
            die("typst failed")
    print(output)


if __name__ == "__main__":
    main()
