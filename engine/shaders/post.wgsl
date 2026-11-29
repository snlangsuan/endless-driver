// Bloom: the bright parts of the picture, shrunk and spread.
@group(0) @binding(0) var s: sampler;
@group(0) @binding(1) var t: texture_2d<f32>;
struct VO { @builtin(position) cp: vec4f, @location(0) uv: vec2f };
@vertex fn vs(@builtin(vertex_index) i: u32) -> VO { var o: VO; let p = vec2f(f32(i32(i & 1u) * 4 - 1), f32(i32(i >> 1u) * 4 - 1)); o.cp = vec4f(p, 0., 1.); o.uv = vec2f(p.x * .5 + .5, .5 - p.y * .5); return o; }
fn tap(uv: vec2f, o: vec2f) -> vec3f { let d = 1. / vec2f(textureDimensions(t)); return textureSampleLevel(t, s, uv + o * d, 0.).rgb; }
fn box(uv: vec2f) -> vec3f { return (tap(uv, vec2f(-1., -1.)) + tap(uv, vec2f(1., -1.)) + tap(uv, vec2f(-1., 1.)) + tap(uv, vec2f(1., 1.))) * .25; }
@fragment fn fsBright(i: VO) -> @location(0) vec4f { let c = box(i.uv); let l = max(c.r, max(c.g, c.b)); return vec4f(c * max(l - 1., 0.) / max(l, 1e-4), 1.); }
@fragment fn fsDown(i: VO) -> @location(0) vec4f { return vec4f(box(i.uv), 1.); }
@fragment fn fsUp(i: VO) -> @location(0) vec4f { return vec4f(box(i.uv), 1.); }

// Ambient occlusion over the whole picture, from the depth it was drawn with (main.js: after the picture, at half its size each way). What the
// sky cannot see into is darker: the foot of every wall, the corner where two meet, under a canopy, a window in its reveal, between the trees,
// a car on the road. For each point: where it is (from the depth: aoU.p = the projection's A and B, the tangent of half the view's height, the
// width over the height), which way it faces (from its neighbours' places), and then twelve points round it on the screen, as far as 0.8 m
// in the world is there, in a spiral turned differently at each of a 4 x 4 pattern of pixels; each that stands out in front of the surface - inside the hemisphere
// over it - shades it by how squarely it stands over it, less with its distance. (Within 150 m; the sky is clear.) final.wgsl smooths it,
// with regard to depth, and lays it over the picture.
struct AOU { p: vec4f, q: vec4f };      // p: A, B, tan(half the view's height), aspect · q: the picture's width and height, the radius (m), the strength
@group(0) @binding(2) var tD: texture_depth_multisampled_2d;
@group(0) @binding(3) var<uniform> aoU: AOU;
fn aoLin(d: f32) -> f32 { return aoU.p.y / (d + aoU.p.x); }
fn aoPos(px: vec2f) -> vec3f { let dm = vec2i(textureDimensions(tD)); let ip = clamp(vec2i(px), vec2i(0), dm - 1); let L = aoLin(textureLoad(tD, ip, 0));
  let nd = vec2f((f32(ip.x) + .5) / f32(dm.x) * 2. - 1., 1. - (f32(ip.y) + .5) / f32(dm.y) * 2.); return vec3f(nd.x * L * aoU.p.z * aoU.p.w, nd.y * L * aoU.p.z, -L); }
@fragment fn fsAO(i: VO) -> @location(0) vec4f {
  let dm = vec2f(textureDimensions(tD)); let px = floor(i.uv * dm) + .5; let d0 = textureLoad(tD, vec2i(px), 0);
  if (d0 >= .99999) { return vec4f(1.); }
  let P = aoPos(px); let L = -P.z; if (L > 150.) { return vec4f(1.); }
  // (the surface's facing: from the nearer of the two neighbours each way, so that an edge does not bend it)
  let pr = aoPos(px + vec2f(2., 0.)) - P; let pl = P - aoPos(px - vec2f(2., 0.)); let pu = aoPos(px + vec2f(0., 2.)) - P; let pd = P - aoPos(px - vec2f(0., 2.));
  let dx = select(pl, pr, abs(pr.z) < abs(pl.z)); let dy = select(pd, pu, abs(pu.z) < abs(pd.z));
  var n = normalize(cross(dx, dy)); if (dot(n, -P) < 0.) { n = -n; }
  let R = aoU.q.z; let rpx = min(R / (L * aoU.p.z) * dm.y * .5, 90.); if (rpx < 1.5) { return vec4f(1.); }
  let ip4 = vec2u(px) % vec2u(4u); let rot = (f32(ip4.x * 4u + ip4.y) * .3819 + .5 * f32((ip4.x + ip4.y) & 1u)) * 6.2832 / 4.;      // (a 4 x 4 pattern of turns: smoothed, it leaves no grain)
  var occ = 0.;
  for (var k = 0; k < 12; k++) { let fk = f32(k) + .5; let a = fk * 2.39996 + rot; let r = sqrt(fk / 12.) * rpx;
    let v = aoPos(px + vec2f(cos(a), sin(a)) * r) - P; let vv = dot(v, v); let lv = sqrt(vv) + 1e-4;
    occ += max(0., dot(v, n) / lv - .08) * clamp(1. - vv / (R * R * 4.), 0., 1.); }
  let ao = pow(clamp(1. - occ / 12. * abs(aoU.q.w), 0., 1.), 1.4) * (1. - ss(100., 150., L)) + ss(100., 150., L);
  return vec4f(ao, 0., 0., 1.);
}
fn ss(a: f32, b: f32, x: f32) -> f32 { let t = clamp((x - a) / (b - a), 0., 1.); return t * t * (3. - 2. * t); }
