# Benchmarks

Times are microseconds. A frame at 60 Hz has 16,667. Measured on 27 December 2026 with the version after Hematite 0.2.0 and Blood 0.0.23,
on a Ryzen 9 7950X and a GeForce RTX 4090 (driver 621.14) under Windows 11, with nothing else scheduled on the machine.
Expect other hardware to be slower. The pages are the [examples](../examples).

## CPU: GPU path

| Page | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances | Commands | Atlas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rpg 1080p | 0.024 | 26.3 | 35.5 | 13.7 | 5.5 | 6.9 | 105 | 14 KB | 80 KB |
| rpg 4K | 0.028 | 26.4 | 37.4 | 13.7 | 5.5 | 6.9 | 105 | 14 KB | 80 KB |
| shop 1080p | 0.040 | 28.4 | 39.1 | 7.0 | 10.3 | 10.8 | 174 | 22 KB | 31 KB |
| shop 4K | 0.047 | 28.4 | 36.7 | 7.0 | 10.1 | 11.0 | 174 | 22 KB | 31 KB |
| vitals 1080p | 0.007 | 18.9 | 25.5 | 5.8 | 8.1 | 4.8 | 60 | 11 KB | 66 KB |
| vitals 4K | 0.006 | 18.9 | 30.2 | 5.9 | 8.2 | 4.7 | 60 | 11 KB | 66 KB |

- **Idle frame**: `ui.update` when no value changed. In `vitals` the heart keeps beating, because the shader moves it.
  Over 100,000 idle frames for each page, the display list was never rebuilt and the page needed no allocation.
- **One value changed**: a new number in the page on every frame. Only styles and boxes that it touches are done again,
  then the display list is written anew. Style, Layout and Display list are means of its parts.
- **Commands** and **Atlas** are the sizes of the two buffers.

## CPU: long lists

`shop` at 1080p with more rows, and one value outside the list changing on every frame:

| Rows in the list | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0.040 | 29.4 | 38.2 | 6.9 | 10.7 | 11.4 | 174 |
| 100 | 0.060 | 84.8 | 253 | 10.8 | 43.0 | 40.6 | 174 |
| 1000 | 0.433 | 664 | 1,073 | 26.8 | 351 | 327 | 174 |

Rows out of sight are not drawn, so the GPU does the same work for 10 rows as for 1000. The CPU still visits every box,
unless the list has `data-virtual`. Then only rows near the view exist ("windowed" below). Medians of what a player does:

| Action | 10 rows | 100 rows | 1000 rows | 1000, windowed | 100,000, windowed |
|---|---:|---:|---:|---:|---:|
| Change a value outside the list | 28.8 | 78.7 | 630 | 27.8 | 28.4 |
| Move the pointer to another row | 30.6 | 59.5 | 368 | 29.9 | 30.4 |
| Scroll by one row | 21.6 | 64.2 | 375 | 35.4 | 35.6 |
| Select another row | 31.3 | 197 | 1,956 | 46.4 | 46.9 |
| Type a letter | 145 | 839 | 7,089 | 167 | 343 |
| Change one row | 32.2 | 88.6 | 739 | 82.3 | 6,046 |

- **Select another row** marks every row with that key, a tenth of them here. In a window, those in view.
- **Type a letter** filters: it reads every row, and an ordinary list then hides or shows each.
- **Change one row** is `ui.list` with one new number. It compares all rows with the old ones, which is most of the time
  for 100,000. In version 0.2.0 it took a reload, 2.5 ms for 10 rows and 11 ms for 1000.

`hematite/lockstep_tests.blood` compares partial updates with full ones after random actions. They have to be the same
bit for bit.

## CPU: software painter

| Page | Software, one value changed | p99 | Of that, painting |
|---|---:|---:|---:|
| rpg 1080p | 2,959 | 4,207 | 2,675 |
| rpg 4K | 6,347 | 11,879 | 6,541 |
| shop 1080p | 7,895 | 13,785 | 8,416 |
| shop 4K | 10,182 | 12,618 | 9,656 |
| vitals 1080p | 3,313 | 4,509 | 2,946 |
| vitals 4K | 5,819 | 9,504 | 5,871 |

The software painter draws the whole changed area again, so it suits tools, tests and pages that rarely move.

## GPU

| Page | Pixels covered | One draw alone | Back to back | Alone, no blur | Back to back, no blur |
|---|---:|---:|---:|---:|---:|
| rpg 1080p | 81,095 | 13.3 | 5.5 | 3.1 | 0.691 |
| rpg 4K | 81,095 | 11.3 | 4.9 | 3.1 | 0.604 |
| shop 1080p | 255,700 | 20.5 | 16.2 | 4.1 | 2.0 |
| shop 4K | 255,700 | 20.5 | 16.0 | 4.1 | 2.0 |
| vitals 1080p | 132,723 | 15.4 | 8.4 | 4.1 | 0.911 |
| vitals 4K | 132,723 | 15.4 | 8.5 | 4.1 | 0.916 |

- **Alone**: one draw with the GPU idle before and after, including the cost of starting and draining it.
- **Back to back**: the mean of 200 draws in a row, which overlap. A draw inside a game's frame falls between the two.
- These pages have a fixed size in pixels, so 4K covers no more than 1080p. A page that scales with the screen costs more there.
- Blur is `backdrop-filter: blur()`, which reads the scene 81 times for each pixel under a panel. Compile without
  `HEMATITE_SCENE` to drop it.
- Uploads are not included, and the shaders ran in OpenGL. Vulkan was not measured.

## Run them

```sh
blood run --release bench.main
python tools/bench_gpu.py       # needs moderngl, numpy and pillow
```

The tables show medians and 99th percentiles. Two more runs of the CPU benchmark gave the same picture; medians vary by up to
a tenth when the machine is quiet. [tools/bench/main.blood](../tools/bench/main.blood) and [tools/bench_gpu.py](../tools/bench_gpu.py)
have the details.
