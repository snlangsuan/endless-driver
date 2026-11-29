// --------------------------------------------------------------------------------------------------------- the instruments
// The rev counter and the speed in one round dial at the bottom right (the music player is at the bottom left, under the clock) (it can be turned off: GAUGE_ON, the settings panel - input.js), drawn as the car being driven has its own - not copies of the makers'
// faces, no badges, but each in its own manner: the MX-5's a single big round dial in the middle of its binnacle, a black face with white
// figures to 8 and a needle, the road speed and the gear in small figures inside it; the GR86's a screen, the revs a bar round an arc, the speed
// in large figures in the middle and the gear beside it.
// The engine itself is not simulated - the car's motion is (drive.js) - so the revs are reckoned from it: a six-speed gearbox with each car's
// own ratios, changing up by itself as a driver would (early when easing along, late with the throttle down), down when the car slows or brakes,
// the revs falling as the clutch takes the next gear; at a standstill the engine idles and revs freely with the throttle.
const GBOX = {
  mx5: { g: [3.709, 2.190, 1.536, 1.177, 1.0, 0.832], fd: 2.866, r: 0.31, idle: 800, red: 7500, max: 8000, style: 'mx5' },
  gr86: { g: [3.626, 2.188, 1.541, 1.213, 1.0, 0.767], fd: 4.1, r: 0.315, idle: 750, red: 7400, max: 9000, style: 'gr86' },
};
const GA = { gear: 1, rpm: 800, shift: 0, thr: 0, vPrev: 0, cv: null, x: null, w: 0, h: 0, shown: false };
// revs at a road speed (m/s) in gear n (1-6)
const gRpm = (B, v, n) => abs(v) / B.r * B.g[n - 1] * B.fd * 60 / TAU;
function gaugeStep(dt) {
  const B = GBOX[PCAR_ID] || GBOX.mx5, v = car.v || 0;
  // the throttle: the key or the pad by hand; driving itself, how hard the car is gathering speed
  const acc = dt > 0 ? (v - GA.vPrev) / dt : 0; GA.vPrev = v;
  const thrT = auto.on ? clamp(acc / 3, 0, 1) : clamp(K('KeyW'), 0, 1);
  GA.thr += (thrT - GA.thr) * (1 - exp(-dt * 8));
  const brake = !auto.on && (K('KeyS') > 0.1 || K('Space') > 0.1) && v > 0.5;
  // the gear: up when the revs pass where a driver changes up at this throttle (2600 easing along, near the red line flat out), down when they
  // fall under 1500, or under 2400 braking, or 3200 with the throttle down (kicked down for more pull); a change takes a quarter second
  if (v < -0.3) GA.gear = 0;      // (reverse)
  else if (GA.gear === 0) GA.gear = 1;
  GA.shift = max(0, GA.shift - dt);
  if (GA.gear > 0 && GA.shift <= 0) {
    const r = gRpm(B, v, GA.gear), up = 2600 + (B.red - 300 - 2600) * GA.thr * GA.thr, dn = brake ? 2400 : GA.thr > 0.8 ? 3200 : 1500;
    if (GA.gear < 6 && r > up) { GA.gear++; GA.shift = 0.25; }
    else if (GA.gear > 1 && (r < dn && gRpm(B, v, GA.gear - 1) < B.red - 400)) { GA.gear--; GA.shift = 0.2; }
  }
  // the revs: the wheels' through the gear, never under the idle; pulling away the clutch slips, the engine held up by the throttle; a free rev at rest
  const wheel = GA.gear === 0 ? gRpm(B, v, 1) * 1.1 : gRpm(B, v, GA.gear), slip = B.idle + (3200 - B.idle) * GA.thr * (1 - clamp(abs(v) / 6, 0, 1));
  let tgt = max(B.idle, wheel, slip);
  if (abs(v) < 0.3) tgt = B.idle + (B.red - B.idle) * GA.thr * 0.85;
  tgt = min(tgt, B.max - 150 + 120 * sin(performance.now() / 40) * (tgt > B.red ? 1 : 0));      // (against the limiter it bounces)
  GA.rpm += (tgt - GA.rpm) * (1 - exp(-dt * (GA.shift > 0 ? 10 : 14)));
  gaugeDraw(B, abs(v) * 3.6);
}
// What the side pods read besides: the distance driven (kept from one drive to the next), the fuel - it goes down as the car is driven, some
// 14 km to the litre, and is filled again when it runs low (no filling station is stopped at) - the coolant coming up to its working heat in
// the first minute, and the air outside, by the hour and the weather.
const GODO = { km: 0, fuel: 0.8, cool: 0, kept: 0 }; try { const o = JSON.parse(localStorage.getItem('endless.odo') || 'null'); if (o) Object.assign(GODO, o); } catch (e) {} GODO.cool = 0;
function gaugeDraw(B, kmh) {
  if (!GA.cv) { GA.cv = document.createElement('canvas'); GA.cv.id = 'gauge'; GA.cv.setAttribute('aria-hidden', 'true'); document.body.appendChild(GA.cv); GA.x = GA.cv.getContext('2d'); }
  const now = performance.now(), dt = GA.tP ? min(0.25, (now - GA.tP) / 1000) : 0; GA.tP = now;
  GODO.km += kmh / 3600 * dt; GODO.fuel -= kmh / 3600 * dt / (14 * 45); if (GODO.fuel < 0.06) GODO.fuel = 1; GODO.cool = min(1, GODO.cool + dt / 60);
  if (now - GODO.kept > 5000) { GODO.kept = now; try { localStorage.setItem('endless.odo', JSON.stringify({ km: GODO.km, fuel: GODO.fuel })); } catch (e) {} }
  const show = GAUGE_ON && !fly.on && !document.body.classList.contains('cine'); if (show !== GA.shown) { GA.shown = show; GA.cv.style.display = show ? 'block' : 'none'; } if (!show) return;
  // (one round dial, 220 x 220 in its own measure, drawn 200 px across - less on a narrow screen)
  const dpr = min(devicePixelRatio || 1, 2), css = min(200, innerWidth * 0.4), cv = GA.cv, x = GA.x, PS = Math.round(css * dpr);
  if (GA.w !== PS) { cv.width = cv.height = PS; cv.style.width = cv.style.height = css + 'px'; GA.w = PS; }
  x.setTransform(PS / 220, 0, 0, PS / 220, 0, 0); x.clearRect(0, 0, 220, 220);
  const gear = GA.gear === 0 ? 'R' : abs(car.v) < 0.3 && GA.thr < 0.05 ? 'N' : String(GA.gear), rpm = GA.rpm;
  const air = Math.round(24 + 8 * Math.max(0, Math.sin((tday - 0.27) * TAU)) - (typeof AT !== 'undefined' ? 4 * (AT.rain || 0) + 18 * (AT.snow || 0) : 0));
  const info = { air, range: Math.round(GODO.fuel * 45 * 14), odo: Math.floor(GODO.km), fuel: GODO.fuel, cool: 0.15 + 0.35 * GODO.cool + 0.03 * clamp((rpm - 4000) / 3500, 0, 1) };
  if (B.style === 'gr86') drawGR(x, B, rpm, kmh, gear, info); else drawMX(x, B, rpm, kmh, gear, info);
}
// a round pod, plainly: a thin light ring round a dark, half see-through face
const gPod = (x, cx, cy, R) => { x.beginPath(); x.arc(cx, cy, R, 0, TAU); x.fillStyle = 'rgba(8,9,11,.72)'; x.fill(); x.strokeStyle = 'rgba(235,238,242,.55)'; x.lineWidth = 1.5; x.stroke(); };
// ticks and figures round an arc from a0 to a1 (radians), v0..v1; every `minor` a short tick, every `major` a longer one with its figure (fig(v): its text)
const gScale = (x, cx, cy, R, a0, a1, v0, v1, minor, major, fig, fs, red = 1e9, inset = 26) => { const ang = (v) => a0 + (a1 - a0) * (v - v0) / (v1 - v0);
  for (let v = v0; v <= v1 + 1e-6; v += minor) { const a = ang(v), big = Math.abs(v / major - Math.round(v / major)) < 1e-6, l = big ? R * 0.09 : R * 0.04;
    x.beginPath(); x.moveTo(cx + cos(a) * (R - 5), cy + sin(a) * (R - 5)); x.lineTo(cx + cos(a) * (R - 5 - l), cy + sin(a) * (R - 5 - l)); x.strokeStyle = v >= red ? '#ff453a' : big ? 'rgba(240,242,245,.9)' : 'rgba(240,242,245,.45)'; x.lineWidth = big ? 1.8 : 1; x.stroke();
    if (big && fig) { const t = fig(v); if (t) { x.fillStyle = v >= red ? '#ff453a' : 'rgba(240,242,245,.85)'; x.font = `300 ${fs}px system-ui, -apple-system, "Helvetica Neue", sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(t, cx + cos(a) * (R - inset), cy + sin(a) * (R - inset)); } } }
  return ang; };
const gNeedle = (x, cx, cy, a, L, col = '#ff6a2a') => { x.beginPath(); x.moveTo(cx + cos(a) * L * 0.12, cy + sin(a) * L * 0.12); x.lineTo(cx + cos(a) * L, cy + sin(a) * L); x.strokeStyle = col; x.lineWidth = 2; x.lineCap = 'round'; x.stroke(); x.lineCap = 'butt';
  x.beginPath(); x.arc(cx, cy, 3, 0, TAU); x.fillStyle = col; x.fill(); };
// The MX-5's: one dial, after the big rev counter in the middle of its binnacle - a black face in a thin silver bezel, white figures 1-8 round
// from the bottom left, a red band from 7,000 to the end, a white needle on a black hub, x1000 r/min; and, since it is the only dial here, the
// road speed in figures low in the face and the gear in a small ring above the hub.
function drawMX(x, B, rpm, kmh, gear, I) {
  const cx = 110, cy = 110, R = 100, W = 'rgba(244,245,247,.95)', D = 'rgba(244,245,247,.5)';
  { const g = x.createLinearGradient(cx, cy - R, cx, cy + R); g.addColorStop(0, '#e9eaec'); g.addColorStop(0.5, '#707276'); g.addColorStop(1, '#d6d7da'); x.beginPath(); x.arc(cx, cy, R + 4, 0, TAU); x.fillStyle = g; x.fill(); }
  x.beginPath(); x.arc(cx, cy, R, 0, TAU); x.fillStyle = 'rgba(6,7,8,.9)'; x.fill();
  x.beginPath(); x.arc(cx, cy, R - 5, PI * 0.75 + PI * 1.5 * 7000 / B.max, PI * 2.25); x.strokeStyle = '#e0261c'; x.lineWidth = 6; x.stroke();
  const ang = gScale(x, cx, cy, R, PI * 0.75, PI * 2.25, 0, B.max, 250, 1000, (v) => String(v / 1000), 22, B.red, 33);
  x.fillStyle = D; x.font = '500 9px system-ui, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('x1000', cx + 46, cy + 4); x.fillText('r/min', cx + 46, cy + 15);
  x.fillStyle = W; x.font = '300 26px system-ui, -apple-system, "Helvetica Neue", sans-serif'; x.fillText(String(Math.round(kmh)), cx, cy + 46); x.fillStyle = D; x.font = '500 8px system-ui, sans-serif'; x.fillText('km/h', cx, cy + 64);
  x.fillStyle = gear === 'R' ? '#ff7a4d' : W; x.font = '500 14px system-ui, sans-serif'; x.fillText(gear, cx, cy - 36);
  x.beginPath(); x.arc(cx, cy - 36, 10, 0, TAU); x.strokeStyle = D; x.lineWidth = 1; x.stroke();
  gNeedle(x, cx, cy, ang(rpm), R - 14, '#f4f5f7'); x.beginPath(); x.arc(cx, cy, 11, 0, TAU); x.fillStyle = '#0b0b0d'; x.fill(); x.strokeStyle = 'rgba(244,245,247,.3)'; x.lineWidth = 1; x.stroke();
}
// The GR86's, kept simple: only the round dial in the middle of its screen. A ring of fine ticks round it, white, amber toward the red line
// and red past it, and on them a bright pointer at the revs; the figures 0-9 inside, from the bottom round by the left to the right; in the
// middle the speed in large figures between two fine lines, km/h under it, the gear small beside; x1000r/min at the foot of the ring.
function drawGR(x, B, rpm, kmh, gear, I) {
  const cx = 110, cy = 108, R = 100, a0 = PI * 0.47, a1 = PI * 2.0, ang = (r) => a0 + (a1 - a0) * r / B.max;
  x.beginPath(); x.arc(cx, cy, R + 3, 0, TAU); x.fillStyle = 'rgba(5,6,8,.78)'; x.fill(); x.strokeStyle = 'rgba(235,238,242,.4)'; x.lineWidth = 1.5; x.stroke();
  for (let r = 0; r <= B.max; r += 100) { const a = ang(r), big = r % 1000 === 0, l = big ? 14 : r % 500 === 0 ? 11 : 8;
    x.beginPath(); x.moveTo(cx + cos(a) * (R - 3), cy + sin(a) * (R - 3)); x.lineTo(cx + cos(a) * (R - 3 - l), cy + sin(a) * (R - 3 - l));
    x.strokeStyle = r >= B.red ? '#ff2a1a' : r >= B.red - 500 ? '#ff9a2e' : '#e9edf2'; x.lineWidth = big ? 2.4 : 1.4; x.stroke(); }
  x.beginPath(); x.arc(cx, cy, R - 21, 0, TAU); x.strokeStyle = '#e9edf2'; x.lineWidth = 1.6; x.stroke();
  // the pointer: a bright block on the ring at the revs, with a short glow trailing behind it
  { const a = ang(min(rpm, B.max)), w = 0.05; for (let k = 0; k < 6; k++) { const aa = a - k * 0.035; if (aa < a0) break; x.beginPath(); x.arc(cx, cy, R - 10, aa - w / 2, aa + w / 2); x.strokeStyle = `rgba(255,255,255,${0.95 - k * 0.16})`; x.lineWidth = 16 - k * 1.5; x.stroke(); } }
  for (let r = 0; r <= B.max; r += 1000) { const a = ang(r); x.fillStyle = r >= B.red ? '#ff4a3d' : '#f2f4f6'; x.font = '600 17px system-ui, -apple-system, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillText(String(r / 1000), cx + cos(a) * (R - 34), cy + sin(a) * (R - 34)); }
  x.strokeStyle = '#6b7178'; x.lineWidth = 1; for (const yy of [cy - 27, cy + 22]) { x.beginPath(); x.moveTo(cx - 42, yy); x.lineTo(cx + 42, yy); x.stroke(); }
  x.fillStyle = '#f5f7fa'; x.font = '600 44px system-ui, -apple-system, "Helvetica Neue", sans-serif'; x.textAlign = 'center'; x.fillText(String(Math.round(kmh)), cx, cy - 3);
  x.fillStyle = '#e9edf2'; x.font = '600 11px system-ui, sans-serif'; x.fillText('km/h', cx + 18, cy + 31);
  x.fillStyle = gear === 'R' ? '#ff7a4d' : '#9fe0ff'; x.font = '700 13px system-ui, sans-serif'; x.fillText(gear, cx - 20, cy + 32);
  x.save(); x.translate(cx + cos(PI * 0.36) * (R + 2), cy + sin(PI * 0.36) * (R + 2)); x.rotate(-PI * 0.14); x.fillStyle = '#e9edf2'; x.font = '600 9px system-ui, sans-serif'; x.textAlign = 'left'; x.fillText('x1000r/min', 2, 0); x.restore();
}
