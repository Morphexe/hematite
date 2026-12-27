# Benchmarks

Times are microseconds. A frame at 60 Hz has 16,667. Measured on 27 December 2026 with Hematite 0.1.0 and Blood 0.0.23,
on a Ryzen 9 7950X and a GeForce RTX 4090 (driver 621.14) under Windows 11, with nothing else scheduled on the machine.
Expect other hardware to be slower. The pages are the [examples](../examples).

## CPU: GPU path

| Page | Idle frame | One value changed | p99 | Style | Layout | Display list | Instances | Commands | Atlas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rpg 1080p | 0.066 | 168 | 234 | 128 | 35.2 | 9.1 | 105 | 14 KB | 80 KB |
| rpg 4K | 0.067 | 168 | 234 | 128 | 35.0 | 9.1 | 105 | 14 KB | 80 KB |
| shop 1080p | 0.070 | 150 | 250 | 103 | 36.0 | 14.6 | 212 | 27 KB | 33 KB |
| shop 4K | 0.072 | 155 | 210 | 107 | 35.7 | 14.7 | 212 | 27 KB | 33 KB |
| vitals 1080p | 0.064 | 81.7 | 122 | 52.9 | 25.1 | 5.7 | 60 | 11 KB | 66 KB |
| vitals 4K | 0.065 | 83.1 | 154 | 55.3 | 25.9 | 6.1 | 60 | 11 KB | 66 KB |

- **Idle frame**: `ui.update` when no value changed. In `vitals` the heart keeps beating, because the shader moves it.
  Over 100,000 idle frames for each page, the display list was never rebuilt and the page needed no allocation. (The benchmark
  counts six, all from its own list of 100 results.)
- **One value changed**: a new number in the page on every frame, the worst case. Bindings, style, layout and the
  display list all run again, for the whole page. Style, Layout and Display list are means of its parts.
- **Commands** and **Atlas** are the sizes of the two buffers.

## CPU: long lists

`shop` at 1080p with more rows, and one value outside the list changing on every frame:

| Rows in the list | Idle frame | One value changed | p99 | Instances |
|---|---:|---:|---:|---:|
| 10 | 0.070 | 165 | 236 | 250 |
| 100 | 0.116 | 891 | 1,317 | 2102 |
| 1000 | 0.606 | 8,656 | 9,254 | 21572 |

Cost grows with the page, visible or not: there is no list virtualization. At 1000 rows a change takes about half of a
60 Hz frame, so page long lists yourself.

## CPU: software painter

| Page | Software, one value changed | p99 | Of that, painting |
|---|---:|---:|---:|
| rpg 1080p | 2,741 | 3,937 | 2,492 |
| rpg 4K | 5,961 | 10,748 | 5,869 |
| shop 1080p | 7,917 | 9,278 | 7,599 |
| shop 4K | 7,647 | 7,924 | 7,343 |
| vitals 1080p | 2,527 | 3,560 | 2,372 |
| vitals 4K | 6,045 | 10,622 | 6,110 |

The software painter draws the whole changed area again, so it suits tools, tests and pages that rarely move.

## GPU

| Page | Pixels covered | One draw alone | Back to back | Alone, no blur | Back to back, no blur |
|---|---:|---:|---:|---:|---:|
| rpg 1080p | 81,095 | 13.3 | 5.6 | 4.1 | 0.691 |
| rpg 4K | 81,095 | 11.3 | 4.9 | 3.6 | 0.609 |
| shop 1080p | 255,700 | 20.5 | 16.4 | 4.1 | 2.0 |
| shop 4K | 255,700 | 20.5 | 17.4 | 4.1 | 2.0 |
| vitals 1080p | 132,723 | 16.4 | 8.4 | 4.1 | 0.916 |
| vitals 4K | 132,723 | 15.4 | 8.5 | 4.1 | 0.916 |

- **Alone**: one draw with the GPU idle before and after, including the cost of starting and draining it.
- **Back to back**: the mean of 200 draws in a row, which overlap. A draw inside a game's frame falls between the two.
- These pages have a fixed size in pixels, so 4K covers no more than 1080p. A page that scales with the screen costs more there.
- Blur is `backdrop-filter: blur()`, which reads the scene 81 times for each pixel under a panel. Compile without
  `HEMATITE_SCENE` to drop it.
- Uploads are not included, and the shaders ran in OpenGL. Vulkan was not measured.

## Run them

```sh
python tools/bench.py build
python tools/bench.py cpu
python tools/bench.py gpu       # needs moderngl, numpy and pillow
python tools/bench.py report
```

The tables show medians and 99th percentiles. The CPU benchmark was run twice, and every idle and changed-value median
was within 7% of the first run. [tools/bench.py](../tools/bench.py) and [tools/bench/main.blood](../tools/bench/main.blood)
have the details.
