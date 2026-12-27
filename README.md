# Hematite

![Hematite: game UI in HTML and CSS, for Blood](docs/media/banner.png)

Game UI in HTML and CSS for [Blood](https://github.com/anomalyco/blood). No browser, no JavaScript:
Hematite lays the page out, routes input, and hands your renderer one instanced draw.

![A vampire hunt under a blood moon: health, a boss bar, a quest list and a hotbar](docs/media/rpg.gif)

| [The Blood Bank](examples/shop): search, scroll, drag to reorder | [Vitals](examples/vitals): live charts and a beating heart |
|---|---|
| ![A shop with a search field and a list of goods](docs/media/shop.gif) | ![A heart monitor with pulse, pressure and thirst charts](docs/media/vitals.gif) |

These recordings are the [examples](examples) in this repository, drawn by its [shaders](shaders).

- **Real CSS.** Flexbox, Grid, media queries, `:hover`, keyframes and transitions.
- **Little work per frame.** The vertex shader evaluates animations. A steady frame runs no layout,
  repaints nothing and uploads only the clock.
- **Any renderer.** The library makes a command buffer and an atlas. Shaders for Vulkan and OpenGL 4.6 are
  included, and a software painter covers the rest.
- **Hot reload.** Edit the page while the game runs. A broken file keeps the last good one and says why.
- **Tests without a window.** Click, type, drag and check the result from a [JSON file](AGENTS.md), also in `blood test`.

Hematite is early (0.2): expect the API to change. It is developed on Windows, and CI also tests it on Linux.

## Speed

Median times for the three pages above at 1080p, on a Ryzen 9 7950X and an RTX 4090:

| | Hunt | Blood Bank | Vitals |
|---|---:|---:|---:|
| CPU, nothing changed | 0.03 µs | 0.04 µs | 0.01 µs |
| CPU, one value changed | 16 µs | 21 µs | 14 µs |
| GPU, one draw, with backdrop blur | 13 µs | 20 µs | 15 µs |
| GPU, one draw, without it | 3 µs | 4 µs | 4 µs |

A change styles and lays out only what it touches. With [`data-virtual`](docs/pages.md#lists) the length of a list hardly
matters: one value changed beside 100,000 rows takes 22 µs, and scrolling them 25 µs. [Benchmarks](docs/benchmarks.md) has the method, the software painter and the limits.

## Use it

You need Blood 0.0.23 and Clang 16 or newer.

```sh
blood pkg add github:Morphexe/hematite@v0.3.1 --path hematite --caps .Fs
```

`ui/index.html`:

```html
<body data-render="gpu">
<p>Health {{health}}</p>
<button data-event="heal">Drink blood</button>
</body>
```

In the game, with a stylesheet in `ui/style.css`:

```blood
let ui = hematite.Ui {}
if !ui.reload(width,height) { std.sys.Stdio.eprintln(ui.error) }

// Each frame:
ui.set("health","$health%")
let over_ui = clicked && ui.press(mouse_x,mouse_y).is_some() // if so, keep the click from the world
if released { let _ = ui.release(mouse_x,mouse_y) }
for event in ui.take_events() { if event == "heal" { health += 35 } }
ui.update(hematite.Model {},mouse_x,mouse_y,seconds)
```

[examples/minimal](examples/minimal/main.blood) is a complete program that needs no GPU.

- [Writing pages](docs/pages.md): bindings, lists, input, charts and what the GPU path supports
- [Rendering](docs/rendering.md): the buffers and how to draw them
- [Replaying and testing](AGENTS.md): the headless tool, also handy for coding agents

## Try the examples

```sh
git clone https://github.com/Morphexe/hematite && cd hematite
blood pkg fetch
blood test hematite
blood run replay.main -- examples/shop/case.json    # prints a JSON report

# To record a GIF of the GPU picture, the only part that needs Python (and ffmpeg):
python -m pip install moderngl numpy pillow
python tools/preview.py examples/shop/case.json shop.gif
```

## Credits

Hematite stands on [Blood Browser](https://github.com/context-dot-dev/blood-browser) by Context.dev and
contributors. Its HTML, CSS, layout, font and painting packages are in `vendor/`, and the CSS timing is
adapted from it. Hit testing follows [RmlUi](https://github.com/mikke89/RmlUi).
[THIRD-PARTY.md](THIRD-PARTY.md) lists everything, with licenses.

[MIT](LICENSE) © 2026 Hematite contributors. The name is the blood-red iron ore, from the Greek for blood.
