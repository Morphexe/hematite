# Replaying and testing a page

`replay.py` loads a page without a window, performs steps, and prints one JSON object. It needs Python 3.10 and Blood
0.0.23 on `PATH`, or in `BLOOD`. Run `blood pkg fetch` once after cloning; the first replay builds the tool.

```sh
python replay.py --describe
python replay.py examples/shop/case.json
python replay.py examples/shop/case.json --inspect ".item" --style color
python replay.py examples/rpg/case.json --png build/rpg.png
```

Exit 0 means passed, 1 a failed action or check (see `failed_step`), 2 input that could not be read, built or loaded.

## Cases

The page is `index.html` and `style.css` beside the case, or in `--ui`.

```json
{
  "width": 320, "height": 200,
  "bindings": {"coins": "500"},
  "steps": [
    {"inspect": "[data-event='buy']", "expect": {"count": 1, "hittable": true}},
    {"click": "[data-event='buy']", "expect": {"events": ["buy"]}}
  ]
}
```

- `--describe` lists operations and fields. Select by id, class or data attribute, not by position.
- `inspect` returns all matches in document order. Except for `count`, a check on elements needs exactly one match.
  `box` is `[x, y, width, height]`. `visible` ignores what lies on top; `hittable` does not.
- A click, hover, drag or wheel needs one enabled target whose centre is exposed.
- Time stands still until you `advance` it by milliseconds.
- You play the game's part: a click on a tool only returns its key, so follow it with `select` or `set`.
- In GPU mode, layout and styles are those of the document. The shader's motion is not in them.
- `--software` and `--png` use the software painter, which draws no charts or backdrop blur. For the GPU picture, use
  `python tools/preview.py CASE OUT.png`.

## Working on Hematite

```sh
blood pkg fetch   # once after cloning
blood test --release hematite
for name in rpg shop vitals; do python replay.py examples/$name/case.json; done
```

- `hematite/` is the library, `tools/replay/` prints what its `probe.blood` reports, `shaders/` is the GPU side.
- `hematite/draw.blood` writes the command stream, `shaders/` reads it and `moving_hit` repeats its motion for the pointer.
  Change them together, and [docs/rendering.md](docs/rendering.md) too.
- After a visible change, render the examples again into `docs/media/` with `tools/preview.py`.
- For speed, see [docs/benchmarks.md](docs/benchmarks.md). Measure with nothing else running, and compare with the build before.
- Keep `vendor/` as upstream has it. If a change there cannot be avoided, list it in [THIRD-PARTY.md](THIRD-PARTY.md).
