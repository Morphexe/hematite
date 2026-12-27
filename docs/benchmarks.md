# Benchmarks

Times are microseconds. A frame at 60 Hz has 16,667. Measured on 27 December 2026 with the version after Hematite 0.2.0 and Blood 0.0.23,
on a Ryzen 9 7950X and a GeForce RTX 4090 (driver 621.14) under Windows 11, with nothing else scheduled on the machine.
Expect other hardware to be slower. The pages are the [examples](../examples).

## CPU: GPU path

| Page | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances | Commands | Atlas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rpg 1080p | 0.023 | 25.2 | 42.6 | 13.8 | 5.8 | 5.8 | 105 | 14 KB | 80 KB |
| rpg 4K | 0.025 | 25.4 | 46.6 | 14.4 | 6.0 | 5.9 | 105 | 14 KB | 80 KB |
| shop 1080p | 0.056 | 27.2 | 42.2 | 7.0 | 10.7 | 9.4 | 174 | 22 KB | 31 KB |
| shop 4K | 0.067 | 27.4 | 36.8 | 7.0 | 10.7 | 9.3 | 174 | 22 KB | 31 KB |
| vitals 1080p | 0.006 | 18.8 | 31.6 | 5.9 | 8.6 | 4.0 | 60 | 11 KB | 66 KB |
| vitals 4K | 0.006 | 18.6 | 28.4 | 5.8 | 8.5 | 3.9 | 60 | 11 KB | 66 KB |

- **Idle frame**: `ui.update` when no value changed. In `vitals` the heart keeps beating, because the shader moves it.
  Over 100,000 idle frames for each page, the display list was never rebuilt and the page needed no allocation.
- **One value changed**: a new number in the page on every frame. Only styles and boxes that it touches are done again,
  then the display list is written anew. Style, Layout and Display list are means of its parts.
- **Commands** and **Atlas** are the sizes of the two buffers.

## CPU: long lists

`shop` at 1080p with more rows, and one value outside the list changing on every frame:

| Rows in the list | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0.042 | 28.3 | 41.6 | 7.0 | 11.3 | 9.7 | 174 |
| 100 | 0.060 | 69.1 | 99.9 | 8.9 | 40.4 | 20.4 | 174 |
| 1000 | 0.416 | 519 | 745 | 21.0 | 350 | 156 | 174 |

Rows out of sight are not drawn, so the GPU does the same work for 10 rows as for 1000. The CPU still visits every box,
unless the list has `data-virtual`. Then only rows near the view exist ("windowed" below). Medians of what a player does:

| Action | 10 rows | 100 rows | 1000 rows | 1000, windowed | 100,000, windowed |
|---|---:|---:|---:|---:|---:|
| Change a value outside the list | 27.7 | 65.0 | 514 | 29.0 | 27.8 |
| Move the pointer to another row | 28.6 | 45.9 | 252 | 28.8 | 29.2 |
| Scroll by one row | 20.0 | 50.5 | 259 | 33.8 | 33.9 |
| Select another row | 29.3 | 173 | 1,706 | 45.4 | 44.9 |
| Change one row | 28.8 | 69.4 | 531 | 43.0 | 2,283 |
| Change one row by its number | 29.8 | 68.2 | 512 | 29.2 | 59.8 |
| Type a letter | 101 | 589 | 5,254 | 131 | 1,325 |

- **Select another row** marks every row with that key, a tenth of them here. In a window, those in view.
- **Change one row** is `ui.list` with one new number. It compares all rows with the old ones, which is most of the time
  for 100,000. **By its number** is `ui.list_row`, which does not.
- **Type a letter** filters. An ordinary list hides or shows each row. A window reads the text of every row for the first
  letter, 0.5 ms for 1000 and 30 ms for 100,000, and remembers it: later letters are the median here.

`hematite/lockstep_tests.blood` compares partial updates with full ones after random actions. They have to be the same
bit for bit.

## CPU: software painter

| Page | Software, one value changed | p99 | Of that, painting |
|---|---:|---:|---:|
| rpg 1080p | 2,988 | 4,099 | 2,613 |
| rpg 4K | 6,246 | 10,806 | 6,028 |
| shop 1080p | 7,634 | 7,999 | 7,231 |
| shop 4K | 7,723 | 10,067 | 7,469 |
| vitals 1080p | 2,545 | 3,953 | 2,371 |
| vitals 4K | 5,819 | 10,470 | 5,841 |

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
