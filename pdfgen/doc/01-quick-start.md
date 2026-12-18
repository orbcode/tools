# Quick start

## Installing the tools

On Debian or Ubuntu:

```sh
sudo apt install pandoc chromium
cargo install typst-cli            # or a release from github.com/typst/typst
npm install -g @mermaid-js/mermaid-cli   # optional: npx is used if this is missing
```

`pdfgen.py` is a single Python 3 script with no Python dependencies. Keep it beside its
`doc` directory (the brand's pictures are in `doc/images`), and link it onto your `PATH`:

```sh
ln -s "$PWD/pdfgen.py" ~/.local/bin/pdfgen
```

## A first PDF

```sh
pdfgen notes.md
```

This writes `notes.pdf` beside `notes.md`. With nothing else said:

- the title comes from the file's YAML block, or else its only level-1 heading, or else the
  file name (with a warning);
- the date is today's;
- the brand is `orbcode`: black and yellow, with the roundel on the title page;
- there is a title page and a contents page.

## Choosing the output

```sh
pdfgen notes.md -o build/notes.pdf     # another name or place
pdfgen notes.md -o notes.typ           # the Typst source only; typst is not needed
pdfgen notes.md --keep-typ             # the PDF, and the Typst source beside it
```

> [!NOTE]
> If Typst fails, pdfgen leaves the Typst source beside the intended PDF so you can see
> what went wrong, and prints Typst's own message.

Continue with the [use cases](02-use-cases.md).
