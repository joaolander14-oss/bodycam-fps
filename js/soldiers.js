// Soldados modelados no Blender (models/soldiers/soldier_kit.glb): um kit de peças que usam o mesmo esqueleto de 51 ossos.
// Cada agente escolhe corpo/cabeça + cobertura de cabeça + colete + mochila + extras. A animação continua vindo da pose procedural
// (grupos "dummy" que o resto do jogo já usa: body/up/legL/kneeL/head/armsG); a cada quadro os ossos acompanham os dummies e os braços
// são resolvidos por IK de 2 ossos até as empunhaduras da arma. Se o kit não carregar, volta ao soldado procedural (chars.js).
(function () {
  const T = THREE, BC = window.BC, procMake = BC.makeChar;
  const KIT = BC.KIT = { ready: false, parts: {}, rest: {}, order: [] };
  const KS = 0.99;                                  // escala do kit (1,80 m -> 1,78 m)
  const PV = 1.0, SY = 0.4, HY = 0.62;              // pivôs dos dummies (iguais aos do soldado procedural)
  const SKINS = [0xc79a76, 0xd5a982, 0xb98562, 0xe0b894, 0x9c6b48, 0x7a5236, 0x5e3b25];
  const HAIR = [0x1a120b, 0x2a1b10, 0x0e0b08, 0x3b2a18, 0x1a120b, 0x0e0b08, 0x0a0806];

  BC.loadSoldiers = function () {
    return new Promise((res) => new T.GLTFLoader().load('models/soldiers/soldier_kit.glb', (g) => { try { prep(g.scene); } catch (e) { console.warn('kit de soldados', e); } res(); }, undefined, () => res()));
  };
  function prep(scene) {
    scene.updateMatrixWorld(true); KIT.scene = scene; const rig = scene.getObjectByName('RigSoldado');
    rig.children.forEach((c) => { if (!c.isBone && c.name) KIT.parts[c.name] = c; });
    scene.traverse((o) => {
      if (!o.isBone) return; const par = o.parent && o.parent.isBone ? o.parent.name : null;
      KIT.rest[o.name] = { lp: o.position.clone(), lq: o.quaternion.clone(), wp: o.getWorldPosition(new T.Vector3()), wq: o.getWorldQuaternion(new T.Quaternion()), parent: par, kid: null };
      KIT.order.push(o.name);
    });
    for (const n of KIT.order) { const p = KIT.rest[n].parent; if (p && !KIT.rest[p].kid) KIT.rest[p].kid = n; }
    KIT.ready = !!(KIT.parts.P_body && KIT.parts.P_head && KIT.rest.hips);
  }

  const cq = (q) => new T.Quaternion(-q.x, q.y, -q.z, q.w);       // rotação do referencial do jogo -> referencial do kit (giro de 180° em Y)
  const _a = new T.Quaternion(), _b = new T.Quaternion(), _v = new T.Vector3(), _w = new T.Vector3(), _m = new T.Matrix4(), _p = new T.Vector3();
  const _q1 = new T.Quaternion(), _q2 = new T.Quaternion(), _qU = new T.Quaternion(), _qH = new T.Quaternion(), _v2 = new T.Vector3(), _v3 = new T.Vector3(), _v2b = new T.Vector3(), _e = new T.Vector3(), _h = new T.Vector3(), _ax = new T.Vector3(1, 0, 0);
  const mix = (a, b, k) => new T.Color(a).lerp(new T.Color(b), k);

  // materiais por equipe/agente (cache)
  const matCache = {}, tplCache = {};
  function kitMats(team, A, geoKey) {
    const key = team.id + '|' + A.id; if (matCache[key]) return matCache[key];
    const tm = BC.teamMats(team), sk = SKINS[A.skin % SKINS.length], hair = HAIR[A.skin % HAIR.length];
    const L = (c, o) => new T.MeshLambertMaterial(Object.assign({ color: c, skinning: true }, o || {}));
    const camoTex = tm.camo.map.clone(); camoTex.needsUpdate = true; camoTex.wrapS = camoTex.wrapT = T.RepeatWrapping; camoTex.repeat.set(1.6, 1.6);
    const vest = new T.Color(team.vest), gear = new T.Color(team.gear);
    const o = {
      Camuflado: L(0xffffff, { map: camoTex }), Capacete: L(team.helmet), Colete: L(team.vest), Bolsos: L(vest.clone().multiplyScalar(0.85)), Pacote: L(vest.clone().lerp(gear, 0.4).multiplyScalar(1.05)),
      Fitas: L(0x1b1b17), Metal: L(0x2b2c2e), Luvas: L(0x141414), Coturno: L(0x2d2418), Solado: L(0x0b0b0b), Balaclava: L(0x15161a),
      Boina: L(A.beret || 0x6a1f22), Gorro: L(0x1c1d20), Esclera: L(0xd9d4c8), Iris: L(0x3a2615), Pupila: L(0x050505), Cabelo: L(hair),
      Labios: L(mix(sk, 0x6a2a24, 0.5).getHex()), Pele: L(0xffffff, { vertexColors: true }),
      Lente: L(0x0a0f14, { transparent: true, opacity: 0.55 })
    };
    return (matCache[key] = o);
  }
  // cor de vértice da pele: tom, barba (R), lábios (G), cabelo raspado (B), pintura facial
  const headGeoCache = {};
  function headGeo(src, A) {
    const key = A.id; if (headGeoCache[key]) return headGeoCache[key];
    const g = src.clone(), col = src.attributes.color, n = col.count, nz = col.normalized ? 1 / 65535 : 1, out = new Float32Array(n * 3), pos = src.attributes.position;
    const sk = new T.Color(SKINS[A.skin % SKINS.length]), hair = new T.Color(HAIR[A.skin % HAIR.length]), lip = mix(sk, 0x6a2a24, 0.55), bw = A.beard ? 0.95 : 0.18, c = new T.Color();
    for (let i = 0; i < n; i++) {
      const r = col.getX(i) * nz, gg = col.getY(i) * nz, b = col.getZ(i) * nz; c.copy(sk); c.lerp(lip, gg); c.lerp(hair, b * 0.85); c.lerp(hair, r * bw);
      if (A.paint && pos.getZ(i) > 0.0) { const s = Math.sin(pos.getX(i) * 110 + pos.getY(i) * 40); if (s > 0.35) c.multiplyScalar(0.38).lerp(new T.Color(0x1d3a14), 0.5); }
      out[i * 3] = c.r; out[i * 3 + 1] = c.g; out[i * 3 + 2] = c.b;
    }
    g.setAttribute('color', new T.BufferAttribute(out, 3)); return (headGeoCache[key] = g);
  }

  BC.makeChar = function (team, gunId, agentIdx, idName) {
    if (!KIT.ready) return procMake(team, gunId, agentIdx, idName);
    const A = BC.AGENTS[(agentIdx || 0) % BC.AGENTS.length], mats = BC.teamMats(team), bg = BC.botGun(gunId), Gn = bg.G, y = (v) => v - PV;
    const root = new T.Group(), body = new T.Group(); root.add(body);
    const mkLeg = (sx) => { const thigh = new T.Group(); thigh.position.set(sx * 0.095, 0.94, 0); const knee = new T.Group(); knee.position.set(0, -0.44, 0); thigh.add(knee); return { thigh, knee }; };
    const L = mkLeg(-1), R = mkLeg(1); body.add(L.thigh, R.thigh);
    const up = new T.Group(); up.position.set(0, PV, 0); body.add(up);
    const armsG = new T.Group(); armsG.position.set(0, SY, 0); up.add(armsG);
    const head = new T.Group(); head.position.set(0, HY, 0); up.add(head);
    const gx = 0.075, gy = 1.42, gz = -Gn.stock + 0.03;
    const gunMesh = new T.Mesh(bg.geo, BC.gunMat); gunMesh.position.set(gx, y(gy) - SY, gz); armsG.add(gunMesh);
    const muzzle = new T.Object3D(); muzzle.position.set(Gn.muzzle[0], Gn.muzzle[1], Gn.muzzle[2]); gunMesh.add(muzzle);
    const hR = [gx + Gn.hands.r[0], gy + Gn.hands.r[1], gz + Gn.hands.r[2]], hL = [gx + Gn.hands.l[0], gy + Gn.hands.l[1], gz + Gn.hands.l[2]];
    const grip = { r: new T.Vector3(hR[0], y(hR[1]) - SY, hR[2]), l: new T.Vector3(hL[0], y(hL[1]) - SY, hL[2]) };

    // ---- peças do kit para este agente
    const H = A.head, V = A.vest, P = A.pack, keep = new Set(['P_body', 'P_head', 'P_gloves', 'P_boots']);
    keep.add('V_' + V);
    if (H === 'helmet' || H === 'helmetnvg' || H === 'headset' || H === 'helmetmask') { keep.add('H_helmet'); if (H === 'helmetnvg') keep.add('H_nvg'); if (H === 'headset') keep.add('H_headset'); }
    else if (['boonie', 'beret', 'cap', 'beanie'].includes(H)) keep.add('H_' + H); else if (H === 'balaclava') keep.add('H_bala');
    if (A.glasses && H !== 'balaclava') keep.add('H_glasses');
    if (P === 'assault' || P === 'ruck' || P === 'medic') keep.add('K_' + P); else if (P === 'radio') { keep.add('K_radio'); keep.add('K_radio_chest'); } else if (V === 'plate' || V === 'heavy') keep.add('K_hydr');
    if (A.extras.includes('ammo')) keep.add('X_bandolier');
    if (!T.SkeletonUtils) return procMake(team, gunId, agentIdx, idName);
    const sig = [...keep].sort().join(','); let tpl = tplCache[sig];
    if (!tpl) { tpl = tplCache[sig] = T.SkeletonUtils.clone(KIT.scene); const tr = tpl.getObjectByName('RigSoldado'); for (const n in KIT.parts) { if (keep.has(n)) continue; const o = tr.getObjectByName(n); if (o) tr.remove(o); } }
    const clone = T.SkeletonUtils.clone(tpl);
    const rig = clone.getObjectByName('RigSoldado'), kitG = new T.Group(); kitG.rotation.y = Math.PI; kitG.scale.setScalar(KS); kitG.add(rig); body.add(kitG);
    const mm = kitMats(team, A), headMeshes = [];
    rig.traverse((o) => {
      if (!o.isSkinnedMesh) return; const nm = (o.material.name || '').replace(/\.\d+$/, ''); o.frustumCulled = false; o.castShadow = true;
      if (mm[nm]) o.material = mm[nm];
      if (nm === 'Pele') o.geometry = headGeo(o.geometry, A);
    });
    const bones = {}; rig.traverse((o) => { if (o.isBone) bones[o.name] = o; });

    // ---- bandeiras, nº de identificação, cruz e patente nos dummies (seguem a pose)
    const flagGeo = new T.PlaneGeometry(1, 0.68), patch = (w, px, py, pz, ry, rx, parent, mat) => { const m = new T.Mesh(flagGeo, mat || mats.flag); m.scale.set(w, w, 1); m.position.set(px, py, pz); m.rotation.set(rx || 0, ry, 0); (parent || up).add(m); return m; };
    const fz = V === 'chest' ? 0.215 : V === 'light' ? 0.15 : V === 'heavy' ? 0.235 : 0.205;
    patch(0.09, 0, y(1.43), fz, Math.PI);
    const backFor = { assault: 0.33, ruck: 0.46, radio: 0.33, medic: 0.33, none: 0.2 }; const backZ = (backFor[P] || 0.2) + (V === 'heavy' ? 0.03 : 0);
    if (idName && BC.makeIdPatches) BC.makeIdPatches(up, team, idName, V, P, fz, backZ, y);

    // ---- animação: pose procedural (idêntica à do soldado antigo) + IK dos braços
    const E = (x) => x * x * (3 - 2 * x), api = { lift: 0, lunge: 0 };
    const pose = (ph, amp, stn, t, aim, crawl) => {
      aim = aim || 0; const c = Math.min(stn, 1), pr = Math.max(0, stn - 1), ce = E(c), pe = E(pr), s = Math.sin(ph), cs = Math.cos(ph), a = amp * 0.85 * (1 - pe), cc = ce * (1 - pe);
      const wk = amp * (1 - pe) * (1 - cc), fl = 0.1 * wk, kn = (api.kneel || 0) * (1 - Math.min(1, amp / 0.4)) * (1 - pe); L.thigh.rotation.z = -0.09 * cc * (1 - pe); R.thigh.rotation.z = 0.09 * cc * (1 - pe);
      L.thigh.rotation.x = s * a + 0.08 * wk + (1.15 + 0.35 * kn) * cc - 0.1 * pe + Math.sin(ph * 0.8) * 0.28 * pe * (crawl || 0); R.thigh.rotation.x = -s * a + 0.08 * wk + (1.15 - 0.9 * kn) * cc - 0.1 * pe - Math.sin(ph * 0.8) * 0.28 * pe * (crawl || 0);
      L.knee.rotation.x = -(Math.max(0, cs) * a * 1.25) - fl * (1 - Math.abs(s)) - Math.max(0, -s) * a * 0.35 - (2.0 - 0.5 * kn) * cc - 0.05 * pe - Math.max(0, Math.sin(ph * 0.8)) * 0.5 * pe * (crawl || 0);
      R.knee.rotation.x = -(Math.max(0, -cs) * a * 1.25) - fl * (1 - Math.abs(s)) - Math.max(0, s) * a * 0.35 - (2.0 + 0.15 * kn) * cc - 0.05 * pe - Math.max(0, -Math.sin(ph * 0.8)) * 0.5 * pe * (crawl || 0);
      L.thigh.position.y = R.thigh.position.y = 0.94 - (0.42 + 0.03 * kn) * cc; L.thigh.position.z = R.thigh.position.z = -0.04 * cc;
      up.position.y = PV - 0.04 - (0.42 + 0.03 * kn) * cc + Math.cos(2 * ph) * 0.016 * amp * (1 - pe) + Math.sin(t * 1.6) * (0.003 + 0.004 * pe); up.position.z = -0.1 * cc; up.position.x = s * 0.018 * wk; up.rotation.z = -s * 0.04 * wk; body.rotation.z = 0;
      up.rotation.x = (0.34 - 0.05 * kn) * cc + aim * (1 - pe) - 0.22 * pe; up.rotation.y = -s * 0.06 * amp * (1 - pe) * (1 - cc) + Math.sin(ph * 0.8) * 0.1 * pe * (crawl || 0);
      armsG.rotation.x = (Math.PI / 2) * pe + aim * pe; armsG.rotation.z = Math.sin(ph * 0.8) * 0.12 * pe * (crawl || 0);
      head.rotation.z = s * 0.035 * wk; head.rotation.x = 1.3 * pe - aim * 0.35 * (1 - pe) - 0.15 * cc;
      body.rotation.x = -(Math.PI / 2) * pe; body.position.y = 0; body.position.z = -0.32 * Math.sin(Math.PI * pr) * (pr < 1 ? 1 : 0); api.lift = 0.17 * pe;
    };
    root.scale.set(A.sw || 1, A.sh || 1, A.sw || 1);

    const m = { root, body, up, armsG, legL: L.thigh, legR: R.thigh, kneeL: L.knee, kneeR: R.knee, head, gunMesh, muzzle, team, pose, api, agent: A, bloodMeshes: [], kit: true };
    // ---- pose do esqueleto: só ~11 ossos mudam por quadro; mãos/dedos são fixos (herdam o antebraço)
    const R0 = KIT.rest, B = bones, curl = new T.Quaternion();
    for (const sf of ['L', 'R']) for (const n of KIT.order) {       // dedos: curva fixa em volta da empunhadura; mão e dedos ficam em repouso
      if (!n.endsWith(sf) || !(n.startsWith('hand') || /^(indicador|medio|anelar|minimo|polegar)_/.test(n))) continue;
      B[n].quaternion.copy(R0[n].lq); B[n].position.copy(R0[n].lp);
      if (/^(indicador|medio|anelar|minimo|polegar)_\d/.test(n)) { const k = n.startsWith('polegar') ? 0.45 : [0.7, 1.0, 0.8][parseInt(n.split('_')[1]) - 1] || 0.8; curl.setFromAxisAngle(_ax, k); B[n].quaternion.multiply(curl); }
    }
    const WQ = {}, WP = {}; for (const n of ['hips', 'spine', 'chest', 'shoulderL', 'shoulderR', 'upper_armL', 'upper_armR', 'forearmL', 'forearmR']) { WQ[n] = new T.Quaternion(); WP[n] = new T.Vector3(); }
    const hipsInv = R0.hips.wq.clone().invert(), thL = R0.thighL.wq, thR = R0.thighR.wq, thLi = thL.clone().invert(), thRi = thR.clone().invert(), nkI = R0.neck.wq.clone().invert();
    const place = (name, parentName, target) => {          // aponta o eixo do osso (cabeça -> filho) para o alvo
      const r = R0[name], Pq = WQ[parentName], base = _a.copy(Pq).multiply(r.lq), v0 = _v2.copy(R0[r.kid].lp).normalize().applyQuaternion(base);
      _q1.setFromUnitVectors(v0, _v3.copy(target).normalize()).multiply(base); WQ[name].copy(_q1);
      B[name].quaternion.copy(Pq).invert().multiply(_q1);
      WP[name].copy(r.lp).applyQuaternion(Pq).add(WP[parentName]);
    };
    const armIK = (sf, side) => {
      const ua = 'upper_arm' + sf, fa = 'forearm' + sf, sh = 'shoulder' + sf, S = WP[ua];
      WP[ua].copy(R0[ua].lp).applyQuaternion(WQ[sh]).add(WP[sh]);
      const g = sf === 'R' ? grip.r : grip.l;
      _m.multiplyMatrices(up.matrix, armsG.matrix); _p.copy(g).applyMatrix4(_m); _p.set(-_p.x, _p.y, -_p.z).multiplyScalar(1 / KS);
      const l1 = R0[fa].lp.length(), l2 = R0['hand' + sf].lp.length();
      _v.copy(_p).sub(S); const len = _v.length(), dist = Math.min(l1 + l2 - 0.002, Math.max(Math.abs(l1 - l2) + 0.01, len)); _v.multiplyScalar(1 / (len || 1));
      _w.set(side * 0.5, -1, -0.25); _w.addScaledVector(_v, -_w.dot(_v)).normalize();
      const ca = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), sa = Math.sqrt(Math.max(0, 1 - ca * ca));
      _e.copy(S).addScaledVector(_v, l1 * ca).addScaledVector(_w, l1 * sa); _h.copy(S).addScaledVector(_v, dist);
      place(ua, sh, _v2b.copy(_e).sub(S)); place(fa, ua, _v2b.copy(_h).sub(_e));
    };
    m.sync = function () {
      if (!rig.parent) return;
      // distância à câmera: longe atualiza menos vezes
      const cam = BC.G && BC.G.camera; if (cam) { const dx = root.position.x - cam.position.x, dz = root.position.z - cam.position.z, d2 = dx * dx + dz * dz; m._n = (m._n || 0) + 1; if ((d2 > 10000 && (m._n & 3)) || (d2 > 3600 && (m._n & 1))) return; }
      up.updateMatrix(); armsG.updateMatrix();
      const qUp = _qU.set(-up.quaternion.x, up.quaternion.y, -up.quaternion.z, up.quaternion.w);
      _a.copy(up.quaternion).multiply(head.quaternion); const qHead = _qH.set(-_a.x, _a.y, -_a.z, _a.w);
      const hdY = L.thigh.position.y - 0.94, hdZ = L.thigh.position.z;
      // quadril e torso
      B.hips.position.set(R0.hips.lp.x, R0.hips.lp.y + hdY / KS, R0.hips.lp.z - hdZ / KS);
      WP.hips.set(R0.hips.wp.x, R0.hips.wp.y + hdY / KS, R0.hips.wp.z - hdZ / KS); WQ.hips.copy(R0.hips.wq);
      _p.set(-up.position.x, (up.position.y - PV) - hdY, -(up.position.z - hdZ)).multiplyScalar(1 / KS);          // torso em relação ao quadril (kit)
      B.spine.quaternion.copy(hipsInv).multiply(qUp).multiply(R0.spine.wq);
      B.spine.position.copy(R0.spine.lp).add(_v2.copy(_p).applyQuaternion(_q1.copy(WQ.hips).invert()));
      WP.spine.copy(R0.spine.lp).applyQuaternion(WQ.hips).add(WP.hips).add(_p); WQ.spine.copy(qUp).multiply(R0.spine.wq);
      WQ.chest.copy(qUp).multiply(R0.chest.wq); WP.chest.copy(R0.chest.lp).applyQuaternion(WQ.spine).add(WP.spine);
      for (const sf of ['L', 'R']) { const sh = 'shoulder' + sf; WQ[sh].copy(qUp).multiply(R0[sh].wq); WP[sh].copy(R0[sh].lp).applyQuaternion(WQ.chest).add(WP.chest); }
      // cabeça e pernas (dummy L = osso "L": x- no jogo, x+ no kit)
      B.head.quaternion.copy(R0.neck.wq).invert().multiply(_q1.copy(qUp).invert()).multiply(qHead).multiply(R0.head.wq);
      B.thighL.quaternion.copy(hipsInv).multiply(_q1.set(-L.thigh.quaternion.x, L.thigh.quaternion.y, -L.thigh.quaternion.z, L.thigh.quaternion.w)).multiply(thL);
      B.thighR.quaternion.copy(hipsInv).multiply(_q1.set(-R.thigh.quaternion.x, R.thigh.quaternion.y, -R.thigh.quaternion.z, R.thigh.quaternion.w)).multiply(thR);
      _a.copy(L.thigh.quaternion).multiply(L.knee.quaternion); _q2.set(-_a.x, _a.y, -_a.z, _a.w); B.shinL.quaternion.copy(thLi).multiply(_q1.set(-L.thigh.quaternion.x, L.thigh.quaternion.y, -L.thigh.quaternion.z, L.thigh.quaternion.w).invert()).multiply(_q2).multiply(R0.shinL.wq);
      _a.copy(R.thigh.quaternion).multiply(R.knee.quaternion); _q2.set(-_a.x, _a.y, -_a.z, _a.w); B.shinR.quaternion.copy(thRi).multiply(_q1.set(-R.thigh.quaternion.x, R.thigh.quaternion.y, -R.thigh.quaternion.z, R.thigh.quaternion.w).invert()).multiply(_q2).multiply(R0.shinR.wq);
      armIK('L', 1); armIK('R', -1);
    };
    // corre uma vez por quadro, quando o primeiro mesh do corpo é desenhado
    let stamp = -1;
    const hook = (o) => { o.onBeforeRender = function () { const t = BC.G ? BC.G.time : 0; if (stamp !== t) { stamp = t; if (m._st !== t) m.sync(); } }; };
    rig.traverse((o) => { if (o.isSkinnedMesh) hook(o); });
    pose(0, 0, 0, 0, 0, 0); m.sync();
    return m;
  };
})();
