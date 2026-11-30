// Мережа Петрі конвеєра на слайді: журнал виходів і входів з рушія spn, фаза за фазою.
(() => {
  const P = window.CONVEYOR_TRACE && window.CONVEYOR_TRACE.petri;
  const svg = document.querySelector('svg[data-petri]');
  if (!P || !svg) return;
  const NS = 'http://www.w3.org/2000/svg';
  const C = { ink: '#14181f', soft: '#46505f', mute: '#8a94a3', rule: '#b8c0cb', accent: '#1d4ed8', exit: '#d97706', paper: '#fbfbfa' };
  const DUR = 1000, PAUSE = 450, R = 14;
  const fmt = (x, d = 3) => x.toFixed(d).replace('.', ',');

  const rowY = i => 90 + i * 86;
  const pos = {};
  const place = (name, x, y) => (pos['p:' + name] = { x, y });
  const trans = (name, x, y, dir) => (pos['t:' + name] = { x, y, dir });
  place('G', 70, 30); trans('Надходження', 150, 30, 'h');
  for (let i = 0; i < 5; i++) {
    const y = rowY(i), k = i + 1;
    place('A' + k, 150, y); trans('Прийняття ' + k, 245, y, 'v'); place('B' + k, 335, y);
    trans('Обробка ' + k, 445, y, 'v'); place('N' + k, 560, y);
    place('E' + k, 335, y + 40); place('F' + k, 505, y - 36);
    if (k < 5) trans(`Переїзд ${k}→${k + 1}`, 150, y + 45, 'h');
  }
  trans('Повернення', 60, 290, 'v'); place('R', 24, 350);

  const pName = P.places, tr = P.transitions;
  const pPos = k => pos['p:' + pName[k]], tPos = k => pos['t:' + tr[k].name];

  // Шлях дуги: список точок від позиції до переходу (вхід) або від переходу до позиції (вихід).
  function arc(t, p, out) {
    const a = tPos(t), b = pPos(p), tn = tr[t].name, pn = pName[p];
    let pts;
    if (tn === 'Повернення' && pn === 'A5') pts = [[b.x, b.y], [60, b.y], [a.x, a.y + 12]];
    else if (tn === 'Повернення' && pn === 'A1') pts = [[a.x, a.y - 12], [60, b.y], [b.x, b.y]];
    else {
      let off = 0;
      if (/^F/.test(pn) || pn === 'G') off = out ? 4 : -4;
      const dx = b.x - a.x, dy = b.y - a.y, L = Math.hypot(dx, dy) || 1, nx = -dy / L * off, ny = dx / L * off;
      pts = out ? [[a.x + nx, a.y + ny], [b.x + nx, b.y + ny]] : [[b.x + nx, b.y + ny], [a.x + nx, a.y + ny]];
    }
    return pts;
  }
  const trim = (pts, fromR, toR) => {
    const q = pts.map(p => p.slice());
    const cut = (p, o, r) => { const dx = o[0] - p[0], dy = o[1] - p[1], L = Math.hypot(dx, dy) || 1; p[0] += dx / L * r; p[1] += dy / L * r; };
    cut(q[0], q[1], fromR); cut(q[q.length - 1], q[q.length - 2], toR); return q;
  };
  const along = (pts, f) => {
    const seg = []; let tot = 0;
    for (let k = 1; k < pts.length; k++) { const l = Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]); seg.push(l); tot += l; }
    let d = f * tot;
    for (let k = 0; k < seg.length; k++) {
      if (d <= seg[k]) { const q = d / seg[k]; return [pts[k][0] + (pts[k + 1][0] - pts[k][0]) * q, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * q]; }
      d -= seg[k];
    }
    return pts[pts.length - 1];
  };
  const el = (tag, attrs, parent = svg, text) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    parent.appendChild(e); return e;
  };

  const defs = el('defs', {});
  const mk = el('marker', { id: 'pn-arr', viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 6, markerHeight: 6, orient: 'auto-start-reverse' }, defs);
  el('path', { d: 'M0,0 L10,5 L0,10 z', fill: C.soft }, mk);

  tr.forEach((t, k) => {
    const tw = tPos(k).dir === 'v' ? 7 : 16;
    for (const [p] of t.in) {
      const pts = trim(arc(k, p, false), R, tw);
      el('polyline', { points: pts.map(q => q.join(',')).join(' '), fill: 'none', stroke: C.rule, 'stroke-width': 1.4, 'marker-end': 'url(#pn-arr)' });
    }
    for (const [p] of t.out) {
      const pts = trim(arc(k, p, true), tw, R);
      el('polyline', { points: pts.map(q => q.join(',')).join(' '), fill: 'none', stroke: C.rule, 'stroke-width': 1.4, 'marker-end': 'url(#pn-arr)' });
    }
  });

  const placeLabel = { G: [-24, 4], R: [-4, 32] };
  pName.forEach((n, k) => {
    const { x, y } = pPos(k);
    el('circle', { cx: x, cy: y, r: R, fill: '#fff', stroke: C.ink, 'stroke-width': 1.4 });
    const [lx, ly] = placeLabel[n] || (/^[EF]/.test(n) ? [20, 4] : /^N/.test(n) ? [22, 4] : [-14, -18]);
    el('text', { x: x + lx, y: y + ly, 'font-size': 12, 'font-style': 'italic', fill: C.soft, 'text-anchor': lx < 0 && lx > -20 ? 'middle' : 'start' }, svg, n);
  });
  const bars = tr.map((t, k) => {
    const { x, y, dir } = tPos(k);
    const [w, h] = dir === 'v' ? [8, 30] : [32, 8];
    const r = el('rect', { x: x - w / 2, y: y - h / 2, width: w, height: h, fill: '#fff', stroke: C.ink, 'stroke-width': 1.4 });
    const n = t.name;
    let label = n, lx = 0, ly = -21, anchor = 'middle';
    if (n.startsWith('Переїзд')) { label = n.replace('Переїзд ', ''); lx = 24; ly = 4; anchor = 'start'; }
    if (n === 'Надходження') { lx = 24; ly = 4; anchor = 'start'; }
    if (n === 'Повернення') { label = 'Повер-\nнення'; lx = -12; ly = -22; anchor = 'end'; }
    label.split('\n').forEach((s, j) => el('text', { x: x + lx, y: y + ly + j * 12, 'font-size': 10.5, fill: C.mute, 'text-anchor': anchor }, svg, s));
    return r;
  });
  const dyn = el('g', {});

  // Фази: послідовні кроки одного виду в один момент t.
  const phases = [];
  for (const [kind, k, t, m] of P.steps) {
    const last = phases[phases.length - 1];
    if (last && last.kind === kind && last.t === t) last.steps.push([k, m]);
    else phases.push({ kind, t, steps: [[k, m]] });
  }

  const ui = id => document.getElementById(id);
  let M, E, idx, phaseStart, paused = false, stepOnce = false, t = P.start, applied;
  const reset = () => { M = P.marking.slice(); E = P.exits.map(e => e.slice()); idx = 0; phaseStart = null; applied = false; t = P.start; };
  reset();

  function begin(ph) {
    t = ph.t;
    if (ph.kind === 0) for (const [k, m] of ph.steps) { const j = E[k].indexOf(m); if (j >= 0) E[k].splice(j, 1); }
    else for (const [k] of ph.steps) for (const [p, w] of tr[k].in) M[p] -= w;
  }
  function finish(ph) {
    if (ph.kind === 0) for (const [k] of ph.steps) for (const [p, w] of tr[k].out) M[p] += w;
    else for (const [k, m] of ph.steps) { E[k].push(m); E[k].sort((a, b) => a - b); }
  }

  function panel(ph) {
    ui('pn-t').textContent = fmt(t);
    const exit = ph.kind === 0;
    const badge = ui('pn-phase');
    badge.textContent = exit ? 'Вихід маркерів' : 'Вхід маркерів';
    badge.style.background = exit ? '#fdebd3' : '#e8edfb';
    badge.style.color = exit ? '#8a4b06' : '#0f2a6b';
    const count = {};
    for (const [k] of ph.steps) count[k] = (count[k] || 0) + 1;
    ui('pn-what').innerHTML = Object.entries(count).map(([k, c]) => {
      const t0 = tr[k], extra = !exit && t0.priority ? ' <span class="pn-pr">пріоритет 1</span>' : '';
      const m = !exit ? ` → вихід у ${fmt(ph.steps.find(s => s[0] == k)[1])}` : '';
      return `<div>${t0.name}${c > 1 ? ` ×${c}` : ''}${m}${extra}</div>`;
    }).join('');
    const rows = tr.map((t0, k) => [t0.name, E[k]]).filter(([, e]) => e.length);
    ui('pn-e').innerHTML = rows.map(([n, e]) => {
      const shown = e.slice(0, 3).map(x => fmt(x)).join('; ') + (e.length > 3 ? `; … ще ${e.length - 3}` : '');
      return `<tr><td>${n}</td><td>{${shown}}</td></tr>`;
    }).join('');
  }

  function draw(ph, f) {
    dyn.innerHTML = '';
    bars.forEach(b => b.setAttribute('fill', '#fff'));
    if (ph) for (const [k] of ph.steps) bars[k].setAttribute('fill', ph.kind === 0 ? C.exit : C.accent);
    pName.forEach((n, k) => {
      const { x, y } = pPos(k), c = M[k];
      if (c <= 0) return;
      if (c <= 3) {
        const offs = [[[0, 0]], [[-4.5, 0], [4.5, 0]], [[-4.5, 3.5], [4.5, 3.5], [0, -4]]][c - 1];
        offs.forEach(([dx, dy]) => el('circle', { cx: x + dx, cy: y + dy, r: 3.4, fill: C.ink }, dyn));
      } else el('text', { x, y: y + 4, 'font-size': c >= 1000 ? 9.5 : c >= 100 ? 11 : 12, 'font-weight': 600, 'text-anchor': 'middle', fill: C.ink }, dyn, c);
    });
    tr.forEach((t0, k) => {
      const n = E[k].length; if (!n) return;
      const { x, y, dir } = tPos(k);
      const bx = dir === 'v' ? x + 9 : x - 22, by = dir === 'v' ? y + 22 : y + 4;
      el('text', { x: bx, y: by, 'font-size': 10, 'font-weight': 600, fill: C.accent, 'text-anchor': dir === 'v' ? 'start' : 'end' }, dyn, n);
    });
    if (!ph || f >= 1) return;
    const ease = f < 0.5 ? 2 * f * f : 1 - (-2 * f + 2) ** 2 / 2;
    for (const [k] of ph.steps) {
      const arcs = ph.kind === 0 ? tr[k].out : tr[k].in;
      for (const [p] of arcs) {
        const [x, y] = along(arc(k, p, ph.kind === 0), ease);
        el('circle', { cx: x, cy: y, r: 4.2, fill: ph.kind === 0 ? C.exit : C.accent }, dyn);
      }
    }
  }

  const slide = svg.closest('.slide');
  function frame(now) {
    if (!slide.classList.contains('is-active')) { if (idx || phaseStart !== null) reset(); requestAnimationFrame(frame); return; }
    if (idx >= phases.length) reset();
    const ph = phases[idx];
    if (phaseStart === null) {
      if (paused && !stepOnce) { draw(null, 1); requestAnimationFrame(frame); return; }
      stepOnce = false; phaseStart = now; applied = false; begin(ph); panel(ph);
    }
    const f = Math.min(1, (now - phaseStart) / DUR);
    if (f >= 1 && !applied) { finish(ph); applied = true; panel(ph); }
    draw(ph, f);
    if (now - phaseStart >= DUR + PAUSE) { idx++; phaseStart = null; }
    requestAnimationFrame(frame);
  }
  draw(null, 1); panel(phases[0]);
  requestAnimationFrame(frame);

  const btn = ui('pn-play');
  const toggle = () => { paused = !paused; btn.textContent = paused ? '▶ Далі' : '⏸ Пауза'; };
  btn.addEventListener('click', toggle);
  ui('pn-step').addEventListener('click', () => { if (!paused) toggle(); stepOnce = true; });
  addEventListener('keydown', e => {
    if (!slide.classList.contains('is-active')) return;
    if (e.key === 'p') toggle();
    if (e.key === 'n') { if (!paused) toggle(); stepOnce = true; }
  });
})();
