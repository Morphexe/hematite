# Changelog

## 0.3.2 (2026-12-30)

- Rows with images change in place when the page has the images already. Every change used to need a reload.
- An image that several elements show is read and kept once.
- `ui.set` finds its value by name and fills in only the elements that use it. It used to go through every value and
  every binding of the page.
- `ui.bind_ns` counts the time for filling in values, with `ui.profile`.

## 0.3.1 (2026-12-27)

- Animations that run are kept through a change, not made again from their keyframes. Pages with many of them change in
  about half the time.
- A change of style looks only at the properties its `transition` names, unless that is `all`.

## 0.3.0 (2026-12-27)

- `ui.list` changes rows in place. It used to need a reload, which lost scrolling and focus and took 2.5 ms at best.
- `data-virtual` gives elements only to the rows near the view, for lists of any length.
- Scrolling, hover and other changes of colour skip layout. A reload keeps the fonts it has.
- `ui.list_row(name,index,item)` changes one row without looking at the others.
- Searching a list with `data-virtual` remembers the text of its rows, and only looks again at what matched as you type on.
- A focused row that scrolls out of a `data-virtual` list has the focus when it is back.
- Rows can use `data-if` with their own fields. `{{tokens}}` in row data are never expanded.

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
