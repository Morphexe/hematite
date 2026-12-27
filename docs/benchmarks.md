# Benchmarks

Times are microseconds. A frame at 60 Hz has 16,667. Measured on 27 December 2026 with the version after Hematite 0.1.0 and Blood 0.0.23,
on a Ryzen 9 7950X and a GeForce RTX 4090 (driver 621.14) under Windows 11, with nothing else scheduled on the machine.
Expect other hardware to be slower. The pages are the [examples](../examples).

## CPU: GPU path

| Page | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances | Commands | Atlas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rpg 1080p | 0.010 | 26.8 | 41.8 | 14.3 | 6.0 | 6.8 | 105 | 14 KB | 80 KB |
| rpg 4K | 0.011 | 27.1 | 32.0 | 14.1 | 5.7 | 6.8 | 105 | 14 KB | 80 KB |
| shop 1080p | 0.013 | 29.3 | 45.1 | 7.2 | 11.0 | 10.9 | 173 | 22 KB | 31 KB |
| shop 4K | 0.013 | 29.1 | 52.4 | 7.2 | 10.8 | 10.9 | 173 | 22 KB | 31 KB |
| vitals 1080p | 0.008 | 19.5 | 27.0 | 5.8 | 8.6 | 4.8 | 60 | 11 KB | 66 KB |
| vitals 4K | 0.009 | 19.6 | 25.3 | 5.9 | 8.7 | 4.8 | 60 | 11 KB | 66 KB |

- **Idle frame**: `ui.update` when no value changed. In `vitals` the heart keeps beating, because the shader moves it.
  Over 100,000 idle frames for each page, the display list was never rebuilt and the page needed no allocation.
- **One value changed**: a new number in the page on every frame. Only styles and boxes that it touches are done again,
  then the display list is written anew. Style, Layout and Display list are means of its parts.
- **Commands** and **Atlas** are the sizes of the two buffers.

## CPU: long lists

`shop` at 1080p with more rows, and one value outside the list changing on every frame:

| Rows in the list | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0.013 | 30.8 | 48.0 | 7.3 | 11.6 | 11.6 | 173 |
| 100 | 0.051 | 90.8 | 118 | 10.4 | 42.7 | 38.4 | 173 |
| 1000 | 0.421 | 718 | 795 | 32.5 | 367 | 321 | 173 |

Rows out of sight are not drawn, so the GPU does the same work for 10 rows as for 1000. The CPU still visits every box to
place it, about 0.7 µs for each row. Version 0.1.0 did everything again at each change and took 8.0 ms for 1000 rows.

`hematite/lockstep_tests.blood` compares partial updates with full ones after random actions. They have to be the same
bit for bit.

## CPU: software painter

| Page | Software, one value changed | p99 | Of that, painting |
|---|---:|---:|---:|
| rpg 1080p | 2,803 | 4,005 | 2,460 |
| rpg 4K | 5,905 | 10,471 | 5,801 |
| shop 1080p | 7,819 | 8,187 | 7,429 |
| shop 4K | 7,649 | 8,025 | 7,309 |
| vitals 1080p | 2,489 | 3,966 | 2,330 |
| vitals 4K | 5,555 | 10,233 | 5,591 |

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
