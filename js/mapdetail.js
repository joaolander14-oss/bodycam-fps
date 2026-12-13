// Camada de detalhes de vida real: cada mapa recebe vegetação rasteira, flores, lixo, poças, galhos, tocos e props (barris, paletes, postes,
// cercas, barracas, fogueiras, carros abandonados...) conforme o seu tipo (urbano, rural, selvagem, militar).
(function () {
  const T = THREE, BC = window.BC;
  const P = BC.pbox, CY = BC.pcyly, CO = BC.pcone, SP = BC.psph, LI = BC.plimb;
  const vmat = new T.MeshLambertMaterial({ vertexColors: true });
  const cache = {}, G_ = (k, fn) => cache[k] || (cache[k] = BC.mergeGeoms(fn()));
  const KIT = {
    tuft: () => G_('tuft', () => [CO(0.035, 0.42, 0, 0.21, 0, 0xcfd8c0), CO(0.03, 0.34, 0.07, 0.17, 0.03, 0xbfcdb0), CO(0.03, 0.38, -0.06, 0.19, 0.04, 0xd8e0c8), CO(0.028, 0.3, 0.01, 0.15, -0.07, 0xc4d2b4), CO(0.03, 0.33, -0.04, 0.16, -0.05, 0xb8c8a8)]),
    bloom: () => G_('bloom', () => [SP(0.055, 0, 0.36, 0, 0xffffff, 0.7), SP(0.04, 0.09, 0.3, 0.04, 0xffffff, 0.7), SP(0.04, -0.07, 0.28, -0.06, 0xffffff, 0.7)]),
    fern: () => G_('fern', () => { const a = []; for (let i = 0; i < 6; i++) { const t = i / 6 * 6.283; a.push(LI(0, 0.1, 0, Math.cos(t) * 0.55, 0.45, Math.sin(t) * 0.55, 0.05, 0xdfe8d0, 0.012)); } return a; }),
    stump: () => G_('stump', () => [CY(0.22, 0.45, 0, 0.22, 0, 0x5a4330), CY(0.3, 0.12, 0, 0.04, 0, 0x4a3828), CY(0.18, 0.02, 0, 0.46, 0, 0x8b6f4c)]),
    branch: () => G_('branch', () => [LI(-0.9, 0.06, 0, 0.9, 0.1, 0.05, 0.05, 0x4a3a2a), LI(0.1, 0.08, 0, 0.55, 0.28, 0.35, 0.03, 0x4a3a2a), LI(-0.3, 0.07, 0, -0.65, 0.2, -0.3, 0.03, 0x4a3a2a)]),
    shroom: () => G_('shroom', () => [CY(0.015, 0.1, 0, 0.05, 0, 0xe8e0d0), SP(0.05, 0, 0.11, 0, 0xb4562c, 0.5), CY(0.012, 0.07, 0.07, 0.035, 0.03, 0xe8e0d0), SP(0.035, 0.07, 0.08, 0.03, 0xc86a3c, 0.5)]),
    litter: () => G_('litter', () => [P(0.07, 0.12, 0.07, 0, 0.06, 0, 0xb8b8b0), P(0.2, 0.012, 0.14, 0.2, 0.006, 0.1, 0xe8e4d8), P(0.1, 0.1, 0.05, -0.15, 0.05, 0.12, 0x3a6a4a), P(0.12, 0.012, 0.09, -0.08, 0.006, -0.18, 0xcc5a3a)]),
    pebble: () => G_('pebble', () => [SP(0.09, 0, 0.04, 0, 0x9a9a94, 0.6), SP(0.06, 0.14, 0.03, 0.05, 0x85857f, 0.6), SP(0.05, -0.1, 0.025, 0.1, 0xa8a8a0, 0.6)]),
    puddle: () => G_('puddle', () => [CY(1, 0.012, 0, 0.006, 0, 0x8a98a2)]),
    bone: () => G_('bone', () => [LI(-0.12, 0.02, 0, 0.12, 0.02, 0.02, 0.025, 0xe6dfc8), SP(0.03, 0.14, 0.025, 0.03, 0xe6dfc8, 1)]),
    tire: () => G_('tire', () => { const a = []; for (let i = 0; i < 10; i++) { const t = i / 10 * 6.283; a.push(SP(0.1, Math.cos(t) * 0.3, 0.1, Math.sin(t) * 0.3, 0x1a1a1c, 1)); } return a; }),
    cone: () => G_('cone', () => [CY(0.18, 0.04, 0, 0.02, 0, 0x2a2a2a), CO(0.15, 0.62, 0, 0.35, 0, 0xe8661e), CY(0.1, 0.06, 0, 0.36, 0, 0xf2f2f2)]),
    rubble: () => G_('rubble', () => [P(0.25, 0.14, 0.2, 0, 0.07, 0, 0x8f8f89, 0.4), P(0.15, 0.1, 0.18, 0.28, 0.05, 0.1, 0x7a7a74, 1.1), P(0.2, 0.08, 0.12, -0.2, 0.04, 0.2, 0xa09f98, 0.2), P(0.08, 0.06, 0.09, 0.05, 0.03, -0.28, 0x6a6a64)]),
    bale: () => G_('bale', () => [CY(0.7, 1.0, 0, 0.7, 0, 0xd8c070), CY(0.72, 0.03, 0, 0.3, 0, 0xa89040), CY(0.72, 0.03, 0, 1.1, 0, 0xa89040)]),
    cactus: () => G_('cactus', () => [CY(0.18, 1.5, 0, 0.75, 0, 0x4f7a3a), LI(0, 0.8, 0, 0.45, 0.95, 0, 0.14, 0x4f7a3a), LI(0.45, 0.95, 0, 0.45, 1.35, 0, 0.14, 0x4f7a3a), SP(0.18, 0, 1.5, 0, 0x4f7a3a, 0.8)]),
    tent: () => G_('tent', () => [CO(1.9, 1.5, 0, 0.75, 0, 0x6a7248), P(0.04, 0.04, 2.2, 0, 0.02, 0, 0x2a2a2a)])
  };
  const SCENE = {
    // ambiente: tufts, flores, ...  [tuft cor, densidade, flores, samambaias, cogumelos, poças, kind]
    snow: { tint: 0xdfe6ea, tufts: 0.4, bloom: 0, fern: 0, shroom: 0, puddle: 0, stump: 1, branch: 1, kind: 'wild', camp: 3 },
    forest: { tint: 0x5a7a3a, tufts: 2.2, bloom: 0.8, fern: 1.2, shroom: 1, puddle: 0.3, stump: 1.4, branch: 1.5, kind: 'wild', camp: 3 },
    trench: { tint: 0x6a6a3a, tufts: 0.7, bloom: 0, fern: 0, shroom: 0, puddle: 1.5, stump: 0.6, branch: 0.6, kind: 'war', camp: 4 },
    city: { tint: 0x6a7a4a, tufts: 0.5, bloom: 0.1, fern: 0, shroom: 0, puddle: 0.8, stump: 0, branch: 0.2, kind: 'urban', camp: 2 },
    swamp: { tint: 0x4a6a2e, tufts: 2, bloom: 0.2, fern: 1.5, shroom: 1.5, puddle: 0, stump: 1.2, branch: 1.5, kind: 'wild', camp: 1 },
    desert: { tint: 0xb59a5a, tufts: 0.35, bloom: 0, fern: 0, shroom: 0, puddle: 0, stump: 0, branch: 0.3, cactus: 1, kind: 'rural', camp: 3 },
    jungle: { tint: 0x3f6a2a, tufts: 2.6, bloom: 1.2, fern: 2, shroom: 1.5, puddle: 0.8, stump: 1, branch: 1.5, kind: 'wild', camp: 2 },
    mountain: { tint: 0x7a8a6a, tufts: 0.6, bloom: 0.3, fern: 0.3, shroom: 0, puddle: 0, stump: 0.2, branch: 0.5, kind: 'wild', camp: 3 },
    industrial: { tint: 0x6a7a4a, tufts: 0.5, bloom: 0, fern: 0, shroom: 0, puddle: 1.2, stump: 0, branch: 0, kind: 'urban', camp: 1 },
    village: { tint: 0x6a8a3a, tufts: 1.6, bloom: 1, fern: 0.2, shroom: 0.3, puddle: 0.6, stump: 0.6, branch: 0.6, kind: 'rural', camp: 1 },
    airbase: { tint: 0x7a8a4a, tufts: 0.8, bloom: 0.2, fern: 0, shroom: 0, puddle: 0.6, stump: 0, branch: 0, kind: 'urban', camp: 3 },
    coast: { tint: 0x8a9a4a, tufts: 1.2, bloom: 0.5, fern: 0.2, shroom: 0, puddle: 0.2, stump: 0.4, branch: 0.8, kind: 'rural', camp: 2 },
    canyon: { tint: 0x9a7a4a, tufts: 0.5, bloom: 0.1, fern: 0, shroom: 0, puddle: 0, stump: 0.2, branch: 0.6, cactus: 0.5, kind: 'wild', camp: 2 },
    volcano: { tint: 0x5a4a3a, tufts: 0.2, bloom: 0, fern: 0, shroom: 0, puddle: 0, stump: 0.2, branch: 0.3, kind: 'wild', camp: 1 },
    farm: { tint: 0x8a9a3a, tufts: 1.4, bloom: 1.2, fern: 0.1, shroom: 0.2, puddle: 0.5, stump: 0.4, branch: 0.4, kind: 'rural', camp: 1 },
    harbor: { tint: 0x6a7a5a, tufts: 0.3, bloom: 0, fern: 0, shroom: 0, puddle: 1.4, stump: 0, branch: 0, kind: 'urban', camp: 1 },
    ruins: { tint: 0x4f6f33, tufts: 2, bloom: 0.8, fern: 1.5, shroom: 1, puddle: 0.4, stump: 0.8, branch: 1, kind: 'wild', camp: 2 },
    oilfield: { tint: 0x8a7a4a, tufts: 0.4, bloom: 0, fern: 0, shroom: 0, puddle: 1.2, stump: 0, branch: 0.2, cactus: 0.3, kind: 'urban', camp: 2 },
    pit: { tint: 0x8a7a5a, tufts: 0.3, bloom: 0, fern: 0, shroom: 0, puddle: 0.8, stump: 0, branch: 0.1, kind: 'urban', camp: 2 },
    castle: { tint: 0x6a8a4a, tufts: 1.4, bloom: 0.8, fern: 0.4, shroom: 0.3, puddle: 0.5, stump: 0.6, branch: 0.6, kind: 'rural', camp: 2 }
  };
  const FLOWER = [0xffffff, 0xf2d84a, 0xe8556a, 0xb06ae0, 0xff9a3a, 0x7ab4f0];

  BC.decorateMap = function (W, rng, id, H) {
    const sc = SCENE[id]; if (!sc) return; const A = (H / 78) * (H / 78) * 0.7, n = (v) => Math.round(v * A);
    const lane = (x, z) => Math.abs(z) > H - 22;
    // posição livre, longe dos corredores de spawn; flat = só terreno plano
    const spot = (o) => {
      o = o || {};
      for (let i = 0; i < 25; i++) {
        const R = W.half - 6, x = (rng() * 2 - 1) * (o.inPlay === false ? R : H - 4), z = (rng() * 2 - 1) * (o.inPlay === false ? R : H - 4);
        if (o.nolane && lane(x, z)) continue; const y = W.heightAt(x, z); if (y < W.waterY + (o.minAbove === undefined ? 0.1 : o.minAbove)) continue;
        if (o.solid && !W.isFree(x, z, o.solid)) continue;
        if (o.flat) { const s = o.flat; if (Math.abs(W.heightAt(x + s, z) - y) > 0.25 || Math.abs(W.heightAt(x, z + s) - y) > 0.25 || Math.abs(W.heightAt(x - s, z - s) - y) > 0.25) continue; }
        return { x, y, z };
      }
      return null;
    };
    const inst = (geo, list, shadow) => W.instanced(geo, vmat, list, shadow === true);
    const tint = new T.Color(sc.tint);
    const mk = (n_, o, f) => { const l = []; for (let i = 0; i < n_; i++) { const p = spot(o); if (!p) continue; l.push(f(p)); } return l; };
    // --- vegetação rasteira em tufos (em manchas, não uniforme)
    if (sc.tufts > 0) {
      const l = [], patches = Math.max(8, n(26 * sc.tufts));
      for (let k = 0; k < patches; k++) {
        const c = spot({ nolane: false, minAbove: 0.05 }); if (!c) continue; const cnt = 14 + ((rng() * 18) | 0), rad = 3 + rng() * 5;
        for (let i = 0; i < cnt; i++) {
          const a = rng() * 6.283, d = Math.sqrt(rng()) * rad, x = c.x + Math.cos(a) * d, z = c.z + Math.sin(a) * d; if (Math.abs(x) > H || Math.abs(z) > H) continue;
          const y = W.heightAt(x, z); if (y < W.waterY + 0.05) continue; const v = 0.75 + rng() * 0.35, col = tint.clone().multiplyScalar(v);
          l.push({ x, y: y - 0.02, z, ry: rng() * 6.283, s: 0.8 + rng() * 1.1, c: col.getHex() });
          if (sc.bloom > 0 && rng() < 0.25 * sc.bloom) l.push({ x: x + 0.05, y: y - 0.02, z: z + 0.05, ry: 0, s: 0.9, c: FLOWER[(rng() * FLOWER.length) | 0], bl: 1 });
        }
      }
      inst(KIT.tuft(), l.filter((o) => !o.bl), false); inst(KIT.bloom(), l.filter((o) => o.bl), false);
    }
    if (sc.fern > 0) inst(KIT.fern(), mk(n(60 * sc.fern), {}, (p) => ({ x: p.x, y: p.y - 0.02, z: p.z, ry: rng() * 6.283, s: 0.8 + rng() * 0.9, c: new T.Color(tint).multiplyScalar(0.55 + rng() * 0.3).getHex() })), false);
    if (sc.shroom > 0) inst(KIT.shroom(), mk(n(40 * sc.shroom), {}, (p) => ({ x: p.x, y: p.y, z: p.z, ry: rng() * 6.283, s: 0.8 + rng() * 1.2, c: 0xffffff })), false);
    inst(KIT.pebble(), mk(n(90), {}, (p) => ({ x: p.x, y: p.y, z: p.z, ry: rng() * 6.283, s: 0.6 + rng() * 1.2, c: new T.Color(0xcfcfc8).multiplyScalar(0.7 + rng() * 0.3).getHex() })), false);
    if (sc.puddle > 0) inst(KIT.puddle(), mk(n(26 * sc.puddle), { flat: 1.6, nolane: true }, (p) => { const r = 0.6 + rng() * 1.6; return { x: p.x, y: p.y + 0.015, z: p.z, ry: 0, s: r, sy: 1, sx: 1, sz: 0.55 + rng() * 0.6, c: 0x7d8b96 }; }), false);
    // --- troncos, galhos, lixo
    if (sc.stump > 0) { const cl = []; const st = mk(n(34 * sc.stump), { solid: 0.5 }, (p) => ({ x: p.x, y: p.y - 0.04, z: p.z, ry: rng() * 6.283, s: 0.8 + rng() * 1.1, c: new T.Color(0xffffff).multiplyScalar(0.75 + rng() * 0.25).getHex() })); inst(KIT.stump(), st, true); for (const o of st) W.addCylCol(o.x, o.z, 0.3 * o.s, o.y, o.y + 0.45 * o.s, 'wood'); }
    if (sc.branch > 0) inst(KIT.branch(), mk(n(60 * sc.branch), {}, (p) => ({ x: p.x, y: p.y, z: p.z, ry: rng() * 6.283, s: 0.7 + rng() * 1.1, c: new T.Color(0xffffff).multiplyScalar(0.7 + rng() * 0.3).getHex() })), false);
    if (sc.kind !== 'wild') inst(KIT.litter(), mk(n(sc.kind === 'urban' || sc.kind === 'war' ? 90 : 40), {}, (p) => ({ x: p.x, y: p.y, z: p.z, ry: rng() * 6.283, s: 0.8 + rng() * 0.8, c: 0xffffff })), false);
    if (sc.kind === 'urban' || sc.kind === 'war') inst(KIT.rubble(), mk(n(50), {}, (p) => ({ x: p.x, y: p.y - 0.02, z: p.z, ry: rng() * 6.283, s: 0.8 + rng() * 1.6, c: new T.Color(0xffffff).multiplyScalar(0.7 + rng() * 0.3).getHex() })), false);
    if (sc.kind === 'war') inst(KIT.bone(), mk(n(10), {}, (p) => ({ x: p.x, y: p.y, z: p.z, ry: rng() * 6.283, s: 1, c: 0xffffff })), false);
    if (sc.cactus) { const cl = mk(n(24 * sc.cactus), { solid: 0.5 }, (p) => ({ x: p.x, y: p.y - 0.05, z: p.z, ry: rng() * 6.283, s: 0.8 + rng() * 1.1, c: new T.Color(0xffffff).multiplyScalar(0.8 + rng() * 0.2).getHex() })); inst(KIT.cactus(), cl, true); for (const o of cl) W.addCylCol(o.x, o.z, 0.2 * o.s, o.y, o.y + 1.5 * o.s, 'wood'); }

    // --- props sólidos
    const solidBox = (x, z, w, h, d, mat, color, ry) => { const y = W.heightAt(x, z) - (W.yoff || 0); return W.box(x - w / 2, y, z - d / 2, x + w / 2, y + h, z + d / 2, mat, { color, u: 1.2 }); };
    const barrel = (x, z, color) => { const y = W.heightAt(x, z) - 0.05; W.cyl(x, z, 0.3, y, y + 0.9, 'metal', { color: color, tag: 'metal' }); };
    const pallet = (x, z, stack) => { for (let i = 0; i < stack; i++) { const y = W.heightAt(x, z) + i * 0.16; W.box(x - 0.55, y, z - 0.55, x + 0.55, y + 0.15, z + 0.55, 'wood', { u: 0.8 }); } };
    const pole = (x, z, h) => { const y = W.heightAt(x, z) - 0.1; W.cyl(x, z, 0.11, y, y + h, 'wood', { tag: 'wood' }); W.box(x - 0.9, y + h - 0.35, z - 0.05, x + 0.9, y + h - 0.25, z + 0.05, 'wood', { col: false, u: 1 }); };
    const fence = (x, z, len, alongX, h) => {
      const y = W.heightAt(x, z), n_ = Math.max(2, Math.round(len / 2));
      for (let i = 0; i <= n_; i++) { const px = alongX ? x - len / 2 + len * i / n_ : x, pz = alongX ? z : z - len / 2 + len * i / n_, py = W.heightAt(px, pz); W.box(px - 0.05, py - 0.05, pz - 0.05, px + 0.05, py + h, pz + 0.05, 'wood', { u: 0.5, col: false }); }
      for (const hy of [h * 0.45, h * 0.85]) { if (alongX) W.box(x - len / 2, y + hy, z - 0.025, x + len / 2, y + hy + 0.08, z + 0.025, 'wood', { u: 1, tag: 'wood' }); else W.box(x - 0.025, y + hy, z - len / 2, x + 0.025, y + hy + 0.08, z + len / 2, 'wood', { u: 1, tag: 'wood' }); }
    };
    const jersey = (x, z, alongX) => { const y = W.heightAt(x, z) - 0.05; if (alongX) { W.box(x - 1.5, y, z - 0.3, x + 1.5, y + 0.55, z + 0.3, 'concrete', { u: 1.5 }); W.box(x - 1.5, y + 0.55, z - 0.13, x + 1.5, y + 0.85, z + 0.13, 'concrete', { u: 1.5 }); } else { W.box(x - 0.3, y, z - 1.5, x + 0.3, y + 0.55, z + 1.5, 'concrete', { u: 1.5 }); W.box(x - 0.13, y + 0.55, z - 1.5, x + 0.13, y + 0.85, z + 1.5, 'concrete', { u: 1.5 }); } };
    const dumpster = (x, z, alongX) => { const w = alongX ? 1.1 : 0.8, d = alongX ? 0.8 : 1.1, y = W.heightAt(x, z); W.box(x - w, y + 0.1, z - d, x + w, y + 1.15, z + d, 'metal', { color: 0x3f5a3f, tag: 'metal' }); W.box(x - w - 0.02, y + 1.15, z - d - 0.02, x + w + 0.02, y + 1.2, z + d + 0.02, 'metal', { color: 0x2b3a2b, col: false }); };
    const wreck = (x, z, alongX, color) => { const y = W.heightAt(x, z) - 0.1, L = 2.1, Wd = 0.95, hx = alongX ? L : Wd, hz = alongX ? Wd : L; W.box(x - hx, y + 0.25, z - hz, x + hx, y + 0.95, z + hz, 'rust', { color, tag: 'metal' }); W.box(x - hx * 0.45, y + 0.95, z - hz * 0.45, x + hx * 0.45, y + 1.4, z + hz * 0.45, 'rust', { color: 0x3a3430, tag: 'metal' }); };
    const sign = (x, z, color) => { const y = W.heightAt(x, z); W.cyl(x, z, 0.04, y, y + 2.2, 'metal', { col: false }); W.box(x - 0.4, y + 1.75, z - 0.02, x + 0.4, y + 2.35, z + 0.02, 'metal', { color, col: false, u: 1 }); };
    const lamp = (x, z) => { const y = W.heightAt(x, z) - 0.1; W.cyl(x, z, 0.07, y, y + 5.5, 'metal', { color: 0x4a4e52, tag: 'metal' }); W.box(x - 0.1, y + 5.45, z - 0.5, x + 0.1, y + 5.6, z + 0.2, 'metal', { color: 0x4a4e52, col: false }); };
    const well = (x, z) => { const y = W.heightAt(x, z) - 0.1; W.cyl(x, z, 0.9, y, y + 0.8, 'rock', { tag: 'rock' }); W.box(x - 0.9, y + 0.8, z - 0.05, x + 0.9, y + 0.9, z + 0.05, 'wood', { col: false }); W.box(x - 0.85, y + 0.8, z - 0.05, x - 0.75, y + 2.0, z + 0.05, 'wood', { col: false }); W.box(x + 0.75, y + 0.8, z - 0.05, x + 0.85, y + 2.0, z + 0.05, 'wood', { col: false }); };
    const cart = (x, z, alongX) => { const y = W.heightAt(x, z); const w = alongX ? 1.4 : 0.8, d = alongX ? 0.8 : 1.4; W.box(x - w, y + 0.45, z - d, x + w, y + 0.95, z + d, 'wood', { u: 1 }); const g = new T.Mesh(new T.CylinderGeometry(0.45, 0.45, 0.07, 12), BC.mat('wood')); g.rotation.x = alongX ? Math.PI / 2 : 0; g.rotation.z = alongX ? 0 : Math.PI / 2; g.position.set(x + (alongX ? 0 : w + 0.05), y + 0.45, z + (alongX ? d + 0.05 : 0)); W.group.add(g); const g2 = g.clone(); g2.position.set(x - (alongX ? 0 : w + 0.05), y + 0.45, z - (alongX ? d + 0.05 : 0)); W.group.add(g2); };
    const campfire = (x, z) => {
      const y = W.heightAt(x, z); for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283, m = new T.Mesh(new T.DodecahedronGeometry(0.14, 0), new T.MeshLambertMaterial({ color: 0x77776f })); m.position.set(x + Math.cos(a) * 0.45, y + 0.07, z + Math.sin(a) * 0.45); W.group.add(m); }
      const ash = new T.Mesh(new T.CylinderGeometry(0.4, 0.4, 0.03, 10), new T.MeshLambertMaterial({ color: 0x1c1a18 })); ash.position.set(x, y + 0.02, z); W.group.add(ash);
      for (let i = 0; i < 4; i++) { const l = new T.Mesh(new T.CylinderGeometry(0.04, 0.04, 0.7, 6), new T.MeshLambertMaterial({ color: i % 2 ? 0x2a2018 : 0x3a2c20 })); l.position.set(x, y + 0.1, z); l.rotation.set(Math.PI / 2 - 0.2, i * 0.8, 0.2); W.group.add(l); }
    };
    const tent = (x, z, ry, col) => {
      const y = W.heightAt(x, z), g = new T.Group(), body = new T.Mesh(new T.CylinderGeometry(0.01, 1.4, 1.4, 4, 1), new T.MeshLambertMaterial({ color: col })); body.position.y = 0.7; body.rotation.y = Math.PI / 4; body.scale.set(1, 1, 1.6); g.add(body); g.position.set(x, y - 0.02, z); g.rotation.y = ry; g.traverse((o) => { o.castShadow = o.receiveShadow = true; }); W.group.add(g);
      const c = Math.cos(ry), s = Math.sin(ry); W.addBoxCol(x - 1.0 - Math.abs(s) * 1.0, y, z - 1.0 - Math.abs(c) * 1.0, x + 1.0 + Math.abs(s) * 1.0, y + 1.1, z + 1.0 + Math.abs(c) * 1.0, 'wood');
    };
    const tentCols = [0x5a6840, 0x6a6a4a, 0x4a5a3c, 0x7a6a48];
    // acampamentos / abrigos improvisados (aparecem em todos os mapas)
    for (let i = 0; i < sc.camp; i++) {
      const c = spot({ solid: 3, flat: 2.5, nolane: true }); if (!c) continue;
      campfire(c.x, c.z); const nt = 2 + ((rng() * 2) | 0);
      for (let k = 0; k < nt; k++) { const a = rng() * 6.283, d = 4 + rng() * 2, tx = c.x + Math.cos(a) * d, tz = c.z + Math.sin(a) * d; if (W.isFree(tx, tz, 1.8)) tent(tx, tz, a + 1.57, tentCols[(rng() * 4) | 0]); }
      if (W.isFree(c.x + 2.2, c.z + 1.0, 0.8)) solidBox(c.x + 2.2, c.z + 1.0, 1.0, 0.45, 0.6, 'crate', 0xffffff);
      if (W.isFree(c.x - 2.0, c.z - 1.4, 0.8)) { const y = W.heightAt(c.x - 2.0, c.z - 1.4); W.cyl(c.x - 2.0, c.z - 1.4, 0.28, y, y + 0.42, 'log', { tag: 'wood' }); }
    }
    const each = (cnt, o, f) => { for (let i = 0; i < cnt; i++) { const p = spot(Object.assign({ solid: 1.2, nolane: true, flat: 1.2 }, o)); if (p) f(p); } };
    const K = sc.kind;
    if (K === 'urban' || K === 'war') {
      each(n(14), {}, (p) => barrel(p.x, p.z, [0x3f5a3f, 0x7a2a22, 0x2a4a6a, 0x6a6a22][(rng() * 4) | 0]));
      each(n(8), { solid: 2 }, (p) => { pallet(p.x, p.z, 1 + ((rng() * 3) | 0)); if (rng() < 0.5) barrel(p.x + 1.3, p.z, 0x3f5a3f); });
      each(n(7), { solid: 2 }, (p) => jersey(p.x, p.z, rng() < 0.5));
      each(n(5), { solid: 2.5 }, (p) => wreck(p.x, p.z, rng() < 0.5, [0x6a3a2a, 0x3a4a5a, 0x5a5a3a, 0x70706a][(rng() * 4) | 0]));
      each(n(6), { solid: 1.8 }, (p) => dumpster(p.x, p.z, rng() < 0.5));
      each(n(10), { solid: 0.5 }, (p) => pole(p.x, p.z, 7.5));
      each(n(8), { solid: 0.5 }, (p) => lamp(p.x, p.z));
      each(n(7), { solid: 0.6 }, (p) => sign(p.x, p.z, [0xcc2a2a, 0x2a6aa0, 0xd8b82a, 0x2a2a2a][(rng() * 4) | 0]));
      inst(KIT.cone(), mk(n(16), { nolane: true }, (p) => ({ x: p.x, y: p.y, z: p.z, ry: 0, s: 1, c: 0xffffff })), true);
      inst(KIT.tire(), mk(n(12), { nolane: true }, (p) => ({ x: p.x, y: p.y, z: p.z, ry: rng() * 6.283, s: 0.9 + rng() * 0.4, c: 0xffffff })), true);
    }
    if (K === 'rural' || K === 'war') {
      each(n(10), { solid: 1.5 }, (p) => fence(p.x, p.z, 8 + rng() * 10, rng() < 0.5, 1.2));
      const hb = mk(n(14), { solid: 1.2, flat: 1.5, nolane: true }, (p) => ({ x: p.x, y: p.y - 0.05, z: p.z, ry: rng() * 6.283, s: 1, rx: Math.PI / 2 * (rng() < 0.5 ? 1 : 0), c: new T.Color(0xffffff).multiplyScalar(0.8 + rng() * 0.2).getHex() }));
      if (K === 'rural') { const up = hb.filter((o) => !o.rx), side = hb.filter((o) => o.rx); inst(KIT.bale(), up, true); for (const o of up) W.addCylCol(o.x, o.z, 0.7, o.y, o.y + 1.0, 'wood'); for (const o of side) { o.rx = 0; } }
      each(n(3), { solid: 2 }, (p) => well(p.x, p.z));
      each(n(4), { solid: 2 }, (p) => cart(p.x, p.z, rng() < 0.5));
      each(n(8), {}, (p) => barrel(p.x, p.z, 0x6a4a2a));
      each(n(4), { solid: 2.5 }, (p) => wreck(p.x, p.z, rng() < 0.5, 0x6a5a3a));
      each(n(8), { solid: 0.5 }, (p) => pole(p.x, p.z, 7));
    }
    if (K === 'war') {
      each(n(10), { solid: 1.5 }, (p) => { const y = W.heightAt(p.x, p.z); W.box(p.x - 0.5, y, p.z - 0.35, p.x + 0.5, y + 0.55, p.z + 0.35, 'crate', { u: 1.2 }); if (rng() < 0.5) W.box(p.x - 0.4, y + 0.55, p.z - 0.3, p.x + 0.4, y + 1.05, p.z + 0.3, 'crate', { u: 1.2 }); });
    }
    if (K === 'wild') {
      each(n(5), { solid: 1.5 }, (p) => { const y = W.heightAt(p.x, p.z); W.box(p.x - 0.6, y, p.z - 0.4, p.x + 0.6, y + 0.5, p.z + 0.4, 'crate', { u: 1.2 }); });
      each(n(6), { solid: 0.5 }, (p) => sign(p.x, p.z, 0x6a4a2a));
      each(n(4), { solid: 3 }, (p) => wreck(p.x, p.z, rng() < 0.5, 0x4a5a3a));
    }
  };
})();
