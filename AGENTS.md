# Replaying and testing a page

`replay.main` loads a page without a window, performs steps, and prints one JSON object. It needs only Blood 0.0.23. Run
`blood pkg fetch` once after cloning.

```sh
blood run replay.main -- --describe
blood run replay.main -- examples/shop/case.json
blood run replay.main -- examples/shop/case.json --inspect ".item" --style color
blood run replay.main -- examples/rpg/case.json --png build/rpg.png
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

## In your game's tests

```blood
test "the shop sells" {
    provide { std.sys.SystemFs } {
        let case=std.sys.Fs.read_text("ui/shop.json")?
        let report=hematite.run_case(case,hematite.CaseOptions { directory:"ui" })
        assert report.status==0
    }
}
```

`report.json` is the same report the tool prints.

## Working on Hematite

```sh
blood pkg fetch   # once after cloning
blood test --release hematite
for name in rpg shop vitals; do blood run replay.main -- examples/$name/case.json; done
```

- `hematite/` is the library, `tools/replay/` is the command line for its `case.blood`, `shaders/` is the GPU side.
- The GPU path updates styles and layout in part. `hematite/lockstep_tests.blood` drives it beside a page that does everything
  again (`Ui.whole`) and compares commands, atlas and controls exactly. A failure prints its actions; `replay` runs them again.
- `hematite/draw.blood` writes the command stream, `shaders/` reads it and `moving_hit` repeats its motion for the pointer.
  Change them together, and [docs/rendering.md](docs/rendering.md) too.
- After a visible change, render the examples again into `docs/media/` with `tools/preview.py`.
- For speed, see [docs/benchmarks.md](docs/benchmarks.md). Measure with nothing else running, and compare with the build before.
- Keep `vendor/` as upstream has it. If a change there cannot be avoided, list it in [THIRD-PARTY.md](THIRD-PARTY.md).
