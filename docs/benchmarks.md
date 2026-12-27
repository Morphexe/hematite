# Benchmarks

Times are microseconds. A frame at 60 Hz has 16,667. Measured on 27 December 2026 with Hematite 0.3.1 and Blood 0.0.23,
on a Ryzen 9 7950X and a GeForce RTX 4090 (driver 621.14) under Windows 11, with nothing else scheduled on the machine.
Expect other hardware to be slower. The pages are the [examples](../examples).

## CPU: GPU path

| Page | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances | Commands | Atlas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rpg 1080p | 0.028 | 16.0 | 19.2 | 4.5 | 5.4 | 5.6 | 105 | 14 KB | 80 KB |
| rpg 4K | 0.025 | 15.9 | 19.1 | 4.4 | 5.4 | 5.6 | 105 | 14 KB | 80 KB |
| shop 1080p | 0.041 | 21.4 | 26.3 | 1.9 | 10.0 | 9.1 | 174 | 22 KB | 31 KB |
| shop 4K | 0.043 | 21.4 | 31.3 | 1.9 | 10.1 | 9.1 | 174 | 22 KB | 31 KB |
| vitals 1080p | 0.007 | 14.2 | 19.3 | 1.7 | 8.2 | 3.9 | 60 | 11 KB | 66 KB |
| vitals 4K | 0.006 | 14.1 | 23.8 | 1.7 | 8.3 | 3.9 | 60 | 11 KB | 66 KB |

- **Idle frame**: `ui.update` when no value changed. In `vitals` the heart keeps beating, because the shader moves it.
  Over 100,000 idle frames for each page, the display list was never rebuilt and the page needed no allocation.
- **One value changed**: a new number in the page on every frame. Only styles and boxes that it touches are done again,
  then the display list is written anew. Style, Layout and Display list are means of its parts.
- **Commands** and **Atlas** are the sizes of the two buffers.

## CPU: long lists

`shop` at 1080p with more rows, and one value outside the list changing on every frame:

| Rows in the list | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0.093 | 22.8 | 37.1 | 1.9 | 10.8 | 9.6 | 174 |
| 100 | 0.060 | 63.8 | 120 | 3.4 | 40.7 | 21.1 | 174 |
| 1000 | 0.416 | 521 | 1,032 | 14.6 | 374 | 164 | 174 |

Rows out of sight are not drawn, so the GPU does the same work for 10 rows as for 1000. The CPU still visits every box,
unless the list has `data-virtual`. Then only rows near the view exist ("windowed" below). Medians of what a player does:

| Action | 10 rows | 100 rows | 1000 rows | 1000, windowed | 100,000, windowed |
|---|---:|---:|---:|---:|---:|
| Change a value outside the list | 21.3 | 58.7 | 504 | 21.6 | 21.8 |
| Move the pointer to another row | 22.4 | 38.7 | 241 | 22.8 | 22.4 |
| Scroll by one row | 14.8 | 42.2 | 248 | 25.1 | 25.3 |
| Select another row | 21.4 | 135 | 1,325 | 29.8 | 30.1 |
| Change one row | 22.3 | 62.7 | 517 | 36.3 | 2,251 |
| Change one row by its number | 23.4 | 61.9 | 504 | 23.3 | 24.0 |
| Type a letter | 62.5 | 326 | 3,113 | 112 | 1,485 |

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
| rpg 1080p | 2,815 | 4,118 | 2,597 |
| rpg 4K | 7,357 | 9,996 | 6,842 |
| shop 1080p | 8,468 | 11,417 | 8,497 |
| shop 4K | 7,720 | 10,470 | 7,637 |
| vitals 1080p | 2,516 | 3,830 | 2,444 |
| vitals 4K | 6,246 | 11,125 | 6,297 |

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
