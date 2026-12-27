"""Play a scenario through the GPU shaders, offscreen, and save a GIF, MP4 or PNG.

    python -m pip install moderngl numpy pillow
    python tools/preview.py examples/rpg/case.json out.gif

This is also a small reference renderer: it uploads the command stream and the
atlas, binds the finished scene and issues one instanced draw. It needs OpenGL 4.3
buffers and GLSL 4.60. MP4 needs ffmpeg on PATH; so do GIFs, for a good palette.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace

import moderngl
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import replay  # noqa: E402

GLIDE = 0.35  # seconds the drawn pointer takes to reach the next target


def expand(steps, fps):
    """Cut every advance into frames and ask for the display list after each one."""
    out, owed = [], 0.0
    for step in steps:
        if "advance" not in step:
            out.append({k: v for k, v in step.items() if k != "expect"})
            continue
        owed += step["advance"]*fps/1000
        for _ in range(int(owed)):
            out += [{"advance": 1000/fps}, "frame"]
        owed -= int(owed)
    return out


def requests(case, folder, job, fps):
    args = SimpleNamespace(size=None, inspect=None, style=[], software=False, png=None)
    steps, count = [], 0
    for step in expand(case["steps"], fps):
        if step == "frame":
            command = replay.command("advance", 0)
            command.update(op="frame", value=str(job/f"{count:05d}"))
            steps.append(command)
            count += 1
        else:
            request, _ = replay.prepare({**case, "steps": [step]}, args, folder, None)
            steps += request["steps"]
    request, _ = replay.prepare({**case, "steps": [{"advance": 0}]}, args, folder, None)
    request["steps"] = steps
    return request


def pointers(rows, steps, fps):
    """Pointer position per frame, gliding ahead of each jump."""
    raw = [row["pointer"] for row, step in zip(rows, steps) if step["op"] == "frame"]
    path = [list(p) for p in raw]
    n = max(1, round(GLIDE*fps))
    for i in range(1, len(raw)):
        if raw[i] == raw[i-1] or raw[i][0] < 0 or raw[i-1][0] < 0:
            continue
        for k in range(max(0, i-n), i):
            t = (k-(i-n))/n
            t = t*t*(3-2*t)
            path[k] = [a+(b-a)*t for a, b in zip(raw[i-1], raw[i])]
    return path


class Renderer:
    def __init__(self, width, height, scene, blur=True):
        self.size = (width, height)
        self.gl = moderngl.create_standalone_context(require=430)
        picture = Image.open(scene).convert("RGB") if scene else Image.new("RGB", self.size, "#17100f")
        fit = max(width/picture.width, height/picture.height)
        picture = picture.resize((round(picture.width*fit), round(picture.height*fit)), Image.LANCZOS)
        self.scene = picture.crop((0, 0, width, height))
        texture = self.gl.texture(self.size, 3, self.scene.tobytes(), alignment=1)
        texture.repeat_x = texture.repeat_y = False
        texture.use(2)
        define = "#version 460\n"+("#define HEMATITE_SCENE" if blur else "")
        vert, frag = ((ROOT/f"shaders/hematite.{s}").read_text(encoding="utf8").replace("#version 460", define, 1)
                      for s in ("vert", "frag"))
        self.program = self.gl.program(vertex_shader=vert, fragment_shader=frag)
        self.vao = self.gl.vertex_array(self.program, [])
        self.target = self.gl.framebuffer([self.gl.texture(self.size, 4)])
        self.atlas = self.commands = None

    def upload(self, commands, atlas):
        first, draws = np.frombuffer(commands, "<u4", 2)
        clock = np.frombuffer(commands, "<f4", 1, 8)[0]
        if self.commands:
            self.commands.release()
        self.commands = self.gl.buffer(commands[16:])
        self.commands.bind_to_storage_buffer(0)
        if atlas:
            if self.atlas:
                self.atlas.release()
            self.atlas = self.gl.buffer(atlas)
            self.atlas.bind_to_storage_buffer(1)
        for name, value in dict(VIEWPORT=self.size, FIRST=int(first), TIME=float(clock)).items():
            if name in self.program:
                self.program[name].value = value
        self.draws = int(draws)
        self.target.use()
        self.gl.enable(moderngl.BLEND)
        self.gl.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA

    def submit(self):
        self.vao.render(moderngl.TRIANGLES, vertices=6, instances=self.draws)

    def draw(self, commands, atlas):
        self.upload(commands, atlas)
        self.target.clear()
        self.submit()
        # The shader puts the first row at the bottom of clip space, as Vulkan does at
        # the top, so rows arrive in picture order.
        data = np.frombuffer(self.target.read(components=4, alignment=1), "u1").reshape(self.size[1], self.size[0], 4)
        rgb = data[..., :3]+np.asarray(self.scene, "f4")*(1-data[..., 3:]/255)
        return Image.fromarray(np.clip(rgb+0.5, 0, 255).astype("u1"))


def arrow(picture, x, y):
    if x < 0:
        return
    shape = [(0, 0), (0, 17), (4, 13), (7, 20), (10, 19), (7, 12), (12, 12)]
    ImageDraw.Draw(picture).polygon([(x+a, y+b) for a, b in shape], fill="white", outline="black")


def encode(job, output, fps):
    source = ["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", str(job/"out-%05d.png")]
    if output.suffix == ".gif":
        source += ["-vf", "split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"]
    else:
        source += ["-pix_fmt", "yuv420p", "-crf", "18"]
    subprocess.run([*source, str(output)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenario", type=Path)
    parser.add_argument("output", type=Path, help=".gif, .mp4, or .png for one frame")
    parser.add_argument("--fps", type=int, default=25)
    parser.add_argument("--at", type=float, help="second to save as PNG; the last frame by default")
    args = parser.parse_args()
    if args.output.suffix not in (".gif", ".mp4", ".png"):
        parser.error("output must end in .gif, .mp4 or .png")
    if args.output.suffix != ".png" and not shutil.which("ffmpeg"):
        parser.error("ffmpeg is not on PATH")
    case = json.loads(args.scenario.read_text(encoding="utf-8"))
    folder = args.scenario.parent.resolve()
    with tempfile.TemporaryDirectory(prefix="hematite-") as tmp:
        job = Path(tmp)
        request = requests(case, folder, job, args.fps)
        rows = replay.execute(request, job)
        if rows[-1]["error"]:
            sys.exit(f"step {rows[-1]['step']}: {rows[-1]['error']}")
        path = pointers(rows, request["steps"], args.fps)
        view = Renderer(case["width"], case["height"], folder/case["scene"] if "scene" in case else None)
        last = len(path)-1
        wanted = min(last, round(args.at*args.fps)) if args.at is not None else last
        for i, at in enumerate(path):
            atlas = job/f"{i:05d}.atlas"
            picture = view.draw((job/f"{i:05d}.commands").read_bytes(), atlas.read_bytes() if atlas.exists() else None)
            if args.output.suffix == ".png":
                if i == wanted:
                    picture.save(args.output)
                    break
            else:
                arrow(picture, *at)
                picture.save(job/f"out-{i:05d}.png", compress_level=1)
        if args.output.suffix != ".png":
            encode(job, args.output.resolve(), args.fps)


if __name__ == "__main__":
    main()
