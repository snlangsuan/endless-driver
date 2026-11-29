// --------------------------------------------------------------------------------------------------------- the white car of the passes
// On a mountain pass, as the player comes up to the top of the long way down (land.js: PASS_Q - the switchbacks fall away northward, +z, for
// two thirds of their length), a white and black hatchback comes up from behind and tries to get by: down the hairpins after the player,
// looking for room, past where there is some. It is not a car the player can drive, and has nothing to do with the rival's race (rival.js) -
// it comes whatever the mode, but only between 04:00 and 06:00 (e86Hour). Its model: assets/ae86.bin (scripts/ae86.py), fetched when a pass is near.
// It runs along the road itself, as the rival does - a place along it (zr), metres across from its middle (L, + toward +x), a speed - so it
// cannot leave the road; and it gives way to every other car: it comes alongside only with a car's width and more between them, and behind
// one with no room to pass it holds back. It drives flat out and waits for nobody: once by, it goes on and away down the road until it is out
// of sight (330 m), and is gone; left behind at the foot of the pass, once out of sight it is gone too - turn round and go back for it, and it
// is not there.
// Its head lamps fold down into its nose: at night they are up and lit (E86.lamp, 0 down .. 1 up and lit: pu.fl.w, vertex.wgsl) - except
// that now and then, three times in ten at night, it comes running dark (E86.dark): lamps down, nothing to be seen of it in the dark but its
// shape. Lit or dark, the car ahead - the player's, driving itself - makes way for it: over into one lane and easing off until it is by
// (e86Keep, e86Cap).
const E86 = { C: null, s: null, zr: 0, L: 0, Lv: 0, st: 'idle', done: null, seg: 0, loading: false, side: 0, dark: false, lamp: 0 };
const e86Night = () => typeof AT !== 'undefined' && AT.night > 0.5;
// (It comes only before dawn, from four in the morning to six - the hour the passes are empty; at any other hour the pass is the player's.)
const e86Hour = () => { const h = (typeof tday !== 'undefined' ? tday : 0) * 24; return h >= 4 && h < 6; };
function e86Model(fetchOnly) {
  if (E86.C && !fetchOnly) return true;
  if (!ASSET.ae86) { if (!E86.loading) { E86.loading = true; fetch('assets/ae86.bin').then((r) => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then((b) => { ASSET.ae86 = b; }).catch((e) => { console.warn('ae86', e); }); } return false; }
  if (fetchOnly) return true;
  E86.C = pcBuild(ASSET.ae86, 'ae86'); return !!E86.C;
}
// The white car at home: one car, not two. Out of the hours it runs the passes (e86Hour, 04:00-06:00) it stands in the gap beside the tofu shop
// (chunks.js tofuOf, tofuCar), nose to the street - the same model, E86.C, set down still there, its lamps folded down and dark; in those hours,
// or while it is out on a pass, the gap is empty. It comes and goes only while the shop is out of sight or nearly - more than 120 m off - so
// that it is never seen to vanish from the gap or appear in it. Solid while it stands there (collide.js solidAt asks TOFU_P), not made so by
// the chunk, which is built once and knows no hour.
const TOFU_P = { on: false, home: true, p: null };
function tofuPark() {
  TOFU_P.on = false; if (typeof tofuOf !== 'function') return;
  const away = e86Hour() || !!E86.s, s0 = floor(car.z / SEG); let p = null, dm = 1e9;
  for (const s of [s0, s0 - 1, s0 + 1]) { const t = tofuOf(s); if (!t) continue; const q = tofuCar(t), d = hypot(q[0] - car.x, q[2] - car.z); if (d < dm) { dm = d; p = q; } }
  if (E86.s || !p || dm > 120) TOFU_P.home = !away;
  if (!TOFU_P.home || !p || dm > 450 || !e86Model()) return;
  const C = E86.C, U = C.U, [x, y, z, yaw, pit] = p, hx = Math.fround(x), hy = Math.fround(y), hz = Math.fround(z);
  U[0] = hx; U[1] = hy; U[2] = hz; U[3] = yaw; U[4] = x - hx; U[5] = y - hy; U[6] = z - hz; U[7] = pit;      // (pitched to the ground under it)
  U[8] = 0; U[9] = 0; U[10] = 0; U[11] = 0; U[15] = 0; U[19] = 0; U[23] = 0; U[27] = 0; U[35] = 1;      // (wheels still and straight, no brake lamps, lamps down and dark)
  U[39] = U[43] = 100; Q.writeBuffer(C.ub, 0, U);      // (no other car's lamps on its reflectors: pcUpdate tells it only while it runs)
  TOFU_P.on = true; TOFU_P.p = p;
}
const e86Pass = (z) => { const s = floor(z / SEG); return zoneOf(s) === 1 && !tunS(s) ? { s, q: z / SEG - s - 0.5 } : null; };
// --------------------------------------------------------------------------------------------------------- three abreast
// On a pass, with the rival racing (rival.js) and the white car of the passes come up, the three now and then run side by side across the
// whole of the road - it is 10 m wide over a pass (land.js: PASS_WX), room for three. TRI: when the three are close (within 25-30 m along the
// road), the player's car driving itself, each is given a slot across the road - the player the one nearest where it is, the other two the
// rest, in the order they are across it - 2.45 m apart in the road's measure, and the two behind come up level. Level, they do not settle:
// each of the two edges ahead and drops back by turns (gR, gE: where each keeps to along the road against the player), the pace that the
// bends allow the slowest of them, less a little (TRI.v), the slides held down. After 9 to 14 s it breaks up: the white car goes for it, harder
// into the bends for 7 s (TRI.push), and not again for 12 to 20 s. (rival.js: rivalStep, rivalKeep, rivalCap, rivalTailK take their parts.)
const TRI = { on: false, t: 0, T: 0, cool: 8, slot: { p: 0, r: 0, e: 0 }, gR: 0, gE: 0, v: 99, push: 0 };
const TRI_W = 2.45;
function triStep(dt) {
  TRI.cool = max(0, TRI.cool - dt); TRI.push = max(0, TRI.push - dt);
  const ok = auto.on && !fly.on && rvActive() && !!RIV.s && !!RIV.C && RIV.dirz === 1 && !!E86.s && E86.st === 'race' && hpW(car.z) > 0.3 && abs(car.v) > 8
    && RIV.ph !== 'yield' && RIV.ph !== 'let' && !RIV.away && !RIV.tw;
  const gR = ok ? rvAlong(car.z, RIV.zr, 1) : 0, gE = ok ? rvAlong(car.z, E86.zr, 1) : 0;
  if (TRI.on) {
    TRI.t += dt;
    if (!ok || abs(gR) > 30 || abs(gE) > 35 || TRI.t > TRI.T) { TRI.on = false; TRI.cool = 12 + Math.random() * 8; TRI.push = 7; return; }
    // (coming up level over the first seconds, then the jostling - the two out of step, so one is ahead as the other drops back)
    const k = sm(3, 6, TRI.t); TRI.gR = k * 1.8 * sin(TRI.t * 0.8); TRI.gE = k * 1.8 * sin(TRI.t * 0.8 + 2.4);
    // (and while one of the two is still coming up from behind, the player's car eases off a little more for it: 3 m/s at most)
    TRI.v = min(rvBendV(RIV.zr, 1, 1), rvBendV(car.z, 1, 1)) * 0.92 - clamp(0.25 * max(-gR - 2, -gE - 2, 0), 0, 3);
    return; }
  if (!ok || TRI.cool > 0 || abs(gR) > 25 || abs(gE) > 30) return;
  // (the slots: the player keeps the one nearest it; the rival and the white car the other two, in the order they are across the road)
  const Ls = [-TRI_W, 0, TRI_W], Lp = rdist(car.x, car.z); let ip = 0; Ls.forEach((l, i) => { if (abs(l - Lp) < abs(Ls[ip] - Lp)) ip = i; });
  const rest = Ls.filter((_, i) => i !== ip); TRI.slot.p = Ls[ip];
  if (RIV.L <= E86.L) { TRI.slot.r = rest[0]; TRI.slot.e = rest[1]; } else { TRI.slot.r = rest[1]; TRI.slot.e = rest[0]; }
  TRI.on = true; TRI.t = 0; TRI.T = 9 + Math.random() * 5; TRI.gR = 0; TRI.gE = 0; TRI.v = 99;
}
const triOn = () => TRI.on;
function e86Step(dt) {
  tofuPark();
  if (dt <= 0 || dt > 0.25) return;
  triStep(dt);
  const P = e86Pass(car.z), dz = alongRoad(car.hd !== undefined ? car.hd : car.yaw), vp = abs(car.v);
  if (!E86.s) {
    if (!P || P.s === E86.done || !e86Hour()) return; e86Model();
    // (it appears a little before the top, the player going north and moving: 60 m back down the road, coming on quicker than the player)
    if (dz > 0 && P.q > PASS_Q - 0.1 && P.q < PASS_Q - 0.01 && vp > 6 && !fly.on && E86.C) { const nn = rvNN(car.z); E86.zr = car.z - 60 / nn; E86.L = -1.7; E86.Lv = 0; E86.side = 0; E86.seg = P.s; E86.done = P.s; E86.st = 'race'; E86.dark = e86Night() && Math.random() < 0.3; E86.lamp = e86Night() && !E86.dark ? 1 : 0;
      const q = rp(E86.zr, E86.L), hd = atan2(roadSl(E86.zr), 1); E86.s = { x: q[0], z: q[1], y: surf(q[0], q[1]), yaw: hd, hd, v: max(vp + 5, 14), slip: 0, gut: 0, brk: 0 }; }
    return; }
  const S = E86.s, nn = rvNN(E86.zr), g = rvAlong(car.z, E86.zr, 1), Lr = E86.L, zEnd = (E86.seg + 0.97) * SEG, CP = CARS.ae86;
  // (its lamps: up and lit at night unless it runs dark - coming up, or going down as the day breaks, over half a second)
  E86.lamp = clamp(E86.lamp + clamp((e86Night() && !E86.dark ? 1 : 0) - E86.lamp, -dt / 0.5, dt / 0.5), 0, 1); if (E86.C) E86.C.U[35] = 1 + E86.lamp;
  if (E86.st === 'race' && (E86.zr > zEnd || car.z > zEnd)) E86.st = g > 0 ? 'away' : 'fade';
  // gone: away ahead and out of sight; dropped back out of sight (or the player turned round to look for it); or lost
  if (g > 330 || (E86.st === 'fade' && (g < -110 || (dz < 0 && g < -45))) || abs(g) > 450) { E86.s = null; E86.st = 'idle'; return; }
  // its speed: what the bends allow its line (as the rival's is reckoned), and what its turn asks
  // The gutter: through a hairpin it drops its inside wheels into the concrete channel at the road's edge and is held round by it - a tighter
  // line than the asphalt gives, and a sixth more speed (as drive.js has it for a car that can: CARS.gutter). hair: in or coming to a hairpin,
  // and which way it turns; S.gut: how far the wheels are down in it.
  const hA = (zq) => atan2(roadSl(zq), 1), wr = (a) => a - Math.round(a / TAU) * TAU, kq = (d) => wr(hA(E86.zr + (d + 3) / nn) - hA(E86.zr + (d - 3) / nn)) / 6;
  const kN = kq(0), kF = kq(10 + S.v * 0.5), kH = abs(kN) > abs(kF) ? kN : kF, hair = hpW(E86.zr) > 0.05 && abs(kH) > 0.035 ? Math.sign(kH) : 0;
  S.gut = sm(3.0, 3.3, abs(E86.L)) * (hpW(E86.zr) > 0.05 ? 1 : 0);
  let vB; { const id0 = RIV.id; RIV.id = 'ae86'; vB = rvBendV(E86.zr, 1, TRI.push > 0 ? 1.28 : 1.18) * (1 + 0.16 * S.gut); RIV.id = id0; }
  E86.vB = vB;      // (its own pace here: what the player's self-driving eases off against while it comes by - e86Cap)
  // (Flat out, always: as fast as the bends allow its line and no slower for anyone - not for the player behind it, nor one that has stopped.
  // It used to pace itself by the player: 9 m/s quicker coming up, 3 going by, and from 40 m ahead no quicker at all - so it sat there, 40 m
  // up the road, at the player's own speed, and stopped when the player stopped; and at the foot of the pass, behind, it slowed to a crawl
  // to be lost. Now it is by and gone - out of sight ahead, or left behind - and that is the end of it. Only a car in its way with no room
  // to get by still holds it back, below.)
  let want = min(vB, CP.top / 3.6);
  // the other cars - the player's, the rival's: by on the side with room, a car's width and more off; no room, it holds back behind
  // Its line: a racing driver's - out wide coming to a bend, in to the apex, out wide again (as the rival's, rival.js), kept a metre and more
  // in from the edge; and only at the apex of a hairpin itself, where the road turns hardest, the inside wheels down into the gutter and out
  // again. (Made for the gutter the moment a hairpin was in sight, it ran along the road's edge nearly the whole way down, from one side to the
  // other at every bend.) Out of the bends, the left lane.
  const kn = kq(6 + S.v * 0.5), kf = kq(18 + S.v * 1.2), hp = hpW(E86.zr) > 0.05, LIM = hp ? 2.2 : 1.9;
  // (It makes for the gutter as it turns in - by the bend most of a second ahead, where that is the tighter, from where the road begins to
  // close - and once its wheels are down it stays in, as on a rail, the whole hairpin round, until the road has all but straightened: the
  // gutter is what takes it round. Asked for only at the very apex - a bend under 25 m round, which a hairpin is for a fraction of a
  // second - it never got there: it moves across the road at 3 m/s at most, and the apex was behind it before it had gone half the way;
  // in play it did not go down into the gutter at all. And asked for a third of a second ahead, and let go at 40 m round, it was in for
  // one second of a hairpin of four: in and out again before it had turned.)
  const kAh = kq(0.8 * S.v), kAp = abs(kAh) > abs(kN) ? kAh : kN, apex = hp ? ((S.gut || 0) > 0.5 && abs(kN) > 0.011 ? 1 : sm(0.012, 0.028, abs(kAp))) : 0;
  const line = abs(kn) + abs(kf) > 0.004 ? clamp(kn * 75 - kf * 30, -LIM, LIM) : -1.3;
  // (how far out the gutter's line is: its inside wheels in the middle of the channel - 4.15 m out, chunks.js - so by half its own track
  // short of that: 3.47 m for this narrow car. At 3.35 m, a wider car's measure, its wheels ran along the channel's lip and never went down.)
  const GUT_L = 4.15 - (E86.C && E86.C.track ? E86.C.track / 2 : 0.686);
  let Lt = mix(line, Math.sign(kAp) * GUT_L, apex); const EIN = hpW(E86.zr) > 0.05 ? 3.52 : 2.6, EDGE = (hpW(E86.zr) > 0.05 ? 2.75 : 2.5) - 1.3 * abs(sin(S.slip)), O = [{ g, L: rdist(car.x, car.z), v: vp, sl: car.slip || 0, x: car.x, z: car.z, yaw: car.yaw }];
  O[0].ld = rvLead(E86, g);      // (who leads, the white car or the player: rival.js rvLead; against the rival, whichever nose is ahead)
  if (RIV.s) O.push({ g: rvAlong(RIV.zr, E86.zr, 1), L: RIV.L, v: RIV.s.v, sl: RIV.s.slip || 0, x: RIV.s.x, z: RIV.s.z, yaw: RIV.s.yaw });
  let near = false, urg = false;
  // (To get by it asks for the bodies 0.4 m apart, and takes the road to its edge - its outer wheels on the last of the asphalt; and with
  // no room on the side it had chosen it tries the other until it is nearly up to the car. It asked for 0.7 m and kept half a metre in from
  // the edge: behind a car in the middle of the road - where a player drives - there was never room on either side, and it sat behind
  // it all the way down, and at the foot dropped away.)
  for (const o of O) { if (o.g < -18 || o.g > 14) continue; near = true; const need = rvGap(o.sl, S.slip) - 0.1, d = Lr - o.L;
    // (A hairpin's gutter is a way by of its own: with the car ahead out on the road - a car's width and more from the gutter's line - the
    // white car keeps to the gutter and goes by on the inside, held round by it and quicker for it, and comes up out of it in front. Before,
    // any car near took it off its line to look for room beside that car, the gutter forgotten - so it never passed there, where it can.)
    if (apex > 0.5 && abs(Math.sign(kAp) * GUT_L - o.L) >= rvNeed(o.g, o.sl, S.slip, Math.sign(Math.sign(kAp) * GUT_L - o.L) || 1, 0.35)) { E86.side = Math.sign(Math.sign(kAp) * GUT_L - o.L) || 1; urg = true; continue; }
    let side = E86.side || (abs(d) > 0.8 ? Math.sign(d) : o.L >= 0 ? -1 : 1), lt = o.L + side * need;
    const room = (l) => abs(l) <= (hair && l * hair > 0 ? EIN : EDGE + 0.2);
    if (!room(lt) && o.g < -4.6 && room(o.L - side * need)) { side = -side; lt = o.L + side * need; }
    // (no room beside it: behind or level, it drops back behind; already ahead of it - by, after a push - it keeps its line and goes on)
    const ld = o.ld || (o.g > 0 ? 1 : -1);      // (+1: the white car leads)
    // (leading - its body in front, by however little: rvLead, rival.js - it keeps its line and its pace: the one behind gives way to it)
    if (!room(lt) && ld > 0) lt = Lr;
    else if (!room(lt)) { want = min(want, o.v + clamp(0.5 * (-9 - o.g), -6, 1)); if (o.g < -5) lt = Lr; else { lt = clamp(lt, -EIN, EIN); want = min(want, o.v - 3); } }
    else if (abs(d) < need - 0.25 && ld < 0) want = min(want, o.v + clamp(0.6 * (-8 - o.g), -6, 2));
    E86.side = side; Lt = lt; if (abs(d) < need - 0.1 && o.g > -10) urg = true;
    const sep = rvSep(o.x, o.z, o.yaw, S.x, S.z, S.yaw); if (sep < 0.5) { if (ld < 0) want = min(want, o.v - 2 * (0.5 - sep) - 0.5); else want = max(want, min(o.v + 1.5, vB)); } }
  if (!near) E86.side = 0;
  // (A car standing, or nearly, in its way: it does not stop behind it and stay there. Held to that car's speed it came to rest too, and at
  // rest it could not pull out - it moves across the road only as it moves along it. So it keeps a walking pace, 2.5 m/s, and steers
  // round: the last word below still stops any step that would touch.)
  const stuck = O.some((o) => o.g > -18 && o.g < 14 && o.v < 2); if (stuck) want = max(want, min(2.5, vB));
  // (three abreast: its slot, level with the player or a little ahead or behind by turns - the last word below still keeps it off the others)
  // (Changed: its slot across the road only. It does not hold level with the player there, a little ahead and a little behind by turns, for
  // the 9 to 14 s the three ran abreast - that was it waiting for the player's car, which it has no need to: the slot is its way through,
  // and it takes it flat out and is gone.)
  if (triOn()) { Lt = TRI.slot.e; urg = false; E86.side = Math.sign(TRI.slot.e - TRI.slot.p) || 1; }
  Lt = clamp(Lt, -EIN, EIN);
  const hd0 = S.hd || hA(E86.zr);
  { const quick = urg || apex > 0.5, w = quick ? 3.6 : 2.6; E86.Lv += ((Lt - Lr) * w * w - 2 * w * E86.Lv) * dt; const lm = max(min(quick ? 4 : 3, (quick ? 0.4 : 0.25) * S.v), stuck ? 0.9 : 0); E86.Lv = clamp(E86.Lv, -lm, lm); E86.L = clamp(Lr + E86.Lv * dt, -EIN, EIN); }
  { const acc = min(CP.acc, CP.pw / max(S.v, 1)), dv = want - S.v; S.v = max(0, S.v + clamp(dv, -8 * dt, acc * dt)); S.brk = dv < -1 ? 1 : 0; }
  // (and the last word: it never moves into another car - a step that would leave the bodies touching is not taken, the one behind held back)
  { const z1 = E86.zr + S.v * dt / nn, q1 = rp(z1, E86.L), y1 = hA(z1) + S.slip; let ok = true;
    for (const o of O) if (o.g > -12 && o.g < 12 && rvSep(o.x, o.z, o.yaw, q1[0], q1[1], y1) < 0.12) { if ((o.ld || (o.g > 0 ? 1 : -1)) < 0) { ok = false; S.v = max(0, min(S.v, o.v - 1.5)); } else S.v = min(max(S.v, o.v + 2), CP.top / 3.6); }
    if (ok) E86.zr = z1; }
  // Its slide: the nose turned into the bend by as much as the bend's pull asks (a little over half of it over the tyres' grip),
  // up to 26 degrees; less with its wheels held in the gutter, and less beside another car. Coming to a hairpin it flicks the tail
  // the other way first, a feint, and swings it in. In quickly, out more gently; and never more of it than keeps its body on the road.
  // (The bend it slides to is the gentler of the one under it and the one half a second on: so it is let out of the slide as the bend's end
  // comes up, the nose coming back before the road is straight, and through an S it is already giving the first slide up as the second bend
  // nears. And held, the slide is never still - a driver's small corrections, a degree or two to and fro. Taken from the bend under it
  // alone, in a hairpin it stood at its full angle to a tenth of a degree from end to end, for three seconds: a model turned on a spindle.)
  const kk0 = kq(2), kA = kq(2 + 0.45 * S.v), kk = kk0 * kA > 0 ? Math.sign(kk0) * min(abs(kk0), abs(kA)) : kk0 * 0.4, crowd = O.some((o) => o.g > -9 && o.g < 7) ? 0.45 : 1;
  let ts = clamp(0.55 * S.v * S.v * kk / (5.5 * gripAt(E86.zr)), -0.45, 0.45) * sm(6, 12, S.v) * crowd * (1 - 0.45 * S.gut);
  E86.wt = (E86.wt || 0) + dt; ts *= 1 + sm(0.1, 0.25, abs(ts)) * (0.09 * sin(E86.wt * 4.3) + 0.05 * sin(E86.wt * 7.1 + 1));
  if (hp && abs(kF) > 0.04 && abs(kN) < 0.012 && S.v > 9) ts = -0.1 * Math.sign(kF) * crowd;      // (the feint)
  { const ss = Math.sign(ts) || 1, half = 3.5 + 1.05 * S.gut, at = (sl) => { const y = hd0 + sl, c = cos(y), sn = sin(y), ox = S.x + sin(hd0) - sin(y), oz = S.z + cos(hd0) - cos(y); let m = 0;
      for (const [lx, lz] of RV_CORNERS) m = max(m, abs(rdist(ox + lx * c + lz * sn, oz - lx * sn + lz * c))); return m; };
    let smax = abs(ts); while (smax > 0 && at(ss * smax) > half) smax -= 0.05; ts = ss * max(smax, 0); }
  // (The nose is swung on a spring, with a rate of its own (S.sv) that builds and dies away, and no more than 26 degrees of slide: what it
  // is to hold changes at a stroke - a bend begun, the feint, a car come alongside - and followed straight, at up to 115 degrees a second
  // and to 40 degrees, the body was turned to each new angle as if its tail were picked up and set down there, and stood far too sideways
  // for the bend it was in.)
  { const w = abs(ts) > abs(S.slip) ? 3.2 : 2.4; S.sv = clamp((S.sv || 0) + ((ts - S.slip) * w * w - 2 * w * (S.sv || 0)) * dt, -0.9, 0.9); S.slip += S.sv * dt; }
  const q = rp(E86.zr, E86.L), hd = hA(E86.zr) + atan2(E86.Lv, max(S.v, 2));
  S.x = q[0]; S.z = q[1]; S.y = surf(q[0], q[1], S.y + 1); S.hd = hd; S.yaw = hd + S.slip;
}
// The player's self-driving and the white car (drive.js, beside rivalKeep and rivalCap): the same rule of who gives way (rvLead, rival.js).
// e86Cap: how fast it may go (m/s; 99 no limit) - with the white car leading, alongside or in its line ahead, no quicker than lets it drop in
// some 6 m behind. (Before, the self-driving took no notice of it at all: it was the white car that did all the giving way, even when it was
// already by.) Across the road it is still the white car that finds its room: the self-driving moving over for it as well put it into the
// rival following close behind in its slide.
function e86Cap() {
  const S = E86.s; if (!S || E86.st !== 'race' || !auto.on || triOn()) return 99;
  const g = rvAlong(car.z, E86.zr, 1), dl = abs(E86.L - rdist(car.x, car.z)), need = rvGap(car.slip || 0, S.slip);
  // (The white car coming up behind or alongside - within 30 m back, until it is a length and more by: the player's car eases off, to four
  // fifths of what the white car could do there on its own, and not under 9 m/s - a pace taken from the road, not from the white car's speed
  // at the moment, which is held to the player's while it has no room: each eased off against the other, they would wind down together.
  // Before, only the white car gave way: behind a self-driving car that swept the whole road through the bends, sliding, it found no room,
  // and followed 8 to 15 m back at the player's own speed for half a minute and more - it looked to be waiting.)
  if (g > -30 && g < 6) return max(9, 0.8 * (E86.vB || 99));
  return rvLead(E86, g) > 0 && g > -0.5 && g < 14 && dl < need + (g < 5 ? 1.2 : -0.3) ? S.v + (g < 7 ? clamp(0.6 * (g - 9), -6, -1) : (g - 6) * 0.4) : 99;
}
// e86Keep: the self-driving's line across the road (as drive.js's home, beside rivalKeep) - with the white car coming up behind or
// alongside, one lane, the one away from it, so that the rest of the road is open for it to go by.
function e86Keep(home, dirz) {
  const S = E86.s; if (!S || E86.st !== 'race' || triOn()) { E86.give = 0; return home; }
  const g = rvAlong(car.z, E86.zr, 1); if (!(g > -30 && g < 6)) { E86.give = 0; return home; }
  // (the lane on the other side from where the white car is as it comes within reach - chosen once, and kept until it is by)
  if (!E86.give) E86.give = E86.L >= rdist(car.x, car.z) ? -1 : 1;
  return E86.give * rvLane() * dirz;
}
