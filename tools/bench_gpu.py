"""Time the draw itself by OpenGL timer query, and print a Markdown table. Close other programs first.

    python -m pip install moderngl numpy pillow
    python tools/bench_gpu.py

The CPU side is tools/bench. See docs/benchmarks.md for what is measured.
"""
import json
from pathlib import Path
import statistics
import sys
import tempfile

import numpy as np

import preview

SIZES = {"1080p": (1920, 1080), "4K": (3840, 2160)}
REPEAT, BATCHES = 200, 60


def measure(view, commands, atlas):
    """Median nanoseconds of a draw alone and of one in a row of draws, and the pixels covered."""
    view.upload(commands, atlas)
    query, row, alone = view.gl.query(time=True), [], []
    # Many draws in one query keep the clocks up; the first batches only warm up.
    for batch in range(BATCHES+20):
        with query:
            for _ in range(REPEAT):
                view.submit()
        elapsed = query.elapsed/REPEAT
        if batch >= 20:
            row.append(elapsed)
    for _ in range(400):
        view.gl.finish()
        with query:
            view.submit()
        alone.append(query.elapsed)
    view.target.clear()
    view.submit()
    covered = np.frombuffer(view.target.read(components=4, alignment=1), "u1")[3::4]
    if view.gl.error != "GL_NO_ERROR" or not covered.any():
        sys.exit("nothing was drawn")
    return statistics.median(alone), statistics.median(row), int((covered > 0).sum())


def us(ns):
    return f"{ns/1000:.1f}" if ns >= 1000 else f"{ns/1000:.3f}"


def main():
    print("| Page | Pixels covered | One draw alone | Back to back | Alone, no blur | Back to back, no blur |\n|---|---:|---:|---:|---:|---:|")
    with tempfile.TemporaryDirectory(prefix="hematite-") as tmp:
        for page in ("rpg", "shop", "vitals"):
            source = preview.ROOT/"examples"/page
            for size, (width, height) in SIZES.items():
                case = {**json.loads((source/"case.json").read_text(encoding="utf8")), "width": width, "height": height}
                path = Path(tmp)/f"{page}-{size}"
                case["steps"].append({"frame": str(path)})
                preview.replay(case, source, Path(tmp))
                cells = []
                for blur in (True, False):
                    view = preview.Renderer(width, height, source/case["scene"], blur)
                    alone, row, pixels = measure(view, Path(f"{path}.commands").read_bytes(), Path(f"{path}.atlas").read_bytes())
                    cells += [us(alone), us(row)]
                    info = view.gl.info
                    view.gl.release()
                print(f"| {page} {size} | {pixels:,} | {' | '.join(cells)} |")
    print(f"\n{info['GL_RENDERER']}, {info['GL_VERSION']}")


if __name__ == "__main__":
    main()
