#version 460
// One instance per box, glyph run piece, picture or chart: draw(6, ui.draws).
// Motion is evaluated here from the clock, so a steady animation uploads nothing.
// See docs/rendering.md for the buffers. Compiles for Vulkan, and for OpenGL 4.6.
#ifdef VULKAN
layout(push_constant) uniform Push { vec2 viewport; uint first; float time; } pc;
#define FIRST pc.first
#define VIEWPORT pc.viewport
#define TIME pc.time
#else
uniform vec2 VIEWPORT;
uniform uint FIRST;
uniform float TIME;
#define gl_VertexIndex gl_VertexID
#define gl_InstanceIndex gl_InstanceID
#endif

layout(std430, binding=0) readonly buffer Commands { vec4 record[]; };

layout(location=0) out vec2 uv;
layout(location=1) flat out uint draw;
layout(location=2) flat out vec4 ink;
layout(location=3) flat out vec4 other;
layout(location=4) flat out float depth;
layout(location=5) flat out float fade;

float curve(float u, vec4 c) {
    if (c.xy == vec2(0) && c.zw == vec2(1)) return u;
    float lo = 0.0, hi = 1.0, t = u;
    // Bisection to the precision of a float; the bound only guards against odd input.
    for (int i = 0; i < 32 && t > lo && t < hi; ++i) {
        float q = 1.0-t;
        float x = 3.0*q*t*(q*c.x + t*c.z) + t*t*t;
        if (x == u) break;
        if (x < u) lo = t; else hi = t;
        t = (lo+hi)*0.5;
    }
    return 3.0*(1.0-t)*t*((1.0-t)*c.y + t*c.w) + t*t*t;
}

void main() {
    const vec2 corners[6] = vec2[](vec2(0,0),vec2(1,0),vec2(1,1),vec2(0,0),vec2(1,1),vec2(0,1));
    uv = corners[gl_VertexIndex];
    draw = FIRST + uint(gl_InstanceIndex)*8u;
    vec4 box = record[draw];
    vec2 xy = box.xy + uv*box.zw;
    depth = 0.0;
    ink = record[draw+1u];
    other = record[draw+2u];
    vec4 meta = record[draw+3u];
    uint node = uint(meta.x);
    float alpha = 1.0;
    while (node != 0u) {
        vec4 parent = record[node];
        vec4 anchor = record[node+1u];
        vec4 scale = record[node+2u];
        float opacity = parent.w;
        if (parent.z > 0.0) depth = parent.z;
        uint at = node+3u;
        for (uint j = 0u; j < uint(parent.y); j++) {
            vec4 timing = record[at];
            vec4 opts = record[at+1u];
            uint k = at+2u;
            at = k + 4u*uint(opts.x);
            float progress = (TIME-timing.y)/timing.z;
            if (opts.w > 0.0) progress = 0.0;
            bool end = timing.w >= 0.0 && progress >= timing.w;
            if ((end && opts.y < 2.0) || (progress < 0.0 && (int(opts.y)&1) == 0)) continue;
            progress = end ? timing.w : max(progress,0.0);
            float turn = floor(progress);
            if (end && turn == progress && turn > 0.0) turn--;
            float t = progress-turn;
            if (((int(opts.z)&1) != 0) != (opts.z >= 2.0 && mod(turn,2.0) == 1.0)) t = 1.0-t;
            while (k+8u < at && record[k+4u].x < t) k += 4u;
            uint l = min(k+4u,at-4u);
            vec4 a = record[k], b = record[l];
            float f = b.x > a.x ? curve(clamp((t-a.x)/(b.x-a.x),0.0,1.0),record[k+2u]) : 0.0;
            uint flags = uint(timing.x);
            if ((flags&1u) != 0u) {
                vec4 tr = mix(record[k+1u],record[l+1u],f);
                anchor.zw = tr.xy;
                scale.xyz = vec3(tr.zw,mix(a.z,b.z,f));
            }
            if ((flags&2u) != 0u) opacity = mix(a.y,b.y,f);
            if (((flags&4u) != 0u && meta.y == 0.0 && node == uint(meta.x)) || ((flags&8u) != 0u && meta.y == 1.0))
                ink = other = mix(record[k+3u],record[l+3u],f);
            if ((flags&16u) != 0u && meta.y == 0.0 && node == uint(meta.x)) xy.x = box.x + uv.x*mix(a.w,b.w,f);
        }
        alpha *= opacity;
        float angle = radians(scale.z);
        float c = cos(angle), s = sin(angle);
        xy = anchor.xy + anchor.zw + mat2(c,s,-s,c)*((xy-anchor.xy)*scale.xy);
        node = uint(parent.x);
    }
    fade = alpha;
    ink.a *= alpha;
    other.a *= alpha;
    gl_Position = vec4(xy*2.0/VIEWPORT-1.0,0.0,1.0);
}
