# Changelog

## 0.2.0 (2026-12-27)

- `hematite.run_case` runs a JSON case from a game's own tests.
- The replay tool is Blood only: `blood run replay.main -- CASE.json` replaces `replay.py`.
- A change styles and lays out only what it touches, and rows scrolled out of a list are not drawn. With 1000 rows,
  one changed value costs about a tenth of what it did. Random tests compare every partial update with a full one, bit for bit.
- Fixed: any change stopped the transitions that were running elsewhere on the page.
- Fixed: an inline element between blocks ignored the motion of the panel around it.
- `Ui.software` selects the software painter whatever the page says.

## 0.1.0 (2026-12-27)

First public release: HTML and CSS pages, bindings, lists, input, GPU and software painting, charts, world labels,
hot reload, the headless replay tool, benchmarks and examples.
