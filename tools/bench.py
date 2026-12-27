"""Measure Hematite on this machine. Close other programs first.

    python tools/bench.py build
    python tools/bench.py cpu      # Ui.update, writes build/bench/cpu.json
    python tools/bench.py gpu      # the draw, by OpenGL timer query, writes build/bench/gpu.json
    python tools/bench.py report   # prints Markdown tables

gpu needs moderngl, numpy and pillow. See docs/benchmarks.md for what is measured.
"""
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT/"tools")]
import replay  # noqa: E402

OUT = ROOT/"build/bench"
EXE = OUT/("bench.exe" if os.name == "nt" else "bench")
PAGES = {"rpg": "health", "shop": "coins", "vitals": "rate"}
SIZES = {"1080p": (1920, 1080), "4K": (3840, 2160)}
REPEAT, BATCHES = 200, 60


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    replay.build()
    blood = os.environ.get("BLOOD") or shutil.which("blood")
    subprocess.run([blood, "build", "bench.main", "-o", str(EXE)], cwd=ROOT, check=True)


def folder(page, painter):
    """A copy of an example, without data-render for the software painter."""
    to = OUT/f"{page}-{painter}"
    shutil.copytree(ROOT/"examples"/page, to, dirs_exist_ok=True)
    if painter == "software":
        html = (to/"index.html").read_text(encoding="utf8")
        (to/"index.html").write_text(html.replace(' data-render="gpu"', ""), encoding="utf8")
    return to


def cpu():
    rows = []
    plan = [(page, painter, size, 8) for page in PAGES for painter in ("gpu", "software") for size in SIZES]
    plan += [("shop", "gpu", "1080p", n) for n in (10, 100, 1000)]
    for page, painter, size, items in plan:
        run = subprocess.run([EXE, folder(page, painter), PAGES[page], *map(str, SIZES[size]), str(items)],
                             capture_output=True, encoding="utf8")
        if run.returncode:
            sys.exit(run.stderr)
        fields = {k: int(v) for k, v in (f.split("=") for f in run.stderr.split())}
        rows.append(dict(page=page, painter=painter, size=size, rows=items, **fields))
    (OUT/"cpu.json").write_text(json.dumps(rows, indent=1))


def gpu():
    import numpy as np
    import preview
    args = SimpleNamespace(size=None, inspect=None, style=[], software=False, png=None)
    rows = []
    for page in PAGES:
        source = ROOT/"examples"/page
        for size, (width, height) in SIZES.items():
            case = {**json.loads((source/"case.json").read_text(encoding="utf8")), "width": width, "height": height}
            request, _ = replay.prepare(case, args, source, None)
            path = OUT/f"{page}-{size}"
            request["steps"].append({**replay.command("advance", 0), "op": "frame", "value": str(path)})
            if replay.execute(request, OUT)[-1]["error"]:
                sys.exit(f"{page}: replay failed")
            for blur in (True, False):
                view = preview.Renderer(width, height, source/case["scene"], blur)
                view.upload(Path(f"{path}.commands").read_bytes(), Path(f"{path}.atlas").read_bytes())
                query, times = view.gl.query(time=True), []
                # Many draws in one query keep the clocks up; the first batches only warm up.
                for batch in range(BATCHES+20):
                    with query:
                        for _ in range(REPEAT):
                            view.submit()
                    if batch >= 20:
                        times.append(query.elapsed/REPEAT)
                    else:
                        query.elapsed
                # One draw by itself, with the GPU drained before and after it.
                alone = []
                for _ in range(400):
                    view.gl.finish()
                    with query:
                        view.submit()
                    alone.append(query.elapsed)
                view.target.clear()
                view.submit()
                covered = np.frombuffer(view.target.read(components=4, alignment=1), "u1")[3::4]
                if view.gl.error != "GL_NO_ERROR" or not covered.any():
                    sys.exit(f"{page}: nothing was drawn")
                times.sort()
                rows.append(dict(page=page, size=size, blur=blur, instances=view.draws, gpu=view.gl.info["GL_RENDERER"],
                                 driver=view.gl.info["GL_VERSION"], p50=statistics.median(times), p99=times[int((BATCHES-1)*.99)],
                                 alone=statistics.median(alone), pixels=int((covered > 0).sum())))
                view.gl.release()
    (OUT/"gpu.json").write_text(json.dumps(rows, indent=1))


def us(ns):
    v = ns/1000
    return f"{v:,.0f}" if v >= 100 else f"{v:.1f}" if v >= 1 else f"{v:.3f}"


def table(head, rows):
    print("| "+" | ".join(head)+" |\n|---|"+"---:|"*(len(head)-1))
    for row in rows:
        print("| "+" | ".join(map(str, row))+" |")
    print()


def report():
    c = json.loads((OUT/"cpu.json").read_text())
    g = json.loads((OUT/"gpu.json").read_text())
    pages = [r for r in c if r["rows"] == 8]
    table(["Page", "Idle frame", "One value changed", "p99", "Style", "Layout", "Display list", "Instances", "Commands", "Atlas"],
          [[f"{r['page']} {r['size']}", us(r["idle_p50"]), us(r["change_p50"]), us(r["change_p99"]), us(r["style"]), us(r["layout"]), us(r["paint"]),
            r["instances"], f"{r['commands']/1024:.0f} KB", f"{r['atlas']/1024:.0f} KB"] for r in pages if r["painter"] == "gpu"])
    table(["Page", "Software, one value changed", "p99", "Of that, painting"],
          [[f"{r['page']} {r['size']}", us(r["change_p50"]), us(r["change_p99"]), us(r["paint"])] for r in pages if r["painter"] == "software"])
    table(["Rows in the list", "Idle frame", "One value changed", "p99", "Instances"],
          [[r["rows"], us(r["idle_p50"]), us(r["change_p50"]), us(r["change_p99"]), r["instances"]] for r in c if r["rows"] != 8])
    table(["Page", "Pixels covered", "One draw alone", "Back to back", "Alone, no blur", "Back to back, no blur"],
          [[f"{a['page']} {a['size']}", f"{a['pixels']:,}", us(a["alone"]), us(a["p50"]), us(b["alone"]), us(b["p50"])] for a, b in zip(g[::2], g[1::2])])
    print(g[0]["gpu"], g[0]["driver"])
    print("idle allocations", {r["page"]: r["idle_allocs"] for r in pages if r["painter"] == "gpu"},
          "rebuilds", {r["page"]: r["idle_rebuilt"] for r in pages if r["painter"] == "gpu"})


if __name__ == "__main__":
    steps = dict(build=build, cpu=cpu, gpu=gpu, report=report)
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        sys.exit(__doc__)
    steps[sys.argv[1]]()
