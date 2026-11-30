// Графіки на слайдах: <svg data-chart="line|bars" data-spec='{...}'> з числами із записки.
(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const C = { ink: '#14181f', soft: '#46505f', mute: '#8a94a3', grid: '#e4e8ed', paper: '#fbfbfa' };
  const fmt = (x, d = 2) => x.toFixed(d).replace('.', ',');
  const el = (p, tag, a = {}, text) => {
    const e = document.createElementNS(NS, tag);
    for (const k in a) e.setAttribute(k, a[k]);
    if (text !== undefined) e.textContent = text;
    p.appendChild(e); return e;
  };
  const tip = document.createElement('div');
  tip.style.cssText = 'position:fixed;pointer-events:none;background:#14181f;color:#fff;font:500 14px Inter,sans-serif;padding:6px 10px;border-radius:6px;opacity:0;transition:opacity .1s;z-index:9;white-space:nowrap';
  document.body.appendChild(tip);
  const hover = (node, html) => {
    node.addEventListener('pointerenter', e => { tip.innerHTML = html; tip.style.opacity = 1; });
    node.addEventListener('pointermove', e => { tip.style.left = e.clientX + 14 + 'px'; tip.style.top = e.clientY - 34 + 'px'; });
    node.addEventListener('pointerleave', () => (tip.style.opacity = 0));
  };
  const text = (p, x, y, s, o = {}) =>
    el(p, 'text', { x, y, 'font-size': o.size || 14, 'font-weight': o.w || 400, fill: o.fill || C.soft, 'text-anchor': o.anchor || 'middle', 'font-family': 'Inter, sans-serif' }, s);

  function axes(svg, W, H, m, yMax, yStep, unit) {
    const y = v => m.t + (H - m.t - m.b) * (1 - v / yMax);
    for (let v = 0; v <= yMax + 1e-9; v += yStep) {
      el(svg, 'line', { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: C.grid, 'stroke-width': 1 });
      text(svg, m.l - 10, y(v) + 5, String(v).replace('.', ','), { anchor: 'end', fill: C.mute, size: 13 });
    }
    text(svg, m.l - 40, m.t - 30, unit, { anchor: 'start', fill: C.mute, size: 13 });
    return y;
  }

  function line(svg, s) {
    const W = 684, H = 316, m = { l: 48, r: 70, t: 54, b: 44 };
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    const y = axes(svg, W, H, m, s.yMax, s.yStep, s.unit);
    const xs = s.x, x = k => m.l + 30 + (W - m.l - m.r - 60) * (k / (xs.length - 1));
    xs.forEach((v, k) => text(svg, x(k), H - m.b + 24, v, { fill: C.mute, size: 14 }));
    text(svg, (m.l + W - m.r) / 2, H - 4, s.xLabel, { fill: C.mute, size: 13 });
    for (const ser of s.series) {
      const pts = ser.y.map((v, k) => [x(k), y(v)]);
      el(svg, 'polyline', { points: pts.map(p => p.join(',')).join(' '), fill: 'none', stroke: ser.color, 'stroke-width': 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
      pts.forEach(([px, py], k) => {
        el(svg, 'circle', { cx: px, cy: py, r: 5, fill: ser.color, stroke: C.paper, 'stroke-width': 2 });
        const hit = el(svg, 'circle', { cx: px, cy: py, r: 14, fill: 'transparent' });
        hover(hit, `${ser.name}, ${s.xName} = ${xs[k]}: <b>${fmt(ser.y[k])} хв</b>`);
      });
      for (const k of [0, ser.y.length - 1]) {
        const [px, py] = pts[k], dy = ser.labelDy?.[k] ?? -12;
        text(svg, k ? px + 12 : px, k ? py + 5 + (ser.labelDy?.[k] ?? 0) : py + dy, fmt(ser.y[k]), { anchor: k ? 'start' : 'middle', w: 600, fill: C.ink, size: 14 });
      }
    }
  }

  function bars(svg, s) {
    const W = 1104, H = 340, m = { l: 48, r: 10, t: 46, b: 62 };
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    const y = axes(svg, W, H, m, s.yMax, s.yStep, s.unit);
    const n = s.groups.length, band = (W - m.l - m.r) / n, bw = 30, gap = 14;
    s.groups.forEach((g, k) => {
      const cx = m.l + band * (k + 0.5);
      text(svg, cx, H - m.b + 24, g.name, { w: 600, fill: C.ink, size: 15 });
      text(svg, cx, H - m.b + 44, g.sub, { fill: C.mute, size: 13 });
      s.series.forEach((ser, j) => {
        const v = g.v[j], x0 = cx + (j - s.series.length / 2) * (bw + gap) + gap / 2, top = y(v), base = y(0), r = 4;
        el(svg, 'path', { d: `M${x0},${base} V${top + r} Q${x0},${top} ${x0 + r},${top} H${x0 + bw - r} Q${x0 + bw},${top} ${x0 + bw},${top + r} V${base} Z`, fill: ser.color });
        text(svg, x0 + bw / 2, top - 8, fmt(v), { w: 600, fill: C.ink, size: 13 });
        const hit = el(svg, 'rect', { x: x0 - 2, y: Math.min(top, base - 30) - 20, width: bw + 4, height: base - Math.min(top, base - 30) + 20, fill: 'transparent' });
        hover(hit, `${g.name}, ${ser.name}: <b>${fmt(v)} хв</b>`);
      });
    });
  }

  document.querySelectorAll('svg[data-chart]').forEach(svg => {
    const spec = JSON.parse(svg.dataset.spec);
    ({ line, bars })[svg.dataset.chart](svg, spec);
  });
})();
