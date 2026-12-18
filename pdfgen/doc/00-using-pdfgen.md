---
title: Using pdfgen
subtitle: Markdown in, typeset PDF out
author: Orbcode tools
revision: Example document
---

# -Introduction

`pdfgen` turns Markdown into a typeset PDF. It reads the Markdown with **pandoc**, sets the
pages with **Typst**, and gives the result a title page, a table of contents, running headers
and footers, and a consistent look.

This document is its own example: it is the `doc` directory of Markdown files, and the PDF
you may be reading was made from it with

```sh
./pdfgen.py doc -o doc/manual.pdf
```

Chapters are numbered, but this one is not: its heading is written `# -Introduction`. Read
the source files beside the PDF to see what Markdown produced each effect. The chapters are:

- [Quick start](01-quick-start.md) — installing the tools and making a first PDF.
- [Use cases](02-use-cases.md) — recipes for common jobs.
- [Options](03-options.md) — every command-line switch.
- [Markdown features](04-markdown-features.md) — what the input can contain and how it looks.

# What pdfgen needs

| Tool | Needed for | Without it |
|------|------------|------------|
| `pandoc` | reading the Markdown | pdfgen stops |
| `typst` (0.14 or later recommended) | setting the pages | only `-o NAME.typ` works |
| `mermaid` or `npx` | drawing Mermaid diagrams | diagrams stay as code |
| Chromium or Chrome | turning diagrams into PDF | diagrams stay as code |

> [!TIP]
> Check what is on your `PATH` with `which pandoc typst npx chromium`.
