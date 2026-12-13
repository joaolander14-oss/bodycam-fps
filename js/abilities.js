// Agentes com função real: cada farda dá uma vantagem passiva e uma habilidade ativa (tecla Y) com recarga.
(function () {
  const BC = window.BC, T = THREE;
  // [nome]: passiva (speed, recoil, dmg=dano recebido, reserve, gren, bleed, stress, reload) + ativa (id, nome, cd, dur)
  const AB = {
    'Fuzileiro': { p: { reserve: 1.25 }, a: ['adrenal', 'Fôlego', 30, 6] },
    'Granadeiro': { p: { gren: 2 }, a: ['grenades', 'Paiol', 45, 0] },
    'Médico de Combate': { p: { bleed: 0.4 }, a: ['heal', 'Socorro', 40, 0] },
    'Operador de Rádio': { p: { stress: 0.75 }, a: ['radar', 'Varredura', 35, 10, 90] },
    'Metralhador': { p: { recoil: 0.85, reserve: 1.5 }, a: ['armor', 'Postura firme', 40, 7] },
    'Atirador de Elite': { p: { recoil: 0.8 }, a: ['focus', 'Respiração', 30, 6] },
    'Observador': { p: { stress: 0.8 }, a: ['radar', 'Binóculos', 28, 12, 70] },
    'Oficial': { p: { stress: 0.7 }, a: ['rally', 'Ordem de comando', 50, 0] },
    'Sargento': { p: { dmg: 0.92 }, a: ['rally', 'Coragem', 45, 0] },
    'Engenheiro': { p: { gren: 1 }, a: ['supplies', 'Caixa de munição', 60, 0] },
    'Batedor': { p: { speed: 1.1 }, a: ['adrenal', 'Corrida tática', 25, 7] },
    'Operador Especial': { p: { recoil: 0.9, speed: 1.04 }, a: ['focus', 'Foco', 32, 6] },
    'Infiltrador': { p: { speed: 1.05 }, a: ['smoke', 'Cortina de fumaça', 38, 0] },
    'Demolidor': { p: { dmg: 0.9 }, a: ['armor', 'Blindagem', 38, 8] },
    'Paraquedista': { p: { speed: 1.05 }, a: ['drone', 'Drones de reserva', 70, 0] },
    'Guarda de Fronteira': { p: { stress: 0.7 }, a: ['radar', 'Patrulha', 35, 9, 60] },
    'Veterano': { p: { stress: 0.6 }, a: ['focus', 'Sangue frio', 32, 6] },
    'Recruta': { p: { reload: 1.15 }, a: ['adrenal', 'Adrenalina', 26, 5] },
    'Fuzileiro Naval': { p: { dmg: 0.92 }, a: ['armor', 'Assalto', 40, 7] },
    'Comando': { p: { recoil: 0.9, dmg: 0.92 }, a: ['smoke', 'Fumaça de assalto', 40, 0] },
    'Operador de Drone': { p: {}, a: ['drone', 'Enxame', 55, 0] },
    'Montanhista': { p: { bleed: 0.7, speed: 1.03 }, a: ['adrenal', 'Resistência', 28, 7] },
    'Mensageiro': { p: { speed: 1.12 }, a: ['adrenal', 'Sprint de ligação', 22, 6] },
    'Franco-atirador Nômade': { p: { recoil: 0.85 }, a: ['focus', 'Camuflagem', 30, 6] },
    'Capitão': { p: { stress: 0.65 }, a: ['rally', 'Moral da companhia', 50, 0] }
  };
  const DESC = {
    speed: (v) => 'velocidade +' + Math.round((v - 1) * 100) + '%', recoil: (v) => 'recuo −' + Math.round((1 - v) * 100) + '%', dmg: (v) => 'dano sofrido −' + Math.round((1 - v) * 100) + '%',
    reserve: (v) => 'munição reserva +' + Math.round((v - 1) * 100) + '%', gren: (v) => '+' + v + ' granada' + (v > 1 ? 's' : ''), bleed: (v) => 'sangramento −' + Math.round((1 - v) * 100) + '%',
    stress: (v) => 'estresse −' + Math.round((1 - v) * 100) + '%', reload: (v) => 'recarga +' + Math.round((v - 1) * 100) + '% mais rápida'
  };
  const ADESC = { adrenal: 'corre mais e recarrega mais rápido', grenades: 'repõe granadas', heal: 'cura você e aliados próximos e estanca sangramento', radar: 'marca inimigos ao redor', armor: 'reduz muito o dano recebido', focus: 'recuo quase zero e mira firme', rally: 'recupera moral e acalma', smoke: 'solta fumaça à frente', supplies: 'repõe munição e granadas', drone: 'ganha drones extras' };
  const A = BC.Abil = { AB, DESC, ADESC };
  A.of = (agentIdx) => AB[BC.AGENTS[(agentIdx || 0) % BC.AGENTS.length].name] || { p: {}, a: ['adrenal', 'Fôlego', 30, 6] };
  A.info = (agentIdx) => { const d = A.of(agentIdx), p = Object.keys(d.p).map((k) => DESC[k](d.p[k])).join(', '); return { pas: p || 'sem bônus passivo', act: d.a[1] + ' — ' + ADESC[d.a[0]] + ' (' + d.a[2] + ' s)' }; };
  const P_ = () => BC.G.player, pv = (P, k, d) => (P && P.perk && P.perk[k] !== undefined ? P.perk[k] : d);
  A.speed = (P) => pv(P, 'speed', 1) * (P.ab && P.ab.adr > 0 ? 1.3 : 1);
  A.recoil = (P) => pv(P, 'recoil', 1) * (P.ab && P.ab.foc > 0 ? 0.3 : 1);
  A.dmg = (P) => pv(P, 'dmg', 1) * (P.ab && P.ab.arm > 0 ? 0.55 : 1);
  A.bleed = (P) => pv(P, 'bleed', 1);
  A.stress = (P) => pv(P, 'stress', 1);
  A.reload = (P) => pv(P, 'reload', 1) * (P.ab && P.ab.adr > 0 ? 1.25 : 1);
  // chamado ao nascer: aplica passivas e zera recargas
  A.onSpawn = function (P) {
    const G = BC.G, d = A.of((G.settings && G.settings.agent) || 0);
    P.perk = Object.assign({}, d.p); P.ab = { adr: 0, foc: 0, arm: 0, cd: 8, def: d.a };
    if (P.w && d.p.reserve) for (const wp of P.w) wp.reserve = Math.round(wp.reserve * d.p.reserve);
    if (P.gren && d.p.gren) for (const k in P.gren) if (k === 'frag') P.gren[k] += d.p.gren;
  };
  A.use = function () {
    const G = BC.G, P = G.player; if (!P || !P.alive || !P.ab || P.ab.cd > 0 || P.faintT > 0 || P.inVeh || G.drone) return;
    const [id, name, cd, dur, rng] = P.ab.def; let ok = true;
    if (id === 'adrenal') P.ab.adr = dur;
    else if (id === 'focus') P.ab.foc = dur;
    else if (id === 'armor') P.ab.arm = dur;
    else if (id === 'heal') { P.hp = Math.min(100, P.hp + 40); P.bld = 0; for (const e of G.actors) if (e !== P && e.alive && e.team === P.team && !e.isDrone && !e.isAnimal && !e.isVehicle && Math.hypot(e.x - P.x, e.z - P.z) < 6) e.hp = Math.min(100, e.hp + 35); }
    else if (id === 'radar') { for (const e of G.actors) { if (!e.alive || e.team === P.team || e.team < 0 || e.isAnimal || e.isDrone || e.inVeh) continue; if (Math.hypot(e.x - P.x, e.z - P.z) < rng) e.spotT = G.time + dur; } }
    else if (id === 'rally') { P.morale = 100; P.tension = Math.max(0, (P.tension || 0) - 45); }
    else if (id === 'grenades') { for (const k in P.gren) P.gren[k] = Math.min(P.gren[k] + 2, 5); }
    else if (id === 'supplies') { for (const wp of P.w) wp.reserve = Math.min(wp.reserve + wp.spec.mag * 2, wp.spec.mag * 8); for (const k in P.gren) P.gren[k] = Math.min(P.gren[k] + 1, 5); if (P.kit) P.kit.band = Math.min((P.kit.band || 0) + 1, 4); }
    else if (id === 'smoke' && BC.Gren) { const f = new T.Vector3(-Math.sin(P.yaw), 0, -Math.cos(P.yaw)); BC.Gren.throwG(P, 'smoke', new T.Vector3(P.x + f.x * 1.2, P.y + 0.9, P.z + f.z * 1.2), f.clone().multiplyScalar(3)); }
    else if (id === 'drone' && P.drones) { P.drones.recon++; P.drones.mini = (P.drones.mini || 0) + 1; P.drones.kamikaze++; P.drones.smoke = (P.drones.smoke || 0) + 1; }
    else ok = false;
    if (!ok) return; P.ab.cd = cd; if (BC.Audio.cloth) BC.Audio.cloth(0.6); if (BC.Audio.click) BC.Audio.click(0.6);
    A.flash = 1;
  };
  A.update = function (dt) {
    const G = BC.G, P = G.player; if (!P || !P.ab) return;
    const b = P.ab; b.cd = Math.max(0, b.cd - dt); b.adr = Math.max(0, b.adr - dt); b.foc = Math.max(0, b.foc - dt); b.arm = Math.max(0, b.arm - dt); A.flash = Math.max(0, (A.flash || 0) - dt * 2);
    let el = A.el; if (!el) { el = A.el = document.createElement('div'); el.id = 'abil'; document.body.appendChild(el); }
    if (!G.running) { el.style.display = 'none'; return; } el.style.display = 'block';
    const act = b.adr > 0 ? 'FÔLEGO ' + b.adr.toFixed(0) + 's' : b.foc > 0 ? 'FOCO ' + b.foc.toFixed(0) + 's' : b.arm > 0 ? 'BLINDADO ' + b.arm.toFixed(0) + 's' : '';
    const h = '<b>[Y]</b> ' + b.def[1].toUpperCase() + ' <i style="color:' + (b.cd > 0 ? '#e88' : '#8f8') + '">' + (b.cd > 0 ? Math.ceil(b.cd) + ' s' : 'PRONTO') + '</i>' + (act ? '<br><span>' + act + '</span>' : '');
    if (el._h !== h) { el.innerHTML = h; el._h = h; }
  };
})();
