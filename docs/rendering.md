# Rendering

[tools/preview.py](../tools/preview.py) is a complete renderer in about forty lines of OpenGL. This is what it does.

## GPU path

After `ui.update`, upload:

| Data | When | Shader |
|---|---|---|
| `ui.header`, 32-bit floats | `ui.version` or `ui.samples` changed | storage buffer 0, `Commands` |
| `ui.atlas.bytes`, RGBA8 | it grew, or `ui.epoch` changed | storage buffer 1, `Atlas` |
| `ui.first`, `ui.clock`, the viewport size | every frame | push constants, or uniforms in OpenGL |

Then draw 6 vertices and `ui.draws` instances with [hematite.vert](../shaders/hematite.vert) and
[hematite.frag](../shaders/hematite.frag). There is no vertex buffer. Blend premultiplied colour: `ONE`,
`ONE_MINUS_SRC_ALPHA`. Skip the draw when `ui.draws` is 0.

If only `samples` changed, just the first `ui.plot_end` floats can differ. The atlas only grows within an epoch, so the new
end of it is enough. Keep a buffer until the GPU has finished with it.

Coordinates are pixels from the top left, as in Vulkan. In OpenGL, draw to a texture and the rows are already in
picture order, or flip `gl_Position.y` and `gl_FragCoord.y`.

Two optional inputs, as preprocessor defines:

- `HEMATITE_SCENE`: the finished picture as a sampler at binding 2, for `backdrop-filter: blur()`
- `HEMATITE_DEPTH`: linear view depth as a sampler at binding 3, so that the world covers `data-world` labels

```sh
glslc --target-env=vulkan1.2 -DHEMATITE_SCENE shaders/hematite.frag -o hematite.frag.spv
```

### Command stream

Offsets count groups of four floats. Group 0 is the identity transform. Chart histories and motion records follow it,
and drawing starts at `ui.first` with eight groups for each instance:

| Group | Content |
|---|---|
| 0 | x, y, width, height |
| 1, 2 | colours at the left and right edge |
| 3 | motion record, kind, corner radius, border width or blur |
| 4 | atlas offset as bits, width, height, slice or chart offset |
| 5 | clip rectangle |
| 6 | border colour |
| 7 | backdrop blur, effect, mask |

Kinds: 0 box, 1 glyph, 2 picture, 3 shadow, 4 outline, 5 chart.

## Software path

`ui.pixels` holds premultiplied RGBA8 for the part of the screen in `ui.header[0..4]`: x, y, width, height. Upload it when
`ui.version` changes and draw it over the picture. Of the effects that need the scene, `ui.header` lists only the
rectangles; the included shaders do not draw them.

## Measuring

Set `ui.profile` to add up `style_ns`, `layout_ns` and `draw_ns`. `layouts` and `paints` count work: they should not grow
while nothing but a GPU animation is running.
