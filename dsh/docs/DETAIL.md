# Magazine Deck

Turn photographs plus copy into an art-magazine style PowerPoint deck in one call.

## What it produces

A 16:9 deck built on an editorial grid: warm paper, hairline rules, bilingual
small-caps labels, serif display headings, page numbers, and full-bleed
photography. Page types are chosen from the content of each section:

| Page | When it appears |
| --- | --- |
| Cover | Always. `framed` (photo on the right), `full` (bleed photo), or `plain` (type only). |
| Contents | Two or more sections, unless `contents` is false. |
| Chapter divider | A section with `divider: true`: oversized numeral, title, a photo. |
| Photo + text spread | One image with copy; image side alternates. |
| Full-bleed photo | One image, no body copy. |
| Photo grid | Two to four images (three-up staggers the middle frame). |
| Pull quote | `quote` text, optional translation and attribution. |
| Numbers | `stats` — two to four figures on a dark page. |
| Closing | Always, with credits and an optional image. |

## Use it

### Drag-and-drop panel

The bundle also ships a browser half: a **▤ 杂志风 PPT** button in the composer
tool row opens a panel where you drop photos, write the copy (a line containing
`---` starts a new chapter; its first line is the heading), pick a theme and
press **一键生成**. Images are uploaded through the Session's file-upload
channel, and the panel calls the `deck` command with their attachment
references; the Host resolves each reference to a file path and runs the same
layout engine as the tool.

The panel then sends one short prompt asking the agent to run `present` on the
finished file, so the deck appears in the conversation as a normal deliverable
card — preview, open, and reveal actions, and durable for later sessions.
Building stays on the command path (no model round-trip); only the hand-off is a
tiny turn.

Reload the page once after installing, because the client module is part of the
page boot graph.

### From the agent

Give the agent image paths and copy, then ask for a deck. For example:

> 用这几张图做一本杂志感的册子，主题「安静的建造」，文案我贴在下面……

The agent calls `magazine_deck` with a `sections` array and the deck is written
to the requested `.pptx` path.

## Parameters

- `out` — destination `.pptx`; relative paths resolve against the working directory.
- `title`, `title_en`, `kicker`, `issue`, `author`, `short_title` — cover and running-head text.
- `theme` — `paper` (default), `mono`, `moss`, `clay`, `night`.
- `accent` — `#RRGGBB`; defaults to the theme accent.
- `cover` — `image`, `layout` (`framed` | `full` | `plain`), `lead`.
- `toc_image` — portrait image for the contents page.
- `sections[]` — `title`, `en`, `no`, `label`, `lead`, `body`, `quote`,
  `quote_en`, `by`, `images[]` (`path`, `caption`, `mode`), `stats[]`,
  `layout`, `divider`.
- `closing` — `title`, `title_en`, `note`, `contact[]`, `image`.

`body` uses a blank line between paragraphs. `layout` forces a page type;
leave it out to let the builder decide.

## Image treatment

Images are cropped to the exact frame aspect (never stretched) and can be toned
per image with `mode`: `color`, `muted` (default, slightly desaturated and warm),
`warm`, `mono`, `dim`. A light film grain is added so small or compressed
photographs still sit well in the layout.

## Requirements and limits

- Needs a Python interpreter with `python-pptx` and `Pillow`. The plugin uses the
  bundled DSH runtime first, then `python3` / `python` / `py`; set
  `DSH_MAGAZINE_PYTHON` to force a specific interpreter.
- Text is set with 宋体 (headings), 微软雅黑 (body) and Georgia (Latin). A machine
  without these fonts substitutes its own, which changes line breaks slightly.
- Page type is chosen from the content, so unusual structure may need an explicit
  `layout`. The builder does not transcribe long articles: keep body copy to a
  few paragraphs per section.
- Photos are cropped, not letterboxed, so a subject near the frame edge can be
  cut; use `focus` upstream in the spec only through the JSON engine, not the tool.
