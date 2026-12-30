# Writing pages

A `Ui` loads `index.html` and `style.css` from `ui/`. Change `directory`, `document` and `stylesheet` to use
other names. Image and font paths are relative to that folder and cannot leave it.

## Bindings

| Markup | Effect |
|---|---|
| `{{health}}` | Replaced in text and attributes by `ui.set("health","80%")` |
| `data-if="{{boss}}!=0"` | Hides the element when false. Takes a value, `!value`, `==` or `!=`; there are no expressions |
| `data-each="goods"` | Repeats `<template id="goods">` for the rows of `ui.list("goods",rows)` |
| `{{item.key}}`, `{{item.title}}`, `{{item.detail}}` | The fields of a row, inside that template |
| `data-use="tool" data-key="1" data-label="Axe"` | Copies `<template id="tool">` once, filling `{{key}}` and `{{label}}` |

Values are text: markup and `{{tokens}}` in them stay as they are, so names that players choose are safe. A row can
also use `{{coins}}` and `data-if`.

## Lists

`ui.list("goods",rows)` changes rows in place at the next `update`. Scrolling, focus and the other rows stay; an order
made by dragging goes. If the row's template has fonts, styles, `data-use`, `data-each` or `data-world`,
`ui.lists_changed` becomes true instead: call `reload`, which starts the page afresh.

Rows with images change in place too, as long as the page has loaded those files, in whatever element. An image that
is new to the page asks for one reload, and is kept from then on. A list whose rows have images ignores `data-virtual`,
and one whose `src` names a value from `ui.set` always asks for a reload.

`ui.list_row("goods",2,item)` replaces the third row and does not look at the others, for lists too long to compare.

For long lists add `data-virtual` to the element with `data-each` and `data-scroll`:

```html
<div class="list" data-each="goods" data-scroll data-virtual></div>
```

Then only rows near the view have elements, and updates cost the same for ten rows as for a hundred thousand. In return:

- the template is one element, and all rows are equally high
- space rows with margins, not `gap`
- selectors that count, such as `:nth-child`, see only the rows that exist, and so does `inspect` in a case
- Tab from outside the list goes to the rows in view

Add `[hidden] { display: none !important; }` to your stylesheet if your elements set `display`.

## Input

Call `press`, `release`, `wheel`, `keyboard` and `character` from your window's events. `press` returns `.Some` when
the UI took the click; the value is the `data-key` character, or 0.

| Markup | Effect |
|---|---|
| `data-event="buy"` | Adds `buy` to `ui.take_events()` when activated |
| `data-key="1"` | Returns that key, one of 0-9 or A-Z. It gets `[selected]` when it equals `Model.key`; letters also when their bit in `Model.toggles` is set |
| `data-toggle="bag"` | Shows or hides the element with that id |
| `data-block` | Takes clicks that would fall through a panel |
| `data-edit="query"` | An editable field, bound to `{{query}}`. It appends and erases at the end; no selection or IME |
| `data-filter="query"` | Hides this row when its text does not contain the field's text |
| `data-scroll` | The scrolling list. One for each page |
| `data-drag` | Siblings can be reordered; emits `reorder:FROM:TO` with key codes |
| `data-tip="..."` | Shown in the element with id `tooltip` while hovered |
| `data-click-sound`, `data-hover-sound` | Adds a name to `ui.take_sounds()`; children inherit it |

`keyboard` takes the codes 9 (Tab), 13 (Enter), 27 (Escape) and 32 (Space), and returns the ones it did not use.
While a field is being edited it takes every key, so that game shortcuts do not fire.

## World labels and charts

`data-world="30 60 90"` pins an element to a point in the world. Call `ui.project(matrix,near)` every frame, with a
column-major matrix whose clip `w` is the distance ahead of the camera.

`data-chart="fps"` draws a line from `ui.sample("fps",value)`, one sample for each pixel of width, scaled from zero
to the visible peak. Values must be finite and not negative. Charts need the GPU path.

## Two painters

`<body data-render="gpu">` selects the GPU path. It covers what game UI usually needs:

- uniform corner radii and borders, outer shadows, `backdrop-filter: blur()`
- horizontal gradients with two colours, from the first and last stop
- images, nine-slice images with `data-slice="3"`, circles with `data-mask="circle"`
- animated `transform` (translate, rotate, scale), `opacity`, `color`, `background-color` and `width`
- `data-shader="scanline"` and `data-shader="spark"`

An animated width stretches the box and does not move its neighbours. Stacking contexts, other filters and rotated
clips are not supported.

Without `data-render`, Blood Browser's software painter draws the page. It supports far more CSS and repaints
whenever something moves.

## Fonts

`font_files` lists fonts to load by path; the default covers common Windows, macOS and Linux fonts. Ship your own with
`<link rel="preload" as="font" href="hud.ttf">` and use the family name inside the file. Without any font, a small
built-in Latin font is used.
