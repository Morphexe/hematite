#version 460
// Writes premultiplied colour: blend with ONE, ONE_MINUS_SRC_ALPHA.
// Define HEMATITE_SCENE to bind the finished picture for backdrop-filter: blur(),
// and HEMATITE_DEPTH to bind linear view depth for data-world labels.
#ifdef VULKAN
layout(push_constant) uniform Push { vec2 viewport; uint first; float time; } pc;
#define FIRST pc.first
#define VIEWPORT pc.viewport
#define TIME pc.time
#else
uniform vec2 VIEWPORT;
uniform float TIME;
#endif

layout(std430, binding=0) readonly buffer Commands { vec4 record[]; };
layout(std430, binding=1) readonly buffer Atlas { uint texels[]; };
#ifdef HEMATITE_SCENE
layout(binding=2) uniform sampler2D scene;
#endif
#ifdef HEMATITE_DEPTH
layout(binding=3) uniform sampler2D sceneDepth;
#endif

layout(location=0) in vec2 uv;
layout(location=1) flat in uint draw;
layout(location=2) flat in vec4 ink;
layout(location=3) flat in vec4 other;
layout(location=4) flat in float depth;
layout(location=5) flat in float fade;

layout(location=0) out vec4 pixel;

#ifdef HEMATITE_SCENE
vec3 glass(float sigma) {
    vec3 rgb = vec3(0);
    float total = 0.0;
    for (int y = -4; y <= 4; ++y) for (int x = -4; x <= 4; ++x) {
        vec2 d = vec2(x,y)*0.5;
        float weight = exp(-0.5*dot(d,d));
        rgb += textureLod(scene,(gl_FragCoord.xy + d*sigma)/VIEWPORT,0.0).rgb*weight;
        total += weight;
    }
    return rgb/total;
}
#endif

float sample_at(uint i) { return record[i/4u][i%4u]; }

float sliced(float x, float dest, float source, float edge) {
    float e = min(edge,min(dest,source)*0.5);
    float at = x*dest;
    if (at <= e) return at;
    if (at >= dest-e) return source-(dest-at);
    return e+(at-e)*(source-2.0*e)/(dest-2.0*e);
}

vec4 texel(uint start, ivec2 p, ivec2 size) {
    p = clamp(p,ivec2(0),size-1);
    return unpackUnorm4x8(texels[start+uint(p.y*size.x+p.x)]);
}

void main() {
    vec4 clip = record[draw+5u];
    vec2 pos = gl_FragCoord.xy;
    if (any(lessThan(pos,clip.xy)) || any(greaterThanEqual(pos,clip.xy+clip.zw))) discard;
#ifdef HEMATITE_DEPTH
    if (depth > 0.0 && depth > textureLod(sceneDepth,pos/VIEWPORT,0.0).r) discard;
#endif
    vec2 size = record[draw].zw;
    vec4 meta = record[draw+3u];
    vec4 fx = record[draw+7u];
    if (meta.y == 5.0) {
        uint start = uint(record[draw+4u].w);
        vec4 history = record[start/4u];
        uint n = uint(history.w), used = uint(history.y);
        float x = uv.x*float(n)-0.5;
        if (used == 0u || x < float(n-used)-0.5) discard;
        x = clamp(x,float(n-used),float(n-1u));
        uint i = uint(x);
        uint a = (uint(history.x)+i)%n;
        uint b = i+1u < n ? (a+1u)%n : a;
        float y0 = sample_at(start+4u+a);
        float y1 = sample_at(start+4u+b);
        float scale = history.z > 0.0 ? (size.y-3.0)/history.z : 0.0;
        float d = uv.y*size.y-(size.y-1.5-mix(y0,y1,fract(x))*scale);
        float slope = (y1-y0)*scale;
        float line = clamp(1.35-abs(d)*inversesqrt(1.0+slope*slope),0.0,1.0);
        float fill = d > 0.0 ? 0.24*(1.0-uv.y) : 0.0;
        pixel = vec4(ink.rgb,1)*ink.a*max(line,fill);
        return;
    }
    float radius = min(meta.z,min(size.x,size.y)*0.5);
    vec2 d = abs(uv-0.5)*size-size*0.5+radius;
    float dist = length(max(d,0.0))+min(max(d.x,d.y),0.0)-radius;
    if (fx.z > 0.0) dist = (length(uv-0.5)-0.5)*min(size.x,size.y);
    if (meta.y == 3.0) {
        float a = ink.a*(meta.w > 0.0 ? smoothstep(0.0,1.0,-dist/(2.0*meta.w)) : 1.0);
        pixel = vec4(ink.rgb*a,a);
        return;
    }
    vec4 color = mix(ink,other,uv.x);
    if (meta.y == 1.0 || meta.y == 2.0) {
        vec4 tile = record[draw+4u];
        vec2 at = uv*tile.yz-0.5;
        if (tile.w > 0.0) at = vec2(sliced(uv.x,size.x,tile.y,tile.w),sliced(uv.y,size.y,tile.z,tile.w))-0.5;
        ivec2 i = ivec2(floor(at)), wh = ivec2(tile.yz);
        vec2 f = fract(at);
        uint offset = floatBitsToUint(tile.x);
        vec4 src = mix(mix(texel(offset,i,wh),texel(offset,i+ivec2(1,0),wh),f.x),
                       mix(texel(offset,i+ivec2(0,1),wh),texel(offset,i+ivec2(1),wh),f.x),f.y);
        pixel = src*vec4(color.rgb,1)*color.a;
    } else {
        if (meta.w > 0.0 && dist > -meta.w) color = record[draw+6u]*vec4(1,1,1,fade);
        pixel = vec4(color.rgb,1)*color.a;
    }
#ifdef HEMATITE_SCENE
    if (fx.x > 0.0 && pixel.a < 1.0) pixel += vec4(glass(fx.x),1)*(1.0-pixel.a)*fade;
#endif
    if (fx.y == 1.0 && (int(pos.y)&1) != 0) pixel.rgb *= 0.86;
    if (fx.y == 2.0) {
        vec2 cell = floor(uv*size/8.0);
        float phase = fract(sin(dot(cell,vec2(16.73,81.17)))*3821.2 + TIME);
        vec2 local = fract(uv*size/8.0)-vec2(0.5,1.0-phase);
        pixel += vec4(1,0.7,0.2,1)*max(0.0,1.0-length(local)*6.0)*(1.0-phase)*fade;
    }
    pixel *= clamp(0.5-dist,0.0,1.0);
}
